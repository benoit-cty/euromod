"""Fetch utilities for Italian legislation: Normattiva's open-data API.

Normattiva (Istituto Poligrafico e Zecca dello Stato) publishes every state act
as amended, keyless, CC BY 4.0. See ``Nomotheca-RAG/Italy_sources_analysis.md``.

Source ids used by this adapter:

- ``urn:nir:stato:legge:2024-12-30;207``       -> the act: its page on
  normattiva.it, read for the article tree only (``GET /uri-res/N2Ls?<urn>``)
- ``2024/12/31/24G00229``                       -> the same act by its ELI id
  (Gazzetta date + codice redazionale: ``GET /eli/id/<id>/CONSOLIDATED``)
- ``urn:nir:stato:legge:2024-12-30;207~art1``   -> one article, every version
  from ``WINDOW_START`` on
- ``urn:nir:stato:…;159:1~art1``                -> one annex (allegato 1)

The text comes from the documented open-data API, one article at a time:
``POST /atto/dettaglio-atto-urn`` with ``{"urn": "<urn>~art11!vig=2025-07-01"}``
answers with that article as in force on that day **and the first and last day
of that version**. The fetcher walks the chain — ask for the day after the last
day, until a version has no end — and archives the answers of one article as
one JSON bundle, so the snapshot holds exactly what the parser reads.

The API has no call that lists an act's articles, which is why the tree is read
from the act's public page. ``SnapshotClient`` only does GET, so the POSTs are
made here and stored with ``http.archive``.

Politeness lives here: one request at a time, at most one every
``MIN_INTERVAL`` seconds over both hosts, and a long back-off when the API
answers «Errore generico della chiamata, riprovare più tardi» (HTTP 500, which
it did for four minutes after a burst of malformed requests on 27 Nov 2026).
"""

from __future__ import annotations

import atexit
import json
import time
from collections.abc import Callable
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

import httpx

from nomotheca_ingest.core.snapshots import USER_AGENT, get_with_retries
from nomotheca_ingest.countries.it.parser import (
    PORTAL,
    WINDOW_START,
    is_article_id,
    normalise_id,
    read_act_page,
    select_document,
    split_urn,
    version_end,
)

if TYPE_CHECKING:
    from nomotheca_ingest.core.ir import Snapshot, SourceRef
    from nomotheca_ingest.core.snapshots import SnapshotClient


API_BASE = "https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1"
ARTICLE_ENDPOINT = f"{API_BASE}/atto/dettaglio-atto-urn"
SEARCH_ENDPOINT = f"{API_BASE}/ricerca/avanzata"

SOURCE_CODE = "IT-NORMATTIVA"

#: Seconds between two requests to Normattiva, API and portal together.
MIN_INTERVAL = 0.6
#: Seconds to wait before each retry of a failed API call.
BACKOFF = (2, 5, 15, 30, 60, 120)
#: Statuses that mean "try again later".
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
#: An article with more dated versions than this in the window is a bug, not a law.
MAX_VERSIONS = 150

#: (request URN) -> (HTTP status, body bytes). Replaced in tests.
Post = Callable[[str], tuple[int, bytes]]

_last_request = 0.0
_client: httpx.Client | None = None


# ---------------------------------------------------------------------------
# URLs
# ---------------------------------------------------------------------------


def act_page_url(source_id: str) -> str:
    """The public page of an act, by URN or by ELI id."""
    if source_id.startswith("urn:"):
        return f"{PORTAL}/uri-res/N2Ls?{source_id}"
    return f"{PORTAL}/eli/id/{source_id}/CONSOLIDATED"


def article_url(urn: str) -> str:
    """The URL an article bundle is archived under: the API call, URN in the query."""
    return f"{ARTICLE_ENDPOINT}?urn={urn}"


def search_body(kind: str, number: int, year: int) -> dict[str, Any]:
    """Body of the API's advanced search that finds an act by type, number and year.

    Discovery only (the resolver names it when a citation lacks the act's
    date): ``POST {SEARCH_ENDPOINT}`` answers with ``dataGU``,
    ``codiceRedazionale`` and the day and month the URN needs.
    """
    return {
        "denominazioneAtto": kind,
        "numeroProvvedimento": number,
        "annoProvvedimento": year,
        "orderType": "recente",
        "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 10},
    }


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------


def fetch_normattiva(ref: SourceRef, http: SnapshotClient, post: Post | None = None) -> Snapshot:
    """Fetch and archive what a source reference names: an act's tree or an article's chain."""
    source_id = normalise_id(ref.source_id)
    if is_article_id(source_id):
        return fetch_article(ref, http, post=post)
    return fetch_act_page(ref, http)


def fetch_act_page(ref: SourceRef, http: SnapshotClient) -> Snapshot:
    """GET an act's page (the article tree), retrying transient upstream errors."""
    url = act_page_url(normalise_id(ref.source_id))
    _wait()
    snapshot = get_with_retries(http, ref, url, attempts=4)
    if snapshot.http_status != 200:
        msg = f"Normattiva fetch failed with HTTP {snapshot.http_status} after retries: {url}"
        raise RuntimeError(msg)
    return snapshot


def fetch_article(ref: SourceRef, http: SnapshotClient, post: Post | None = None) -> Snapshot:
    """Walk one article's version chain on the API and archive it as one bundle."""
    source_id = normalise_id(ref.source_id)
    act_urn, part = split_urn(source_id)
    if ":stato:" not in act_urn:
        # A URN in the portal's own spelling (urn:nir:presidente.repubblica:
        # decreto:…), which the API refuses. The act's page says what it is.
        page_ref = ref.model_copy(update={"source_id": act_urn})
        act_urn = read_act_page(fetch_act_page(page_ref, http).raw_content).urn
    urn = f"{act_urn}{part}"
    responses = walk_versions(urn, post or _post_article, data_gu=ref.metadata.get("data_gu"))
    refused = responses[-1] if responses and responses[-1]["status"] == 400 else None
    if refused and "ordinal" not in ref.metadata:
        # Asked for by hand, not listed by an act's tree: a URN the API refuses
        # is the caller's mistake and must not look like an empty article.
        body = refused["body"] if isinstance(refused["body"], dict) else {}
        msg = f"Normattiva refused the URN {refused['urn']!r}: {body.get('message') or 'HTTP 400'}"
        raise ValueError(msg)
    bundle = {
        "urn": urn,
        "endpoint": ARTICLE_ENDPOINT,
        "window_start": WINDOW_START.isoformat(),
        "responses": responses,
    }
    content = json.dumps(bundle, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return http.archive(ref, article_url(urn), content, "application/json")


def walk_versions(
    urn: str, post: Post, *, start: date = WINDOW_START, data_gu: str | None = None
) -> list[dict[str, Any]]:
    """Every dated version of an article from ``start`` on, as the API's answers.

    Each answer states the first and last day of the version it holds, so the
    next question is the day after the last day. An article that did not exist
    yet on the day asked answers «NON ANCORA ESISTENTE O VIGENTE» with the day
    before it starts as its last day: the walk passes through it.
    """
    responses: list[dict[str, Any]] = []
    day = start
    for _ in range(MAX_VERSIONS):
        request_urn = f"{urn}!vig={day.isoformat()}"
        status, raw = post(request_urn)
        body = _json(raw)
        responses.append({"urn": request_urn, "status": status, "body": body})
        if status != 200:
            break  # 404: the act has no such article; 400: a URN the API refuses
        document = select_document(body, data_gu)
        if document is None:
            break
        _drop_other_documents(body, document)
        last_day = version_end(document)
        if last_day is None or last_day < day:
            break
        day = last_day + timedelta(days=1)
    else:
        # A chain cut short would end on a version that is not the last one,
        # and the corpus would hold a superseded text as current.
        msg = f"More than {MAX_VERSIONS} versions of {urn} since {start.isoformat()}: the walk did not reach the end"
        raise RuntimeError(msg)
    return responses


def _drop_other_documents(body: dict[str, Any], document: dict[str, Any]) -> None:
    """Keep only the act's own entry of an answer that lists two documents.

    A budget law's URN also names its republication with notes, 200 kB that
    come back with every one of the article's thirty-odd versions and that the
    parser never reads: 7 MB of an 11 MB bundle for L. 207/2024 art. 1. What
    was left out is named in ``documenti_omessi``.
    """
    data = body["data"]
    others = [item for item in data.get("lista") or [] if item is not document]
    if others:
        data["lista"] = [document]
        data["documenti_omessi"] = [" ".join((item.get("sottoTitolo") or "").split())[:160] for item in others]


def _json(raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


# ---------------------------------------------------------------------------
# HTTP (POST) and politeness
# ---------------------------------------------------------------------------


def _wait() -> None:
    """Keep ``MIN_INTERVAL`` between two requests of this process."""
    global _last_request
    pause = _last_request + MIN_INTERVAL - time.monotonic()
    if pause > 0:
        time.sleep(pause)
    _last_request = time.monotonic()


def _http() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=90.0, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        atexit.register(_client.close)
    return _client


def _post_article(request_urn: str) -> tuple[int, bytes]:
    """One read call of the open-data API, retried while it says "later"."""
    status, content = 0, b""
    for attempt in range(len(BACKOFF) + 1):
        _wait()
        try:
            response = _http().post(ARTICLE_ENDPOINT, json={"urn": request_urn})
            status, content = response.status_code, response.content
        except httpx.TransportError as error:
            status, content = 0, str(error).encode("utf-8")
        if status not in _RETRY_STATUSES and status != 0:
            return status, content
        if attempt < len(BACKOFF):
            time.sleep(BACKOFF[attempt])
    msg = f"Normattiva API failed with HTTP {status or 'no answer'} after retries: {request_urn} ({content[:200]!r})"
    raise RuntimeError(msg)
