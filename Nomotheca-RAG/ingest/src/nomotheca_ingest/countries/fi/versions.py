"""Which consolidated versions of a Finnish act to fetch.

Finlex mints a consolidated version each time an amending statute is
published and names it after that statute: ``fin@20240702`` is the text with
everything up to statute 702/2024 written in. Tuloverolaki has 89 of them
since 2015, each the whole act (~1.2 MB), so they are sampled, as the Dutch
toestanden are: the version current at each EUROMOD policy date, and the
newest.

A version carries no validity date. The date in its ELI alias
(``…/ajantasa/2024-12-05/fin``) is the day statute 702/2024 was *issued*; the
statute took effect on 1 January 2025. So "the version current on a date" is
decided by the entry into force of the statute each version is named after,
which the newest version's ``finlex:amendedBy`` table gives for all of them:
the highest-numbered version whose statute was in force by that date. It
holds every amendment in force that day, and may hold later ones already
published — those are printed with their start date and the wording they
replace, which ``wordings.py`` reads. The validity loaded is therefore each
wording's own, never the sampling date.
"""

from __future__ import annotations

from datetime import date

# EUROMOD policy dates sampled from each act's version history: 1 January and
# 1 July of every system year, as for the Netherlands. Extend to widen the
# window; a wording that came and went between two dates is still loaded when
# a sampled version prints it as the earlier wording of its successor.
POLICY_DATES: tuple[date, ...] = tuple(date(year, month, 1) for year in range(2022, 2027) for month in (1, 7))


def select_versions(
    versions: list[str],
    in_force: dict[str, date],
    *,
    own_start: date | None = None,
    targets: tuple[date, ...] = POLICY_DATES,
) -> list[str]:
    """The version ids to ingest, oldest first.

    ``versions`` are the ids the version list holds (``"20240702"``; ``""`` is
    the text as enacted, which Finlex keeps as the first "version" of an act
    amended only later). ``in_force`` maps a statute key to its entry into
    force; a version whose statute has no date is never picked for a policy
    date. The newest version is always included, so the corpus holds the
    current law between policy dates.
    """
    ordered = sorted(set(versions))
    if not ordered:
        return []

    def started(version: str) -> date | None:
        return own_start if version == "" else in_force.get(version)

    chosen = {ordered[-1]}
    for target in targets:
        current = [v for v in ordered if (day := started(v)) is not None and day <= target]
        if current:
            chosen.add(current[-1])
    return sorted(chosen)
