"""Italian citation resolver and freshness canary definitions."""

from __future__ import annotations

import re
from datetime import date

from nomotheca_ingest.core.ir import CanaryFact, CitationRef, SourceRef
from nomotheca_ingest.countries.it.fetcher import SEARCH_ENDPOINT, SOURCE_CODE, search_body
from nomotheca_ingest.countries.it.parser import ABBREVIATIONS, KNOWN_ACTS, MONTHS_IT, URN_PATTERN, canonical_urn

# Names a citation may use for a known act -> its URN: the short label
# («TUIR», «D.Lgs. 230/2021») and the longer names listed in KNOWN_ACTS.
_ALIASES: dict[str, str] = {}
for _urn, (_short, _names) in KNOWN_ACTS.items():
    for _name in (_short, *_names):
        _ALIASES[re.sub(r"\s+", " ", _name.upper())] = _urn

# «D.Lgs.» / «decreto legislativo» -> the type as Normattiva names it.
_KINDS: dict[str, str] = {abbreviation.upper(): kind for kind, abbreviation in ABBREVIATIONS.items()}
_KINDS.update({kind: kind for kind in ABBREVIATIONS})
_KINDS.update(
    {
        "DLGS": "DECRETO LEGISLATIVO",
        "DL": "DECRETO-LEGGE",
        "DECRETO LEGGE": "DECRETO-LEGGE",
        "DPR": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA",
        "DPCM": "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI",
        # Normattiva files a ministerial regulation as a plain «DECRETO».
        "D.M.": "DECRETO",
        "DM": "DECRETO",
        "DECRETO MINISTERIALE": "DECRETO",
    }
)
_KIND_PATTERN = "|".join(sorted((re.escape(name) for name in _KINDS), key=len, reverse=True))

# «art. 16-bis», «articolo 11», «allegato 1»: the part of the act a citation names.
_ARTICLE = re.compile(r"\bart(?:icolo|\.)?\s*(\d+)(?:\s*-?\s*([a-z]+))?\b", re.IGNORECASE)
_ANNEX = re.compile(r"\ballegato\s+(\d+)\b", re.IGNORECASE)
# «D.Lgs. 230/2021»: type, number and year, but no date.
_SHORT = re.compile(
    rf"(?<![A-Z])(?P<kind>{_KIND_PATTERN})\s*(?:n\.\s*)?(?P<number>\d+)\s*/\s*(?P<year>\d{{4}})", re.IGNORECASE
)
# «legge 30 dicembre 2024, n. 207»: everything the URN needs.
_DATED = re.compile(
    rf"(?<![A-Z])(?P<kind>{_KIND_PATTERN})\s+(?:del\s+)?(?P<day>\d{{1,2}})°?\s+(?P<month>[A-Za-zÀ-ÿ]+)\s+"
    r"(?P<year>\d{4})\s*,\s*n\.\s*(?P<number>\d+)",
    re.IGNORECASE,
)
_LATIN_SUFFIXES = re.compile(r"^(?:bis|ter|quater|quinquies|sexies|septies|octies|no[nv]ies|decies|\w+decies)$")


class ItResolver:
    """Resolve Italian citations to Normattiva URNs.

    Three forms are understood without any lookup: a URN, a known act's name
    («TUIR art. 11»), and a citation carrying the act's date («legge 30
    dicembre 2024, n. 207»), because a Normattiva URN is the act's type, date
    and number. A short form without the date («D.Lgs. 81/2015») resolves for
    the acts in ``KNOWN_ACTS`` only.

    A citation naming an article resolves to that article alone, every version
    of it from the window start on: the one in force at ``as_of`` is among
    them, and point-in-time selection happens in SQL. One naming no article
    resolves to the whole act.
    """

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve an Italian citation at a date to a fetchable Normattiva reference."""
        urn = _act_urn(ref.citation)
        part = _part(ref.citation)
        annexed = re.search(r":(\d+)$", urn)
        if annexed:
            # A known code filed as an annex of its approving decree («TUIR
            # 2026» is …;117:1): its articles are the annex's.
            urn = urn[: annexed.start()]
            if part.startswith("~"):
                part = f":{annexed.group(1)}{part}"
        return [
            SourceRef(
                jurisdiction=ref.jurisdiction,
                source_code=SOURCE_CODE,
                source_id=f"{urn}{part}",
                source_type="article" if part else "instrument",
                metadata={"as_of": as_of.isoformat(), "citation": ref.citation},
            )
        ]


def _act_urn(citation: str) -> str:
    """The URN of the act a citation names."""
    found = URN_PATTERN.search(citation.lower())
    if found:
        return found.group(0)[: len(found.group(0)) - len(found.group("part") or "")]

    folded = re.sub(r"\s+", " ", citation.upper())
    for alias in sorted(_ALIASES, key=len, reverse=True):
        if re.search(rf"(?<![A-Z0-9]){re.escape(alias)}(?![A-Z0-9])", folded):
            return _ALIASES[alias]

    dated = _DATED.search(citation)
    if dated and dated["month"].lower() in MONTHS_IT:
        kind = _KINDS[re.sub(r"\s+", " ", dated["kind"].upper())]
        adopted = date(int(dated["year"]), MONTHS_IT[dated["month"].lower()], int(dated["day"]))
        return canonical_urn(kind, adopted, dated["number"])

    short = _SHORT.search(citation)
    if short:
        kind = _KINDS[re.sub(r"\s+", " ", short["kind"].upper())]
        body = search_body(kind, int(short["number"]), int(short["year"]))
        msg = (
            f"The citation {citation!r} names its act without a date, and a Normattiva URN needs one. "
            f"Find it with POST {SEARCH_ENDPOINT} and the body {body} (the answer gives giornoProvvedimento "
            f"and meseProvvedimento), then cite the act with its date, pass the URN, or add it to KNOWN_ACTS."
        )
        raise ValueError(msg)

    msg = f"Unknown IT act in citation {citation!r}; known names: {sorted(_ALIASES)}"
    raise ValueError(msg)


def _part(citation: str) -> str:
    """``~art16bis`` or ``:1~art1`` when the citation names an article or an annex."""
    lowered = citation.lower()
    found = URN_PATTERN.search(lowered)
    if found and found.group("part"):
        return found.group("part")
    annex = _ANNEX.search(citation)
    if annex:
        return f":{annex.group(1)}~art1"
    article = _ARTICLE.search(citation)
    if not article:
        return ""
    suffix = (article.group(2) or "").lower()
    return f"~art{article.group(1)}{suffix if _LATIN_SUFFIXES.match(suffix) else ''}"


def canary_facts() -> list[CanaryFact]:
    """Known Italian legal facts used to detect a stale source, one per system year.

    Each was read back from the ingested corpus on 27 Nov 2026 (the version
    starting on the date asserted holds the words quoted).
    """
    return [
        CanaryFact(
            citation="TUIR art. 11",
            assert_latest_start_gte=date(2022, 1, 1),
            reason=(
                "System year 2022. L. 234/2021 cut IRPEF from five brackets to four from 1 January 2022: «fino a "
                "15.000 euro, 23 per cento; oltre 15.000 euro e fino a 28.000 euro, 25 per cento; oltre 28.000 euro "
                "e fino a 50.000 euro, 35 per cento; oltre 50.000 euro, 43 per cento» (CR Y16 1.4.1)."
            ),
        ),
        CanaryFact(
            citation="D.Lgs. 230/2021 art. 4",
            assert_latest_start_gte=date(2023, 1, 1),
            reason=(
                "System year 2023. The 2023 budget law raised the assegno unico for children under one: art. 4 "
                "comma 1 reads «A decorrere dal 1° gennaio 2023, per ciascun figlio di età inferiore a un anno, "
                "gli importi […] sono incrementati del 50 per cento» in its version of 1 January 2023."
            ),
        ),
        CanaryFact(
            citation="D.Lgs. 216/2023 art. 1",
            assert_latest_start_gte=date(2023, 12, 31),
            reason=(
                "System year 2024. For 2024 only, the three IRPEF brackets were set outside the TUIR: «Per l'anno "
                "2024 […] a) fino a 28.000 euro, 23 per cento; b) oltre 28.000 euro e fino a 50.000 euro, 35 per "
                "cento; c) oltre 50.000 euro, 43 per cento» (CR Y16 2.2: three income classes). TUIR art. 11 kept "
                "printing four brackets all year and quotes this article in its update note (229)."
            ),
        ),
        CanaryFact(
            citation="TUIR art. 11",
            assert_latest_start_gte=date(2025, 1, 1),
            reason=(
                "System year 2025. L. 207/2024 art. 1 comma 2 wrote the three brackets into art. 11 itself from "
                "1 January 2025: «fino a 28.000 euro, 23 per cento; oltre 28.000 euro e fino a 50.000 euro, "
                "35 per cento; oltre 50.000 euro, 43 per cento» (CR Y16 2.2: «on a permanent basis»)."
            ),
        ),
        CanaryFact(
            citation="TUIR art. 11",
            assert_latest_start_gte=date(2026, 1, 1),
            reason=(
                "System year 2026. The 2026 budget law lowered the second rate: art. 11 reads «oltre 28.000 "
                "euro e fino a 50.000 euro, 33 per cento» from 1 January 2026. A later version exists: from "
                "1 January 2027 the whole code reads «PROVVEDIMENTO ABROGATO DAL D.LGS. 19 GIUGNO 2026, N. 117»."
            ),
        ),
    ]
