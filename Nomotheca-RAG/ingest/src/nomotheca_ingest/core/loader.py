"""Database loader for country-neutral legislation IR."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass, fields
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from nomotheca_ingest.core.chunker import chunk_text
from nomotheca_ingest.core.ir import (
    InstrumentIR,
    InstrumentRelationIR,
    ParsedDoc,
    TextIR,
    UnitIR,
    VersionIR,
)
from nomotheca_ingest.core.text import sha256_hex


@dataclass(slots=True)
class LoadStats:
    """Counts of rows touched by a loader run."""

    instruments: int = 0
    units: int = 0
    versions: int = 0
    texts: int = 0
    chunks: int = 0
    retained_chunks: int = 0  # cited chunks past the new end of a shrunken text
    relations: int = 0

    @classmethod
    def total(cls, items: Iterable[LoadStats]) -> LoadStats:
        """Sum several loads into one."""
        out = cls()
        for item in items:
            for f in fields(cls):
                setattr(out, f.name, getattr(out, f.name) + getattr(item, f.name))
        return out

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


def unit_by_national_id(conn: Connection, instrument: UUID | None, national_id: str | None) -> UUID | None:
    """The unit of `instrument` with this national id; None when either is not held."""
    if instrument is None or not national_id:
        return None
    row = conn.execute(
        "SELECT id FROM legal_units WHERE instrument_id = %s AND national_id = %s LIMIT 1",
        (instrument, national_id),
    ).fetchone()
    return row[0] if row else None


class LegislationLoader:
    """Load parsed legal instruments into the invariant legislation schema."""

    def __init__(self, conn: Connection) -> None:
        """Create a loader bound to an open psycopg connection."""
        self.conn = conn

    def load(self, doc: ParsedDoc) -> LoadStats:
        """Load all instruments in one parsed document inside a transaction."""
        stats = LoadStats()
        loaded: dict[str, UUID] = {}
        with self.conn.transaction():
            for instrument in doc.instruments:
                instrument_id = self._upsert_instrument(instrument)
                stats.instruments += 1
                if instrument.national_id:
                    loaded[instrument.national_id] = instrument_id
                unit_ids = self._upsert_units(instrument_id, instrument.units, stats)
                for unit in instrument.units:
                    for version in unit.versions:
                        version_id = self._upsert_version(unit_ids[unit.path], version)
                        stats.versions += 1
                        for text in version.texts:
                            text_id = self._upsert_text(version_id, text)
                            stats.texts += 1
                            self._replace_chunks(text_id, instrument, unit, version, text, stats)
            self._replace_relations(doc, loaded, stats)
        return stats

    def _replace_relations(self, doc: ParsedDoc, loaded: dict[str, UUID], stats: LoadStats) -> None:
        """Restate this document's relations, one edge type at a time.

        Restated rather than accumulated: re-running a document with a
        different link replaces the edges of that type instead of leaving both
        behind. Grouped by (source instrument, type) and cleared once per
        group, so a document that legitimately declares two edges of one type
        keeps both.
        """
        grouped: dict[tuple[UUID, str], list[InstrumentRelationIR]] = {}
        for relation in doc.relations:
            from_id = loaded.get(relation.from_ref) or self._instrument_id_by_national_id(
                doc.ref.jurisdiction, relation.from_ref
            )
            if from_id is None or not (relation.to_ref or relation.to_title):
                continue
            grouped.setdefault((from_id, relation.relation_type), []).append(relation)

        for (from_id, relation_type), relations in grouped.items():
            with self.conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM instrument_relations WHERE from_instrument_id = %s AND relation_type = %s",
                    (from_id, relation_type),
                )
            for relation in relations:
                self._insert_relation(from_id, doc.ref.jurisdiction, relation)
                stats.relations += 1

    def _insert_relation(self, from_id: UUID, jurisdiction: str, relation: InstrumentRelationIR) -> None:
        """Write one provenance edge.

        A target that is not in the corpus yet is kept as free text, so the
        reviewer's statement survives until the statute is ingested.
        """
        to_id = self._instrument_id_by_national_id(jurisdiction, relation.to_ref)
        to_national_id = relation.to_ref if to_id else None
        if to_id is None and relation.to_title:
            to_id, to_national_id = self._instrument_by_title(jurisdiction, relation.to_title)
        unit = relation.to_unit or (
            f"{to_national_id}/{relation.to_provision}" if to_national_id and relation.to_provision else None
        )
        unit_id = unit_by_national_id(self.conn, to_id, unit)
        metadata = {**relation.metadata, **({"to_unit": unit} if unit else {})}
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO instrument_relations
                  (from_instrument_id, to_instrument_id, to_unit_id, to_ref_text, relation_type,
                   effective_date, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    from_id,
                    to_id,
                    unit_id,
                    None if to_id else (relation.to_ref or relation.to_title),
                    relation.relation_type,
                    relation.effective_date,
                    Jsonb(metadata),
                ),
            )

    def _instrument_by_title(self, jurisdiction: str, title: str) -> tuple[UUID | None, str | None]:
        """The one instrument of a jurisdiction titled so (case, commas and full stops aside); none if two are."""
        rows = self.conn.execute(
            """
            SELECT DISTINCT i.id, i.national_id FROM instruments i
            JOIN jurisdictions j ON j.id = i.jurisdiction_id
            CROSS JOIN LATERAL jsonb_each_text(i.title) t(lang, value)
            WHERE j.code = %s
              AND lower(regexp_replace(regexp_replace(t.value, '[,.]', '', 'g'), '[[:space:]]+', ' ', 'g'))
                = lower(regexp_replace(regexp_replace(%s, '[,.]', '', 'g'), '[[:space:]]+', ' ', 'g'))
            LIMIT 2
            """,
            (jurisdiction.upper(), title),
        ).fetchall()
        return (rows[0][0], rows[0][1]) if len(rows) == 1 else (None, None)

    def _instrument_id_by_national_id(self, jurisdiction: str, national_id: str | None) -> UUID | None:
        """Find an instrument in a jurisdiction by the id its portal knows it by."""
        if not national_id:
            return None
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT i.id FROM instruments i
                JOIN jurisdictions j ON j.id = i.jurisdiction_id
                WHERE j.code = %s AND i.national_id = %s
                LIMIT 1
                """,
                (jurisdiction.upper(), national_id),
            )
            row = cur.fetchone()
        return row[0] if row else None

    def _upsert_instrument(self, instrument: InstrumentIR) -> UUID:
        """Insert or update an instrument using the schema natural key."""
        jurisdiction_id = self._jurisdiction_id(instrument.jurisdiction)
        source_id = self._source_id(instrument.source_code)
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO instruments
                  (jurisdiction_id, source_id, instrument_type, source_trust_class, eli,
                   national_id, title, adoption_date, publication_date, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s::jsonb)
                ON CONFLICT (source_id, national_id) DO UPDATE
                SET title = EXCLUDED.title,
                    eli = COALESCE(instruments.eli, EXCLUDED.eli),
                    source_trust_class = EXCLUDED.source_trust_class,
                    metadata = instruments.metadata || EXCLUDED.metadata
                RETURNING id
                """,
                (
                    jurisdiction_id,
                    source_id,
                    instrument.instrument_type,
                    instrument.source_trust_class.value,
                    instrument.eli,
                    instrument.national_id,
                    Jsonb(instrument.title),
                    instrument.adoption_date,
                    instrument.publication_date,
                    Jsonb(instrument.metadata),
                ),
            )
            return cur.fetchone()[0]

    def _existing_unit_id(self, instrument_id: UUID, unit: UnitIR) -> UUID | None:
        """Find the same article already loaded under a different structural path.

        A full-code ingest nests articles under their book/chapter (path
        'liv_1.art_197'); fetching that same article standalone — what the
        workflow's scout does — yields a flat path ('art_197'). Keyed on path
        alone the two become separate legal_units, and because the
        no-overlap EXCLUDE constraint is per legal_unit, a superseded
        consolidation then stays open-ended next to its replacement and can
        outrank it in retrieval. Match on the stable article identity first.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM legal_units
                WHERE instrument_id = %s
                  AND ((national_id IS NOT NULL AND national_id = %s)
                       OR (citation IS NOT NULL AND citation = %s))
                ORDER BY (national_id = %s) DESC, nlevel(path) DESC
                LIMIT 1
                """,
                (instrument_id, unit.national_id, unit.citation, unit.national_id),
            )
            row = cur.fetchone()
        return row[0] if row else None

    def _upsert_units(self, instrument_id: UUID, units: list[UnitIR], stats: LoadStats) -> dict[str, UUID]:
        """Insert or update structural units and return ids keyed by IR path."""
        unit_ids: dict[str, UUID] = {}
        for unit in sorted(units, key=lambda item: item.path.count(".")):
            parent_id = unit_ids.get(unit.parent_path) if unit.parent_path else None
            if not unit.is_container:
                existing = self._existing_unit_id(instrument_id, unit)
                if existing is not None:
                    # Same unit, perhaps named better: a parser that now cites an
                    # S.I.'s provision in its own term («art. 90», not «reg. 90»,
                    # ADR 0007) renames it; its id, national id and path stay.
                    self.conn.execute(
                        "UPDATE legal_units SET citation = %s, unit_type = %s "
                        "WHERE id = %s AND (citation IS DISTINCT FROM %s OR unit_type IS DISTINCT FROM %s)",
                        (unit.citation, unit.unit_type, existing, unit.citation, unit.unit_type),
                    )
                    unit_ids[unit.path] = existing
                    stats.units += 1
                    continue
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO legal_units
                      (instrument_id, parent_id, unit_type, ordinal, path, citation, eli,
                       national_id, is_container, metadata)
                    VALUES (%s, %s, %s, %s, %s::ltree, %s, %s, %s, %s, %s::jsonb)
                    ON CONFLICT (instrument_id, path) DO UPDATE
                    SET citation = EXCLUDED.citation,
                        eli = COALESCE(legal_units.eli, EXCLUDED.eli),
                        national_id = COALESCE(legal_units.national_id, EXCLUDED.national_id),
                        metadata = legal_units.metadata || EXCLUDED.metadata
                    RETURNING id
                    """,
                    (
                        instrument_id,
                        parent_id,
                        unit.unit_type,
                        unit.ordinal,
                        unit.path,
                        unit.citation,
                        unit.eli,
                        unit.national_id,
                        unit.is_container,
                        Jsonb(unit.metadata),
                    ),
                )
                unit_ids[unit.path] = cur.fetchone()[0]
                stats.units += 1
        return unit_ids

    def _chain_versions(self, unit_id: UUID, version: VersionIR) -> Any:
        """Close the version a new consolidation supersedes; bound the new one.

        Legifrance mints a fresh consolidated text (open-ended validity) every
        time an article is amended, and says nothing about the previous one.
        Loaded verbatim, two versions of the same article stay 'in_force' at
        once and `validity @> as_of` — the temporal filter every consumer
        relies on — stops discriminating. Chain them instead: the older
        version ends where the newer begins.

        Returns the upper bound to use for the incoming version: its own
        valid_to or the start of an already-loaded later version, whichever
        comes first. A closed version can reach past a later one already held
        (KALI's 2019-2023 text over a 2022 amendment, a LEGI version «jusqu'au
        1er janvier 2027» over one in force since 31 Oct 2026), and the
        no-overlap constraint then failed the whole act's load.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE legal_unit_versions
                SET validity = daterange(lower(validity), %(from)s, '[)'),
                    version_status = CASE WHEN version_status = 'in_force'
                                          THEN 'repealed' ELSE version_status END
                WHERE legal_unit_id = %(unit)s
                  AND lower(validity) < %(from)s
                  AND (upper(validity) IS NULL OR upper(validity) > %(from)s)
                """,
                {"unit": unit_id, "from": version.valid_from},
            )
            cur.execute(
                "SELECT min(lower(validity)) FROM legal_unit_versions "
                "WHERE legal_unit_id = %s AND lower(validity) > %s",
                (unit_id, version.valid_from),
            )
            row = cur.fetchone()
        next_start = row[0] if row else None
        if version.valid_to is None:
            return next_start
        if next_start is None:
            return version.valid_to
        return min(version.valid_to, next_start)

    def _upsert_version(self, unit_id: UUID, version: VersionIR) -> UUID:
        """Insert a legal unit version, or revise the one already held.

        A version is the same one when its source version id matches, else
        when it starts on the same day. A re-fetch can know more than the
        first fetch did — that the version has ended (a repeal, a later
        consolidation), or a status other than in force — so the held row is
        revised (`_revise_version`) instead of returned untouched. Until 16 Nov
        2026 a later-learned end was dropped (code audit, ingest design).
        """
        if version.source_version_id:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id FROM legal_unit_versions
                    WHERE legal_unit_id = %s AND source_version_id = %s
                    """,
                    (unit_id, version.source_version_id),
                )
                row = cur.fetchone()
            if row is not None:
                self._revise_version(row[0], version)
                return row[0]

        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM legal_unit_versions WHERE legal_unit_id = %s AND lower(validity) = %s",
                (unit_id, version.valid_from),
            )
            row = cur.fetchone()
        if row is not None:
            self._revise_version(row[0], version)
            return row[0]

        valid_to = self._chain_versions(unit_id, version)
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO legal_unit_versions
                  (legal_unit_id, validity, version_status, source_version_id, eli_version,
                   citation_label, fetch_snapshot_id, amendment_note, metadata)
                VALUES (%s, daterange(%s, %s, '[)'), %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                RETURNING id
                """,
                (
                    unit_id,
                    version.valid_from,
                    valid_to,
                    version.status.value,
                    version.source_version_id,
                    version.eli_version,
                    version.citation_label,
                    version.fetch_snapshot_id,
                    Jsonb(version.amendment_note),
                    Jsonb(version.metadata),
                ),
            )
            return cur.fetchone()[0]

    def _revise_version(self, version_id: UUID, version: VersionIR) -> None:
        """Bring a held version up to what the latest fetch says about it.

        Only ever shortens validity (to the fetched `valid_to` when it ends
        earlier than what is held, or when the held one is open-ended), so the
        no-overlap constraint cannot be violated; a non-in-force status
        (repealed, suspended) replaces 'in_force'; the fetched amendment note
        is merged over the held one, so the act that ended a version is
        recorded with the end (BOE's «derogacion»); the snapshot the text was
        just loaded from becomes the version's provenance.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE legal_unit_versions
                SET validity = CASE
                        WHEN %(to)s::date IS NOT NULL
                             AND (upper_inf(validity) OR upper(validity) > %(to)s::date)
                        THEN daterange(lower(validity), %(to)s::date, '[)')
                        ELSE validity END,
                    version_status = CASE
                        WHEN %(status)s <> 'in_force' THEN %(status)s
                        ELSE version_status END,
                    amendment_note = coalesce(amendment_note, '{}'::jsonb) || %(note)s::jsonb,
                    fetch_snapshot_id = %(snapshot)s
                WHERE id = %(id)s
                """,
                {
                    "id": version_id,
                    "to": version.valid_to,
                    "status": version.status.value,
                    "note": Jsonb(version.amendment_note),
                    "snapshot": version.fetch_snapshot_id,
                },
            )

    def _upsert_text(self, version_id: UUID, text: TextIR) -> UUID:
        """Insert or replace a language text for a legal unit version."""
        content_hash = sha256_hex(text.content)
        mt_engine = text.metadata.get("mt_engine") if text.authenticity.value == "machine_translation" else None
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO unit_texts
                  (version_id, lang, authenticity, content, content_html, search_config,
                   mt_engine, content_hash, metadata)
                VALUES (
                  %s, %s, %s, %s, %s,
                  (SELECT config FROM lang_fts_config WHERE lang = %s),
                  %s, %s, %s::jsonb
                )
                ON CONFLICT (version_id, lang, authenticity) DO UPDATE
                SET content = EXCLUDED.content,
                    content_html = EXCLUDED.content_html,
                    content_hash = EXCLUDED.content_hash,
                    metadata = unit_texts.metadata || EXCLUDED.metadata
                RETURNING id
                """,
                (
                    version_id,
                    text.lang,
                    text.authenticity.value,
                    text.content,
                    text.content_html,
                    text.lang,
                    mt_engine,
                    content_hash,
                    Jsonb(text.metadata),
                ),
            )
            return cur.fetchone()[0]

    def _replace_chunks(
        self,
        text_id: UUID,
        instrument: InstrumentIR,
        unit: UnitIR,
        version: VersionIR,
        text: TextIR,
        stats: LoadStats,
    ) -> None:
        """Regenerate retrieval chunks for a loaded unit text.

        Chunks are upserted on (unit_text_id, seq) instead of dropped and
        recreated, so re-ingesting a text keeps chunk ids stable. Two things
        depend on that: citation_registry references chunks with a plain FK
        (the retention rule — a cited chunk cannot be hard-deleted, and a
        delete/insert re-ingest raised a ForeignKeyViolation that failed the
        whole run), and embeddings hang off chunk ids, staleness being decided
        by input_hash — so unchanged chunks keep the vectors they already have.
        Chunks past the end of a now-shorter text are dropped unless cited;
        a cited leftover is retained and counted rather than deleted. "Past the
        end" is any seq the new chunking did not produce, never `seq >= len`:
        a lone chunk is seq 0 but a split text is seq 1..n, so the count-based
        cut deleted the LAST chunk of every text over 6 000 chars (CGI art. 83
        lost its 3°, 816 texts in all, from 1 Sep to 3 Nov 2026).
        """
        context_header = _context_header(instrument, unit, version, text.lang)
        self.write_chunks(text_id, chunk_text(text.content, context_header), stats)

    def rechunk_truncated(self, jurisdiction: str | None = None) -> LoadStats:
        """Re-chunk the stored authentic texts whose chunks stop short of the end.

        Repairs the corpus left by the count-based cut in `_replace_chunks`
        without a fetch or a parse: the text in `unit_texts.content` is whole,
        only its last chunk is gone. The header is the one already stored on
        the text's chunks, so the surviving chunks keep their ids and vectors;
        the restored ones need `embeddings build`. `jurisdiction` takes a
        country and its regions (ES covers ES-AR, ES-CN, ...).
        """
        stats = LoadStats()
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT ut.id, ut.content, min(c.context_header) AS context_header
                FROM unit_texts ut
                JOIN legal_unit_versions v ON v.id = ut.version_id
                JOIN legal_units u ON u.id = v.legal_unit_id
                JOIN instruments i ON i.id = u.instrument_id
                JOIN jurisdictions j ON j.id = i.jurisdiction_id
                JOIN chunks c ON c.unit_text_id = ut.id
                WHERE ut.authenticity <> 'machine_translation'
                  AND (%(cc)s::text IS NULL OR j.code = %(cc)s OR j.code LIKE %(cc)s || '-%%')
                GROUP BY ut.id, ut.content
                HAVING max(c.char_end) < length(ut.content)
                """,
                {"cc": jurisdiction},
            )
            rows = cur.fetchall()
        with self.conn.transaction():
            for text_id, content, context_header in rows:
                self.write_chunks(text_id, chunk_text(content, context_header), stats)
                stats.texts += 1
        return stats

    def write_chunks(self, text_id: UUID, chunks: list, stats: LoadStats) -> None:
        """Upsert one text's chunks and drop the seqs this chunking did not produce."""
        seqs = [chunk.seq for chunk in chunks]
        with self.conn.cursor() as cur:
            for chunk in chunks:
                cur.execute(
                    """
                    INSERT INTO chunks
                      (unit_text_id, seq, char_start, char_end, content, context_header,
                       search_config, token_count)
                    VALUES (
                      %s, %s, %s, %s, %s, %s,
                      (SELECT search_config FROM unit_texts WHERE id = %s),
                      %s
                    )
                    ON CONFLICT (unit_text_id, seq) DO UPDATE
                    SET char_start = EXCLUDED.char_start,
                        char_end = EXCLUDED.char_end,
                        content = EXCLUDED.content,
                        context_header = EXCLUDED.context_header,
                        search_config = EXCLUDED.search_config,
                        token_count = EXCLUDED.token_count
                    """,
                    (
                        text_id,
                        chunk.seq,
                        chunk.char_start,
                        chunk.char_end,
                        chunk.content,
                        chunk.context_header,
                        text_id,
                        _rough_token_count(chunk.content),
                    ),
                )
            cur.execute(
                """
                DELETE FROM chunks
                WHERE unit_text_id = %s
                  AND seq <> ALL(%s)
                  AND id NOT IN (SELECT cited_chunk_id FROM citation_registry
                                 WHERE cited_chunk_id IS NOT NULL)
                """,
                (text_id, seqs),
            )
            cur.execute(
                "SELECT count(*) FROM chunks WHERE unit_text_id = %s AND seq <> ALL(%s)",
                (text_id, seqs),
            )
            stats.retained_chunks += cur.fetchone()[0]
        stats.chunks += len(chunks)

    def _jurisdiction_id(self, code: str) -> int:
        """Resolve a jurisdiction code to its database identity."""
        return self._single_value("SELECT id FROM jurisdictions WHERE code = %s", (code,))

    def _source_id(self, code: str) -> int:
        """Resolve a source code to its database identity."""
        return self._single_value("SELECT id FROM sources WHERE code = %s", (code,))

    def _single_value(self, query: str, params: tuple[Any, ...]) -> Any:
        """Return a single scalar value or raise a lookup error."""
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            row = cur.fetchone()
        if row is None:
            msg = f"Lookup failed for query: {query}"
            raise ValueError(msg)
        return next(iter(row.values()))


def _context_header(instrument: InstrumentIR, unit: UnitIR, version: VersionIR, lang: str) -> str:
    """Build the breadcrumb header stored beside retrieval chunks."""
    title = instrument.title.get(lang) or next(iter(instrument.title.values()))
    return f"{title} > {unit.citation} (vig. {version.valid_from.isoformat()})"


def _rough_token_count(value: str) -> int:
    """Estimate token count cheaply until a tokenizer-backed worker exists."""
    return len(value.split())
