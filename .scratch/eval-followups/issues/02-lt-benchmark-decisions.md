# 02 — Lithuania: decisions the benchmark left open

Status: ready-for-human
Type: task

Source: the review of the first full LT benchmark, 8 November 2026 (117 cases, run
`eval-20261108T100417Z-gpt-6-luna-a265f6`, agent 0.9.2). "Latest run" is the most recent result in `eval.results` of
the dev database. Items 1–3 need a decision before anyone can act; 4–6 are ordinary work.

## Decisions

1. **A unit for volumes and durations.** `paramdb.KNOWN_UNITS` has no unit for the water norms in m³ per month
   (`$xhcht_*_m3`) or for a duration in months (`$bplct_duration_m`); `curation/LT.curation.yaml` leaves them out of
   its `/1` batch and calls it a separate item for the economists. The export labels them `currency`, so the critique
   refuses a right value for its unit. Either add a unit (in `KNOWN_UNITS` and the SQL check of
   `params.edit_parameter`, with no range check) or report the labels to EUROMOD with `questions.md` LT1. Latest runs:
   three of the six volumes and the duration were still not found on 14 November (0.9.2); the three run since passed.
2. **Two conventions the scorer does not know.**
   - Pension age: the law gives 64 years 8 months, proposed as 64.6667; EUROMOD holds 64.66, a truncation. Say whether
     an age in years and months is compared after truncation to EUROMOD's two decimals, or reported as a finding.
     Latest run of `$PensionAgeFemale`: 14 November, a proposal scored wrong.
   - Income-tax schedule (`tin_schedule`, `tin_schedule_2`): the law puts the 60 × VDU threshold in the band; EUROMOD
     keeps 0 there and applies the multiple elsewhere. Say whether the threshold is curated. Latest run: 14 November,
     scored wrong.
3. **Three legacy parameters.** `$tinta_basic_amt`, `$tinta_basic_WithdRate` and `$tinta_children_amt` belong to the
   basic-allowance method from before 2022; the model says, rightly, that current law has no such parameter. The
   curation file has no `national_team` rule for them (its only one is childcare fees). Mark them
   `national_team_source`, or exclude them. Latest runs: not found (14 November and 2 December).

## Work

4. **Two empty instruments.** `V-1224` and `V-524`, two education-ministry orders the scout fetched before the parser
   could split an act without articles, are still in the dev database with no unit and `instrument_type = 'istatymas'`.
   Nothing references them. There is no delete command: owner SQL, in a transaction. The review also noted that eight
   re-ingested resolutions and orders kept the type `istatymas` because the loader never updates a type; retrieval
   filters on the trust class, so it is cosmetic. Not re-checked.
5. **The right act is held, the wrong point is retrieved.** `$BasicPens` (law XV-46 art. 6, 298,45 €) and `$AssisPens`
   (resolution Nr. 1206 point 2, 248 €) were still not found on 2 December (agent 0.10.2). The review's lead:
   Postgres has no Lithuanian stemmer, so «dydis» does not match «dydį» in the keyword leg. `$RP`, `$bsg_amt` and
   `$tin_LowRate` were not found on 14 November and have not been run since.
6. **The scout spends attempts on Seimas drafts.** e-seimas `TAP` and `TAD` ids are drafts; TAR's open data does not
   serve them and every such ingest fails. `scout_sources.ID_HINTS` tells the model where the TAR id is shown on a
   `/TAD/` page, and nothing refuses a `TAP` id before the ingest.
