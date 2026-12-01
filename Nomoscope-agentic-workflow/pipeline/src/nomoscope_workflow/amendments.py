"""Later amendments of the section a quoted amending provision states (deterministic).

An amending provision states a section of its principal act as of that
amendment: «Section 473B of the Principal Act is amended …», or the text it
inserts («531AM. (1) …»). Prompt 0.17.0 lets an old one be quoted when no
consolidated text is held, unless another extract amends the same provision
later — and the later amendment has to be among the extracts for anyone to see
it. On the 30 Nov 2026 Irish re-run it never was: the USC exemption threshold
came out as €4 004 from Finance Act 2011 s. 3 although Finance Act 2015 s. 2
(«by substituting “€13,000” for “€12,012”» in section 531AM) was in the corpus,
and the rent credit from Finance Act 2022 s. 13 although Finance Act 2024 s. 5
amends section 473B. `instrument_relations` is empty, so this reads the texts:
the critique calls `later_amendments` for a quote from an amending provision and
puts what it finds in front of the critic and of the retry.

The section is read off the cited unit's text just before the quote — the last
«section N» or inserted «N. » label — so a provision amending several sections
is matched on the one the quote comes from. English section references only
(Ireland, the country with no consolidated principal acts held); a language
whose acts amend «l'article» or «artikel» would add its own patterns.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date

import psycopg

from .corpus import _LIVE_VERSION_CTE, CHUNK_JOINS, HIT_COLUMNS, fetch_dicts, law_language, scope_codes
from .schema import RetrievalHit

#: At most this many later amendments are put in view: those stating a figure
#: EUROMOD holds first, then the most recent.
LATER_AMENDMENTS_MAX = 4

#: Wording that makes a text an amending provision rather than the act itself.
#: «Substituted (…)» F-notes of a revised act are capitalised and do not match.
_AMENDS = re.compile(
    r"\b(?:is|are)\s+(?:hereby\s+)?amended\b|\bby\s+(?:the\s+)?(?:substitut(?:ing|ion\s+of)|insert(?:ing|ion\s+of))\b",
    re.IGNORECASE,
)
#: The same in PostgreSQL's regex dialect (word boundaries are \y there).
_AMENDS_SQL = r"\y(is|are)\s+(hereby\s+)?amended\y|\yby\s+(the\s+)?(substitut(ing|ion\s+of)|insert(ing|ion\s+of))\y"
#: «section 473B», «Section 531AM»; never «subsection (2)».
_SECTION_REF = re.compile(r"\bsection\s+(\d{1,4}[A-Z]{0,4})\b", re.IGNORECASE)
#: A reference that says which section the provision amends, not one it merely
#: cites: «(a) in section 531AM—», «Section 473B of the Principal Act is amended»,
#: «Amendment of section 473B». Cross-references inside an inserted section
#: («… under section 848A …») are not.
_GOVERNING = re.compile(
    r"\bin\s+section\s+(\d{1,4}[A-Z]{0,4})\s*[—–-]"
    r"|\bsection\s+(\d{1,4}[A-Z]{0,4})\b[^.;]{0,80}?\bof\s+the\s+Principal\s+Act\s+is\s+(?:hereby\s+)?amended"
    r"|\bAmendment\s+of\s+section\s+(\d{1,4}[A-Z]{0,4})\b",
    re.IGNORECASE,
)
#: The label of a section the provision inserts or substitutes: «531AM. (1) …».
#: Letters required — a bare «2. » is a list item or the provision's own number.
_INSERTED_LABEL = re.compile(r"(?:^|[\s“\"‘])(\d{1,4}[A-Z]{1,4})\.\s", re.MULTILINE)

#: The principal acts an instrument names in its definitions (an Irish Finance
#: Act names one per Part: the Taxes Consolidation Act 1997, the VAT Act …).
_PRINCIPAL = r"[“\"]Principal Act[”\"] means (?:the )?([^.;:]*?Act,? ?\d{4})"

_CITED_SQL = (
    """
SELECT t.content AS unit_text, lower(v.validity) AS starts, i.id::text AS instrument_id, u.citation,
       u.id::text AS unit_id, i.title->>%(lang)s AS act_title,
       ARRAY(SELECT DISTINCT substring(t2.content from %(principal)s)
             FROM legal_units u2
             JOIN legal_unit_versions v2 ON v2.legal_unit_id = u2.id
             JOIN unit_texts t2 ON t2.version_id = v2.id
             WHERE u2.instrument_id = i.id AND t2.content ~ 'Principal Act[”"] means') AS principal_acts
FROM chunks ch
"""
    + CHUNK_JOINS
    + """
WHERE ch.id = %(chunk_id)s::uuid
"""
)

_LATER_SQL = f"""
WITH {_LIVE_VERSION_CTE}
SELECT DISTINCT ON (u.id) {HIT_COLUMNS}, lower(v.validity) AS starts, i.title->>%(lang)s AS act_title,
       (SELECT count(*) FROM unnest(%(held)s::text[]) p WHERE t.content ~ p) AS states_held,
       ARRAY(SELECT DISTINCT substring(t2.content from %(principal)s)
             FROM legal_units u2
             JOIN legal_unit_versions v2 ON v2.legal_unit_id = u2.id
             JOIN unit_texts t2 ON t2.version_id = v2.id
             WHERE u2.instrument_id = i.id AND t2.content ~ 'Principal Act[”"] means') AS principal_acts
FROM chunks ch
{CHUNK_JOINS}
JOIN live_version lv ON lv.version_id = v.id
WHERE t.lang = %(lang)s
  AND i.id <> %(instrument_id)s::uuid
  AND lower(v.validity) > %(after)s::date
  AND lower(v.validity) <= %(as_of)s::date
  AND ch.content ~* %(names_section)s
  AND t.content ~* %(amends)s
ORDER BY u.id, ch.seq
"""


#: Later amendments recorded for the cited unit (`instrument_relations`, from a
#: register such as the eISB Legislation Directory, `nomotheca_ingest.core.status`),
#: dated by when they take effect.
_RECORDED_SQL = """
SELECT r.from_instrument_id::text AS actor, r.effective_date, r.metadata->>'by_provision' AS by_provision,
       r.metadata->>'provision' AS provision
FROM instrument_relations r
WHERE r.to_unit_id = %(unit)s::uuid AND r.relation_type IN ('amends', 'inserts')
  AND r.effective_date > %(after)s::date AND r.effective_date <= %(as_of)s::date
ORDER BY r.effective_date DESC
"""

#: The provision of the amending act the register names, as live chunks.
_ACTOR_UNITS_SQL = f"""
WITH {_LIVE_VERSION_CTE}
SELECT DISTINCT ON (u.id) {HIT_COLUMNS}, lower(v.validity) AS starts,
       (SELECT count(*) FROM unnest(%(held)s::text[]) p WHERE t.content ~ p) AS states_held
FROM chunks ch
{CHUNK_JOINS}
JOIN live_version lv ON lv.version_id = v.id
WHERE i.id = %(actor)s::uuid AND t.lang = %(lang)s
  AND u.citation ~ ANY(%(patterns)s::text[])
ORDER BY u.id, ch.seq
"""

#: «reg. 2(a)(i)», «regs. 1(2), 30», «s. 5», «Sch. 1» -> how our units are cited.
_PROVISION_REF = re.compile(
    r"\b(regs?|arts?|rules?|paras?|ss?|sch)\.?\s*((?:\d{1,4}[A-Z]{0,3}(?:\([^)]*\))*(?:,\s*|\s+and\s+)?)+)",
    re.IGNORECASE,
)


#: A numbered provision of an S.I. is cited in the S.I.'s own term (ADR 0007): a
#: register's «Art. 17» may be our «reg. 17», and its «Reg. 4» our «art. 4».
_NUMBERED_TERMS = r"(?:reg|art|r|para|cl)"
_CITED_AS = {
    "reg": _NUMBERED_TERMS,
    "art": _NUMBERED_TERMS,
    "rule": _NUMBERED_TERMS,
    "para": _NUMBERED_TERMS,
    "sch": "Sch",
    "s": "s",
}


def provision_patterns(provision: str | None) -> list[str]:
    """Patterns for the unit citations a register's «regs. 1(2), 30» names: «…, reg. 1», «…, art. 30».

    Matched on the number, not the term: whether an S.I. calls its provisions
    regulations or articles is its own wording, and the register's may differ.
    """
    patterns: list[str] = []
    for match in _PROVISION_REF.finditer(provision or ""):
        kind = match.group(1).lower().rstrip("s") or "s"
        term = _CITED_AS.get(kind, re.escape(kind))
        for number in re.findall(r"(\d{1,4}[A-Z]{0,3})(?:\([^)]*\))*", match.group(2)):
            patterns.append(f", {term}\\. {re.escape(number)}$")
    return list(dict.fromkeys(patterns))


def amended_section(text: str, before: int | None = None) -> str | None:
    """The section an amending provision's text states at position `before`.

    None when the text holds no amending wording. Otherwise the last governing
    reference (or inserted section label) before the quote, else the last plain
    «section N» before it, else the first of either.
    """
    if not _AMENDS.search(text):
        return None
    governing = sorted(
        [(m.start(), next(g for g in m.groups() if g).upper()) for m in _GOVERNING.finditer(text)]
        + [(m.start(1), m.group(1).upper()) for m in _INSERTED_LABEL.finditer(text)]
    )
    cited = sorted((m.start(), m.group(1).upper()) for m in _SECTION_REF.finditer(text) if not _own_heading(text, m))
    for refs in (governing, cited):
        if refs and before is not None:
            preceding = [section for start, section in refs if start < before]
            if preceding:
                return preceding[-1]
    for refs in (governing, cited):
        if refs:
            return refs[0][1]
    return None


def _own_heading(text: str, match: re.Match) -> bool:
    """«Section 5. Amendment of section 473B …»: the provision's own number, at a line start."""
    at_line_start = match.start() == 0 or text[match.start() - 1] == "\n"
    return at_line_start and text[match.end() : match.end() + 1] == "."


def _family(title: str | None) -> str:
    """«Finance (No. 2) Act 2023» -> «finance»: an act's title without years, numbers and «Amendment»."""
    words = re.sub(r"\(no\.?\s*\d+\)|\(amendment\)|\d+|\bacts?\b|[^\w\s]", " ", (title or "").lower())
    return " ".join(words.split())


def _same_principal_act(cited: dict, principal: set[str], row: dict) -> bool:
    """Whether a later text amends the cited provision's principal act.

    When the cited act defines its principal acts, the later one must define one
    of them too or name one in the text: a «section 17» of the Family Courts Act
    2024 is not section 17 of the Finance (Local Property Tax) Act 2012. When the
    cited act defines none, the later one must be of the same family of acts.
    """
    if principal:
        theirs = {p for p in row["principal_acts"] or [] if p}
        return bool(principal & theirs) or any(name in (row["content"] or "") for name in principal)
    return bool(_family(cited.get("act_title"))) and _family(cited.get("act_title")) == _family(row.get("act_title"))


def section_pattern(section: str) -> str:
    """A POSIX regex for «section N» or an inserted «N. » label, N whole."""
    escaped = re.escape(section)
    return rf"(\msection[[:space:]]+{escaped}\M)|((^|[[:space:]“‘']){escaped}\.[[:space:]])"


def later_amendments(
    conn: psycopg.Connection,
    chunk_id: str,
    offset: int | None,
    scope,
    as_of: date,
    held_patterns: Sequence[str] = (),
) -> tuple[str | None, list[RetrievalHit]]:
    """What the quoted provision is, and the texts that amend it later.

    First what a register recorded for the cited unit (`_recorded_later`), then,
    for a quote from an amending provision, the texts naming the same section.

    `offset` is where the quote starts in the cited unit's text. Later means:
    entered into force after the cited version and on or before `as_of`, in
    the run's jurisdiction scope and in force on `as_of`. When both acts define
    their principal acts, they must share one (a Social Welfare Act's
    «section 13» is not the Taxes Consolidation Act's). Texts stating a figure
    EUROMOD holds (`held_patterns`, from `heldvalue.held_figures`) come first:
    section 531AM has been amended a dozen times since 2011, and the one that
    matters for the USC exemption threshold, Finance Act 2015 s. 2 («€13,000»),
    is not among the most recent.
    """
    rows = fetch_dicts(conn, _CITED_SQL, {"chunk_id": chunk_id, "principal": _PRINCIPAL, "lang": law_language(scope)})
    if not rows:
        return None, []
    cited = rows[0]
    if cited["starts"] is None or cited["starts"] >= as_of:
        return None, []
    label, later = _recorded_later(conn, cited, scope, as_of, held_patterns)
    section = amended_section(cited["unit_text"] or "", offset)
    if section is not None:
        principal = {p for p in cited["principal_acts"] or [] if p}
        found = fetch_dicts(
            conn,
            _LATER_SQL,
            {
                "as_of": as_of,
                "jurisdictions": scope_codes(scope),
                "lang": law_language(scope),
                "instrument_id": cited["instrument_id"],
                "after": cited["starts"],
                "names_section": section_pattern(section),
                "amends": _AMENDS_SQL,
                "principal": _PRINCIPAL,
                "held": list(held_patterns),
            },
        )
        by_text = [row for row in found if _same_principal_act(cited, principal, row)]
        by_text.sort(key=lambda row: (row["states_held"] > 0, row["starts"]), reverse=True)
        known = {row["chunk_id"] for row in later}
        later += [row for row in by_text if row["chunk_id"] not in known]
        label = label or f"section {section}"
    hits = [
        RetrievalHit(
            method="later_amendment",
            **{k: v for k, v in row.items() if k not in ("starts", "principal_acts", "act_title", "states_held")},
        )
        for row in later[:LATER_AMENDMENTS_MAX]
    ]
    return label, hits


def _recorded_later(
    conn, cited: dict, scope, as_of: date, held_patterns: Sequence[str]
) -> tuple[str | None, list[dict]]:
    """The later amendments a register recorded for the cited unit, as chunks of the amending provisions.

    These come first: they are what the register states, where the text match
    is a guess, and they work for any quote — a principal regulation's article
    as made (the 1996 PRSI regulations' article 90, the €38 Class J threshold)
    as much as an amending provision.
    """
    recorded = fetch_dicts(conn, _RECORDED_SQL, {"unit": cited["unit_id"], "after": cited["starts"], "as_of": as_of})
    rows: list[dict] = []
    for relation in recorded:
        patterns = provision_patterns(relation["by_provision"])
        if not patterns:
            continue
        rows += fetch_dicts(
            conn,
            _ACTOR_UNITS_SQL,
            {
                "as_of": as_of,
                "jurisdictions": scope_codes(scope),
                "lang": law_language(scope),
                "actor": relation["actor"],
                "patterns": patterns,
                "held": list(held_patterns),
            },
        )
    rows = list({row["chunk_id"]: row for row in rows}.values())
    rows.sort(key=lambda row: (row["states_held"] > 0, row["starts"]), reverse=True)
    label = recorded[0]["provision"] if recorded and rows else None
    return label, rows


#: Retrieved sections followed to their amendments, and amendments kept per section and in all.
AMENDED_SECTIONS_MAX = 5
AMENDING_PER_SECTION = 2
AMENDING_MAX = 6
#: «Taxes Consolidation Act 1997, s. 15»: a section, as the Irish parser cites one.
_SECTION_CITATION = re.compile(r",\s*s\.\s*(\d{1,4}[A-Z]{0,4})$")

_RETRIEVED_SQL = (
    """
SELECT ch.id::text AS chunk_id, t.content AS unit_text, lower(v.validity) AS starts, i.id::text AS instrument_id,
       u.citation, i.title->>%(lang)s AS act_title
FROM unnest(%(ids)s::uuid[]) WITH ORDINALITY AS h(id, ord)
JOIN chunks ch ON ch.id = h.id
"""
    + CHUNK_JOINS
    + """
ORDER BY h.ord
"""
)


def _title_key(title: str) -> str:
    return " ".join(re.sub(r"[,.]", "", title).lower().split())


def amendments_of_retrieved_sections(
    conn: psycopg.Connection,
    scope,
    as_of: date,
    chunk_ids: Sequence[str],
    held_patterns: Sequence[str] = (),
) -> list[RetrievalHit]:
    """The texts that amended a retrieved section of a principal act, in force on `as_of`.

    Ireland holds its principal acts as enacted and amends them every year: the
    2025 standard-rate band is in Finance Act 2024 s. 3 («(a) in section 15— …
    by the substitution of the following Table … The first €44,000»), which
    states neither the held €42,000 nor a word of the parameter's description.
    Taxes Consolidation Act 1997 s. 15 was among the hits of the 30 Nov 2026
    run and s. 3 never was. `later_amendments` looks for later amendments of a
    quoted amending provision, in the critique; this looks, at retrieval, for
    the amendments of a retrieved section that is not itself an amending text:
    texts whose «Principal Act» is that act (or that name it), naming the
    section, entered into force after the section's version and on or before
    `as_of`. Those stating a held figure first, then the most recent; at most
    AMENDING_PER_SECTION per section and AMENDING_MAX in all, for the first
    AMENDED_SECTIONS_MAX sections among the hits. English section references
    only, like the rest of this module.
    """
    lang = law_language(scope)
    rows = fetch_dicts(conn, _RETRIEVED_SQL, {"ids": list(chunk_ids), "lang": lang})
    known = set(chunk_ids)
    sections: list[tuple[str, str]] = []
    found: list[dict] = []
    for row in rows:
        section = _SECTION_CITATION.search(row["citation"] or "")
        if section is None or not row["act_title"] or row["starts"] is None or row["starts"] >= as_of:
            continue
        if _AMENDS.search(row["unit_text"] or ""):
            continue  # an amending provision: `later_amendments` is for it
        key = (row["instrument_id"], section.group(1).upper())
        if key in sections:
            continue
        sections.append(key)
        if len(sections) > AMENDED_SECTIONS_MAX:
            break
        later = fetch_dicts(
            conn,
            _LATER_SQL,
            {
                "as_of": as_of,
                "jurisdictions": scope_codes(scope),
                "lang": lang,
                "instrument_id": row["instrument_id"],
                "after": row["starts"],
                "names_section": section_pattern(section.group(1)),
                "amends": _AMENDS_SQL,
                "principal": _PRINCIPAL,
                "held": list(held_patterns),
            },
        )
        title = _title_key(row["act_title"])
        amending = [
            r
            for r in later
            if r["chunk_id"] not in known
            and (
                title in {_title_key(p) for p in r["principal_acts"] or [] if p}
                or title in _title_key(r["content"] or "")
            )
        ]
        amending.sort(key=lambda r: (r["states_held"] > 0, r["starts"]), reverse=True)
        for r in amending[:AMENDING_PER_SECTION]:
            known.add(r["chunk_id"])
            found.append(r)
    return [
        RetrievalHit(
            method="amending",
            **{k: v for k, v in row.items() if k not in ("starts", "principal_acts", "act_title", "states_held")},
        )
        for row in found[:AMENDING_MAX]
    ]
