"""Adding a text to the library, as jobs for the Nomergon worker (ADR 0004).

The MCP server fetches nothing and parses nothing: like the review
application's *Add sources* page it inserts ``ingest`` and ``embed`` rows into
``ops.jobs`` under the caller's login, and the worker does the work. Three
rules are this module's own:

- **A source is a public http(s) URL.** A file path is a path on the worker.
- **An assistant never grants statute-level trust.** A URL on a known official
  portal is ingested by that country's adapter, from its national id, and is
  evidence because of where it comes from. Any other document is accepted only
  under a kind whose class is ``guidance`` — the rule the pipeline's own scout
  follows for what it finds on the web. A law that no adapter reads is added
  by a reviewer, in the review application.
- **A text is searchable once embedded**, so a finished ingest is followed by
  an ``embed`` job, submitted once whoever asks for the status.
"""

from __future__ import annotations

import json
import time
from datetime import date
from typing import Any

from psycopg.types.json import Jsonb

from .db import UserError

#: An official text is imported by its adapter up to this many items, as in the UI.
MAX_ITEMS = 500
ROUTE_TIMEOUT_SECONDS = 90.0
POLL_INTERVAL_SECONDS = 0.5
MAX_WAIT_SECONDS = 600
TERMINAL = frozenset({"succeeded", "failed", "cancelled"})
WORKER_HEARTBEAT_MAX_AGE_SECONDS = 60

_JOB_COLUMNS = (
    "id, job_type, status, submitted_by, submitted_at, started_at, finished_at, payload, progress, result, error"
)


def require_url(source: str) -> str:
    url = (source or "").strip()
    if not url.startswith(("http://", "https://")):
        raise UserError(
            "the source must be a public http(s) URL. A file on the user's computer cannot be sent through this "
            "server: the user adds it in the review application (Add sources)."
        )
    return url


def require_worker(conn: Any) -> None:
    row = conn.execute(
        "SELECT 1 FROM ops.workers WHERE heartbeat_at >= now() - make_interval(secs => %s) LIMIT 1",
        (WORKER_HEARTBEAT_MAX_AGE_SECONDS,),
    ).fetchone()
    if row is None:
        raise UserError("no Nómos worker is running, so nothing can be ingested now. Tell the user.")


def submit(conn: Any, job_type: str, payload: dict[str, Any]) -> int:
    """Insert one job. ``submitted_by`` is the column's default: the caller's login."""
    row = conn.execute(
        "INSERT INTO ops.jobs (job_type, payload) VALUES (%s, %s) RETURNING id", (job_type, Jsonb(payload))
    ).fetchone()
    return int(row[0])


def job(conn: Any, job_id: int) -> dict[str, Any] | None:
    cur = conn.execute(f"SELECT {_JOB_COLUMNS} FROM ops.jobs WHERE id = %s", (job_id,))
    row = cur.fetchone()
    if row is None:
        return None
    return dict(zip([c.name for c in cur.description], row, strict=True))


def wait(conn: Any, job_id: int, seconds: float, *, sleep: Any = time.sleep, clock: Any = time.monotonic) -> dict:
    """Poll a job until it ends or ``seconds`` have passed; the row either way."""
    deadline = clock() + max(seconds, 0)
    while True:
        row = job(conn, job_id)
        if row is None:
            raise UserError(f"job {job_id} does not exist")
        if row["status"] in TERMINAL or clock() >= deadline:
            return row
        sleep(POLL_INTERVAL_SECONDS)


def output(conn: Any, job_id: int) -> dict[str, Any] | None:
    """What the ingest CLI printed last, when it is a JSON object (the `document` summary)."""
    rows = conn.execute(
        "SELECT line FROM ops.job_events WHERE job_id = %s AND stream = 'stdout' ORDER BY id", (job_id,)
    ).fetchall()
    lines = [r[0] for r in rows]
    for start in range(len(lines) - 1, -1, -1):
        if lines[start].strip() == "{":
            try:
                parsed = json.loads("\n".join(lines[start:]))
            except ValueError:
                return None
            return parsed if isinstance(parsed, dict) else None
    return None


def route(conn: Any, url: str | None) -> dict[str, Any]:
    """Ask the ingester what a URL is (and for the kinds each country offers)."""
    require_worker(conn)
    job_id = submit(conn, "ingest", {"command": "route", "args": [url] if url else []})
    row = wait(conn, job_id, ROUTE_TIMEOUT_SECONDS)
    if row["status"] != "succeeded":
        if row["status"] not in TERMINAL:
            conn.execute("UPDATE ops.jobs SET cancel_requested = true WHERE id = %s", (job_id,))
            raise UserError(f"the worker did not check the source within {ROUTE_TIMEOUT_SECONDS:.0f} s; try again")
        raise UserError(f"the source could not be checked: {_last_line(row['error'])}")
    return row["result"] or {}


def kinds_for(outcome: dict[str, Any], jurisdiction: str | None) -> dict[str, dict[str, str]]:
    """The kinds a jurisdiction offers, each with the class it implies."""
    table = outcome.get("kinds") or {}
    country = (jurisdiction or "").upper().split("-")[0]
    return table.get((jurisdiction or "").upper()) or table.get(country) or table.get("DEFAULT") or {}


def guidance_kinds(kinds: dict[str, dict[str, str]]) -> list[str]:
    return [name for name, spec in kinds.items() if spec.get("source_trust_class") == "guidance"]


def document_payload(
    outcome: dict[str, Any],
    *,
    url: str,
    jurisdiction: str | None,
    lang: str | None,
    title: str | None,
    kind: str | None,
    valid_from: date | None,
    implements: str | None,
) -> dict[str, Any]:
    """The ``ingest`` payload for a routed URL; raises `UserError` naming what is missing or refused."""
    if outcome.get("outcome") == "refused":
        raise UserError(outcome.get("hint") or "this URL cannot be ingested")
    if outcome.get("outcome") == "adapter":
        # A known official source: by national id, never as a page.
        return {
            "command": "instrument",
            "jurisdiction": outcome["jurisdiction"],
            "national_id": outcome["national_id"],
            "max_items": MAX_ITEMS,
        }
    suggestions = outcome.get("suggestions") or {}
    title = (title or "").strip() or suggestions.get("title")
    if valid_from is None and suggestions.get("valid_from"):
        valid_from = date.fromisoformat(str(suggestions["valid_from"])[:10])
    missing = [
        name
        for name, value in (
            ("jurisdiction", jurisdiction),
            ("lang", lang),
            ("title", title),
            ("kind", kind),
            ("valid_from", valid_from),
        )
        if not value
    ]
    kinds = kinds_for(outcome, jurisdiction)
    allowed = guidance_kinds(kinds)
    if missing:
        raise UserError(
            f"this is not a page of a known official portal, so it is added as a document and needs: "
            f"{', '.join(missing)}. Kinds you may state for {jurisdiction or 'this country'}: {', '.join(allowed)}."
        )
    if kind not in kinds:
        raise UserError(
            f"{kind!r} is not a document kind of {jurisdiction}. Kinds you may state: {', '.join(allowed)}."
        )
    if kind not in allowed:
        raise UserError(
            f"a document added by an assistant is always guidance, and {kind!r} would make it "
            f"{kinds[kind].get('source_trust_class')}. State one of: {', '.join(allowed)}; or, if it really is "
            "a statute-level text, the user adds it in the review application (Add sources), or you give the "
            "official portal's URL of the act."
        )
    payload = {
        "command": "document",
        "source": url,
        "jurisdiction": jurisdiction,
        "lang": lang,
        "title": title,
        "kind": kind,
        "valid_from": valid_from.isoformat(),
    }
    if implements:
        payload["implements"] = implements
    return payload


def ensure_embed(conn: Any, ingest: dict[str, Any]) -> int:
    """The ``embed`` job that covers a finished ingest: one still queued, or one
    submitted after the ingest ended; submitted now when there is none."""
    row = conn.execute(
        """
        SELECT id FROM ops.jobs
        WHERE job_type = 'embed' AND coalesce((payload ->> 'dry_run')::boolean, false) = false
          AND coalesce((payload ->> 'model_id')::int, 1) = 1
          AND (status = 'queued' OR submitted_at >= %s)
        ORDER BY id LIMIT 1
        """,
        (ingest["finished_at"],),
    ).fetchone()
    return int(row[0]) if row else submit(conn, "embed", {})


def _last_line(text: str | None) -> str:
    lines = [line for line in str(text or "").strip().splitlines() if line.strip()]
    return lines[-1] if lines else "no message"


def report(conn: Any, job_id: int, wait_seconds: float = 0) -> dict[str, Any]:
    """Where an ingest stands, embeddings included; submits the embed job once the ingest has succeeded."""
    started = time.monotonic()
    row = wait(conn, job_id, wait_seconds)
    if row["job_type"] != "ingest" or (row["payload"] or {}).get("command") == "route":
        raise UserError(f"job {job_id} is not an ingest started with add_source")
    out: dict[str, Any] = {
        "job_id": job_id,
        "status": row["status"],
        "submitted_by": row["submitted_by"],
        "request": {k: v for k, v in (row["payload"] or {}).items() if v is not None},
        "searchable": False,
    }
    if row["status"] == "failed":
        out["error"] = _last_line(row["error"])
        return out
    if row["status"] != "succeeded":
        if row["progress"]:
            out["progress"] = row["progress"]
        out["next"] = f"Not finished. Call ingest_status({job_id}) again in a moment."
        return out
    out["loaded"] = row["result"] or output(conn, job_id)
    embed_id = ensure_embed(conn, row)
    embed = wait(conn, embed_id, wait_seconds - (time.monotonic() - started))
    out["embed_job_id"] = embed_id
    out["embed_status"] = embed["status"]
    if embed["status"] == "succeeded":
        out["searchable"] = True
        out["next"] = (
            "The text is in the library: find it with search_legislation and cite the chunk that states the value."
        )
    elif embed["status"] == "failed":
        out["error"] = f"the text is loaded but its embeddings build failed: {_last_line(embed['error'])}"
        out["next"] = "search_legislation with mode='full_text' already finds it."
    else:
        out["next"] = (
            f"The text is loaded; its embeddings are being built. search_legislation with mode='full_text' "
            f"already finds it; call ingest_status({job_id}) to know when semantic search does."
        )
    return out
