"""Tiered evidence (`WORKFLOW_FIRST_PASS_K`): a first proposal over the best-ranked
extracts, the whole retrieval only when that proposal is not accepted.

No database and no LLM: retrieval, diff and enqueue are replaced, proposer and
critic are injected through StepContext.
"""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest
from nomoscope_workflow import pipeline, prompts
from nomoscope_workflow.config import WorkflowConfig, apply_run_settings, run_settings
from nomoscope_workflow.schema import (
    CritiqueReport,
    ParameterInformation,
    ParameterRecord,
    ParameterValue,
    ProposalDraft,
    RetrievalHit,
)
from opentelemetry import trace

AS_OF = date(2025, 7, 1)


def _hit(chunk_id: str, score: float | None = None, method: str = "hybrid") -> RetrievalHit:
    return RetrievalHit(
        chunk_id=chunk_id,
        citation=f"Act, art. {chunk_id}",
        method=method,
        score=score,
        validity="[2025-01-01,)",
        version_status="in_force",
        lang="fr",
        content=f"text of {chunk_id}",
        context_header=f"Loi de finances pour 2025 > art. {chunk_id}",
    )


def _hits() -> list[RetrievalHit]:
    return [
        _hit("cited", method="citation"),
        _hit("a", 0.9),
        _hit("b", 0.8),
        _hit("c", 0.7),
        _hit("d", 0.6),
        _hit("later", method="later_in_year"),
        _hit("amending", method="amending"),
    ]


def _ids(hits) -> list[str]:
    return [h.chunk_id for h in hits]


def test_the_split_keeps_the_best_ranked_hits_and_every_hit_added_on_purpose():
    shown, withheld = prompts.first_pass_split(_hits(), 2)
    assert _ids(shown) == ["cited", "a", "b", "later", "amending"]
    assert _ids(withheld) == ["c", "d"]


def test_the_split_goes_by_score_not_by_position():
    hits = [_hit("low", 0.1), _hit("high", 0.9), _hit("mid", 0.5)]
    shown, withheld = prompts.first_pass_split(hits, 2)
    assert _ids(shown) == ["high", "mid"] and _ids(withheld) == ["low"]


@pytest.mark.parametrize("k", [0, 4, 15])
def test_nothing_is_withheld_when_tiering_is_off_or_the_retrieval_is_small(k):
    hits = _hits()
    assert prompts.first_pass_split(hits, k) == (hits, [])


def _record() -> ParameterRecord:
    return ParameterRecord(
        information=ParameterInformation(
            country="FR", model_target="euromod://FR/test/$x", value_type="scalar", unit="currency"
        ),
        values=[ParameterValue(value=1.0, valid_from=date(2024, 1, 1))],
    )


def test_the_prompt_lists_withheld_extracts_by_citation_and_never_their_text():
    shown, withheld = prompts.first_pass_split(_hits(), 2)
    plain = prompts.build_proposal_user(_record(), AS_OF, shown)
    tiered = prompts.build_proposal_user(_record(), AS_OF, shown, None, withheld)
    assert tiered.startswith(plain)
    index = tiered[len(plain) :]
    assert "NOT SHOWN" in index and "missing_sources" in index
    assert "- Act, art. c | validity: [2025-01-01,) | status: in_force | Loi de finances pour 2025" in index
    assert "text of c\n" not in tiered + "\n" and "text of d" not in tiered and "text of a" in tiered
    # Off, the message is byte-for-byte what it was: a baseline run is not disturbed.
    assert prompts.build_proposal_user(_record(), AS_OF, shown, None, None) == plain
    assert prompts.build_proposal_user(_record(), AS_OF, shown, None, []) == plain


def _run(monkeypatch, k: int, drafts: list[ProposalDraft], verdicts: list[str]):
    """`pipeline.invoke` with scripted proposals and verdicts; returns (state, proposer calls)."""
    calls: list[tuple[list[str], list[str]]] = []
    script = iter(drafts)
    outcome = iter(verdicts)

    def proposer(record, as_of, hits, feedback, withheld):
        calls.append((_ids(hits), _ids(withheld or [])))
        return next(script)

    def critique(ctx, state):
        draft = state["draft"]
        verdict = next(outcome) if draft.found else "fail"
        delta = {
            "critique": CritiqueReport(verdict=verdict, issues=[] if verdict == "pass" else ["no"]),
            "draft": draft,
        }
        if draft.found and "sibling" not in _ids(state["hits"]):
            delta["hits"] = [*state["hits"], _hit("sibling", method="sibling")]
        return delta

    monkeypatch.setattr(pipeline, "frame", lambda ctx, state: {"query": "q", "citations": [], "attempts": 0})
    monkeypatch.setattr(pipeline, "retrieve", lambda ctx, state: {"hits": _hits(), "jurisdictions": ["FR"]})
    monkeypatch.setattr(pipeline, "critique", critique)
    monkeypatch.setattr(pipeline, "diff", lambda ctx, state: {})
    monkeypatch.setattr(pipeline, "enqueue", lambda ctx, state: {})
    ctx = pipeline.StepContext(
        cfg=WorkflowConfig(first_pass_k=k),
        tracer=trace.get_tracer("test"),
        proposer=proposer,
        critic=lambda *a: None,
        deterministic=True,
    )
    state = pipeline.invoke(ctx, {"record": _record(), "as_of": AS_OF, "run_id": "run-test"})
    return state, calls


FOUND = ProposalDraft(found=True, value_scalar=2.0, citation_chunk_id="a", supporting_extract="text of a")
REFUSED = ProposalDraft(found=False, missing_sources=["Act, art. d"])


def test_an_accepted_first_pass_never_reads_the_withheld_extracts(monkeypatch):
    state, calls = _run(monkeypatch, 2, [FOUND], ["pass"])
    assert calls == [(["cited", "a", "b", "later", "amending"], ["c", "d"])]
    assert state["first_pass"] == {"k": 2, "shown": 5, "withheld": 2, "widened": False}
    assert "c" not in _ids(state["hits"]) and state["withheld"] == []


def test_a_refusal_widens_to_the_whole_retrieval_and_starts_again(monkeypatch):
    state, calls = _run(monkeypatch, 2, [REFUSED, FOUND], ["pass"])
    full = _ids(_hits())
    assert calls == [(["cited", "a", "b", "later", "amending"], ["c", "d"]), (full, [])]
    assert state["first_pass"]["widened"] is True
    assert state["attempts"] == 1  # counted afresh: the widened run is the run without tiering
    assert _ids(state["hits"]) == [*full, "sibling"]


def test_a_rejected_first_pass_widens_and_keeps_what_the_critique_added(monkeypatch):
    # The mock context is deterministic, so a failed critique is not retried on
    # the narrow view: one narrow attempt, then the whole retrieval.
    state, calls = _run(monkeypatch, 2, [FOUND, FOUND], ["fail", "pass"])
    assert [len(shown) for shown, _ in calls] == [5, 8]
    assert calls[1] == ([*_ids(_hits()), "sibling"], [])
    assert state["critique"].verdict == "pass"


def test_off_the_run_is_the_one_it_always_was(monkeypatch):
    state, calls = _run(monkeypatch, 0, [FOUND], ["pass"])
    assert calls == [(_ids(_hits()), [])]
    assert "first_pass" not in state


def test_a_provisional_proposal_widens():
    accepted = {"draft": FOUND, "critique": CritiqueReport(verdict="pass")}
    assert not pipeline._needs_widening(accepted)
    assert pipeline._needs_widening({"draft": FOUND, "critique": CritiqueReport(verdict="pass", provisional=True)})
    assert pipeline._needs_widening({"draft": REFUSED, "critique": CritiqueReport(verdict="fail")})
    assert pipeline._needs_widening({})


def test_run_settings_round_trip_and_ignore_what_they_do_not_know():
    cfg = WorkflowConfig(first_pass_k=8, retrieval_k=20, scout="searxng")
    recorded = run_settings(cfg)
    assert recorded["first_pass_k"] == 8 and recorded["retrieval_k"] == 20 and recorded["scout"] == "searxng"
    restored = apply_run_settings(WorkflowConfig(), {**recorded, "retired_knob": 1})
    assert run_settings(restored) == recorded
    untouched = WorkflowConfig(retrieval_k=15)
    assert dataclasses.asdict(apply_run_settings(untouched, None)) == dataclasses.asdict(WorkflowConfig(retrieval_k=15))
