"""Calls that are not made twice, and calls that are not made at all (agent 0.10.0).

* A structured output is read for what it says: MiniMax M2.7 writes "null" as a
  string and the refusal used to cost a second call with the whole prompt.
* The critic is not asked about a proposal the mechanical checks already refuse.

No database and no LLM (the fixtures of test_steps).
"""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest
from nomoscope_workflow import pipeline
from nomoscope_workflow.schema import CritiqueFindings, CritiqueReport, LegalStatus, ProposalDraft
from pydantic import ValidationError
from test_steps import _draft, _state, ctx


def test_a_null_written_as_a_string_is_no_value():
    """The exact shape of 562 refused MiniMax proposals (runs of 15 Oct – 25 Nov 2026)."""
    draft = ProposalDraft.model_validate(
        {
            "found": False,
            "value_scalar": None,
            "valid_from": "null",
            "valid_to": "None",
            "legal_status": "null",
            "official_journal_date": "",
            "citation_chunk_id": "null",
            "supporting_extract": "null",
            "confidence": 0,
            "reasoning": "No extract states the rate.",
            "missing_sources": ["Part 18D of the Taxes Consolidation Act 1997"],
            "derivation": "null",
            "operands": None,
        }
    )
    assert draft.valid_from is None and draft.valid_to is None and draft.legal_status is None
    assert draft.citation_chunk_id is None and draft.supporting_extract is None and draft.derivation is None
    assert draft.operands == [] and draft.missing_sources == ["Part 18D of the Taxes Consolidation Act 1997"]


def test_a_field_the_schema_does_not_have_is_dropped_and_never_kept():
    draft = ProposalDraft.model_validate(
        {"found": True, "value_scalar": 0.4, "english_translation": "null", "original_language_quote": "40 procentų"}
    )
    assert draft.value_scalar == 0.4
    assert not hasattr(draft, "original_language_quote")
    # The model is still told the schema is closed.
    assert ProposalDraft.model_json_schema()["additionalProperties"] is False


def test_a_date_given_by_year_or_month_is_the_start_of_the_period_and_valid_to_its_end():
    draft = ProposalDraft.model_validate(
        {"found": True, "valid_from": "2025", "official_journal_date": "2024.12", "valid_to": "2025-09"}
    )
    assert draft.valid_from == date(2025, 1, 1)
    assert draft.official_journal_date == date(2024, 12, 1)
    assert draft.valid_to == date(2025, 9, 30)
    assert ProposalDraft.model_validate({"found": True, "valid_to": "2024"}).valid_to == date(2024, 12, 31)
    assert ProposalDraft.model_validate({"found": True, "valid_from": "2025-04-01"}).valid_from == date(2025, 4, 1)


@pytest.mark.parametrize("bad", ["2024.1", "2024.0", "2025-13", "spring 2025"])
def test_an_ambiguous_date_is_still_refused(bad):
    """«2024.1» is January or October: asking again is cheaper than guessing."""
    with pytest.raises(ValidationError):
        ProposalDraft.model_validate({"found": True, "valid_from": bad})


def test_leniency_stops_at_spelling():
    assert ProposalDraft.model_validate({"found": True, "legal_status": "in_force"}).legal_status == (
        LegalStatus.ENACTED_IN_FORCE
    )
    with pytest.raises(ValidationError):
        ProposalDraft.model_validate({"found": True, "legal_status": "repealed"})
    with pytest.raises(ValidationError):  # a required field is not defaulted
        ProposalDraft.model_validate({"found": "null"})
    with pytest.raises(ValidationError):
        ProposalDraft.model_validate({"value_scalar": 1.0})
    assert CritiqueFindings.model_validate({"dates_consistent": False, "issues": None, "comment": "x"}).issues == []


def test_the_critic_is_not_asked_about_a_proposal_the_mechanical_checks_refuse(ctx):
    ctx, calls = ctx
    ctx.cfg = dataclasses.replace(ctx.cfg, critic_on_refused=False)
    report = pipeline.critique(ctx, _state(_draft(supporting_extract="est fixé à 646,52 € par mois")))["critique"]
    assert calls == []
    assert report.verdict == "fail" and pipeline.CRITIC_NOT_CONSULTED_NOTE in report.issues
    # The retry still gets the passage it misquoted.
    assert any(i.startswith("the cited chunk reads: «") for i in report.issues)
    # A value out of range and a missing start date are refusals too.
    assert pipeline.critique(ctx, _state(_draft(valid_from=None)))["critique"].verdict == "fail"
    assert calls == []


def test_the_critic_is_asked_when_the_mechanical_checks_pass_or_when_told_to(ctx):
    ctx, calls = ctx
    ctx.cfg = dataclasses.replace(ctx.cfg, critic_on_refused=False)
    report = pipeline.critique(ctx, _state(_draft()))["critique"]
    assert len(calls) == 1 and report.verdict == "pass"
    assert pipeline.CRITIC_NOT_CONSULTED_NOTE not in report.issues
    ctx.cfg = dataclasses.replace(ctx.cfg, critic_on_refused=True)
    report = pipeline.critique(ctx, _state(_draft(supporting_extract="est fixé à 646,52 € par mois")))["critique"]
    assert len(calls) == 2 and report.verdict == "fail"
    assert pipeline.CRITIC_NOT_CONSULTED_NOTE not in report.issues


def test_a_refusal_the_critic_never_read_earns_one_more_attempt(ctx):
    """Otherwise the critic's first objection, on the attempt it can judge, would be the run's last word."""
    ctx, _ = ctx
    ctx.deterministic = False
    refused = CritiqueReport(issues=["values fail sanity checks", pipeline.CRITIC_NOT_CONSULTED_NOTE])
    judged = CritiqueReport(issues=["citation_supports_value: the quote is another benefit's amount"])
    last = pipeline.MAX_PROPOSAL_ATTEMPTS
    assert pipeline._retry_proposal(ctx, {"critique": refused, "draft": _draft(), "attempts": last})
    assert not pipeline._retry_proposal(ctx, {"critique": refused, "draft": _draft(), "attempts": last + 1})
    assert not pipeline._retry_proposal(ctx, {"critique": judged, "draft": _draft(), "attempts": last})


# --- WORKFLOW_CRITIQUE_FOCUS: the critic reads the extracts its checks can turn on ---


def _h(chunk_id, act, article, content="…", method="hybrid"):
    from nomoscope_workflow.schema import RetrievalHit

    return RetrievalHit(
        chunk_id=chunk_id,
        citation=f"{act}, art. {article}",
        context_header=f"{act} > art. {article}",
        method=method,
        validity="[2025-01-01,)",
        version_status="in_force",
        lang="fr",
        content=content,
    )


def _focus_hits():
    return [
        _h("best", "Code de l'action sociale", "L262-2", "fixé par décret"),
        _h("cited", "Décret n° 2025-283", "1", "est fixé à 646,52 euros"),
        _h("same-act", "Décret n° 2025-283", "2", "entre en vigueur le 1er avril 2025", method="located"),
        _h("r2", "Code rural", "L731-35"),
        _h("r3", "Code de commerce", "R950-1"),
        _h("tail", "Code général des impôts", "187"),
        _h("held", "Décret n° 2024-396", "1", "est fixé à 635,71 euros", method="located"),
        _h("same-figure", "Instruction DSS 2025", "3", "soit 646,52 € par mois", method="located"),
        _h("longer-number", "Arrêté du 4 mai", "7", "un plafond de 1 646,52 euros", method="located"),
        _h("later", "Décret n° 2025-1212", "2", method="later_in_year"),
        _h("amending", "Loi n° 2025-199", "13", method="amending"),
        _h("other", "Arrêté du 26 avril 2017", "4", method="located"),
    ]


def test_the_focus_keeps_what_a_check_can_turn_on_and_drops_the_rest():
    from nomoscope_workflow import focus
    from nomoscope_workflow.heldvalue import figure_pattern

    kept = focus.critique_hits(_draft(citation_chunk_id="cited"), _focus_hits(), "currency", [figure_pattern(635.71)])
    assert [h.chunk_id for h in kept] == [
        "best",  # the 3 best-ranked hits, whatever they say: best, cited, r2
        "cited",
        "same-act",  # the cited act's other articles
        "r2",
        "held",  # states the figure EUROMOD holds
        "same-figure",  # states the proposed figure: a competing source
        "later",  # guards the date check
        "amending",  # guards SUPERSEDED AMENDMENT
    ]


def test_an_operand_is_cited_too_and_a_proposal_citing_nothing_is_shown_everything():
    from nomoscope_workflow import focus
    from nomoscope_workflow.schema import Operand

    hits = _focus_hits()
    derived = _draft(
        citation_chunk_id="cited",
        derivation="a * b",
        operands=[Operand(name="b", value=1.5, citation_chunk_id="other", supporting_extract="…")],
    )
    assert "other" in [h.chunk_id for h in focus.critique_hits(derived, hits, "currency")]
    assert focus.critique_hits(_draft(citation_chunk_id="not-retrieved"), hits, "currency") == hits


def test_the_critic_reads_the_focused_extracts_only_when_the_setting_is_on(ctx, monkeypatch):
    from nomoscope_workflow import quotes

    ctx, _ = ctx
    hits = _focus_hits()
    seen: list[list[str]] = []

    def critic(record, as_of, draft, shown, notes):
        seen.append([h.chunk_id for h in shown])
        return CritiqueFindings()

    ctx.critic = critic
    monkeypatch.setattr(quotes, "verify_extract", lambda conn, chunk_id, extract: (0, len(extract)))
    monkeypatch.setattr(pipeline, "_check_later_amendments", lambda *a: [])
    draft = _draft(citation_chunk_id="cited", supporting_extract="est fixé à 646,52 euros")
    for on in (False, True):
        ctx.cfg = dataclasses.replace(ctx.cfg, critique_focus=on)
        out = pipeline.critique(ctx, {**_state(draft), "hits": hits})
        assert out["critique"].verdict == "pass", out["critique"].issues
        assert "hits" not in out  # the state keeps every hit either way
    assert seen[0] == [h.chunk_id for h in hits]
    assert "cited" in seen[1] and "tail" not in seen[1] and "other" not in seen[1] and len(seen[1]) < len(hits)


def test_the_strict_reading_of_agent_0_9_can_be_restored_for_a_comparison_run(monkeypatch):
    from nomoscope_workflow import schema
    from nomoscope_workflow.config import RUN_SETTINGS, load_config

    monkeypatch.setenv("WORKFLOW_LENIENT_OUTPUT", "false")
    cfg = load_config()
    assert cfg.lenient_output is False and "lenient_output" in RUN_SETTINGS
    pipeline.step_context(cfg, None)
    try:
        with pytest.raises(ValidationError):
            ProposalDraft.model_validate({"found": True, "valid_from": "null"})
        with pytest.raises(ValidationError):
            ProposalDraft.model_validate({"found": True, "value": 1.0})
    finally:
        schema.set_lenient_output(True)
    assert ProposalDraft.model_validate({"found": True, "valid_from": "null"}).valid_from is None
