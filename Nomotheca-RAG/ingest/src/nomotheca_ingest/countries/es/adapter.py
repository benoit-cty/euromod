"""Spanish adapter wiring resolver, fetcher, parser, and expansion hooks."""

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
from nomotheca_ingest.countries.es.fetcher import SOURCE_CODE, fetch_boe
from nomotheca_ingest.countries.es.parser import parse_boe_xml
from nomotheca_ingest.countries.es.resolver import EsResolver, canary_facts

ES_URL_SOURCE = UrlSource(
    name="BOE",
    # boe.es serves both the human view (/buscar/act.php?id=) and the
    # open-data API this adapter fetches, so one domain covers both.
    domains=("boe.es",),
    # The analytical id, -A- series only: "disposiciones generales", the only
    # series the legislacion-consolidada API serves.
    # BOE-A-…, and the regional-gazette ids BOE keeps for a community's act it
    # consolidates without having published it itself: BOA-d-2005-90006 is
    # Aragón's consolidated tax text, BOCM-m-2010-90068 Madrid's. Until 18 Nov
    # 2026 only BOE-A was accepted and no regional income-tax scale was held.
    id_pattern=re.compile(r"\b(?:BOE-A|(?:BO[A-Z]{1,3}|DO[A-Z]{1,2})-[a-z])-\d{4}-\d+\b"),
)


#: The act id in the URL of an archived BOE payload: the consolidated API
#: (…/legislacion-consolidada/id/<id>), its /buscar/xml.php?id=<id> form and the
#: daily gazette's /diario_boe/xml.php?id=<id>. The /buscar/act.php HTML view
#: is not a payload the parser reads.
_SNAPSHOT_ID = re.compile(
    r"/(?:datosabiertos/api/legislacion-consolidada/id/|buscar/xml\.php\?id=|diario_boe/xml\.php\?id=)"
    r"(?P<id>[A-Z]{2,4}-[A-Za-z]-\d{4}-\d+)\b"
)


class EsAdapter(BaseAdapter):
    """Spain implementation of the country adapter protocol."""

    #: The kinds a reviewer may state for a contributed document, in the
    #: country's own words, in hierarchy order (see core.contributed.kinds).
    contributed_kinds: ContributedKinds = (
        ("ley", NormLevel.STATUTE),
        ("real_decreto", NormLevel.GOVERNMENT_REGULATION),
        ("orden", NormLevel.MINISTERIAL_ORDER),
        ("convenio_colectivo", NormLevel.COLLECTIVE_AGREEMENT),
        ("circular", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("consulta_vinculante", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("other", NormLevel.OTHER),
    )

    jurisdiction = "ES"
    url_source = ES_URL_SOURCE
    default_source_code = SOURCE_CODE

    def __init__(self, resolver: EsResolver | None = None) -> None:
        """Create the adapter with an optional resolver implementation."""
        self._resolver = resolver or EsResolver()

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve a Spanish citation to an exact BOE identifier."""
        return self._resolver.resolve(ref, as_of)

    def fetch(self, ref: SourceRef, http: SnapshotClient) -> Snapshot:
        """Fetch an act from the BOE open-data API (gazette XML if never consolidated)."""
        return fetch_boe(ref, http)

    def parse(self, snapshot_bytes: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
        """Parse archived BOE XML into country-neutral IR."""
        return parse_boe_xml(snapshot_bytes, ref, snapshot)

    def expand(self, doc: ParsedDoc) -> list[WorkItem]:
        """Return follow-up work — always none for Spain.

        One BOE response is the whole act: metadata, every block, and every
        dated version of every block. There is nothing left to fetch, so the
        adapter deliberately has no expansion generation (contrast LT, whose
        consolidation index must be walked).
        """
        return []

    def source_ref_from_url(self, url: str, source_code: str) -> SourceRef | None:
        """Rebuild the SourceRef an archived BOE payload was fetched for.

        Every BOE payload URL carries the act id, so `reparse` replays the
        1 531 Spanish snapshots archived before refs were stored with them
        (16 Nov 2026) without the network — BOE's repeal dates reached the
        versions that way (`consolidated._whole_act_repeal`). A regional act
        files under its community from its own metadata, so the ref keeps ES.
        """
        match = _SNAPSHOT_ID.search(url)
        if not match:
            return None
        return SourceRef(
            jurisdiction=self.jurisdiction,
            source_code=source_code,
            source_id=match.group("id"),
            source_type="instrument",
        )

    def canary_facts(self) -> list[CanaryFact]:
        """Return Spanish freshness canaries for supported fiscal years."""
        return canary_facts()
