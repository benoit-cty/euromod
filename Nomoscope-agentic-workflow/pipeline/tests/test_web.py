"""Web search backends: which one a config uses, and SearXNG's JSON in Tavily's shape (no network)."""

from __future__ import annotations

from datetime import date

import pytest
from nomoscope_workflow import scout as scout_mod
from nomoscope_workflow import scout_ingest, web
from nomoscope_workflow.config import WorkflowConfig
from workflow_fixtures import _record

DB = "postgresql://u@h/db"
SEARXNG = "http://searxng:8080"


@pytest.mark.parametrize(
    ("scout", "url", "key", "expected"),
    [
        ("searxng", SEARXNG, "k", "searxng"),
        ("searxng", "", "k", None),  # the mode names its backend: no silent switch to Tavily
        ("tavily", SEARXNG, "k", "tavily"),
        ("tavily", SEARXNG, "", None),
        ("llm", SEARXNG, "k", "searxng"),  # the RAG chat: SearXNG costs nothing per query
        ("off", "", "k", "tavily"),
        ("off", "", "", None),
    ],
)
def test_the_backend_follows_the_scout_mode_then_what_is_configured(scout, url, key, expected):
    cfg = WorkflowConfig(database_url=DB, scout=scout, searxng_url=url, tavily_api_key=key)
    assert web.backend(cfg) == expected
    assert web.scout_searches_web(cfg) == (scout in web.WEB_MODES and expected is not None)


def test_searxng_searches_each_domain_and_keeps_only_its_results(monkeypatch):
    asked: list[str] = []
    answers = {
        "orden cotización 2025 site:wetten.overheid.nl": [
            {"url": "https://wetten.overheid.nl/BWBR0050536/2025-01-01", "title": "A", "content": ""},
            {"url": "https://example.org/BWBR0011353", "title": "off the portal", "content": ""},
            {"url": "https://wetten.overheid.nl/BWBR0002629", "title": "B", "content": ""},
        ],
        "orden cotización 2025 site:officielebekendmakingen.nl": [
            {"url": "https://zoek.officielebekendmakingen.nl/stcrt-2024-39288.html", "title": "C", "content": ""},
            {"url": "https://wetten.overheid.nl/BWBR0050536/2025-01-01", "title": "A again", "content": ""},
        ],
    }

    def fake_query(base_url, query):
        assert base_url == SEARXNG
        asked.append(query)
        return answers[query]

    monkeypatch.setattr(web, "_searxng_query", fake_query)
    cfg = WorkflowConfig(database_url=DB, scout="searxng", searxng_url=SEARXNG)

    hits = web.web_search(cfg, "orden cotización 2025", ["wetten.overheid.nl", "officielebekendmakingen.nl"])

    assert asked == list(answers)
    # Interleaved per portal, the off-portal hit dropped, a URL found twice kept once.
    assert [h["title"] for h in hits] == ["A", "C", "B"]


def test_searxng_json_is_answered_in_tavilys_shape(monkeypatch):
    payload = {
        "results": [
            {
                "url": "https://www.boe.es/buscar/act.php?id=BOE-A-2025-1234",
                "title": "Orden PJC/178/2025",
                "content": "bases",
            },
            {"title": "no url"},
        ],
        "unresponsive_engines": [["google", "CAPTCHA"]],
    }
    seen: dict = {}

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    def fake_get(url, params, timeout):
        seen.update(url=url, params=params)
        return Response()

    monkeypatch.setattr("httpx.get", fake_get)

    hits = web._searxng_query(SEARXNG + "/", "orden site:boe.es")

    assert seen == {"url": SEARXNG + "/search", "params": {"q": "orden site:boe.es", "format": "json", "safesearch": 0}}
    assert hits == [
        {
            "url": "https://www.boe.es/buscar/act.php?id=BOE-A-2025-1234",
            "title": "Orden PJC/178/2025",
            "content": "bases",
        }
    ]


def test_searxng_with_every_engine_failing_says_so(monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"results": [], "unresponsive_engines": [["google", "CAPTCHA"], ["bing", "timeout"]]}

    monkeypatch.setattr("httpx.get", lambda url, params, timeout: Response())

    with pytest.raises(RuntimeError, match=r"no engine answered — bing \(timeout\), google \(CAPTCHA\)"):
        web._searxng_query(SEARXNG, "q")


def test_on_domain_takes_subdomains_but_not_lookalikes():
    assert web.on_domain("https://zoek.officielebekendmakingen.nl/stcrt-2024-1.html", "officielebekendmakingen.nl")
    assert web.on_domain("https://www.boe.es/x", "boe.es")
    assert not web.on_domain("https://notboe.es/x", "boe.es")
    assert not web.on_domain("https://boe.es.example.org/x", "boe.es")


def test_the_scout_in_searxng_mode_harvests_ids_from_searxng_urls(monkeypatch):
    jorf = "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000051168007"
    monkeypatch.setattr(
        web, "_searxng_query", lambda base_url, query: [{"url": jorf, "title": "Arrêté du 21 mars 2025", "content": ""}]
    )
    monkeypatch.setattr(
        scout_mod.llm,
        "run_agent",
        lambda *a, **k: scout_mod.ScoutSuggestion(search_queries=["arrêté plafond 2025"]),
    )
    ran: list[list[str]] = []
    monkeypatch.setattr(scout_ingest, "known_instruments", lambda cfg, ids, known_key=None: set())
    monkeypatch.setattr(scout_ingest, "run_ingest_cli", lambda cfg, args, what: ran.append(args))
    monkeypatch.setattr(scout_ingest, "build_embeddings", lambda cfg: None)

    cfg = WorkflowConfig(database_url=DB, scout="searxng", searxng_url=SEARXNG)
    result = scout_mod.run(cfg, _record("scalar", "currency/year", 17000.0), date(2025, 7, 1), needs=["l'arrêté"])

    assert result.mode == "searxng"
    assert result.urls == [jorf]
    assert result.candidate_ids == ["JORFTEXT000051168007"]
    assert result.ingested == ["JORFTEXT000051168007"]
    assert len(ran) == 1  # one archive-first ingest command for the harvested id


def test_a_site_operator_the_model_wrote_gives_way_to_the_portal_domain(monkeypatch):
    asked: list[str] = []
    monkeypatch.setattr(web, "_searxng_query", lambda base_url, query: asked.append(query) or [])
    cfg = WorkflowConfig(database_url=DB, scout="searxng", searxng_url=SEARXNG)

    web.web_search(
        cfg, 'site:revisedacts.lawreform.ie "Finance (Local Property Tax) Act 2012" s. 17', ["irishstatutebook.ie"]
    )
    web.web_search(cfg, "site.irishstatutebook.ie Housing Assistance Payment", ["irishstatutebook.ie"])

    assert asked == [
        '"Finance (Local Property Tax) Act 2012" s. 17 site:irishstatutebook.ie',
        "Housing Assistance Payment site:irishstatutebook.ie",
    ]
