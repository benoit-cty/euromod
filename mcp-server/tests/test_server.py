"""The MCP tool surface (server.py).

The first tests need nothing; the ones marked live need the dev Postgres with
the params schema (`make upgrade`) and skip themselves without it.
"""

from __future__ import annotations

import os
import uuid
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import anyio
import psycopg
import pytest
from mcp.server.mcpserver.exceptions import ToolError
from nomotheca_mcp import server
from nomotheca_mcp.db import Login

DATABASE_URL = (
    os.getenv("NOMOS_DATABASE_URL") or os.getenv("DATABASE_URL") or "postgresql://jrc:jrc@localhost:5434/legislation"
)


def _fake_login() -> MagicMock:
    login = MagicMock(spec=Login)
    login.connect.return_value.__enter__.return_value = MagicMock()
    return login


def test_full_text_search_asks_the_worker_nothing() -> None:
    with (
        patch.object(server, "_login", return_value=_fake_login()),
        patch.object(server, "default_model_id", return_value=1),
        patch.object(server, "search", return_value=[]),
        patch.object(server.QueryEncoder, "encode_literal") as encode,
    ):
        result = server.search_legislation("income tax", mode="full_text")

    encode.assert_not_called()
    assert result["result_count"] == 0
    assert result["model_id"] is None


def test_vector_search_encodes_with_the_default_model_under_the_callers_login() -> None:
    login = _fake_login()
    with (
        patch.object(server, "_login", return_value=login),
        patch.object(server, "default_model_id", return_value=5),
        patch.object(server, "search", return_value=[]) as search,
        patch.object(server.QueryEncoder, "encode_literal", return_value="[0]") as encode,
    ):
        result = server.search_legislation("income tax", mode="vector", country=" fr ")

    encode.assert_called_once_with("income tax", 5)
    assert search.call_args.kwargs["model_id"] == 5
    assert search.call_args.kwargs["country"] == "FR"
    assert result["model_id"] == 5


def test_a_refusal_reaches_the_model_as_a_tool_error_with_its_message() -> None:
    with patch.object(server, "_login", return_value=_fake_login()), pytest.raises(ToolError, match="YYYY-MM-DD"):
        server.search_legislation("income tax", mode="full_text", as_of="1 July 2025")


def test_the_tools_and_the_prompt_are_registered() -> None:
    async def names() -> tuple[set[str], set[str]]:
        return {t.name for t in await server.mcp.list_tools()}, {p.name for p in await server.mcp.list_prompts()}

    tools, prompts = anyio.run(names)
    assert tools == {
        "search_legislation",
        "get_legislation_chunk",
        "list_parameters",
        "get_research_prompt",
        "submit_finding",
        "check_source",
        "add_source",
        "ingest_status",
        "connection_status",
    }
    assert prompts == {"research_parameter"}


def test_over_http_a_request_without_a_login_gets_401() -> None:
    sent: list[dict] = []
    reached: list[str] = []

    async def app(scope, receive, send):
        reached.append(scope["path"])

    async def call(path: str, headers: list[tuple[bytes, bytes]]) -> None:
        scope = {"type": "http", "path": path, "method": "POST", "headers": headers}

        async def send(message: dict) -> None:
            sent.append(message)

        await server.RequireLogin(app)(scope, None, send)

    anyio.run(call, "/mcp", [])
    assert sent[0]["status"] == 401
    assert dict(sent[0]["headers"])[b"www-authenticate"].startswith(b"Basic")
    assert reached == []

    anyio.run(call, "/mcp", [(b"authorization", b"Basic YWxpY2U6cHc=")])
    anyio.run(call, "/healthz", [])
    assert reached == ["/mcp", "/healthz"]


def test_a_tool_called_over_http_without_a_login_never_uses_the_servers() -> None:
    ctx = SimpleNamespace(headers={"content-type": "application/json"})
    with pytest.raises(ToolError, match="your own Nómos database login"):
        server.connection_status(ctx=ctx)


# ------------------------------------------------------------------ live ----


@pytest.fixture(scope="module")
def conn():
    try:
        connection = psycopg.connect(DATABASE_URL, connect_timeout=3)
        ready = connection.execute(
            "SELECT to_regprocedure('params.submit_external_finding(jsonb, text)') IS NOT NULL "
            "AND EXISTS (SELECT 1 FROM params.parameters)"
        ).fetchone()[0]
    except Exception as exc:  # pragma: no cover - environment-dependent
        pytest.skip(f"dev Postgres not reachable ({exc.__class__.__name__})")
    if not ready:
        pytest.skip("params schema or parameters missing — run `make upgrade` and ingest-params")
    connection.rollback()
    yield connection
    connection.close()


def test_list_parameters_and_the_research_prompt(conn) -> None:
    country = conn.execute(
        "SELECT country FROM params.parameters GROUP BY 1 ORDER BY count(*) DESC LIMIT 1"
    ).fetchone()[0]
    conn.rollback()
    listed = server.list_parameters(country, limit=3)
    assert listed["returned"] == 3 and listed["total"] >= 3
    assert listed["system_year"] == listed["system_years"][-1]
    first = listed["parameters"][0]
    assert first["model_target"].startswith("euromod://")

    brief = server.get_research_prompt(first["model_target"], listed["system_year"])
    assert f"EUROMOD id: {first['model_target']}" in brief["prompt"]
    assert "## You are connected to Nómos" in brief["prompt"]

    with pytest.raises(ToolError, match="unknown parameter"):
        server.get_research_prompt("euromod://FR/nope/def_const/$nope", 2025)
    with pytest.raises(ToolError, match="review must be one of"):
        server.list_parameters(country, review="anything")


def test_submit_finding_queues_a_pending_proposal_and_refuses_a_misquote(conn, monkeypatch) -> None:
    from nomoscope_workflow import external
    from nomoscope_workflow.schema import ParameterInformation, ParameterRecord, ParameterValue

    row = conn.execute(
        """
        SELECT c.id::text, c.content FROM chunks c
        JOIN unit_texts t ON t.id = c.unit_text_id
        JOIN legal_unit_versions v ON v.id = t.version_id
        JOIN legal_units u ON u.id = v.legal_unit_id
        JOIN instruments i ON i.id = u.instrument_id
        WHERE i.source_trust_class = 'evidence' AND length(c.content) > 80 LIMIT 1
        """
    ).fetchone()
    conn.rollback()
    if row is None:
        pytest.skip("no evidence chunk in the corpus")
    chunk_id, content = row
    target = f"euromod://FR/test_mcp/def_const/$m_{uuid.uuid4().hex[:8]}"
    record = ParameterRecord(
        information=ParameterInformation(country="FR", model_target=target, value_type="scalar", unit="currency"),
        values=[ParameterValue(value=100.0, valid_from=date(2024, 1, 1))],
    )
    monkeypatch.setattr(external, "load_target", lambda _conn, _target: record)
    try:
        with pytest.raises(ToolError, match="not found word for word"):
            server.submit_finding(target, 2025, "2025-01-01", chunk_id, "a sentence no law contains zzz", value=120)
        with pytest.raises(ToolError, match="either value"):
            server.submit_finding(target, 2025, "2025-01-01", chunk_id, content[10:70])

        result = server.submit_finding(
            target, 2025, "2025-01-01", chunk_id, content[10:70], value=120, note="test", assistant="pytest"
        )
        assert result["submitted"] and result["status"] == "pending" and result["routing"] == "changed"
        assert (result["held_value"], result["proposed_value"]) == (100.0, 120.0)
        status, item = conn.execute(
            "SELECT status, item FROM params.review_queue WHERE item_id = %s", (result["item_id"],)
        ).fetchone()
        assert status == "pending"
        assert item["external_finding"]["submitted_by"] == result["submitted_by"]
        assert item["external_finding"]["assistant"] == "pytest"
    finally:
        conn.rollback()
        conn.execute("DELETE FROM params.external_findings WHERE model_target = %s", (target,))
        conn.execute("DELETE FROM params.review_queue WHERE model_target = %s", (target,))
        conn.commit()
