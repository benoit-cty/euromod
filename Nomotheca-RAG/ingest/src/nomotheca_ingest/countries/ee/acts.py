"""The Estonian acts EUROMOD cites most, and the dates their history is sampled at.

Kept apart from the parser so the fetcher (which answers a hand-typed
``tt-<group>`` from this table) and the resolver can read it without a cycle.
"""

from __future__ import annotations

from datetime import date

# EUROMOD policy dates sampled from each act's version history: Riigi Teataja
# republishes the whole act for every validity period (107 versions of the
# income tax act, 0.7 MB each), so only the versions in force on these dates
# are fetched, plus the one in force on the day of the fetch. Each paragraph
# still starts on the date its own last amendment took effect (its
# muutmismarge), never on the sampling date. 1 July is sampled as well as
# 1 January because Estonian family benefits, excises and VAT have changed in
# mid-year (CR Y16 §1.1). Extend the range to widen the window.
POLICY_DATES: tuple[date, ...] = tuple(date(year, month, 1) for year in range(2022, 2027) for month in (1, 7))

# Group of consolidated texts (terviktekstiGrupiID) -> (official abbreviation,
# title). The group is the one identifier every version of an act shares; the
# abbreviation (lühend) is Riigi Teataja's own, the way Estonian lawyers cite
# the act («TuMS § 4»), and is what the documented search is keyed on.
# Curated, because a version's XML states the abbreviation only when its
# editors filed one, and a unit's citation must not change between versions.
KNOWN_ACTS: dict[int, tuple[str, str]] = {
    161969: ("TuMS", "Tulumaksuseadus"),
    161985: ("SMS", "Sotsiaalmaksuseadus"),
    162491: ("TKindlS", "Töötuskindlustuse seadus"),
    157541: ("KoPS", "Kogumispensionide seadus"),
    1035395: ("PHS", "Perehüvitiste seadus"),
    1032355: ("SHS", "Sotsiaalhoolekande seadus"),
    153716: ("RPKS", "Riikliku pensionikindlustuse seadus"),
    1056097: ("TöMS", "Tööturumeetmete seadus"),
    # Repealed on 1 January 2024 (replaced by TöMS): the unemployment allowance of 2022 and 2023.
    159033: ("TTTS", "Tööturuteenuste ja -toetuste seadus"),
    159387: ("PISTS", "Puuetega inimeste sotsiaaltoetuste seadus"),
    162949: ("RaKS", "Ravikindlustuse seadus"),
    331584: ("TLS", "Töölepingu seadus"),
    163383: ("KMS", "Käibemaksuseadus"),
    163125: ("ATKEAS", "Alkoholi-, tubaka-, kütuse- ja elektriaktsiisi seadus"),
}
