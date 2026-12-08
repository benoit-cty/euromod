"""core.status closes a repealed act on the day the repeal takes effect, never without a date (stack up; rolled back)."""

from __future__ import annotations

import os
from datetime import date
from uuid import uuid4

import psycopg
import pytest
from nomotheca_ingest.core import status
from nomotheca_ingest.core.ir import (
    InstrumentIR,
    InstrumentRelationIR,
    ParsedDoc,
    SourceRef,
    TextIR,
    UnitIR,
    VersionIR,
)
from nomotheca_ingest.core.loader import LegislationLoader

DB_URL = os.environ.get("EUROMOD_DATABASE_URL", "postgresql://jrc:jrc@localhost:5434/legislation")


@pytest.fixture
def conn():
    try:
        connection = psycopg.connect(DB_URL, connect_timeout=2)
    except psycopg.OperationalError:
        pytest.skip("database not reachable")
    yield connection
    connection.close()


def _si(
    snapshot_id,
    national_id: str,
    starts: date,
    *,
    token: str = "reg_1",
    instrument_type: str = "statutory_instrument",
    relations: list[InstrumentRelationIR] | None = None,
) -> ParsedDoc:
    ref = SourceRef(jurisdiction="IE", source_code="IE-EISB", source_id=national_id, source_type="statutory_instrument")
    unit = UnitIR(
        path=token.replace("/", "_"),
        unit_type="regulation",
        citation=f"ZZ {national_id}, {token}",
        national_id=f"{national_id}/{token}",
        versions=[
            VersionIR(valid_from=starts, fetch_snapshot_id=snapshot_id, texts=[TextIR(lang="en", content="1. Text.")])
        ],
    )
    instrument = InstrumentIR(
        jurisdiction="IE",
        source_code="IE-EISB",
        instrument_type=instrument_type,
        national_id=national_id,
        title={"en": f"ZZ {national_id}"},
        units=[unit],
    )
    return ParsedDoc(ref=ref, instruments=[instrument], relations=relations or [])


def _repeal(by: str, target: str, on: str | None = None) -> InstrumentRelationIR:
    return InstrumentRelationIR(
        relation_type="repeals",
        from_ref=by,
        to_ref=target,
        metadata={"source": "test register", "on": on, "saver": False, "by_provision": "reg. 9"},
    )


def _validity(conn, national_id):
    return conn.execute(
        "SELECT v.validity::text, v.version_status, v.amendment_note->'revoked'->>'on' FROM legal_unit_versions v "
        "JOIN legal_units u ON u.id = v.legal_unit_id JOIN instruments i ON i.id = u.instrument_id WHERE i.national_id = %s",
        (national_id,),
    ).fetchone()


def _snapshot(conn):
    source = "(SELECT id FROM sources WHERE code = 'IE-EISB')"
    run = conn.execute(
        f"INSERT INTO fetch_runs (source_id, skill_version, trigger) VALUES ({source}, 'test', 'manual') RETURNING id"
    ).fetchone()[0]
    return conn.execute(
        f"INSERT INTO fetch_snapshots (run_id, source_id, url, content_hash, raw_content) "
        f"VALUES (%s, {source}, %s, 'x', 'x') RETURNING id",
        (run, f"https://test.invalid/{uuid4()}"),
    ).fetchone()[0]


def test_a_repeal_ends_the_act_on_its_date_and_only_with_one(conn):
    with conn.transaction(force_rollback=True):
        snap = _snapshot(conn)
        loader = LegislationLoader(conn)
        for national_id, starts in [
            ("1911/si/1", date(2011, 12, 30)),  # repealed by 1918/si/2, which starts 1 Jan 2019
            ("1918/si/2", date(2019, 1, 1)),
            ("1911/si/3", date(2011, 12, 30)),  # repealed on a stated date
            ("1911/si/4", date(2011, 12, 30)),  # repealed by an act we do not hold: no date
        ]:
            loader.load(_si(snap, national_id, starts))

        stats = status.apply_status(
            conn,
            "IE",
            [
                _repeal("1918/si/2", "1911/si/1"),
                _repeal("1926/act/9", "1911/si/3", on="2026-01-31"),
                _repeal("1999/si/99", "1911/si/4"),
            ],
        )

        assert _validity(conn, "1911/si/1") == ("[2011-12-30,2019-01-01)", "repealed", "2019-01-01")
        # A 2025 reference date still sees the act repealed in 2026.
        assert _validity(conn, "1911/si/3") == ("[2011-12-30,2026-01-31)", "repealed", "2026-01-31")
        assert _validity(conn, "1911/si/4") == ("[2011-12-30,)", "in_force", None)
        assert (stats.closed_instruments, stats.repeals_without_date) == (2, 1)
        # Recorded where the repealer is held; the others still closed or left open as above.
        assert stats.recorded == 1


def _relations(conn, national_id):
    return conn.execute(
        "SELECT r.relation_type, t.national_id, u.national_id, r.effective_date, r.metadata->>'to_unit' "
        "FROM instrument_relations r JOIN instruments f ON f.id = r.from_instrument_id "
        "LEFT JOIN instruments t ON t.id = r.to_instrument_id LEFT JOIN legal_units u ON u.id = r.to_unit_id "
        "WHERE f.national_id = %s ORDER BY 3 NULLS LAST, 5 NULLS LAST",
        (national_id,),
    ).fetchall()


def test_relations_point_at_the_provision_they_name_with_their_date(conn):
    with conn.transaction(force_rollback=True):
        snap = _snapshot(conn)
        loader = LegislationLoader(conn)
        loader.load(_si(snap, "1905/act/9", date(1905, 1, 1), token="section/4", instrument_type="act"))
        loader.load(_si(snap, "1906/act/3", date(1906, 1, 1), token="section/2", instrument_type="act"))
        loader.load(_si(snap, "1911/si/7", date(2011, 12, 30)))
        # An S.I. made under s. 4 of the held Act and s. 2 of one we do not hold.
        loader.load(
            _si(
                snap,
                "1924/si/8",
                date(2024, 10, 1),
                relations=[
                    InstrumentRelationIR(
                        relation_type="implements",
                        from_ref="1924/si/8",
                        to_ref="1905/act/9",
                        to_unit="1905/act/9/section/4",
                        effective_date=date(2024, 10, 1),
                    ),
                    InstrumentRelationIR(
                        relation_type="implements",
                        from_ref="1924/si/8",
                        to_ref="1906/act/1",
                        to_unit="1906/act/1/section/2",
                        effective_date=date(2024, 10, 1),
                    ),
                    # named by its title alone, written the old way: found among the instruments held
                    InstrumentRelationIR(
                        relation_type="implements",
                        from_ref="1924/si/8",
                        to_title="zz 1906/act/3,",
                        to_provision="section/2",
                        effective_date=date(2024, 10, 1),
                    ),
                    InstrumentRelationIR(
                        relation_type="implements",
                        from_ref="1924/si/8",
                        to_title="ZZ Unheld Act, 1907",
                        to_provision="section/1",
                        effective_date=date(2024, 10, 1),
                    ),
                ],
            )
        )
        assert _relations(conn, "1924/si/8") == [
            ("implements", "1905/act/9", "1905/act/9/section/4", date(2024, 10, 1), "1905/act/9/section/4"),
            ("implements", "1906/act/3", "1906/act/3/section/2", date(2024, 10, 1), "1906/act/3/section/2"),
            ("implements", None, None, date(2024, 10, 1), "1906/act/1/section/2"),  # kept as text until held
            ("implements", None, None, date(2024, 10, 1), None),
        ]
        # A register's «Art. 1 amended» finds reg_1 by its national id, whatever the citation says.
        status.apply_status(
            conn,
            "IE",
            [
                InstrumentRelationIR(
                    relation_type="amends",
                    from_ref="1924/si/8",
                    to_ref="1911/si/7",
                    to_unit="1911/si/7/reg_1",
                    metadata={"source": "test register", "provision": "Art. 1"},
                )
            ],
        )
        assert ("amends", "1911/si/7", "1911/si/7/reg_1", date(2024, 10, 1), "1911/si/7/reg_1") in _relations(
            conn, "1924/si/8"
        )


def test_a_reloaded_unit_takes_its_corrected_citation_and_keeps_its_identity(conn):
    with conn.transaction(force_rollback=True):
        snap = _snapshot(conn)
        loader = LegislationLoader(conn)
        loader.load(_si(snap, "1912/si/5", date(2012, 1, 1)))
        before = conn.execute("SELECT id FROM legal_units WHERE national_id = '1912/si/5/reg_1'").fetchone()[0]
        corrected = _si(snap, "1912/si/5", date(2012, 1, 1))
        unit = corrected.instruments[0].units[0]
        corrected.instruments[0].units[0] = unit.model_copy(
            update={"citation": "ZZ 1912/si/5, art. 1", "unit_type": "article"}
        )
        loader.load(corrected)
        assert conn.execute(
            "SELECT id, citation, unit_type FROM legal_units WHERE national_id = '1912/si/5/reg_1'"
        ).fetchall() == [(before, "ZZ 1912/si/5, art. 1", "article")]
