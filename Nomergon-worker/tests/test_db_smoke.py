"""Round trip against a live Postgres: skipped when none answers.

Uses WORKER_DATABASE_URL / WORKFLOW_DATABASE_URL or the dev stack's default.
Applies the ops schema (idempotent) and deletes the jobs it creates.
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

import psycopg
import pytest
from nomergon import client, db, jobs, runner
from nomergon.config import DEFAULT_DATABASE_URL, WorkerConfig
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

DATABASE_URL = os.environ.get("WORKER_DATABASE_URL") or os.environ.get("WORKFLOW_DATABASE_URL") or DEFAULT_DATABASE_URL


def _reachable() -> bool:
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=2):
            return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _reachable(), reason=f"no Postgres at {DATABASE_URL}")


@pytest.fixture
def conn():
    connection = db.connect(DATABASE_URL)
    db.apply_schema(connection)
    # These tests claim the oldest queued job and fail stale running ones: on
    # a database with a live queue they would take (and break) real jobs.
    live = connection.execute("SELECT count(*) AS n FROM ops.jobs WHERE status IN ('queued', 'running')").fetchone()[
        "n"
    ]
    if live:
        connection.close()
        pytest.skip(f"{live} live job(s) queued/running at {DATABASE_URL}; smoke tests would claim them")
    created: list[int] = []
    original = db.submit_job

    def tracking_submit(c, job_type, payload, priority=0):
        job_id = original(c, job_type, payload, priority)
        created.append(job_id)
        return job_id

    db.submit_job = tracking_submit
    try:
        yield connection
    finally:
        db.submit_job = original
        if created:
            connection.execute("DELETE FROM ops.jobs WHERE id = ANY(%s)", (created,))
        connection.close()


@pytest.fixture
def cfg(tmp_path: Path) -> WorkerConfig:
    return WorkerConfig(repo_root=tmp_path, database_url=DATABASE_URL, worker_id="pytest-worker")


def test_submit_claim_event_finish_list(conn) -> None:
    alive = conn.execute(
        "SELECT count(*) AS n FROM ops.workers WHERE heartbeat_at > now() - interval '60 seconds'"
    ).fetchone()["n"]
    if alive:
        pytest.skip("a live worker would claim the jobs this test claims")
    job_id = client.submit(conn, "impact", {"zone": "EEE"}, priority=0)
    low = client.submit(conn, "impact", {}, priority=-1)
    encode = client.submit(conn, "encode", {"query": "q"}, priority=100)

    claimed = db.claim_job(conn, "pytest-worker")
    assert claimed is not None and claimed["id"] == job_id  # encode excluded, priority 0 before -1
    assert claimed["status"] == "running" and claimed["worker_id"] == "pytest-worker"

    event_id = db.append_event(conn, job_id, "stdout", "hello")
    db.append_events(conn, job_id, [("progress", '@progress {"phase":"x"}', {"phase": "x"})])
    db.set_progress(conn, job_id, {"phase": "x"})
    events = db.events_after(conn, job_id, 0)
    assert [e["stream"] for e in events] == ["stdout", "progress"]
    assert events[0]["id"] == event_id and events[1]["data"] == {"phase": "x"}

    db.finish_job(conn, job_id, "succeeded", result={"ok": True})
    row = db.get_job(conn, job_id)
    assert row["status"] == "succeeded" and row["result"] == {"ok": True} and row["progress"] == {"phase": "x"}
    assert row["finished_at"] is not None

    encode_claim = db.claim_encode_job(conn, "pytest-worker")
    assert encode_claim is not None and encode_claim["id"] == encode
    db.finish_job(conn, encode, "failed", error="no model in tests")

    assert db.claim_job(conn, "pytest-worker")["id"] == low
    db.finish_job(conn, low, "cancelled")

    listed = [r["id"] for r in db.list_jobs(conn, 10)]
    assert listed[:3] == [encode, low, job_id]

    waited = client.wait(conn, job_id, timeout=1)
    assert waited["status"] == "succeeded"


def test_cancel_of_a_queued_job_is_immediate(conn) -> None:
    job_id = client.submit(conn, "impact", {})
    assert client.cancel(conn, job_id)
    assert db.get_job(conn, job_id)["status"] == "cancelled"
    assert not client.cancel(conn, job_id)


def test_finish_job_never_overwrites_a_final_status(conn) -> None:
    """The stale-heartbeat rule marked it failed: a late finish from the slot is ignored."""
    with conn.transaction():  # never visible queued to a live worker
        job_id = client.submit(conn, "impact", {})
        conn.execute("UPDATE ops.jobs SET status = 'failed', error = 'worker died' WHERE id = %s", (job_id,))
    assert not db.finish_job(conn, job_id, "succeeded", result={"ok": True})
    row = db.get_job(conn, job_id)
    assert row["status"] == "failed" and row["error"] == "worker died" and row["result"] is None


def test_cancel_by_type_flags_only_those_types(conn) -> None:
    # One transaction: a live worker never sees these jobs queued (it would
    # claim the embed/translate ones and start a real batch).
    with conn.transaction():
        embed = client.submit(conn, "embed", {})
        translate = client.submit(conn, "translate", {"model": "mock/translator"})
        other = client.submit(conn, "impact", {})
        assert client.cancel_types(conn, ["embed", "translate"]) == sorted([embed, translate])
        assert db.get_job(conn, embed)["status"] == "cancelled"
        assert db.get_job(conn, translate)["status"] == "cancelled"
        assert db.get_job(conn, other)["status"] == "queued"
        assert client.cancel_types(conn, ["embed", "translate"]) == []
        client.cancel(conn, other)


def test_worker_registration_models_and_stale_jobs(conn) -> None:
    db.register_worker(conn, "pytest-worker", "host", "cpu", "0.0.0")
    db.publish_models(conn, "pytest-worker", ["mock/extractor", "mock/other"], ["bge-m3"])
    try:
        models = {m["model"]: m for m in db.list_models(conn) if m["published_by"] == "pytest-worker"}
        assert models["mock/extractor"]["is_default"] and not models["mock/other"]["is_default"]
        assert models["bge-m3"]["kind"] == "embedding"

        orphan = client.submit(conn, "impact", {})
        conn.execute("UPDATE ops.jobs SET status='running', worker_id='ghost-worker' WHERE id=%s", (orphan,))
        alive = client.submit(conn, "impact", {})
        conn.execute("UPDATE ops.jobs SET status='running', worker_id='pytest-worker' WHERE id=%s", (alive,))
        failed = db.fail_stale_running_jobs(conn, 60)
        assert orphan in failed and alive not in failed
        assert db.get_job(conn, orphan)["error"] == "worker died"

        conn.execute("UPDATE ops.workers SET heartbeat_at = now() - interval '1 hour' WHERE worker_id='pytest-worker'")
        assert db.fail_stale_running_jobs(conn, 60) == [alive]
        assert db.prune_dead_workers(conn, 60) >= 1
    finally:
        conn.execute("DELETE FROM ops.worker_models WHERE published_by = 'pytest-worker'")
        db.unregister_worker(conn, "pytest-worker")


def test_subprocess_output_streams_into_events(conn, cfg: WorkerConfig, tmp_path: Path) -> None:
    job_id = client.submit(conn, "workflow", {"targets": ["x"], "year": 2025})
    conn.execute("UPDATE ops.jobs SET status='running', worker_id=%s WHERE id=%s", (cfg.worker_id, job_id))
    script = (
        "import sys\n"
        "print('line one')\n"
        'print(\'@progress {"phase": "half", "done": 1}\')\n'
        "print('oops', file=sys.stderr)\n"
        'print(\'@result {"item_ids": ["FR_x_2025"]}\')\n'
    )
    outcome = runner._run_subprocess(conn, cfg, job_id, "workflow", [sys.executable, "-c", script], tmp_path, None)
    assert outcome.status == "succeeded"
    assert outcome.result == {"item_ids": ["FR_x_2025"]}
    events = db.events_after(conn, job_id, 0)
    by_stream = {}
    for event in events:
        by_stream.setdefault(event["stream"], []).append(event["line"])
    assert "line one" in by_stream["stdout"]
    assert not any(line.startswith("@result") for line in by_stream["stdout"])
    assert by_stream["stderr"] == ["oops"]
    assert by_stream["progress"] == ['@progress {"phase": "half", "done": 1}']
    assert db.get_job(conn, job_id)["progress"] == {"phase": "half", "done": 1}
    assert any("exit code 0" in line for line in by_stream["system"])


def test_failed_subprocess_reports_the_stderr_tail(conn, cfg: WorkerConfig, tmp_path: Path) -> None:
    job_id = client.submit(conn, "impact", {})
    script = "import sys\nprint('boom', file=sys.stderr)\nsys.exit(3)\n"
    outcome = runner._run_subprocess(conn, cfg, job_id, "impact", [sys.executable, "-c", script], tmp_path, None)
    assert outcome.status == "failed" and outcome.error == "boom"


def test_cancel_terminates_a_running_subprocess(conn, cfg: WorkerConfig, tmp_path: Path) -> None:
    job_id = client.submit(conn, "impact", {})
    conn.execute("UPDATE ops.jobs SET status='running', worker_id=%s WHERE id=%s", (cfg.worker_id, job_id))

    def request_cancel_soon() -> None:
        time.sleep(0.5)
        with db.connect(DATABASE_URL) as other:
            client.cancel(other, job_id)

    threading.Thread(target=request_cancel_soon, daemon=True).start()
    started = time.monotonic()
    outcome = runner._run_subprocess(
        conn, cfg, job_id, "impact", [sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, None
    )
    assert outcome.status == "cancelled"
    assert time.monotonic() - started < 15


@pytest.mark.skipif(os.name != "posix", reason="process groups are POSIX")
def test_cancel_also_stops_what_the_job_started(conn, cfg: WorkerConfig, tmp_path: Path) -> None:
    """The scout's ingest and embeddings build are grandchildren of the job (D11)."""
    job_id = client.submit(conn, "impact", {})
    conn.execute("UPDATE ops.jobs SET status='running', worker_id=%s WHERE id=%s", (cfg.worker_id, job_id))
    pid_file = tmp_path / "grandchild.pid"
    script = (
        "import subprocess, sys, time\n"
        "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'],"
        " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
        f"open({str(pid_file)!r}, 'w').write(str(g.pid))\n"
        "time.sleep(60)\n"
    )

    def request_cancel_soon() -> None:
        time.sleep(1.0)
        with db.connect(DATABASE_URL) as other:
            client.cancel(other, job_id)

    threading.Thread(target=request_cancel_soon, daemon=True).start()
    outcome = runner._run_subprocess(conn, cfg, job_id, "impact", [sys.executable, "-c", script], tmp_path, None)
    assert outcome.status == "cancelled"
    grandchild = int(pid_file.read_text())
    for _ in range(50):
        try:
            os.kill(grandchild, 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        os.kill(grandchild, 9)
        raise AssertionError("the grandchild survived the cancel")


def test_singleton_types_run_one_at_a_time(conn) -> None:
    """A second embed waits while one runs; other types are claimed past it."""
    first = client.submit(conn, "embed", {}, priority=10)
    second = client.submit(conn, "embed", {}, priority=10)
    impact = client.submit(conn, "impact", {"zone": "EEE"}, priority=0)
    kwargs = {"exclude_types": jobs.IN_PROCESS_JOB_TYPES, "singleton_types": jobs.SINGLETON_JOB_TYPES}
    assert db.claim_job(conn, "pytest-worker", **kwargs)["id"] == first
    assert db.claim_job(conn, "pytest-worker", **kwargs)["id"] == impact  # second embed held back
    assert db.claim_job(conn, "pytest-worker", **kwargs) is None
    db.finish_job(conn, first, "succeeded")
    assert db.claim_job(conn, "pytest-worker", **kwargs)["id"] == second
    for job_id in (second, impact):
        db.finish_job(conn, job_id, "cancelled")


# ---------------------------------------------------------- LLM settings ----

#: Keys and values both sides must judge alike (ops.llm_setting_problem vs settings.override_problem).
SETTING_CASES = [
    ("WORKFLOW_MODEL", "jrc/gpt-6.1-sol"),
    ("WORKFLOW_MODEL", "gpt-4"),
    ("WORKFLOW_MODEL", None),
    ("WORKFLOW_CRITIQUE_MODEL", "openrouter/vendor/model"),
    ("WORKER_MODELS", "jrc/a, openrouter/x/y,"),
    ("WORKER_MODELS", "jrc/a,not a model"),
    ("EVAL_BUILDER_MODEL", "jrc/a\nANTHROPIC_API_KEY=x"),
    ("LOCAL_GPU_LLM_BASE_URL", "http://gpu-box:8000/v1"),
    ("LOCAL_LLM_BASE_URL", "http://user:pw@host/v1"),
    ("LOCAL_LLM_BASE_URL", "ftp://host"),
    ("LOCAL_LLM_MAX_RETRIES", "3"),
    ("LOCAL_LLM_MAX_RETRIES", "ten"),
    ("LOCAL_LLM_RESPONSES_MODELS", "^gpt-"),
    ("JRC_LLM_API_KEY", "x"),
    ("ANTHROPIC_API_KEY", "x"),
    ("OPENAI_LLM_BASE_URL", "http://x"),
    ("WORKER_CONCURRENCY", "9"),
    ("PATH", "/tmp"),
]


@pytest.fixture
def tx():
    """A connection whose work is rolled back: the schema and the settings never persist,
    so a running worker never sees them."""
    connection = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    try:
        connection.execute(db.SCHEMA_SQL.read_text(encoding="utf-8"))
        connection.execute("DELETE FROM ops.llm_settings")
        yield connection
    finally:
        connection.rollback()
        connection.close()


def test_the_database_and_the_worker_judge_llm_settings_alike(tx) -> None:
    from nomergon.settings import override_problem

    for key, value in SETTING_CASES:
        sql = tx.execute("SELECT ops.llm_setting_problem(%s, %s) AS p", (key, value)).fetchone()["p"]
        assert sql == override_problem(key, value), (key, value)


def test_llm_settings_are_saved_together_audited_and_read_by_the_worker(tx) -> None:
    saved = tx.execute(
        "SELECT ops.set_llm_settings(%s) AS s",
        (Jsonb({"WORKFLOW_MODEL": "mock/extractor", "LOCAL_LLM_BASE_URL": "http://h:1/v1"}),),
    ).fetchone()["s"]
    assert saved == {"WORKFLOW_MODEL": "mock/extractor", "LOCAL_LLM_BASE_URL": "http://h:1/v1"}
    assert db.llm_overrides(tx) == saved
    # null and '' go back to the .env; an unchanged value is not audited again
    tx.execute(
        "SELECT ops.set_llm_settings(%s)",
        (Jsonb({"WORKFLOW_MODEL": None, "LOCAL_LLM_BASE_URL": "http://h:1/v1"}),),
    )
    assert db.llm_overrides(tx) == {"LOCAL_LLM_BASE_URL": "http://h:1/v1"}
    changes = tx.execute(
        "SELECT key, old_value, new_value FROM ops.llm_setting_changes"
        " WHERE changed_at = now() ORDER BY id"  # now() = this transaction's
    ).fetchall()
    assert [(c["key"], c["old_value"], c["new_value"]) for c in changes] == [
        ("WORKFLOW_MODEL", None, "mock/extractor"),
        ("LOCAL_LLM_BASE_URL", None, "http://h:1/v1"),
        ("WORKFLOW_MODEL", "mock/extractor", None),
    ]


def test_one_bad_llm_setting_refuses_the_whole_set(tx) -> None:
    tx.execute("SAVEPOINT before")
    with pytest.raises(psycopg.errors.RaiseException, match="JRC_LLM_API_KEY"):
        tx.execute("SELECT ops.set_llm_settings(%s)", (Jsonb({"WORKFLOW_MODEL": "mock/x", "JRC_LLM_API_KEY": "k"}),))
    tx.execute("ROLLBACK TO SAVEPOINT before")
    assert db.llm_overrides(tx) == {}
