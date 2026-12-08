# LT golden set — selection and build guide

Lithuania's golden set: 11 cases for system year 2025 (as-of 2025-06-01), in increasing
pipeline difficulty, from the PIT rate schedule up to cases the pipeline could not solve when
the set was written (amounts set by Government resolution, an indexation-derived amount, a
statutory step schedule) and the `national_team` trap.

The selection is the `curated` row for LT in `eval.golden_selections`; the built cases are in
`eval.golden_cases`. [golden_sources/lt.json](golden_sources/lt.json) is the seed fixture for a
fresh database (`import-golden`), identical to the row on 8 Dec 2026. This document is the
rationale.

## Why LT cannot be built the FR way

**Lithuania has no OpenFisca package**, so there is no corpus drafter: the expected values in
the selection are hand-curated from the ingested acts (cross-checked against `LT_Y16.md`; the
Country Report is context, never evidence), and a drafted case stays `verified: false` until a
human confirms it. LT is the multilingual test proper: the authentic texts are Lithuanian, so
the translation leg and the per-language KPI split (Activity 5) get real data here.

The selection was written on 1 September 2026 against six anchor acts ingested through the
data.gov.lt Spinta API: GPMĮ (PIT, IX-1007), VSDĮ (social insurance, I-1336), LMSDĮ, IVĮ (child
benefits, I-621), PSPĮ (health insurance), NSDĮ. `galioja_nuo/galioja_iki` map onto versioned
validity. The corpus has grown since (on 8 Dec 2026: 127 laws, 70 orders, 45 Government
*nutarimai*; see `Nomotheca-RAG/Lithuania_sources_analysis.md`). Two entries still carry
`corpus_available: false` from that time, see "To revisit".

## Build procedure

The selection row is the source. Edit it through a file, never the case rows:

```bash
uv run nomokrisis-eval selection-export LT --out /tmp/lt.json
#   ... edit, then:
uv run nomokrisis-eval selection-import /tmp/lt.json
uv run nomokrisis-eval build-curated-dataset --country LT --year 2025 --as-of 2025-06-01
uv run nomokrisis-eval verify <case-id>          # the freeze gate: a run counts verified cases only
uv run nomokrisis-eval run --as-of 2025-06-01 --model mock/extractor --country LT   # smoke, no model call
```

`--as-of 2025-06-01` keeps the existing case ids (`lt_<id>_2025-06-01`); the default anchor is
1 July. No LLM takes part in drafting. The PIT schedule case names its parameter by group
(`LT:ConstDef_lt:tin_schedule`, from the export's `groups` block).

The parameter store must hold the LT export with its overlay applied, in that order
(`nomoscope-workflow ingest-params ../../extracted_parameters/enriched/LT.enriched.json`, then
`curate-params curation/LT.curation.yaml`, from the pipeline folder). The overlay flags the
`xcc_lt` family `national_team` (case 10).

Things to know when editing the selection:

- **The export projects values to 2027** (uprating projections): read the value in force at
  `as_of`, never the last row.
- **The `tin_schedule` group is rates-only.** `paramdb.load_group_record` returns both 2025
  bands with threshold 0.0 (rates 0.2 and 0.32). The 60-VDU threshold is case 6's job.
- **Percent strings** (`'8.72%'`) are read as fractions by `normalise_value`; the expected
  value stays in EUROMOD's spelling.

## Routing convention

`routing` is what a correct pipeline does **against the value EUROMOD already holds for 2025**,
not the movement from 2024. Where EUROMOD carries the 2025 value the expected routing is
`unchanged`: the pipeline must re-confirm it with a citation.

## The 11 cases

| # | Target | 2025 value | Difficulty | Expected routing | Accepted citations |
|---|--------|-----------|------------|------------------|--------|
| 1 | group `LT:ConstDef_lt:tin_schedule` | 20% / 32% | table | unchanged | GPMĮ 6 str. |
| 2 | `$tinta_basic_WithdRate_Higher` | 0.50 → **0.49** | easy | unchanged | GPMĮ 20 str. |
| 3 | `$tinta_max_amt` | 747 €/m (EUROMOD: `8964#y`, no 2025 change) | medium | unchanged | GPMĮ 20 str. |
| 4 | `$tsceepi_rate` | '8.72%' (since 2019) | medium | unchanged | XV-46 3 str. / VSDĮ |
| 5 | `$bchnm_coef` | 1.75 (since 2021) | medium-hard | unchanged | IVĮ 6 str. |
| 6 | `$tin_MaxLimit_coef3` | 60 (VDU multiple) | hard (combine) | unchanged | GPMĮ 6 str. / VSDĮ |
| 7 | `$MMS` | 924 → **1,038** €/m | hard, `corpus_available: false` | unchanged | none listed |
| 8 | `$BasicPens` | 269.77 → **298.45** €/m | combine, `corpus_available: false` | unchanged | none listed |
| 9 | `$PensionAgeFemale` | **64.6667** (law: 64 y 8 m) vs 64.66 (EUROMOD) | derive | changed | I-549 57 str. |
| 10 | `xcc_lt/$xcc_amt1` | n/a | impossible by design | national_team_source | none (municipal resolutions) |
| 11 | `$tinta_higher_thres` | `100%*$MMS` | derive, value not scored | derived | GPMĮ 20 str. |

Rationale per tier:

1–2. **The GPMĮ happy path.** The rate schedule is LT's answer to the FR barème, assembled
from the export's own `groups` block — unchanged for 2025 (the 25% middle band only enters
with the 2026 reform: `$tin_HigherRate`'s first value row is 2026-01-01, so the 2025 schedule
has two live bands — a subtle table-shape trap). The NPD withdrawal coefficient 0.5 → 0.49 is
the genuine numeric change stated verbatim in GPMĮ art. 20.

3–5. **Unchanged traps of increasing subtlety.** Maximum NPD: EUROMOD stores `8964#y`, the
law states €747/month — expected `747#m`, exercising the y↔m conversion — and 2025 brought
*no* change to a parameter that usually moves yearly (the lag-warning scenario: only the act
proves `unchanged` is right). The pension SIC rate is stored as a percent string; VSDĮ only delegates, the figure is in the
annual budget-indicators law XV-46 art. 3, and either citation is accepted. The child
benefit coefficient tests that the pipeline extracts the *legislated* quantity — the law
states benefits as coefficients of the basic social allowance (1.75 × BSA), so the euro
amount changes when the BSA nutarimas changes even though the legislated coefficient does not.

6. **The combine case.** The law says "60 average wages"; EUROMOD stores the bare 60 and
computes the euro cap as `$AMS × 60 / 12` — LT's counterpart of FR's PSS ×3/×4/×8 cases.

7–9. **The hard tier, each case marking a different capability.** MMA (€1,038): set by an
annual Government nutarimas, an instrument class the corpus did not hold when the case was
written. Basic pension (€298.45): the law states the indexation *formula*; the number is in the
annual budget-indicators law or indexation resolution. Pension age: the statute (I-549 art. 57)
states a step schedule (+4 months a year, reaching 65 in 2026), so the 2025 value must be
*derived* and the months converted to a decimal. The expected value is the law's 64 + 8/12 =
64.6667. EUROMOD stores 64.66, a truncation: the difference is kept as a real one, on the IE
27 382 / 27 383 precedent, so the case routes `changed`. Whether EUROMOD's convention should
be accepted instead is an open question for the economists
(`.scratch/eval-followups/`).

10. **The refusal case.** Municipal pre-school meal fees have no national legal source; the
curation overlay routes them `national_team`, and the case checks the pipeline honours it
(`national_team_source`, never `not_found`, never an overwrite proposal).

11. **The by-reference case.** EUROMOD holds `100%*$MMS`: the income point at which the higher
basic allowance starts being withdrawn. GPMĮ art. 20(1) sets it by reference (twelve times the
minimum monthly wage in force on 1 January), never as an amount. A `$`-reference routes
`derived` before retrieval, so the value leg is not scored: the case tests that the pipeline
recognises the formula and does not inline 1038.

## To revisit

Checked against the database on 8 Dec 2026. Each item needs a selection edit and a human
verification, not a document change.

- **Cases 7 and 8.** Government *nutarimai* and the 2025 budget-indicators law (XV-46) are now
  in the corpus. Locate the act stating the 2025 MMA, and the provision stating 298.45, then
  add the citations and drop `corpus_available: false`. The 8 Nov 2026 LT benchmark review
  found the basic pension in XV-46 art. 6.
- **Case 9.** The convention question above.
- **Entry notes.** Several notes in the selection still describe the September state ("1e-6
  tolerance", "nutarimai not ingested", "`scout.COUNTRY_SOURCES`"). They are text only and do
  not affect scoring.

## What LT adds to the FR set

A second bracket-schedule case with a band-count trap, coefficient-versus-euro extraction, a
derivation from a step schedule, two `no_corpus` cases each tied to a named improvement, a
`derived` by-reference threshold, and a ready-made `national_team_source` trap. The whole set
runs on Lithuanian-language evidence, which gives the per-language KPI split a non-French data
point.
