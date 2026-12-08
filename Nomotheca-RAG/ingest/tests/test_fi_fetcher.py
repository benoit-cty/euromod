"""URL-building, fallback, paging and politeness tests for the Finlex fetcher."""

from __future__ import annotations

import gzip
import json
from uuid import uuid4

import pytest
from nomotheca_ingest.core.ir import Snapshot, SourceRef
from nomotheca_ingest.countries.fi import fetcher
from nomotheca_ingest.countries.fi.fetcher import (
    JSON_HEADERS,
    MIN_INTERVAL,
    XML_HEADERS,
    act_url,
    fetch_finlex,
    split_id,
    url_for_ref,
    version_list_url,
)

API = "https://opendata.finlex.fi/finlex/avoindata/v1"
ACT = f"{API}/akn/fi/act/statute-consolidated/1992/1535"


def _ref(source_id: str, source_type: str = "instrument") -> SourceRef:
    return SourceRef(jurisdiction="FI", source_code="FI-FINLEX", source_id=source_id, source_type=source_type)


def _page(*versions: str, gz: bool = False) -> bytes:
    """One page of the version list, as the API serves it (optionally still gzip-compressed)."""
    body = json.dumps([{"akn_uri": f"{ACT}/{version}", "status": "MODIFIED"} for version in versions]).encode()
    return gzip.compress(body) if gz else body


class _Client:
    """SnapshotClient stand-in answering from a script of (status, body) per URL."""

    def __init__(self, answers: dict[str, list[tuple[int, bytes]]] | None = None) -> None:
        self.answers = answers or {}
        self.calls: list[tuple[str, dict[str, str] | None]] = []
        self.archived: list[tuple[str, bytes, str]] = []

    def get(self, ref: SourceRef, url: str, headers: dict[str, str] | None = None) -> Snapshot:
        self.calls.append((url, headers))
        scripted = self.answers.get(url)
        status, body = scripted.pop(0) if scripted else (200, b"<akomaNtoso/>")
        return self._snapshot(ref, url, status, body)

    def archive(self, ref: SourceRef, url: str, content: bytes, content_type: str) -> Snapshot:
        self.archived.append((url, content, content_type))
        return self._snapshot(ref, url, 200, content)

    def _snapshot(self, ref: SourceRef, url: str, status: int, body: bytes) -> Snapshot:
        return Snapshot(
            id=uuid4(),
            source_code=ref.source_code,
            url=url,
            http_status=status,
            content_type="application/xml",
            content_hash="0" * 64,
            raw_content=body,
        )


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    """Tests neither sleep nor inherit the previous test's last request time."""
    monkeypatch.setattr(fetcher, "_last_request", 0.0)
    monkeypatch.setattr(fetcher.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr("nomotheca_ingest.core.snapshots.time.sleep", lambda _seconds: None)


# ---------------------------------------------------------------------------
# URLs
# ---------------------------------------------------------------------------


def test_act_url_names_collection_act_and_language_version():
    assert act_url("statute-consolidated", "1992", "1535", "fin@20240702") == f"{ACT}/fin@20240702"
    assert act_url("statute", "2024", "702", "fin@") == f"{API}/akn/fi/act/statute/2024/702/fin@"


def test_version_list_url_asks_for_one_act_ten_rows_at_a_time():
    url = version_list_url("1992", "1535")
    assert url == (
        f"{API}/akn/fi/act/statute-consolidated/list"
        "?format=json&startYear=1992&endYear=1992&documentNumber=1535&limit=10"
    )
    # The next page is asked for by the last row seen, as an AKN path.
    following = version_list_url("1992", "1535", "/akn/fi/act/statute-consolidated/1992/1535/fin@20161532")
    assert following.endswith("&lastSeen=/akn/fi/act/statute-consolidated/1992/1535/fin@20161532")


def test_url_for_ref_dispatches_on_source_id_shape():
    # The bare id is the act: its newest consolidated text.
    assert url_for_ref(_ref("1992/1535")) == f"{ACT}/fin@latest"
    assert url_for_ref(_ref("1992/1535/fin@20240702", "consolidation")) == f"{ACT}/fin@20240702"
    # An act amended only later keeps its first text under fin@ with no number.
    assert url_for_ref(_ref("2023/1296/fin@", "consolidation")).endswith("/statute-consolidated/2023/1296/fin@")
    assert url_for_ref(_ref("1992/1535/versions", "version_index")) == version_list_url("1992", "1535")
    # «alkup»: the act as enacted, asked for by name.
    assert url_for_ref(_ref("2021/1016/alkup")) == f"{API}/akn/fi/act/statute/2021/1016/fin@"


@pytest.mark.parametrize("source_id", ["1535/1992", "TVL", "1992-1535", "1992/1535/extra", "1889/39-001"])
def test_an_id_that_is_not_year_slash_number_is_refused_with_the_form_to_use(source_id):
    # «1535/1992» is how a Finn cites the act; every Finlex URL has the year first.
    with pytest.raises(ValueError, match="<year>/<number>"):
        split_id(source_id)
    with pytest.raises(ValueError, match="Not a Finlex statute id"):
        fetch_finlex(_ref(source_id), _Client())


# ---------------------------------------------------------------------------
# One text
# ---------------------------------------------------------------------------


def test_fetch_asks_for_xml_and_returns_the_consolidated_text():
    client = _Client()
    snapshot = fetch_finlex(_ref("1992/1535"), client)
    assert snapshot.http_status == 200
    assert client.calls == [(f"{ACT}/fin@latest", XML_HEADERS)]


def test_an_act_with_no_consolidated_text_is_fetched_as_enacted():
    # Finlex consolidates the acts it maintains, not an amending statute: 404.
    consolidated = f"{API}/akn/fi/act/statute-consolidated/2024/702/fin@latest"
    client = _Client({consolidated: [(404, b"")]})
    snapshot = fetch_finlex(_ref("2024/702"), client)
    assert snapshot.http_status == 200
    assert [url for url, _ in client.calls] == [consolidated, f"{API}/akn/fi/act/statute/2024/702/fin@"]


def test_the_act_as_enacted_can_be_asked_for_by_name():
    client = _Client()
    fetch_finlex(_ref("2021/1016/alkup"), client)
    assert client.calls == [(f"{API}/akn/fi/act/statute/2021/1016/fin@", XML_HEADERS)]
    # Asked for by name, a missing text is an error: there is nothing left to fall back on.
    missing = _Client({f"{API}/akn/fi/act/statute/2021/1016/fin@": [(404, b"")]})
    with pytest.raises(RuntimeError, match="HTTP 404"):
        fetch_finlex(_ref("2021/1016/alkup"), missing)
    assert len(missing.calls) == 1


def test_a_missing_version_is_an_error_not_a_fallback():
    url = f"{ACT}/fin@20249999"
    client = _Client({url: [(404, b"")]})
    with pytest.raises(RuntimeError, match="HTTP 404"):
        fetch_finlex(_ref("1992/1535/fin@20249999", "consolidation"), client)
    assert [called for called, _ in client.calls] == [url]


def test_an_unknown_statute_fails_after_both_collections():
    client = _Client(
        {
            f"{API}/akn/fi/act/statute-consolidated/2024/9999/fin@latest": [(404, b"")],
            f"{API}/akn/fi/act/statute/2024/9999/fin@": [(404, b"")],
        }
    )
    with pytest.raises(RuntimeError, match="statute/2024/9999/fin@"):
        fetch_finlex(_ref("2024/9999"), client)


def test_fetch_backs_off_when_throttled():
    # The API answers 429 when it restricts calls; the shared retry loop waits and asks again.
    client = _Client({f"{ACT}/fin@latest": [(429, b""), (503, b""), (200, b"<akomaNtoso/>")]})
    snapshot = fetch_finlex(_ref("1992/1535"), client)
    assert snapshot.http_status == 200
    assert len(client.calls) == 3

    exhausted = _Client({f"{ACT}/fin@latest": [(429, b"")] * 9})
    with pytest.raises(RuntimeError, match="HTTP 429"):
        fetch_finlex(_ref("1992/1535"), exhausted)
    assert len(exhausted.calls) == 5


def test_requests_are_spaced(monkeypatch):
    clock = [100.0]
    waits: list[float] = []

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(fetcher.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(fetcher.time, "sleep", sleep)
    client = _Client()
    fetch_finlex(_ref("1992/1535"), client)
    fetch_finlex(_ref("1992/1535/fin@20240702", "consolidation"), client)
    clock[0] += 5.0  # a slow parse in between: no extra wait is owed
    fetch_finlex(_ref("2024/701"), client)
    # Never more than two requests a second.
    assert waits == [pytest.approx(MIN_INTERVAL)]
    assert MIN_INTERVAL >= 0.5


# ---------------------------------------------------------------------------
# The version list
# ---------------------------------------------------------------------------


def test_version_list_pages_are_merged_into_one_archived_document():
    first = [f"fin@2015{n:04d}" for n in range(1, 11)]
    second = ["fin@20160530", "fin@20240702", "fin@20260873", "swe@20150299", "swe@20150654"]
    after_first = version_list_url("1992", "1535", "/akn/fi/act/statute-consolidated/1992/1535/fin@20150010")
    client = _Client(
        {
            version_list_url("1992", "1535"): [(200, _page(*first))],
            # The gateway may hand a page over still gzip-compressed.
            after_first: [(200, _page(*second, gz=True))],
        }
    )
    snapshot = fetch_finlex(_ref("1992/1535/versions", "version_index"), client)

    # Rows come ordered by URI, Finnish before Swedish: the page that reaches
    # the Swedish versions is the last one read.
    assert [url for url, _ in client.calls] == [version_list_url("1992", "1535"), after_first]
    assert all(headers == JSON_HEADERS for _, headers in client.calls)
    # Every page was archived as fetched (by get); the parser reads the merge.
    ((url, content, content_type),) = client.archived
    assert url == version_list_url("1992", "1535")
    assert content_type == "application/json"
    merged = json.loads(content)
    assert merged["act"] == "1992/1535"
    assert [row["akn_uri"].rsplit("/", 1)[1] for row in merged["versions"]] == first + second
    assert snapshot.raw_content == content


def test_a_short_first_page_is_the_whole_list():
    client = _Client({version_list_url("2001", "456"): [(200, _page("fin@20101223", "fin@20181316", "swe@20181316"))]})
    fetch_finlex(_ref("2001/456/versions", "version_index"), client)
    assert len(client.calls) == 1
    assert len(json.loads(client.archived[0][1])["versions"]) == 3


def test_a_failing_list_page_fails_the_fetch():
    client = _Client({version_list_url("1992", "1535"): [(500, b"")] * 9})
    with pytest.raises(RuntimeError, match="version list failed with HTTP 500"):
        fetch_finlex(_ref("1992/1535/versions", "version_index"), client)
    assert client.archived == []
