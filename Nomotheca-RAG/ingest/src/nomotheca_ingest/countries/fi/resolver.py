"""Finnish citation resolver and freshness canary definitions."""

from __future__ import annotations

import re
from datetime import date

from nomotheca_ingest.core.ir import CanaryFact, CitationRef, SourceRef
from nomotheca_ingest.countries.fi.parser import KNOWN_ACTS

SOURCE_CODE = "FI-FINLEX"

# Reverse alias lookup: Finlex id, statute number and short label -> Finlex id.
_ALIASES: dict[str, str] = {}
for _national_id, _short in KNOWN_ACTS.items():
    _year, _number = _national_id.split("/")
    _ALIASES[_short.casefold()] = _national_id
    _ALIASES[f"{_number}/{_year}"] = _national_id

# The acts' own titles, where the short label is an abbreviation or a
# nickname, in the nominative and in the genitive a citation uses
# («tuloverolain 124 §», «sairausvakuutuslain 18 luvun 21 §»).
_ALIASES.update(
    {
        "tuloverolaki": "1992/1535",
        "tuloverolain": "1992/1535",
        "sairausvakuutuslaki": "2004/1224",
        "sairausvakuutuslain": "2004/1224",
        "työttömyysturvalaki": "2002/1290",
        "työttömyysturvalain": "2002/1290",
        "kansaneläkelaki": "2007/568",
        "kansaneläkelain": "2007/568",
        "työntekijän eläkelaki": "2006/395",
        "työntekijän eläkelain": "2006/395",
        "yrittäjän eläkelaki": "2006/1272",
        "yrittäjän eläkelain": "2006/1272",
        "maatalousyrittäjän eläkelaki": "2006/1280",
        "maatalousyrittäjän eläkelain": "2006/1280",
        "lapsilisälain": "1992/796",
        "opintotukilain": "1994/65",
        # Everyday names of acts the parser cites by title and number: accepted
        # in a citation, never produced as one.
        "toimeentulotukilaki": "1997/1412",
        "toimeentulotukilain": "1997/1412",
        "laki toimeentulotuesta": "1997/1412",
        "toimeentulotuesta annetun lain": "1997/1412",
        "laki yleisestä asumistuesta": "2014/938",
        "yleisestä asumistuesta annetun lain": "2014/938",
        "laki eläkkeensaajan asumistuesta": "2007/571",
        "eläkkeensaajan asumistuesta annetun lain": "2007/571",
        "laki takuueläkkeestä": "2010/703",
        "takuueläkkeestä annetun lain": "2010/703",
        "laki lasten kotihoidon ja yksityisen hoidon tuesta": "1996/1128",
        "lasten kotihoidon ja yksityisen hoidon tuesta annetun lain": "1996/1128",
        "laki työttömyysetuuksien rahoituksesta": "1998/555",
        "työttömyysetuuksien rahoituksesta annetun lain": "1998/555",
        "äitiysavustuslain": "1993/477",
        "laki kansaneläkeindeksistä": "2001/456",
        "kansaneläkeindeksistä annetun lain": "2001/456",
        "laki työnantajan sairausvakuutusmaksusta": "2016/771",
        "työnantajan sairausvakuutusmaksusta annetun lain": "2016/771",
    }
)

_MAX_ALIAS_WORDS = max(len(alias.split()) for alias in _ALIASES)
#: A statute number as Finns cite it, «(1535/1992)»: number first, then the year.
_STATUTE_NUMBER_RE = re.compile(r"(?<![\d/])(\d{1,4})/((?:19|20)\d{2})(?![\d/])")
#: The same act as its Finlex URL has it: year first.
_FINLEX_ID_RE = re.compile(r"(?<![\d/])((?:19|20)\d{2})/(\d{1,4})(?![\d/])")


class FiResolver:
    """Resolve FI citations to the act's Finlex id.

    A Finnish citation names its act by title or abbreviation and, in formal
    writing, by statute number («tuloverolain (1535/1992) 124 §»). A known
    title or abbreviation wins; otherwise the statute number does, so an act
    outside the table resolves as long as it is cited with its number. The
    bare id is returned: ingesting it loads the versions current at the
    EUROMOD policy dates, the one covering ``as_of`` among them, and
    point-in-time selection happens in SQL.
    """

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve a Finnish citation at a date to a fetchable Finlex reference."""
        national_id = _match_alias(ref.citation) or _match_number(ref.citation)
        if national_id is None:
            msg = (
                f"Unknown FI act in citation {ref.citation!r}. Cite it with its statute number "
                "(«(1535/1992)», number/year) or give the <year>/<number> of its finlex.fi URL; "
                f"known names: {sorted(_ALIASES)}"
            )
            raise ValueError(msg)
        return [
            SourceRef(
                jurisdiction=ref.jurisdiction,
                source_code=SOURCE_CODE,
                source_id=national_id,
                source_type="instrument",
                metadata={"as_of": as_of.isoformat(), "citation": ref.citation},
            )
        ]


def _match_alias(citation: str) -> str | None:
    """Find the longest known act name occurring in a citation."""
    words = citation.casefold().replace(",", " ").replace("(", " ").replace(")", " ").split()
    for size in range(min(_MAX_ALIAS_WORDS, len(words)), 0, -1):
        for start in range(len(words) - size + 1):
            national_id = _ALIASES.get(" ".join(words[start : start + size]))
            if national_id:
                return national_id
    return None


def _match_number(citation: str) -> str | None:
    """Read a statute number out of a citation.

    «701/2024» is how a Finn writes it: number, then year. ``2024/701`` is how
    a Finlex URL has it. The citation form is tried first; the URL form only
    when the second part cannot be a year («1992/1535»). A pair in which both
    parts could be a year («1999/2011») is read as a citation: statute 1999 of 2011.
    """
    cited = _STATUTE_NUMBER_RE.search(citation)
    if cited is not None:
        return f"{cited.group(2)}/{int(cited.group(1))}"
    portal = _FINLEX_ID_RE.search(citation)
    if portal is not None:
        return f"{portal.group(1)}/{int(portal.group(2))}"
    return None


def canary_facts() -> list[CanaryFact]:
    """Return known Finnish legal facts used to detect a stale corpus.

    The yearly state income tax scale is an act of its own, in force from
    1 January of its tax year: one fact per system year, each checked against
    the Country Report (Y16, Tables 2.38-2.41). Tuloverolaki 106 § (the basic
    allowance) is the canary of the consolidated text: it was rewritten for
    each of 2023 to 2026.
    """
    return [
        CanaryFact(
            citation="Laki vuoden 2022 tuloveroasteikosta (1131/2021) 1 §",
            assert_latest_start_gte=date(2022, 1, 1),
            reason="2022 state income tax scale: bands from 19 200, 28 700, 47 300 and 82 900 euros (CR Table 2.38).",
        ),
        CanaryFact(
            citation="Laki vuoden 2023 tuloveroasteikosta (1122/2022) 1 §",
            assert_latest_start_gte=date(2023, 1, 1),
            reason=(
                "2023 scale, the first after the health and social services reform moved 12,64 points of "
                "municipal tax to the State: bands from 0, 19 900, 29 700, 49 000 and 85 800 euros (CR Table 2.39)."
            ),
        ),
        CanaryFact(
            citation="Laki vuoden 2024 tuloveroasteikosta (1193/2023) 1 §",
            assert_latest_start_gte=date(2024, 1, 1),
            reason="2024 scale: a sixth band from 150 000 euros at 44 % (CR Table 2.40, 'new income bracket').",
        ),
        CanaryFact(
            citation="Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 §",
            assert_latest_start_gte=date(2025, 1, 1),
            reason="2025 scale: bands from 0, 21 200, 31 500, 52 100, 88 200 and 150 000 euros (CR Table 2.41).",
        ),
        CanaryFact(
            citation="TVL 106 §",
            assert_latest_start_gte=date(2026, 1, 1),
            reason=(
                "The basic allowance was 3 980 euros for 2024, 4 115 for 2025 (CR Table 2.36) and is 4 265 "
                "from 1 January 2026 (statute 1141/2025); an older latest version means a stale corpus."
            ),
        ),
    ]
