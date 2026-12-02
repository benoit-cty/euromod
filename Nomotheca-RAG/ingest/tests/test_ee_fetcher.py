"""URL-building, politeness and refusal tests for the Estonian Riigi Teataja fetcher.

No network: the snapshot client is a stand-in and robots.txt is a fixture (a
trimmed copy of the file served on 2026-11-27).
"""

from datetime import date
from uuid import uuid4

import pytest
from nomotheca_ingest.core.ir import Snapshot, SourceRef
from nomotheca_ingest.countries.ee import fetcher
from nomotheca_ingest.countries.ee.fetcher import (
    RobotsRules,
    fetch_rt,
    group_of,
    index_id,
    is_index,
    is_pointer,
    is_version,
    national_id,
    page_of,
    search_url,
    url_for_ref,
    xml_url,
)

XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<oigusakt xmlns="tyviseadus_1_10.02.2010"><metaandmed/></oigusakt>'
SEARCH = b'{"staatus": "OK", "paring": "/otsi", "metaandmed": {"kokku": 0, "leht": 1, "limiit": 500}, "aktid": []}'
# What every unknown path answers, with status 200 (61 752 bytes of it).
SHELL = b"<!doctype html>\n<html data-beasties-container>\n  <head><title>Riigi Teataja</title></head></html>"

ROBOTS = """User-agent: *
Disallow: */kohtulahendid/*
Disallow: */kohtuteave/*
Disallow: */kronoloogia/1998/3*
Disallow: */akt/13310465/*
Disallow: */akt/79397/*
"""


def _ref(source_id: str, source_type: str = "instrument", **metadata) -> SourceRef:
    return SourceRef(
        jurisdiction="EE", source_code="EE-RT", source_id=source_id, source_type=source_type, metadata=metadata
    )


class _Client:
    """SnapshotClient stand-in answering a scripted sequence of (status, type, body)."""

    def __init__(self, *answers: tuple[int, str, bytes]) -> None:
        self.answers = list(answers)
        self.urls: list[str] = []

    def get(self, ref: SourceRef, url: str) -> Snapshot:
        self.urls.append(url)
        status, content_type, body = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        return Snapshot(
            id=uuid4(),
            source_code=ref.source_code,
            url=url,
            http_status=status,
            content_type=content_type,
            content_hash="0" * 64,
            raw_content=body,
        )


_XML_OK = (200, "application/octet-stream;charset=UTF-8", XML)
_JSON_OK = (200, "application/json;charset=UTF-8", SEARCH)


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    """No robots.txt request, no waiting between requests."""
    monkeypatch.setattr(fetcher, "_robots", RobotsRules(ROBOTS))
    monkeypatch.setattr(fetcher.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr("nomotheca_ingest.core.snapshots.time.sleep", lambda _seconds: None)


# ---------------------------------------------------------------------------
# Source ids
# ---------------------------------------------------------------------------


def test_source_ids_tell_a_text_a_version_list_and_a_version_apart():
    assert is_pointer("109072026066")
    assert is_pointer("13246182")  # a text migrated from before November 2010
    assert not is_pointer("tt-161969")
    assert is_index("tt-161969")
    assert is_index("tt-161969/leht-2")
    assert not is_index("tt-161969/109072026066")
    assert is_version("tt-161969/109072026066")
    assert not is_version("161969/109072026066")
    assert not is_pointer("TuMS")


def test_a_group_is_prefixed_because_its_number_is_also_some_texts_number():
    # /akt/161969 is a municipal regulation; group 161969 is the income tax act.
    assert national_id(161969) == "tt-161969"
    assert group_of("tt-161969/109072026066") == 161969
    assert index_id(161969) == "tt-161969"
    assert index_id(161969, 3) == "tt-161969/leht-3"
    assert page_of("tt-161969") == 1
    assert page_of("tt-161969/leht-3") == 3
    with pytest.raises(ValueError, match="Not an Estonian act group id"):
        group_of("161969")


# ---------------------------------------------------------------------------
# URLs
# ---------------------------------------------------------------------------


def test_xml_url_is_the_address_documented_since_june_2026():
    assert xml_url("109072026066") == "https://www.riigiteataja.ee/public-api/api/v1/akt/109072026066/xml"


def test_search_by_abbreviation_lists_the_whole_history_in_one_answer():
    url = search_url({"lyhend": "TuMS", "pealkiri": "Tulumaksuseadus", "dokument": "seadus"})
    assert url == "https://www.riigiteataja.ee/api/oigusakt_otsing/1/otsi?leht=1&limiit=500&lyhend=TuMS"
    # No date filter: every version comes back with its own validity.
    assert "kehtiv" not in url


def test_search_by_title_narrows_by_kind_and_issuer_and_encodes_estonian_letters():
    url = search_url(
        {"pealkiri": "Töötasu alammäära kehtestamine", "dokument": "määrus", "valjaandja": "Vabariigi Valitsus"},
        page=2,
    )
    assert url == (
        "https://www.riigiteataja.ee/api/oigusakt_otsing/1/otsi?leht=2&limiit=500"
        "&dokument=m%C3%A4%C3%A4rus&valjaandja=Vabariigi%20Valitsus"
        "&pealkiri=T%C3%B6%C3%B6tasu%20alamm%C3%A4%C3%A4ra%20kehtestamine"
    )


def test_search_needs_an_abbreviation_or_a_title():
    with pytest.raises(ValueError, match="abbreviation"):
        search_url({"dokument": "seadus"})


def test_url_for_ref_dispatches_on_source_id_shape():
    assert url_for_ref(_ref("109072026066")).endswith("/akt/109072026066/xml")
    # A version is the same XML address as the text it is.
    assert url_for_ref(_ref("tt-161969/120122024005", "consolidation")).endswith("/akt/120122024005/xml")
    index = url_for_ref(_ref("tt-161969", "version_index", lyhend="TuMS"))
    assert index.endswith("otsi?leht=1&limiit=500&lyhend=TuMS")
    page = url_for_ref(_ref("tt-1060164/leht-2", "version_index", pealkiri="Töötasu alammäära kehtestamine"))
    assert "leht=2" in page
    with pytest.raises(ValueError, match="Not an Estonian source id"):
        url_for_ref(_ref("TuMS"))


def test_a_hand_typed_group_is_answered_for_the_known_acts_only():
    # A group number cannot be searched; the curated abbreviation can.
    assert url_for_ref(_ref("tt-161969")).endswith("&lyhend=TuMS")
    assert url_for_ref(_ref("tt-1056097")).endswith("&lyhend=T%C3%B6MS")
    with pytest.raises(ValueError, match=r"riigiteataja\.ee/akt/<id>"):
        url_for_ref(_ref("tt-999999"))


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------


def test_fetch_returns_the_archived_xml():
    client = _Client(_XML_OK)
    snapshot = fetch_rt(_ref("109072026066"), client)
    assert snapshot.http_status == 200
    assert client.urls == ["https://www.riigiteataja.ee/public-api/api/v1/akt/109072026066/xml"]


def test_fetch_refuses_the_application_shell_whatever_its_status():
    # The retired /akt/<id>.xml address answers 200 text/html: the status proves nothing.
    client = _Client((200, "text/html", SHELL))
    with pytest.raises(RuntimeError, match="did not answer an act's XML"):
        fetch_rt(_ref("109072026066"), client)
    with pytest.raises(RuntimeError, match="did not answer JSON"):
        fetch_rt(_ref("tt-161969", "version_index", lyhend="TuMS"), _Client((200, "text/html", SHELL)))


def test_fetch_retries_then_names_an_id_that_does_not_exist():
    # An unknown id answers 500, like a passing failure: three attempts, then a clear error.
    error = (500, "application/json;charset=UTF-8", b'{"code": 500, "error": "Internal Server Error"}')
    client = _Client(error)
    with pytest.raises(RuntimeError, match=r"HTTP 500 after retries.*does not exist"):
        fetch_rt(_ref("199999999999"), client)
    assert len(client.urls) == 3

    flaky = _Client(error, _XML_OK)
    assert fetch_rt(_ref("109072026066"), flaky).http_status == 200
    assert len(flaky.urls) == 2


def test_a_version_list_is_stamped_with_the_day_it_is_fetched():
    # The parser may not read a clock: which version is in force "today" and
    # which are only planned comes from this stamp, archived with the snapshot.
    ref = _ref("tt-161969", "version_index", lyhend="TuMS")
    fetch_rt(ref, _Client(_JSON_OK), today=date(2026, 11, 27))
    assert ref.metadata["horizon"] == "2026-11-27"

    # A further page keeps the day the first one was fetched.
    page = _ref("tt-161969/leht-2", "version_index", lyhend="TuMS", horizon="2026-11-27")
    fetch_rt(page, _Client(_JSON_OK), today=date(2026, 11, 28))
    assert page.metadata["horizon"] == "2026-11-27"

    text = _ref("109072026066")
    fetch_rt(text, _Client(_XML_OK), today=date(2026, 11, 27))
    assert "horizon" not in text.metadata


def test_requests_are_spaced(monkeypatch):
    clock = iter([100.0, 100.1, 100.2, 100.3])
    waits: list[float] = []
    monkeypatch.setattr(fetcher, "_last_request", 0.0)
    monkeypatch.setattr(fetcher.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(fetcher.time, "sleep", waits.append)
    client = _Client(_XML_OK)
    fetch_rt(_ref("109072026066"), client)
    fetch_rt(_ref("120122024005"), client)
    # The second request came 0.1 s after the first: it waits out the rest of the interval.
    assert waits == [pytest.approx(fetcher.MIN_INTERVAL - 0.1)]
    assert fetcher.MIN_INTERVAL >= 0.5  # at most two requests a second


# ---------------------------------------------------------------------------
# robots.txt
# ---------------------------------------------------------------------------


def test_robots_rules_disallow_the_listed_acts_and_nothing_this_adapter_reads():
    rules = RobotsRules(ROBOTS)
    assert rules.act_ids == {"13310465", "79397"}
    assert not rules.allows(xml_url("13310465"))
    assert rules.allows(xml_url("109072026066"))
    assert rules.allows(search_url({"lyhend": "TuMS"}))
    assert not rules.allows("https://www.riigiteataja.ee/kohtulahendid/koik_menetlused.html")
    assert not rules.allows("https://www.riigiteataja.ee/kronoloogia/1998/3")
    # No file, no rule.
    assert RobotsRules().allows(xml_url("13310465"))


def test_rules_for_another_agent_do_not_apply():
    rules = RobotsRules("User-agent: SomeBot\nDisallow: /\n\nUser-agent: *\nDisallow: */akt/79397/*\n")
    assert rules.allows(xml_url("109072026066"))
    assert not rules.allows(xml_url("79397"))


def test_a_disallowed_act_is_refused_before_any_request():
    client = _Client(_XML_OK)
    with pytest.raises(RuntimeError, match=r"robots\.txt disallows"):
        fetch_rt(_ref("13310465"), client)
    with pytest.raises(RuntimeError, match=r"robots\.txt disallows"):
        fetch_rt(_ref("tt-129885/79397", "consolidation"), client)
    assert client.urls == []


class _Response:
    def __init__(self, status_code: int, content_type: str, text: str = "") -> None:
        self.status_code = status_code
        self.headers = {"content-type": content_type}
        self.text = text


def test_robots_txt_is_read_once_and_a_failure_stops_the_fetch(monkeypatch):
    calls: list[str] = []

    def answer(response):
        def get(url, **_kwargs):
            calls.append(url)
            return response

        return get

    monkeypatch.setattr(fetcher, "_robots", None)
    monkeypatch.setattr(fetcher.httpx, "get", answer(_Response(200, "text/plain", ROBOTS)))
    assert fetcher.robots_rules().act_ids == {"13310465", "79397"}
    assert fetcher.robots_rules() is fetcher.robots_rules()
    assert calls == ["https://www.riigiteataja.ee/robots.txt"]

    # The shell instead of a file means the file is gone: no rule.
    monkeypatch.setattr(fetcher, "_robots", None)
    monkeypatch.setattr(fetcher.httpx, "get", answer(_Response(200, "text/html", "<!doctype html>")))
    assert fetcher.robots_rules().allows(xml_url("13310465"))

    # A rule that cannot be read cannot be honoured.
    monkeypatch.setattr(fetcher, "_robots", None)
    monkeypatch.setattr(fetcher.httpx, "get", answer(_Response(503, "text/html")))
    with pytest.raises(RuntimeError, match="nothing is fetched without it"):
        fetch_rt(_ref("109072026066"), _Client(_XML_OK))
