"""Library-first orchestration helpers for ingestion runs."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from nomotheca_ingest.core import status as legal_status
from nomotheca_ingest.core.db import connect, fetch_run
from nomotheca_ingest.core.ir import (
    CitationRef,
    IngestMode,
    InstrumentRelationIR,
    ParsedDoc,
    Snapshot,
    SourceRef,
    Trigger,
    WorkItem,
)
from nomotheca_ingest.core.loader import LegislationLoader, LoadStats
from nomotheca_ingest.core.reparse import ReparseStats, reload
from nomotheca_ingest.core.snapshots import SnapshotClient
from nomotheca_ingest.countries.registry import get_adapter


@dataclass(slots=True)
class PipelineResult:
    """Parsed documents and queued follow-up work produced by a pipeline run."""

    parsed: list[ParsedDoc] = field(default_factory=list)
    queued: list[WorkItem] = field(default_factory=list)
    loaded: list[LoadStats] = field(default_factory=list)
    run_id: UUID | None = None
    #: What the country's register said about the loaded acts (`core.status`), or why it could not be read.
    status: dict = field(default_factory=dict)


@dataclass(slots=True, frozen=True)
class FetchEvent:
    """One source fetched, parsed and expanded — for a live progress display."""

    ref: SourceRef
    snapshot: Snapshot
    parsed: ParsedDoc
    followups: list[WorkItem]
    fetched: int
    pending: int


OnFetch = Callable[[FetchEvent], None]


def ingest_citation(
    jurisdiction: str,
    citation: str,
    as_of: date,
    http: SnapshotClient,
    max_items: int = 500,
    on_fetch: OnFetch | None = None,
) -> PipelineResult:
    """Resolve a citation at a date, then fetch, parse, and expand its sources."""
    adapter = get_adapter(jurisdiction)
    refs = adapter.resolve(CitationRef(jurisdiction=jurisdiction.upper(), citation=citation), as_of)
    return _ingest_refs(adapter, refs, http, max_items=max_items, on_fetch=on_fetch)


def default_source_code(jurisdiction: str, national_id: str | None = None) -> str:
    """Return the sources.code an adapter fetches from when none is given.

    An adapter serving more than one base picks by id (FR: KALI ids are
    FR-KALI, the rest FR-LEGI).
    """
    adapter = get_adapter(jurisdiction)
    return adapter.source_code_for(national_id) if national_id else adapter.default_source_code


def ingest_instrument(
    jurisdiction: str,
    national_id: str,
    http: SnapshotClient,
    source_code: str | None = None,
    max_items: int = 500,
    on_fetch: OnFetch | None = None,
) -> PipelineResult:
    """Fetch, parse, and expand a known national instrument identifier."""
    jurisdiction_code = jurisdiction.upper()
    adapter = get_adapter(jurisdiction)
    ref = SourceRef(
        jurisdiction=jurisdiction_code,
        source_code=source_code or default_source_code(jurisdiction_code, national_id),
        source_id=national_id,
        source_type="instrument",
    )
    return _ingest_refs(adapter, [ref], http, max_items=max_items, on_fetch=on_fetch)


def ingest(
    jurisdiction: str,
    identifier: str,
    http: SnapshotClient,
    *,
    mode: IngestMode = IngestMode.INSTRUMENT,
    as_of: date | None = None,
    source_code: str | None = None,
    max_items: int = 500,
    on_fetch: OnFetch | None = None,
) -> PipelineResult:
    """Fetch, parse and expand an instrument id or a citation, without loading."""
    jurisdiction_code = jurisdiction.upper()
    if mode == IngestMode.CITATION:
        if as_of is None:
            raise ValueError("citation ingestion requires as_of")
        return ingest_citation(jurisdiction_code, identifier, as_of, http, max_items=max_items, on_fetch=on_fetch)
    if mode == IngestMode.INSTRUMENT:
        return ingest_instrument(
            jurisdiction_code, identifier, http, source_code, max_items=max_items, on_fetch=on_fetch
        )
    raise ValueError(f"Unsupported ingestion mode: {mode}")


def run_database_ingest(
    jurisdiction: str,
    identifier: str,
    database_url: str,
    *,
    mode: IngestMode = IngestMode.INSTRUMENT,
    as_of: date | None = None,
    source_code: str | None = None,
    trigger: Trigger = Trigger.MANUAL,
    skill_version: str = "cli-0.1",
    frozen_label: str | None = None,
    max_items: int = 500,
    on_fetch: OnFetch | None = None,
) -> PipelineResult:
    """Fetch, parse, and load one instrument or citation into PostgreSQL."""
    jurisdiction_code = jurisdiction.upper()
    resolved_source_code = source_code or default_source_code(
        jurisdiction_code, identifier if mode == IngestMode.INSTRUMENT else None
    )
    with fetch_run(database_url, resolved_source_code, skill_version, trigger, frozen_label) as run:
        with SnapshotClient(run.store) as http:
            result = ingest(
                jurisdiction_code,
                identifier,
                http,
                mode=mode,
                as_of=as_of,
                source_code=resolved_source_code,
                max_items=max_items,
                on_fetch=on_fetch,
            )
            status_relations, loaded_ids = _status_relations(jurisdiction_code, result, http)
        result.run_id = run.id
        with connect(database_url) as conn:
            loader = LegislationLoader(conn)
            result.loaded = [loader.load(doc) for doc in result.parsed]
            if status_relations:
                stats = legal_status.apply_status(conn, jurisdiction_code, status_relations, only=loaded_ids)
                result.status = {**result.status, **stats.as_dict()}
        run.stats = _result_stats(result, trigger)
    return result


def _status_relations(
    jurisdiction: str, result: PipelineResult, http: SnapshotClient
) -> tuple[list[InstrumentRelationIR], set[str]]:
    """The register's relations for the acts an ingest just parsed, best effort.

    An ingest of an Irish S.I. reads its Legislation Directory page too, so a
    revoked S.I. is closed by date as it arrives (`core.status`). A page that
    cannot be read leaves the ingest as it was and says so in `result.status`.
    """
    ids = {inst.national_id for doc in result.parsed for inst in doc.instruments if inst.national_id}
    adapter = get_adapter(jurisdiction)
    relations: list[InstrumentRelationIR] = []
    for ref in adapter.status_refs(sorted(ids)):
        try:
            snapshot = adapter.fetch(ref, http)
            relations += adapter.parse(snapshot.raw_content, ref, snapshot).relations
        except Exception as exc:  # the act is ingested either way
            result.status["error"] = f"{ref.source_id}: {exc}"
    return relations, ids


def run_status_check(
    jurisdiction: str,
    database_url: str,
    *,
    national_ids: list[str] | None = None,
    ingest_missing: bool = True,
    trigger: Trigger = Trigger.MANUAL,
) -> legal_status.StatusStats:
    """Read the register's pages for held acts (all of the country's, or `national_ids`) and apply them.

    With `ingest_missing`, a repealing instrument the register names without a
    date is ingested first, so its commencement can date the repeal.
    """
    code = jurisdiction.upper()
    adapter = get_adapter(code)
    with connect(database_url) as conn:
        ids = national_ids or [
            row[0]
            for row in conn.execute(
                "SELECT i.national_id FROM instruments i JOIN jurisdictions j ON j.id = i.jurisdiction_id "
                "WHERE j.code = %s AND i.national_id IS NOT NULL",
                (code,),
            ).fetchall()
        ]
    refs = adapter.status_refs(ids)
    if not refs:
        return legal_status.StatusStats()
    relations: list[InstrumentRelationIR] = []
    missing = 0
    with fetch_run(database_url, refs[0].source_code, "status-0.1", trigger) as run:
        with SnapshotClient(run.store) as http:
            for ref in refs:
                try:
                    snapshot = adapter.fetch(ref, http)
                except RuntimeError:  # the register lags the newest acts: no page for them yet
                    missing += 1
                    continue
                relations += adapter.parse(snapshot.raw_content, ref, snapshot).relations
        run.stats = {"pages": len(refs), "pages_missing": missing, "relations": len(relations)}
    wanted = set(ids)
    if ingest_missing:
        with connect(database_url) as conn:
            repealers = legal_status.missing_repealers(conn, code, [r for r in relations if r.to_ref in wanted])
        for national_id in repealers:
            try:
                run_database_ingest(code, national_id, database_url, trigger=trigger)
            except Exception:  # dated by nothing, the repeal is recorded and left open
                continue
    with connect(database_url) as conn:
        stats = legal_status.apply_status(conn, code, relations, only=wanted)
    stats.pages, stats.pages_missing = len(refs), missing
    return stats


def reparse_snapshots(
    jurisdiction: str,
    database_url: str,
    *,
    url_like: str = "%",
    limit: int | None = None,
    on_progress=None,
) -> ReparseStats:
    """Re-run the parser and loader over archived snapshots — no fetch.

    Archive-first pays off here: a parser change (keeping Legifrance's NOTA,
    say) reaches every document already ingested by replaying the stored
    bytes, so the corpus never depends on the source still serving them. The
    SourceRef a snapshot was fetched for is stored with it
    (`fetch_snapshots.metadata.source_ref`); for snapshots archived before
    16 Nov 2026 the adapter rebuilds it from the URL (FR, ES), and the rest
    are skipped and counted, as are failed fetches (a non-2xx status). Contributed documents (`contributed.reparse_documents`,
    which shares `core.reparse.reload`) and Country Reports are never read here. Loading is the ordinary idempotent upsert:
    unchanged texts keep their hash, changed ones get new chunks, and their
    embeddings turn stale for `embeddings build` to refresh.
    """
    jurisdiction_code = jurisdiction.upper()
    adapter = get_adapter(jurisdiction_code)
    stats = ReparseStats()
    with connect(database_url) as conn:
        rows = conn.execute(
            """
            SELECT fs.id, fs.url, fs.http_status, fs.content_type, fs.content_hash, fs.raw_content,
                   s.code AS source_code, fs.metadata -> 'source_ref' AS source_ref
            FROM fetch_snapshots fs
            JOIN sources s ON s.id = fs.source_id
            JOIN jurisdictions j ON j.id = s.jurisdiction_id
            WHERE j.code = %s AND fs.url LIKE %s AND fs.raw_content IS NOT NULL
              AND s.fetch_skill NOT IN ('core/contributed', 'core/country_reports')
            ORDER BY fs.retrieved_at
            """
            + (" LIMIT %s" if limit else ""),
            (jurisdiction_code, url_like, *([limit] if limit else [])),
        ).fetchall()
        loader = LegislationLoader(conn)
        for row in rows:
            snapshot_id, url, status, ctype, chash, raw, source_code, stored_ref = row
            stats.snapshots += 1
            if status is not None and not 200 <= status < 300:
                # A failed fetch is archived too (779 BOE «La información
                # solicitada no existe» envelopes, before the gazette fallback),
                # but it is no document: parsing one raised and ended the replay.
                stats.skipped += 1
                continue
            ref = SourceRef.model_validate(stored_ref) if stored_ref else adapter.source_ref_from_url(url, source_code)
            if ref is None:
                stats.skipped += 1
                continue
            snapshot = Snapshot(
                id=snapshot_id,
                source_code=source_code,
                url=url,
                http_status=status,
                content_type=ctype,
                content_hash=chash,
                raw_content=bytes(raw),
            )
            doc = adapter.parse(snapshot.raw_content, ref, snapshot)
            stats.parsed += 1
            if doc.instruments:
                reload(conn, loader, doc, stats)
            if on_progress is not None:
                on_progress(stats)
    return stats


def _ingest_refs(
    adapter,
    refs: list[SourceRef],
    http: SnapshotClient,
    max_items: int = 500,
    on_fetch: OnFetch | None = None,
) -> PipelineResult:
    """Run the common fetch-parse-expand loop for resolved source references."""
    result = PipelineResult()
    pending = list(refs)
    seen: set[tuple[str, str]] = set()
    while pending and len(seen) < max_items:
        ref = pending.pop(0)
        ref_key = (ref.source_code, ref.source_id)
        if ref_key in seen:
            continue
        seen.add(ref_key)
        snapshot = adapter.fetch(ref, http)
        parsed = adapter.parse(snapshot.raw_content, ref, snapshot)
        result.parsed.append(parsed)
        followups = adapter.expand(parsed)
        result.queued.extend(followups)
        pending.extend(item.ref for item in followups)
        if on_fetch is not None:
            on_fetch(FetchEvent(ref, snapshot, parsed, followups, len(result.parsed), len(pending)))
    return result


def _result_stats(result: PipelineResult, trigger: Trigger) -> dict[str, int | str]:
    """Summarize an ingest result for fetch_runs.stats."""
    return {
        "trigger": trigger.value,
        "parsed_docs": len(result.parsed),
        "queued": len(result.queued),
        **LoadStats.total(result.loaded).as_dict(),
    }
