"""Nómos MCP server: legislation search, parameters, research prompt, findings.

Four things an analyst's own assistant does through it:

- search the legislation corpus with the pipeline's hybrid search;
- list a country's EUROMOD parameters with what is held and what is reviewed;
- get the research prompt the review UI builds for one parameter;
- submit what it found as a proposal waiting for review, under the analyst's name.

Every call runs in a database session opened with the caller's own login
(`db.login_for`): the server decides nothing about rights, PostgreSQL does.
It loads no model and holds no model credential (ADR 0004).
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import sys
from collections.abc import Callable
from dataclasses import asdict
from datetime import date
from typing import Any, Literal

import psycopg
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from . import handoff, parameters
from . import ingest as ingest_jobs
from .db import Login, UserError, basic_credentials, login_for
from .encoder import EncoderUnavailable, QueryEncoder
from .search import default_model_id, search
from .search import get_chunk as fetch_chunk

VERSION = "2.0.0"
DEFAULT_HTTP_PORT = 8765

INSTRUCTIONS = (
    "Nómos holds the fiscal and social legislation of France (FR), Spain (ES, regions as ES-AR …), Ireland (IE), "
    "Lithuania (LT) and the Netherlands (NL) with dated versions, and the EUROMOD policy parameters those texts "
    "set. Use it to find the legal value of a parameter for a system year.\n"
    "- list_parameters(country) shows the parameters, the value EUROMOD holds and whether a review is waiting; "
    "review='not_found' lists those the Nómos pipeline could not settle.\n"
    "- get_research_prompt(model_target, year) returns the full brief for one parameter: read it before researching.\n"
    "- search_legislation finds the texts; pass as_of (YYYY-MM-DD) for the version in force that day, and search in "
    "the law's language as well as in English. Texts are a selection, not the whole statute book.\n"
    "- When you cite a text, link it: [citation](source_url), with the source_url of the result. If it is null, give "
    "the citation without a link; never write a URL yourself. The page may have changed since: content is what "
    "Nómos holds, validity the period it applies to.\n"
    "- submit_finding records a value you found as a proposal under the user's name. Ask the user before calling it. "
    "It needs a chunk_id from search_legislation and a quote copied exactly from that chunk's content; a human "
    "reviewer still accepts or rejects the proposal in the review application.\n"
    "- add_source(url) adds a text the library lacks: an act on an official portal, or a circular or other "
    "guidance document. Ask the user first; then ingest_status tells when it can be searched and cited.\n"
    "Country Reports and OpenFisca are never evidence. If you cannot quote a text stating the value, say so."
)

mcp = MCPServer("Nómos", instructions=INSTRUCTIONS, version=VERSION, log_level=os.getenv("NOMOS_LOG_LEVEL", "WARNING"))

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


def _login(ctx: Context | None) -> Login:
    """The caller's login: from the request's header over HTTP, the process's own over stdio."""
    headers = ctx.headers if ctx is not None else None
    return login_for(headers, http=headers is not None)


def _user_errors(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Report a refusal the caller can act on as a tool error with its message."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except (UserError, EncoderUnavailable, ValueError) as exc:
            raise ToolError(str(exc)) from exc
        except psycopg.errors.InsufficientPrivilege as exc:
            raise ToolError(
                f"your database login may not do this ({exc.diag.message_primary}). Submitting a finding and "
                "reading parameters need a login in the nomos_reviewer group; a search-only login can only search."
            ) from exc
        except psycopg.Error as exc:
            raise ToolError(f"database error: {exc.diag.message_primary or exc}") from exc

    return wrapper


def _parse_date(value: str | None, name: str) -> date | None:
    if value is None or not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError(f"{name} must be a date written YYYY-MM-DD, got {value!r}") from exc


@mcp.tool(annotations=READ_ONLY)
@_user_errors
def search_legislation(
    query: str,
    mode: Literal["hybrid", "full_text", "vector"] = "hybrid",
    country: str | None = None,
    as_of: str | None = None,
    languages: list[str] | None = None,
    limit: int = 8,
    ctx: Context | None = None,
) -> dict:
    """Search citable fiscal legislation chunks.

    Use English queries freely: the embedding model is multilingual. Filters
    are applied before ranking; with ``as_of`` each article is searched in the
    version in force that day. Country Reports are never returned: they
    describe the EUROMOD model, not the law. Hybrid mode merges full-text and
    vector ranks with reciprocal rank fusion. Each result reports both
    component ranks and contributions so you can explain why it was
    retrieved. Omit languages to search every stored language; pass ["en"] to
    search English translations only, or a country's official language for
    authoritative text. A result's ``chunk_id`` and ``content`` are what
    ``submit_finding`` cites; ``source_url`` is the text's public page, to
    link when you name it (null when there is none).
    """
    login = _login(ctx)
    with login.connect(read_only=True) as conn:
        model_id = default_model_id(conn)
        query_vector = None
        if mode in {"hybrid", "vector"}:
            encoder = QueryEncoder(connect=lambda: login.connect(read_only=False))
            query_vector = encoder.encode_literal(query, model_id)
        hits = search(
            conn,
            query=query,
            mode=mode,
            query_vector=query_vector,
            country=country.strip().upper() if country and country.strip() else None,
            as_of=_parse_date(as_of, "as_of"),
            languages=languages,
            model_id=model_id,
            limit=limit,
        )
    return {
        "query": query,
        "mode": mode,
        "filters": {"country": country, "as_of": as_of, "languages": languages},
        "model_id": model_id if query_vector else None,
        "ranking": ("RRF(k=60) over full-text and vector ranks, vector top 3 guaranteed" if mode == "hybrid" else mode),
        "result_count": len(hits),
        "results": [asdict(hit) for hit in hits],
    }


@mcp.tool(annotations=READ_ONLY)
@_user_errors
def get_legislation_chunk(chunk_id: str, ctx: Context | None = None) -> dict:
    """Get an exact citable chunk and its provenance by its database UUID.

    Use it to copy a quote exactly before ``submit_finding``. ``source_url``
    is the text's public page, or null.
    """
    with _login(ctx).connect(read_only=True) as conn:
        hit = fetch_chunk(conn, chunk_id)
    if hit is None:
        raise ValueError(f"Chunk not found: {chunk_id}")
    return asdict(hit)


@mcp.tool(annotations=READ_ONLY)
@_user_errors
def list_parameters(
    country: str,
    year: int | None = None,
    query: str | None = None,
    policy: str | None = None,
    review: str | None = None,
    limit: int = 50,
    offset: int = 0,
    ctx: Context | None = None,
) -> dict:
    """List a country's EUROMOD parameters for one system year.

    Each parameter comes with the value EUROMOD holds (``held``, as EUROMOD
    writes it: ``11496#y``), its unit and the state of its review for that
    year. ``year`` defaults to the country's latest system year;
    ``system_years`` lists the others. ``query`` matches the name, the
    EUROMOD id, the policy and the English label and description. ``review``
    narrows the list: ``not_found`` or ``provisional`` (the pipeline could not
    settle it — the ones worth researching), ``never_run``, ``to_review``,
    ``reviewed``, or a routing (``changed``, ``unchanged``, ``new``).
    A parameter that is one band of a schedule lists it under ``schedules``:
    research the schedule as a whole with that ``group:…`` target.
    """
    with _login(ctx).connect(read_only=True) as conn:
        return parameters.list_parameters(
            conn, country=country, year=year, query=query, policy=policy, review=review, limit=limit, offset=offset
        )


def research_prompt(login: Login, model_target: str, year: int) -> dict:
    """The research brief of one parameter and system year, with its review state."""
    with login.connect(read_only=True) as conn:
        context = parameters.parameter_context(conn, model_target)
        if not context["parameters"]:
            raise ValueError(
                f"unknown parameter {model_target!r}: use a model_target from list_parameters "
                "(euromod://… or group:<id>)"
            )
        item = parameters.queue_item(conn, model_target, year)
    country = context["parameters"][0]["country"]
    prompt = handoff.build_prompt(item or handoff.item_from_parameter(context, model_target, year), context)
    return {
        "model_target": model_target,
        "system_year": year,
        "review": (
            {
                "routing": item.get("routing"),
                "status": item.get("status"),
                "external_finding": bool(item.get("external_finding")),
            }
            if item
            else None
        ),
        "prompt": prompt + "\n" + handoff.mcp_addendum(model_target, year, country),
    }


@mcp.tool(annotations=READ_ONLY)
@_user_errors
def get_research_prompt(model_target: str, year: int, ctx: Context | None = None) -> dict:
    """Get the research brief for one parameter and system year.

    The text the review application copies with «Copy a prompt for an AI
    assistant»: what the parameter is, the values EUROMOD has held, which date
    the value is wanted for, what the Nómos pipeline already tried and read,
    the official portals of the country and the form of the answer. Follow it,
    then ``submit_finding``. ``model_target`` is a ``euromod://…`` id or a
    ``group:<id>`` schedule from ``list_parameters``.
    """
    return research_prompt(_login(ctx), model_target, year)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
@_user_errors
def submit_finding(
    model_target: str,
    year: int,
    valid_from: str,
    chunk_id: str,
    supporting_extract: str,
    value: float | None = None,
    brackets: list[dict] | None = None,
    valid_to: str | None = None,
    source_url: str | None = None,
    note: str | None = None,
    assistant: str | None = None,
    confidence: float | None = None,
    ctx: Context | None = None,
) -> dict:
    """Submit a value you found, on the user's behalf, as a proposal waiting for review.

    Ask the user before calling this. The finding becomes the pending proposal
    of that parameter and system year in the Nómos review queue, recorded
    under the user's own name; a reviewer still accepts or rejects it in the
    review application, and nothing reaches EUROMOD before that.

    - ``value``: the number in EUROMOD's unit (a rate held as ``/1`` is 0.2
      for 20 %); for a ``group:`` schedule give ``brackets`` instead, a list
      of ``{"threshold": lower bound, "rate": …}`` or ``{…, "amount": …}``.
    - ``valid_from`` / ``valid_to``: when the value applies (YYYY-MM-DD).
    - ``chunk_id`` and ``supporting_extract``: the corpus chunk stating the
      value (from ``search_legislation``) and the quote, copied character for
      character from its ``content`` in the original language. A quote that is
      not in the chunk is refused, with the passage it resembles. A text you
      only found on the web cannot be cited: add it with ``add_source`` first.
    - ``note``: your reasoning, any unit conversion, caveats — the reviewer
      reads it. ``source_url``: the official page. ``assistant``: your model
      name. ``confidence``: 0 to 1.

    Refused when the parameter-year was already reviewed, when EUROMOD holds
    the value from the national team, or when the chunk is a Country Report.
    """
    # The pipeline owns the shape of a queue item and the quote check.
    from nomoscope_workflow import external

    try:
        finding = external.ExternalFinding(
            value=value,
            brackets=brackets,
            valid_from=_parse_date(valid_from, "valid_from"),
            valid_to=_parse_date(valid_to, "valid_to"),
            chunk_id=chunk_id.strip(),
            supporting_extract=supporting_extract,
            source_url=source_url,
            note=note,
            assistant=assistant,
            confidence=confidence,
        )
    except ValueError as exc:  # pydantic's ValidationError included
        raise ToolError(f"the finding is not well-formed: {exc}") from exc
    login = _login(ctx)
    with login.connect(read_only=False) as conn:
        conn.autocommit = False
        item = external.submit(conn, model_target, year, finding)
    return {
        "submitted": True,
        "item_id": item.id,
        "submitted_by": login.user,
        "routing": item.routing.value,
        "status": "pending",
        "held_value": json.loads(item.current_value.model_dump_json())["value"] if item.current_value else None,
        "proposed_value": json.loads(item.proposed_value.model_dump_json())["value"],
        "checks": {"verdict": item.critique.verdict, "issues": item.critique.issues},
        "next": "A reviewer accepts or rejects it in the Nómos review application (Review tab).",
    }


JOB_SUBMIT = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True)


def _wait_seconds(value: int) -> int:
    return max(0, min(int(value), ingest_jobs.MAX_WAIT_SECONDS))


@mcp.tool(annotations=JOB_SUBMIT)
@_user_errors
def check_source(url: str, jurisdiction: str | None = None, ctx: Context | None = None) -> dict:
    """Say what adding a URL to the library would do, without adding it.

    ``outcome`` is ``adapter`` (a page of a known official portal: the act is
    imported by its national id, as legislation), ``contributed`` (any other
    document: it needs a title, a language, a kind and the date it applies
    from; ``suggestions`` holds what the page itself says) or ``refused``
    (with a ``hint``). ``kinds`` lists the kinds you may state for
    ``jurisdiction``. The worker fetches the page to answer.
    """
    source = ingest_jobs.require_url(url)
    with _login(ctx).connect(read_only=False) as conn:
        outcome = ingest_jobs.route(conn, source)
    kinds = ingest_jobs.kinds_for(outcome, jurisdiction or outcome.get("jurisdiction"))
    return {
        **{k: v for k, v in outcome.items() if k != "kinds"},
        "kinds": ingest_jobs.guidance_kinds(kinds) if outcome.get("outcome") == "contributed" else [],
    }


@mcp.tool(annotations=JOB_SUBMIT)
@_user_errors
def add_source(
    url: str,
    jurisdiction: str | None = None,
    lang: str | None = None,
    title: str | None = None,
    kind: str | None = None,
    valid_from: str | None = None,
    implements: str | None = None,
    wait_seconds: int = 120,
    ctx: Context | None = None,
) -> dict:
    """Add a text the library lacks, from its public URL, under the user's name.

    Ask the user before calling this: it adds to the library every analyst
    searches. Search first — the text may be there under another wording.

    - A page of an official portal (Légifrance, BOE, eISB, e-TAR, wetten.nl,
      officielebekendmakingen.nl …) needs ``url`` alone: the act is imported
      by its national id and is legislation.
    - Any other document (a circular, an administrative instruction, a rate
      notice; HTML or PDF) also needs ``jurisdiction`` (FR, ES-AR …), ``lang``
      (fr, es, en, lt, nl), ``title``, ``kind`` (in the country's words — an
      error lists them) and ``valid_from`` (YYYY-MM-DD, the day it applies
      from). It is always recorded as guidance, shown as such to the reviewer;
      a statute that no portal page gives is added by the user in the review
      application. ``implements``: the national id of the act it applies.
    - A scanned PDF has no text and fails; a page behind a login cannot be read.

    Waits up to ``wait_seconds`` for the worker, then returns: ``searchable``
    true means search_legislation finds the text; otherwise call
    ingest_status with the ``job_id``.
    """
    source = ingest_jobs.require_url(url)
    starts = _parse_date(valid_from, "valid_from")
    with _login(ctx).connect(read_only=False) as conn:
        outcome = ingest_jobs.route(conn, source)
        payload = ingest_jobs.document_payload(
            outcome,
            url=source,
            jurisdiction=(jurisdiction or "").strip() or None,
            lang=(lang or "").strip().lower() or None,
            title=title,
            kind=(kind or "").strip() or None,
            valid_from=starts,
            implements=(implements or "").strip() or None,
        )
        job_id = ingest_jobs.submit(conn, "ingest", payload)
        return ingest_jobs.report(conn, job_id, _wait_seconds(wait_seconds))


@mcp.tool(annotations=JOB_SUBMIT)
@_user_errors
def ingest_status(job_id: int, wait_seconds: int = 60, ctx: Context | None = None) -> dict:
    """Where an add_source run stands: loading, loaded, searchable, or why it failed.

    Once the text is loaded this also starts the embeddings build that makes
    it searchable, if none is waiting, and waits up to ``wait_seconds`` for it.
    """
    with _login(ctx).connect(read_only=False) as conn:
        return ingest_jobs.report(conn, int(job_id), _wait_seconds(wait_seconds))


@mcp.tool(annotations=READ_ONLY)
@_user_errors
def connection_status(ctx: Context | None = None) -> dict:
    """Check the connection: whose login is used, what it may do, whether semantic search is available."""
    login = _login(ctx)
    with login.connect(read_only=True) as conn:
        user, can_read, can_submit, can_add = conn.execute(
            """
            SELECT session_user::text,
                   has_schema_privilege('params', 'USAGE')
                       AND has_table_privilege('params.parameters', 'SELECT'),
                   has_schema_privilege('params', 'USAGE')
                       AND to_regprocedure('params.submit_external_finding(jsonb, text)') IS NOT NULL
                       AND has_function_privilege('params.submit_external_finding(jsonb, text)', 'EXECUTE'),
                   has_schema_privilege('ops', 'USAGE') AND has_table_privilege('ops.jobs', 'INSERT')
            """
        ).fetchone()
        chunks = conn.execute("SELECT reltuples::bigint FROM pg_class WHERE oid = 'chunks'::regclass").fetchone()[0]
        workers = QueryEncoder.alive_workers(conn)
    return {
        "server": f"Nómos MCP {VERSION}",
        "login": user,
        "can_search": True,
        "can_read_parameters": can_read,
        "can_submit_findings": can_submit,
        "can_add_sources": can_add and bool(workers),
        "semantic_search": bool(workers),
        "workers_alive": workers,
        "chunks_about": max(chunks, 0),
        "note": None if workers else "no worker is alive: use mode='full_text' until one is started",
    }


@mcp.prompt(title="Research a EUROMOD parameter")
def research_parameter(model_target: str, year: str, ctx: Context) -> str:
    """The research brief for one parameter and system year (see get_research_prompt)."""
    try:
        return research_prompt(_login(ctx), model_target.strip(), int(year))["prompt"]
    except (UserError, ValueError, psycopg.Error) as exc:
        return f"The research brief for {model_target} ({year}) could not be built: {exc}"


# --------------------------------------------------------------------------
# Transports
# --------------------------------------------------------------------------


class RequireLogin:
    """Answer 401 to an MCP request that carries no database login.

    Only the shape is checked here; PostgreSQL authenticates the login when
    the tool opens its session.
    """

    def __init__(self, app: Any, path: str = "/mcp") -> None:
        self.app, self.path = app, path

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope["path"].rstrip("/") == self.path and scope["method"] != "OPTIONS":
            headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
            if basic_credentials(headers) is None:
                body = json.dumps(
                    {"error": "send your Nómos database login: Authorization: Basic <base64 of login:password>"}
                ).encode()
                await send(
                    {
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"www-authenticate", b'Basic realm="Nomos database login", charset="UTF-8"'),
                            (b"content-length", str(len(body)).encode()),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request: Any) -> Any:
    from starlette.responses import JSONResponse

    return JSONResponse({"status": "ok", "server": f"Nómos MCP {VERSION}"})


def http_app(host: str = "127.0.0.1") -> Any:
    """The Streamable HTTP application: `/mcp`, stateless, one login per request."""
    allowed = [h.strip() for h in os.getenv("NOMOS_MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
    security = (
        TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=allowed,
            allowed_origins=[f"{scheme}://{h}" for h in allowed for scheme in ("http", "https")],
        )
        if allowed
        else None
    )
    # Stateless with JSON answers: a call is one request and one database
    # session, so the server can restart or run in several copies.
    app = mcp.streamable_http_app(json_response=True, stateless_http=True, host=host, transport_security=security)
    app.add_middleware(RequireLogin)
    return app


def main(argv: list[str] | None = None) -> None:
    """Run over stdio (default) or Streamable HTTP (`--http`)."""
    parser = argparse.ArgumentParser(prog="nomos-mcp", description=__doc__.splitlines()[0])
    parser.add_argument("--http", action="store_true", help="serve Streamable HTTP at /mcp instead of stdio")
    parser.add_argument("--host", default=os.getenv("NOMOS_MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("NOMOS_MCP_PORT", DEFAULT_HTTP_PORT)))
    parser.add_argument("--tls-cert", default=os.getenv("NOMOS_MCP_TLS_CERT"), help="PEM certificate (enables HTTPS)")
    parser.add_argument("--tls-key", default=os.getenv("NOMOS_MCP_TLS_KEY"), help="PEM private key")
    args = parser.parse_args(argv)
    if not args.http:
        mcp.run(transport="stdio")
        return

    import uvicorn

    tls = bool(args.tls_cert and args.tls_key)
    if not tls and args.host not in ("127.0.0.1", "localhost", "::1"):
        print(
            "warning: serving HTTP without TLS on a network address. Each request carries a database password: "
            "put a TLS proxy in front, or pass --tls-cert and --tls-key.",
            file=sys.stderr,
        )
    uvicorn.run(
        http_app(args.host),
        host=args.host,
        port=args.port,
        ssl_certfile=args.tls_cert if tls else None,
        ssl_keyfile=args.tls_key if tls else None,
        log_level=os.getenv("NOMOS_LOG_LEVEL", "WARNING").lower(),
    )


if __name__ == "__main__":
    main()
