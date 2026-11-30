# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "mcp>=1.2,<2",
#   "psycopg[binary]>=3.1",
# ]
# ///
"""Nómos legislation search: one-file MCP server to share with colleagues.

Read-only tools over the shared Nómos legislation database (fiscal and social
legislation of FR, ES, IE, LT and NL, with point-in-time versions). Run it
with ``uv run nomos_legislation_mcp.py``; it speaks MCP over stdio.

It needs one setting, the database address with the shared search login::

    NOMOS_DATABASE_URL=postgresql://<login>:<password>@<server>:5432/<database>

Without that variable it reads the same line from a file named ``database-url``
beside this one, which is where the install scripts keep it. ``--check`` tests
the connection, prints what is available and exits.

Semantic search needs no model on this machine. The query text is written to
the job table ``ops.jobs`` as an ``encode`` job; the Nómos worker turns it into
a vector on its GPU and writes it back, and the search itself runs in
PostgreSQL (``search_chunks()``, the same function the Nómos pipeline uses).
When no worker is running, searches fall back to keyword search and say so.

The login it runs under only needs the ``nomos_search`` role
(``Nomergon-worker/db/search_role_dba.sql`` and ``search_role_grants.sql``):
read the legislation tables, submit ``encode`` jobs, nothing else.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any, Literal

import psycopg
from mcp.server.fastmcp import FastMCP
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

ENCODE_TIMEOUT_SECONDS = float(os.getenv("NOMOS_ENCODE_TIMEOUT", "60"))
WORKER_HEARTBEAT_MAX_AGE_SECONDS = 60
POLL_INTERVAL_SECONDS = 0.1
MAX_PROVISION_CHARS = 20_000
# The install scripts write the connection string here, so that no assistant's
# configuration file has to hold the password.
URL_FILE = Path(__file__).resolve().with_name("database-url")

mcp = FastMCP(
    "Nómos legislation",
    # Quiet by default: an MCP client shows everything written to stderr.
    log_level=os.getenv("NOMOS_LOG_LEVEL", "WARNING"),
    instructions=(
        "Search and read the Nómos legislation corpus: fiscal and social legislation of France (FR), "
        "Spain (ES, with regions such as ES-AR), Ireland (IE), Lithuania (LT) and the Netherlands (NL). "
        "Texts are in the original language; some also have an English machine translation. "
        "Every provision has dated versions: pass as_of (YYYY-MM-DD) to get the text in force that day. "
        "Start with search_legislation, then read_provision for the full article behind a hit. "
        "Quote the returned text exactly and cite the 'citation' and 'chunk_id'. "
        "The corpus is a selection, not the whole statute book: use find_acts or corpus_overview to check "
        "whether an act is held before concluding that a rule does not exist."
    ),
)


class NomosError(RuntimeError):
    """A problem the person using the tool can act on."""


# --------------------------------------------------------------------------
# Database access
# --------------------------------------------------------------------------


def _database_url() -> str:
    url = os.getenv("NOMOS_DATABASE_URL")
    if not url and URL_FILE.is_file():
        # utf-8-sig: Windows PowerShell may have written the file with a byte-order mark.
        url = URL_FILE.read_text(encoding="utf-8-sig").strip()
    # Last, so that a DATABASE_URL set for some other program never wins over an installed setup.
    url = url or os.getenv("DATABASE_URL")
    if not url:
        raise NomosError(
            "NOMOS_DATABASE_URL is not set. Add it to this server's configuration, e.g. "
            "postgresql://<login>:<password>@<server>:5432/<database> (ask the Nómos team for the values), "
            "or run the install script again."
        )
    return url


def _connect(*, read_only: bool) -> psycopg.Connection:
    options = "-c statement_timeout=30000"
    if read_only:
        options += " -c default_transaction_read_only=on"
    try:
        return psycopg.connect(
            _database_url(),
            autocommit=not read_only,
            connect_timeout=10,
            options=options,
            application_name="nomos-legislation-mcp",
        )
    except psycopg.OperationalError as exc:
        raise NomosError(f"Could not connect to the Nómos database: {str(exc).strip()}") from exc


def _rows(conn: psycopg.Connection, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params or {})
        return cur.fetchall()


def _parse_date(value: str | None, name: str = "as_of") -> date | None:
    if value is None or not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise NomosError(f"{name} must be a date written YYYY-MM-DD, got {value!r}") from exc


def _country(value: str | None) -> str | None:
    return value.strip().upper() if value and value.strip() else None


def _title(title: dict[str, str] | None, prefer: str | None = None) -> str:
    """One readable title from the language-keyed title of an act."""
    if not title:
        return ""
    for lang in (prefer, "en"):
        if lang and title.get(lang):
            return title[lang]
    return next(iter(title.values()))


# --------------------------------------------------------------------------
# Query vectors, through the worker
# --------------------------------------------------------------------------


def _worker_alive(conn: psycopg.Connection) -> bool:
    row = conn.execute(
        "SELECT 1 FROM ops.workers WHERE heartbeat_at >= now() - make_interval(secs => %s) LIMIT 1",
        (WORKER_HEARTBEAT_MAX_AGE_SECONDS,),
    ).fetchone()
    return row is not None


def _encode_query(query: str, model_id: int) -> str | None:
    """The query as a vector literal, or None when no worker is running.

    Submits an ``encode`` job and polls its row; the worker keeps the model
    warm, so this normally takes well under a second.
    """
    conn = _connect(read_only=False)
    try:
        if not _worker_alive(conn):
            return None
        job_id = conn.execute(
            "INSERT INTO ops.jobs (job_type, payload, priority) VALUES ('encode', %s, 100) RETURNING id",
            (Jsonb({"query": query, "model_id": model_id}),),
        ).fetchone()[0]
        deadline = time.monotonic() + ENCODE_TIMEOUT_SECONDS
        while True:
            status, result, error = conn.execute(
                "SELECT status, result, error FROM ops.jobs WHERE id = %s", (job_id,)
            ).fetchone()
            if status == "succeeded":
                vector = result.get("halfvec") if isinstance(result, dict) else None
                if not vector:
                    raise NomosError(f"The worker answered encode job {job_id} without a vector.")
                return vector
            if status in ("failed", "cancelled"):
                raise NomosError(f"The worker reported encode job {job_id} {status}: {error or 'no detail'}")
            if time.monotonic() >= deadline:
                conn.execute(
                    "UPDATE ops.jobs SET cancel_requested = true WHERE id = %s AND status = 'queued'", (job_id,)
                )
                raise NomosError(
                    f"The worker did not answer within {ENCODE_TIMEOUT_SECONDS:g} s (it is busy). "
                    "Try again, or use mode='full_text'."
                )
            time.sleep(POLL_INTERVAL_SECONDS)
    finally:
        conn.close()


# --------------------------------------------------------------------------
# Tools
# --------------------------------------------------------------------------

_HIT_COLUMNS = """
       ch.id::text AS chunk_id, j.code AS country, u.citation, i.title, i.instrument_type,
       i.source_trust_class, t.lang AS language, t.authenticity,
       lower(v.validity)::text AS valid_from, upper(v.validity)::text AS valid_to,
       v.version_status, ch.context_header, ch.content
"""

_HIT_JOINS = """
JOIN unit_texts t          ON t.id = ch.unit_text_id
JOIN legal_unit_versions v ON v.id = t.version_id
JOIN legal_units u         ON u.id = v.legal_unit_id
JOIN instruments i         ON i.id = u.instrument_id
JOIN jurisdictions j       ON j.id = i.jurisdiction_id
"""


def _hit(row: dict[str, Any]) -> dict[str, Any]:
    """One result, in the words a reader needs."""
    hit = {
        "chunk_id": row["chunk_id"],
        "country": row["country"],
        "citation": row["citation"],
        "act": _title(row["title"], row["language"]),
        "act_type": row["instrument_type"],
        # evidence = legislation; guidance = circulars and doctrine, citable but lower authority
        "source_class": row["source_trust_class"],
        "language": row["language"],
        # authentic | official_translation | machine_translation
        "text_is": row["authenticity"],
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],  # null = still in force
        "status": row["version_status"],
        "heading": row["context_header"],
        "text": row["content"],
    }
    if "full_text_rank" in row:
        hit["matched_by"] = {"keywords_rank": row["full_text_rank"], "meaning_rank": row["vector_rank"]}
    return hit


@mcp.tool()
def search_legislation(
    query: str,
    country: str | None = None,
    as_of: str | None = None,
    languages: list[str] | None = None,
    mode: Literal["hybrid", "full_text", "vector"] = "hybrid",
    limit: int = 8,
) -> dict:
    """Search the legislation corpus by meaning and keywords.

    Write the query in any language: the embedding model is multilingual, so
    an English question finds French, Spanish, Dutch or Lithuanian text.

    - country: FR, ES, IE, LT, NL, or a Spanish region such as ES-AR. A country
      includes its regions. Omit to search every country.
    - as_of: YYYY-MM-DD. Each provision is searched in the version in force that
      day. Omit to search every version held, old ones included.
    - languages: e.g. ["en"] for English translations only, ["fr"] for the
      authentic French text. Omit for every language.
    - mode: "hybrid" (default) merges keyword and meaning-based ranks;
      "full_text" is keywords only and works even when the worker is offline;
      "vector" is meaning only.
    - limit: 1 to 25 results.

    Returns passages (chunks) with their citation, validity dates and whether
    the text is authentic or a machine translation. EUROMOD Country Reports are
    never returned. If 'warning' is present, read it: it says the search was
    degraded.
    """
    if not query or not query.strip():
        raise NomosError("query must not be empty")
    if not 1 <= limit <= 25:
        raise NomosError("limit must be between 1 and 25")
    as_of_date = _parse_date(as_of)
    country = _country(country)

    with _connect(read_only=True) as conn:
        if country and not conn.execute("SELECT 1 FROM jurisdictions WHERE code = %s", (country,)).fetchone():
            raise NomosError(f"Unknown country or region code {country!r}. Use corpus_overview to list the codes.")
        model_id = conn.execute("SELECT id FROM embedding_models WHERE is_default ORDER BY id LIMIT 1").fetchone()[0]

        mode_used, warning, vector = mode, None, None
        if mode in ("hybrid", "vector"):
            vector = _encode_query(query, model_id)
            if vector is None:
                if mode == "vector":
                    raise NomosError(
                        "Meaning-based search is unavailable: no Nómos worker is running. Use mode='full_text'."
                    )
                mode_used = "full_text"
                warning = (
                    "No Nómos worker is running, so this was a keyword-only search. "
                    "Use the words the law itself would use, in the law's language."
                )

        rows = _rows(
            conn,
            f"""
            SELECT {_HIT_COLUMNS}, t.version_id::text AS version_id, ch.seq,
                   s.score, s.fts_rank AS full_text_rank, s.vec_rank AS vector_rank
            FROM search_chunks(
                    %(query)s, %(vector)s::halfvec(1024), %(model_id)s,
                    CASE WHEN %(country)s::text IS NULL THEN NULL ELSE jurisdiction_tree(%(country)s) END,
                    %(languages)s::text[], %(as_of)s::date, %(candidates)s, %(use_fts)s) s
            JOIN chunks ch ON ch.id = s.chunk_id
            {_HIT_JOINS}
            ORDER BY s.score DESC, s.chunk_id
            """,
            {
                "query": query,
                "vector": vector,
                "model_id": model_id,
                "country": country,
                "languages": [lang.strip().lower() for lang in languages] if languages else None,
                "as_of": as_of_date,
                "candidates": min(50, limit * 4),
                "use_fts": mode_used != "vector",
            },
        )

    # The same passage can come back once per language: keep the best-ranked one.
    results, seen = [], set()
    for row in rows:
        key = (row["version_id"], row["seq"])
        if key in seen:
            continue
        seen.add(key)
        results.append(_hit(row))
        if len(results) == limit:
            break

    answer: dict[str, Any] = {
        "query": query,
        "mode_used": mode_used,
        "filters": {"country": country, "as_of": as_of, "languages": languages},
        "result_count": len(results),
        "results": results,
    }
    if warning:
        answer["warning"] = warning
    if not results:
        answer["hint"] = (
            "Nothing matched. Try without as_of or languages, or check with find_acts whether the act is in the corpus."
        )
    return answer


@mcp.tool()
def read_provision(
    chunk_id: str,
    as_of: str | None = None,
    language: str | None = None,
) -> dict:
    """Read the whole provision (article, section) that a search result comes from.

    - chunk_id: from a search_legislation result.
    - as_of: YYYY-MM-DD. Read the version of the same provision in force that
      day instead of the version the chunk belongs to.
    - language: e.g. "en". Defaults to the language of the chunk, then to the
      authentic text.

    Returns the full text (cut at 20,000 characters, with 'truncated' set), the
    languages available for this version, and every dated version of the
    provision held in the corpus, so you can see when it changed.
    """
    as_of_date = _parse_date(as_of)
    with _connect(read_only=True) as conn:
        base = _rows(
            conn,
            """
            SELECT u.id AS unit_id, v.id AS version_id, t.lang AS chunk_lang, u.citation, i.title,
                   i.instrument_type, i.national_id, i.source_trust_class, j.code AS country
            FROM chunks ch
            JOIN unit_texts t          ON t.id = ch.unit_text_id
            JOIN legal_unit_versions v ON v.id = t.version_id
            JOIN legal_units u         ON u.id = v.legal_unit_id
            JOIN instruments i         ON i.id = u.instrument_id
            JOIN jurisdictions j       ON j.id = i.jurisdiction_id
            WHERE ch.id = %(chunk_id)s::uuid AND i.source_trust_class <> 'context'
            """,
            {"chunk_id": _uuid(chunk_id)},
        )
        if not base:
            raise NomosError(f"No provision found for chunk_id {chunk_id!r}.")
        unit = base[0]

        versions = _rows(
            conn,
            """
            SELECT v.id AS version_id, lower(v.validity)::text AS valid_from, upper(v.validity)::text AS valid_to,
                   v.version_status AS status, v.validity @> %(as_of)s::date AS in_force_on_as_of
            FROM legal_unit_versions v WHERE v.legal_unit_id = %(unit_id)s ORDER BY lower(v.validity)
            """,
            {"unit_id": unit["unit_id"], "as_of": as_of_date},
        )
        version_id = unit["version_id"]
        if as_of_date is not None:
            match = [v for v in versions if v["in_force_on_as_of"]]
            if not match:
                held = ", ".join(f"{v['valid_from']} to {v['valid_to'] or 'now'}" for v in versions)
                raise NomosError(
                    f"The corpus holds no version of {unit['citation']} in force on {as_of}. Versions held: {held}."
                )
            version_id = match[0]["version_id"]

        texts = _rows(
            conn,
            "SELECT lang, authenticity, content FROM unit_texts WHERE version_id = %(v)s",
            {"v": version_id},
        )

    wanted = [language.strip().lower()] if language and language.strip() else []
    order = wanted + [unit["chunk_lang"]]
    chosen = next((t for lang in order for t in texts if t["lang"] == lang), None)
    if chosen is None:
        chosen = next((t for t in texts if t["authenticity"] == "authentic"), texts[0])
    this = next(v for v in versions if v["version_id"] == version_id)
    content = chosen["content"]

    answer: dict[str, Any] = {
        "country": unit["country"],
        "citation": unit["citation"],
        "act": _title(unit["title"], chosen["lang"]),
        "act_type": unit["instrument_type"],
        "act_id": unit["national_id"],
        "source_class": unit["source_trust_class"],
        "valid_from": this["valid_from"],
        "valid_to": this["valid_to"],
        "status": this["status"],
        "language": chosen["lang"],
        "text_is": chosen["authenticity"],
        "text": content[:MAX_PROVISION_CHARS],
        "truncated": len(content) > MAX_PROVISION_CHARS,
        "total_characters": len(content),
        "languages_available": sorted({t["lang"] for t in texts}),
        "versions_held": [
            {"valid_from": v["valid_from"], "valid_to": v["valid_to"], "status": v["status"]} for v in versions
        ],
    }
    if wanted and chosen["lang"] != wanted[0]:
        answer["warning"] = f"No {wanted[0]!r} text for this version; showing {chosen['lang']!r}."
    return answer


@mcp.tool()
def get_legislation_chunk(chunk_id: str) -> dict:
    """Get one passage exactly as stored, by its chunk_id, to check a quotation.

    The text is returned character for character, with its position inside the
    provision ('char_start', 'char_end').
    """
    with _connect(read_only=True) as conn:
        rows = _rows(
            conn,
            f"""
            SELECT {_HIT_COLUMNS}, ch.char_start, ch.char_end
            FROM chunks ch {_HIT_JOINS}
            WHERE ch.id = %(chunk_id)s::uuid AND i.source_trust_class <> 'context'
            """,
            {"chunk_id": _uuid(chunk_id)},
        )
    if not rows:
        raise NomosError(f"Chunk not found: {chunk_id!r}")
    return {**_hit(rows[0]), "char_start": rows[0]["char_start"], "char_end": rows[0]["char_end"]}


@mcp.tool()
def find_acts(
    title_contains: str | None = None,
    country: str | None = None,
    limit: int = 25,
) -> dict:
    """List the acts held in the corpus, to check whether a law is covered.

    - title_contains: part of the title or of the act's number, e.g.
      "impuesto sobre la renta", "35/2006", "Taxes Consolidation".
      Case-insensitive. Omit to list a country's largest acts.
    - country: FR, ES, IE, LT, NL or a Spanish region (ES-NC). A country
      includes its regions.
    - limit: 1 to 100.

    For each act: its title, type, official id, how many provisions are held and
    the dates the held versions span. An act that is absent here is not in the
    corpus, which says nothing about whether it exists in law.
    """
    if not 1 <= limit <= 100:
        raise NomosError("limit must be between 1 and 100")
    country = _country(country)
    needle = title_contains.strip() if title_contains and title_contains.strip() else None
    with _connect(read_only=True) as conn:
        rows = _rows(
            conn,
            """
            SELECT j.code AS country, i.title, i.instrument_type, i.national_id, i.source_trust_class,
                   count(DISTINCT u.id) FILTER (WHERE NOT u.is_container) AS provisions,
                   min(lower(v.validity))::text AS earliest_version_from,
                   max(lower(v.validity))::text AS latest_version_from
            FROM instruments i
            JOIN jurisdictions j ON j.id = i.jurisdiction_id
            LEFT JOIN legal_units u ON u.instrument_id = i.id
            LEFT JOIN legal_unit_versions v ON v.legal_unit_id = u.id
            WHERE i.source_trust_class <> 'context'
              AND (%(country)s::text IS NULL OR j.code = ANY (jurisdiction_tree(%(country)s)))
              AND (%(needle)s::text IS NULL OR i.title_search ILIKE '%%' || %(needle)s || '%%'
                   OR i.national_id ILIKE '%%' || %(needle)s || '%%')
            GROUP BY j.code, i.id
            ORDER BY count(DISTINCT u.id) DESC, i.national_id
            LIMIT %(limit)s
            """,
            {"country": country, "needle": needle, "limit": limit + 1},
        )
    more = len(rows) > limit
    acts = [
        {
            "country": r["country"],
            "title": _title(r["title"]),
            "act_type": r["instrument_type"],
            "act_id": r["national_id"],
            "source_class": r["source_trust_class"],
            "provisions_held": r["provisions"],
            "earliest_version_from": r["earliest_version_from"],
            "latest_version_from": r["latest_version_from"],
        }
        for r in rows[:limit]
    ]
    answer: dict[str, Any] = {
        "filters": {"title_contains": needle, "country": country},
        "act_count": len(acts),
        "acts": acts,
    }
    if more:
        answer["note"] = f"More than {limit} acts match; narrow title_contains or raise limit."
    return answer


@mcp.tool()
def corpus_overview() -> dict:
    """What the corpus holds, per country, and whether meaning-based search is available now.

    Call this first when unsure about coverage. 'legislation' counts acts whose
    text is the law (or a collective agreement); 'guidance' counts circulars and
    administrative doctrine. Regions are listed under their country.
    """
    with _connect(read_only=True) as conn:
        rows = _rows(
            conn,
            """
            SELECT coalesce(p.code, j.code) AS country, coalesce(p.name, j.name) AS name,
                   count(*) FILTER (WHERE i.source_trust_class = 'evidence') AS legislation,
                   count(*) FILTER (WHERE i.source_trust_class = 'guidance') AS guidance,
                   array_agg(DISTINCT j.code) FILTER (WHERE p.code IS NOT NULL) AS regions
            FROM instruments i
            JOIN jurisdictions j ON j.id = i.jurisdiction_id
            LEFT JOIN jurisdictions p ON p.id = j.parent_id
            WHERE i.source_trust_class <> 'context'
            GROUP BY 1, 2 ORDER BY 1
            """,
        )
        model = conn.execute("SELECT name FROM embedding_models WHERE is_default ORDER BY id LIMIT 1").fetchone()
        alive = _worker_alive(conn)
    return {
        "countries": [
            {
                "country": r["country"],
                "name": r["name"],
                "acts_of_legislation": r["legislation"],
                "guidance_documents": r["guidance"],
                "regions_with_acts": sorted(r["regions"] or []),
            }
            for r in rows
        ],
        "embedding_model": model[0] if model else None,
        "meaning_based_search_available": alive,
        "notes": [
            "The corpus is a selection of acts relevant to tax-benefit modelling, not each country's whole statute book.",
            "Most provisions are held in their current version; older versions exist for some. Lithuania has full history from 2022.",
            "When meaning_based_search_available is false, search_legislation falls back to keyword search.",
        ],
    }


def _uuid(value: str) -> str:
    text = (value or "").strip()
    if len(text) != 36 or text.count("-") != 4:
        raise NomosError(f"{value!r} is not a chunk_id (expected the UUID a search result returns).")
    return text


def check() -> int:
    """Test the setup for an installer: connect, read the corpus summary, say what works.

    Plain ASCII on stdout, so that it reads correctly in any Windows console.
    """
    sys.stdout.reconfigure(errors="replace")
    try:
        with _connect(read_only=True) as conn:
            login, database = conn.info.user, conn.info.dbname
        overview = corpus_overview()
    except psycopg.errors.InsufficientPrivilege as exc:
        print(f"FAILED: {str(exc).strip()}")
        print("The login was not given the search role. Tell the Nomos team.")
        return 1
    except (NomosError, psycopg.Error) as exc:
        print(f"FAILED: {str(exc).strip()}")
        return 1
    countries = overview["countries"]
    acts = sum(c["acts_of_legislation"] for c in countries)
    guidance = sum(c["guidance_documents"] for c in countries)
    print(f"Connected to database {database} as {login}.")
    print(
        f"Corpus: {acts} acts of legislation and {guidance} guidance documents, "
        f"in {', '.join(c['country'] for c in countries) or 'no country yet'}."
    )
    if overview["meaning_based_search_available"]:
        print("Search by meaning: available.")
    else:
        print("Search by meaning: not available right now (no Nomos worker is running). Keyword search works.")
    return 0


def main() -> None:
    """Run the server over stdio, or test the setup with --check."""
    parser = argparse.ArgumentParser(description="Nomos legislation search: an MCP server over stdio.")
    parser.add_argument(
        "--check", action="store_true", help="test the database connection, print what is available, and exit"
    )
    if parser.parse_args().check:
        raise SystemExit(check())
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
