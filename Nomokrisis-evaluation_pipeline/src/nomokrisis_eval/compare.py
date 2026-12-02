"""Two evaluation runs side by side: what a change bought and what it cost.

Made for one-knob experiments — the same model, prompt, agent and cases, one
workflow setting apart (`eval.runs.workflow_settings`) — but any two runs
compare: only the cases both scored are counted, so a panel and a re-run of
part of it line up.

Quality is `benchmark.outcome` per case (same value, different value, not
found, rejected…), cost is what the run's Phoenix traces reported (LLM calls,
prompt and completion tokens) plus wall time. Pure functions over stored
results: no LLM, no retrieval.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from .benchmark import outcome
from .schema import CaseResult, RunManifest

#: The right answer: EUROMOD's value, or the law's where EUROMOD is a unit off it.
RIGHT = ("same value", "EUROMOD off the law")
#: A value the critique let through and that is not the expected one — the
#: outcome a cost-saving change must not buy.
WRONG = ("different value", "kept Y-1 value")

#: Manifest fields a comparison is only clean when equal (settings aside).
PINNED = ("model", "critique_model", "resolved_model", "prompt_version", "agent_version", "as_of", "blind_before")

COSTS = ("llm_calls", "tokens_prompt", "tokens_completion", "latency_ms")


@dataclass(slots=True)
class Flip:
    case_id: str
    before: str
    after: str
    #: The after-run's tiered-evidence record for the case, when it has one.
    first_pass: dict | None = None


@dataclass(slots=True)
class Comparison:
    cases: int
    only_a: int
    only_b: int
    #: manifest field -> (a, b), for the PINNED fields that differ.
    unpinned: dict[str, tuple] = field(default_factory=dict)
    #: setting -> (a, b), for the workflow settings that differ.
    settings: dict[str, tuple] = field(default_factory=dict)
    outcomes_a: Counter = field(default_factory=Counter)
    outcomes_b: Counter = field(default_factory=Counter)
    #: cost -> (cases measured on both sides, total a, total b)
    costs: dict[str, tuple[int, int, int]] = field(default_factory=dict)
    lost: list[Flip] = field(default_factory=list)
    gained: list[Flip] = field(default_factory=list)
    #: Cases right in neither or both runs whose outcome still moved.
    moved: list[Flip] = field(default_factory=list)
    #: Tiered evidence in the after-run: cases narrowed, of which widened, and
    #: the outcomes of those accepted on the shown extracts alone.
    narrowed: int = 0
    widened: int = 0
    accepted_narrow: Counter = field(default_factory=Counter)


def _diff(a: dict | None, b: dict | None) -> dict[str, tuple]:
    a, b = a or {}, b or {}
    return {key: (a.get(key), b.get(key)) for key in sorted(set(a) | set(b)) if a.get(key) != b.get(key)}


def compare_runs(
    manifest_a: RunManifest,
    results_a: list[CaseResult],
    manifest_b: RunManifest,
    results_b: list[CaseResult],
    items_b: dict[str, dict] | None = None,
) -> Comparison:
    """Compare run B (after) with run A (before) over the cases both scored.

    `items_b` is B's stored ReviewItems by case id (`db.load_review_items`),
    read for their `first_pass` record only.
    """
    by_a = {r.case_id: r for r in results_a}
    by_b = {r.case_id: r for r in results_b}
    common = [case_id for case_id in by_a if case_id in by_b]
    items_b = items_b or {}
    comparison = Comparison(
        cases=len(common),
        only_a=len(by_a) - len(common),
        only_b=len(by_b) - len(common),
        unpinned=_diff(
            {name: getattr(manifest_a, name) for name in PINNED},
            {name: getattr(manifest_b, name) for name in PINNED},
        ),
        settings=_diff(manifest_a.workflow_settings, manifest_b.workflow_settings),
    )
    totals = {cost: [0, 0, 0] for cost in COSTS}
    for case_id in common:
        a, b = by_a[case_id], by_b[case_id]
        before, after = outcome(a), outcome(b)
        comparison.outcomes_a[before] += 1
        comparison.outcomes_b[after] += 1
        first_pass = (items_b.get(case_id) or {}).get("first_pass")
        if first_pass:
            comparison.narrowed += 1
            if first_pass.get("widened"):
                comparison.widened += 1
            else:
                comparison.accepted_narrow[after] += 1
        if before != after:
            flip = Flip(case_id, before, after, first_pass)
            if before in RIGHT and after not in RIGHT:
                comparison.lost.append(flip)
            elif after in RIGHT and before not in RIGHT:
                comparison.gained.append(flip)
            else:
                comparison.moved.append(flip)
        for cost in COSTS:
            x, y = getattr(a, cost), getattr(b, cost)
            if x is not None and y is not None:
                totals[cost][0] += 1
                totals[cost][1] += x
                totals[cost][2] += y
    comparison.costs = {cost: tuple(values) for cost, values in totals.items()}
    return comparison


def _pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def _change(a: int, b: int) -> str:
    return f"{100 * (b - a) / a:+.0f}%" if a else "-"


def render(comparison: Comparison, label_a: str = "A", label_b: str = "B") -> list[str]:
    """The comparison as console lines: differences first, then quality, cost, flips."""
    c = comparison
    lines = [
        f"{c.cases} case(s) scored by both runs"
        + (f"  (only {label_a}: {c.only_a}, only {label_b}: {c.only_b})" if c.only_a or c.only_b else "")
    ]
    if not c.cases:
        return lines
    for name, (a, b) in c.settings.items():
        lines.append(f"  setting  {name}: {a} -> {b}")
    if not c.settings:
        lines.append("  setting  no recorded workflow setting differs (runs before 1 Dec 2026 recorded none)")
    for name, (a, b) in c.unpinned.items():
        lines.append(f"  WARNING  {name} differs too: {a} -> {b} — not a one-knob comparison")

    def count(outcomes: Counter, names: tuple[str, ...]) -> int:
        return sum(outcomes[name] for name in names)

    lines.append("")
    lines.append(f"  {'quality':<22}{label_a:>9}{label_b:>9}")
    rows = [
        ("right value", RIGHT),
        ("wrong proposal", WRONG),
        ("not found", ("not found",)),
        ("rejected", ("rejected",)),
        ("error", ("error",)),
    ]
    for title, names in rows:
        a, b = count(c.outcomes_a, names), count(c.outcomes_b, names)
        lines.append(f"  {title:<22}{a:>4} {_pct(a, c.cases):>4}{b:>4} {_pct(b, c.cases):>4}   {b - a:+d}")

    lines.append("")
    lines.append(f"  {'cost per case':<22}{label_a:>9}{label_b:>9}")
    titles = {
        "llm_calls": "LLM calls",
        "tokens_prompt": "prompt tokens",
        "tokens_completion": "completion tokens",
        "latency_ms": "seconds",
    }
    for cost, (n, a, b) in c.costs.items():
        if not n:
            lines.append(f"  {titles[cost]:<22}{'n/a':>9}{'n/a':>9}   (no case measured in both runs)")
            continue
        scale = 1000 if cost == "latency_ms" else 1
        digits = 1 if cost in ("llm_calls", "latency_ms") else 0
        lines.append(
            f"  {titles[cost]:<22}{a / n / scale:>9,.{digits}f}{b / n / scale:>9,.{digits}f}   {_change(a, b)}"
            + (f"  ({n} of {c.cases} cases)" if n < c.cases else "")
        )

    if c.narrowed:
        accepted = c.narrowed - c.widened
        lines.append("")
        lines.append(
            f"  first pass ({label_b}): {c.narrowed} case(s) narrowed, {c.widened} widened ({_pct(c.widened, c.narrowed)}), "
            f"{accepted} settled on the shown extracts"
        )
        if accepted:
            lines.append("    of those: " + ", ".join(f"{n} {name}" for name, n in c.accepted_narrow.most_common()))

    def flips(title: str, entries: list[Flip]) -> None:
        if not entries:
            return
        lines.append("")
        lines.append(f"  {title} ({len(entries)}):")
        for flip in entries:
            tier = ""
            if flip.first_pass:
                tier = "  [widened]" if flip.first_pass.get("widened") else "  [settled on the first pass]"
            lines.append(f"    {flip.case_id}: {flip.before} -> {flip.after}{tier}")

    flips(f"LOST — right in {label_a}, not in {label_b}", c.lost)
    flips(f"gained — right in {label_b}, not in {label_a}", c.gained)
    flips("other changes", c.moved)
    return lines
