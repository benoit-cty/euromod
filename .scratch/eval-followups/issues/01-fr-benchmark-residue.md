# 01 — France: what the benchmark left open

Status: needs-triage
Type: task

Source: the FR benchmark review of 3–7 November 2026 (345 cases, run `eval-20261107T132321Z-gpt-6-luna-1e30cd`,
agent 0.9.2). "Latest run" below is the most recent result for the parameter in `eval.results` of the dev database.

## For the EUROMOD economists

1. **Values one unit off the law.** The run reported 15 findings where EUROMOD is exactly one unit of its held
   precision away from the text: AF 151,81 against the law's 151,80, PAJE ceilings one euro off, RSA amounts one cent
   off (`bsa00_amt7`, `amt10`), prime de Noël amounts (`bonus_amt5`), and the income-tax schedule (11 496 against
   11 497). Only the schedule is in `questions.md` (FR3). The others have not been sent. The list is rebuilt from a
   benchmark run with `nomokrisis-eval benchmark-report <run-id>` and recorded with `nomokrisis-eval law-finding`.
2. **The 2025 self-employed reform is not modelled.** CSS art. D633-3 states 0,72 % where EUROMOD holds 0,60 % until
   2026; art. D635-7 states 8,1 / 9,1 % up to 1 / 4 PSS where EUROMOD keeps 7 / 8 % up to a ceiling of 43 891
   (`sched_schedule_3`, `tscsepi_schedule`, `tscsepi_uplim`). Both articles are in the corpus. `questions.md` FR7 asks
   about `$tscsepi_uplim` only; the rates are not asked. Latest run of `tscsepi_schedule`: 8 December, agent 0.10.4,
   a proposal that differs from EUROMOD, as expected if the reform is not modelled.

## Corpus

3. **No AGS rate source dated 2025** (`$tscerwgf_rate`). The only AGS document held is the press note of
   17 December 2025, which states the 2026 rate. The release that followed the board of 2 December 2024 or of
   18 June 2025 is needed; ags-garantie-salaires.org does not serve it to a script, so it has to be saved by hand and
   contributed. Board decisions are not collective agreements (ADR 0006), so it is guidance. Latest run: 24 November,
   a wrong value.
4. **Urssaf barèmes as a guidance publisher.** `scout_sources.GUIDANCE_PUBLISHERS` lists Cnav, Unédic and BOFiP for
   France, not Urssaf. The review named it as the source for contribution rates no act states (FNAL `tscerho_*`,
   employee rates of 0 %, farmers' vieillesse). A publisher needs a URL pattern that carries a full date; whether
   Urssaf's pages have one is not checked.

## Pipeline

5. **Prime d'activité scale.** `$bsawk_hp_amt3`, `$bsawk_hp_amt4`, `$bsawk_minamt3` and `$bsawk_minamt5` were still
   not found in their latest run (24 November, agent 0.9.2); `$bsawk_minamt1` passed. The review's reading: the model
   takes the D843-1 uplifts as RSA-only, or lacks the decree stating the 633,21 € base among its hits. Not re-run on
   0.10.x.
6. **AGIRC-ARRCO: one schedule of three still fails.** `ConstDef:tsc_schedule` and `_2`, not found in the review, both
   passed in their latest run (24 November, agent 0.9.2). `ConstDef:tsc_schedule_3` (CET, employee 0,14 %) was not
   found in the same run: the model would not derive it from the overall 0,35 % and the circular was not retrieved.

## Not open

- The 40 FR golden cases reset on 7 November: all 59 FR cases are verified (`eval.golden_cases`, dev database).
