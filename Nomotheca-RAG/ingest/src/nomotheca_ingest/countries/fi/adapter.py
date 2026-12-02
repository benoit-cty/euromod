"""Finnish adapter wiring resolver, fetcher, parser, and expansion hooks."""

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
)
from nomotheca_ingest.core.snapshots import SnapshotClient
from nomotheca_ingest.countries.base import BaseAdapter, UrlSource
from nomotheca_ingest.countries.fi.fetcher import fetch_finlex
from nomotheca_ingest.countries.fi.parser import parse_finlex
from nomotheca_ingest.countries.fi.resolver import FiResolver, canary_facts

FI_URL_SOURCE = UrlSource(
    name="Finlex",
    domains=("finlex.fi",),
    # The statute's <year>/<number>, where a Finlex URL carries a statute:
    # the consolidated text (/fi/lainsaadanto/1992/1535, /sv/lagstiftning/…,
    # /en/legislation/…), the statute book (/fi/lainsaadanto/saadoskokoelma/
    # 2024/701, /sv/lagstiftning/forfattningssamling/…, /en/legislation/
    # collection/…), the ELI (data.finlex.fi/eli/sd/1992/1535/…) and the open
    # data path (…/akn/fi/act/statute-consolidated/1992/1535/…). The path
    # segment before it is required, by lookbehind so that the match is the id
    # alone: the same portal numbers its case law (/korkein-oikeus/…/2024/12)
    # and its government proposals (/hallituksen-esitykset/2024/108) the same
    # way, and those are not statutes.
    id_pattern=re.compile(
        r"(?:(?<=/lainsaadanto/)|(?<=/lagstiftning/)|(?<=/legislation/)|(?<=/saadoskokoelma/)"
        r"|(?<=/forfattningssamling/)|(?<=/collection/)|(?<=/eli/sd/)|(?<=/statute/)"
        r"|(?<=/statute-consolidated/))(?:19|20)\d{2}/\d{1,4}(?![\d-])"
    ),
    no_id_hint=(
        "this is a Finlex URL but not a statute's page — paste the act's page "
        "(finlex.fi/fi/lainsaadanto/<year>/<number>) or give its <year>/<number>"
    ),
)


class FiAdapter(BaseAdapter):
    """Finland implementation of the country adapter protocol."""

    #: The kinds a reviewer may state for a contributed document, in the
    #: country's own words, in hierarchy order (see core.contributed.kinds).
    #: «ohje» is an authority's guidance (Verohallinnon ohje, Kelan
    #: etuusohje); «tiedote» a notice — how Kela publishes each year's indexed
    #: benefit amounts, which no statute prints.
    contributed_kinds: ContributedKinds = (
        ("laki", NormLevel.STATUTE),
        ("valtioneuvoston_asetus", NormLevel.GOVERNMENT_REGULATION),
        ("ministerion_asetus", NormLevel.MINISTERIAL_ORDER),
        ("tyoehtosopimus", NormLevel.COLLECTIVE_AGREEMENT),
        ("ohje", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("tiedote", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("other", NormLevel.OTHER),
    )

    jurisdiction = "FI"
    url_source = FI_URL_SOURCE
    default_source_code = "FI-FINLEX"

    def __init__(self, resolver: FiResolver | None = None) -> None:
        """Create the adapter with an optional resolver implementation."""
        self._resolver = resolver or FiResolver()

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve a Finnish citation to the act's Finlex id."""
        return self._resolver.resolve(ref, as_of)

    def fetch(self, ref: SourceRef, http: SnapshotClient) -> Snapshot:
        """Fetch a Finlex payload from the open-data API."""
        return fetch_finlex(ref, http)

    def parse(self, snapshot_bytes: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
        """Parse archived Finlex XML or JSON into country-neutral IR."""
        return parse_finlex(snapshot_bytes, ref, snapshot)

    def child_metadata(self, child: dict) -> dict:
        """The version list is read with the amending statutes' dates its parent found."""
        return dict(child.get("metadata") or {})

    def canary_facts(self) -> list[CanaryFact]:
        """Return Finnish freshness canaries for supported fiscal years."""
        return canary_facts()
