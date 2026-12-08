"""Italian adapter wiring resolver, fetcher, parser, and expansion hooks."""

from __future__ import annotations

import re
from dataclasses import dataclass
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
from nomotheca_ingest.countries.it.fetcher import SOURCE_CODE, fetch_normattiva
from nomotheca_ingest.countries.it.parser import parse_normattiva
from nomotheca_ingest.countries.it.resolver import ItResolver, canary_facts

# What the tree told us about an article, carried to its own fetch and parse.
_CHILD_KEYS = ("ordinal", "containers", "pages", "annex", "annex_article", "codice_redazionale", "data_gu")

_PORTAL_QUERY = re.compile(
    r"atto\.dataPubblicazioneGazzetta=(\d{4})-(\d{2})-(\d{2}).*?atto\.codiceRedazionale=(\d{2,3}[A-Za-z]\d{4,5})",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class _PortalId:
    national_id: str
    tier: str


def resolve_portal_url(url: str, database_url: str | None = None) -> _PortalId | None:
    """The ELI id in a ``/atto/caricaDettaglioAtto?…`` URL, where it is two query fields.

    ``…?atto.dataPubblicazioneGazzetta=2024-12-31&atto.codiceRedazionale=24G00229``
    is the address the portal's own search results use. No lookup: the URL
    holds both halves of the id, just not next to each other.
    """
    found = _PORTAL_QUERY.search(url.replace("&amp;", "&"))
    if found is None:
        return None
    year, month, day, codice = found.groups()
    return _PortalId(national_id=f"{year}/{month}/{day}/{codice.upper()}", tier="url_query")


IT_URL_SOURCE = UrlSource(
    name="Normattiva",
    # normattiva.it only. gazzettaufficiale.it prints the same acts under the
    # same ELI id, but also everything Normattiva does not hold (unnumbered
    # ministerial decrees, circulars): claiming that domain would refuse the
    # documents a reviewer can only bring in as contributed documents.
    domains=("normattiva.it",),
    # The act's URN as the portal's permalinks carry it
    # (/uri-res/N2Ls?urn:nir:stato:legge:2024-12-30;207), with the article when
    # the link names one (~art11, ~art16bis, :1~art1 for annex 1), or the ELI id
    # of /eli/id/2024/12/31/24G00229/… — Gazzetta date + codice redazionale.
    id_pattern=re.compile(
        r"urn:nir:[a-z.]+:[a-z.]+:\d{4}-\d{2}-\d{2};\d+(?:(?::\d+)?~art\d+[a-z]*)?"
        r"|(?<!\d)\d{4}/\d{2}/\d{2}/\d{2,3}[A-Z]\d{4,5}\b"
    ),
    no_id_hint=(
        "This is a Normattiva page, but its address names no act. Open the act and paste its permalink "
        "(«Collegamento permanente»: https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2024-12-30;207)."
    ),
    resolve=resolve_portal_url,
)


class ItAdapter(BaseAdapter):
    """Italy implementation of the country adapter protocol."""

    #: The kinds a reviewer may state for a contributed document, in the
    #: country's own words, in hierarchy order (see core.contributed.kinds).
    contributed_kinds: ContributedKinds = (
        ("legge", NormLevel.STATUTE),
        ("decreto_legge", NormLevel.STATUTE),
        ("decreto_legislativo", NormLevel.STATUTE),
        ("decreto_del_presidente_della_repubblica", NormLevel.GOVERNMENT_REGULATION),
        ("decreto_del_presidente_del_consiglio_dei_ministri", NormLevel.GOVERNMENT_REGULATION),
        ("decreto_ministeriale", NormLevel.MINISTERIAL_ORDER),
        ("contratto_collettivo", NormLevel.COLLECTIVE_AGREEMENT),
        ("circolare", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("messaggio", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("provvedimento", NormLevel.ADMINISTRATIVE_GUIDANCE),
        ("other", NormLevel.OTHER),
    )

    jurisdiction = "IT"
    url_source = IT_URL_SOURCE
    default_source_code = SOURCE_CODE

    def __init__(self, resolver: ItResolver | None = None) -> None:
        """Create the adapter with an optional resolver implementation."""
        self._resolver = resolver or ItResolver()

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]:
        """Resolve an Italian citation to a Normattiva URN (the act, or one article)."""
        return self._resolver.resolve(ref, as_of)

    def fetch(self, ref: SourceRef, http: SnapshotClient) -> Snapshot:
        """Fetch an act's article tree, or one article's version chain from the open-data API."""
        return fetch_normattiva(ref, http)

    def parse(self, snapshot_bytes: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
        """Parse an archived act page or article bundle into country-neutral IR."""
        return parse_normattiva(snapshot_bytes, ref, snapshot)

    def child_metadata(self, child: dict) -> dict:
        """An article's reference carries what the act's tree said about it."""
        return {key: child[key] for key in _CHILD_KEYS if child.get(key) not in (None, [], "")}

    def child_reason(self, doc: ParsedDoc, child: dict) -> str:
        return f"{doc.metadata.get('urn') or doc.ref.source_id} contains {child.get('title') or child['source_id']}"

    def canary_facts(self) -> list[CanaryFact]:
        """Return Italian freshness canaries for supported fiscal years."""
        return canary_facts()
