"""A finding from outside the pipeline, as a review-queue proposal.

An analyst's own assistant (Claude or another MCP client) researched a
parameter and found its value; the MCP server submits it here on the analyst's
behalf. The finding becomes the pending queue item of that (parameter, system
year), marked as an external assistant's, and waits for a human Accept in the
review UI like any proposal: nothing is decided here.

The rules a pipeline proposal obeys apply unchanged, because this module uses
the pipeline's own functions for them:

- the quote must be found in the cited corpus chunk (`quotes.quote_span`, the
  check behind `supporting_extract`); a finding whose quote fails is refused,
  with the passage it was probably copying;
- the cited chunk must not be a Country Report (trust class `context`);
- routing, the unchanged window and the exported record are the diff step's
  (`routing.py`).

No model is called and no critic reads the finding: the item's critique says
so, and the reviewer is the check. The write itself is
`params.submit_external_finding()`, which stamps `session_user` and refuses a
decided item or one re-run since it was read.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, date, datetime

import psycopg
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import paramdb, queue_store, quotes
from .derivation import _values_sane, extract_states
from .issues import GUIDANCE_ONLY
from .routing import _current_value, _merge_record, _unchanged_window, _values_equal
from .schema import (
    Bracket,
    CritiqueReport,
    LegalStatus,
    Lineage,
    ParameterRecord,
    ParameterValue,
    ProposalDraft,
    Reference,
    RetrievalHit,
    ReviewItem,
    Routing,
    SourceTrustClass,
    SourceType,
    TemporalBasis,
    income_year_for,
    system_year_anchor,
)

#: First line of the item's critique: who proposed it and what was not checked.
NOT_REVIEWED_NOTE = (
    "note: proposed by an external assistant and submitted through the MCP server; "
    "the quote was verified in the cited text, but no critic reviewed the proposal"
)


class FindingRefused(ValueError):
    """The finding cannot be queued; the message says what to correct."""


class ExternalFinding(BaseModel):
    """What an external assistant found for one parameter and system year."""

    model_config = ConfigDict(extra="forbid")

    #: The value in EUROMOD's unit (a rate held as `/1` is 0.2, not 20).
    value: float | None = None
    #: A bracket schedule, for a `group:` target: lower threshold of each band
    #: with its rate or amount.
    brackets: list[Bracket] | None = None
    valid_from: date
    valid_to: date | None = None
    #: `chunks.id` of the corpus chunk the quote is copied from.
    chunk_id: str
    supporting_extract: str = Field(min_length=1)
    legal_status: LegalStatus = LegalStatus.ENACTED_IN_FORCE
    official_journal_date: date | None = None
    #: Link to the official text, shown to the reviewer.
    source_url: str | None = None
    #: The assistant's own account: reasoning, conversion, caveats.
    note: str | None = None
    #: What the assistant calls itself («Claude Fable 5.2»). Declared, not verified.
    assistant: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def _one_value(self) -> ExternalFinding:
        if (self.value is None) == (self.brackets is None):
            raise ValueError("give either value (a number) or brackets (a schedule), not both")
        return self


_CHUNK_SQL = """
SELECT c.id::text AS chunk_id, c.content, c.context_header, c.char_start,
       u.citation, t.lang, v.validity::text AS validity, v.version_status,
       i.source_trust_class
FROM chunks c
JOIN unit_texts t          ON t.id = c.unit_text_id
JOIN legal_unit_versions v ON v.id = t.version_id
JOIN legal_units u         ON u.id = v.legal_unit_id
JOIN instruments i         ON i.id = u.instrument_id
WHERE c.id = %s::uuid
"""


def load_target(conn: psycopg.Connection, target: str) -> ParameterRecord:
    """The record of a `euromod://…` target, a parameter key or a `group:<id>` schedule."""
    try:
        if target.startswith("group:"):
            return paramdb.load_group_record(conn, target.removeprefix("group:"))
        return paramdb.load_record(conn, target)
    except (KeyError, ValueError) as exc:
        raise FindingRefused(f"unknown parameter {target!r}: {exc}") from exc


def _cited_chunk(conn: psycopg.Connection, chunk_id: str) -> dict:
    try:
        uuid.UUID(chunk_id)
    except ValueError as exc:
        raise FindingRefused(
            f"chunk_id {chunk_id!r} is not a chunk id: use the chunk_id of a search_legislation result"
        ) from exc
    with conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
        row = cur.execute(_CHUNK_SQL, (chunk_id,)).fetchone()
    if row is None:
        raise FindingRefused(f"chunk {chunk_id} is not in the legislation database")
    if row["source_trust_class"] == SourceTrustClass.CONTEXT.value:
        raise FindingRefused(
            "the cited chunk belongs to a EUROMOD Country Report: it describes the model and is never evidence. "
            "Cite the legal text it points to."
        )
    return row


def _date_issue(record: ParameterRecord, year: int, finding: ExternalFinding) -> str | None:
    """A date that cannot belong to the system year, else None.

    Looser than the pipeline's date checks on purpose: only what is certainly
    wrong is refused, the reviewer reads the rest.
    """
    if finding.valid_to is not None and finding.valid_to < finding.valid_from:
        return f"valid_to {finding.valid_to} is before valid_from {finding.valid_from}"
    if finding.valid_from > date(year, 12, 31):
        return f"valid_from {finding.valid_from} is after system year {year}"
    basis = record.information.temporal_basis
    first_day = date(income_year_for(year), 1, 1) if basis == TemporalBasis.INCOME_YEAR else date(year, 1, 1)
    if finding.valid_to is not None and finding.valid_to < first_day:
        return f"the value ends on {finding.valid_to}, before the period system year {year} covers"
    return None


def _figures(finding: ExternalFinding) -> list[float]:
    if finding.brackets is None:
        return [float(finding.value)]
    figures = []
    for bracket in finding.brackets:
        figures += [f for f in (bracket.threshold, bracket.rate, bracket.amount) if f]
    return figures


def build_item(conn: psycopg.Connection, target: str, year: int, finding: ExternalFinding) -> ReviewItem:
    """The pending queue item this finding becomes; raises FindingRefused.

    Reads only. `conn` needs SELECT on the params and legislation tables.
    """
    record = load_target(conn, target)
    info = record.information
    as_of = system_year_anchor(year)
    chunk = _cited_chunk(conn, finding.chunk_id)

    span = quotes.quote_span(chunk["content"], finding.supporting_extract)
    if span is None:
        closest = quotes.closest_passage(chunk["content"], finding.supporting_extract)
        hint = f" The passage it resembles reads: «{closest}»" if closest else ""
        raise FindingRefused(
            "the supporting_extract is not found word for word in the cited chunk. Copy it from the chunk's "
            f"content exactly, in the original language, or cite the chunk that holds it.{hint}"
        )
    base = chunk["char_start"] or 0
    offsets = (base + span[0], base + span[1])

    current = _current_value(record, as_of)
    if current is not None and current.source_type == SourceType.NATIONAL_TEAM:
        raise FindingRefused(
            "EUROMOD holds this value from the national team (source type national_team): "
            "it is not updated from legislation"
        )
    if info.value_type == "bracket_schedule" and finding.brackets is None:
        raise FindingRefused("this target is a bracket schedule: give brackets, not a single value")
    if info.value_type != "bracket_schedule" and finding.brackets is not None:
        raise FindingRefused("this target holds one value: give value, not brackets")

    trust = SourceTrustClass(chunk["source_trust_class"])
    run_id = f"{datetime.now(UTC):%Y-%m-%dT%H:%MZ}#{info.country.lower()}-mcp-{uuid.uuid4().hex[:6]}"
    hit = RetrievalHit(
        chunk_id=chunk["chunk_id"],
        citation=chunk["citation"],
        context_header=chunk["context_header"],
        method="external",
        source_trust_class=trust,
        validity=chunk["validity"],
        version_status=chunk["version_status"],
        lang=chunk["lang"],
        content=chunk["content"],
    )
    proposed = ParameterValue(
        value=finding.brackets if finding.brackets is not None else finding.value,
        valid_from=finding.valid_from,
        valid_to=finding.valid_to,
        legal_status=finding.legal_status,
        source_type=(
            SourceType.ADMINISTRATIVE_GUIDANCE if trust == SourceTrustClass.GUIDANCE else SourceType.LEGISLATION
        ),
        official_journal_date=finding.official_journal_date,
        references=[
            Reference(
                title=chunk["citation"] or chunk["context_header"] or "cited chunk",
                href=finding.source_url,
                supporting_extract=finding.supporting_extract,
                extract_offsets=offsets,
                jrc_database_id=chunk["chunk_id"],
                source_trust_class=trust,
            )
        ],
        lineage=Lineage(
            proposed_by="external_assistant",
            run_id=run_id,
            model=finding.assistant,
            model_answer=finding.note,
            confidence=finding.confidence,
            retrieval_trace=[hit.model_copy(update={"content": ""})],
        ),
    )

    draft = ProposalDraft(found=True, value_scalar=finding.value, value_brackets=finding.brackets)
    date_issue = _date_issue(record, year, finding)
    report = CritiqueReport(
        schema_valid=True,
        citation_verified=True,
        extract_offsets=offsets,
        dates_consistent=date_issue is None,
        values_sane=_values_sane(info.unit, draft),
        issues=[NOT_REVIEWED_NOTE],
    )
    if date_issue:
        report.issues.append(date_issue)
    if not report.values_sane:
        report.issues.append("values fail sanity checks (unit range or bracket order)")
    missing = [f for f in _figures(finding) if not extract_states(finding.supporting_extract, f)]
    if missing:
        report.issues.append(
            "the quote does not state "
            + ", ".join(f"{f:g}" for f in missing)
            + " as such: check the conversion or derivation in the assistant's note"
        )
    if trust == SourceTrustClass.GUIDANCE:
        report.issues.append(GUIDANCE_ONLY)
    report.verdict = "pass" if report.dates_consistent and report.values_sane else "fail"

    if current is None:
        routing = Routing.NEW
    elif _values_equal(current.value, proposed.value):
        routing = Routing.UNCHANGED
        proposed = _unchanged_window(proposed, current)
    else:
        routing = Routing.CHANGED

    return ReviewItem(
        id=queue_store.item_id(info.country, info.model_target, year),
        run_id=run_id,
        created_at=datetime.now(UTC),
        country=info.country,
        model_target=info.model_target,
        as_of=as_of,
        system_year=year,
        value_type=info.value_type,
        unit=info.unit,
        label=(info.short_label or info.label or {}).get("en"),
        routing=routing,
        current_value=current,
        proposed_value=proposed,
        critique=report,
        guidance_only=trust == SourceTrustClass.GUIDANCE,
        retrieval_trace=[hit],
        proposed_record=_merge_record(record, proposed, as_of, routing),
        parameter_ref=target,
        external_finding={
            "assistant": finding.assistant,
            "source_url": finding.source_url,
            "note": finding.note,
        },
    )


def submit(conn: psycopg.Connection, target: str, year: int, finding: ExternalFinding) -> ReviewItem:
    """Queue the finding under the connection's login; returns the item written.

    The queue row is read first so the item records what it replaces, and the
    function refuses if that row was re-run or decided in between.
    """
    item = build_item(conn, target, year, finding)
    row = conn.execute(
        "SELECT status, run_id, routing FROM params.review_queue WHERE item_id = %s", (item.id,)
    ).fetchone()
    replaces_run = None
    if row is not None:
        status, replaces_run, routing = row
        if status != "pending":
            raise FindingRefused(
                f"{item.id} was already reviewed ({status}): a finding does not replace a human decision. "
                "Tell the reviewer what you found instead."
            )
        item.external_finding["replaces"] = {"run_id": replaces_run, "routing": routing}
    try:
        conn.execute(
            "SELECT params.submit_external_finding(%s::jsonb, %s)",
            (json.dumps(item.model_dump(mode="json"), ensure_ascii=False), replaces_run),
        )
    except psycopg.errors.RaiseException as exc:
        conn.rollback()
        raise FindingRefused(exc.diag.message_primary or str(exc)) from exc
    conn.commit()
    return item
