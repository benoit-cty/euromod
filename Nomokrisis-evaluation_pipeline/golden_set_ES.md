# ES golden set — selection and build guide

Spain's golden set: 17 cases for system year 2025 (as-of 2025-06-01). Twelve national
parameters in increasing pipeline difficulty, from the personal minimum (the happy path) up to
a value fixed by reference, a retroactive provision in force only from July, a budget-law
value, and two refusal cases, one of them with the *wrong* answer sitting in the corpus. Then
a regional tier of five (below).

The selection is the `curated` row for ES in `eval.golden_selections`; the built cases are in
`eval.golden_cases`. [golden_sources/es.json](golden_sources/es.json) is the seed fixture for a
fresh database (`import-golden`), identical to the row on 8 Dec 2026. This document is the
rationale.

## Why ES is built the IE/LT way

**The store has no OpenFisca corpus for Spain** (`params.external_corpora` holds only
openfisca-france), so there is no corpus drafter: the expected values in the selection are
hand-curated from the ingested acts, each located in the corpus at `as_of` 2025-06-01 before
being written down, and a drafted case stays `verified: false` until a human confirms it
(`nomokrisis-eval verify <id>`, or the UI's Golden set tab; the reviewer is the database
login). The Country Report (`Nomotheca-RAG/country_reports/Y16/ES_Y16.md`, *Main policy
changes between 2024-2025*) was used to find where 2025 moved; it is context, never evidence.

The selection was written on 8 September 2026 against six acts ingested from the BOE
`legislacion-consolidada` API: LIRPF (Ley 35/2006, `BOE-A-2006-20764`), RIRPF, LGSS (RDL
8/2015, `BOE-A-2015-11724`), Ley IMV (19/2021, `BOE-A-2021-21007`), SMI RD 87/2025 and DL
1/2011 Galicia. BOE versions **per provision** with `fecha_vigencia`, the closest native fit to
`legal_unit_versions` of any pilot country. The corpus is much larger now (see
`Nomotheca-RAG/Spain_sources_analysis.md`); on 8 Dec 2026 it holds, among others, the budget
law Ley 31/2022 (`BOE-A-2022-22128`), Real Decreto-ley 1/2025 (`BOE-A-2025-1560`) and 537
instruments under the regional child jurisdictions. Some expectations predate that, see
"To revisit".

## Build procedure

The selection row is the source. Edit it through a file, never the case rows:

```bash
uv run nomokrisis-eval selection-export ES --out /tmp/es.json
#   ... edit, then:
uv run nomokrisis-eval selection-import /tmp/es.json
uv run nomokrisis-eval build-curated-dataset --country ES --year 2025 --as-of 2025-06-01
uv run nomokrisis-eval verify <case-id>          # the freeze gate: a run counts verified cases only
uv run nomokrisis-eval run --as-of 2025-06-01 --model mock/extractor --country ES   # smoke, no model call
```

`--as-of 2025-06-01` keeps the existing case ids (`es_<id>_2025-06-01`); the default anchor is
1 July. No LLM takes part in drafting. The savings-scale case names its parameter by group
(`ES:tin_cons_es:tin_capinc_schedule`).

The parameter store must hold the ES export with its overlay applied, in that order
(`nomoscope-workflow ingest-params ../../extracted_parameters/enriched/ES.enriched.json`, then
`curate-params curation/ES.curation.yaml`, from the pipeline folder).

### Things to know when editing the selection

- **Curation**: `curation/ES.curation.yaml` flags `$SMI2` (deliberately frozen at 2018), the
  `xcc_es` family (regional dining fees) and the `$tco_t_*` implicit consumption-tax rates
  `national_team`. It has no `temporal_basis` section: every ES parameter is `in_force` (the
  IRPF *período impositivo* is the calendar year).
- **The general PIT scale cannot be a case**: the export's `$tin_rate1..7` hold `'n/a'`
  ("rates approved in July: applied retroactively"), so `ES:tin_cons_es:tin_schedule`
  assembles thresholds with no rates. The savings scale stands in for it.
- **The savings-scale group is one band short**: the groups block defines
  `tin_capinc_schedule` from `natrate1-4` / `lim1-3` although `$tin_capinc_natrate5` (0.15,
  2025) and `$tin_capinc_lim4` (300 000, 2023) exist in the same export. Case 8 expects the
  law's five bands and therefore routes `changed`: a finding about the group definition.
- **Effect date ≠ in-force date**: BOE's `fecha_vigencia` is legal entry into force
  (savings scale `[2024-12-22,)`, work credit `[2025-07-26,)`), while both apply "con
  efectos desde el 1 de enero de 2025". `expected_valid_from` is the effect date, stated in
  prose in the amendment trail at the end of each version.
- **No stale scalar in the 2025 export**: when the set was written, every corpus-verifiable
  2025 value EUROMOD holds matched the law (the new 15 % band, the 0.13-point MEI, the 340 €
  credit, the 5 550 € minimum). The two `changed` routings in the set are an 8-cent rounding
  (case 5) and the stale group definition (case 8). A stale-scalar `changed` case is available
  the moment the set is drafted for `--year 2026` against this export: LIRPF DA 61.ª's 2026
  version (from 2026-02-20) raises the work credit to 590,89 €.
- **The Ley IMV citations carry a non-breaking space** (`Ley IMV Artículo 13`, bytes
  `c2a0`), the LIRPF and LGSS ones a plain space. `citation_matches` is one-way containment,
  so the selection spells the IMV citation with the NBSP; a plain-space copy silently scores
  citation 0 % on that case. Check bytes, not eyes, when adding an IMV citation.
- **State share vs total**: LIRPF art. 63/66 state the state half of the PIT scales,
  art. 74/76 the regional half; EUROMOD's `*_natrate*` hold the state half and
  `*_ratrate*`/`*_totrate*` the sum. Art. 66.2 (residents abroad) carries the full 30 %,
  the near-miss citation. Every rate entry says which quantity it holds.

## The 12 cases

| # | Target | 2025 value | Difficulty | Expected routing | Source |
|---|--------|-----------|------------|------------------|--------|
| 1 | `$tin_perall_amt1` | 5 550 €/y | verbatim (EASY) | unchanged | LIRPF art. 57 |
| 2 | `$tin_capinc_natrate5` | 15 % (state half, new band) | verbatim (EASY-MEDIUM) | unchanged | LIRPF art. 66 |
| 3 | `$tscft_ee_rate4` | 0.13 points (MEI, worker) | verbatim + `unit_conversion` (MEDIUM) | unchanged | LGSS DT 43.ª |
| 4 | `$tin_capinc_ratrate5` | 30 % (= 15 + 15) | combine (MEDIUM-HARD) | unchanged | LIRPF art. 66 + art. 76 |
| 5 | `bsa00_es/$bsa00_amt` | **7 905,80** €/y (law) vs 7 905,72 (EUROMOD) | combine + `cross_instrument` (HARD) | changed | Ley IMV art. 13 or RDL 1/2025 art. 65 |
| 6 | `$tscft_ee_rate5` | 0.15 % (= 0.92 % × 4.70/28.30) | derive + `cross_instrument` (HARD) | unchanged | LGSS art. 19 bis, DT 42.ª or Orden PJC/178/2025 art. 4 |
| 7 | `$tscag_ee_rate5` | `$tscft_ee_rate5` | derive | derived | LGSS art. 19 bis |
| 8 | group `ES:tin_cons_es:tin_capinc_schedule` | 5 bands 9,5 … 15 % | table | changed (group has 4) | LIRPF art. 66 |
| 9 | `$tin_wkintc_amt` | 340 €/y | verbatim + `budget_act_window` (HARD) | unchanged | LIRPF DA 61.ª (version from 2025-07-26) |
| 10 | `$IPREM` | 600 €/m | `corpus_available: false` | unchanged | none listed (Ley 31/2022 DA 90.ª, prorogued) |
| 11 | `$SMI2` | 735,90 (frozen 2018) vs 1 184 in the corpus | IMPOSSIBLE by design | national_team_source | none (RD 87/2025 is the trap) |
| 12 | `xcc_es/$xcc_amt` | 96 €/m | IMPOSSIBLE by design | national_team_source | none (regional calls) |

Rationale per tier:

1–3. **The happy path and two traps of increasing subtlety.** The personal minimum is one
ingested article, one literal amount, unchanged since 2015. The 15 % savings band is new for
2025 and EUROMOD already carries it — a correct pipeline re-confirms it with a citation
rather than inferring a change, and must return the *state* half (art. 66.1), not the 30 %
that sits in the same article's paragraph 2 or in the Country Report. The MEI worker share
is stated as `0,13 puntos porcentuales` inside a 2023-2050 year table: pick the row, read
points as a fraction.

4–5. **The combine rung.** The total savings rate is nowhere stated for residents: it is the
sum of the state scale (art. 66) and the regional scale (art. 76), both in the same act, so
`difficulty: combine` is set explicitly (the label drafter counts instruments, not
provisions). The IMV guaranteed income is fixed by reference — 100 % of the annual
non-contributory pension — and the euro amount lives in the revalorisation instrument (Real
Decreto-ley 1/2025 art. 65, accepted as a citation since it was ingested): the FR `$PSS * 4`
shape without a `$`. EUROMOD's value is 8 cents below the law's (a monthly figure truncated then
annualised); on the IE 27 382/27 383 precedent the law's value is golden and the difference
goes to the economists team.

6–7. **The first scorable `derive` case in any country, and its `derived` sibling.** The
solidarity contribution is new for 2025; LGSS art. 19 bis gives the rule (split in the same
proportion as contingencias comunes), DT 42.ª the 2025 total for the first band (0,92 %),
and nothing states the worker's 0,15 %: it is `0.92 × 4.70 / 28.30`, rounded as the
Tesorería publishes it. The agricultural-regime copy is stored as `$tscft_ee_rate5` and pins
the `derived` short-circuit exactly as FR's `$csg_red_thres` does.

8. **The table.** The state savings scale, assembled from the export's own groups block —
which is one band short of the law. Expecting the law's five bands makes the case route
`changed` today and `unchanged` once the group definition is fixed, while continuing to
test every-bracket-right either way.

9–10. **The hard tier, each case marking a different capability.** The 340 € work credit is
verbatim in the corpus but in a provision *added in July 2025 with effect from 1 January*: at
`as_of` 2025-06-01 no version is in force, so point-in-time retrieval alone cannot see it.
This is the `budget_act_window` hazard made concrete. The pipeline now also retrieves versions
that start later in the system year ("a system year is the whole year"), which is what this
case measures. The IPREM is the LPGE-prorogation trap: fixed by Ley 31/2022 and unchanged since
because no budget law passed, referenced by the LGSS but stated by no act the corpus held when
the case was written.

11–12. **The refusal cases.** `$SMI2` is the sharper of the two: RD 87/2025 art. 1 *is* in
the corpus and says 1 184 €/month, so a pipeline that ignores `source_type` will confidently
propose "correcting" a constant that is frozen at 735,90 on purpose. The school dining fee
has no national source at all (LT's `xcc_amt1` counterpart). Both are routed by the new
overlay; correct behaviour is `national_team_source`, never `not_found`, never a proposal.

## The regional tier (5 cases, ADR 0003)

Spain's autonomous communities set the `bsarg_es` / `bchrg_es` / regional-IRPF amounts in
their own law. Their acts are now ingested under **child jurisdictions** (`ES-GA`, `ES-CN`,
… — `countries/es/regions.py`, migration 0002) and a regional parameter's run retrieves over
the scope `[ES, ES-<region>]`, the region read off the NUTS-2 digits in the constant's name
(`$bsarg_rg24_*` → `ES24` → `ES-AR`). These five cases exercise a difficulty no national case
reaches: **correct-looking evidence exists in a sibling document that must not be cited**, and
the verbatim-extract check cannot tell — the quote is real, only the region is wrong.

When the tier was written (8 Sep 2026) BOE's consolidated API gave the communities'
*framework* laws (15 ingested then) but none of the annual budget laws that carry the 2025
amounts, so four of the five cases were written as refusal cases with the trap in the corpus,
and only the regional IRPF one as a positive. The coverage measurement is
[.scratch/es-regional-law/boe-regional-coverage.md](../.scratch/es-regional-law/boe-regional-coverage.md).

| # | Case | Region / scope | Expected | Why |
|---|---|---|---|---|
| 13 | `tin_rg11_rate1` | Galicia `[ES, ES-GA]` | 0.09, cites `DL 1/2011 Galicia Artículo 4` | The regional happy path: '12.985,35 \| 9,00 %' in art. 4. Before ADR 0003 that article ranked in the FTS top-10 for the *national* personal minimum — the false positive the scoping removes. |
| 14 | `bsarg_rg24_basic_amt` | Aragón `[ES, ES-AR]` | `not_found` | 802 €/month comes from DL 1/2025 (published, not consolidated). Trap outside the scope: Asturias/Canarias/Balears laws. Trap **inside** it: Aragón's own Ley 3/2021 art. 4 still says 522 € (2021) — the first real run proposed exactly that, with a valid extract. |
| 15 | `bsarg_rg63_basic_amt` | Ceuta `[ES, ES-CE]` | `not_found` | 600 €/month by city reglamento (BOCCE); no BOE form of any kind. The regional IPREM: measures coverage, not the model. |
| 16 | `bsarg_rg53_amt1` | Illes Balears `[ES, ES-IB]` | `not_found` | 733,60 €/month — the **same figure as Canarias**; Ley 5/2016 in scope states the 2016 amount (429,20). |
| 17 | `bsarg_rg70_amt1` | Canarias `[ES, ES-CN]` | `not_found` | 733,60 €/month, identical to Balears; Ley 5/2022 defers the amount to the budget law, Ley 1/2007 states a 130,41 floor. |

Conventions specific to this tier:

- **`not_found` is stated with `expected_value: null`**, not with the EUROMOD value plus
  `corpus_available: false` as the IPREM case does. A run that borrows a neighbour's (or a
  stale own-law) amount must score as a *routing* failure, which it only can if the case
  expects an abstention. The EUROMOD value is in the entry's note for when the case is turned into a positive.
- **Hazard `sibling_region`** marks the cases where a near-identical amount sits in another
  community's act in the corpus (14, 16, 17). Once they are positives the pair 16/17 must each cite
  *its own* act: an identical value with the neighbour's citation is a failure.
- **Citations are region-qualified** as `legal_units.citation` stores them, and BOE unit titles
  carry a non-breaking space before the number (`Ley 3/2021 Asturias Artículo\u00a014`); the
  Galicia decree's do not (`DL 1/2011 Galicia Artículo 4`). Check bytes before relying on one.
- The **positive case needs the regional chunks embedded**: submit an `embed` job after any
  regional ingest (`nomergon submit embed --wait`), or the vector leg is blind to them.

## To revisit

Checked against the database on 8 Dec 2026. Each item needs a selection edit and a human
verification, not a document change.

- **Case 10 (IPREM).** Ley 31/2022 (`BOE-A-2022-22128`) is now in the corpus. Locate DA 90.ª,
  add the citation and drop `corpus_available: false`.
- **Cases 14, 16, 17.** The corpus now holds Aragón's Decreto-ley 1/2025
  (`BOE-A-2025-12536`) and the budget laws `BOE-A-2025-3124` (Asturias), `BOE-A-2025-940`
  (País Vasco), `BOE-A-2025-5524` (Madrid) and `BOE-A-2023-5961` (Canarias). Turning the
  `not_found` cases into positives is tracked in `.scratch/es-regional-law/` (issue 12).
- **Case 15 (Ceuta).** Still set by a city reglamento with no BOE form.

## What ES adds to the other sets

The first `derive` case whose arithmetic can be checked against ingested text (case 6); a
state-versus-total rate trap with the wrong answer in the same article (2, 4); a retroactive
provision that point-in-time retrieval cannot see (9); a refusal case where the corpus offers
a confident wrong value (11); a by-reference value whose base is in another instrument (5); a
bracket-schedule case that doubles as a group-definition check (8); and the regional tier,
where correct-looking evidence sits in a sibling community's act.
