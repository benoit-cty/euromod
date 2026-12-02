"""Fetch utilities for Finnish legislation from the Finlex open-data REST API.

Finlex (Ministry of Justice) serves the Statute Book of Finland as Akoma Ntoso
3.0 XML, keyless, from ``opendata.finlex.fi``. finlex.fi is the human-facing
portal for the same texts and is never fetched. See
``Nomotheca-RAG/Finland_sources_analysis.md``.

Source ids used by this adapter (``<year>/<number>`` as in every Finlex URL):

- ``1992/1535``                -> the act: its newest consolidated text
  (``statute-consolidated/1992/1535/fin@latest``), or, when Finlex has none —
  an amending statute —, the act as enacted (``statute/2024/702/fin@``)
- ``1992/1535/versions``       -> the list of its consolidated versions, every
  page of it merged into one archived document
- ``1992/1535/fin@20240702``   -> one consolidated version (``fin@`` with no
  number is the text of an act that was never amended)
- ``2021/1016/alkup``          -> the act as enacted, asked for by name
  («alkuperäinen», the word Finlex's own ELI uses): where the parser sends the
  run when the consolidated record turns out to hold no text

The API asks for a User-Agent, answers 429 when it throttles, and pages every
list ten rows at a time. One request at a time, never more than two a second.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
from typing import TYPE_CHECKING

from nomotheca_ingest.core.snapshots import get_with_retries
from nomotheca_ingest.countries.fi.akn import decode

if TYPE_CHECKING:
    from nomotheca_ingest.core.ir import Snapshot, SourceRef
    from nomotheca_ingest.core.snapshots import SnapshotClient


API_BASE = "https://opendata.finlex.fi/finlex/avoindata/v1"
CONSOLIDATED = "statute-consolidated"
AS_ENACTED = "statute"
VERSION_LIST_SUFFIX = "/versions"
AS_ENACTED_SUFFIX = "/alkup"

XML_HEADERS = {"Accept": "application/xml"}
JSON_HEADERS = {"Accept": "application/json"}

#: The API's own maximum page size for a list.
LIST_PAGE_SIZE = 10
#: No act has had anywhere near this many pages of versions; a list that keeps
#: answering full pages past it is a pagination fault, not a long history.
MAX_LIST_PAGES = 200
#: Seconds between two requests: the guide warns of throttling and names no rate.
MIN_INTERVAL = 0.6

_ID_RE = re.compile(r"^((?:19|20)\d{2})/(\d{1,4})$")
_VERSION_RE = re.compile(r"^((?:19|20)\d{2})/(\d{1,4})/(fin|swe)@(\w*)$")

_last_request = 0.0


def split_id(source_id: str) -> tuple[str, str]:
    """``1992/1535`` -> (``1992``, ``1535``); anything else is refused, with the form to use."""
    match = _ID_RE.match(source_id.strip())
    if match is None:
        msg = (
            f"Not a Finlex statute id: {source_id!r}. Use <year>/<number> as in the act's finlex.fi URL "
            "(1992/1535 for Tuloverolaki, 1535/1992 in a citation)."
        )
        raise ValueError(msg)
    return match.group(1), match.group(2)


def act_url(collection: str, year: str, number: str, lang_version: str) -> str:
    """URL of one text: a collection, the act, and ``fin@<version>``."""
    return f"{API_BASE}/akn/fi/act/{collection}/{year}/{number}/{lang_version}"


def version_list_url(year: str, number: str, last_seen: str | None = None) -> str:
    """URL of one page of an act's consolidated versions, after ``last_seen``."""
    params = {
        "format": "json",
        "startYear": year,
        "endYear": year,
        "documentNumber": number,
        "limit": str(LIST_PAGE_SIZE),
    }
    if last_seen:
        params["lastSeen"] = last_seen
    return f"{API_BASE}/akn/fi/act/{CONSOLIDATED}/list?{urllib.parse.urlencode(params, safe='/@')}"


def url_for_ref(ref: SourceRef) -> str:
    """Map an FI source reference onto the first URL that serves it."""
    source_id = ref.source_id
    if source_id.endswith(VERSION_LIST_SUFFIX):
        return version_list_url(*split_id(source_id.removesuffix(VERSION_LIST_SUFFIX)))
    if source_id.endswith(AS_ENACTED_SUFFIX):
        return act_url(AS_ENACTED, *split_id(source_id.removesuffix(AS_ENACTED_SUFFIX)), "fin@")
    version = _VERSION_RE.match(source_id)
    if version is not None:
        year, number, lang, label = version.groups()
        return act_url(CONSOLIDATED, year, number, f"{lang}@{label}")
    year, number = split_id(source_id)
    return act_url(CONSOLIDATED, year, number, "fin@latest")


def fetch_finlex(ref: SourceRef, http: SnapshotClient) -> Snapshot:
    """Fetch and archive what a source id names."""
    source_id = ref.source_id
    if source_id.endswith(VERSION_LIST_SUFFIX):
        return _fetch_version_list(ref, http)
    url = url_for_ref(ref)
    snapshot = _get(http, ref, url, XML_HEADERS)
    if snapshot.http_status == 404 and _ID_RE.match(source_id):
        # No consolidated text: Finlex keeps one for the acts it maintains, not
        # for an amending statute. Read the act as it was enacted.
        url = act_url(AS_ENACTED, *split_id(source_id), "fin@")
        snapshot = _get(http, ref, url, XML_HEADERS)
    if snapshot.http_status != 200:
        # Failing here keeps an error body from reaching the XML parser as an
        # opaque ParseError.
        msg = f"Finlex fetch failed with HTTP {snapshot.http_status}: {url}"
        raise RuntimeError(msg)
    return snapshot


def _fetch_version_list(ref: SourceRef, http: SnapshotClient) -> Snapshot:
    """Read every page of an act's version list and archive them as one document.

    A page holds ten rows and the next one is asked for by the last row seen.
    Rows come ordered by their URI, so the Finnish versions (``fin@…``) all
    precede the Swedish ones: paging stops at the first page that reaches
    them. Each page is archived as fetched; the parser reads the merge.
    """
    year, number = split_id(ref.source_id.removesuffix(VERSION_LIST_SUFFIX))
    rows: list[dict] = []
    last_seen: str | None = None
    first_url = version_list_url(year, number)
    for _ in range(MAX_LIST_PAGES):
        url = version_list_url(year, number, last_seen)
        snapshot = _get(http, ref, url, JSON_HEADERS)
        if snapshot.http_status != 200:
            msg = f"Finlex version list failed with HTTP {snapshot.http_status}: {url}"
            raise RuntimeError(msg)
        page = json.loads(decode(snapshot.raw_content).decode("utf-8"))
        rows.extend(page)
        finnish = [row for row in page if "/fin@" in row.get("akn_uri", "")]
        if len(page) < LIST_PAGE_SIZE or len(finnish) < len(page):
            break
        last_seen = urllib.parse.urlsplit(page[-1]["akn_uri"]).path.removeprefix(urllib.parse.urlsplit(API_BASE).path)
    else:
        msg = f"Finlex version list for {year}/{number} did not end after {MAX_LIST_PAGES} pages"
        raise RuntimeError(msg)
    merged = json.dumps({"act": f"{year}/{number}", "versions": rows}, ensure_ascii=False).encode("utf-8")
    return http.archive(ref, first_url, merged, "application/json")


def _get(http: SnapshotClient, ref: SourceRef, url: str, headers: dict[str, str]) -> Snapshot:
    """One polite GET: spaced from the previous one, retried with back-off on 429 and 5xx."""
    global _last_request
    wait = _last_request + MIN_INTERVAL - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    try:
        return get_with_retries(http, ref, url, headers=headers, attempts=5)
    finally:
        _last_request = time.monotonic()
