"""The workflow's steps called directly (code audit 4: critique and diff had no direct test).

No database and no LLM: `retrieval.connect` and `quotes.verify_extract` are
replaced by in-memory fakes and the critic is injected through StepContext.
"""

from __future__ import annotations

from contextlib import nullcontext
from datetime import date

import pytest
from nomoscope_workflow import pipeline, prompts, quotes, retrieval
from nomoscope_workflow.config import load_config
from nomoscope_workflow.schema import (
    CritiqueFindings,
    ParameterInformation,
    ParameterRecord,
    ParameterValue,
    ProposalDraft,
    RetrievalHit,
    Routing,
)
from opentelemetry import trace

AS_OF = date(2025, 7, 1)
TEXT = "Le montant forfaitaire mentionné à l'article L. 262-2 est fixé à 646,52 euros."


def _hit(**kw) -> RetrievalHit:
    base = dict(
        chunk_id="rsa",
        citation="Décret n° 2025-283, art. 1",
        method="hybrid",
        validity="[2025-04-01,)",
        version_status="in_force",
        lang="fr",
        content=TEXT,
    )
    return RetrievalHit(**{**base, **kw})


def _record(held=635.71) -> ParameterRecord:
    return ParameterRecord(
        information=ParameterInformation(
            country="FR", model_target="euromod://FR/test/$rsa", value_type="scalar", unit="currency"
        ),
        values=[ParameterValue(value=held, valid_from=date(2024, 4, 1))],
    )


@pytest.fixture
def ctx(monkeypatch):
    contents = {"rsa": TEXT}

    def verify(conn, chunk_id, extract):
        i = contents.get(chunk_id, "").find(extract) if extract else -1
        return (i, i + len(extract)) if i >= 0 else None

    monkeypatch.setattr(retrieval, "connect", lambda cfg: nullcontext(None))
    monkeypatch.setattr(quotes, "verify_extract", verify)
    monkeypatch.setattr(retrieval, "version_provenance", lambda conn, chunk_id: None, raising=False)
    calls = []

    def critic(record, as_of, draft, hits, notes):
        calls.append(notes)
        return CritiqueFindings(citation_supports_value=True, dates_consistent=True)

    context = pipeline.StepContext(
        cfg=load_config(),
        tracer=trace.get_tracer("test"),
        proposer=lambda *a: None,
        critic=critic,
        deterministic=True,
    )
    return context, calls


def _state(draft: ProposalDraft, held=635.71) -> dict:
    return {
        "record": _record(held),
        "as_of": AS_OF,
        "retrieval_as_of": AS_OF,
        "draft": draft,
        "hits": [_hit()],
        "run_id": "run-test",
        "attempts": 1,
    }


def _draft(**kw) -> ProposalDraft:
    base = dict(
        found=True,
        value_scalar=646.52,
        valid_from=date(2025, 4, 1),
        citation_chunk_id="rsa",
        supporting_extract="est fixé à 646,52 euros",
    )
    return ProposalDraft(**{**base, **kw})


def test_critique_verifies_a_verbatim_extract(ctx):
    ctx, _ = ctx
    report = pipeline.critique(ctx, _state(_draft()))["critique"]
    assert report.citation_verified and report.extract_offsets is not None
    assert report.verdict == "pass", report.issues


def test_critique_fails_a_paraphrase_and_quotes_the_passage(ctx):
    ctx, _ = ctx
    report = pipeline.critique(ctx, _state(_draft(supporting_extract="est fixé à 646,52 € par mois")))["critique"]
    assert report.verdict == "fail" and not report.citation_verified
    assert "supporting_extract is not a verbatim quote of the cited chunk" in report.issues
    assert any(i.startswith("the cited chunk reads: «") for i in report.issues)


def test_critique_resolves_a_mistyped_chunk_id(ctx):
    ctx, calls = ctx
    state = _state(_draft(citation_chunk_id="Décret n° 2025-283, art. 1"))
    out = pipeline.critique(ctx, state)
    assert out["critique"].citation_verified and out["draft"].citation_chunk_id == "rsa"
    assert state["draft"].citation_chunk_id != "rsa"  # the input is not edited
    assert any("resolved to rsa" in n for n in calls[-1] or [])


def test_diff_routes_a_verified_change(ctx):
    ctx, _ = ctx
    state = _state(_draft())
    state.update(pipeline.critique(ctx, state))
    out = pipeline.diff(ctx, state)
    assert out["routing"] == Routing.CHANGED
    assert out["item"].proposed_value.value == 646.52


def test_diff_routes_unchanged_and_not_found(ctx):
    ctx, _ = ctx
    state = _state(_draft(), held=646.52)
    state.update(pipeline.critique(ctx, state))
    assert pipeline.diff(ctx, state)["routing"] == Routing.UNCHANGED
    nothing = _state(ProposalDraft(found=False))
    nothing.update(pipeline.critique(ctx, nothing))
    assert pipeline.diff(ctx, nothing)["routing"] == Routing.NOT_FOUND


def test_a_missing_start_date_blocks_a_change_but_not_a_confirmation(ctx):
    ctx, _ = ctx
    confirmed = _state(_draft(valid_from=None), held=646.52)
    confirmed.update(pipeline.critique(ctx, confirmed))
    assert confirmed["critique"].verdict == "pass", confirmed["critique"].issues
    assert pipeline.diff(ctx, confirmed)["routing"] == Routing.UNCHANGED
    changed = pipeline.critique(ctx, _state(_draft(valid_from=None)))["critique"]
    assert changed.verdict == "fail"
    assert "valid_from missing or inconsistent with legal_status/as_of" in changed.issues


@pytest.mark.parametrize("replaces", [True, False])
def test_a_confirmation_stands_unless_a_later_amendment_in_view_replaces_the_held_figure(ctx, monkeypatch, replaces):
    """The rent credit's €750 cap confirmed with «“€1,000” for “€750”» in view: the critic's date
    objection stands. A later amendment that leaves the figure alone (the USC age of 70) does not."""
    ctx, _ = ctx

    def later(db, state, draft, hits, report, mech_notes):
        report.issues.append(f"{pipeline.LATER_AMENDMENT_NOTE} of section 473B: Finance Act 2024, s. 5.")
        if replaces:
            report.issues.append(f"{pipeline.LATER_REPLACES_HELD_NOTE}: Finance Act 2024, s. 5")
        return []

    monkeypatch.setattr(pipeline, "_check_later_amendments", later)
    ctx.critic = lambda *a: CritiqueFindings(citation_supports_value=True, dates_consistent=False)
    report = pipeline.critique(ctx, _state(_draft(valid_from=None), held=646.52))["critique"]
    assert (report.verdict == "fail") is replaces, report.issues


def test_a_substitution_of_the_held_figure_is_recognised():
    from nomoscope_workflow.heldvalue import figure_pattern

    held = [figure_pattern(750.0)]
    assert pipeline._replaces_held("(b) in subsection (13)— (i) by the substitution of “€1,000” for “€750”, and", held)
    assert not pipeline._replaces_held(
        "by the substitution of “€750” for “€500”", held
    )  # the held figure is the new one
    assert not pipeline._replaces_held("the credit shall not exceed €750", held)
    assert not pipeline._replaces_held("by the substitution of “€1,000” for “€1,750”", held)


def test_critique_runs_the_income_year_vintage_check(ctx, monkeypatch):
    """The income-year branch (_check_dates) with the corpus faked: a cited
    article naming the income year proves the vintage."""
    ctx, _ = ctx
    from nomoscope_workflow.schema import TemporalBasis

    text = "Le taux est de 11 %. Ces dispositions s'appliquent à l'impôt dû au titre de l'année 2024."
    hit = _hit(chunk_id="rsa", content=text, validity="[2025-02-16,)", citation="CGI, art. 197")
    monkeypatch.setattr(retrieval, "unit_chunks", lambda conn, chunk_id: [hit])
    monkeypatch.setattr(quotes, "verify_extract", lambda conn, chunk_id, extract: (0, len(extract)))
    record = _record(0.11)
    record.information.temporal_basis = TemporalBasis.INCOME_YEAR
    state = {
        "record": record,
        "as_of": AS_OF,
        "retrieval_as_of": date(2025, 7, 1),
        "hits": [hit],
        "run_id": "r",
        "attempts": 1,
        "draft": _draft(value_scalar=0.11, valid_from=date(2024, 1, 1), supporting_extract="Le taux est de 11 %"),
    }
    out = pipeline.critique(ctx, state)
    assert out["critique"].schema_valid
    assert not any("predates the budget-act window" in i for i in out["critique"].issues)


# --- the lookup report: an old amending provision when no consolidated text is held ----------


def _lookup_round(**kw):
    from nomoscope_workflow.scout import ScoutResult

    base = dict(
        mode="llm",
        round=1,
        needs=[
            "Housing Assistance Payment Regulations 2014, Regulation 10, consolidated version in force on 1 July 2025"
        ],
        located=["Housing Assistance Payment Regulations 2014. (S.I. No. 407 of 2014), reg. 10"],
    )
    return ScoutResult(**{**base, **kw})


def test_no_lookup_is_reported_before_a_gap_fill_round():
    """The exception of prompt 0.17.0 opens only after a lookup: none, no line."""
    assert pipeline._lookup_note({}) is None
    assert pipeline._lookup_note({"scout_rounds": []}) is None
    assert pipeline._lookup_note({"scout_rounds": [_lookup_round(needs=["  "])]}) is None


def test_the_lookup_report_names_what_was_searched_and_what_was_found():
    note = pipeline._lookup_note({"scout_rounds": [_lookup_round()]})
    assert note.startswith(prompts.LOOKUP_PREFIX)
    assert "«Housing Assistance Payment Regulations 2014, Regulation 10, consolidated version" in note
    assert "Found and placed first among the extracts: Housing Assistance Payment Regulations 2014." in note
    assert note.endswith("is not held in the corpus under that name.")

    nothing = pipeline._lookup_note({"scout_rounds": [_lookup_round(located=[], ingested=["2024/act/37"])]})
    assert "Fetched from the official source and ingested: 2024/act/37." in nothing
    assert "The search found no text that was not already among the extracts." in nothing


def test_the_lookup_report_is_the_last_round_only_and_stays_short():
    """An earlier round's located chunks may be gone after a re-retrieval; a need can be
    a whole paragraph of reasoning (`_scout_needs`)."""
    first = _lookup_round(needs=["Taxes Consolidation Act 1997, section 15"], located=["TCA 1997, s. 15"])
    last = _lookup_round(
        round=2,
        needs=["x" * 1000, *[f"need {i}" for i in range(9)]],
        located=[f"Act, s. {i}" for i in range(20)],
    )
    note = pipeline._lookup_note({"scout_rounds": [first, last]})
    assert "TCA 1997" not in note and "Taxes Consolidation Act" not in note
    assert "x" * pipeline.LOOKUP_NEED_CHARS not in note and "…»" in note
    assert f"and {10 - pipeline.LOOKUP_NEEDS_SHOWN} more" in note
    assert f"and {20 - pipeline.LOOKUP_FOUND_SHOWN} more" in note


def test_a_retry_after_a_gap_fill_round_is_told_what_was_looked_up(ctx):
    ctx, _ = ctx
    seen = []
    ctx.proposer = lambda record, as_of, hits, feedback, withheld: seen.append(feedback) or ProposalDraft(found=False)
    state = _state(ProposalDraft(found=False, reasoning="only an old amending provision states it"))
    state.update(pipeline.critique(ctx, state))

    pipeline.propose(ctx, state)
    assert seen[-1].splitlines()[0] == "- no value proposed"
    assert prompts.LOOKUP_PREFIX not in seen[-1]

    pipeline.propose(ctx, {**state, "scout_rounds": [_lookup_round()]})
    assert seen[-1].splitlines()[-1].startswith(f"- {prompts.LOOKUP_PREFIX} the corpus was searched")
    assert seen[-1].splitlines()[0] == "- no value proposed"


def test_the_critic_is_told_what_was_looked_up(ctx):
    ctx, calls = ctx
    pipeline.critique(ctx, _state(_draft()))
    assert not any(n.startswith(prompts.LOOKUP_PREFIX) for n in calls[-1] or [])
    pipeline.critique(ctx, {**_state(_draft()), "scout_rounds": [_lookup_round()]})
    assert sum(n.startswith(prompts.LOOKUP_PREFIX) for n in calls[-1]) == 1


def test_both_prompts_open_the_exception_on_the_lookup_line_the_pipeline_writes():
    """The wording is shared: reword the prefix and both prompts must follow."""
    line = f'"{prompts.LOOKUP_PREFIX}"'
    for system in (prompts.PROPOSAL_SYSTEM, prompts.CRITIQUE_SYSTEM):
        rule = system[system.index("NO CONSOLIDATED TEXT HELD") :]
        assert line in rule
        # Without a lookup the old rule stands: the Lithuanian protection (prompt 0.14.0).
        assert f"Without a {line}" in rule and "the exception does not apply" in " ".join(rule.split())
    assert "found=false and name the consolidated article in missing_sources" in " ".join(
        prompts.PROPOSAL_SYSTEM.split()
    )
