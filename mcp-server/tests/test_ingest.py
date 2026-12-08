"""Adding a source: what an assistant may submit, and what it may not."""

from __future__ import annotations

from datetime import date

import pytest
from nomotheca_mcp import ingest
from nomotheca_mcp.db import UserError

KINDS = {
    "FR": {
        "loi": {"norm_level": "statute", "source_trust_class": "evidence"},
        "circulaire": {"norm_level": "circular", "source_trust_class": "guidance"},
        "other": {"norm_level": "other", "source_trust_class": "guidance"},
    },
    "DEFAULT": {"other": {"norm_level": "other", "source_trust_class": "guidance"}},
}
FIELDS = {
    "url": "https://example.org/c.pdf",
    "jurisdiction": "FR",
    "lang": "fr",
    "title": "Circulaire 2025-1",
    "kind": "circulaire",
    "valid_from": date(2025, 4, 1),
    "implements": None,
}


def contributed(**suggestions):
    return {"outcome": "contributed", "kinds": KINDS, "suggestions": suggestions}


def test_a_source_is_a_url():
    assert ingest.require_url(" https://example.org/a ") == "https://example.org/a"
    for source in ("/etc/passwd", "file:///etc/passwd", "circular.pdf", ""):
        with pytest.raises(UserError):
            ingest.require_url(source)


def test_an_official_portal_page_is_imported_by_its_id_whatever_else_is_stated():
    outcome = {"outcome": "adapter", "jurisdiction": "FR", "national_id": "JORFTEXT000051168007", "kinds": KINDS}
    payload = ingest.document_payload(outcome, **{**FIELDS, "kind": "loi"})
    assert payload == {
        "command": "instrument",
        "jurisdiction": "FR",
        "national_id": "JORFTEXT000051168007",
        "max_items": ingest.MAX_ITEMS,
    }


def test_a_document_is_submitted_with_the_typed_fields():
    payload = ingest.document_payload(contributed(), **FIELDS)
    assert payload == {
        "command": "document",
        "source": "https://example.org/c.pdf",
        "jurisdiction": "FR",
        "lang": "fr",
        "title": "Circulaire 2025-1",
        "kind": "circulaire",
        "valid_from": "2025-04-01",
    }


def test_an_assistant_cannot_state_a_kind_that_is_evidence():
    with pytest.raises(UserError, match="always guidance"):
        ingest.document_payload(contributed(), **{**FIELDS, "kind": "loi"})


def test_an_unknown_kind_lists_the_ones_allowed():
    with pytest.raises(UserError, match="circulaire, other"):
        ingest.document_payload(contributed(), **{**FIELDS, "kind": "omzendbrief"})


def test_the_page_fills_a_missing_title_and_date_and_the_rest_is_asked_for():
    outcome = contributed(title="Circulaire Cnav", valid_from="2025-04-01")
    payload = ingest.document_payload(outcome, **{**FIELDS, "title": None, "valid_from": None})
    assert (payload["title"], payload["valid_from"]) == ("Circulaire Cnav", "2025-04-01")
    with pytest.raises(UserError, match="needs: lang, kind, valid_from"):
        ingest.document_payload(contributed(), **{**FIELDS, "lang": None, "kind": None, "valid_from": None})


def test_a_refused_url_gives_the_ingesters_hint():
    with pytest.raises(UserError, match="search page"):
        ingest.document_payload({"outcome": "refused", "hint": "a search page is not one act"}, **FIELDS)


def test_a_region_uses_its_countrys_kinds():
    assert set(ingest.kinds_for({"kinds": KINDS}, "fr")) == {"loi", "circulaire", "other"}
    assert set(ingest.kinds_for({"kinds": {"ES": KINDS["FR"], "DEFAULT": {}}}, "ES-AR")) == {
        "loi",
        "circulaire",
        "other",
    }
    assert set(ingest.kinds_for({"kinds": KINDS}, "LT")) == {"other"}


def test_the_worker_accepts_the_payloads():
    """The worker's own payload model is the authority on what a job may carry."""
    jobs = pytest.importorskip("nomergon.jobs")
    adapter = {"outcome": "adapter", "jurisdiction": "FR", "national_id": "JORFTEXT000051168007"}
    for outcome in (adapter, contributed()):
        jobs.IngestPayload.model_validate(ingest.document_payload(outcome, **FIELDS))
    jobs.IngestPayload.model_validate({"command": "route", "args": ["https://example.org/"]})
