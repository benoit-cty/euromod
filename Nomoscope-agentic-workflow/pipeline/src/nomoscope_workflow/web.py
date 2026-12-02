"""Web search on official domains — a self-hosted SearXNG or Tavily — with the
process-wide Tavily quota latch.

Discovery only: a result's URL may name an instrument to ingest, its text is
never evidence. The scout (discovery, guidance search) and the RAG chat both
go through `web_search`, which answers in Tavily's shape — dicts with `url`,
`title` and `content` (a snippet) — whichever backend searched.
"""

from __future__ import annotations

import itertools
import re
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from .config import WorkflowConfig

#: The scout modes that search the web (WORKFLOW_SCOUT); `llm` and `off` do not.
WEB_MODES = ("tavily", "searxng")

#: Results kept per query, whichever backend answers (Tavily's max_results).
MAX_RESULTS = 5

#: A `site:` operator a query already carries (or its «site.domain» typo).
_SITE_OPERATOR = re.compile(r"(?<!\S)-?site[:.]\S+", re.IGNORECASE)

#: Set once the web-search provider has refused for good in this process —
#: Tavily answers HTTP 432 when the plan's usage limit is spent. Both eval runs
#: of 2026-09-09 (212 cases) hit it on every single query and the only trace
#: was a per-item error string: the scout ran blind for a whole evaluation and
#: nobody saw. Remember it, say it once, and stop paying a round trip per query.
_web_search_unavailable: str | None = None


QUOTA_EXHAUSTED = (
    "web search unavailable: the Tavily plan's usage limit is exhausted "
    "(HTTP 432) — discovery runs on the model's own instrument ids and "
    "the corpus lookup only until the quota resets or TAVILY_API_KEY changes"
)


class WebSearchUnavailable(RuntimeError):
    """Web search is off for the rest of this process (Tavily quota spent), or not configured."""


def unavailable() -> str | None:
    """Why web search is off for the rest of this process, or None."""
    return _web_search_unavailable


def backend(cfg: WorkflowConfig) -> str | None:
    """The web-search backend a config can use: "searxng", "tavily" or None.

    A scout mode that names a backend decides; otherwise — the RAG chat, which
    searches whatever the scout mode — a SearXNG URL wins over a Tavily key,
    since it costs nothing per query.
    """
    if cfg.scout == "searxng":
        return "searxng" if cfg.searxng_url else None
    if cfg.scout == "tavily":
        return "tavily" if cfg.tavily_api_key else None
    if cfg.searxng_url:
        return "searxng"
    if cfg.tavily_api_key:
        return "tavily"
    return None


def scout_searches_web(cfg: WorkflowConfig) -> bool:
    """Whether the gap-fill scout searches the web (`tavily`/`searxng` mode, backend configured)."""
    return cfg.scout in WEB_MODES and backend(cfg) is not None


def web_search(cfg: WorkflowConfig, query: str, domains: list[str]) -> list[dict]:
    """Search `domains` (the whole web when empty) with the configured backend.

    Tavily's HTTP 432 (plan limit spent) is recognised by status code, sets the
    latch and raises WebSearchUnavailable; every later call raises it at once.
    Other failures raise as they are. The scout and the RAG chat both call
    this — until 16 Nov 2026 each had its own latch and sniffed "432" in the
    exception text (code audit 4).
    """
    which = backend(cfg)
    if which == "searxng":
        return _searxng_search(cfg.searxng_url, query, domains)
    if which != "tavily":
        raise WebSearchUnavailable("web search is not configured (no SEARXNG_URL or TAVILY_API_KEY)")

    global _web_search_unavailable
    import httpx  # dependency of pydantic-ai

    if _web_search_unavailable:
        raise WebSearchUnavailable(_web_search_unavailable)
    try:
        return _tavily_search(cfg.tavily_api_key, query, domains)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 432:
            _web_search_unavailable = QUOTA_EXHAUSTED
            raise WebSearchUnavailable(QUOTA_EXHAUSTED) from exc
        raise


def _tavily_search(api_key: str, query: str, domains: list[str]) -> list[dict]:
    import httpx  # dependency of pydantic-ai

    response = httpx.post(
        "https://api.tavily.com/search",
        json={
            "api_key": api_key,
            "query": query,
            "include_domains": domains,
            "max_results": MAX_RESULTS,
        },
        timeout=30.0,
    )
    response.raise_for_status()
    return response.json().get("results", [])


def _searxng_search(base_url: str, query: str, domains: list[str]) -> list[dict]:
    """SearXNG's JSON API: one `site:` query per domain, results kept on it.

    SearXNG has no include_domains: it forwards a `site:` operator to the
    engines it queries, which honour it unevenly — so every result is checked
    against its domain too, and a portal pair (NL, LT; FR's three guidance
    publishers) is searched one domain at a time and interleaved, so that one
    portal cannot take every slot.
    """
    # The scout's model writes its own `site:` now and then («site:revisedacts.
    # lawreform.ie …», once «site.irishstatutebook.ie»): ANDed with ours, two
    # sites match nothing. The domains are ours to set, so its operators go.
    query = " ".join(_SITE_OPERATOR.sub(" ", query).split())
    if not domains:
        return _searxng_query(base_url, query)[:MAX_RESULTS]
    per_domain = [
        [hit for hit in _searxng_query(base_url, f"{query} site:{domain}") if on_domain(hit["url"], domain)]
        for domain in domains
    ]
    results: list[dict] = []
    seen: set[str] = set()
    for hit in itertools.chain.from_iterable(itertools.zip_longest(*per_domain)):
        if hit is not None and hit["url"] not in seen:
            seen.add(hit["url"])
            results.append(hit)
    return results[:MAX_RESULTS]


def _searxng_query(base_url: str, query: str) -> list[dict]:
    """One SearXNG request, its results in Tavily's shape.

    SearXNG answers 200 even when every engine failed (blocked, rate-limited,
    timed out) and lists them under `unresponsive_engines`: with no result at
    all, that is reported rather than passed off as "nothing found".
    """
    import httpx  # dependency of pydantic-ai

    response = httpx.get(
        f"{base_url.rstrip('/')}/search",
        params={"q": query, "format": "json", "safesearch": 0},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = response.json()
    results = [
        {"url": hit["url"], "title": hit.get("title") or "", "content": hit.get("content") or ""}
        for hit in payload.get("results", [])
        if hit.get("url")
    ]
    failed = payload.get("unresponsive_engines") or []
    if not results and failed:
        names = ", ".join(sorted({f"{entry[0]} ({entry[1]})" if len(entry) > 1 else str(entry[0]) for entry in failed}))
        raise RuntimeError(f"SearXNG: no engine answered — {names}")
    return results


def on_domain(url: str, domain: str) -> bool:
    """Whether `url` is on `domain` or one of its subdomains."""
    host = (urlsplit(url).hostname or "").lower()
    return host == domain or host.endswith("." + domain)
