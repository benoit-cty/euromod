# review-eval — case history

The cases behind the rules in [SKILL.md](SKILL.md), as they were written when each was found
(August to November 2026). Read this when a rule looks arbitrary or when a run shows the same
symptom. Nothing here is a procedure: the skill has the current rule, the current symbol and
the queries. Symbols named below may have moved since (`pipeline._unchanged_window` and
`_derived_refs` are in `routing.py`, `_clean_query_text` in `framing.py`,
`_consolidated_in_force` in `temporal.py`).

## Two runs that were one model

A comparison is only about the models if the two runs reached two models.
`eval.runs.model` is what was *asked for*; Phoenix records what was *called*.
For `azure_openai/<name>` the name is the deployment, and until 8 Sep 2026
`AZURE_OPENAI_DEPLOYMENT` in `.env` overrode it — so a "Sol vs Luna" pair,
judge included, was Luna vs Luna, and every `azure_openai/*` run since
5 Aug 2026 (terra, nano-2, Mistral-Large-3, DeepSeek-V4-Flash, sol) is the
same. The differences between such runs are sampling noise at temperature
0.2, and reading behaviour into them ("Sol refuses more") is exactly the
mistake that was made. Check both runs before anything else:

## Scoring and retrieval artifacts

**Retrieval: read the framed query before blaming the corpus.** The frame step
builds the query from the parameter's label and description, which the
enrichment wrote for EUROMOD readers: Country Report table references, EUROMOD
function names and identifiers, and the export's own — often stale or wrong —
value («fixé à 11 496 EUR pour le revenu imposable 2025»). In an OR-of-terms
FTS leg every such token pulls unrelated chunks; on the FR barème thresholds
CGI art. 197 sat at rank 22 of 60 and no threshold case could be answered.
`pipeline._clean_query_text` now strips parentheticals, «quoted» titles and
`_identifiers`/`$refs` — not numbers: the export's value is usually still the
law's and "11,88" is what finds the SMIC arrêté — which moved it to rank 8 and,
measured offline over the 39 ready FR cases with a golden citation, raised
golden-citation recall at k=15 from 31 to 34 with no case lost. The Phoenix `frame` span shows
the query a run used; re-run `retrieval.retrieve` with it at a larger k to see
where the golden article ranks before concluding it is missing.

**Third instance: a bare proposal against a golden value with a period.**
Proposals are floats on the parameter's own basis; the golden `747#m` for a
parameter EUROMOD holds as `8964#y` could never compare until `score_item`
started completing the proposal with the stored value's suffix. If a value leg
fails on a `#m`/`#y` golden spelling, check the stored raw value's suffix first.

**Readiness lies when the resolving citation is not the value-bearing one.**
The four CSG threshold cases resolved CSS art. L136-8 (OpenFisca's own title:
«seuils avant revalorisation») and scored as model failures for a year whose
amounts live in a ministerial letter with no Legifrance id. `readiness` is
derived from the reference list: a reference OpenFisca marks as pre-indexation
no longer counts, and a selection entry can set `corpus_available` explicitly.
Before blaming a model for a value, ask whether ANY ingested text states it.

**A version gap is a corpus gap the readiness flag cannot see.** An article can
be ingested and still absent at the as-of date — CSS D242-4 had versions to
2023-12-31 and from 2026-01-01, nothing in between, so the as-of filter could
never return it; SWCA 2005 s. 13 stops in 2022 (enacted text only); LIRPF DA 61
starts after the as-of date. Check `legal_unit_versions.validity` around the
as-of date, and the stored DILA JSON's `VERSIONS` block lists the sibling
LEGIARTI ids to ingest.

Also from the first reviews, removed from the skill's one-line rules:

- `date_correct` on an `unchanged` verdict scored correct no-change verdicts as date errors on
  22 of 26 FR cases, before `score_item` left the leg unscored.
- Nine IE/LT cases were labelled `changed` on the "did the law change this year?" reading and
  scored as model failures.
- Two cases were written expecting `unchanged` for `$PSS * 4` and `100%*$MMS`, and the run
  scored a correct `derived` verdict as a model failure.
- LT scored citation 0 % and recall 0 % on a whole run while the pipeline had cited the right
  article in four of seven cases, because the selection wrote `GPMĮ IX-1007, 20 straipsnis`
  where the corpus writes `GPMĮ 20 straipsnis`.
- Both 2026-09-09 runs had `432` on every Tavily call: the web leg ran blind for the whole run.
- 47 of the first 67 cases expected `unchanged`, so routing accuracy was largely a measure of
  resisting change.
- In the first review every defect pushed the reported score *down*.

## Refusals that were not corpus gaps

**A refusal that names an act we hold is a ranking miss, not a gap.** On the
2026-09-09 pair, six of nine `retrieval_hit=False` misses named acts already
ingested (LIRPF art. 66 was not in the top 60 for its framed query); the
`locate` step now looks named articles up directly. Re-run
`retrieval.locate_named_units` with the item's `scout.needs` before ingesting
anything. **A refusal "cannot be supplied by calculation" is now answerable**
when every operand is stated by an extract (NL `$bfa_mult2`, `$chall_b2`):
the proposal may carry a `derivation`, mechanically checked; a refusal of that
kind after prompt 0.8.0 is a model choice, not a rule.

## The first readiness split

The first run reviewed this way split hard: **73% routing / 73% value on the 45
cases whose act was ingested, 11% / 11% on the 18 where it was not** — against a
54%/52% headline. Report both numbers or neither.

Measured on that run, citation count and corpus availability turned out to be
the *same* population (18/18 and 34/34), and it was by far the strongest signal
in the data — 14% routing at zero citations, 65% at one, 80% at two. Before
concluding anything about a model, check that you are not looking at this.

## The old difficulty label

Beware the trap the old field fell into. `difficulty` used to be assigned as
`"table" if brackets else "plain"` in three builders, which measured "is this a
bracket schedule" — 58 of 67 cases in one bucket, separating nothing (plain 53%
vs combine 50%). If a breakdown shows every bucket scoring alike, suspect the
labels before you conclude the axis does not matter.

## Income-year incidents

**Income-year cases: a consolidated code article in force on the retrieval
date is evidence, whatever its version start.** France assesses income year Y
in Y+1, so the code article as consolidated on 1 July Y+1 is the text that
assessment applies: CGI art. 197 «en vigueur du 16 février 2025 au 21 février
2026» is the 2024-income barème, and art. 223 sexies has read the same since
2018 because the CEHR thresholds never moved. The critique used to treat any
version older than the budget-act window as "probably last year's value" and
demand a finance-act clause naming Y — which rejected four correct CEHR
proposals in one run (`the cited article never names income year 2024, but
(JORFTEXT000048727345, …) does`). `pipeline._consolidated_in_force` now grants
the presumption when the cited text is a `code` instrument whose version
contains the retrieval date and whose corpus snapshot is at least that fresh,
unless its application note names the *next* income year (the CDHR). If you
still see that rejection on an unchanged value, check the snapshot date of the
cited version (`fetch_snapshots.retrieved_at`) before anything else. The NOTA
application notes are ingested since 8 Sep 2026 (`cli reparse`), so a
year-naming clause may now sit at the end of the consolidated article itself.

**Income-year cases: check the year the prompt states before blaming the model.**
`schema.income_year_for` is the single place the system-year → income-year
mapping is decided (offset −1), and CLAUDE.md forbids re-deriving `as_of.year ± 1`
at a call site. Two call sites did it anyway — `prompts._parameter_block` and the
cross-article proof — so the model was told the 2025 barème governs 2025 income
and asked to find a year the act never names, while the mechanical check next
door demanded the 2024 date off the correct mapping. Sixteen FR refusals in one
run, six of them with the right article retrieved. Grep before you conclude:

```bash
grep -rn "as_of.year" src/nomoscope_workflow/   # every hit outside item_id/system_year is suspect
```

## Input defects

`$Minwage_hourly` carries unit `currency/month` and the raw value `11.88#m`
although 11.88 is the *hourly* SMIC. A correct model finds "11,88 euros par
heure" and refuses to present it as monthly — scoring `not_found` for a reason
that is neither the model's nor the corpus's. `unit` comes from the read-only
EUROMOD export, but the curation overlay can override it
(`curation/<CC>.curation.yaml`, `unit:` rules, re-applied after every
`ingest-params`): the FR export labelled all 146 `*rate*` parameters
`currency` (IE 48 and LT 54 rate-like parameters too, curated the same way —
membership by value, never by name), and under that unit the proposal prompt never normalises "11 %" to
0.11 and the critique's `values_sane` either refuses the fraction or skips its
range check — one model refused the barème's 0 % band as "a currency amount",
another had every rate it proposed rejected. Curate the unit and re-apply
`curate-params`: a run loads the parameter from the store by the case's
`parameter_target` at run time, so the curated unit reaches the next run
without a rebuild. Rebuild the country's cases anyway when the selection's
routing cross-check or the "value EUROMOD holds" note depended on it (the
human verdicts survive while the ground truth is unchanged), and still report
the defect to the economists team, as the set already does for
`$Minwage_hourly`, the FR barème 1-€ erratum and IE's 27 382/27 383. What
cannot be curated (a wrong value, a mislabelled period) goes in the selection
entry's `note`.

**The critique verdict gates routing and value.** `pipeline.diff` routes on the
value alone, so a proposal the critique rejected still lands as `unchanged` when
it echoes the stored value; `score_item` marks such a case `rejected` and scores
routing/value/date False. Before that rule one model gained eight "correct"
verdicts on a 66-case run — four of them the barème's stale value with a
citation the critique had refused, one with a mistyped chunk id on all four
attempts — and came out ahead of a model that had refused instead. The console
summary prints `rejected=N` next to `abstained`; a large N with a high routing
rate on the *other* model is that artifact.

**The store, not the export, is what the run saw.** Compare
`params.parameters.ingested_at` with the export's commit date before reading a
unit defect into a run: FR/IE/LT ran for a month on the August export after the
September one changed `$PensionAgeFemale` to `age_years`. Percent literals
(`8.17%`) are scalars in the store since 8 Sep 2026; a `null` current value on a
rate parameter means an older ingest. A bracket-schedule group runs with a
composed label — a frame query of `LT` or `ES Tax schedule` means it did not.

**A rejected proposal with the right value is worth a look.** `citation_chunk_id
missing or not among retrieved chunks` twice on the same case was a one-hex-digit
transcription of the retrieved id; the critique now resolves the id from the
extract when exactly one retrieved chunk contains it. If you still see it, the
extract was in no retrieved chunk at all — a real failure.

## The derive rung in September 2026

- **Aim for spread across the ladder.** A set that is all `verbatim` cannot show
  whether the pipeline can combine provisions. `derive` is the rung to watch:
  every formula-valued parameter in the store is currently either `$`-referenced
  (short-circuited to `derived`, so it never exercises reading-and-computing) or
  arithmetic-only with its stating act **not ingested** — IE's PRSI credit taper
  (`1/6`, a 2016 amendment to SWCA 2005 s.13), FR's housing weighted averages
  (`bhotn_fr`, the APL arrêtés), FR's sick-pay `2/3` (Code du travail L1226-1,
  of which 4 units are ingested). So a *ready* `derive` case does not exist in
  FR, IE or LT today, and ingesting any one of those acts creates the first one.
  That is a corpus finding, not a reason to invent a case.
