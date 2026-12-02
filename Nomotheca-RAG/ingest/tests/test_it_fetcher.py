"""URL-building, version-walk, archiving and retry tests for the Italian fetcher.

No network: the API call is a function handed to the fetcher (or the module's
HTTP client replaced by a stand-in), and the snapshot client is a recorder.
The answers are shaped like the real ones of 2026-11-27 (see
``test_it_parser.py``), cut down to the fields the walk reads.
"""

import json
from datetime import date
from uuid import uuid4

import httpx
import pytest
from nomotheca_ingest.core.ir import Snapshot, SourceRef
from nomotheca_ingest.core.snapshots import USER_AGENT
from nomotheca_ingest.countries.it import fetcher
from nomotheca_ingest.countries.it.fetcher import (
    ARTICLE_ENDPOINT,
    act_page_url,
    article_url,
    fetch_act_page,
    fetch_article,
    fetch_normattiva,
    search_body,
    walk_versions,
)
from nomotheca_ingest.countries.it.parser import parse_normattiva

TUIR = "urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917"
BUDGET_2025 = "urn:nir:stato:legge:2024-12-30;207"

ARTICLE_HTML = (
    '<div class="bodyTesto"><h2 class="article-num-akn" id="art_11">Art. 11</h2>'
    '<div class="article-heading-akn">(Determinazione dell\'imposta)</div>'
    '<div class="art-commi-div-akn"><div class="art-comma-div-akn"><span class="comma-num-akn">1. </span>'
    '<span class="art_text_in_comma">{text}</span></div></div></div>'
)

ACT_PAGE = (
    b"<html><head><title>DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917 - Normattiva</title></head>"
    b'<body><a href="/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=1986-12-31&atto.codiceRedazionale=086U0917">'
    b'x</a><div id="albero"><ul></ul></div></body></html>'
)


def _ref(source_id: str, source_type: str = "article", **metadata: object) -> SourceRef:
    return SourceRef(
        jurisdiction="IT", source_code="IT-NORMATTIVA", source_id=source_id, source_type=source_type, metadata=metadata
    )


def _atto(start: str, end: str, text: str = "testo", gazette: tuple[int, int, int] = (1986, 12, 31)) -> dict:
    return {
        "titolo": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917",
        "sottoTitolo": "Approvazione del testo unico delle imposte sui redditi.\n",
        "articoloHtml": ARTICLE_HTML.format(text=text),
        "tipoProvvedimentoDescrizione": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA",
        "annoProvvedimento": 1986,
        "meseProvvedimento": 12,
        "giornoProvvedimento": 22,
        "numeroProvvedimento": 917,
        "annoGU": gazette[0],
        "meseGU": gazette[1],
        "giornoGU": gazette[2],
        "numeroGU": 302,
        "articoloDataInizioVigenza": start,
        "articoloDataFineVigenza": end,
    }


def _ok(atto: dict | None = None, lista: list[dict] | None = None) -> tuple[int, bytes]:
    body = {"code": None, "message": None, "data": {"atto": atto, "lista": lista, "message": "ok"}, "success": True}
    return 200, json.dumps(body).encode("utf-8")


class _Api:
    """Stand-in for the API: answers by the ``!vig=`` date asked, and records the questions."""

    def __init__(self, answers: dict[str, tuple[int, bytes]]) -> None:
        self.answers = answers
        self.asked: list[str] = []

    def __call__(self, request_urn: str) -> tuple[int, bytes]:
        self.asked.append(request_urn)
        return self.answers[request_urn.rsplit("!vig=", 1)[1]]


class _Archive:
    """SnapshotClient stand-in: records GETs and archived bundles."""

    def __init__(self, page: bytes = ACT_PAGE, statuses: tuple[int, ...] = (200,)) -> None:
        self.page = page
        self.statuses = list(statuses)
        self.gets: list[str] = []
        self.archived: list[tuple[SourceRef, str, bytes, str]] = []

    def get(self, ref: SourceRef, url: str, headers: dict[str, str] | None = None) -> Snapshot:
        self.gets.append(url)
        status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return self._snapshot(ref, url, self.page, "text/html;charset=UTF-8", status)

    def archive(self, ref: SourceRef, url: str, content: bytes, content_type: str) -> Snapshot:
        self.archived.append((ref, url, content, content_type))
        return self._snapshot(ref, url, content, content_type, 200)

    @staticmethod
    def _snapshot(ref: SourceRef, url: str, content: bytes, content_type: str, status: int) -> Snapshot:
        return Snapshot(
            id=uuid4(),
            source_code=ref.source_code,
            url=url,
            http_status=status,
            content_type=content_type,
            content_hash="0" * 64,
            raw_content=content,
        )


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    """No test sleeps: the politeness clock and the back-off are recorded instead."""
    slept: list[float] = []
    monkeypatch.setattr(fetcher.time, "sleep", slept.append)
    monkeypatch.setattr("nomotheca_ingest.core.snapshots.time.sleep", slept.append)
    monkeypatch.setattr(fetcher, "_last_request", 0.0)
    return slept


# ---------------------------------------------------------------------------
# URLs
# ---------------------------------------------------------------------------


def test_the_act_page_is_the_portals_permalink_for_a_urn():
    assert act_page_url(TUIR) == f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}"


def test_the_act_page_is_the_eli_address_for_a_gazette_date_and_codice():
    assert act_page_url("2024/12/31/24G00229") == "https://www.normattiva.it/eli/id/2024/12/31/24G00229/CONSOLIDATED"


def test_an_article_bundle_is_archived_under_the_api_call_it_stands_for():
    url = article_url(f"{TUIR}~art11")
    assert url == f"{ARTICLE_ENDPOINT}?urn={TUIR}~art11"
    assert url.startswith("https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1/atto/dettaglio-atto-urn?")


def test_the_search_body_finds_an_act_by_type_number_and_year():
    body = search_body("DECRETO LEGISLATIVO", 230, 2021)
    assert (body["denominazioneAtto"], body["numeroProvvedimento"], body["annoProvvedimento"]) == (
        "DECRETO LEGISLATIVO",
        230,
        2021,
    )
    assert body["paginazione"]["paginaCorrente"] == 1


# ---------------------------------------------------------------------------
# The walk along an article's versions
# ---------------------------------------------------------------------------


def test_the_walk_asks_for_the_day_after_each_versions_last_day():
    api = _Api(
        {
            "2022-01-01": _ok(_atto("20220101", "20241231")),
            "2025-01-01": _ok(_atto("20250101", "20251231")),
            "2026-01-01": _ok(_atto("20260101", "99999999")),
        }
    )
    responses = walk_versions(f"{TUIR}~art11", api)
    assert api.asked == [
        f"{TUIR}~art11!vig=2022-01-01",
        f"{TUIR}~art11!vig=2025-01-01",
        f"{TUIR}~art11!vig=2026-01-01",
    ]
    assert [(item["urn"], item["status"]) for item in responses] == [(urn, 200) for urn in api.asked]
    assert responses[0]["body"]["data"]["atto"]["articoloDataFineVigenza"] == "20241231"


def test_the_walk_passes_through_the_days_before_an_article_existed():
    # «Art. 16 ter NON ANCORA ESISTENTE O VIGENTE»: start 0, last day = the eve of the first version.
    api = _Api({"2022-01-01": _ok(_atto("0", "20241231")), "2025-01-01": _ok(_atto("20250101", "99999999"))})
    responses = walk_versions(f"{TUIR}~art16ter", api)
    assert [item["urn"].rsplit("=", 1)[1] for item in responses] == ["2022-01-01", "2025-01-01"]


def test_the_walk_stops_at_an_article_the_api_does_not_know():
    api = _Api({"2022-01-01": (404, b'{"message":"","code":null}')})
    (only,) = walk_versions(f"{TUIR}~art999", api)
    assert (only["status"], only["body"]) == (404, {"message": "", "code": None})


def test_the_walk_follows_the_act_itself_when_a_urn_names_two_documents():
    republication = _atto("0", "99999999", gazette=(2025, 1, 20))
    api = _Api(
        {
            "2022-01-01": _ok(lista=[republication, _atto("0", "20241231", gazette=(2024, 12, 31))]),
            "2025-01-01": _ok(lista=[republication, _atto("20250101", "99999999", gazette=(2024, 12, 31))]),
        }
    )
    # Following the republication (first in the list, open-ended) would stop after one question.
    responses = walk_versions(f"{BUDGET_2025}~art1", api, data_gu="2024-12-31")
    assert len(responses) == 2
    assert len(api.asked) == 2
    # The republication's 200 kB of notes are not archived thirty times over: only its name is.
    kept = responses[1]["body"]["data"]
    assert [(item["annoGU"], item["articoloDataInizioVigenza"]) for item in kept["lista"]] == [(2024, "20250101")]
    assert kept["documenti_omessi"] == ["Approvazione del testo unico delle imposte sui redditi."]


def test_the_walk_cannot_loop_on_an_answer_that_does_not_advance():
    api = _Api({"2022-01-01": _ok(_atto("20200101", "20211231"))})
    assert len(walk_versions(f"{TUIR}~art11", api)) == 1


def test_a_chain_longer_than_the_cap_fails_instead_of_ending_on_a_superseded_version(monkeypatch):
    monkeypatch.setattr(fetcher, "MAX_VERSIONS", 2)
    api = _Api(
        {
            "2022-01-01": _ok(_atto("20220101", "20221231")),
            "2023-01-01": _ok(_atto("20230101", "20231231")),
            "2024-01-01": _ok(_atto("20240101", "99999999")),
        }
    )
    with pytest.raises(RuntimeError, match="did not reach the end"):
        walk_versions(f"{TUIR}~art11", api)


def test_the_walk_can_start_later_than_the_window():
    api = _Api({"2025-07-01": _ok(_atto("20250101", "99999999"))})
    walk_versions(f"{TUIR}~art11", api, start=date(2025, 7, 1))
    assert api.asked == [f"{TUIR}~art11!vig=2025-07-01"]


# ---------------------------------------------------------------------------
# Fetch: one snapshot per article, one per act page
# ---------------------------------------------------------------------------


def test_fetch_article_archives_the_whole_chain_as_one_bundle_the_parser_reads():
    api = _Api(
        {
            "2022-01-01": _ok(_atto("20220101", "20241231", "fino a 15.000 euro, 23 per cento")),
            "2025-01-01": _ok(_atto("20250101", "99999999", "fino a 28.000 euro, 23 per cento")),
        }
    )
    archive = _Archive()
    ref = _ref(f"{TUIR}~art11", ordinal=13, data_gu="1986-12-31")
    snapshot = fetch_article(ref, archive, post=api)

    assert archive.gets == []  # the URN is already the API's: no page needed
    ((archived_ref, url, content, content_type),) = archive.archived
    assert archived_ref is ref
    assert url == article_url(f"{TUIR}~art11")
    assert content_type == "application/json"
    bundle = json.loads(content)
    assert (bundle["urn"], bundle["window_start"], bundle["endpoint"]) == (
        f"{TUIR}~art11",
        "2022-01-01",
        ARTICLE_ENDPOINT,
    )
    assert [item["urn"] for item in bundle["responses"]] == api.asked

    # Archive-first: the parser needs nothing but these bytes and the ref.
    doc = parse_normattiva(snapshot.raw_content, ref, snapshot)
    (unit,) = doc.instruments[0].units
    assert [(v.valid_from, v.valid_to) for v in unit.versions] == [
        (date(2022, 1, 1), date(2025, 1, 1)),
        (date(2025, 1, 1), None),
    ]
    assert "fino a 28.000 euro, 23 per cento" in unit.versions[1].texts[0].content
    assert unit.versions[0].fetch_snapshot_id == snapshot.id


def test_fetch_dispatches_on_the_shape_of_the_id():
    api = _Api({"2022-01-01": _ok(_atto("20220101", "99999999"))})
    archive = _Archive()
    fetch_normattiva(
        _ref(f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}~art11!vig=2025-07-01", "instrument"), archive, post=api
    )
    assert archive.archived[0][1] == article_url(f"{TUIR}~art11")
    # An id naming no article is the act: its page, by GET.
    page = fetch_normattiva(_ref("2024/12/31/24G00229", "instrument"), archive)
    assert archive.gets == ["https://www.normattiva.it/eli/id/2024/12/31/24G00229/CONSOLIDATED"]
    assert page.raw_content == ACT_PAGE


def test_a_urn_in_the_portals_spelling_is_translated_through_the_act_page():
    # urn:nir:presidente.repubblica:decreto:… is how the portal links the code; the API answers it with code 1003.
    api = _Api({"2022-01-01": _ok(_atto("20220101", "99999999"))})
    archive = _Archive()
    fetch_article(_ref("urn:nir:presidente.repubblica:decreto:1986-12-22;917~art11"), archive, post=api)
    assert archive.gets == [
        "https://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.repubblica:decreto:1986-12-22;917"
    ]
    assert api.asked == [f"{TUIR}~art11!vig=2022-01-01"]
    assert json.loads(archive.archived[0][2])["urn"] == f"{TUIR}~art11"


def test_a_urn_the_api_refuses_is_an_error_when_asked_for_by_hand():
    refusal = (400, json.dumps({"message": "urn assente o non valido", "code": "1003"}).encode())
    with pytest.raises(ValueError, match=r"refused the URN.*urn assente o non valido"):
        fetch_article(_ref(f"{TUIR}~art11"), _Archive(), post=_Api({"2022-01-01": refusal}))


def test_a_refused_article_of_a_listed_act_does_not_fail_the_whole_act():
    refusal = (400, json.dumps({"message": "urn assente o non valido", "code": "1003"}).encode())
    archive = _Archive()
    ref = _ref(f"{TUIR}~art11", ordinal=13)  # listed by the act's tree
    snapshot = fetch_article(ref, archive, post=_Api({"2022-01-01": refusal}))
    doc = parse_normattiva(snapshot.raw_content, ref, snapshot)
    assert doc.instruments == []
    assert doc.metadata["not_found"] is True


def test_fetch_act_page_retries_transient_errors_and_fails_loudly():
    archive = _Archive(statuses=(503, 200))
    snapshot = fetch_act_page(_ref(TUIR, "instrument"), archive)
    assert snapshot.http_status == 200
    assert len(archive.gets) == 2

    down = _Archive(statuses=(500,))
    with pytest.raises(RuntimeError, match="HTTP 500 after retries"):
        fetch_act_page(_ref(TUIR, "instrument"), down)
    assert len(down.gets) == 4


# ---------------------------------------------------------------------------
# The POST itself: politeness and back-off
# ---------------------------------------------------------------------------


class _Response:
    def __init__(self, status_code: int, content: bytes = b"{}") -> None:
        self.status_code = status_code
        self.content = content


class _Client:
    """httpx.Client stand-in: plays a script of answers (a status, or an exception to raise)."""

    def __init__(self, script: list) -> None:
        self.script = list(script)
        self.calls: list[tuple[str, dict]] = []

    def post(self, url: str, json: dict) -> _Response:
        self.calls.append((url, json))
        step = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(step, Exception):
            raise step
        return _Response(step, b'{"data": null}')


def test_the_api_call_is_a_post_of_the_urn_as_json(monkeypatch):
    client = _Client([200])
    monkeypatch.setattr(fetcher, "_http", lambda: client)
    status, content = fetcher._post_article(f"{TUIR}~art11!vig=2025-07-01")
    assert (status, content) == (200, b'{"data": null}')
    assert client.calls == [(ARTICLE_ENDPOINT, {"urn": f"{TUIR}~art11!vig=2025-07-01"})]


def test_the_api_call_backs_off_while_the_api_says_later(monkeypatch, _no_waiting):
    # «Errore generico della chiamata, riprovare più tardi» comes as HTTP 500; a reset connection as an exception.
    client = _Client([500, httpx.ConnectError("Connection reset by peer"), 200])
    monkeypatch.setattr(fetcher, "_http", lambda: client)
    status, _ = fetcher._post_article(f"{TUIR}~art11!vig=2022-01-01")
    assert status == 200
    assert len(client.calls) == 3
    assert [pause for pause in _no_waiting if pause in fetcher.BACKOFF] == [2, 5]


def test_the_api_call_gives_up_with_the_urn_in_the_error(monkeypatch):
    client = _Client([500])
    monkeypatch.setattr(fetcher, "_http", lambda: client)
    with pytest.raises(RuntimeError, match=r"HTTP 500 after retries: .*~art11!vig=2022-01-01"):
        fetcher._post_article(f"{TUIR}~art11!vig=2022-01-01")
    assert len(client.calls) == len(fetcher.BACKOFF) + 1


def test_a_missing_article_is_an_answer_not_a_reason_to_retry(monkeypatch):
    client = _Client([404])
    monkeypatch.setattr(fetcher, "_http", lambda: client)
    assert fetcher._post_article(f"{TUIR}~art999!vig=2022-01-01")[0] == 404
    assert len(client.calls) == 1


def test_requests_keep_their_distance(monkeypatch):
    clock = {"now": 100.0}
    pauses: list[float] = []

    def sleep(seconds: float) -> None:
        pauses.append(seconds)
        clock["now"] += seconds

    monkeypatch.setattr(fetcher.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(fetcher.time, "sleep", sleep)
    fetcher._wait()  # the first request leaves at once
    fetcher._wait()  # the second one MIN_INTERVAL later
    clock["now"] += 5.0
    fetcher._wait()  # after a long parse, no extra pause
    assert pauses == [pytest.approx(fetcher.MIN_INTERVAL)]
    assert fetcher.MIN_INTERVAL >= 0.5  # at most two requests a second


def test_the_client_identifies_itself_as_the_ingester(monkeypatch):
    monkeypatch.setattr(fetcher, "_client", None)
    client = fetcher._http()
    try:
        assert client.headers["User-Agent"] == USER_AGENT
        assert fetcher._http() is client  # one client, one connection, for the whole run
    finally:
        client.close()
        monkeypatch.setattr(fetcher, "_client", None)
