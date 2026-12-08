"""What a register says later revoked or amended an act, applied by date.

A country adapter may know a register of later effects on its acts (Ireland:
the eISB Legislation Directory, `countries/ie/directory.py`). Its pages parse to
`InstrumentRelationIR`s only; this module, country-neutral, applies them:

- **A repeal ends the act on the day it takes effect, never on the day we read
  it.** Validity carries the date, so a text revoked in 2026 still answers for a
  2025 reference date. The date is the one the register states («Revoked on
  31 January 2026»), else the commencement of the instrument that made the
  repeal — its earliest version start, once held. With neither, the relation is
  recorded and nothing is closed: an early guess would hide law in force. Every
  version still running on that date ends there, status `repealed`, with the
  repeal in `amendment_note.revoked` (as BOE's repeal date does for Spain);
  «with saver» is closed too and says so.
- **An amendment is recorded, not applied:** the act is held as made, so its
  article keeps its text; the relation (`amends`/`inserts`, to the article when
  the register names one: `to_unit`, its national id, resolved to `to_unit_id`
  when held) tells the workflow which later text changed it from when
  (`nomoscope_workflow.amendments`).

Relations from the register replace the register's earlier ones for the same
act (`metadata.source`), so a re-read restates them; the loader's own relations
are never touched.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import date
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from nomotheca_ingest.core.ir import InstrumentRelationIR
from nomotheca_ingest.core.loader import unit_by_national_id


@dataclass
class StatusStats:
    pages: int = 0
    pages_missing: int = 0
    relations: int = 0
    recorded: int = 0
    repeals: int = 0
    closed_instruments: int = 0
    closed_versions: int = 0
    repeals_without_date: int = 0
    amendments: int = 0
    not_held: int = 0

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


def instrument_id(conn: Connection, jurisdiction: str, national_id: str | None) -> UUID | None:
    if not national_id:
        return None
    row = conn.execute(
        "SELECT i.id FROM instruments i JOIN jurisdictions j ON j.id = i.jurisdiction_id "
        "WHERE (j.code = %s OR j.parent_id = (SELECT id FROM jurisdictions WHERE code = %s)) AND i.national_id = %s "
        "LIMIT 1",
        (jurisdiction.upper(), jurisdiction.upper(), national_id),
    ).fetchone()
    return row[0] if row else None


def instrument_start(conn: Connection, instrument: UUID) -> date | None:
    """When an act starts applying: its earliest version start (an S.I.'s «come into operation»)."""
    row = conn.execute(
        "SELECT min(lower(v.validity)) FROM legal_unit_versions v JOIN legal_units u ON u.id = v.legal_unit_id "
        "WHERE u.instrument_id = %s",
        (instrument,),
    ).fetchone()
    return row[0] if row else None


def missing_repealers(conn: Connection, jurisdiction: str, relations: Iterable[InstrumentRelationIR]) -> list[str]:
    """Repealing instruments to ingest: the repeal states no date, the repealed act is held, the repealer is not."""
    wanted = []
    for relation in relations:
        if relation.relation_type != "repeals" or relation.metadata.get("on") or not relation.from_ref:
            continue
        if instrument_id(conn, jurisdiction, relation.to_ref) and not instrument_id(
            conn, jurisdiction, relation.from_ref
        ):
            wanted.append(relation.from_ref)
    return list(dict.fromkeys(wanted))


def apply_status(
    conn: Connection, jurisdiction: str, relations: Iterable[InstrumentRelationIR], *, only: set[str] | None = None
) -> StatusStats:
    """Record a register's relations and close the acts it says are repealed, by date.

    `only`: apply to these repealed/amended acts alone (an ingest applies the
    page of the S.I. it loaded, not its 49 neighbours).
    """
    stats = StatusStats()
    by_target: dict[UUID, list[tuple[InstrumentRelationIR, UUID | None]]] = {}
    for relation in relations:
        if only is not None and relation.to_ref not in only:
            continue
        stats.relations += 1
        target = instrument_id(conn, jurisdiction, relation.to_ref)
        if target is None:
            stats.not_held += 1
            continue
        by_target.setdefault(target, []).append((relation, instrument_id(conn, jurisdiction, relation.from_ref)))

    for target, items in by_target.items():
        source = items[0][0].metadata.get("source")
        conn.execute(
            "DELETE FROM instrument_relations WHERE to_instrument_id = %s AND metadata->>'source' = %s",
            (target, source),
        )
        for relation, actor in items:
            effective = _effective_date(conn, relation, actor)
            if relation.relation_type == "repeals":
                stats.repeals += 1
                if effective is None:
                    stats.repeals_without_date += 1
                else:
                    closed = close_instrument(conn, target, effective, relation)
                    stats.closed_versions += closed
                    stats.closed_instruments += 1 if closed else 0
            else:
                stats.amendments += 1
            if actor is None:
                continue  # instrument_relations needs the acting instrument
            unit = unit_by_national_id(conn, target, relation.to_unit)
            metadata = {**relation.metadata, **({"to_unit": relation.to_unit} if relation.to_unit else {})}
            conn.execute(
                """
                INSERT INTO instrument_relations
                  (from_instrument_id, to_instrument_id, to_unit_id, relation_type, effective_date, metadata)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (actor, target, unit, relation.relation_type, effective, Jsonb(metadata)),
            )
            stats.recorded += 1
    return stats


def close_instrument(conn: Connection, instrument: UUID, on: date, relation: InstrumentRelationIR) -> int:
    """End every version of the act still running on `on` there; how many were closed.

    Only shortens validity (never reopens), like `LegislationLoader._revise_version`,
    so a later re-ingest of the act keeps the end.
    """
    note = {
        "revoked": {
            "on": on.isoformat(),
            "by": relation.from_ref or None,
            "provision": relation.metadata.get("by_provision"),
            "saver": bool(relation.metadata.get("saver")),
            "source": relation.metadata.get("source"),
            "as_stated": bool(relation.metadata.get("on")),
        }
    }
    result = conn.execute(
        """
        UPDATE legal_unit_versions v
        SET validity = daterange(lower(v.validity), %(on)s::date, '[)'),
            version_status = CASE WHEN v.version_status = 'in_force' THEN 'repealed' ELSE v.version_status END,
            amendment_note = coalesce(v.amendment_note, '{}'::jsonb) || %(note)s::jsonb
        FROM legal_units u
        WHERE u.id = v.legal_unit_id AND u.instrument_id = %(instrument)s
          AND lower(v.validity) < %(on)s::date
          AND (upper_inf(v.validity) OR upper(v.validity) > %(on)s::date)
        """,
        {"on": on, "note": Jsonb(note), "instrument": instrument},
    )
    return result.rowcount or 0


def _effective_date(conn: Connection, relation: InstrumentRelationIR, actor: UUID | None) -> date | None:
    if relation.effective_date:
        return relation.effective_date
    stated = relation.metadata.get("on")
    if stated:
        return date.fromisoformat(stated)
    return instrument_start(conn, actor) if actor is not None else None
