# Open-weight models against GPT in the Nómos workflow: benchmark results

JRC cannot use OpenAI models in production. This document measures whether
open-weight models that JRC can host itself can replace the Azure GPT models
used as the reference: gpt-6-luna proposing and gpt-6.1-sol critiquing until
November, gpt-6.1-terra proposing and gpt-6.1-sol critiquing on 8 December.

The open-weight models were called through OpenRouter, because the contractor
has no access to the JRC network; Mistral Large 4 ran on Azure. No run reported here was made on GPT@JRC.

Superseded runs and the incidents met on the way are in
[jrc_models_benchmark_history.md](jrc_models_benchmark_history.md). Section numbers are the same in both files. Each result states
the prompt and agent version it was measured on. The code is now at prompt
0.20.0 and agent 0.10.4; the one model comparison on those versions is GPT,
Qwen3.8-27B, GLM-5.3-FlashX-Legal (§12) and Mistral Large 4 (§13.3).

## Summary

- **Method.** A blind update from system year 2024 to 2025, scored by code
  with no LLM judge (§2). Two headline numbers: *ready to accept* and *wrong
  proposals* (§10.1). Models are compared on a fixed panel of 50 parameters
  per country (§10.2).
- **Mistral Large 4 has the best result so far (15 Dec 2026, §13.3).** Same
  panel and code as the runs of 8 December: 77.3 % ready to accept (187 of
  242), 24 wrong proposals. It is probably too large for JRC's current
  infrastructure, so it shows what is possible, not what to deploy.
- **Five-country panel (242 legislative parameters), 8 Dec 2026,
  prompt 0.20.0 (§12).** Ready to accept: GPT 71.1 %, Qwen3.8-27B 68.2 %,
  GLM-5.3-FlashX-Legal 71.9 %. Wrong proposals: 17, 11 and 30. The three are
  close on ready to accept; GLM Legal makes clearly more wrong proposals. Of
  the two models that are not GPT, Qwen is the better choice.
- **Four-country panel (France, Spain, Ireland, Lithuania; 192 legislative
  parameters), 19 Nov 2026, prompt 0.15.0.** Ready to accept: GPT 65.6 %,
  MiniMax M2.7 66.1 %, DeepSeek V4 Flash 0731 65.1 %. Wrong proposals: 11, 12
  and 11 (§10.10). The three models are inside the noise of one run.
- **The country matters more than the model** (§10.6). GPT alone on later
  code (24 Nov, prompt 0.16.0): Lithuania 87 %, France 76 %, the Netherlands
  66 %, Spain 65 %, Ireland 40 % (§10.11).
- **France, every parameter, GPT (24 Nov).** 83 % ready to accept (282 of
  340), 14 wrong proposals of 296 (§10.11).
- **The Netherlands (50 parameters, prompt 0.16.0).** GPT 66 %, DeepSeek
  64 %; the MiniMax run was not finished (§10.11).
- **Two models do not fill the answer structure** and are not usable: Mistral
  Small 3.2 (§6) and Gemma 4 31B (§10.5).
- **Tokens (§11).** Reading MiniMax's answers leniently avoids repeated
  calls: about 30 % of its proposal tokens on the recorded runs (§11.2), 26 %
  on the 17 Nov panel run (§11.6). Not asking the critic what it cannot change
  saves 2 % of the prompt tokens (§11.6).
- **Models at JRC (information from the user, 8 Dec 2026).** GPT@JRC now
  offers GLM-5.3-Flash and Qwen3.8-27B-FP8, and MiniMax will be removed from
  JRC. Qwen3.8-27B now has a panel result, through OpenRouter (§12).
  GLM-5.3-Flash has none: the GLM model on the panel is
  GLM-5.3-FlashX-Legal, a different model. Its only result is on 40 French
  parameters, under a GPT critique (§10.5).
- **Other European open-weight models (§13).** Mistral Small 4 and Mistral
  Medium 3.5 are closer in size to what JRC already serves and have no result
  yet.
- **Findings for the national teams** are in §9.3 (France), §10.10 (Ireland)
  and §10.11 (the Netherlands). None has been checked by a person.

## Current results

**Latest runs: prompt 0.20.0, agent 0.10.4; 8 Dec 2026 (§12), and 15 Dec for
Mistral Large 4 (§13.3).** GPT is gpt-6.1-terra checked by gpt-6.1-sol. The
other models check their own proposals.

| Ready to accept (legislative parameters) | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal | Mistral Large 4 |
|---|---|---|---|---|
| Lithuania (47) | 85.1 % (40) | 87.2 % (41) | 85.1 % (40) | 91.5 % (43) |
| France (49) | 87.8 % (43) | 75.5 % (37) | 87.8 % (43) | 87.8 % (43) |
| Spain (49) | 75.5 % (37) | 61.2 % (30) | 69.4 % (34) | 79.6 % (39) |
| Ireland (47) | 38.3 % (18) | 51.1 % (24) | 51.1 % (24) | 53.2 % (25) |
| The Netherlands (50) | 68.0 % (34) | 66.0 % (33) | 66.0 % (33) | 74.0 % (37) |
| **Five-country panel (242)** | **71.1 % (172)** | **68.2 % (165)** | **71.9 % (174)** | **77.3 % (187)** |

| Wrong proposals | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal | Mistral Large 4 |
|---|---|---|---|---|
| Lithuania | 1 of 41 | 0 of 41 | 1 of 41 | 1 of 44 |
| France | 3 of 46 | 3 of 40 | 4 of 47 | 5 of 48 |
| Spain | 2 of 39 | 1 of 31 | 6 of 40 | 4 of 43 |
| Ireland | 6 of 24 | 4 of 28 | 9 of 33 | 8 of 33 |
| The Netherlands | 5 of 39 | 3 of 36 | 10 of 43 | 6 of 43 |
| **Five-country panel** | **9.0 % (17 of 189)** | **6.2 % (11 of 176)** | **14.7 % (30 of 204)** | **11.4 % (24 of 211)** |

**November runs: GPT, MiniMax and DeepSeek.** They used older code and an
older corpus, so a difference from the table above is not a difference
between models alone.

Ready to accept, the three models on the same code and cases. Each open model
checks its own proposals; GPT keeps gpt-6.1-sol as critique. Cells give the
latest figure this document holds; an empty cell means no figure.

| Country (legislative parameters) | GPT | MiniMax M2.7 | DeepSeek V4 Flash 0731 | Measured | Section |
|---|---|---|---|---|---|
| Lithuania (47) | 89.4 % (42) | 76.6 % (36) | 78.7 % (37) | 17–18 Nov, prompt 0.15.0 | §10.7 |
| France (49) | 83.7 % (41) | 71.4 % (35) | 77.6 % (38) | 17–18 Nov, prompt 0.15.0 | §10.7 |
| Spain (49) | 28 | 29 | 27 | 18 Nov, prompt 0.15.0 | §10.9 |
| Ireland (47) | 15 | 27 | 23 | 19 Nov, prompt 0.15.0 | §10.10 |
| **Four-country panel (192)** | **126, 65.6 %** | **127, 66.1 %** | **125, 65.1 %** | 19 Nov | §10.10 |
| The Netherlands (50) | 66 % (33/50) | not finished | 64 % (32/50) | 24–25 Nov, prompt 0.16.0 | §10.11 |

Wrong proposals, same runs:

| Country | GPT | MiniMax M2.7 | DeepSeek V4 Flash 0731 | Section |
|---|---|---|---|---|
| Lithuania | 0 % (0/42) | none | none | §10.6, §10.7 |
| France | 8.9 % (4/45) | | | §10.6 |
| Spain | 4 of 32 | 2 of 31 | 2 of 29 | §10.9 |
| Ireland | 3 of 18 | 6 of 33 | 4 of 27 | §10.10 |
| **Four-country panel** | **11** | **12** | **11** | §10.10 |
| The Netherlands | 3 of 36 | | 4 of 36 | §10.11 |

![Ready to accept, wrong proposals and left to the analyst, per country and model](jrc_summary_by_country.svg)

The chart is built by `jrc_summary_charts.py`: the December runs for GPT,
Qwen3.8-27B, GLM-5.3-FlashX-Legal and Mistral Large 4, the November runs of the tables above
for DeepSeek and MiniMax. Its percentages are over all legislative parameters,
so its "wrong" share is lower than the wrong-proposal rate, which is over the
proposals made. One bar per model: `jrc_summary_simple.svg`, on the four
countries every model has finished.

GPT alone on later code (the open models were not run on it for these four
countries):

| Country | Ready to accept | Wrong proposals | Run | Section |
|---|---|---|---|---|
| Lithuania | 87 % (41/47) | 0 of 41 | 261, 24 Nov, prompt 0.16.0 | §10.11 |
| France | 76 % (37/49) | 6 of 43 | 261, 24 Nov, prompt 0.16.0 | §10.11 |
| Spain | 65 % (32/49) | 2 of 34 | 261, 24 Nov, prompt 0.16.0 | §10.11 |
| Ireland | 40 % (19/47) | 3 of 22 | 261, 24 Nov, prompt 0.16.0 | §10.11 |
| The Netherlands | 66 % (33/50) | 3 of 36 | 260, 24 Nov, prompt 0.16.0 | §10.11 |
| France, all 345 parameters | 83 % (282 of 340) | 14 of 296 | 262, 24 Nov | §10.11 |

Other results held:

- **GLM-5.3-Flash, Qwen3.8-27B, Gemma 4 31B:** 40 French parameters, 17 Nov,
  under a GPT critique (§10.5).
- **Full-country runs of 14–16 Nov**, GPT and all-MiniMax, Lithuania (prompt
  0.13.1) and France (prompt 0.14.0): §9.2, restated as ready to accept in
  §10.1.
- **MiniMax M2.7 on the 250-case panel, agent 0.10.2** (1–2 Dec): right
  values and token counts on the 190 cases two runs share (§11.6).

---

## 1. Runs compared

The first comparison was five runs on the 117 Lithuanian parameters (14 Nov
2026, agent 0.9.2, prompt 0.13.1): **A** GPT, **B** MiniMax M2.7 proposing
with gpt-6.1-sol critiquing, **C** all-MiniMax, **D** Mistral Small 3.2
proposing with a MiniMax critique. Run ids and the check of the models
actually called: [history §1](jrc_models_benchmark_history.md#1-runs-compared).

## 2. How the evaluation works

### 2.1 The benchmark task: a blind year-on-year update

The benchmark (`nomokrisis_eval/benchmark.py`) asks the question a EUROMOD
country team asks each year: **starting from system year 2024, can the
workflow find each parameter's 2025 value in the law?**

- **One case per parameter.** Cases are drafted mechanically from the
  parameter store (`params.*`, loaded from EUROMOD's own export). Each bracket
  schedule counts as one case. For LT that gives **117 cases**. Another 34
  parameters were skipped because EUROMOD holds no value for them on 1 July
  2025, and 4 more because they are scored as part of their bracket schedule.
- **The workflow runs blind.** It sees the parameter record truncated before
  1 January 2025 (`paramdb.blind_record`), so it never sees the value it is
  scored against. The reference date is **1 July 2025**.
- **Ground truth is EUROMOD's own 2025 value.** The expected routing is
  computed against 2024:
  - `changed`: EUROMOD's 2025 value differs from 2024. 18 cases.
  - `unchanged` (kept): EUROMOD kept the 2024 value. 93 cases.
  - Not legislative: national-team or derived parameters, which the pipeline
    should route around without proposing a value. 6 cases.
- **No LLM judge.** Every score is computed by deterministic code
  (`scoring.py`). Values are compared after normalisation: EUROMOD formulas
  are evaluated, `$constant` references resolved, and `#m/#y` period suffixes
  converted. The relative tolerance is 1e-9, to absorb float noise only. Where
  EUROMOD stores a mid-year weighted average, the value in force on the
  reference date is also accepted.

### 2.2 What one case runs

The workflow (`Nomoscope-agentic-workflow/pipeline`) is a fixed pipeline, not
a free agent:

1. **frame.** Build a search query from the parameter's label and description.
2. **retrieve.** Hybrid search (text + embeddings) over the legislation in force on 1 July 2025:
   full-text search plus BGE-M3 vectors, fused by rank. It then follows the
   cross-references, the implementing acts and the same-act references, and
   adds versions that enter into force later in 2025.
3. **propose** (LLM, structured output). Return the value, a verbatim quote,
   the chunk it comes from and the date it takes effect. Otherwise return
   "not found" and name the missing sources.
4. **critique** (LLM, plus mechanical checks):
   - **Mechanical, independent of the model.** The quote must appear
     character for character in the cited chunk. The dates must be
     consistent. Any derivation must be arithmetic over quoted operands.
   - **The critique model.** It checks that the quote states the value, that
     the dates fit, and that the value is sane.
   - **On failure.** The proposer retries with the critique's feedback. After
     a "not found", the `locate` step looks up the named sources in the corpus
     and the proposer tries again.
5. **diff / enqueue.** Route the result as `changed`, `unchanged`,
   `not_found`, …, and write a review item.

The verbatim check is why **hallucination is 0 % in every run**: a quote that
is not in the law cannot pass. What the check cannot catch is a real quote
from the *wrong* text. **That was MiniMax's main reasoning error (§5.2).**

### 2.3 Language: did MiniMax read Lithuanian or English?

**It read Lithuanian law and was instructed in English.**

- **Extracts.** Retrieval filters on the country's law language
  (`retrieval.LANG_BY_COUNTRY["LT"] = "lt"`). The LT corpus holds 91,311
  authentic Lithuanian chunks. The 6,380 English machine-translation chunks
  feed the UI and are never sent to the model.
- **Instructions and parameter definition.** The system prompt is in English,
  and so are the parameter's labels and description (EUROMOD's English
  texts).
- **Output.** The model quotes the Lithuanian text verbatim (it must, to pass
  the verbatim check). Until 17 Nov 2026 it also returned its own English
  translation of the quote; that output field has been removed.
- **The search query is in English for LT.** FR parameters have
  law-language labels (1,277 machine-translated texts in
  `params.parameter_texts`), but LT parameters have none. The LT frame query
  is therefore EUROMOD's English text:
  - The BGE-M3 vector leg is multilingual, so it still finds Lithuanian law
    from an English query.
  - The full-text leg, which uses Lithuanian stemming, gets little from
    English words.
  - This affects every model equally, so it does not bias the comparison. It
    does probably cost recall for all of them (history §8, point 4).

### 2.4 The metrics

`benchmark-report` places every case in a matrix:

- **Rows: what EUROMOD did** between 2024 and 2025: changed, or kept.
- **Columns: what the workflow answered:**
  - **same value**: equals EUROMOD 2025.
  - **EUROMOD off the law**: a finding. EUROMOD is exactly one cent or one
    euro off the figure the quoted law states.
  - **different value**: a value that is neither of the above.
  - **kept Y-1 value**: routed `unchanged`, but the value is not EUROMOD
    2025.
  - **not found**: the workflow abstained.
  - **rejected**: the critique failed the proposal. A rejected proposal is
    never credited, even if its value is right, because the pipeline does not
    stand behind it.
  - **error**: the case crashed.

The headline rates are computed from that matrix. *Legislative* means the 111
cases with a value to find, i.e. excluding the 6 national-team or derived
parameters.

| Metric | Formula | Question it answers |
|---|---|---|
| **correct** | (same value + not-legislative cases routed as expected) / all 117 | Overall, how often did the workflow do the right thing? |
| **coverage** | answered / 111 legislative, where *answered* = same value + off the law + different value + kept Y-1 value | How often does it commit to a value rather than abstain, get rejected or crash? |
| **precision** | same value / answered | **When it does commit to a value, how often is it right?** This is what a reviewer experiences: a low-precision model floods the queue with wrong proposals. |
| **change recall** | same value / 18 parameters EUROMOD changed | **Of the real changes in the law, how many did it find?** This is the most valuable outcome and the hardest. |
| **unchanged confirmed** | same value / 93 parameters EUROMOD kept | How often does it confirm, with a quote, that a value did not change? |

Precision and recall pull in opposite directions. A model that abstains
whenever it is unsure has high precision and low coverage and recall. A model
that always answers has the reverse. Because every proposal goes to a human,
**precision matters more than coverage**: an abstention costs the analyst a
manual lookup, while a wrong value with a convincing quote can be accepted by
mistake.

## 3. Results

Lithuania, 117 parameters, 14 Nov 2026, prompt 0.13.1. Correct: GPT 77.8 %,
all-MiniMax 70.1 %, MiniMax with a GPT critique 59.0 %, Mistral Small 3.2 with
a MiniMax critique 7.7 %. §10.1 restates the GPT and all-MiniMax runs as
ready to accept. Full table, matrices, duration and cost:
[history §3](jrc_models_benchmark_history.md#3-results).

## 4. The FR smoke run (5 cases)

A plumbing check before the long runs, too small to measure anything:
[history §4](jrc_models_benchmark_history.md#4-the-fr-smoke-run-5-cases).

## 5. Why MiniMax loses ground

Three causes on the Lithuanian runs: provider crashes on long prompts (14 of
19 errors in B+C), a verbatim quote from an old amending act instead of the
law in force, and a lenient critique (MiniMax rejected 2 proposals in run C;
gpt-6.1-sol rejected 15 of the same proposer's proposals in run B). The first
two led to the fixes of §7. Details:
[history §5](jrc_models_benchmark_history.md#5-why-minimax-loses-ground).

## 6. Why Mistral Small 3.2 fails

It does not reliably call the output tool on long legal prompts: 7.7 %
correct on Lithuania (§3). It is not worth tuning for this pipeline. Details:
[history §6](jrc_models_benchmark_history.md#6-why-mistral-small-32-fails).

## 7. Fixes made after the Lithuanian benchmark

Both fixes have been in the code since the French runs of 16 Nov (§9).

- **7.1 An output cap, and prompts trimmed to the model's window.**
  `ROUTED_MAX_TOKENS = 16_384` is sent as `max_tokens` on every OpenRouter
  request, and a model listed in `CONTEXT_WINDOWS` gets its retrieved chunks
  trimmed to fit (`prompt_budget_chars`, `prompts.fit_hits`). A model not
  listed is never trimmed. These settings live in
  `nomos-llm/src/nomos_llm/providers.py`, not in the workflow's `llm.py` as
  first written. Reasoning models whose thinking counts against the cap have
  a higher one (`ROUTED_MAX_OUTPUT`, §10.5). On France no error was a provider
  refusing a long prompt (§9.5).
- **7.2 The critique prefers the consolidated article over an amending act**
  (prompt 0.14.0). What the rule later cost on Ireland is in §10.6 and §10.9.

Details: [history §7](jrc_models_benchmark_history.md#7-fixes-made-after-the-benchmark-in-the-code-not-yet-evaluated).

## 8. Recommendations and next steps

Superseded by §10.8, §11.7 and the open items at the end. Two corrections:
the closing claim that all-MiniMax was "a viable candidate today" held for
Lithuania only (§9.6), and this document reports no full Lithuanian re-run
with the §7 fixes; Lithuania was next measured on the panel (§10.6, §10.7).
The original list: [history §8](jrc_models_benchmark_history.md#8-recommendations-and-next-steps).

## 9. France, 2024→2025 (16 Nov 2026)

### 9.1 Runs

Only runs A and C were repeated on France: B and D were not, on purpose.
Both runs used commit `5ff0774`, agent 0.9.2 and prompt **0.14.0**, so they are
the first runs with the §7 fixes in place. They ran on the same day, one after
the other, on the same corpus.

| Run | Proposes | Critiques | Run id |
|---|---|---|---|
| **A** | `azure_openai/gpt-6-luna` | `azure_openai/gpt-6.1-sol` | `eval-20261116T063033Z-gpt-6-luna-65ced1` |
| **C** | `openrouter/minimax/minimax-m2.7` | `openrouter/minimax/minimax-m2.7` | `eval-20261116T121711Z-minimax-minimax-m2-7-04171d` |

```bash
EVAL_CRITIQUE_MODEL=<critique model> uv run nomokrisis-eval run-benchmark FR --year 2025 --model <proposer>
```

- **The task.** It is the same blind Y-1 → Y task as on LT (§2.1). FR
  has **345 cases**: 188 parameters EUROMOD changed, 152 it kept, and 5
  national-team or derived ones. The benchmark skipped 399 parameters: 361
  have no value on 1 July 2025, and 38 are scored inside a bracket schedule.
- **Model calls.** Phoenix shows that A called only gpt-6-luna (about 1 850
  calls) and gpt-6.1-sol (about 290). C made 2 364 MiniMax calls and nothing
  else.

Both runs were interrupted (the Azure rate limit for A, OpenRouter credits
for C) and resumed with `nomokrisis-eval resume`. The figures below are the
final ones. Details: [history §9.1](jrc_models_benchmark_history.md).

### 9.2 Results

| FR 2024→2025, 345 parameters | A: GPT | C: all-MiniMax | *LT A* | *LT C* |
|---|---|---|---|---|
| **correct** | **65.2 %** (225) | 38.8 % (134) | *77.8 %* | *70.1 %* |
| findings (EUROMOD off the law) | **15** (9 stated, 6 derived) | 9 (9 stated) | *0* | *0* |
| success (correct + findings) | **69.6 %** (240) | 41.4 % (143) | *77.8 %* | *70.1 %* |
| coverage | 72.9 % (248/340) | 50.9 % (173/340) | *79.3 %* | *73.0 %* |
| **precision** | **88.7 %** (220/248) | 74.6 % (129/173) | *96.6 %* | *93.8 %* |
| change recall | **63.8 %** (120/188) | 31.4 % (59/188) | *44.4 %* | *38.9 %* |
| unchanged confirmed | 65.8 % (100/152) | 46.1 % (70/152) | *82.8 %* | *74.2 %* |
| different value + kept Y-1 | 13 | 35 | *3* | *5* |
| not found | 75 | 110 | *14* | *18* |
| rejected by the critique | 17 | 54 | *9* | *2* |
| **error (crash)** | **0** | **3** | *0* | *10* |
| LLM calls (eval.results) | 1 837 | 2 238 | | |
| prompt / completion tokens | 57.3 M / 0.95 M | 91.8 M / 2.72 M | | |
| wall time | ~6 h 25 | ~7 h 00 | | |

```
                 same  off-law  different  kept-Y-1  not-found  rejected  error
A changed (188)   120       14          8         0         32        14      0
A kept    (152)   100        1          5         0         43         3      0
C changed         59        9         24         3         56        36      1
C kept            70        0          8         0         54        18      2
```

- **Wall time.** Both runs ran 4 cases at a time (`-j 4`), and A's resume ran
  2 at a time. Wall time is therefore not comparable with the sequential LT
  runs. A's time also includes the waits on the rate limit.
- **Cost.** At list price, C's tokens cost about **$22**
  (91.8 M × $0.21 + 2.72 M × $0.84 per million). That fits the credit
  running out near the end of the run. A's Azure cost was not measured.

### 9.3 Reading the FR results

- **The gap is much wider than on Lithuania**, and it is wrong values and
  abstentions, not crashes.
- **FR is the first real test of change detection.** LT had only 18 changed
  parameters, FR has 188. GPT finds 64 % of them, MiniMax 31 %.
- **FR produces findings, LT produced none.** GPT has 15 values where
  EUROMOD is exactly one unit off the figure the quoted law states:
  - 3 in each of `bch00_fr`, `bsa00_fr` and `tinkt_fr`;
  - 2 in `bchyc_fr`;
  - 1 in each of `bchba_fr`, `bchcc_fr`, `bched_fr` and `tinty_fr`.

  They are candidates for the EUROMOD team, **not yet checked by a
  person**.

GPT's later run over every French parameter is in §10.11 (run 262). The rest
of the reading, policy by policy: [history §9.3](jrc_models_benchmark_history.md).

### 9.4 How MiniMax gets FR values wrong

Three patterns behind the 35 wrong values MiniMax's own critique accepted:
the later revaluation instead of the 1 July amount, the right article but the
wrong figure in it, and older figures on income-year parameters. Examples:
[history §9.4](jrc_models_benchmark_history.md).

### 9.5 What FR says about the §7 fixes

The output cap and prompt trimming of §7.1 work on long French prompts: none
of C's 3 errors is a provider refusing a long prompt. The amending-act rule of
§7.2 could not be judged from France. Details: [history §9.5](jrc_models_benchmark_history.md).

### 9.6 Consequences

For France, GPT stayed the reference: all-MiniMax M2.7 is not a replacement
on a country this hard. A stronger critique was the first lever to test for
MiniMax; §10.5 and §10.7 did so. The full list: [history §9.6](jrc_models_benchmark_history.md).

## 10. Fixes, a headline metric, one dataset and newer models (17 Nov 2026)

### 10.1 One number for the client: "ready to accept"

The five rates of §2.4 do not answer the question a country team asks: what
share of the yearly update can the agent handle? From now on the report leads
with two numbers.

- **Ready to accept.** The share of legislation-based parameters for which the
  agent proposes the right value with its legal quote. In the terms of §2.4:
  (same value + EUROMOD off the law) / legislative parameters.
- **Wrong proposals.** The share of the proposals the agent stands behind
  whose value is wrong: (different value + kept Y-1 value) / proposals. It must
  always be shown next to the first number, because the analyst cannot tell in
  advance which proposals are the wrong ones.

How each kind of case counts:

- A finding (the agent follows the law, EUROMOD is one unit off) is ready to
  accept. Findings have not yet been checked by a person.
- Parameters that are not set by legislation are in neither number. The agent
  does no work on them.
- A rejected proposal, an abstention and a crash are all "left to the
  analyst": a manual lookup, as today.
- "Wrong" means different from EUROMOD by more than one unit, so the second
  number is an upper bound on real errors.

The earlier full-country runs, restated:

| Run | Ready to accept | Wrong proposals |
|---|---|---|
| FR, GPT (16 Nov) | **69.1 %** (235/340) | 5.2 % (13/248) |
| FR, all-MiniMax (16 Nov) | **40.6 %** (138/340) | 20.2 % (35/173) |
| LT, GPT (14 Nov) | **76.6 %** (85/111) | 3.4 % (3/88) |
| LT, all-MiniMax (14 Nov) | **68.5 %** (76/111) | 6.2 % (5/81) |

Limits of the metric: it certifies the value and a verbatim quote, not the
start date. It counts every parameter as one unit of work. France is 55 %
changed parameters and Lithuania 16 %, so two countries are only comparable
with that split in view. A single "analyst time saved" figure would need the
time it takes to check a proposal, which has not been measured.

`benchmark-report` prints both numbers first (`summarize_benchmark` in
`nomokrisis_eval/benchmark.py`). The older "precision" counts a finding as a
miss and is kept only as a diagnostic.

### 10.2 Which dataset: the golden set, the country benchmark, the panel

Three datasets exist. They answer different questions, and only the third is
meant for comparing models and for communication.

| Dataset | Cases | Ground truth | Use |
|---|---|---|---|
| **Golden set** | 113 hand-picked parameters over FR (59), ES (17), NL (15), IE (11) and LT (11) | A value a person verified against the law | Regression test of the pipeline on known hard cases. Not a measure of the job. |
| **Country benchmark** | Every parameter of one country: FR 345, LT 117 (§2.1) | EUROMOD's own value for the year | The full picture for one country. Costly: FR is 6 to 7 hours per model. |
| **Panel** | **250**: 50 each of FR, ES, IE, LT and NL (200 until 24 Nov 2026, without NL) | EUROMOD's own value for the year | The one dataset every model is compared on. |

The panel is a fixed draw from the country benchmarks, so it is the same blind
Y-1 → Y task as §2.1:

- **Stratified.** Each country's 50 parameters keep that country's own mix of
  changed and unchanged parameters, so the panel score estimates the
  full-country score.
- **Fixed.** The seed is a constant (`benchmark.PANEL_SEED`). Every model gets
  the same 200 cases as long as the parameter store is unchanged, and each run
  records the hash of the cases it froze.
- **Composition for 2025.** FR: 24 changed, 22 unchanged, 3 new, 1 not
  legislative. ES: 9, 40, 0, 1. IE: 8, 36, 3, 3. LT: 7, 40, 0, 3.

```bash
uv run nomokrisis-eval run-benchmark panel --year 2025 --model <proposer>
```

The report adds one line per country.

**The Netherlands joined the panel on 24 Nov 2026** (§10.11): 50 parameters
drawn the same way, 38 changed, 10 unchanged, 2 new. The draw is made per
country, so the 200 cases of the other four are unchanged and
`run-benchmark panel` now runs 250. `run-benchmark NL, --year 2025` runs the
Dutch 50 alone.

### 10.3 Three fixes for the right values that were being refused

In the 16 Nov French run, about 38 of MiniMax's 54 rejected proposals had the
right value, most refused by the verbatim-quote check. Three fixes followed
(prompt 0.15.0): typographic variants of an apostrophe, a quotation mark or a
dash count as one character; a misquote of a circular gets its extra attempt;
the proposer quotes one run of consecutive characters from a table. The
anti-hallucination guarantee is unchanged: a quote must still be found in the
cited chunk. Details: [history §10.3](jrc_models_benchmark_history.md).

### 10.4 Newer open-weight models

Candidates were chosen on published specifications: open weights, a licence
a public body can use, a context window of 200k tokens or more, tool calling,
and a hosting footprint no larger than MiniMax M2.7.

| Model | Size on disk | Licence | Context | OpenRouter price in / out ($/M tokens) |
|---|---|---|---|---|
| MiniMax M2.7 (at JRC until its removal) | 230 GB | MiniMax non-commercial | 196k | 0.21 / 0.84 |
| DeepSeek V4 Flash 0731 | 167 GB | MIT | 1M | 0.06 / 0.18 |
| GLM-5.3-Flash | 204 GB at 4-bit, 328 GB at 8-bit | MIT | 1M | 0.04 / 0.078 |
| Qwen3.8-27B | 31 GB, one GPU | Apache 2.0 | 262k | 0.15 / 1.875 |
| Gemma 4 31B | 33 GB at 4-bit, one GPU | Apache 2.0 | 262k | 0.20 / 0.40 |

Not tested: MiniMax M3.1 Flash (larger than M2.7, and public benchmarks show
it answering almost every question rather than abstaining), the Qwen Max
models (no open weights), DeepSeek V4.1 and Kimi K3 (two to ten times the
size).

**At JRC (information from the user, 8 Dec 2026).** GPT@JRC now offers
GLM-5.3-Flash and Qwen3.8-27B-FP8 (served there as `glm-5.3-flash` and
`qwen3.8-27b-fp8`, see `.env.example`). MiniMax will be removed from JRC.

### 10.5 Results on 40 French parameters

All runs use the same 40 parameters (`--sample 40 --seed 1`, France,
2024 → 2025). The two 16 Nov rows are those runs restricted to the same 40
cases.

**The critique model differs between rows.** In the 17 Nov runs the model
under test proposes and **gpt-6.1-sol critiques** (the `.env` default was left
in place; `eval.runs.resolved_critique_model` records it). The 16 Nov MiniMax
run was all-MiniMax. The 17 Nov rows therefore measure each model as a
proposer under a GPT critique, not a configuration JRC can deploy. The panel
runs of the open models use the model as its own critique.

| Model | Code | Ready to accept | Wrong proposals | Not found | Rejected | Crash | Prompt / completion tokens |
|---|---|---|---|---|---|---|---|
| GPT (luna + sol) | 16 Nov | 72.5 % (29/40) | 6.5 % (2/31) | 7 | 2 | 0 | 6.4 M / 0.09 M |
| **DeepSeek V4 Flash 0731** | 17 Nov | **72.5 %** (29/40) | 3.3 % (1/30) | 3 | 2 | 5 | 5.9 M / 0.41 M |
| **MiniMax M2.7** | 17 Nov | **62.5 %** (25/40) | 3.8 % (1/26) | 8 | 6 | 0 | 6.5 M / 0.17 M |
| GLM-5.3-Flash | 17 Nov | 60.0 % (24/40) | 0 % (0/24) | 1 | 4 | 11 | 4.7 M / 0.55 M |
| Qwen3.8-27B | 17 Nov | 56.8 % (21/37) | 0 % (0/21) | 5 | 10 | 1 | 7.2 M / 0.82 M |
| MiniMax M2.7 | 16 Nov | 32.5 % (13/40) | 27.8 % (5/18) | 16 | 5 | 1 | 9.7 M / 0.32 M |
| Gemma 4 31B | 17 Nov | 2.5 % (1/40) | 0 % (0/1) | 4 | 35 | 0 | 17.2 M / 0.63 M |

Run ids: `eval-20261117T064637Z-minimax-minimax-m2-7-b691f2`,
`eval-20261117T072603Z-deepseek-deepseek-v4-flash-0731-50f7fd`,
`eval-20261117T075821Z-z-ai-glm-5-3-flash-826142`,
`eval-20261117T083952Z-google-gemma-4-31b-it-07b62b`,
`eval-20261117T100323Z-qwen-qwen3-8-27b-776a40`.

What the sample shows (the full reading and its limits:
[history §10.5](jrc_models_benchmark_history.md)):

- **40 cases, one run per model, France only.** One case is 2.5 points, so
  only the large differences mean anything.
- **The 17 Nov rows have a GPT critique.** They measure each model as a
  proposer, not a configuration JRC can deploy.
- **The DeepSeek, GLM and one Qwen crash are a setting.** All are "token limit
  (16384) exceeded before any response": these are reasoning models and their
  thinking counts against the output cap of §7.1. The cap is now 65,536 for
  DeepSeek, GLM and Qwen (`ROUTED_MAX_OUTPUT` in `nomos_llm/providers.py`).
  The crashed cases have not been re-run.
- **Qwen3.8-27B** is the first single-GPU model that works on this task. Its
  last 3 cases failed on the OpenRouter budget and are left out (37 cases).
- **Gemma 4 31B does not fill the answer structure**: 35 of 40 proposals were
  rejected.
- **GLM-5.3-Flash and Qwen3.8-27B are the two models GPT@JRC now offers**
  (§10.4). Qwen3.8-27B has since been run on the panel (§12); this row is
  still the only result for GLM-5.3-Flash.

### 10.6 The panel with GPT (17 Nov)

GPT (gpt-6-luna proposing, gpt-6.1-sol critiquing) was the first model run on
the panel, on the 17 Nov code (prompt 0.15.0, agent 0.9.2). The first run,
made while web search was unavailable, scored 63.0 % (121/192). It also
exposed a regression on Lithuanian act titles, fixed the same day. Both are in
[history §10.6](jrc_models_benchmark_history.md).

**Second run, with web search restored.** Same panel, same code plus the
Lithuanian fix, run id `eval-20261117T154224Z-gpt-6-luna-f86a84` (20.0 M
prompt tokens, 0.44 M completion tokens). **This is the GPT reference for the
panel.**

| Country | Ready to accept | Wrong proposals | Not found | Rejected |
|---|---|---|---|---|
| **All four** | **64.1 %** (123/192) | 6.1 % (8/131) | 55 | 6 |
| France | 83.7 % (41/49) | 8.9 % (4/45) | 2 | 2 |
| Lithuania | 89.4 % (42/47) | 0 % (0/42) | 4 | 1 |
| Spain | 55.1 % (27/49) | 6.9 % (2/29) | 18 | 2 |
| Ireland | 27.7 % (13/47) | 13.3 % (2/15) | 31 | 1 |

- **Web search changes almost nothing**: 64.1 % against 63.0 %. The two runs
  differ by one or two cases per country, which also shows the run-to-run
  noise of the panel (about 2 points per country).
- **Ireland is not a missing-act problem.** The scout fetched acts for 27
  Irish cases and 31 were still not found. Ireland publishes acts as enacted,
  with no consolidated text in the corpus. The model finds the figure in a
  Finance Act (the €13,000 USC exemption threshold in Finance Act 2015) and
  then declines it under the rule of §7.2 and prompt 0.14.0: an old amending
  provision is not the law in force. For Ireland that rule needs either the
  Law Reform Commission's Revised Acts in the corpus, or an exception.
- **Spain is unchanged** with web search: 18 not found, the regional texts.

### 10.7 The three models on the panel (18 Nov)

Same panel, same code and corpus as the second GPT run of §10.6. MiniMax M2.7
and DeepSeek V4 Flash 0731 each propose **and** check their own proposals, as
they would on a server that hosts one model. GPT keeps its second, stronger
model as critique.

Ireland and Spain were run again after corpus changes: §10.9 and §10.10 hold
their later figures and the later panel totals.

| Model | Ready to accept | Wrong proposals | Not found | Rejected | Error |
|---|---|---|---|---|---|
| GPT (gpt-6-luna + gpt-6.1-sol) | **64.1 %** (123/192) | 6.1 % (8/131) | 55 | 6 | 0 |
| DeepSeek V4 Flash 0731 | **62.0 %** (119/192) | 9.2 % (12/131) | 57 | 1 | 3 |
| MiniMax M2.7 | **59.9 %** (115/192) | 10.9 % (14/129) | 57 | 4 | 2 |

Ready to accept, per country:

| Country | GPT | DeepSeek V4 Flash | MiniMax M2.7 |
|---|---|---|---|
| Lithuania (47) | 89.4 % (42) | 78.7 % (37) | 76.6 % (36) |
| France (49) | 83.7 % (41) | 77.6 % (38) | 71.4 % (35) |
| Spain (49) | 55.1 % (27) | 57.1 % (28) | 53.1 % (26) |
| Ireland (47) | 27.7 % (13) | 34.0 % (16) | 38.3 % (18) |

Runs: `eval-20261117T154224Z-gpt-6-luna-f86a84`,
`eval-20261117T182122Z-minimax-minimax-m2-7-27c681`,
`eval-20261118T082143Z-deepseek-deepseek-v4-flash-0731-8860ce`. For both open
models `eval.runs.resolved_critique_model` is the model itself.

What the runs show:

- **The three models are within a few points.** Four cases separate DeepSeek
  from GPT and four separate MiniMax from DeepSeek, out of 192. Two GPT runs
  of the same panel already differed by two cases (§10.6), so this run does
  not rank DeepSeek above MiniMax with any confidence.
- **Where the corpus is good, GPT is ahead.** In Lithuania and France GPT
  leads by 6 to 13 points. In Spain the three are level: the limit there is
  the missing regional texts, not the model.
- **The open models make more wrong proposals**: 9 % and 11 % of their
  answers against 6 % for GPT. In Lithuania none of the three makes any.
- **Ireland favours the open models for a bad reason.** In the eight Irish
  cases MiniMax answered and GPT declined, MiniMax quotes old acts (Pensions
  (Amendment) Act 2002, Social Welfare Act 2006, Finance Act 2011, the
  repealed 1993 Consolidation Act). Its own critique does not apply the rule
  that an old amending provision is not the law in force. Six of the eight
  are right and two are wrong.
- **DeepSeek leaves the start date empty.** On its first pass DeepSeek scored
  55.2 % (106/192): 14 proposals with the right value were refused because
  `valid_from` was missing, which never happened with GPT or MiniMax. A
  missing start date no longer blocks a proposal that confirms the value
  already held, since a confirmation exports no date
  (`pipeline._check_dates`). The 14 cases were run again: 13 passed, 4 of
  them through the new rule and 9 because DeepSeek gave a date this time. So
  those 14 cases had a second draw that the other models' failed cases did
  not have, and the fair figure for DeepSeek lies between 57 % and 62 %.
- **Errors.** DeepSeek: three cases stopped on the 65,536-token output limit
  before any answer. MiniMax: two cases stopped on a malformed structured
  answer. None was re-run.
- **Cost and speed.** DeepSeek writes five times more output than MiniMax
  (5.6 M tokens against 1.1 M; GPT 0.44 M) and is the slowest per case
  through OpenRouter (221 s on average, MiniMax 197 s, GPT 95 s). Speed on
  JRC's own hardware was not measured.

### 10.8 Next steps

1. **Ireland**: ingest the Law Reform Commission's Revised Acts
   (consolidated texts). Decided on 17 Nov, to be done now that the three
   panel runs are complete. The panel is then re-run with all three models:
   the runs of §10.7 are the "before" figures. *Done on 18 Nov: §10.9.*
2. **Spain**: check that regional parameters are searched in their
   community's texts. *Regional consolidated texts loaded on 18 Nov: §10.9.*
3. **Model choice for JRC.** The panel does not show DeepSeek V4 Flash 0731
   scoring clearly above MiniMax M2.7. Its other advantages stand: MIT
   licence, 167 GB against 230 GB, 1M-token context. Before proposing the
   switch, repeat the panel once per model to measure the noise, and check
   DeepSeek's chat template and tool-call parser on JRC's serving stack (vLLM
   or SGLang). Its long outputs may also make it slower there. *Since 8 Dec
   2026 the models GPT@JRC offers are GLM-5.3-Flash and Qwen3.8-27B-FP8, and
   MiniMax is to be removed (§10.4): see the open items.*
4. **Make the self-critique apply the amending-provision rule** mechanically
   (the cited version's start date is known), instead of leaving it to the
   critique model: it is the rule the open models do not apply.
5. The crashed DeepSeek and GLM sample cases (§10.5) are not re-run: the
   panel replaces that sample.
6. **Remaining lever for every model: the choice of figure.** A weak critique
   still accepts the 1 October revaluation for the 1 July amount (§9.4). Where
   EUROMOD holds «(a\*9 + b\*3)/12» for year Y-1, `b` is the amount in force
   at the start of year Y, which a mechanical check could use.

### 10.9 Ireland and Spain run again with consolidated texts (18 Nov, evening)

Two corpus changes, then the 50 Irish and the 50 Spanish panel cases run
again with the three models (same prompt, same cases; runs 238–243).

- **Ireland.** The Law Reform Commission publishes Revised Acts: one page per
  act, current state only. Three are ingested as their own instruments
  (source `IE-LRC`): Social Welfare Consolidation Act 2005, Finance (Local
  Property Tax) Act 2012, Childcare Support Act 2018. The Taxes Consolidation
  Act 1997 is not published there.
- **Spain.** BOE's consolidated API also serves the autonomous communities'
  consolidated tax texts under regional gazette ids (`BOA-d-2005-90006`). The
  adapter and the scout accepted `BOE-A-…` only, so the scout found these
  texts and dropped them. About 35 regional acts are now loaded.

Ready to accept, before → after (wrong proposals after):

| | GPT | MiniMax M2.7 | DeepSeek V4 Flash |
|---|---|---|---|
| Ireland (47) | 13 → 11 (1 of 12) | 18 → 21 (3 of 24) | 16 → 19 (2 of 21) |
| Spain (49) | 27 → 28 (4 of 32) | 26 → 29 (2 of 31) | 28 → 27 (2 of 29) |
| Panel (192) | 123 → 122, 63.5 % | 115 → 121, 63.0 % | 119 → 120, 62.5 % |

Panel wrong proposals are now 9 for each model (GPT 9 of 131, MiniMax 9 of
130, DeepSeek 9 of 130). The three models are within one point: the model is
no longer what limits the score.

In short: a current-state consolidation helps and hurts in Ireland (GPT gains
5 Irish social-welfare cases and loses 7 it had right, 6 of them Local
Property Tax), and Spain moves by one to three cases, inside the noise. Case
by case: [history §10.9](jrc_models_benchmark_history.md).

Open choice: let an older amending provision count when the consolidated
article held starts after the reference date. It would recover GPT's
property-tax cases, changes the prompt version, and so needs the panel run
again for the three models.

Client charts: `jrc_summary_simple.svg` (one bar per model) and
`jrc_summary_by_country.svg` (per country).

### 10.10 Ireland after the held-figure search and statutory instruments (19 Nov)

Two changes, then the 50 Irish panel cases run again with the three models
(prompt unchanged; runs 244–246, against 238–240).

- **Search for the figure EUROMOD holds** (`heldvalue.py`, last leg of
  `retrieve`). An Act that amends by substitution names the old figure and
  shares no word with the parameter's description: Finance Act 2024 s. 3,
  «the substitution of “€2,000” for “€1,875”». Retrieval now adds up to 4
  passages of texts entered into force in the year before the reference
  date, or by year end, that state the held figure. It applies to every
  country; only Ireland was run again.
- **Statutory instruments** (`countries/ie/si.py`). eISB serves them as one
  print page with no structure markup; the text is cut on the regulations'
  own numbering and on «SCHEDULE n». 43 are loaded (the ones the scout had
  found in runs 238–240), and the scout now accepts `2024/si/747` ids. An
  S.I. is held **as made**: a later amendment or revocation is not marked.

Ready to accept, before → after (wrong proposals after):

| | GPT | MiniMax M2.7 | DeepSeek V4 Flash |
|---|---|---|---|
| Ireland (47) | 11 → 15 (3 of 18) | 21 → 27 (6 of 33) | 19 → 23 (4 of 27) |
| Panel (192) | 122 → 126, 65.6 % | 121 → 127, 66.1 % | 121 → 125, 65.1 % |

Panel wrong proposals: GPT 11, MiniMax 12, DeepSeek 11 (they were 9 each).

What changed, case by case: [history §10.10](jrc_models_benchmark_history.md). One point is for the Irish
national team:

- **Two new "wrong" proposals where the law probably is right.** All three
  models propose €191.10 for `$bunct_Rate3`, quoting Social Welfare Act 2024
  «the substitution of “€191.10” for “€181.70”»; EUROMOD holds 191.9, which
  reads like a typing slip. All three propose 2.11 % for
  `$tscer_prsiB_rate`, quoting S.I. 534 of 2024 (PRSI up 0.1 point on
  1 October 2024); EUROMOD still holds 2.01 %. Neither is one unit of
  precision away, so neither counts as an «EUROMOD off the law» finding.
  They are worth sending to the Irish national team.

Still not ready for any model: 17 of 47 (25 before). Two of them are the
probable EUROMOD errors above. The largest groups left are the HAP
thresholds and deduction (set by a scheme, not by an S.I.), one-off lump
sums and the energy credit (Budget measures), and the standard rate band
and the employer PRSI schedule (in the corpus, still not found).

### 10.11 The Netherlands joins the panel (24 Nov 2026)

**The 50 parameters.** The Dutch benchmark has 126 cases for 2025 (96
changed, 25 unchanged, 4 new, 1 not legislative). The panel takes 50 of them
with the fixed stratified draw of §10.2: 38 changed, 10 unchanged, 2 new,
over 14 policies (tax credits 9, social assistance 6, general constants 6,
health-care allowance 5, housing benefit 4, child budget 4, income tax 3,
others 13). Three in four Dutch parameters change each year, the highest
share of the five countries, because most amounts are indexed.

**Results, GPT (gpt-6-luna, checked by gpt-6.1-sol).**

| Run | Ready to accept | Wrong proposals | Left to the analyst |
|---|---|---|---|
| Baseline, prompt 0.15.0 (run 247) | 54 % (27/50) | 5 of 32 | 18 |
| After the fixes below, prompt 0.16.0 (run 253) | 64 % (32/50) | 3 of 35 | 15 |
| With the Staatscourant (run 260) | **66 % (33/50)** | 3 of 36 | 14 |

Run 248, between the two, lost 5 cases to Azure rate limits (HTTP 429) and is
not a measurement. Run 253 used 2 cases at a time instead of 4.

**What was wrong, and what was changed** between run 247 and run 253: the
editors' notes that carry the indexed amounts are kept (marked `[Red: …]`),
annexes are loaded, the 1 July versions are loaded, the parameters EUROMOD
holds at their January amount are read on 1 January (`start_of_year`), an
older version is shown as "superseded" instead of "repealed", two rounding
errors are fixed, and web-search results the selection step rejected are no
longer ingested. Details: [history §10.11](jrc_models_benchmark_history.md).

**The other four countries on the same code (run 261, 24 Nov).** The prompt
changed (0.16.0: the editors' note, "superseded"), and so did the web
search, the rounding and the lookup of named sources, so the 200 cases of
France, Spain, Ireland and Lithuania were run again with GPT-6 Luna and
compared case by case with each country's latest earlier run.

| Country | Earlier run | Ready to accept, before | Run 261 | Wrong proposals, before | Run 261 |
|---|---|---|---|---|---|
| Spain | 241 (18 Nov) | 57 % (28/49) | 65 % (32/49) | 4 of 32 | 2 of 34 |
| France | 235 (17 Nov) | 84 % (41/49) | 76 % (37/49) | 4 of 45 | 6 of 43 |
| Ireland | 244 (19 Nov) | 32 % (15/47) | 40 % (19/47) | 3 of 18 | 3 of 22 |
| Lithuania | 235 (17 Nov) | 89 % (42/47) | 87 % (41/47) | 0 of 42 | 0 of 41 |
| Total | | 126 of 192 | 129 of 192 | 11 | 11 |

No case was lost to the changes of 23–24 Nov. France lost five cases and
gained one. Two of the five had a cause in the corpus (superseded editions of
a BOFiP document shown as in force, a part heading lost by the parser); both
were fixed on 24 Nov and are right again in run 262 below. Case by case:
[history §10.11](jrc_models_benchmark_history.md).

**The 18 cases not ready in run 253.**

| Group | Cases | Why |
|---|---|---|
| EUROMOD's value is the doubtful one | 2 | The income-tax schedule group in the export lacks the first band's upper limit, so the expected second band starts at 0; the agent proposes 38 441, as in Wet IB 2001 art. 2.10. The maximum premium wage is € 75.864 in the 2025 regulation; EUROMOD holds 75 860. |
| Tax credits above pension age | 4 | The reduced credits are computed from the general credit and the premium rates; no act states them. One wrong proposal (the general schedule offered for the pension-age one, passed by the check). |
| Constants of the model | 4 | Average health premium, sick-pay day counts, `$mc_my`: not legislation. Left unflagged for the national team to decide. |
| Abolished scheme | 2 | The ouderentoeslag ended in 2016; EUROMOD keeps its last amounts. |
| Amounts not in the acts held | 3 | AOW pension, maximum daily wage and Wlz premium rate: no text held stated them. See the Staatscourant paragraph below for what became of each. |
| Health-care allowance, derived | 3 | Income ceilings and flat amounts computed from four figures in three acts; the agent does not assemble them. |

Without the two cases where EUROMOD is doubtful and the six that are not
legislation, the agent is ready on 32 of 42.

**Also found in the Dutch 2025 model.** Four social-assistance amounts are
typed with a space, «1345. 45#m» and «1293. 21#m», and cannot be read as
numbers; they are left out of the benchmark. In the full-country run of
23 Nov the agent proposed 1 345,45 for them.

**The Staatscourant as a source (run 260).** The Dutch adapter now reads
Staatscourant publications (`cli instrument nl stcrt-2024-39288`). The gain is
one case net, not the five expected. One result is for the national team: the
note to the 2025 standard-premium regulation states the estimated average
premium, € 1.880; EUROMOD holds 1 905. Details: [history §10.11](jrc_models_benchmark_history.md).

**Next for the Netherlands.** The holiday allowances of the AOW and the Anw
(the SVB publishes them; no dated official document found yet).

**The other two models on the Dutch 50 (25 Nov).** Same cases, same code
and prompt (0.16.0) as GPT's run 260; each model checks its own proposals.

| Model | Run | Ready to accept | Wrong proposals | Left to the analyst |
|---|---|---|---|---|
| GPT (gpt-6-luna, checked by gpt-6.1-sol) | 260 | 66 % (33/50) | 3 of 36 | 14 |
| DeepSeek V4 Flash 0731 | 264 | 64 % (32/50) | 4 of 36 | 14 |
| MiniMax M2.7 | 263 | not finished | | |

DeepSeek is one case behind GPT, inside the noise of one case in 50.
MiniMax could not be measured: OpenRouter's upstream provider answered
HTTP 429 to most calls, even one case at a time. After four retries
15 minutes apart, 13 of the 50 cases are still crashes (12 rate limits, one
empty response); the run is resumable once the limit lifts (delete its
error rows, then `nomokrisis-eval resume <run> -j 1`).

Client charts rebuilt with the Netherlands: `jrc_summary_simple.svg` and
`jrc_summary_by_country.svg`, generated by `jrc_summary_charts.py` (counts
from `benchmark-report`). The Dutch rows are kept out of the four-country
total, which was measured on the older prompt.

Run 262 (24 Nov, GPT-6 Luna) then ran every French parameter EUROMOD holds
a 2025 value for, 345 cases: 83 % ready to accept (282 of 340), 14 wrong
proposals of 296, 17 cases where EUROMOD is one unit off the law. On the 50
panel cases inside it, 42 of 49 are ready (37 in run 261, 41 in run 235)
and 3 proposals are wrong (6 in run 261). The two cases with a cause in the corpus are right again:
`$bched_lim1` 28 444 and `$tscxcnkrd_dedyem_rate` 0.068, from the law.
`$tpr_threshold4`, `$bsa00_hp_amt5` and `$bhl_max_amt3` were gained as
well; `$bunmt_bonus3` is still unstable (refused by the critique).

## 11. Where the tokens go, and two savings (1 Dec 2026)

A self-hosted model has no price per token, but it has a throughput: fewer
tokens per parameter means more parameters per hour. This section measures
where the prompt tokens go, on the Phoenix spans of the runs already made (no
new benchmark run), and describes what agent 0.10.0 changes.

### 11.1 Where they go

Runs of 18–25 Nov 2026, all models, prompt tokens:

| Step | Calls | Prompt tokens | Share |
|---|---|---|---|
| First proposal of a parameter | 1 669 | 50.0 M | 31 % |
| Proposal after a gap-fill round (new extracts added) | 1 108 | 55.7 M | 35 % |
| Proposal retried on the same extracts (critique feedback) | 176 | 5.3 M | 3 % |
| Critique | 1 466 | 45.2 M | 28 % |
| Scout (search queries, candidate selection) | 2 346 | 2.3 M | 1 % |

- A proposal reads about 80 000 characters of law in 25 extracts. A
  proposal after a gap-fill round reads 152 000: what it had already read
  plus what the round found.
- Gap-fill is the largest item, and 72 % of those proposals end "not found"
  again (4 062 of 5 605 since 1 Nov; the first round succeeds in 34 % of
  cases, the second in 17 %).
- The critique reads the same extracts as the proposal it checks.

### 11.2 Saving 1: an answer is not asked for twice because of a spelling

When a structured answer does not match the schema, the model is asked
again, and the whole prompt is sent again. MiniMax M2.7 writes "no value" as
the string `"null"` where the schema expects `null` or nothing:
`"valid_from": "null"` (562 answers), `"legal_status": "null"` (430), a field
the schema does not have set to `"null"` (444), `"operands": null` (148).

| Model, proposals 15 Oct – 25 Nov | Prompt tokens | Spent on repeated calls a lenient reading avoids |
|---|---|---|
| MiniMax M2.7 | 141.6 M | **42.0 M (30 %)**, 794 calls |
| DeepSeek V4 Flash 0731 | 34.6 M | 2.2 M (6 %), 49 calls |
| Mistral Small 3.2 | 31.0 M | 1.7 M (6 %), 43 calls |
| GPT (gpt-6-luna) | — | none: it does not make the mistake |

The answers are now read for what they say (`schema.LenientOutput`): a
`"null"` string is no value, an unknown field is dropped, `"operands": null`
is the empty list, a date given as «2025» or «2025-04» is the first day of
that period (the last day for `valid_to`). Of MiniMax's 599 recorded
validation failures, 593 now parse without a second call. Nothing that
protects the result is loosened: the quote is still checked character for
character, the schema sent to the model is unchanged, an ambiguous date
(«2024.1») is still refused.

**This is the saving that matters for a JRC deployment on MiniMax: about
30 % of its proposal tokens, with no change in what it proposes.**

### 11.3 Saving 2: the critic is not asked what it cannot change

The quote check, the operand check, the date check and the range check are
mechanical, and the critic's three answers are each combined with them by
"and". A proposal the mechanical checks refuse therefore fails whatever the
critic answers. The critic was still called: 992 of 7 074 critic calls
since 1 Nov, 38 M of its 240 M prompt tokens (16 %). It is no longer called
for those. The retry works from the mechanical feedback (the passage that
was misquoted, the operand that failed), and such a refusal earns one more
attempt, so the critic's first objection, on the attempt it can judge, is
never the run's last word. `WORKFLOW_CRITIC_ON_REFUSED=true` restores the
old behaviour for a comparison run.

### 11.4 What was tested and not adopted

Two ideas were tested on recorded runs (method and tables:
[history §11.4](jrc_models_benchmark_history.md)):

- **Shortening what a gap-fill retry reads.** Not safe: of the 1 543 gap-fill
  proposals that found the value, 527 (34 %) cite an extract the model had
  already read, and the best rule tested still drops the cited extract in 200
  of the 527 cases. Gap-fill retries are left whole.
- **Giving the critic fewer extracts** (`WORKFLOW_CRITIQUE_FOCUS`, off by
  default). On 90 recorded critiques replayed through gpt-6.1-sol, the reduced
  set never rejected a proposal the full critique accepts, but it let through
  4 of 34 proposals the full critique rejects. The setting stays off.

### 11.5 Checked on the live model

Four recorded MiniMax proposal prompts that had each needed two or more
calls were each answered in one call with agent 0.10.0:
[history §11.5](jrc_models_benchmark_history.md).

### 11.6 Measured on the panel (1–2 Dec 2026)

The 250-case panel was run four times with `openrouter/minimax/minimax-m2.7`
proposing and judging itself, in pairs: the new defaults against
`WORKFLOW_CRITIC_ON_REFUSED=true` (the critic called as before), so that
saving 2 is the only difference within a pair. Saving 1 is on in all four.

**OpenRouter errors.** The first pair (agent 0.10.0, 4 cases at once) lost
81 and 97 cases to provider errors and cannot be read. The second pair (agent
0.10.2, 2 cases at once) lost 40 and 49 cases. The retry changes of agents
0.10.2 and 0.10.3: [history §11.6](jrc_models_benchmark_history.md).

**Saving 2, on the 190 cases both runs of the second pair finished:**

| 190 cases, agent 0.10.2 | Critic always asked | Critic skipped on a mechanical refusal |
|---|---|---|
| Right value | 143 | 144 |
| LLM calls | 743 | 767 (+3 %) |
| Prompt tokens | 10.10 M | 9.89 M (**−2 %**) |
| Completion tokens | 516 k | 551 k (+7 %) |

Accuracy holds: 4 cases gained, 3 lost, within the noise of two runs of the
same code. The saving is small: the critic was skipped on 22 of 295
critique steps, and each skip earns one more proposal attempt, which costs
a whole proposal prompt. The comparison also found a misquote that got no
hint (agent 0.10.1): a quote from item 3) of a list whose items repeat the
same words aligned across all items, `closest_passage` gave up, and MiniMax
repeated the same one-letter misquote three times. It now searches
quote-sized windows.

**Saving 1 cannot show on OpenRouter any more.** Since 25 Nov OpenRouter
serves MiniMax M2.7 through Groq alone. Groq checks a tool call against the
schema itself and refuses it instead of passing it on: 905 (30 %) of the
2 989 MiniMax calls of 2 Dec. The answers the lenient reading would rescue
never arrive. Call counts per day: [history §11.6](jrc_models_benchmark_history.md).

That share matches the share of proposals that broke the schema while
other hosts served the model. Each proposal answer of the 17 Nov panel run
(FR+ES+IE+LT, 200 cases, agent 0.9.2) was checked against the schema sent to
the model: 141 of 507 proposal answers break
it, 138 of them by a `"null"` string. Their prompts are 5.9 M of the run's
22.5 M proposal prompt tokens: **26 %**. That is what saving 1 avoids on
such a host, and it is a lower bound: a repeated prompt also carries the
refused answer, and the second answer can fail too. None of the 476
critique answers broke the schema.

**What this means for JRC.** It depends on how the self-hosted server
handles a tool call that does not fit the schema:

- **Passes it on** (vLLM's tool-call parsers do, without guided decoding):
  the model behaves as on 17 Nov, and saving 1 is about a quarter of the
  proposal tokens.
- **Constrains decoding to the schema:** the mistake cannot be made, and
  saving 1 neither costs nor saves anything.
- **Refuses the call, as Groq does:** only Groq's endpoint does this, and it
  is the worst case.

The two savings together are therefore about 26 % + 2 % of MiniMax's
proposal tokens on a host that passes answers on. The 26 % is computed on
recorded answers, not measured in a live A/B. Whether reading the first
answer leniently changes the outcome against the second answer the old
code got is not measured either. Measuring both needs a host that passes
answers on: MiniMax's own OpenAI-compatible API, declared as an endpoint in
`.env` with no code (`MINIMAX_LLM_BASE_URL`, `MINIMAX_LLM_API_KEY`), or
GPT@JRC once it serves MiniMax.

Runs: `eval-20261201T220211Z-…-e67ec7` / `…-1761a5` (0.10.0, unreadable),
`eval-20261202T075223Z-…-6011a9` (defaults) /
`eval-20261202T133640Z-…-618988` (critic always asked).

**Models at JRC since 8 Dec 2026 (information from the user).** GPT@JRC now
offers GLM-5.3-Flash and Qwen3.8-27B-FP8, and MiniMax will be removed from
JRC. For this document:

- **The MiniMax M2.7 results stay as measured.** They describe a model JRC is
  retiring.
- **The two savings were measured on MiniMax's answers.** Whether GLM-5.3-Flash
  or Qwen3.8-27B write `"null"` strings the same way is not measured.
- **Results held for the two new models:** the 40 French parameters of §10.5
  (GLM-5.3-Flash 60.0 %, Qwen3.8-27B 56.8 % ready to accept), through
  OpenRouter, under a GPT critique, on prompt 0.15.0; and, for Qwen3.8-27B
  only, the panel run of §12.
- **Names.** On OpenRouter: `z-ai/glm-5.3-flash`, `z-ai/glm-5.3-flashx-legal`
  and `qwen/qwen3.8-27b`. At GPT@JRC: `glm-5.3-flash` and `qwen3.8-27b-fp8`.
  All are listed in `nomos-llm/src/nomos_llm/providers.py`.
- **The host question above** (MiniMax's own API, or GPT@JRC serving MiniMax)
  only matters now if the same mistake is found in the models JRC keeps.

### 11.7 Next

1. A live A/B of saving 1 on a host that does not refuse malformed tool
   calls (§11.6), comparing agent 0.10.x with saving 1 on and off. It needs
   a switch for the lenient reading, which does not exist yet.
2. On OpenRouter, MiniMax's answers could be asked for as JSON text
   (pydantic-ai `PromptedOutput`) instead of a tool call, which Groq does
   not check. That changes every request, so it needs its own panel
   comparison, and it would no longer be how JRC calls the model.
3. Saving 2 adds an attempt for each call it saves. Without that extra
   attempt it would save its whole share of the critic's tokens, but a
   misquote would no longer get its second try.
4. The remaining large item is the gap-fill proposal (35 % of the tokens,
   72 % of them ending "not found" again). Sending less is not safe (§11.4);
   the lever is a first proposal that refuses less often when the value is
   in view, which is a question of accuracy as much as of tokens.
5. Parameters that read the same article (the rates of one schedule, the
   amounts of one decree) are each run on their own. Running them as one
   request per article would divide the evidence cost by the group size. It
   is the largest possible saving and a larger change.

## 12. GPT, Qwen3.8-27B and GLM-5.3-FlashX-Legal on the panel (8 Dec 2026)

### 12.1 Runs

The three runs use the same 250-case panel (50 parameters per country, 242 of
them legislative), prompt 0.20.0 and agent 0.10.4, with 4 cases at once.
`eval.runs` and the Phoenix traces agree on the models called.

| Run | Proposes | Checks | Run id |
|---|---|---|---|
| 301 | Qwen3.8-27B | itself | `eval-20261208T104113Z-qwen-qwen3-8-27b-fc9e0a` |
| 302 | GLM-5.3-FlashX-Legal | itself | `eval-20261208T131421Z-z-ai-glm-5-3-flashx-legal-83d878` |
| 304 | gpt-6.1-terra | gpt-6.1-sol | `eval-20261208T193514Z-gpt-6-1-terra-b9c76e` |

Runs 299, 300 and 303 of the same day are 5-case trials, not panel results.

GPT ran on Azure. The two other models ran through OpenRouter, with a 65,536-token
output limit. The proposing GPT model is not the one of the November runs
(gpt-6-luna).

**What these two models are to JRC.** GPT@JRC offers Qwen3.8-27B in its FP8
version. On OpenRouter the host was not fixed, so the numerical precision may
have varied between calls. GLM-5.3-FlashX-Legal is not the GLM-5.3-Flash that
GPT@JRC offers, and its result says nothing certain about that model.
OpenRouter links no published weights for it (checked 8 Dec), so whether JRC
could host it is not established.

### 12.2 Results

| Model | Ready to accept | Wrong proposals | Not found | Rejected | Error |
|---|---|---|---|---|---|
| GPT (gpt-6.1-terra + gpt-6.1-sol) | 71.1 % (172/242) | 9.0 % (17/189) | 47 | 6 | 0 |
| Qwen3.8-27B | 68.2 % (165/242) | **6.2 %** (11/176) | 47 | 17 | 2 |
| GLM-5.3-FlashX-Legal | **71.9 %** (174/242) | 14.7 % (30/204) | 32 | 4 | 2 |

Not found / rejected / error, per country (ready and wrong are in
[Current results](#current-results)):

| Country | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal |
|---|---|---|---|
| Lithuania | 4 / 2 / 0 | 4 / 2 / 0 | 6 / 0 / 0 |
| France | 3 / 0 / 0 | 6 / 3 / 0 | 0 / 1 / 1 |
| Spain | 9 / 1 / 0 | 14 / 4 / 0 | 7 / 2 / 0 |
| Ireland | 20 / 3 / 0 | 11 / 6 / 2 | 12 / 1 / 1 |
| The Netherlands | 11 / 0 / 0 | 12 / 2 / 0 | 7 / 0 / 0 |

Tokens, time and cost:

| | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal |
|---|---|---|---|
| Prompt / completion tokens | 16.0 M / 0.26 M | 18.3 M / 7.2 M | 16.3 M / 8.5 M |
| Average time per case | 55 s | 142 s | 292 s |
| Whole run | 59 min | 2 h 32 | 5 h 13 |
| Cost | not measured (Azure) | about $15 | about $17 |

### 12.3 Reading the results

- **The three are close on ready to accept.** Nine cases of 242 separate the
  highest from the lowest. Against Qwen, GPT gains 23 cases and loses 16;
  against GLM Legal, it gains 14 and loses 16.
- **The country still decides.** GPT is ahead of Qwen in France (+6) and Spain
  (+7) and behind it in Ireland (−6). Lithuania and the Netherlands are level
  to within one case for all three.
- **Ireland pulls GPT down.** It finds no value for 20 of the 47 Irish
  parameters. Without Ireland (195 parameters), ready to accept is GPT 79.0 %,
  GLM Legal 76.9 %, Qwen 72.3 %.
- **GLM Legal makes the most wrong proposals**: 30, against 17 and 11. All 11
  of Qwen's are also wrong with GLM Legal, and so are 15 of GPT's 17. Its own
  check rejects little (4 cases end rejected, 17 for Qwen). A critique that is
  too lenient would explain part of the difference; a run with another model
  as critique would show it.
- **Nine cases are wrong with all three models.** On eight of the nine, the
  three propose exactly the same answer, for example 0.0019 for the
  Spanish `$tscft_ee_rate5` where EUROMOD holds 0.0015. Three models agreeing
  points to the text they were given, the definition of the parameter or
  EUROMOD's value, rather than to the model. These cases should be checked by
  a person first.
- **Parameters that changed or are new in 2025** are the harder part. The
  proposed value matches EUROMOD's on 66 of 94 for GPT, 64 for GLM Legal and
  56 for Qwen.
- **Errors.** GPT: none. Qwen: two Irish cases stopped after repeated invalid
  answers. GLM Legal: one French and one Irish case used the whole output
  limit without answering. None was re-run.
- **Qwen and GLM Legal write about 30 times more output than GPT**, and are
  slower through OpenRouter.

**Recommendation.** For JRC, Qwen3.8-27B rather than GLM Legal. A wrong
proposal costs the reviewer more than a missing one, because it arrives with a
quote that passed the checks. Qwen makes the fewest, stays within 3 points of
GPT on ready to accept, and is the one GPT@JRC offers. Its cost against GPT is
in finding values that changed (56 against 66 of 94).

### 12.4 Against the November runs

GPT on 24 Nov (runs 260 and 261 added together, gpt-6-luna proposing, prompt
0.16.0, §10.11) had 66.9 % ready to accept (162/242) and 8.0 % wrong proposals
(14/176) on the same five countries. On 8 Dec it has 71.1 % and 9.0 %. The
proposing model, the prompt, the code and the corpus all changed in between,
so the gain cannot be credited to one of them.

### 12.5 Limits

- **One run per model.** Two runs of the same model differ by about 2 points
  per country (§10.6). The differences in ready to accept are too small to
  rank the three models. The gap in wrong proposals between GLM Legal and the
  other two is larger.
- **The critique differs.** GPT is checked by a second, stronger model; each
  other model checks itself, as on a server that hosts one model.
- **The runs followed one another**: Qwen, then GLM Legal, then GPT. Acts that
  the web search added to the corpus during one run were available to the
  next.
- **Wrong means different from EUROMOD's 2025 value.** The wrong proposals
  have not been checked by a person against the law.
- **Speed is that of Azure and OpenRouter**, not of JRC's servers.

## 13. European open-weight models

Sizes, languages and licences are those of the publishers' model cards on
Hugging Face, read on 15 Dec 2026. The project does not know JRC's hardware, so
the size of the published weights is compared with that of models JRC serves or
has served. Serving a model takes more memory than its weights alone.

### 13.1 Candidates

| Model | Publisher | Parameters (total / active) | Published weights | Context | Languages named on the card | Licence | Panel result |
|---|---|---|---|---|---|---|---|
| [Mistral Large 4](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B) | Mistral AI, France | ~1,000B / 52B | 1,061 GB; 610 GB in [NVFP4](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B-NVFP4) | 1M | 160+, every official EU language | Mistral's own, a modified MIT | 77.3 % ready to accept, 24 wrong (§13.3) |
| [Mistral Medium 3.5](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B) | Mistral AI, France | 128B, dense | 134 GB | 256k | "Dozens", French, Spanish, Dutch and English among them; Lithuanian not named | modified MIT, with exceptions for companies with large revenue | none |
| [Mistral Small 4](https://huggingface.co/mistralai/Mistral-Small-4-119B-2603) | Mistral AI, France | 119B / 6.5B | 121 GB | 256k | as Medium 3.5 | Apache 2.0 | none |
| [Apertus 1.5 70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B) | Swiss AI Initiative, Switzerland | 72B, dense | 145 GB | 262k | "A wide range" | Apache 2.0 | none |
| [Bienenelfe 1.1](https://huggingface.co/Aleph-Alpha/Bienenelfe-1.1) | Aleph Alpha, Germany | 75B / about 3.5B (the figure for version 1) | 78 GB | 262k | German and English only | Apache 2.0 | none |

For comparison, the published weights of models at JRC:

| Model | Parameters | Published weights | At JRC (8 Dec 2026) |
|---|---|---|---|
| GLM-5.3-Flash | 321B | 328 GB | offered |
| MiniMax M2.7 | 229B | 230 GB | to be removed |
| Qwen3.8-27B-FP8 | 28B | 31 GB | offered |
| Mistral Small 3.2 | 24B | 15 GB | offered |

Mistral Small 3.2 does not reliably call the output tool on long legal prompts, only 7 % correct so it has been discarded.

### 13.2 Reading the table

- **Mistral Large 4 is probably too large for JRC's current infrastructure.**
  Its weights are about three times those of GLM-5.3-Flash, and nearly twice
  in NVFP4, a format made for NVIDIA Blackwell GPUs. Its result (§13.3) shows
  what a very large European open-weight model can do on this task. It is not
  a proposal to deploy it.
- **Mistral Small 4 is the first one to test next.** Its weights are about half
  of MiniMax M2.7's, its licence is Apache 2.0, and it supports tool calling,
  which the pipeline needs. It is a different model from Mistral Small 3.2,
  which failed (§6).
- **Mistral Medium 3.5 comes second.** It is about the same size, but dense:
  every parameter is computed for each token, so it is slower to serve. Its
  licence needs checking for JRC.
- **Apertus 1.5 70B is a risk for this pipeline.** Its card says tool calling
  is not supported in thinking mode, and the pipeline gets its structured
  answers through tool calls, so it would have to run without thinking.
- **Bienenelfe 1.1 does not fit the five pilot countries.** Only Ireland's law
  is in one of its two languages. It could be tried if Germany or Austria is
  added.
- **Size alone does not decide the result.** Qwen3.8-27B, the smallest model in
  these tables, is within 3 points of GPT on ready to accept (§12.2).

### 13.3 Mistral Large 4 on the panel (15 Dec 2026)

**Run.** Run 306, `eval-20261215T100736Z-mistral-large-4-latest-abfaca`, with
the same 250 cases, prompt 0.20.0, agent 0.10.4, scoring and settings as the
runs of §12. Mistral Large 4 proposes and checks its own proposals. It ran on
Azure (deployment `mistral-large-4-latest`), at its default reasoning effort,
4 cases at once. Phoenix shows 776 model calls, all to that deployment, none
failed. Run 305 is a 5-case trial.

| Model | Ready to accept | Wrong proposals | Not found | Rejected | Error | Changed or new values found |
|---|---|---|---|---|---|---|
| **Mistral Large 4** | **77.3 % (187/242)** | 11.4 % (24/211) | 28 | 3 | 0 | **69 of 94** |
| GPT (gpt-6.1-terra + gpt-6.1-sol) | 71.1 % (172/242) | 9.0 % (17/189) | 47 | 6 | 0 | 66 of 94 |
| Qwen3.8-27B | 68.2 % (165/242) | **6.2 %** (11/176) | 47 | 17 | 2 | 56 of 94 |
| GLM-5.3-FlashX-Legal | 71.9 % (174/242) | 14.7 % (30/204) | 32 | 4 | 2 | 64 of 94 |

Not found / rejected / error for Mistral Large 4: Lithuania 3 / 0 / 0, France
1 / 0 / 0, Spain 5 / 1 / 0, Ireland 13 / 1 / 0, the Netherlands 6 / 1 / 0.

| | Mistral Large 4 | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal |
|---|---|---|---|---|
| Prompt / completion tokens | 15.4 M / 5.5 M | 16.0 M / 0.26 M | 18.3 M / 7.2 M | 16.3 M / 8.5 M |
| Average time per case | 230 s | 55 s | 142 s | 292 s |
| Whole run | 4 h 09 | 59 min | 2 h 32 | 5 h 13 |

The Azure cost was not measured. At OpenRouter's list price for the same model
on 15 Dec ($0.70 and $2.10 per million tokens) the run would cost about $22.

**Reading the result.**

- **It has the most values ready to accept of the four models**, and is first
  or level first in every country.
- **The lead holds case by case.** Against GPT it gains 22 cases and loses 7,
  against GLM Legal 20 and 7, against Qwen 27 and 5. These gaps are larger than
  those between the three other models, but each model has had one run only.
- **It leaves less to the analyst rather than being wrong less often.** It
  finds no value for 28 parameters, against 47 for GPT and Qwen. It also makes
  7 more wrong proposals than GPT and 13 more than Qwen.
- **Its own check rejects little**: 3 cases end rejected, against 17 for Qwen.
  As with GLM Legal (§12.3), a run with another model as critique would show
  whether that check is too lenient.
- **Most of its wrong proposals are shared.** 21 of the 24 cases are also wrong
  with at least one other model. The nine cases wrong with all three models of
  §12 are wrong with Mistral too, which strengthens the case for checking those
  nine by hand first.
- **Its three own mistakes** are the Spanish `$tin_renttc_maxamt` (0 instead of
  9,040), the French `$tscsesi_rate1` (6.5 % instead of 0) and the Irish
  `$poact_qai2_thres` (2 instead of 25.1).
- **One quote was not in the cited text** (Spain, `$poanc_rg52_amt1`). The
  mechanical check rejected it.

**Did running last help it?** The corpus gained about 85 acts during the runs of
8 December. None of Mistral's 187 ready-to-accept values cites a text added
after the first of those runs started, so the added acts do not explain its
lead directly. The limits of §12.5 apply here too.

## Open items

1. **Benchmark GLM-5.3-Flash on the panel**, checking its own proposals: it is
   the one model GPT@JRC offers with no panel result. Then run it and
   Qwen3.8-27B-FP8 on GPT@JRC itself when it can be reached.
2. **Check the nine cases that all four models get wrong** (§12.3, §13.3) against
   the law and EUROMOD's value.
3. **Repeat the panel once per model** to measure the run-to-run noise
   (§10.8).
4. **MiniMax M2.7 on the Dutch 50** (run 263) is unfinished (§10.11). With
   MiniMax leaving JRC it is left as it is.
5. **Findings to check with the national teams**: §9.3 (France), §10.10
   (Ireland), §10.11 (the Netherlands).
6. **Tokens**: the items of §11.7.
7. **Benchmark Mistral Small 4 on the panel**, then Mistral Medium 3.5 (§13).
