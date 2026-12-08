# IE golden set — selection and build guide

Ireland's golden set: 11 cases for system year 2025 (as-of 2025-06-01), in increasing pipeline
difficulty, from the standard-rate band (the happy path) up to cases the pipeline cannot solve,
kept in the set on purpose so that improvements show up as KPI changes.

The selection is the `curated` row for IE in `eval.golden_selections`; the built cases are in
`eval.golden_cases`. [golden_sources/ie.json](golden_sources/ie.json) is the seed fixture for a
fresh database (`import-golden`), identical to the row on 8 Dec 2026. This document is the
rationale.

## Why IE cannot be built the FR way

The FR set is drafted by `build-openfisca-dataset` from the OpenFisca-France corpus.
**Ireland has no OpenFisca package**, so there is no corpus drafter: the expected values in the
selection are hand-curated from the acts themselves, and a drafted case stays `verified: false`
until a human confirms it (`nomokrisis-eval verify <id>`, or the UI's Golden set tab; the
reviewer is the database login). Ireland has two advantages: the legislation is English (the
project's control case for the multilingual claim), and the annual Finance and Social Welfare
Acts state parameter values verbatim. Finance Act 2024 s. 3 alone carries most of the PIT
parameter set for 2025.

The selection was written on 1 September 2026 against a corpus of 15 acts. The corpus has
grown since (210 acts and 190 statutory instruments on 8 Dec 2026, with revised acts from the
Law Reform Commission; see `Nomotheca-RAG/Ireland_sources_analysis.md`). Two entries still
carry `corpus_available: false` from that time and need re-establishing, see "To revisit".

## Build procedure

The selection row is the source. Edit it through a file, never the case rows:

```bash
uv run nomokrisis-eval selection-export IE --out /tmp/ie.json
#   ... edit, then:
uv run nomokrisis-eval selection-import /tmp/ie.json
uv run nomokrisis-eval build-curated-dataset --country IE --year 2025 --as-of 2025-06-01
uv run nomokrisis-eval verify <case-id>          # the freeze gate: a run counts verified cases only
uv run nomokrisis-eval run --as-of 2025-06-01 --model mock/extractor --country IE   # smoke, no model call
```

`--as-of 2025-06-01` keeps the existing case ids (`ie_<id>_2025-06-01`); the default anchor is
1 July. No LLM takes part in drafting: the expected values are the curated ones, the parameter
under test comes from the params DB, and the drafter cross-checks the selection's routing
against what EUROMOD holds and reports every disagreement.

The parameter store must hold the IE export with its overlay applied
(`nomoscope-workflow ingest-params ../../extracted_parameters/enriched/IE.enriched.json`, then
`curate-params curation/IE.curation.yaml`, from the pipeline folder). The overlay flags the
`tco_ie` family `national_team` (case 10).

## Routing convention

`routing` is what a correct pipeline does **against the value EUROMOD already holds for 2025**,
not the movement from 2024. EUROMOD carries the 2025 value for most of these parameters, so
the expected routing is `unchanged`: the pipeline must re-confirm the value with a citation.
The 2024 → 2025 movement in the table is what the value and citation legs test.

## The 11 cases

| # | Target | 2025 value | Difficulty | Expected routing | Accepted citations |
|---|--------|-----------|------------|------------------|--------|
| 1 | `$tin_StdSingleband_lim` | 42,000 → **44,000** | easy | unchanged | FA 2024 s. 3 / TCA s. 15 |
| 2 | `$tin_high_rate` | 0.40 (since 2015) | easy | unchanged | FA 2024 s. 3 |
| 3 | `$tin_PersTC_amt` | 1,875 → **2,000** | easy-medium | unchanged | FA 2024 s. 3 / TCA s. 461 |
| 4 | `txcin_ie/$txcin_rate3` | 0.04 → **0.03** | medium | unchanged | FA 2024 s. 2 / TCA s. 531AN |
| 5 | `$txcin_upthres2` | **27,382** (law) vs 27,383 (EUROMOD) | medium | changed | FA 2024 s. 2 / TCA s. 531AN |
| 6 | `bunct_ie/$bunct_Rate1` | 109.50 €/week | medium-hard | unchanged | SW Act 2024 / SWCA Sch. 2 |
| 7 | `tscee_ie/$tscee_prsiA_rate1` | '4.1%' (→ 4.2% on 1 Oct) | hard (combine) | unchanged (explicit) | SWCA s. 13 |
| 8 | `benergy_cred_ie/$benergy_amt` | 125 €/y | hard, `corpus_available: false` | unchanged | none listed |
| 9 | `bch_ie/$bch_amt1` | `140#m*$sw_weeks` | value not scored | derived | SWCA Sch. 4 |
| 10 | `tco_ie/$tco_t_01131` | n/a | impossible by design | national_team_source | none (HBS statistics) |
| 11 | `tscee_ie/$tscee_prsiA_rate2` | `1/6` | derive, `corpus_available: false` | none stated (the built case expects `unchanged`) | none listed |

Rationale per tier:

1–3. **The happy path plus its mirror.** The band the JRC will ask about first, a genuine
change stated verbatim in an ingested English act; the higher rate as the no-change trap
(the surrounding bands move every year — the pipeline must not infer a change it cannot
quote); the personal credit from the *same* section, testing multi-parameter extraction from
one dense amending section.

4–5. **USC.** The middle-rate cut is a clean numeric change. The 2% ceiling is the set's
deliberate discrepancy case: **the law says €27,382** (€12,012 + €15,370), EUROMOD stores
€27,383. Decision (2026-09-01): keep the **law's value as golden**, mirroring the FR barème
1-€ erratum precedent. The scorer has no tolerance beyond float noise (`_REL_TOL = 1e-9`), so
the difference stays visible, and a proposal of the law's figure one unit off EUROMOD is
reported as a finding (`euromod_discrepancy`), not absorbed into the ground truth.

6–7. **Weekly-basis welfare and PRSI.** IE's dominant period is `#w` (105 parameters), so the
×4.34 cross-period conversion gets real coverage that FR never gave it. The Jobseeker's
graduated rate lives in a schedule *table* of the annual act, not prose. PRSI adds the
mid-year trap: the rate steps every 1 October (4.0 → 4.1 → 4.2 through 2028 per the 2024
roadmap act), the exact ambiguity `route_against_current` refuses to draft on its own —
routing is set explicitly in the selection: EUROMOD holds '4.1%', so `unchanged`, and a bare
4.1 would be a rate a hundred times higher.

8. **The scout case.** The Budget 2025 electricity credit (2 × 125) is set by one-off
Electricity Costs emergency-measures acts, which were not among the 15 acts held when the case
was written. It carries no citation and `corpus_available: false`, so it sits in the
`no_corpus` slice and measures ingest breadth and the scout.

9–10. **The routing traps.** Child Benefit is stored as `140#m*$sw_weeks`, so the derived
check short-circuits before retrieval even though €140/month sits plainly in SWCA Sch. 4. The
expected routing pins that contract (`derived`, value not scored). The `tco_ie` implicit
consumption-tax rate has no legislative source at all (Household Budget Survey statistics):
correct behaviour is a `national_team_source` refusal, which `curation/IE.curation.yaml`
provides for the whole 268-constant family.

11. **The derive case.** The taper of the PRSI Class A credit: the law states "one-sixth of the
amount by which weekly earnings exceed the threshold" and EUROMOD stores `1/6`. The credit
was introduced in 2016 by an amendment to SWCA 2005 s. 13 that the corpus did not hold when
the case was written, hence `corpus_available: false`.

## To revisit

Checked against the database on 8 Dec 2026. Each item needs a selection edit and a human
verification, not a document change.

- **Case 8.** The corpus now holds the Electricity Costs (Emergency Measures) Domestic Accounts
  Act 2024 (`2024/act/33`). Establish the amount against it, add the citation and drop
  `corpus_available: false`.
- **Case 11.** Revised acts are now ingested. Check whether the current SWCA 2005 s. 13 states
  the one-sixth taper, then add the citation and a routing.
- **Entry notes.** Several notes in the selection still describe the September state ("1e-6
  tolerance", "`IE.curation.yaml` does not exist", "`scout.COUNTRY_SOURCES`"). They are text
  only and do not affect scoring.

## What IE adds to the FR set

Schedule-table retrieval, heavy `#w` conversion, a mid-year (October) rate step, a `no_corpus`
case with a measurable path to green, a `derived` short-circuit, and a `national_team_source`
refusal.
