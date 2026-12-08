# Matching `extracted_parameters/FR.policy.json` ↔ EUROMOD Country Report FR (Y16, 2022–2025)

Purpose: map the 702 machine-extracted FR parameters to the sections of `Nomotheca-RAG/country_reports/Y16_CR_FR.pdf` (companion extraction: [Y16_CR_FR.md](Y16_CR_FR.md)), to decide **what the RAG must ingest** and **how to build the evaluation pipeline** (see [docs/00_project-overview.md](../../docs/00_project-overview.md), Activities 2 & 4).

**Status: a study of the first extraction, kept for its value conventions (§1.1–§1.2, cited by the code) and the sheet-to-report map (§2).** It describes `extracted_parameters/FR.policy.json` (702 parameters). The pipeline no longer reads that file. It reads the parameter store, loaded from `extracted_parameters/enriched/FR.enriched.json` (720 parameters, 16 groups) and `extracted_parameters/curated/FR.in_function.json`. What changed since the study:

- The income-tax schedule is a group (`FR:tinkt_fr:tin_schedule`) and the CDHR parameters come from `FR.in_function.json`, so both gaps of §2.3 are closed.
- Units are curated in `Nomoscope-agentic-workflow/pipeline/curation/FR.curation.yaml` (rates are `/1`), so the unit noise of §1.2 is corrected in the store.
- The Country Report is ingested as context and is never evidence or ground truth. Golden cases are verified against the legislation.
- An "FYA" amount is proposed as the amount in force, never averaged.
- The per-parameter inventory (former §4) was removed. Query `params.parameters` for the current list.

---

## 1. Anatomy of `FR.policy.json`

Top level: a JSON **array of 702 parameter objects**, each `{information, values}`.

- `information.model_target` — URI of the form `euromod://FR/<policy_sheet>/def_const/$<ConstantName>` (e.g. `euromod://FR/SetDefault_fr/def_const/$MinWage`). **All 702 targets are `def_const`**: the extraction covers only *named constants* defined in DefConst functions of the FR model (EUROMOD master J2.19), not in-function scalar parameters.
- `information` also carries: `value_type` (always `scalar`), `unit`, `label.en` / `short_label` / `description` / `explanation.en` (EUROMOD function-group name), `last_confirmed_valid_on` (always null), and a `classification` block (`category` always `policy`, produced by a `haiku` classifier).
- `values[]` — a validity-dated time series: `value`, `valid_from`, `valid_to` (null = open-ended), plus empty provenance slots (`legal_status`, `source_type`, `official_journal_date`, `references`) and a `lineage` block (`proposed_by: pipeline`, `model: euromod-connector:EUROMOD_MASTER_VERSION_J2.19`, `model_answer` with the raw EUROMOD string, `review_status: pending`).

### 1.1 Value conventions (EUROMOD period suffixes)

`model_answer` strings carry a **period suffix** defining the time basis; the period can take on the following values:

| Suffix | Meaning | Conversion to monthly |
|---|---|---|
| `#m` | monthly | no conversion |
| `#y` | yearly | divided by 12 (more precisely multiplied by 0.0833333333333333) |
| `#q` | quarterly | divided by 3 (more precisely multiplied by 0.3333333333333333) |
| `#w` | weekly | multiplied by 4.34 (= 365/12/7) |
| `#d` | daily | multiplied by 30.5 |
| `#l` | labour day | multiplied by 21.73 |
| `#s` | labour day in a six-days week | multiplied by 26.07 |
| `#c` | capital | no conversion |

### 1.2 Value quirks the pipelines must handle

- **530 of 702 parameters have at least one formula-string value**, not a plain number. Two kinds:
  - **FYA (financial-year averaging) formulas** when legislation changes mid-year, e.g. `$MinWage` 2024 = `(1766.92*10+1801.80*2)/12#m` (SMIC raised in November). ⇒ *the EUROMOD stored value is a weighted average that never appears verbatim in any legal text* — an evaluation pipeline comparing "RAG-retrieved legal value" to "EUROMOD value" must reconstruct the averaging, not string-match.
  - **Cross-references to other constants**, e.g. `$csg_red_thres = $PSS * 4`, `$tsc_group2_lim = 3 × monthly PSS`. ⇒ parameters form a dependency graph, not a flat list.
- **Provenance is empty everywhere**: `references: []` on all 702 × all value rows, `review_status: pending`, classification confidence from a Haiku pass. ⇒ *filling `references` / `official_journal_date` with RAG-retrieved citations is exactly the value-add of the project, and `review_status` is the hook for the validation UI.*
- **Unit metadata is unreliable**: pure rates are stored with `unit: "currency"` (e.g. `$bho_Tf_rate1 = 0.0283`, CSG rates). Distribution: 544 `currency`, 74 `currency/month`, 68 `currency/year`, 8 `currency/day`, 3 `/1`, 5 null.
- **Labels are uneven**: some are real definitions, many are maintenance notes (e.g. 16 housing-benefit rent limits all labelled "FYA: annual increase takes place in July 2022 and October2023"), some empty. Sheet + constant name is often more informative than the label.
- **Cohort-split constants**: PAJE (`bchyc_fr`, 38 params) keeps three parallel parameter sets by child's birth date (before 04.2014 / 04.2014–03.2018 / after 04.2018); older cohorts' series end in 2018/2023 with latest value `n/a`.

### 1.3 Temporal coverage

| Statistic | Count |
|---|---|
| Parameters (all `def_const`, all scalar, all classified `policy`) | 702 |
| With a value row starting in 2025 | 183 |
| With a value row starting in 2024 | 186 |
| Last value row is open-ended (`valid_to: null`) | 471 |
| Series closed (`valid_to` set on last row — abolished or hard-dated) | 231 (of which all 229 `tco_fr` excises) |
| Last change before 2020 (stable constants or dormant/legacy) | 448 |

Only ~26 % of constants actually moved in 2025 — the yearly update workload is concentrated in the indexed instruments (housing benefit, PAJE/family benefits, RSA, Prime d'activité, income-tax thresholds, SMIC, PSS).

---

## 2. Sheet-by-sheet match to the Country Report

Columns: parameters in JSON / of which with a 2025 value; CR pages refer to Y16_CR_FR.pdf.

### 2.1 Benefits

| JSON policy sheet | Params | 2025 | Instrument | CR section (pages) |
|---|---|---|---|---|
| `bch00_fr` | 11 | 10 | Allocation familiale (AF), `bch00_s` | §2.5.1 (p27–31) |
| `bchyc_fr` | 38 | 16 | PAJE allocation de base, `bchyc_s` (cohort-split income limits) | §2.5.2.1 (p32–35) |
| `bchba_fr` | 2 | 1 | Prime de naissance (PAJE), `bchba_s` | §2.5.2.2 (p35–36) |
| `bchcc_fr` | 8 | 4 | PreParE, `bchcc_s` | §2.5.2.3 (p37–38) |
| `bched_fr` | 7 | 7 | Allocation de rentrée scolaire (ARS), `bched_s` | §2.5.3 (p39–40) |
| `bchor_fr` | 2 | 2 | Allocation de soutien familial (ASF), `bchor_s` | §2.5.4 (p40–41) |
| `bchlg_fr` | 9 | 9 | Complément familial (CF), `bchlg_s` | §2.5.5 (p42–43) |
| `bchlp_fr` | 7 | 0 | "Family minimum" amounts (lone-parent guarantee, ex-API) | no own CR section; feeds RSA §2.5.8 |
| `bdi_fr` | 7 | 3 | Allocation aux adultes handicapés (AAH), `bdi_s` | §2.5.6 (p44–46) |
| `bsa00_fr` | 20 | 15 | RSA, `bsa00_s` | §2.5.8 (p48–53) |
| `bsawk_fr` | 14 | 12 | Prime d'activité, `bsawk_s` | §2.5.9 (p54–57) |
| `bsaeccm_fr` | 2 | 0 | Covid exceptional solidarity aid (lump sums per TU/child) | §2.8 (extraordinary measures) |
| `bhoey_fr` | 20 | 0 | Chèque énergie, `bhoey_s` | §2.5.10 (p58–60) |
| `bsaoa_fr` | 2 | 2 | ASPA (minimum vieillesse), `bsaoa_s` | §2.5.11 (p60–61) |
| `bhotn_fr` | 43 | 29 | Housing benefits APL/AL, `bhotn_s` (R0, rent ceilings by zone, participation rates) | §2.5.12 (p61–69) |
| `bunmt_fr` | 6 | 0 | Allocation de solidarité spécifique (ASS), `bunmt_s` | §2.5.14 (p74–77) |
| `sickcomp_fr` | 18 | 18 | Sickness benefit qualifying periods/caps, `bhl` | §2.5.15.2 (p78–80) |
| `bmact_fr` | 2 | 0 | Maternity/paternity daily min/max, `bmact_s`/`bpact_s` | §2.5.15.3–5 (p80–83) |

### 2.2 Contributions & taxes

| JSON policy sheet | Params | 2025 | Instrument | CR section (pages) |
|---|---|---|---|---|
| `SetDefault_fr` | 2 | 2 | SMIC (monthly + hourly) | §1.1, used throughout |
| `ConstDef_fr` | 25 | 11 | Cross-cutting constants: `$PSS`, retirement ages, SIC bracket limits (`$tsc_group*`), **unemployment-insurance ARE `$UB_*`** (rates 40.4 %/57 %, floors, qualifying periods), ASS daily amount, **Covid wage compensation `$mc_*`**, overtime exemption limit | §2.6.1 (PSS), §2.5.13 ARE (p69–74), §2.8.1–2 Covid (p111–121) |
| `tscee_fr` | 16 | 0 | Employee SIC rates/ceilings, `tscee_s` | §2.6.1 (p84–86) |
| `tscer_fr` | 29 | 3 | Employer SIC incl. Réduction générale (Fillon), `tscer_s` | §2.6.2 (p86–91) |
| `tscse_fr` | 29 | 0 | Self-employed SIC, `tscse_s` | §2.6.3 (p92–94) |
| `tscxc_fr` | 8 | 0 | CSG rates, `tscxc_s` (RFR exemption thresholds sit in `tinty_fr` as `$tscxc_thres*`) | §2.6.4 (p94–96) |
| `tscdf_fr` | 1 | 0 | CRDS rate (0.5 %), `tscdf_s` | §2.6.5 (p97) |
| `tsckt_fr` | 4 | 0 | Social levies on capital income, `tsckt_s` | §2.6.6 (p97–98) |
| `tinty_fr` | 33 | 17 | Net-taxable-income parameters: 10 % deduction min/max, old-age/disabled allowances, pension deduction, CSG deductible shares, CSG RFR thresholds | §2.7.3–2.7.4 (p99–102) + §2.6.4 |
| `tinkt_fr` | 21 | 12 | Décote parameters + capital-income taxation (PFU) | §2.7.5 (p104–106), §2.7.4.6 (p102–104) |
| `tin_fr` | 5 | 0 | Contribution exceptionnelle sur les hauts revenus (CEHR) | §2.7.5 |
| `tintcot_fr` | 11 | 0 | Monetary tax credits/reductions (childcare cap, education deductions…) | §2.7.6 (p106–110) |
| `tintcee_fr` | 8 | 0 | Prime pour l'emploi (PPE) — **abolished 2016**, legacy | historical only |
| `xcc_fr` | 16 | 10 | Net childcare cost extension (hourly limits, 50 % credit) | §2.4 policy extensions (p25–26), §2.7.6 |
| `binps_fr` | 14 | 0 | 2023 purchasing-power bonus for public servants, `binps_s` | §2.8.4 (p122–123) |
| `tco_fr` | 229 | 0* | Consumption taxes: `$tco_v_*` VAT rates (13), `$tco_a_*` ad-valorem excises (17), `$tco_t_*` specific excises (198), COICOP-coded | §2.9 (p123–130) |
| `twl_fr` | 16 | 0 | Wealth tax brackets/rates (ISF) | §1.4 mention only (not simulated for 2022–25) |
| `trewl_fr` | 10 | 0 | Real-estate wealth tax (IFI) brackets | §1.4 mention only |
| `tpr_fr` | 7 | 0 | Property/housing tax rates & exemption thresholds (taxe d'habitation) | §1.4 mention only |

\* all 229 `tco_fr` series are hard-dated (`valid_to` set) rather than open-ended — a different maintenance convention from every other sheet.

### 2.3 In the CR but ABSENT from the JSON (extraction gaps)

These need either a second extraction pass (non-`def_const` parameters) or explicit exclusion from scope:

| Missing | CR section | Why it matters |
|---|---|---|
| **IRPP progressive schedule** (bracket thresholds + rates 11/30/41/45 %) — *since delivered as a group* | §2.7.5 (p104) | *The* headline yearly-updated parameter set; lives in a `SchedCalc`/in-function definition, not `def_const`. No `$tin` bracket constants exist (only wealth-tax `$twl_bracket*`). |
| **Quotient familial ceilings** (plafonnement) | §2.7.4.4 (p101) | Yearly-indexed, politically salient. |
| **BMAF** (base mensuelle des allocations familiales) | §2.5 intro | Most family-benefit amounts are legally defined as % of BMAF; the JSON stores only the resulting € amounts. A legislation-RAG will find BMAF percentages, not €. |
| Allocation veuvage (`bsuwd_s`) | §2.5.7 (p46–47) | No `bsuwd_fr` constants at all (the model has a `bsuwd_fr` policy switch, off in baseline — benefit taken from data). |
| **CDHR** — 2025 20 % minimum tax on high incomes (`tinto01_s`) — *since curated in `FR.in_function.json`* | §2.7.5 | `tin_fr` covers only the CEHR (`$tinto_*`); the new 2025 CDHR (taper 250k–330k / 500k–660k) has no constants. |
| Unemployment insurance ARE — full parameter set | §2.5.13 | Only 7 `$UB_*` constants in `ConstDef_fr`; SJR rules, dégressivité, ceilings not present as constants. |
| Covid wage compensation details (`bwkmcee_s`, `bwkmcse_s`, `bseec_s`) | §2.8.1–2 | Only averaged `$mc_*` constants. |
| Indemnité inflation (`binxp_s`) | §2.8.3 | Absent. |
| Uprating factors (Annex 1) | p157–162 | Non-legislative (statistical indices); out of `def_const` scope but required by the update workflow. |

### 2.4 In the JSON but not (or barely) in the CR

- `twl_fr` / `trewl_fr` / `tpr_fr` (wealth & property taxes) — mentioned in CR §1.4 as *not simulated*; their constants are dormant (last values 2006–2018).
- `tintcee_fr` (PPE) — abolished instrument, historical series only.
- `bchlp_fr` family-minimum amounts — used inside RSA/ASF logic, no dedicated CR section.

---

## 3. Implications

### For RAG ingestion (Activity 2)

1. **The CR itself is a prime ingestion target**: it is the only document that links EUROMOD constant names ↔ French legal concepts ↔ values per year, with per-instrument "EUROMOD modelling" caveats. Chunk it by instrument section (§2.5.x / §2.6.x / §2.7.x), keeping tables intact.
2. **Legislation retrieval must be dependency- and period-aware**: values in law are often % of BMAF, % of PSS, or mid-year-dated (⇒ FYA averaging); a retrieved "legal value" rarely equals the stored EUROMOD value verbatim.
3. **Prioritise the ~186 parameters that actually change yearly** (housing, family, RSA/PA, tax thresholds, SMIC/PSS) — that is the recurring update workload; excises (`tco_fr`, 229 hard-dated series) are a distinct bulk-update problem with COICOP keys.
4. The empty `references[]` slots define the **output contract**: for each value row, the pipeline should propose `references` (legal citation ids), `official_journal_date`, `legal_status`, feeding `lineage.review_status` for the validation UI.

### For the evaluation pipeline (Activity 4)

1. **Ground truth**: the study proposed the CR tables (2022–2025 values per instrument) as a golden set. This was not retained: the CR describes the model, so it is context only (see point 6). Golden cases are rows of `eval.*`, verified against the legislation.
2. **Match metric must be value-equivalence, not string equality**: evaluate after (a) period-suffix normalisation (§1.1 table), (b) FYA-formula evaluation, (c) constant-reference resolution (`$PSS * 4`).
3. **Negative/abstention cases**: dormant sheets (`twl`, `tpr`, `tintcee`) and cohort-closed series (`bchyc` pre-2018 cohorts) test that the agent does *not* propose updates for dead parameters.
4. **Known-gap cases** (§2.3) test scope-detection: the agent should flag "parameter not in extraction" rather than hallucinate a target.
5. Unit/label noise (§1.2) means the eval should key on `model_target`, never on labels.
6. **The CR is not infallible ground truth**: the Y16 FR report contains at least one internal inconsistency (Table 2.3 SMIC/PSS uprating percentages vs. the narrative text — both recorded in [Y16_CR_FR.md](Y16_CR_FR.md) §1). Golden-set values should be cross-checked against a second source (legislation or admin publications) before being frozen.
7. **Not all "policy" constants are legislative**: e.g. `$bsa00_BTA_rate` (RSA 20 % non-take-up) is a behavioural calibration, and the `$mc_yse_*` Covid constants come from official *statistics*, not law. The eval taxonomy needs a provenance class (legislation / admin statistic / calibration) so the RAG is only scored on what legislation can actually answer.
