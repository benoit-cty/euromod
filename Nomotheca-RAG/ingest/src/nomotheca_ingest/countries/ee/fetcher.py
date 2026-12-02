"""Fetch utilities for Riigi Teataja, Estonia's official gazette.

www.riigiteataja.ee is an Angular application: every unknown path answers
200 with the same HTML shell, so a status code proves nothing here and each
response is checked for what it should be (XML, JSON). Two documented,
keyless open-data routes (FAQ item 9 «Avaandmed») serve everything this
adapter reads. See ``Nomotheca-RAG/Estonia_sources_analysis.md``.

Source ids used by this adapter:

- ``109072026066``            -> one published text by its ``globaalID``, the number
  in a ``riigiteataja.ee/akt/<id>`` URL. Any version of an act will do: it
  only points at the act (its group of consolidated texts). An act that has
  no group -- an amending act as published -- is read as it stands.
- ``tt-161969``               -> the act's version list: the documented search,
  filtered on the group (``terviktekstID``). ``tt-161969/leht-2`` is its
  second page. Also the ``instruments.national_id``.
- ``tt-161969/109072026066``  -> one dated consolidated version (a redaktsioon).

A group id and a ``globaalID`` are different number spaces that collide
(``/akt/161969`` is a municipal regulation, group 161969 is the income tax
act), hence the ``tt-`` prefix (terviktekst).
"""

from __future__ import annotations

import re
import time
import urllib.parse
from datetime import date
from typing import TYPE_CHECKING

import httpx

from nomotheca_ingest.core.snapshots import USER_AGENT, get_with_retries
from nomotheca_ingest.countries.ee.acts import KNOWN_ACTS

if TYPE_CHECKING:
    from nomotheca_ingest.core.ir import Snapshot, SourceRef
    from nomotheca_ingest.core.snapshots import SnapshotClient

SOURCE_CODE = "EE-RT"
PORTAL = "https://www.riigiteataja.ee"
#: Documented since 1 June 2026; the older ``/akt/<id>.xml`` printed in search
#: results now answers with the HTML shell.
XML_BASE = f"{PORTAL}/public-api/api/v1/akt"
SEARCH_URL = f"{PORTAL}/api/oigusakt_otsing/1/otsi"
ROBOTS_URL = f"{PORTAL}/robots.txt"

#: Rows per search page (the documented maximum used in the FAQ's examples).
PAGE_SIZE = 500
#: A title search is fuzzy («alammäära» also finds «alammäärade»), so a common
#: title can run to several pages; past this many the search is given up.
MAX_PAGES = 10

GROUP_PREFIX = "tt-"
PAGE_MARK = "leht-"

_GLOBAAL_ID = re.compile(r"\d{4,12}")
_GROUP_ID = re.compile(rf"{GROUP_PREFIX}(\d+)")

#: Seconds between two requests to the portal: under two a second.
MIN_INTERVAL = 0.6
_last_request = 0.0


# ---------------------------------------------------------------------------
# Source ids
# ---------------------------------------------------------------------------


def national_id(group: int | str) -> str:
    """The id of an act: its group of consolidated texts, prefixed."""
    return f"{GROUP_PREFIX}{group}"


def is_pointer(source_id: str) -> bool:
    """A bare ``globaalID``: one published text, whichever act it belongs to."""
    return _GLOBAAL_ID.fullmatch(source_id) is not None


def is_index(source_id: str) -> bool:
    """An act's version list (``tt-161969``), or a further page of it."""
    head, _, tail = source_id.partition("/")
    return _GROUP_ID.fullmatch(head) is not None and (not tail or tail.startswith(PAGE_MARK))


def is_version(source_id: str) -> bool:
    """One dated consolidated version (``tt-161969/109072026066``)."""
    head, _, tail = source_id.partition("/")
    return _GROUP_ID.fullmatch(head) is not None and is_pointer(tail)


def group_of(source_id: str) -> int:
    """The group number of an index or version id."""
    match = _GROUP_ID.match(source_id)
    if match is None:
        msg = f"Not an Estonian act group id: {source_id!r}"
        raise ValueError(msg)
    return int(match.group(1))


def page_of(source_id: str) -> int:
    """The search page an index id names (1 when it names none)."""
    tail = source_id.partition("/")[2]
    return int(tail.removeprefix(PAGE_MARK)) if tail.startswith(PAGE_MARK) else 1


def index_id(group: int | str, page: int = 1) -> str:
    """The id of one page of an act's version list."""
    return national_id(group) if page == 1 else f"{national_id(group)}/{PAGE_MARK}{page}"


# ---------------------------------------------------------------------------
# URLs
# ---------------------------------------------------------------------------


def xml_url(globaal_id: str) -> str:
    """The URL of one published text, as XML in the national schema."""
    return f"{XML_BASE}/{globaal_id}/xml"


def search_url(key: dict[str, str], page: int = 1) -> str:
    """The documented search, for every version filed under an abbreviation or a title.

    No ``kehtiv`` (in force on) parameter: one answer then lists the whole
    history, each row with its own validity start and end, and the parser
    picks the versions it needs without a request per date. An abbreviation is
    exact and is preferred; a regulation has none and is found by title, kind
    and issuer, the rows of other acts being dropped on their group id.
    """
    params: dict[str, str] = {"leht": str(page), "limiit": str(PAGE_SIZE)}
    if key.get("lyhend"):
        params["lyhend"] = key["lyhend"]
    elif key.get("pealkiri"):
        for name in ("dokument", "valjaandja"):
            if key.get(name):
                params[name] = key[name]
        params["pealkiri"] = key["pealkiri"]
    else:
        msg = "An Estonian version list is searched by abbreviation (lyhend) or title (pealkiri); got neither"
        raise ValueError(msg)
    return f"{SEARCH_URL}?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"


def search_key(ref: SourceRef) -> dict[str, str]:
    """What an act's version list is searched by: from the ref, else the curated table.

    The ref of a list reached from one of the act's texts carries what that
    text states (abbreviation, title, kind, issuer). One typed by hand
    (``cli instrument ee tt-161969``) carries nothing and is answered for the
    known acts only: a group number alone cannot be searched.
    """
    fields = ("lyhend", "pealkiri", "dokument", "valjaandja")
    key = {name: str(ref.metadata[name]) for name in fields if ref.metadata.get(name)}
    if key.get("lyhend") or key.get("pealkiri"):
        return key
    known = KNOWN_ACTS.get(group_of(ref.source_id))
    if known is None:
        msg = (
            f"{ref.source_id} names a group of consolidated texts this adapter does not know. "
            "Pass the number of any of the act's texts instead: the id in its riigiteataja.ee/akt/<id> URL."
        )
        raise ValueError(msg)
    return {"lyhend": known[0]}


def url_for_ref(ref: SourceRef) -> str:
    """Map an EE source reference onto the URL that serves it."""
    source_id = ref.source_id
    if is_pointer(source_id):
        return xml_url(source_id)
    if is_version(source_id):
        return xml_url(source_id.partition("/")[2])
    if is_index(source_id):
        return search_url(search_key(ref), page_of(source_id))
    msg = (
        f"Not an Estonian source id: {source_id!r}. Expected the number of a Riigi Teataja text "
        "(riigiteataja.ee/akt/<number>) or tt-<group>."
    )
    raise ValueError(msg)


# ---------------------------------------------------------------------------
# robots.txt
# ---------------------------------------------------------------------------


class RobotsRules:
    """The portal's ``Disallow`` rules for every client (``User-agent: *``).

    Riigi Teataja lists some 5 600 individual acts it does not want fetched by
    machines, one ``Disallow: */akt/<id>/*`` each, next to its court-decision
    pages. None is a fiscal act, but the scout hands this adapter ids it found
    on the web, so the rule is checked and never assumed.
    """

    _ACT = re.compile(r"\*/akt/(\d+)/\*")

    def __init__(self, text: str = "") -> None:
        self.act_ids: set[str] = set()
        self.patterns: list[re.Pattern[str]] = []
        applies = False
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            name, _, value = line.partition(":")
            name, value = name.strip().lower(), value.strip()
            if name == "user-agent":
                applies = value == "*"
            elif name == "disallow" and applies and value:
                act = self._ACT.fullmatch(value)
                if act:
                    self.act_ids.add(act.group(1))
                else:
                    self.patterns.append(_robots_pattern(value))

    def allows(self, url: str) -> bool:
        parts = urllib.parse.urlsplit(url)
        path = parts.path + (f"?{parts.query}" if parts.query else "")
        if any(act in self.act_ids for act in re.findall(r"/akt/(\d+)/", path)):
            return False
        return not any(pattern.match(path) for pattern in self.patterns)


def _robots_pattern(rule: str) -> re.Pattern[str]:
    """A robots.txt path rule as a regex: ``*`` is any run, a final ``$`` the end."""
    anchored = rule.endswith("$")
    body = ".*".join(re.escape(part) for part in rule.removesuffix("$").split("*"))
    return re.compile(body + ("$" if anchored else ""))


_robots: RobotsRules | None = None


def robots_rules() -> RobotsRules:
    """The portal's rules, read once per process.

    Read with a plain request and not archived: robots.txt is not a source
    document. A missing file (404, or the application shell the portal serves
    for an unknown path) means no rule; any other failure stops the fetch,
    since an unread rule cannot be honoured.
    """
    global _robots  # a per-process cache: each ingest job is one process
    if _robots is None:
        _pace()
        response = httpx.get(ROBOTS_URL, headers={"User-Agent": USER_AGENT}, timeout=30.0, follow_redirects=True)
        content_type = response.headers.get("content-type", "")
        if response.status_code == 200 and content_type.startswith("text/plain"):
            _robots = RobotsRules(response.text)
        elif response.status_code == 404 or (response.status_code == 200 and "html" in content_type):
            _robots = RobotsRules()
        else:
            msg = f"Cannot read {ROBOTS_URL} (HTTP {response.status_code}); nothing is fetched without it"
            raise RuntimeError(msg)
    return _robots


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------


def _pace() -> None:
    """Wait until `MIN_INTERVAL` has passed since the previous request."""
    global _last_request  # one request at a time, per process
    wait = _last_request + MIN_INTERVAL - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_request = time.monotonic()


def fetch_rt(ref: SourceRef, http: SnapshotClient, *, today: date | None = None) -> Snapshot:
    """Fetch and archive one Riigi Teataja payload, politely.

    A version list is stamped with the day it is fetched (``horizon``) before
    the request: the parser, which may not read a clock, takes from it which
    version is in force and which are only planned, and the stamp is archived
    with the snapshot so a replay selects the same versions.
    """
    if is_index(ref.source_id):
        ref.metadata.setdefault("horizon", (today or date.today()).isoformat())
    url = url_for_ref(ref)
    if not robots_rules().allows(url):
        msg = f"Riigi Teataja's robots.txt disallows {url}; not fetched"
        raise RuntimeError(msg)
    _pace()
    # Three attempts: an id that does not exist also answers 500, and is not worth a long wait.
    snapshot = get_with_retries(http, ref, url, attempts=3)
    wants_json = is_index(ref.source_id)
    if snapshot.http_status != 200:
        hint = "" if wants_json else " (the portal answers 500 for an id that does not exist)"
        msg = f"EE fetch failed with HTTP {snapshot.http_status} after retries: {url}{hint}"
        raise RuntimeError(msg)
    body = snapshot.raw_content.lstrip()[:200]
    if wants_json and not body.startswith(b"{"):
        msg = f"EE search did not answer JSON ({snapshot.content_type}): {url}"
        raise RuntimeError(msg)
    if not wants_json and b"<oigusakt" not in snapshot.raw_content[:2000]:
        # The application shell (200, text/html) is what an unknown path gets.
        msg = f"EE fetch did not answer an act's XML ({snapshot.content_type}): {url}"
        raise RuntimeError(msg)
    return snapshot
