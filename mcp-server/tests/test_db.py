"""Whose login a call runs under (db.py): the caller's over HTTP, never the server's."""

from __future__ import annotations

import base64

import pytest
from nomotheca_mcp.db import UserError, basic_credentials, login_for
from psycopg.conninfo import conninfo_to_dict


def _basic(user: str, password: str) -> dict[str, str]:
    return {"authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}


def test_basic_credentials_reads_the_header_whatever_its_case() -> None:
    assert basic_credentials({"Authorization": _basic("alice", "s3:cret")["authorization"]}) == ("alice", "s3:cret")
    assert basic_credentials(_basic("élodie", "pä55")) == ("élodie", "pä55")


@pytest.mark.parametrize(
    "headers",
    [{}, {"authorization": "Bearer abc"}, {"authorization": "Basic not-base64!"}, _basic("", "password")],
)
def test_anything_else_is_no_login(headers: dict[str, str]) -> None:
    assert basic_credentials(headers) is None


def test_over_http_the_session_is_the_callers_at_the_servers_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NOMOS_DATABASE_URL", "postgresql://server_login:server_pw@db.example:5432/nomos")
    login = login_for(_basic("alice", "her password"), http=True)
    info = conninfo_to_dict(login.conninfo)
    assert login.user == "alice"
    assert (info["host"], info["port"], info["dbname"]) == ("db.example", "5432", "nomos")
    assert (info["user"], info["password"]) == ("alice", "her password")
    assert "server_pw" not in login.conninfo


def test_over_http_a_call_without_a_login_is_refused_not_served_as_the_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NOMOS_DATABASE_URL", "postgresql://server_login:server_pw@db.example:5432/nomos")
    with pytest.raises(UserError, match="your own Nómos database login"):
        login_for({}, http=True)


def test_over_stdio_the_login_is_the_configured_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NOMOS_DATABASE_URL", "postgresql://alice:pw@db.example:5432/nomos")
    login = login_for(None, http=False)
    assert login.user == "alice"
    assert login.conninfo == "postgresql://alice:pw@db.example:5432/nomos"
