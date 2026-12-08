"""Estonian adapter (Riigi Teataja) wiring resolver, fetcher, parser, and expansion hooks."""

from __future__ import annotations

import re
from datetime import date

from nomotheca_ingest.core.ir import (
    CanaryFact,
    CitationRef,
    ContributedKinds,
    NormLevel,
    ParsedDoc,
    Snapshot,
    SourceRef,
    WorkItem,
)
from nomotheca_ingest.core.snapshots import SnapshotClient
from nomotheca_ingest.countries.base import BaseAdapter, UrlSource
from nomotheca_ingest.countries.ee.fetcher import SOURCE_CODE, fetch_rt
from nomotheca_ingest.countries.ee.parser import parse_rt
from nomotheca_ingest.countries.ee.resolver import EeResolver, canary_facts

EE_URL_SOURCE = UrlSource(
    name="Riigi Teataja",
    domains=("riigiteataja.ee",),
    # The globaalID of one published text: the number of a /akt/<id> URL
    # (/akt/109072026066, /akt/120122024005?leiaKehtiv), 12 digits since
    # November 2010 -- part of the gazette (1 = RT I … 4 = RT IV), day, month,
    # year, item -- and 5 to 8 digits for the texts migrated from before. A
    # bare 12-digit number is taken too, since the scout's model answers with
    # ids, not URLs; a bare short number is not, it could be anything.
    id_pattern=re.compile(r"(?<=/akt/)\d{5,12}\b|\b[1-4]\d{11}\b"),
    refusals=(
        (
            # /en/eli/530092025005/consolide: the id is the translation's, and
            # a translation is neither authentic nor what this adapter reads.
            re.compile(r"/en/(?:eli|akt)/"),
            "this is Riigi Teataja's English translation, which has no legal force — paste the URL of the "
            "Estonian text instead (riigiteataja.ee/akt/<number>)",
        ),
    ),
    no_id_hint=(
        "this is a Riigi Teataja URL but it carries no act number — paste the act's own "
        "riigiteataja.ee/akt/<number> URL, or upload the saved file (an annex PDF, for instance)"
    ),
)


class EeAdapter(BaseAdapter):
    """Estonia implementation of the country adapter protocol."""

    #: The kinds a reviewer may state for a contributed document, in the
    #: country's own words, in hierarchy order (see core.contributed.kinds).
    contributed_kinds: ContributedKinds = (
        ("seadus", NormLevel.STATUTE),
        ("vabariigi_valitsuse_maarus", NormLevel.GOVERNMENT_REGULATION),
        ("ministri_maarus", NormLevel.MINISTERIAL_ORDER),
        ("kollektiivleping", NormLevel.COLLECTIVE_AGREEMENT),
        ("juhend", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("other", NormLevel.OTHER),
    )

    jurisdiction = "EE"
    url_source = EE_URL_SOURCE
    default_source_code = SOURCE_CODE

    def __init__(self, resolver: EeResolver | None = None) -> None:
        """Create the adapter with an optional resolver implementation."""
        self._resolver = resolver or EeResolver()

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve an Estonian citation to its act's version list."""
        return self._resolver.resolve(ref, as_of)

    def fetch(self, ref: SourceRef, http: SnapshotClient) -> Snapshot:
        """Fetch a Riigi Teataja text or version list from the documented open-data routes."""
        return fetch_rt(ref, http)

    def parse(self, snapshot_bytes: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
        """Parse archived Riigi Teataja XML or search JSON into country-neutral IR."""
        return parse_rt(snapshot_bytes, ref, snapshot)

    def expand(self, doc: ParsedDoc) -> list[WorkItem]:
        """Follow the parser's child references; fail the ingest on a payload it could not use.

        The parser never raises (an archive replay reads failed snapshots too)
        and states the problem instead. Here, where only a live ingest passes,
        it becomes an error: an act that silently loads nothing is the worst
        outcome for a gap-fill.
        """
        problem = doc.metadata.get("problem")
        if problem:
            msg = f"EE ingest stopped: {problem}"
            raise RuntimeError(msg)
        return super().expand(doc)

    def child_metadata(self, child: dict) -> dict:
        """What the next fetch needs: the search key of a version list, an act's repeal date."""
        return dict(child.get("metadata") or {})

    def canary_facts(self) -> list[CanaryFact]:
        """Return Estonian freshness canaries for supported fiscal years."""
        return canary_facts()
