"""`nomokrisis-eval compare`: two runs over their common cases — settings, outcomes, cost, flips."""

from __future__ import annotations

from datetime import UTC, date, datetime

from nomokrisis_eval.compare import compare_runs, render
from nomokrisis_eval.schema import CaseResult, RunManifest


def manifest(run_id: str, **kw) -> RunManifest:
    base = dict(
        run_id=run_id,
        created_at=datetime(2026, 12, 1, tzinfo=UTC),
        as_of=date(2025, 7, 1),
        model="mock/extractor",
        model_provider="mock",
        model_name="extractor",
        prompt_version="0.20.0",
        agent_version="0.9.11",
        eval_version="x",
        dataset_version="h",
    )
    return RunManifest(**{**base, **kw})


def result(case_id: str, right: bool | None, tokens: int | None = None, **kw) -> CaseResult:
    """right=True: same value; False: a different value proposed; None: not found."""
    return CaseResult(
        case_id=case_id,
        country="FR",
        language="fr",
        routing_expected="changed",
        routing_actual="not_found" if right is None else "changed",
        value_correct=bool(right),
        proposed_value=None if right is None else 1.0,
        tokens_prompt=tokens,
        llm_calls=None if tokens is None else 2,
        **kw,
    )


A = [result("a", True, 100_000), result("b", True, 80_000), result("c", None, 120_000), result("only-a", True, 1)]
B = [result("a", True, 40_000), result("b", False, 30_000), result("c", True, 150_000), result("d", True)]
ITEMS_B = {
    "a": {"first_pass": {"k": 8, "shown": 9, "withheld": 7, "widened": False}},
    "b": {"first_pass": {"k": 8, "shown": 8, "withheld": 7, "widened": False}},
    "c": {"first_pass": {"k": 8, "shown": 8, "withheld": 7, "widened": True}},
}


def compared():
    return compare_runs(
        manifest("run-a", workflow_settings={"retrieval_k": 15, "first_pass_k": 0}),
        A,
        manifest("run-b", workflow_settings={"retrieval_k": 15, "first_pass_k": 8}),
        B,
        ITEMS_B,
    )


def test_only_the_cases_both_runs_scored_are_counted():
    c = compared()
    assert (c.cases, c.only_a, c.only_b) == (3, 1, 1)
    assert c.outcomes_a == {"same value": 2, "not found": 1}
    assert c.outcomes_b == {"same value": 2, "different value": 1}


def test_the_setting_that_differs_is_named_and_a_pinned_field_that_differs_is_a_warning():
    c = compared()
    assert c.settings == {"first_pass_k": (0, 8)} and c.unpinned == {}
    other = compare_runs(manifest("a"), A, manifest("b", prompt_version="0.21.0"), B)
    assert other.unpinned == {"prompt_version": ("0.20.0", "0.21.0")} and other.settings == {}
    assert any("WARNING  prompt_version" in line for line in render(other))


def test_costs_are_summed_over_the_cases_measured_on_both_sides():
    assert compared().costs["tokens_prompt"] == (3, 300_000, 220_000)
    lines = "\n".join(render(compared()))
    assert "prompt tokens" in lines and "-27%" in lines


def test_flips_are_split_into_lost_and_gained_with_their_first_pass_state():
    c = compared()
    assert [(f.case_id, f.before, f.after) for f in c.lost] == [("b", "same value", "different value")]
    assert [(f.case_id, f.before, f.after) for f in c.gained] == [("c", "not found", "same value")]
    lines = render(c)
    assert "    b: same value -> different value  [settled on the first pass]" in lines
    assert "    c: not found -> same value  [widened]" in lines


def test_the_first_pass_summary_counts_widened_and_settled_cases():
    c = compared()
    assert (c.narrowed, c.widened) == (3, 1)
    assert c.accepted_narrow == {"same value": 1, "different value": 1}
    assert any("3 case(s) narrowed, 1 widened (33%), 2 settled" in line for line in render(c))


def test_runs_with_no_case_in_common_say_so_and_nothing_else():
    assert render(compare_runs(manifest("a"), A[:1], manifest("b"), B[3:])) == [
        "0 case(s) scored by both runs  (only A: 1, only B: 1)"
    ]
