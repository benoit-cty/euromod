"""An external assistant's finding as a queue proposal (external.py).

Needs the dev Postgres with the params schema and at least one citable chunk;
skipped when it is not reachable. No model is involved.
"""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime

import psycopg
import pytest
from nomoscope_workflow import external, queue_store
from nomoscope_workflow.external import ExternalFinding, FindingRefused
from nomoscope_workflow.schema import (
    ItemStatus,
    ParameterInformation,
    ParameterRecord,
    ParameterValue,
    ReviewItem,
    Routing,
)

DATABASE_URL = os.environ.get("WORKFLOW_DATABASE_URL", "postgresql://jrc:jrc@localhost:5434/legislation")


@pytest.fixture(scope="module")
def conn():
    try:
        connection = psycopg.connect(DATABASE_URL, connect_timeout=3)
        ok = connection.execute("SELECT to_regprocedure('params.submit_external_finding(jsonb, text)')").fetchone()[0]
    except Exception as exc:  # pragma: no cover - environment-dependent
        pytest.skip(f"dev Postgres not reachable ({exc.__class__.__name__}: {exc})")
    if not ok:
        pytest.skip("params.submit_external_finding missing — run `make upgrade`")
    yield connection
    connection.close()


def _chunk(conn, trust: str) -> tuple[str, str]:
    """(chunk id, a quote of it) for a chunk of the given trust class."""
    row = conn.execute(
        """
        SELECT c.id::text, c.content FROM chunks c
        JOIN unit_texts t ON t.id = c.unit_text_id
        JOIN legal_unit_versions v ON v.id = t.version_id
        JOIN legal_units u ON u.id = v.legal_unit_id
        JOIN instruments i ON i.id = u.instrument_id
        WHERE i.source_trust_class = %s AND length(c.content) > 80
        LIMIT 1
        """,
        (trust,),
    ).fetchone()
    conn.rollback()
    if row is None:
        pytest.skip(f"no {trust} chunk in the corpus")
    return row[0], row[1][10:70]


@pytest.fixture
def target(conn, monkeypatch):
    """A scratch parameter held at 0.45 since 2024; its rows are deleted afterwards."""
    name = f"euromod://FR/test_external/def_const/$x_{uuid.uuid4().hex[:8]}"
    record = ParameterRecord(
        information=ParameterInformation(country="FR", model_target=name, value_type="scalar", unit="/1"),
        values=[ParameterValue(value=0.45, valid_from=date(2024, 1, 1))],
    )
    monkeypatch.setattr(external, "load_target", lambda _conn, _target: record)
    yield name
    conn.rollback()
    conn.execute("DELETE FROM params.external_findings WHERE model_target = %s", (name,))
    conn.execute("DELETE FROM params.review_queue WHERE model_target = %s", (name,))
    conn.commit()


def _finding(chunk_id: str, quote: str, value: float = 0.5) -> ExternalFinding:
    return ExternalFinding(
        value=value, valid_from=date(2025, 1, 1), chunk_id=chunk_id, supporting_extract=quote, assistant="test"
    )


def _queued(conn, item_id: str) -> ReviewItem:
    status, item = conn.execute(
        "SELECT status, item FROM params.review_queue WHERE item_id = %s", (item_id,)
    ).fetchone()
    return queue_store._from_row(status, item)


def test_a_finding_becomes_a_pending_proposal_under_the_login(conn, target):
    chunk_id, quote = _chunk(conn, "evidence")
    item = external.submit(conn, target, 2025, _finding(chunk_id, quote))

    queued = _queued(conn, item.id)
    assert queued.status == ItemStatus.PENDING
    assert queued.routing == Routing.CHANGED
    assert queued.proposed_value.value == 0.5
    assert queued.proposed_value.lineage.proposed_by == "external_assistant"
    assert queued.proposed_value.references[0].jrc_database_id == chunk_id
    assert queued.critique.citation_verified
    assert queued.critique.issues[0] == external.NOT_REVIEWED_NOTE
    # what the EUROMOD export reads on Accept
    assert queued.proposed_record.values[-1].value == 0.5
    assert queued.external_finding["submitted_by"] == conn.execute("SELECT session_user").fetchone()[0]
    audit = conn.execute(
        "SELECT submitted_by, run_id FROM params.external_findings WHERE item_id = %s", (item.id,)
    ).fetchall()
    conn.rollback()
    assert audit == [(queued.external_finding["submitted_by"], item.run_id)]


def test_the_held_value_is_a_confirmation(conn, target):
    chunk_id, quote = _chunk(conn, "evidence")
    item = external.build_item(conn, target, 2025, _finding(chunk_id, quote, value=0.45))
    assert item.routing == Routing.UNCHANGED
    assert item.proposed_value.valid_from == date(2024, 1, 1)


def test_a_quote_that_is_not_in_the_chunk_is_refused(conn, target):
    chunk_id, _ = _chunk(conn, "evidence")
    with pytest.raises(FindingRefused, match="not found word for word"):
        external.build_item(conn, target, 2025, _finding(chunk_id, "le taux est fixé à 50 % zzz-not-in-any-law"))


def test_a_country_report_is_never_evidence(conn, target):
    chunk_id, quote = _chunk(conn, "context")
    with pytest.raises(FindingRefused, match="Country Report"):
        external.build_item(conn, target, 2025, _finding(chunk_id, quote))


def test_a_decided_item_is_not_replaced(conn, target):
    chunk_id, quote = _chunk(conn, "evidence")
    item = external.submit(conn, target, 2025, _finding(chunk_id, quote))
    conn.execute("UPDATE params.review_queue SET status = 'accepted' WHERE item_id = %s", (item.id,))
    conn.commit()
    with pytest.raises(FindingRefused, match="already reviewed"):
        external.submit(conn, target, 2025, _finding(chunk_id, quote, value=0.6))
    assert _queued(conn, item.id).proposed_value.value == 0.5
    conn.rollback()


def test_the_function_refuses_what_the_builder_would_not_write(conn, target):
    chunk_id, quote = _chunk(conn, "evidence")
    item = external.build_item(conn, target, 2025, _finding(chunk_id, quote))
    as_pipeline = item.model_dump(mode="json")
    as_pipeline["proposed_value"]["lineage"]["proposed_by"] = "pipeline"
    other_key = item.model_dump(mode="json") | {"id": "fr_some_other_parameter_2025"}
    stale = item.model_dump(mode="json")
    for payload, replaces, message in [
        (as_pipeline, None, "external assistant"),
        (other_key, None, "not the id"),
        (stale, "a-run-that-is-not-queued", "changed since it was read"),
    ]:
        with pytest.raises(psycopg.errors.RaiseException, match=message):
            conn.execute(
                "SELECT params.submit_external_finding(%s::jsonb, %s)", (psycopg.types.json.Jsonb(payload), replaces)
            )
        conn.rollback()


def test_a_rerun_does_not_replace_a_pending_finding(conn, target):
    chunk_id, quote = _chunk(conn, "evidence")
    item = external.submit(conn, target, 2025, _finding(chunk_id, quote))
    rerun = item.model_copy(
        update={
            "run_id": "run-2",
            "routing": Routing.NOT_FOUND,
            "external_finding": None,
            "created_at": datetime.now(UTC),
        }
    )
    assert queue_store.write_item(conn, rerun) is False
    assert _queued(conn, item.id).run_id == item.run_id
    assert queue_store.write_item(conn, rerun, force=True) is True
    conn.rollback()
