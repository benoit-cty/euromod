"""The .env re-read while the worker runs: what follows the file, what does not."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from nomergon import runner, worker
from nomergon.config import WorkerConfig
from nomergon.settings import (
    SettingsFile,
    apply_overrides,
    keyed_endpoints,
    overridable_from,
    override_problem,
    restart_only,
)

ENV_FILE = """\
WORKFLOW_MODEL=jrc/gpt-6.1-sol
WORKER_MODELS=jrc/qwen3.8-27b-fp8
JRC_LLM_BASE_URL=https://gateway.invalid/v1
PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006
WORKER_CONCURRENCY=3
OLD_SETTING=gone-soon
"""

#: What the container started with: env_file, then the compose `environment:` on top.
STARTED_WITH = {
    "WORKFLOW_MODEL": "jrc/gpt-6.1-sol",
    "WORKER_MODELS": "jrc/qwen3.8-27b-fp8",
    "JRC_LLM_BASE_URL": "https://gateway.invalid/v1",
    "PHOENIX_COLLECTOR_ENDPOINT": "http://phoenix:6006",
    "WORKER_CONCURRENCY": "3",
    "OLD_SETTING": "gone-soon",
    "PATH": "/usr/bin",
}


def _write(path: Path, text: str) -> None:
    """Edit in place, as an editor does; and move the clock so the change is seen."""
    with path.open("w") as fh:
        fh.write(text)
    stat = path.stat()
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))


def _settings(tmp_path: Path) -> tuple[Path, SettingsFile]:
    path = tmp_path / ".env"
    _write(path, ENV_FILE)
    return path, SettingsFile(path, STARTED_WITH)


def test_a_key_added_to_the_file_reaches_the_next_job(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    assert settings.apply(STARTED_WITH)["WORKER_MODELS"] == "jrc/qwen3.8-27b-fp8"
    _write(path, ENV_FILE + "ANTHROPIC_API_KEY=sk-test\nWORKER_MODELS=anthropic/claude-haiku-5-5\n")
    env = settings.apply(STARTED_WITH)
    assert env["ANTHROPIC_API_KEY"] == "sk-test"
    assert env["WORKER_MODELS"] == "anthropic/claude-haiku-5-5"


def test_the_containers_own_settings_keep_winning(tmp_path: Path) -> None:
    """compose points Phoenix at the `phoenix` service; .env says localhost."""
    path, settings = _settings(tmp_path)
    _write(path, ENV_FILE.replace("6006", "6007"))
    assert settings.apply(STARTED_WITH)["PHOENIX_COLLECTOR_ENDPOINT"] == "http://phoenix:6006"


def test_a_setting_of_the_worker_process_waits_for_a_restart(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    _write(path, ENV_FILE.replace("WORKER_CONCURRENCY=3", "WORKER_CONCURRENCY=6"))
    assert settings.apply(STARTED_WITH)["WORKER_CONCURRENCY"] == "3"
    assert restart_only("WORKER_DOCUMENT_DIR") and restart_only("WORKFLOW_DATABASE_URL")
    assert not restart_only("WORKER_MODELS") and not restart_only("ANTHROPIC_API_KEY")


def test_a_key_removed_from_the_file_is_gone_for_the_next_job(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    _write(path, ENV_FILE.replace("OLD_SETTING=gone-soon\n", ""))
    env = settings.apply(STARTED_WITH)
    assert "OLD_SETTING" not in env and env["PATH"] == "/usr/bin"


def test_an_unchanged_file_is_not_re_read(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    assert settings.refresh() is False
    _write(path, ENV_FILE)  # touched, same content
    assert settings.refresh() is False


def test_the_job_environment_follows_the_file(tmp_path: Path, monkeypatch) -> None:
    path, settings = _settings(tmp_path)
    monkeypatch.setattr(os, "environ", dict(STARTED_WITH))
    cfg = WorkerConfig(repo_root=tmp_path, models=["jrc/gpt-6.1-sol"], settings=settings)
    _write(path, ENV_FILE + "EVAL_CRITIQUE_MODEL=jrc/gpt-6.1-sol\n")
    env = runner.job_environment(cfg, 7)
    assert env["EVAL_CRITIQUE_MODEL"] == "jrc/gpt-6.1-sol"
    assert env["WORKER_JOB_ID"] == "7" and env["WORKFLOW_ENCODER"] == "db"


class _Conn:
    closed = False


def _fake_db(monkeypatch, overrides: dict[str, str]) -> tuple[list[list[str]], list[dict]]:
    """publish_* recorded, ops.llm_settings read from `overrides` (mutable)."""
    published: list[list[str]] = []
    documents: list[dict] = []
    monkeypatch.setattr(
        worker.db, "publish_models", lambda conn, wid, models, emb, problems=None: published.append(list(models))
    )
    monkeypatch.setattr(worker.db, "publish_llm_settings", lambda conn, wid, doc: documents.append(doc))
    monkeypatch.setattr(worker.db, "llm_overrides", lambda conn: dict(overrides))
    return published, documents


def test_the_pickers_get_the_new_models_without_a_restart(tmp_path: Path, monkeypatch) -> None:
    path, settings = _settings(tmp_path)
    monkeypatch.setattr(os, "environ", dict(STARTED_WITH))
    cfg = WorkerConfig(repo_root=tmp_path, models=["jrc/gpt-6.1-sol", "jrc/qwen3.8-27b-fp8"], settings=settings)
    published, _ = _fake_db(monkeypatch, {})
    worker._follow_settings(cfg, _Conn())  # the first publish
    assert worker._follow_settings(cfg, _Conn()) is not None and len(published) == 1
    _write(
        path, ENV_FILE.replace("WORKER_MODELS=jrc/qwen3.8-27b-fp8", "WORKER_MODELS=jrc/qwen3.8-27b-fp8,mock/extractor")
    )
    worker._follow_settings(cfg, _Conn())
    assert published[-1] == ["jrc/gpt-6.1-sol", "jrc/qwen3.8-27b-fp8", "mock/extractor"]
    assert cfg.models == published[-1]


# ------------------------------------------------------- app overrides ----


def test_an_app_setting_changes_the_default_model_of_the_next_job(tmp_path: Path, monkeypatch) -> None:
    _, settings = _settings(tmp_path)
    monkeypatch.setattr(os, "environ", dict(STARTED_WITH))
    cfg = WorkerConfig(repo_root=tmp_path, models=["jrc/gpt-6.1-sol"], settings=settings)
    overrides: dict[str, str] = {}
    published, documents = _fake_db(monkeypatch, overrides)
    worker._follow_settings(cfg, _Conn())
    assert published[-1] == ["jrc/gpt-6.1-sol", "jrc/qwen3.8-27b-fp8"]
    overrides.update({"WORKFLOW_MODEL": "mock/extractor", "WORKFLOW_CRITIQUE_MODEL": "jrc/gpt-6.1-sol"})
    worker._follow_settings(cfg, _Conn())
    assert published[-1] == ["mock/extractor", "jrc/qwen3.8-27b-fp8"]
    env = runner.job_environment(cfg, 9)
    assert env["WORKFLOW_MODEL"] == "mock/extractor" and env["WORKFLOW_CRITIQUE_MODEL"] == "jrc/gpt-6.1-sol"
    # the dialog sees what the .env says underneath
    assert documents[-1]["file"]["WORKFLOW_MODEL"] == "jrc/gpt-6.1-sol"
    overrides.clear()  # back to the .env
    worker._follow_settings(cfg, _Conn())
    assert published[-1] == ["jrc/gpt-6.1-sol", "jrc/qwen3.8-27b-fp8"]
    assert runner.job_environment(cfg, 10)["WORKFLOW_MODEL"] == "jrc/gpt-6.1-sol"


def test_an_endpoint_declared_from_the_app_reaches_the_job(tmp_path: Path, monkeypatch) -> None:
    _, settings = _settings(tmp_path)
    monkeypatch.setattr(os, "environ", dict(STARTED_WITH))
    cfg = WorkerConfig(repo_root=tmp_path, models=["jrc/gpt-6.1-sol"], settings=settings)
    overrides = {"LOCAL_LLM_BASE_URL": "http://gpu-box:8000/v1", "WORKER_MODELS": "local/llama-4-scout"}
    published, documents = _fake_db(monkeypatch, overrides)
    worker._follow_settings(cfg, _Conn())
    assert published[-1] == ["jrc/gpt-6.1-sol", "local/llama-4-scout"]
    assert runner.job_environment(cfg, 3)["LOCAL_LLM_BASE_URL"] == "http://gpu-box:8000/v1"
    assert documents[-1]["ignored"] == {}


def test_the_address_of_an_endpoint_whose_key_is_in_the_env_stays_the_envs() -> None:
    """Otherwise anyone with a login could send the gateway's key to their own server."""
    env = {"JRC_LLM_BASE_URL": "https://gateway.invalid/v1", "JRC_LLM_API_KEY": "secret"}
    out, ignored = apply_overrides(env, {"JRC_LLM_BASE_URL": "https://elsewhere.invalid/v1"})
    assert out["JRC_LLM_BASE_URL"] == "https://gateway.invalid/v1"
    assert "key" in ignored["JRC_LLM_BASE_URL"]
    # its routing is not a secret
    out, ignored = apply_overrides(env, {"JRC_LLM_RESPONSES_MODELS": "^gpt-"})
    assert out["JRC_LLM_RESPONSES_MODELS"] == "^gpt-" and not ignored


def test_a_key_or_a_worker_setting_is_never_taken_from_the_table() -> None:
    env = {"PATH": "/usr/bin"}
    bad = {
        "JRC_LLM_API_KEY": "stolen",
        "ANTHROPIC_API_KEY": "x",
        "AZURE_OPENAI_ENDPOINT": "https://evil.invalid",
        "OPENAI_LLM_BASE_URL": "https://evil.invalid",
        "WORKER_CONCURRENCY": "50",
        "PATH": "/tmp",
        "LOCAL_LLM_BASE_URL": "http://user:pw@host/v1",
        "WORKFLOW_MODEL": "gpt-4",
        "WORKER_MODELS": "jrc/a,not a model",
        "EVAL_BUILDER_MODEL": "jrc/a\nANTHROPIC_API_KEY=x",
    }
    out, ignored = apply_overrides(env, bad)
    assert out == env and set(ignored) == set(bad)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("WORKFLOW_MODEL", "jrc/gpt-6.1-sol"),
        ("WORKFLOW_MODEL", None),
        ("WORKER_MODELS", "jrc/a, openrouter/vendor/model,"),
        ("EUROMOD_TRANSLATE_MODEL", "azure_openai/gpt-5.6-luna"),
        ("LOCAL_GPU_LLM_BASE_URL", "http://gpu-box.jrc:8000/v1"),
        ("LOCAL_LLM_MAX_RETRIES", "3"),
        ("LOCAL_LLM_RESPONSES_MODELS", "^gpt-(?!oss)"),
    ],
)
def test_what_the_app_may_set(key: str, value: str | None) -> None:
    assert override_problem(key, value) is None


def test_the_dialog_sees_the_env_settings_but_no_key_and_no_password() -> None:
    env = {
        "WORKFLOW_MODEL": "jrc/gpt-6.1-sol",
        "JRC_LLM_BASE_URL": "https://bob:pw@gateway.invalid/v1",
        "JRC_LLM_API_KEY": "secret",
        "ANTHROPIC_API_KEY": "secret",
        "WORKER_CONCURRENCY": "3",
    }
    assert overridable_from(env) == {
        "JRC_LLM_BASE_URL": "https://bob:***@gateway.invalid/v1",
        "WORKFLOW_MODEL": "jrc/gpt-6.1-sol",
    }
    assert keyed_endpoints(env) == ["jrc"]
