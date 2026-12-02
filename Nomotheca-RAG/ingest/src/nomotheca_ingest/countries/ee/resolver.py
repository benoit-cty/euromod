"""Estonian citation resolver and freshness canary definitions."""

from __future__ import annotations

from datetime import date

from nomotheca_ingest.core.ir import CanaryFact, CitationRef, SourceRef
from nomotheca_ingest.core.text import fold_accents
from nomotheca_ingest.countries.ee.acts import KNOWN_ACTS
from nomotheca_ingest.countries.ee.fetcher import SOURCE_CODE, index_id
from nomotheca_ingest.countries.ee.parser import act_aliases

_ALIASES = act_aliases()
_MAX_ALIAS_WORDS = max(len(alias.split()) for alias in _ALIASES)


class EeResolver:
    """Resolve EE citations against the known-act table.

    Returns the act's version list; ingesting it loads the versions in force
    at the EUROMOD policy dates and at ``as_of`` -- point-in-time selection
    then happens in SQL. An act outside the table is ingested by the number
    of any of its texts (``cli instrument ee <globaalID>``), not by citation:
    Riigi Teataja's search is by title, and a title is not an identity.
    """

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve an Estonian citation («TuMS § 4») to its act's version list."""
        group = _match_alias(ref.citation)
        if group is None:
            msg = (
                f"Unknown EE act in citation {ref.citation!r}. Ingest it once by the number in its "
                "riigiteataja.ee/akt/<number> URL, or add its group (terviktekstiGrupiID) to KNOWN_ACTS. "
                f"Known: {sorted(label for label, _ in KNOWN_ACTS.values())}"
            )
            raise ValueError(msg)
        return [
            SourceRef(
                jurisdiction=ref.jurisdiction,
                source_code=SOURCE_CODE,
                source_id=index_id(group),
                source_type="version_index",
                metadata={"lyhend": KNOWN_ACTS[group][0], "as_of": as_of.isoformat(), "citation": ref.citation},
            )
        ]


def _match_alias(citation: str) -> int | None:
    """Find the longest known abbreviation or title occurring in a citation."""
    words = fold_accents(citation).upper().replace(",", " ").split()
    for size in range(min(_MAX_ALIAS_WORDS, len(words)), 0, -1):
        for start in range(len(words) - size + 1):
            group = _ALIASES.get(" ".join(words[start : start + size]))
            if group is not None:
                return group
    return None


def canary_facts() -> list[CanaryFact]:
    """Return known Estonian legal facts used to detect a stale corpus.

    One per system year at least, each a change the EUROMOD Country Report
    (Y16, §2.2 and §2.3.1) names and the corpus shows at that date. The
    minimum wage is a new Government regulation every year, so its facts name
    one regulation each; an act's fact names the paragraph whose latest
    version must not be older.
    """
    return [
        CanaryFact(
            citation="Vabariigi Valitsuse 09.12.2021 määrus nr 116 § 1",
            assert_latest_start_gte=date(2022, 1, 1),
            reason="The 2022 minimum wage, 654 euros a month, in force from 1 January 2022.",
        ),
        CanaryFact(
            citation="Vabariigi Valitsuse 09.12.2022 määrus nr 124 § 1",
            assert_latest_start_gte=date(2023, 1, 1),
            reason="The 2023 minimum wage, 725 euros a month, in force from 1 January 2023.",
        ),
        CanaryFact(
            citation="PHS § 17",
            assert_latest_start_gte=date(2023, 2, 1),
            reason=(
                "Child allowance: 80 euros for the first and second child, to the age of 19, from 1 February "
                "2023 (applied from 1 January); lõige 2 reworded on 1 July 2023. A latest version older than "
                "1 February 2023 still reads 60 euros and 16 years."
            ),
        ),
        CanaryFact(
            citation="PHS § 21",
            assert_latest_start_gte=date(2024, 1, 1),
            reason=(
                "The allowance for families with many children fell from 650 / 850 to 450 / 650 euros on "
                "1 January 2024; an older latest version means a stale source."
            ),
        ),
        CanaryFact(
            citation="TuMS § 4",
            assert_latest_start_gte=date(2025, 1, 1),
            reason=(
                "The income tax rate rose from 20% to 22% on 1 January 2025 (RT I, 30.06.2023, 107); a latest "
                "version of § 4 older than that still reads 20%."
            ),
        ),
        CanaryFact(
            citation="TuMS § 23",
            assert_latest_start_gte=date(2026, 1, 1),
            reason=(
                "From 1 January 2026 the basic allowance is a flat 8400 euros a year (7848, withdrawn above "
                "14 400 euros of income, until then); an older latest version means the 2026 text is not held."
            ),
        ),
    ]
