"""Deterministic scoring of a workflow ReviewItem against a GoldenCase.

Pure functions only — no LLM judge in v1. KPI semantics follow
04_activity4_validation.md:

  routing_correct   changed / unchanged / new / not_found / national_team_source
  value_correct     normalised match (scalars, see below) or structure+cell match (brackets)
  date_correct      proposed valid_from == expected valid_from. NOT scored when both
                    sides route `unchanged`: there the pipeline keeps EUROMOD's own
                    validity window by design, which is a different quantity from the
                    date the law made the value effective.
  citation_correct  pinpoint citation matches one of the accepted citations
  extract_verbatim  the cited chunk contains the supporting_extract character-for-
                    character. Purely mechanical — no LLM has a say in it.
  supportedness     extract_verbatim AND the critique model's judgement that the
                    extract supports the value. LLM-assisted: only comparable across
                    models when the run pinned a fixed critique model.
  critique_pass     the critique's overall verdict (dates, units, sanity).
  rejected          a value was proposed and the critique failed it: routing/value/
                    date are then scored False whatever the routing says.
  hallucination     a value was proposed whose extract is not verbatim in the cited
                    chunk — the mechanical leg alone, so a critique that failed on
                    dates or units is not reported as a hallucination.
  abstained         no proposal on a case that has a ground-truth value: the pipeline
                    refused rather than guessed. Still scores False on value/date/
                    citation, but the flag keeps refusals distinguishable.
  retrieval_hit     the ground-truth citation appears in the retrieval trace (recall@k)
  euromod_discrepancy  NOT a tolerance and never folded into value_correct: the
                    proposal passed the critique with a verbatim extract, it
                    differs from EUROMOD by exactly one unit of the held
                    precision (one cent on a cents amount, one euro on a whole
                    amount), and the figure is the law's — stated in the quoted
                    extract ('stated') or a verified derivation ('derived').
                    EUROMOD is then off the law, which is a finding the project
                    exists to make (AF 151.81 vs the law's 151.80, the barème's
                    11 496 vs 11 497), so it is reported as its own success.
                    Two more kinds, any amount apart (both since 30 Nov 2026):
                    'confirmed' — the proposal equals the law's value a
                    reviewer recorded for that parameter and year in
                    eval.law_findings (EUROMOD keeps the 2013 LPT schedule
                    where the 2021 Act charges more); 'mid_year' — EUROMOD
                    kept its value while the proposal takes effect after
                    1 January of the system year: a change during the year,
                    which EUROMOD is to take in from now on (decision D-019).

Value comparison never string-matches raw EUROMOD strings. Either side may be a
raw value ("11496#y", the FYA average "(1766.92*10+1801.80*2)/12#m", the
cross-reference "$PSS * 4"); both sides are normalised first — arithmetic
evaluated, percent literals divided ('4.1%' is the same rate as 0.041 — EUROMOD
spells some rates that way, OpenFisca never does), $constants resolved against a
caller-supplied map, the period suffix
converted to the monthly basis when the two sides state different periods. The
tolerance is relative 1e-9: float noise and period conversion only. It was 1e-6,
which let a few cents through on a large amount (0,05 € on 52 504 €); there is
no tolerance between EUROMOD and the law — a one-unit difference is a finding
(`law_vs_euromod`), never a match.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from math import isclose

from nomoscope_workflow.derivation import extract_states as _extract_states
from nomoscope_workflow.schema import Bracket, ReviewItem, Routing

from .schema import CaseResult, GoldenCase

_NORM_RE = re.compile(r"[\s. ,;:'’-]+")


def _norm(text: str) -> str:
    return _NORM_RE.sub("", text).casefold()


def citation_matches(expected: str, candidate: str | None) -> bool:
    """True when `candidate` cites at least what `expected` names.

    Containment in ONE direction only: the expected citation must appear inside
    the candidate, never the reverse. An instrument-level expectation is meant
    to be satisfied by a pinpoint ("JORFTEXT000051393142" by
    "JORFTEXT000051393142, art. 1"), but the reverse — accepting "CGI, art. 19"
    for an expected "CGI, art. 197" — would credit a citation of a different
    article.

    The match is also anchored on digits: a run of digits may not be cut in
    half, so "CGI, art. 197" does not claim "CGI, art. 1975" and "art. 197"
    does not claim "art. 1197". Everything else stays loose on purpose —
    punctuation, case and separators are normalised away first, so
    "CGI, art. 197" matches "cgi art 197" and matches inside a retrieval
    context header.
    """
    if not candidate:
        return False
    a, b = _norm(expected), _norm(candidate)
    if not a:
        return False
    start = b.find(a)
    while start != -1:
        before = b[start - 1] if start else ""
        after = b[start + len(a)] if start + len(a) < len(b) else ""
        if not (before.isdigit() and a[0].isdigit()) and not (after.isdigit() and a[-1].isdigit()):
            return True
        start = b.find(a, start + 1)
    return False


def citation_equal(expected: str, candidate: str | None) -> bool:
    """Punctuation/case-insensitive equality — no containment, so 'art. 2' never
    claims 'art. 20'. Rank scoring (embedding eval) needs this strictness."""
    if not candidate:
        return False
    a = _norm(expected)
    return bool(a) and a == _norm(candidate)


# ---------------------------------------------------------------------------
# EUROMOD raw-value normalisation (FR_parameter_matching.md §1.1–1.2)
# ---------------------------------------------------------------------------

# The parser is the workflow's (nomoscope_workflow.values), shared with the
# parameter store and the derivation check.
from nomoscope_workflow.values import (  # noqa: E402,F401  (re-exported)
    PERIOD_TO_MONTHLY,
    NormalisedValue,
    normalise_value,
)

#: Relative tolerance for normalised comparisons: float noise only. One cent
#: on the largest FR amounts (~1e6 €) is 1e-8 relative, so 1e-9 never hides it.
_REL_TOL = 1e-9


def _num_equal(x: float | None, y: float | None) -> bool:
    if x is None or y is None:
        return (x is None) == (y is None)
    return isclose(x, y, rel_tol=_REL_TOL, abs_tol=1e-9)


def values_equal(a, b, constants: Mapping[str, object] | None = None) -> bool:
    """Scalar/bool/str/bracket-schedule comparison after normalisation.

    Scalars compare as normalised magnitudes; when both sides state a period
    suffix and the periods differ, both convert to the monthly basis first (a
    bare number carries the parameter's own storage basis, so no conversion is
    guessed for it). Values that normalisation cannot read fall back to strict
    equality.
    """
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_brackets_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    na, nb = normalise_value(a, constants), normalise_value(b, constants)
    if na is not None and nb is not None:
        if na.period and nb.period and na.period != nb.period:
            return _num_equal(na.monthly(), nb.monthly())
        return _num_equal(na.magnitude, nb.magnitude)
    return a == b


def _brackets_equal(a: Bracket, b: Bracket) -> bool:
    def eq(x: float | None, y: float | None) -> bool:
        return _num_equal(x, y)

    # A band with no rate and a band at 0 % both tax nothing: the CEHR's first
    # band has no rate member in EUROMOD (assembled as `rate: null`), and a
    # proposal stating «0 %» for it was scored a wrong schedule (7 Nov batch).
    rate_a = 0.0 if a.rate is None else a.rate
    rate_b = 0.0 if b.rate is None else b.rate
    return eq(a.threshold, b.threshold) and eq(rate_a, rate_b) and eq(a.amount, b.amount)


def score_item(
    case: GoldenCase,
    item: ReviewItem,
    constants: Mapping[str, object] | None = None,
    law_findings: Mapping[tuple[str, int], object] | None = None,
) -> CaseResult:
    """Score one case. `constants` feeds $-reference resolution in values_equal
    (casefolded constant name -> value in force for the case's country).

    The legs, in order: value (and OpenFisca), date, evidence (citation,
    recall, vector leg), then the critique, which can withdraw credit.
    """
    expected = case.expected
    proposed = item.proposed_value

    result = CaseResult(
        case_id=case.id,
        country=case.country,
        language=case.language,
        model_target=item.model_target,
        difficulty=case.difficulty,
        hazards=list(case.hazards),
        source_class=case.source_class,
        routing_expected=expected.routing.value,
        routing_actual=item.routing.value,
        routing_correct=item.routing == expected.routing,
        item_id=item.id,
        phoenix_trace_id=item.phoenix_trace_id,
        confidence=(proposed.lineage.confidence if proposed is not None and proposed.lineage else None),
        expected_value=_dump(expected.value),
        proposed_value=_dump(proposed.value) if proposed is not None else None,
        corpus_available=case.corpus_available,
        readiness=case.readiness,
        guidance_only=item.guidance_only,
    )

    on_basis = _on_parameter_basis(proposed.value, item) if proposed is not None else None
    _score_value(result, expected, proposed, on_basis, constants)
    _score_date(result, expected, item, proposed)
    _score_evidence(result, expected, item, proposed)
    _score_critique(result, expected, item, proposed, on_basis, constants, law_findings)
    return result


def _score_value(result: CaseResult, expected, proposed, on_basis, constants) -> None:
    """value_correct (incl. accepted alternatives) and the OpenFisca comparison."""
    if expected.value is not None:
        result.value_correct = proposed is not None and values_equal(on_basis, expected.value, constants)
        if proposed is not None and not result.value_correct and expected.accept:
            result.value_correct = result.value_alternative = any(
                values_equal(on_basis, alternative, constants) for alternative in expected.accept
            )

    if expected.openfisca and expected.openfisca.get("value") is not None:
        reference = expected.openfisca["value"]
        if isinstance(reference, list):
            reference = [Bracket.model_validate(b) for b in reference]
        result.openfisca_value = _dump(reference)
        if proposed is not None:
            result.openfisca_agrees = values_equal(on_basis, reference, constants)
        if expected.value is not None:
            result.euromod_openfisca_agree = values_equal(expected.value, reference, constants) or any(
                values_equal(a, reference, constants) for a in expected.accept or []
            )


def _score_date(result: CaseResult, expected, item: ReviewItem, proposed) -> None:
    # The date leg is only meaningful when the pipeline is dating a change.
    # On an `unchanged` verdict `pipeline._unchanged_window` deliberately keeps
    # the validity window EUROMOD already holds — the citation re-confirms the
    # value, it does not restart it — while the golden `valid_from` is the date
    # the LAW made that value effective. EUROMOD's windows are system-year rows
    # (2025-01-01, or an untouched 2013-01-01), so the two agree only by
    # coincidence: comparing them scored a correct no-change verdict as a date
    # error. Both sides routing `unchanged` therefore leaves the leg unscored.
    both_unchanged = expected.routing == Routing.UNCHANGED == item.routing
    if expected.valid_from is not None and not both_unchanged:
        result.date_correct = proposed is not None and proposed.valid_from == expected.valid_from


def _score_evidence(result: CaseResult, expected, item: ReviewItem, proposed) -> None:
    # The evidence legs are only meaningful when the pipeline is looking for
    # evidence. On a `derived` verdict `pipeline._derived_refs` short-circuits to
    # the anchor parameter BEFORE retrieval and before any LLM call — a value
    # like "$PSS * 4" has no independent legislative existence, so there is
    # deliberately no proposal, no citation and an empty retrieval trace. Scoring
    # those as misses penalises the pipeline for doing exactly what it should,
    # the same way comparing validity windows penalised a correct `unchanged`.
    # Both sides routing `derived` therefore leaves citation and recall unscored;
    # a case where only ONE side says `derived` still scores both, because then
    # the routing itself is in dispute and the evidence is what settles it.
    both_derived = expected.routing == Routing.DERIVED == item.routing
    if expected.citations and not both_derived:
        result.citation_correct = proposed is not None and any(
            citation_matches(exp, ref.title) for exp in expected.citations for ref in proposed.references
        )
        result.retrieval_hit = any(
            citation_matches(exp, hit.citation) or citation_matches(exp, hit.context_header)
            for exp in expected.citations
            for hit in item.retrieval_trace
        )

    ranked = {hit.method for hit in item.retrieval_trace} & {"hybrid", "vector", "fts"}
    if ranked:
        result.vector_leg = ranked != {"fts"}


def _score_critique(
    result: CaseResult, expected, item: ReviewItem, proposed, on_basis, constants, law_findings=None
) -> None:
    if proposed is not None:
        critique = item.critique
        # Mechanical only: `extract_offsets` is set by the verbatim check in
        # pipeline.critique and is never touched by the LLM leg, whereas
        # `citation_verified` is that check ANDed with the critique model's
        # `citation_supports_value`. Hallucination — a value presented with an
        # extract that is not in the cited text — is the mechanical one.
        verbatim = bool(critique and critique.extract_offsets is not None)
        result.extract_verbatim = verbatim
        result.hallucination = not verbatim
        result.supportedness = bool(critique and critique.citation_verified)
        result.critique_pass = critique.verdict == "pass" if critique else None
        # The pipeline routes on the value even when its critique rejected the
        # proposal (see CaseResult.rejected): a stale value re-proposed with a
        # citation the critique refused would otherwise score a correct
        # `unchanged`. What the pipeline does not stand behind cannot be
        # credited on routing, value or date; the evidence legs above keep
        # scoring, since they describe the rejected proposal itself.
        if result.value_correct is False and verbatim and result.critique_pass and expected.value is not None:
            result.euromod_discrepancy = (
                law_vs_euromod(on_basis, expected.value, item, constants)
                or _confirmed_law_value(on_basis, item, law_findings, constants)
                or _mid_year_change(expected, item, proposed)
            )
        if critique is not None and critique.verdict == "fail":
            result.rejected = True
            result.routing_correct = False
            if result.value_correct is not None:
                result.value_correct = result.value_alternative = False
            if result.date_correct is not None:
                result.date_correct = False
    elif expected.value is not None:
        # No proposal where ground truth has a value: an abstention, not a
        # wrong answer. It still scores False on value/date/citation, so keep
        # the flag to tell "refused to guess" apart from "guessed wrong".
        result.abstained = item.routing == Routing.NOT_FOUND


def _confirmed_law_value(on_basis, item: ReviewItem, law_findings, constants) -> str | None:
    """'confirmed' when the proposal is the law's value a reviewer recorded (eval.law_findings)."""
    if not law_findings or item.as_of is None:
        return None
    law_value = law_findings.get((item.model_target, item.as_of.year))
    if law_value is None:
        return None
    if isinstance(law_value, list):
        law_value = [Bracket.model_validate(b) for b in law_value]
    return "confirmed" if values_equal(on_basis, law_value, constants) else None


def _mid_year_change(expected, item: ReviewItem, proposed) -> str | None:
    """'mid_year' when EUROMOD kept its value and the proposal takes effect during the year.

    Decision D-019 (30 Nov 2026): a change entering into force after 1 January
    of the system year is proposed with its date and EUROMOD is to take it in.
    EUROMOD holding the value from before the change is then not the workflow's
    error (Irish PRSI rates rise every 1 October: S.I. No. 534 of 2024, reg. 4).
    """
    if expected.routing != Routing.UNCHANGED or proposed is None or proposed.valid_from is None or item.as_of is None:
        return None
    year = item.as_of.year
    starts = proposed.valid_from
    return "mid_year" if starts.year == year and (starts.month, starts.day) != (1, 1) else None


def _held_unit(value: float) -> float | None:
    """One unit of the precision EUROMOD holds: 1 for a whole amount, 0.01 for cents.

    None for anything finer (a rate held to 4 decimals): «one cent or one
    euro off» is the only discrepancy this finding names.
    """
    if value == round(value):
        return 1.0
    if isclose(value, round(value, 2), rel_tol=0, abs_tol=1e-9):
        return 0.01
    return None


def _one_unit_off(proposed, held, constants) -> tuple[float, float] | None:
    """(proposed, held) magnitudes when they differ by exactly one held unit."""
    p, h = normalise_value(proposed, constants), normalise_value(held, constants)
    # A bare number is on the parameter's own basis (see _on_parameter_basis);
    # two different stated periods would need a conversion that blurs the unit.
    if p is None or h is None or (p.period and h.period and p.period != h.period):
        return None
    unit = _held_unit(h.magnitude)
    if unit is None or not isclose(abs(p.magnitude - h.magnitude), unit, rel_tol=0, abs_tol=1e-7):
        return None
    return p.magnitude, h.magnitude


def law_vs_euromod(proposed, held, item: ReviewItem, constants=None) -> str | None:
    """'stated' / 'derived' when EUROMOD is one held unit off the law's figure, else None.

    Called only on a proposal the critique passed with a verbatim extract.
    Every figure where the proposal and EUROMOD part must be one unit apart,
    and the proposal's figure must be the law's: in one of its quoted extracts
    ('stated'), or the result of the derivation the critique verified
    ('derived'). A bracket schedule must agree cell for cell elsewhere.
    """
    extracts = [
        ref.supporting_extract
        for ref in (item.proposed_value.references if item.proposed_value else [])
        if ref.supporting_extract
    ]

    def basis(figure: float) -> str | None:
        if any(_extract_states(extract, figure) for extract in extracts):
            return "stated"
        return "derived" if item.derivation else None

    if isinstance(proposed, list) and isinstance(held, list):
        if len(proposed) != len(held):
            return None
        bases: list[str] = []
        for p, h in zip(proposed, held):
            for field in ("threshold", "rate", "amount"):
                pv, hv = getattr(p, field), getattr(h, field)
                if _num_equal(pv, hv):
                    continue
                if pv is None or hv is None or _one_unit_off(pv, hv, constants) is None:
                    return None
                if (found := basis(pv)) is None:
                    return None
                bases.append(found)
        if not bases:
            return None
        return "derived" if "derived" in bases else "stated"
    pair = _one_unit_off(proposed, held, constants)
    return basis(pair[0]) if pair else None


_EUROMOD_PERIOD = re.compile(r"#([a-z])$")


def _on_parameter_basis(value, item: ReviewItem):
    """Restate a bare proposed scalar on the period basis EUROMOD holds it in.

    A proposal is a float in the parameter's own basis — the pipeline never
    writes a `#m`/`#y` suffix — while the ground truth may state the law's
    period (`747#m` for an allowance EUROMOD stores as `8964#y`). With no
    period on the proposal, `values_equal` could not convert and the correct
    8964 scored as a miss. The basis the proposal is on is the one the stored
    value declares, i.e. the raw EUROMOD suffix of the value in force, so a
    bare number is completed with that suffix before comparison; anything that
    is not a bare number (a bracket list, a formula string) is left alone.
    """
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return value
    current = item.current_value
    raw = current.lineage.model_answer if current is not None and current.lineage else None
    match = _EUROMOD_PERIOD.search(raw or "")
    if not match:
        return value
    return f"{value!r}#{match.group(1)}"


def _dump(value):
    if isinstance(value, list):
        return [b.model_dump(exclude_none=True) if isinstance(b, Bracket) else b for b in value]
    return value
