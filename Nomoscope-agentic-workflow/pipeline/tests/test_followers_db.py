"""Retrieval followers on fixture rows: `implements` down from a retrieved provision (ADR 0007), and
the amendments of a retrieved section of a principal act held as enacted.

Needs the dev Postgres (docker compose up -d at the repo root); skipped when it
is not reachable. Every row is written in a transaction that is rolled back.
"""

from __future__ import annotations

import os
from datetime import date
from uuid import uuid4

import psycopg
import pytest
from nomoscope_workflow.amendments import amendments_of_retrieved_sections
from nomoscope_workflow.delegated import delegated_instruments
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

DATABASE_URL = os.environ.get("WORKFLOW_DATABASE_URL", "postgresql://jrc:jrc@localhost:5434/legislation")


@pytest.fixture
def conn():
    if "localhost" not in DATABASE_URL and "127.0.0.1" not in DATABASE_URL:
        pytest.skip("writes fixture rows: local dev database only")
    try:
        connection = psycopg.connect(DATABASE_URL, connect_timeout=3, row_factory=dict_row)
    except Exception as exc:  # pragma: no cover - environment-dependent
        pytest.skip(f"dev Postgres not reachable ({exc.__class__.__name__}: {exc})")
    yield connection
    connection.close()


class _Corpus:
    def __init__(self, conn) -> None:
        self.conn = conn
        source = conn.execute("SELECT id FROM sources WHERE code = 'IE-EISB'").fetchone()["id"]
        run = conn.execute(
            "INSERT INTO fetch_runs (source_id, skill_version, trigger) VALUES (%s, 'test', 'manual') RETURNING id",
            (source,),
        ).fetchone()["id"]
        self.snapshot = conn.execute(
            "INSERT INTO fetch_snapshots (run_id, source_id, url, content_hash, raw_content) "
            "VALUES (%s, %s, %s, 'x', 'x') RETURNING id",
            (run, source, f"https://test.invalid/{uuid4()}"),
        ).fetchone()["id"]
        self.source = source
        self.jurisdiction = conn.execute("SELECT id FROM jurisdictions WHERE code = 'IE'").fetchone()["id"]

    def instrument(self, national_id: str, kind: str, title: str | None = None) -> str:
        return self.conn.execute(
            "INSERT INTO instruments (jurisdiction_id, source_id, instrument_type, national_id, title) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (self.jurisdiction, self.source, kind, national_id, Jsonb({"en": title or f"ZZ {national_id}"})),
        ).fetchone()["id"]

    def unit(
        self, instrument: str, national_id: str, text: str, starts: date, ordinal: int = 0, citation: str | None = None
    ) -> str:
        """One unit with one version, one English text and one chunk; returns the chunk id."""
        unit = self.conn.execute(
            "INSERT INTO legal_units (instrument_id, unit_type, path, citation, national_id, ordinal) "
            "VALUES (%s, 'section', %s::ltree, %s, %s, %s) RETURNING id",
            (instrument, f"u_{uuid4().hex[:12]}", citation or f"ZZ {national_id}", national_id, ordinal),
        ).fetchone()["id"]
        version = self.conn.execute(
            "INSERT INTO legal_unit_versions (legal_unit_id, validity, fetch_snapshot_id) "
            "VALUES (%s, daterange(%s, NULL, '[)'), %s) RETURNING id",
            (unit, starts, self.snapshot),
        ).fetchone()["id"]
        config = "(SELECT config FROM lang_fts_config WHERE lang = 'en')"
        text_id = self.conn.execute(
            f"INSERT INTO unit_texts (version_id, lang, authenticity, content, content_hash, search_config) "
            f"VALUES (%s, 'en', 'authentic', %s, md5(%s), {config}) RETURNING id",
            (version, text, text),
        ).fetchone()["id"]
        return str(
            self.conn.execute(
                f"INSERT INTO chunks (unit_text_id, seq, char_start, char_end, content, context_header, search_config) "
                f"VALUES (%s, 0, 0, %s, %s, %s, {config}) RETURNING id",
                (text_id, len(text), text, f"ZZ {national_id}"),
            ).fetchone()["id"]
        )

    def relation(self, kind: str, source: str, target: str, to_unit: str | None = None, on: date | None = None) -> None:
        self.conn.execute(
            "INSERT INTO instrument_relations (from_instrument_id, to_instrument_id, relation_type, effective_date, metadata) "
            "VALUES (%s, %s, %s, %s, %s)",
            (source, target, kind, on, Jsonb({"to_unit": to_unit} if to_unit else {})),
        )


def test_an_si_made_under_a_retrieved_section_joins_the_hits_and_one_not_yet_made_does_not(conn):
    with conn.transaction(force_rollback=True):
        corpus = _Corpus(conn)
        act = corpus.instrument("1905/act/9", "act")
        revised = corpus.instrument("1905/act/9/revised", "act")
        section = corpus.unit(
            act, "1905/act/9/section/4", "4. The rate shall be as may be prescribed.", date(1905, 1, 1)
        )
        restated = corpus.unit(
            revised, "1905/act/9/revised/section/4", "4. The rate shall be as may be prescribed.", date(2020, 1, 1)
        )
        corpus.relation("codifies", revised, act)

        made = corpus.instrument("1924/si/8", "statutory_instrument")
        rate = corpus.unit(made, "1924/si/8/reg_2", "2. The rate is 4.1 per cent.", date(2024, 10, 1), ordinal=2)
        corpus.relation("implements", made, act, "1905/act/9/section/4", date(2024, 10, 1))
        later = corpus.instrument("1926/si/1", "statutory_instrument")
        corpus.unit(later, "1926/si/1/reg_2", "2. The rate is 4.2 per cent.", date(2026, 1, 1))
        corpus.relation("implements", later, act, "1905/act/9/section/4", date(2026, 1, 1))
        elsewhere = corpus.instrument("1924/si/9", "statutory_instrument")
        corpus.unit(elsewhere, "1924/si/9/reg_1", "1. Another section's figure.", date(2024, 1, 1))
        corpus.relation("implements", elsewhere, act, "1905/act/9/section/5", date(2024, 1, 1))

        for retrieved in (section, restated):  # the Act's section, or the revision restating it
            hits = delegated_instruments(conn, "IE", "en", date(2025, 7, 1), [retrieved])
            assert [(h.chunk_id, h.method) for h in hits] == [(rate, "delegated")]
        assert delegated_instruments(conn, "IE", "en", date(2025, 7, 1), [rate]) == []
        # Ranked by the query when there is one (no vector held here: nothing, but the query runs).
        zero = "[" + ",".join(["0.1"] * 1024) + "]"
        assert delegated_instruments(conn, "IE", "en", date(2025, 7, 1), [section], zero) == []


def test_the_amendments_of_a_retrieved_section_join_the_hits_held_figure_first(conn):
    with conn.transaction(force_rollback=True):
        corpus = _Corpus(conn)
        taxes = corpus.instrument("1997/act/99", "act", "ZZ Taxes Act 1997")
        section = corpus.unit(
            taxes,
            "1997/act/99/section/15",
            "15.—(1) Income tax shall be charged as set out in the Table.",
            date(2022, 1, 1),
            citation="ZZ Taxes Act 1997, s. 15",
        )

        def finance_act(national_id, title, starts, text, principal="ZZ Taxes Act 1997"):
            act = corpus.instrument(national_id, "act", title)
            corpus.unit(
                act,
                f"{national_id}/section/1",
                f"1. In this Act “Principal Act” means the {principal};",
                starts,
                citation=f"{title}, s. 1",
            )
            return corpus.unit(act, f"{national_id}/section/3", text, starts, citation=f"{title}, s. 3")

        older = finance_act(
            "2023/act/99",
            "ZZ Finance Act 2023",
            date(2024, 1, 1),
            "3. The Principal Act is amended— (a) in section 15— the Table: The first €42,000 | 20 per cent",
        )
        newer = finance_act(
            "2024/act/99",
            "ZZ Finance Act 2024",
            date(2025, 1, 1),
            "3. The Principal Act is amended— (a) in section 15— the Table: The first €44,000 | 20 per cent",
        )
        finance_act(
            "2025/act/99",
            "ZZ Finance Act 2025",
            date(2025, 12, 23),  # for the year after
            "3. The Principal Act is amended— (a) in section 15— the Table: The first €46,000 | 20 per cent",
        )
        finance_act(
            "2024/act/98",
            "ZZ Family Courts Act 2024",
            date(2025, 1, 1),  # another act's section 15
            "3. The Principal Act is amended— (a) in section 15— the court may",
            principal="ZZ Courts Act 1981",
        )

        held = [r"(?<![\d.,])42[ ,.]?000(?![\d])"]
        hits = amendments_of_retrieved_sections(conn, ["IE"], date(2025, 7, 1), [section], held)
        assert [(h.chunk_id, h.method) for h in hits] == [(older, "amending"), (newer, "amending")]
        # An amending provision is not followed this way (`later_amendments` is for it).
        assert amendments_of_retrieved_sections(conn, ["IE"], date(2025, 7, 1), [newer], held) == []


def test_the_workflow_weighs_the_keyword_leg_at_half(conn):
    from nomoscope_workflow import retrieval

    with conn.transaction(force_rollback=True):
        corpus = _Corpus(conn)
        act = corpus.instrument("1905/act/7", "act")
        chunk = corpus.unit(act, "1905/act/7/section/1", "1. The zzquokka allowance is paid weekly.", date(1905, 1, 1))
        args = (conn, "IE", "en", date(2025, 7, 1), "zzquokka allowance", 1, 5)
        (half,) = [h for h in retrieval.hybrid_search(*args) if h.chunk_id == chunk]
        (full,) = [h for h in retrieval.hybrid_search(*args, fts_weight=1.0) if h.chunk_id == chunk]
        assert full.score == pytest.approx(1.0 / 61)
        assert half.score == pytest.approx(retrieval.FTS_WEIGHT / 61) and retrieval.FTS_WEIGHT == 0.5
