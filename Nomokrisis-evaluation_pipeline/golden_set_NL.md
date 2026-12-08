# NL golden set — selection and build guide

The Netherlands' golden set: 15 cases for system year 2025 (as-of 2025-06-01), in increasing
pipeline difficulty, from the second Box 1 threshold (the happy path) up to a threshold whose
base is the minimum wage in another act, a cost-sharing norm whose statutory formula is an
image, the minimum wage and the AOW premium rate themselves, a `$`-reference and a
national-team assumption.

The selection is the `curated` row for NL in `eval.golden_selections`; the built cases are in
`eval.golden_cases`. [golden_sources/nl.json](golden_sources/nl.json) is the seed fixture for a
fresh database (`import-golden`), identical to the row on 8 Dec 2026. This document is the
rationale.

## Why NL is built the IE/LT/ES way

**The store has no OpenFisca corpus for the Netherlands** (`params.external_corpora` holds
only openfisca-france), so there is no corpus drafter: the expected values in the selection
are hand-curated from the ingested acts, each located in the corpus at `as_of` 2025-06-01
before being written down, and a drafted case stays `verified: false` until a human confirms
it (`nomokrisis-eval verify <id>`, or the UI's Golden set tab; the reviewer is the database
login). The Country Report (`Nomotheca-RAG/country_reports/Y16/NL_Y16.md`, *Main policy
changes between 2024 and 2025*) was used to find where 2025 moved; it is context, never
evidence. For NL it is also the source of the set's sharpest trap (the 35.82 % combined rate,
see case 2).

The selection was written on 8 September 2026 against fourteen acts ingested from the KOOP
BWB repository: Wet IB 2001 (`BWBR0011353`), Wet LB 1964, AWIR, Wet op de zorgtoeslag, Wet op
de huurtoeslag, WKB, AKW, Participatiewet, AOW, Wet kinderopvang, WW, Wfsv, Anw, Wazo. Three
things have changed since (checked on 8 Dec 2026; see
`Nomotheca-RAG/Netherlands_sources_analysis.md`):

- The corpus is much larger: 82 acts, 108 ministerial regulations and 31 AMvBs, including the
  Wet minimumloon (`BWBR0002638`), the Zorgverzekeringswet and the annual *Regeling
  premiepercentages*.
- The adapter samples one *toestand* per policy date on 1 January **and 1 July**, so the
  semi-annual indexation versions are in the corpus (165 NL versions start on 2025-07-01).
- Part of the corpus is translated (3 307 English texts for 23 859 Dutch).

Some expectations predate that, see "To revisit".

## Build procedure

The selection row is the source. Edit it through a file, never the case rows:

```bash
uv run nomokrisis-eval selection-export NL --out /tmp/nl.json
#   ... edit, then:
uv run nomokrisis-eval selection-import /tmp/nl.json
uv run nomokrisis-eval build-curated-dataset --country NL --year 2025 --as-of 2025-06-01
uv run nomokrisis-eval verify <case-id>          # the freeze gate: a run counts verified cases only
uv run nomokrisis-eval run --as-of 2025-06-01 --model mock/extractor --country NL   # smoke, no model call
```

`--as-of 2025-06-01` keeps the existing case ids (`nl_<id>_2025-06-01`); the default anchor is
1 July. No LLM takes part in drafting.

The parameter store must hold the NL export with its overlay applied, in that order
(`nomoscope-workflow ingest-params ../../extracted_parameters/enriched/NL.enriched.json`, then
`curate-params curation/NL.curation.yaml`, from the pipeline folder).

### Things to know when editing the selection

- **Curation**: `curation/NL.curation.yaml` flags `$xcc_amt` (assumed weekly childcare cost)
  and the per-COICOP `$tco_t_*` implicit consumption-tax rates `national_team`, and curates
  the rate parameters the export delivers as `/100` to `/1` (their values are percent
  literals, exactly like their `/1` siblings; the proposal prompt's percent normalisation and
  the critique's range check key on `/1`). Every NL parameter is `in_force`. `$tin_br1` holds
  the statutory tax component (8,17 %); the premiums are modelled in `peoplesic_nl`, so no
  combined-rate constant exists to flag.
- **No `table` case yet.** `paramdb.load_group_record` now reads the percent literals
  (`NL:tin_nl:tin_b_schedule` assembles rates 0.0817 / 0.3748 / 0.495 for 2025), but the
  second band's threshold comes out as 0.0. The scalar cases 1–4 stand in for the Box 1
  schedule until the group definition is checked against art. 2.10's table.
- **Mid-year indexation.** EUROMOD holds the 1 January value of the WML, AKW, bijstandsnormen,
  AOW and Anw, so the cases are right as drafted (hazard `mid_year_change` on cases 6, 10, 11,
  12). The 1 July versions are now in the corpus, so a run can see that the value changes
  during the year.
- **A formula can be an image.** Participatiewet art. 22a's kostendelersnorm formula
  `((40 % + A × 30 %) / A) × B` is not text in the BWB source: the chunk reads "is de norm
  per kalendermaand voor de belanghebbende: [formule als afbeelding: 256403.png] Hierbij
  staat: • A voor …". Case 11 measures this: no extract can quote the formula.
- **Derived ratios.** Case 8 expects EUROMOD's four-decimal 1.2143 for a quotient the law
  gives as two amounts (347,83 / 286,45 = 1.214278…). The scorer's tolerance is float noise
  only (`_REL_TOL = 1e-9`); the pipeline's derivation check rounds a verified derivation like
  the value EUROMOD holds (`derivation._round_like_held`), which is what makes this case
  passable.
- **No stale scalar in the 2025 export**: when the set was written, every corpus-verifiable
  2025 value EUROMOD holds matched the law (the three-band schedule, 3.068 / 5.599 / 2.035
  credits, the 2.470 zelfstandigenaftrek, 12,7 % MKB-vrijstelling, the 1.330.000 villa
  threshold, 286,45 AKW, 1.922,07 Participatiewet, 2.511 / 703 / 936 / 3.389 / 7,10 % WKB). So
  the set has zero `changed` routings, on purpose. A `changed` case is available the moment
  the set is drafted for `--year 2026` against this export: the corpus holds the 2026 versions
  of Wet IB 2001 art. 2.10 and art. 8.11 (8,324 % / € 996 / € 11.965).
- **Dutch pinpoints.** `labels.instrument_of` recognises `artikel` and `artículo` after the
  comma, so "WKB, artikel 1" and "WKB, artikel 2" count as one instrument. The explicit labels
  on cases 8–10 stay in the selection so a reviewer sees why.

## EUROMOD-side findings

For the economists team; none of them is ground truth.

- four `bsanet_nl` values carry a stray space inside the number
  (`$bsa_single_lone_nonret_amt`, `$bsa_loneparent_nonret_amt`,
  `$bsa_loneparent_lone_nonret_amt` = `'1345. 45#m'`; `$bsa_couple_noch_youth1_amt` =
  `'1293. 21#m'`) — unparseable by `normalise_value`; the law says € 1.345,45;
- `$EI_maxpremwag` = 75 860 (2024: 71 624) where the maximum premieloon fixed by the
  annual regeling is 75 864 (71 628) — 290,67 × 261 = 75 864,87; a check
  request, not a golden value;
- 23 rate parameters are delivered `/100` and 17 siblings `/1` with identical percent-
  literal spelling (`$tin_br1` `/1` next to `$tin_br2` `/100` in one schedule);
- `$tin_br1`'s enriched description says the band "combines income tax with national
  insurance contributions" while its value is the statutory tax component (8,17 %,
  9,32 % in 2024) — the value is right, the description is not.

## The 15 cases

| # | Target | 2025 value | Difficulty | Expected routing | Source |
|---|--------|-----------|------------|------------------|--------|
| 1 | `$tin_bandlim2` | 76 817 €/y | verbatim (EASY) | unchanged | Wet IB 2001 art. 2.10 (table) |
| 2 | `tin_nl/$tin_br1` | 8,17 % (tax only; CR says 35,82) | verbatim (EASY-MEDIUM) | unchanged | Wet IB 2001 art. 2.10 |
| 3 | `tin_nl/$tin_br3` | 49,50 % (since 2020) | verbatim (EASY, no-change trap) | unchanged | Wet IB 2001 art. 2.10 |
| 4 | `$tin_bandlim1a` | 40 502 €/y (born < 1946) | verbatim (MEDIUM, near-miss article) | unchanged | Wet IB 2001 art. 2.10a |
| 5 | `tin_nl/$impr_band5` | 1 330 000 € | verbatim (MEDIUM, table row) | unchanged | Wet IB 2001 art. 3.112 |
| 6 | `bfa_nl/$bfa_bchqtr_amt` | 286,45 €/q (law's "base" is 409,21) | verbatim + `mid_year_change` (MEDIUM) | unchanged | AKW art. 12(3)(a) |
| 7 | `constdef_nl/$PenAge` | 67 | verbatim (EASY-MEDIUM, year table) | unchanged | AOW art. 7a(1)(n) |
| 8 | `bfa_nl/$bfa_mult2` | 1.2143 (= 347,83 / 286,45) | derive (HARD) | unchanged | AKW art. 12(3) |
| 9 | `chall_nl/$chall_B2` | 37 545 €/y (= 1.08 × 12 × WML + 9 139) | combine + `cross_instrument` (HARD) | unchanged | WKB art. 2 or art. 1 (the base is in the WML) |
| 10 | `bsanet_nl/$bsa_couple_nonret_amt` | 1 922,07 €/m | verbatim + `mid_year_change` (MEDIUM) | unchanged | Participatiewet art. 21(b) |
| 11 | `bsanet_nl/$bsa_single_nonret_amt` | 961,04 €/m (= 50 % × 1 922,07) | combine + `mid_year_change`, `corpus_available: false` (the formula is an image) | unchanged | Participatiewet art. 21(b) + art. 22a |
| 12 | `constdef_nl/$MinWage_m` | 2 191,80 €/m | verbatim + `mid_year_change`, `corpus_available: false` | unchanged | none listed (WML art. 8(1)(b), `BWBR0002638`) |
| 13 | `peoplesic_nl/$peoplesic_aow_rate` | 17,9 % (Wfsv states only "ten hoogste 18,25") | `corpus_available: false` | unchanged | none listed (Regeling premiepercentages) |
| 14 | `tschl_nl/$tschl_uplim` | `$EI_Maxpremwag` | derive | derived | Wfsv art. 17 |
| 15 | `xcc_nl/$xcc_amt` | 400 €/w | IMPOSSIBLE by design | national_team_source | none (team assumption) |

Rationale per tier:

1–5. **The Box 1 schedule as scalars, and the CALS-table parser risk in the open.** The
Dutch tariff is a four-column table inside art. 2.10, rendered by the NL parser as
pipe-delimited rows; every `supporting_extract` on cases 1–4 has to be matched
character-for-character against `| € 38.441 | € 76.817 | € 3.140 | 37,48% |`. Case 2 is
the trap the sources analysis flagged before any parameter was mapped: the statute's 8,17 %
and the Country Report's 35,82 % are *both correct* on their own basis, and the export holds
the statutory one. Case 3 is the no-change trap inside a reform year; case 4 the derogating
article (born before 1946) whose table looks exactly like the general one; case 5 the
eigenwoningforfait's six-row WOZ table, where the value appears twice in the same row.

6–7. **Benefit amounts stated by the act itself.** Unlike the toeslagen (fixed by AMvB),
the AKW and AOW carry their amounts and tables in the consolidated text. Child benefit is
the "which one is the base" trap: AKW art. 12(1) calls the 12–17 amount the
*basiskinderbijslagbedrag*, EUROMOD calls the 0–5 amount its base and scales up. The
pension age is the LT step-schedule case with the derivation already done by the
legislature — pick the 2025 row from a fifteen-row table that carries two ages per row.

8–9. **The first scorable `derive` case in NL, and the cross-instrument combine.** AKW
art. 12(3) states three amounts; EUROMOD stores their ratio to four decimals, and nothing
in the law says "1.2143". The child-budget threshold for couples is fixed by two provisions
of the WKB (a € 9.139 uplift over the *drempelinkomen*, itself 108 % of twelve times the
WML's January monthly amount) plus one act the corpus did not hold when the case was
written: the coefficients are readable in the WKB, the base is elsewhere, the ES `bsa00_amt`
shape. The same chain without the uplift is
28 406, which Wet IB 2001 art. 8.10 happens to state verbatim: the near-miss is *in* the
corpus.

10–11. **Bijstand, and a source defect made into a case.** The couple norm is verbatim in
Participatiewet art. 21(b) and carries the semi-annual-indexation hazard. The single norm
EUROMOD uses is the kostendelersnorm for two sharers, whose formula art. 22a gives as an
image: both provisions are in the corpus and the formula still cannot be quoted.

12–13. **The scout tier.** The minimum wage is the value the JRC asks about by name; when
the case was written the WML was not ingested, and the corpus itself betrayed the amount
(28 406 / 12 / 1,08). The AOW premium rate is sharper: Wfsv art. 11 states a ceiling of
18,25 %, which a retrieval-first pipeline will quote as the rate; the rate itself is in the
annual *Regeling premiepercentages*. Both entries carry `corpus_available: false` and no
citation.

14–15. **The routing traps.** `$tschl_uplim` is stored as `$EI_Maxpremwag` and pins the
`derived` short-circuit (Wfsv art. 17 gives the rule, the regeling the amount — where the
export's 75 860 looks four euros short). The childcare cost has no legal source at all;
the new overlay routes it `national_team_source`, and the plausible wrong answer — the
toeslag's maximum hourly price — is in the orbit of an ingested act.

## To revisit

Checked against the database on 8 Dec 2026. Each item needs a selection edit and a human
verification, not a document change.

- **Case 12 (minimum wage).** The Wet minimumloon (`BWBR0002638`) and the *Regeling minimumloon
  en minimumvakantiebijslag* are now in the corpus. Establish 2 191,80 against them, add the
  citation and drop `corpus_available: false`. Case 9 gets its base from the same act.
- **Case 13 (AOW premium).** The annual *Regeling premiepercentages* are now in the corpus.
  Locate the 2025 one, add the citation and drop `corpus_available: false`.
- **Case 11.** Stays `corpus_available: false` while the formula is an image.
- **A `table` case.** See "No `table` case yet" above.

## What NL adds to the other sets

Tables as the *primary* carrier of fiscal values (CALS rows, not prose), which no other pilot
country has; a combined-versus-statutory rate trap where the wrong value comes from the
Country Report itself (2); a base-versus-multiplier trap where the law and the model disagree
on which amount is "basic" (6); a `derive` case whose stating act is ingested and whose
quotient exercises the rounding rule (8); a cross-instrument combine whose near-miss is stated
verbatim elsewhere in the corpus (9); a formula the source gives as an image (11); and the
semi-annual indexation hazard (6, 10–12).
