"""Scoring unit tests: KPI semantics on synthetic ReviewItems."""

from __future__ import annotations

from datetime import UTC, date, datetime, timezone

import pytest
from nomokrisis_eval.schema import Expected, GoldenCase
from nomokrisis_eval.scoring import (
    citation_matches,
    normalise_value,
    score_item,
    values_equal,
)
from nomoscope_workflow.schema import (
    Bracket,
    CritiqueReport,
    ParameterValue,
    Reference,
    RetrievalHit,
    ReviewItem,
    Routing,
)


def make_case(**expected_kwargs) -> GoldenCase:
    return GoldenCase(
        id="fr_test_case",
        country="FR",
        language="fr",
        parameter_target="euromod://FR/tinkt_fr/def_const/$tin_rate6",
        as_of=date(2025, 6, 1),
        expected=Expected(**expected_kwargs),
        verified=True,
    )


def make_item(
    routing: Routing = Routing.UNCHANGED,
    value=0.45,
    valid_from: date = date(2025, 1, 1),
    citation: str | None = "CGI, art. 197",
    citation_verified: bool = True,
    extract_offsets: tuple[int, int] | None = (0, 10),
    verdict: str = "pass",
    with_proposal: bool = True,
    trace_citation: str | None = "CGI, art. 197",
) -> ReviewItem:
    proposed = None
    if with_proposal:
        proposed = ParameterValue(
            value=value,
            valid_from=valid_from,
            references=[Reference(title=citation)] if citation else [],
        )
    return ReviewItem(
        id="fr_item",
        run_id="run",
        created_at=datetime.now(UTC),
        country="FR",
        model_target="euromod://FR/tin_fr/def_const/$tinrt_top",
        as_of=date(2025, 6, 1),
        value_type="scalar",
        unit="/1",
        routing=routing,
        proposed_value=proposed,
        critique=CritiqueReport(
            citation_verified=citation_verified,
            extract_offsets=extract_offsets,
            verdict=verdict,
        ),
        retrieval_trace=([RetrievalHit(chunk_id="c1", citation=trace_citation)] if trace_citation else []),
    )


def test_all_correct_scalar():
    case = make_case(routing=Routing.CHANGED, value=0.45, valid_from=date(2025, 1, 1), citations=["CGI, art. 197"])
    r = score_item(case, make_item(routing=Routing.CHANGED))
    assert r.routing_correct and r.value_correct and r.date_correct
    assert r.citation_correct and r.supportedness and r.retrieval_hit
    assert r.extract_verbatim and r.critique_pass
    assert not r.hallucination and not r.abstained


def test_date_leg_unscored_when_both_sides_route_unchanged():
    """`pipeline._unchanged_window` keeps EUROMOD's own validity window on an
    `unchanged` verdict, so it is never the legal effective date the golden set
    records. Scoring the two against each other turned a correct no-change
    verdict into a date error on 22 of 26 FR cases."""
    case = make_case(routing=Routing.UNCHANGED, value=0.45, valid_from=date(2025, 4, 1))
    r = score_item(case, make_item(routing=Routing.UNCHANGED, valid_from=date(2025, 1, 1)))
    assert r.routing_correct and r.value_correct
    assert r.date_correct is None

    # …but a date the pipeline actually proposes is still scored.
    case = make_case(routing=Routing.CHANGED, value=0.45, valid_from=date(2025, 4, 1))
    r = score_item(case, make_item(routing=Routing.CHANGED, valid_from=date(2025, 1, 1)))
    assert r.date_correct is False


def test_hallucination_is_the_mechanical_leg_only():
    """A critique that failed on dates or units is not a hallucination: the
    extract was really in the cited chunk. Only the verbatim check decides."""
    case = make_case(routing=Routing.CHANGED, value=0.45)
    r = score_item(
        case,
        make_item(routing=Routing.CHANGED, citation_verified=False, extract_offsets=(0, 10), verdict="fail"),
    )
    assert r.extract_verbatim is True
    assert r.hallucination is False  # the quote is real…
    assert r.supportedness is False  # …but the critique rejected it
    assert r.critique_pass is False


def test_rejected_proposal_is_never_routing_or_value_correct():
    """`pipeline.diff` routes on the value even when the critique failed the
    proposal, so a model that re-proposes the value EUROMOD already holds with
    a citation the critique refused would score a correct `unchanged`. Eight
    such verdicts separated two models on one run. The pipeline does not stand
    behind a rejected proposal, so neither does the score."""
    case = make_case(routing=Routing.UNCHANGED, value=0.45, citations=["CGI, art. 197"])
    r = score_item(case, make_item(routing=Routing.UNCHANGED, verdict="fail", citation_verified=False))
    assert r.rejected is True
    assert r.routing_correct is False
    assert r.value_correct is False
    assert r.routing_actual == "unchanged"  # what the pipeline emitted is kept
    assert r.critique_pass is False
    assert r.extract_verbatim is True  # the evidence legs still describe it
    assert r.abstained is False

    # A dated change the critique rejected loses the date leg too.
    case = make_case(routing=Routing.CHANGED, value=0.45, valid_from=date(2025, 1, 1))
    r = score_item(case, make_item(routing=Routing.CHANGED, verdict="fail"))
    assert r.rejected and r.date_correct is False

    # …while a proposal the critique passed is untouched.
    r = score_item(case, make_item(routing=Routing.CHANGED, verdict="pass"))
    assert r.rejected is False and r.routing_correct and r.value_correct and r.date_correct


def test_abstention_is_flagged_apart_from_a_wrong_answer():
    case = make_case(routing=Routing.CHANGED, value=0.45, citations=["CGI, art. 197"])
    r = score_item(case, make_item(routing=Routing.NOT_FOUND, with_proposal=False))
    assert r.abstained is True
    assert r.value_correct is False  # still counted against the value KPI
    assert r.hallucination is False


def test_corpus_availability_travels_to_the_result():
    case = make_case(routing=Routing.CHANGED, value=0.45)
    case.corpus_available = False
    r = score_item(case, make_item(routing=Routing.NOT_FOUND, with_proposal=False))
    assert r.corpus_available is False


def test_wrong_value_and_routing():
    case = make_case(routing=Routing.CHANGED, value=0.46, citations=["CGI, art. 197"])
    r = score_item(case, make_item(routing=Routing.UNCHANGED, value=0.45))
    assert r.routing_correct is False
    assert r.value_correct is False


def test_bracket_comparison():
    expected = [Bracket(threshold=0, rate=0.0), Bracket(threshold=11497, rate=0.11)]
    proposed = [Bracket(threshold=0, rate=0.0), Bracket(threshold=11497, rate=0.11)]
    assert values_equal(proposed, expected)
    assert not values_equal([Bracket(threshold=0, rate=0.0)], expected)
    assert not values_equal([Bracket(threshold=0, rate=0.0), Bracket(threshold=11294, rate=0.11)], expected)


def test_a_band_without_rate_equals_a_zero_rate_band():
    # CEHR: EUROMOD's first band has no rate member; «0 %» proposed for it is right.
    expected = [Bracket(threshold=0), Bracket(threshold=250000, rate=0.03)]
    assert values_equal([Bracket(threshold=0, rate=0.0), Bracket(threshold=250000, rate=0.03)], expected)
    assert not values_equal([Bracket(threshold=0, rate=0.01), Bracket(threshold=250000, rate=0.03)], expected)


def test_unscored_kpis_are_none():
    case = make_case(routing=Routing.NOT_FOUND)  # no expected value/date/citations
    r = score_item(case, make_item(routing=Routing.NOT_FOUND, with_proposal=False))
    assert r.routing_correct is True
    assert r.value_correct is None and r.date_correct is None
    assert r.citation_correct is None and r.retrieval_hit is None
    assert r.supportedness is None and r.hallucination is False


def test_hallucination_flag():
    case = make_case(routing=Routing.UNCHANGED, value=0.45)
    r = score_item(case, make_item(citation_verified=False, extract_offsets=None))
    assert r.hallucination is True
    assert r.extract_verbatim is False
    assert r.supportedness is False


def test_missed_proposal_scores_false():
    case = make_case(routing=Routing.UNCHANGED, value=0.45, citations=["CGI, art. 197"])
    r = score_item(case, make_item(routing=Routing.NOT_FOUND, with_proposal=False, trace_citation=None))
    assert r.value_correct is False
    assert r.citation_correct is False
    assert r.retrieval_hit is False


def test_citation_normalisation():
    assert citation_matches("CGI, art. 197", "cgi art 197")
    assert citation_matches("CGI, art. 197", "Code général des impôts > CGI, art. 197 (vig. 2025)")
    assert not citation_matches("CGI, art. 197", "CGI, art. 200")
    assert not citation_matches("CGI, art. 197", None)


def test_citation_containment_is_one_way_and_digit_anchored():
    # An instrument-level expectation is satisfied by a pinpoint of that act…
    assert citation_matches("JORFTEXT000051393142", "JORFTEXT000051393142, art. 1")
    # …but never the reverse: a narrower citation must not claim a wider one.
    assert not citation_matches("CGI, art. 197", "CGI, art. 19")
    # A digit run may not be cut in half in either direction.
    assert not citation_matches("CGI, art. 197", "CGI, art. 1975")
    assert not citation_matches("art. 197", "art. 1197")


# ---------------------------------------------------------------------------
# Raw EUROMOD value normalisation (FR_parameter_matching.md §1.1–1.2)
# ---------------------------------------------------------------------------


def test_percent_literals_read_as_rates():
    """EUROMOD spells some rates as percent literals; OpenFisca and the rest of
    the store use the unit-/1 form. They denote the same rate."""
    # 4.1/100 is 0.040999999999999995 in binary floating point — which is why
    # every comparison goes through values_equal's tolerance, never ==.
    assert normalise_value("4.1%").magnitude == pytest.approx(0.041)
    assert values_equal("4.1%", 0.041)
    assert values_equal("8.72%", "8.72%")
    assert values_equal(0.03, "3%")
    assert not values_equal("4.1%", 4.1)  # a bare 4.1 is not the same rate
    assert not values_equal("4.1%", "4.2%")
    assert normalise_value("%") is None


def test_percent_of_another_parameter():
    """LT writes a threshold as a percentage OF another parameter
    ('$tinta_higher_thres' = '100%*$MMS'). The percent is not trailing, so it
    has to be read inside the expression, and the reference resolved."""
    constants = {"mms": "1038#m"}
    assert normalise_value("100%*$MMS", constants).magnitude == pytest.approx(1038)
    assert values_equal("100%*$MMS", 1038, constants)
    assert values_equal("100%*$MMS", "1038#m", constants)
    assert not values_equal("100%*$MMS", 747, constants)


def test_period_marker_inside_an_expression_refuses_rather_than_truncates():
    """IE stores weekly rates as '242#w*$sw_weeks'. '#' opens a comment in
    Python's grammar, so evaluating the substituted text would silently return
    242 — the weekly amount presented as the annual one, a wrong number where an
    abstention belongs. ($sw_weeks is a EUROMOD system constant and is not in
    the parameter store at all, so it never resolves in practice either.)"""
    assert normalise_value("242#w*$sw_weeks", {"sw_weeks": 52}) is None
    assert normalise_value("242#w*52") is None
    # A trailing suffix is still a suffix, not an expression marker.
    assert normalise_value("109.50#w").magnitude == pytest.approx(109.5)


def test_derive_values_score_in_every_spelling():
    """The `derive` rung's point: EUROMOD holds the composition, the law states
    the reference. A proposal is right whether it keeps the formula or resolves
    it, and the difference shows up on the citation leg instead."""
    constants = {"pss": 47100}
    assert values_equal("$PSS * 4", 188400, constants)
    assert values_equal("$PSS * 4", "$PSS * 4", constants)
    assert not values_equal("$PSS * 4", 47100, constants)
    assert values_equal("1/6", 1 / 6)


def test_evidence_legs_unscored_when_both_sides_route_derived():
    """`derived` short-circuits before retrieval by design, so there is no
    citation and no trace to score. Only the routing leg is meaningful."""
    case = make_case(routing=Routing.DERIVED, citations=["CSS, art. L136-2"])
    item = make_item(routing=Routing.DERIVED, with_proposal=False)
    r = score_item(case, item)
    assert r.routing_correct is True
    assert r.citation_correct is None
    assert r.retrieval_hit is None


def test_evidence_legs_still_score_when_only_one_side_says_derived():
    """A disputed routing is exactly when the evidence matters."""
    case = make_case(routing=Routing.UNCHANGED, citations=["CSS, art. L136-2"])
    item = make_item(routing=Routing.DERIVED, with_proposal=False)
    r = score_item(case, item)
    assert r.routing_correct is False
    assert r.citation_correct is False


def test_period_suffix_is_parsed_not_string_matched():
    assert values_equal(11496.0, "11496#y")
    assert values_equal("0.45", 0.45)
    # the FR 2025 barème erratum (1 € below the law) must stay a difference
    assert not values_equal(11497.0, "11496#y")


def test_fya_weighted_average_evaluates():
    # SMIC 2024: raised in November, stored as a weighted average that appears
    # in no legal text (the flagship example from the FR deep-dive)
    assert values_equal("(1766.92*10+1801.80*2)/12#m", (1766.92 * 10 + 1801.80 * 2) / 12)
    # DB rows sometimes carry a space before the suffix
    assert values_equal("(11.65*10 + 11.88*2)/12 #m", (11.65 * 10 + 11.88 * 2) / 12)
    assert not values_equal("(1766.92*10+1801.80*2)/12#m", 1801.80)


def test_constant_references_resolve():
    constants = {"pss": 47100.0}
    assert values_equal("$PSS * 4", 188400.0, constants)  # case-insensitive
    assert not values_equal("$PSS * 4", 188401.0, constants)
    # unknown constant -> unparseable -> strict fallback, never a false match
    assert not values_equal("$PSS * 4", 188400.0)


def test_constant_references_resolve_recursively():
    constants = {"a": "$b * 2", "b": "10#y"}  # a ref's own suffix is dropped
    assert values_equal("$a", 20.0, constants)
    # a circular reference must not recurse forever, and must not match
    assert not values_equal("$loop", 5.0, {"loop": "$loop"})


def test_cross_period_comparison_converts_to_monthly():
    assert values_equal("1801.8#m", "21621.6#y")
    assert values_equal("10#d", "305#m")
    assert not values_equal("1801.8#m", "1801.8#y")
    # a bare number carries the parameter's own storage basis: no conversion
    assert values_equal(1801.8, "1801.8#m")
    assert not values_equal(1801.8, "21621.6#y")


def test_unreadable_values_fall_back_to_strict_equality():
    assert values_equal("n/a", "n/a")
    assert not values_equal("n/a", 5.0)
    assert not values_equal("import os", 5.0)
    assert values_equal(True, True)
    assert not values_equal(True, False)


def test_normalise_value_shapes():
    assert normalise_value("47100#y").magnitude == 47100.0
    assert normalise_value("47100#y").period == "y"
    assert normalise_value(0.45).period is None
    assert normalise_value("n/a") is None
    assert normalise_value(None) is None
    assert normalise_value(True) is None


def test_runner_builds_constants_from_the_params_db():
    """`_constants_for` reads a case's country's $-constants in force at the
    case's own as_of from params.* (parameter_store.db_constants), keyed by
    casefolded name; a formula row keeps its raw EUROMOD string so
    normalise_value can evaluate it."""
    from nomokrisis_eval.runner import _constants_for

    class _Cursor:
        def __init__(self, rows):
            self.rows = rows

        def fetchall(self):
            return self.rows

    class FakeConn:
        """Answers db_constants' one query: (model_target, value_numeric, raw)."""

        def __init__(self, by_as_of):
            self.by_as_of = by_as_of

        def execute(self, sql, params):
            as_of, _, country = params
            assert country == "FR"
            return _Cursor(self.by_as_of[as_of])

    conn = FakeConn(
        {
            date(2025, 6, 1): [("euromod://FR/ConstDef_fr/def_const/$PSS", 47100.0, "47100")],
            date(2024, 6, 1): [
                ("euromod://FR/ConstDef_fr/def_const/$PSS", 46368.0, "46368"),
                ("euromod://FR/SetDefault_fr/def_const/$MinWage", None, "(1766.92*10+1801.80*2)/12#m"),
            ],
        }
    )
    case = make_case(routing=Routing.UNCHANGED, value=1.0)  # as_of 2025-06-01
    older = case.model_copy(update={"as_of": date(2024, 6, 1)})
    constants_of = _constants_for(conn, [case, older])

    assert constants_of(case)["pss"] == 47100.0
    assert "minwage" not in constants_of(case)  # no 2025 row -> nothing in force
    assert constants_of(older)["pss"] == 46368.0
    assert values_equal("$MinWage", 1772.7333333333333, constants_of(older))


def test_score_item_uses_constants():
    case = make_case(routing=Routing.UNCHANGED, value="$PSS * 4")
    r = score_item(case, make_item(value=188400.0), constants={"pss": "47100#y"})
    assert r.value_correct is True
    r = score_item(case, make_item(value=188400.0))
    assert r.value_correct is False  # no constants map -> no fabricated match


def test_a_guidance_only_proposal_is_recorded_as_such() -> None:
    """Not scored, but countable per language and model (ADR 0001)."""
    case = make_case(routing=Routing.UNCHANGED, value=0.45)
    item = make_item()
    item.guidance_only = True

    result = score_item(case, item)

    assert result.guidance_only is True
    # It is not a defect: the KPIs are untouched by the flag.
    assert result.routing_correct is True
    assert result.value_correct is True


def test_a_proposal_backed_by_legislation_carries_no_guidance_flag() -> None:
    result = score_item(make_case(routing=Routing.UNCHANGED, value=0.45), make_item())

    assert result.guidance_only is False


def _quoting(extract: str, value, **kwargs) -> ReviewItem:
    item = make_item(routing=Routing.CHANGED, value=value, **kwargs)
    item.proposed_value.references[0].supporting_extract = extract
    return item


def test_euromod_one_cent_off_the_stated_law_is_a_finding_not_a_match():
    # AF, 2 children: the instruction states 151,80 €, EUROMOD holds 151.81.
    case = make_case(routing=Routing.CHANGED, value=151.81)
    result = score_item(case, _quoting("deux enfants : 151,80 €", 151.80))
    assert result.value_correct is False
    assert result.euromod_discrepancy == "stated"


def test_a_few_cents_on_a_large_amount_are_not_equal():
    # 1e-6 relative used to equate 52 504,00 and 52 504,05; only float noise is tolerated.
    assert not values_equal(52504.05, 52504.0)
    assert not values_equal(1_000_000.01, 1_000_000.0)
    assert values_equal("747#m", "8964#y")
    assert values_equal(0.1 + 0.2, 0.3)


def test_euromod_one_euro_off_a_bracket_bound_is_a_finding():
    held = [Bracket(threshold=0, rate=0), Bracket(threshold=11496, rate=0.11)]
    law = [Bracket(threshold=0, rate=0), Bracket(threshold=11497, rate=0.11)]
    item = _quoting("n'excédant pas 11 497 € ; 11 % pour la fraction", law)
    result = score_item(make_case(routing=Routing.CHANGED, value=held), item)
    assert result.value_correct is False
    assert result.euromod_discrepancy == "stated"


def test_no_finding_without_the_law_stating_the_figure_or_a_derivation():
    case = make_case(routing=Routing.CHANGED, value=151.81)
    result = score_item(case, _quoting("le montant est revalorisé", 151.80))
    assert result.euromod_discrepancy is None
    item = _quoting("le montant est revalorisé", 151.80)
    item.derivation = "a * b with a = 474.37 (…), b = 0.32 (…)"
    assert score_item(case, item).euromod_discrepancy == "derived"


def test_no_finding_beyond_one_unit_or_on_a_rejected_proposal():
    case = make_case(routing=Routing.CHANGED, value=151.81)
    assert score_item(case, _quoting("151,79 €", 151.79)).euromod_discrepancy is None
    rejected = _quoting("151,80 €", 151.80, verdict="fail")
    assert score_item(case, rejected).euromod_discrepancy is None
    # One cent on a rate is not a unit EUROMOD holds it in.
    rate_case = make_case(routing=Routing.CHANGED, value=0.0405)
    assert score_item(rate_case, _quoting("4,04 %", 0.0404)).euromod_discrepancy is None


def test_vector_leg_records_an_fts_only_retrieval():
    """The query encoder can be down or paused: the case must say so (code audit D5)."""
    case = make_case(routing=Routing.UNCHANGED, value=0.45)
    item = make_item()
    assert score_item(case, item).vector_leg is True  # RetrievalHit defaults to "hybrid"
    item.retrieval_trace = [RetrievalHit(chunk_id="c1", citation="x", method="fts")]
    assert score_item(case, item).vector_leg is False
    item.retrieval_trace = [RetrievalHit(chunk_id="c1", citation="x", method="citation")]
    assert score_item(case, item).vector_leg is None


def test_a_proposal_equal_to_a_recorded_law_value_is_a_confirmed_finding():
    # Irish LPT band 16: EUROMOD keeps the 2013 schedule (1 485), the 2021 Act charges 2 065.
    case = make_case(routing=Routing.UNCHANGED, value=1485.0)
    item = _quoting("16 | 1,400,001-1,487,500 | 1,443,750", 2065.0)
    findings = {(item.model_target, item.as_of.year): 2065.0}
    result = score_item(case, item, law_findings=findings)
    assert result.value_correct is False
    assert result.euromod_discrepancy == "confirmed"
    # Another figure, or no record, stays a wrong value.
    assert score_item(case, _quoting("…", 2064.0), law_findings=findings).euromod_discrepancy is None
    assert score_item(case, item).euromod_discrepancy is None


def test_a_change_during_the_year_where_euromod_kept_its_value_is_a_mid_year_finding():
    # A PRSI rate raised on 1 October of the system year (S.I. No. 534 of 2024, reg. 4; decision D-019).
    case = make_case(routing=Routing.UNCHANGED, value=0.0201)
    item = _quoting("“2.11 percent”", 0.0211)
    item.proposed_value.valid_from = date(item.as_of.year, 10, 1)
    assert score_item(case, item).euromod_discrepancy == "mid_year"
    # From 1 January it is a plain different value, and so is a change EUROMOD made itself.
    item.proposed_value.valid_from = date(item.as_of.year, 1, 1)
    assert score_item(case, item).euromod_discrepancy is None
    item.proposed_value.valid_from = date(item.as_of.year, 10, 1)
    assert score_item(make_case(routing=Routing.CHANGED, value=0.0201), item).euromod_discrepancy is None
