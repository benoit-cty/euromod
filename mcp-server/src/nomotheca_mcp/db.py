"""Whose database session a tool call runs in.

The server holds no credential of its own over HTTP. Every call opens its
PostgreSQL session with the login the caller sent (`Authorization: Basic`), so
the database enforces that analyst's rights and stamps their name on what they
submit (`submitted_by`, `session_user`) — the rule of the review UI, whose one
credential is the analyst's own login (ADR 0004).

Over stdio there is one user, the person who started the process: the login is
the one in `NOMOS_DATABASE_URL` (or `DATABASE_URL`).
"""

from __future__ import annotations

import base64
import binascii
import os
from collections.abc import Mapping
from dataclasses import dataclass

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

DEFAULT_DATABASE_URL = "postgresql://jrc:jrc@localhost:5434/legislation"
STATEMENT_TIMEOUT_MS = 30_000


class UserError(Exception):
    """A problem the person using the tool can act on; the message is shown to them."""


def database_url() -> str:
    return os.getenv("NOMOS_DATABASE_URL") or os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL


def basic_credentials(headers: Mapping[str, str]) -> tuple[str, str] | None:
    """(login, password) of an `Authorization: Basic` header, else None."""
    value = next((v for k, v in headers.items() if k.lower() == "authorization"), "")
    scheme, _, encoded = value.partition(" ")
    if scheme.lower() != "basic" or not encoded.strip():
        return None
    try:
        decoded = base64.b64decode(encoded.strip(), validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        return None
    user, separator, password = decoded.partition(":")
    return (user, password) if separator and user else None


@dataclass(frozen=True)
class Login:
    """One analyst's way into the database."""

    conninfo: str
    user: str

    def connect(self, *, read_only: bool) -> psycopg.Connection:
        """A session under this login; `read_only` sessions cannot write at all.

        The writing session is autocommit, as the encode job needs: the worker
        must see the row at once.
        """
        options = f"-c statement_timeout={STATEMENT_TIMEOUT_MS}"
        if read_only:
            options += " -c default_transaction_read_only=on"
        try:
            return psycopg.connect(
                self.conninfo,
                autocommit=not read_only,
                connect_timeout=10,
                options=options,
                application_name="nomos-mcp",
            )
        except psycopg.OperationalError as exc:
            text = str(exc).strip().splitlines()[-1] if str(exc).strip() else exc.__class__.__name__
            raise UserError(f"could not open a database session as {self.user!r}: {text}") from exc


def login_for(headers: Mapping[str, str] | None, *, http: bool) -> Login:
    """The login a call runs under.

    Over HTTP only the caller's own login is ever used: the server's address
    comes from its configuration, the user and password from the request, and
    a request without them is refused rather than served under another name.
    """
    url = database_url()
    if not http:
        user = conninfo_to_dict(url).get("user") or os.getenv("PGUSER") or "postgres"
        return Login(url, str(user))
    credentials = basic_credentials(headers or {})
    if credentials is None:
        raise UserError(
            "this server needs your own Nómos database login: configure the MCP client to send the header "
            "'Authorization: Basic <base64 of login:password>'"
        )
    user, password = credentials
    address = {k: v for k, v in conninfo_to_dict(url).items() if k not in ("user", "password")}
    return Login(make_conninfo(**address, user=user, password=password), user)
