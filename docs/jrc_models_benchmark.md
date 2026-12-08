# Benchmark of non-OpenAI models for the Nómos workflow (LT 14–15 Nov, FR 16 Nov 2026)

JRC cannot use OpenAI models in production. This benchmark measures whether
JRC self-hosted models can replace the Azure GPT models
(gpt-6-luna proposing, gpt-6.1-sol critiquing) that all earlier evaluations
used.

Benchmark run through OpenRouter as the contractor don't have access to JRC network.

**Short answer.** On the 117 Lithuanian parameters, MiniMax M2.7 doing both
steps (propose and critique) is correct on **70.1 %** of parameters, against
**77.8 %** for GPT. More than half of the gap is 10 crashes caused by an
OpenRouter provider rejecting long prompts, not wrong answers. Precision stays
high (93.8 % vs 96.6 %). Mistral Small 3.2 is not usable 
(7.7 %): it does not reliably return the structured answer on long legal
prompts. Two fixes followed from the analysis (§7).

**On France** (345 parameters, §9), with those fixes in place, the gap is much
wider: all-MiniMax is correct on **38.8 %** against **65.2 %** for GPT, and
its precision falls to **74.6 %** (GPT 88.7 %). The crashes are gone, so the
gap is wrong values and abstentions. MiniMax is not yet a replacement on a
country as hard as France.

**Update, 17 Nov 2026** (§10). Three fixes to the quote check and the prompts
and a GPT critique in place of its own bring MiniMax M2.7 from 32 % to 62 %
of parameters *ready to accept* on a sample of 40 French parameters. An
open-weight model smaller than MiniMax, DeepSeek V4 Flash 0731, reaches 72 %
on the same sample, also under a GPT critique, the score GPT had on 16 Nov. These are 40-case results.

**Update, 18 Nov 2026** (§10.7). On the 200-case panel over four countries,
each open model checking its own proposals, the three models are close:
GPT **64 %** of parameters ready to accept, DeepSeek V4 Flash 0731 **62 %**,
MiniMax M2.7 **60 %**. The differences are within the noise of one run. The
open models make more wrong proposals (9 % and 11 % of their answers, against
6 % for GPT). The 40-case lead of DeepSeek over MiniMax is not confirmed as a
clear lead: the case for DeepSeek now rests on its licence, size and context
window, not on its score.

---

## 1. Runs compared

All five runs used the same code (agent 0.9.2, prompt 0.13.1, commit
`da152f0`) and the same corpus. They ran one after another on the same machine,
so the only thing that changes between runs is the model.

| Run | Proposes | Critiques | Run id (`eval.runs.run_id`) |
|---|---|---|---|
| smoke | MiniMax M2.7 | MiniMax M2.7 | `eval-20261114T101106Z-minimax-minimax-m2-7-bb9a31` (FR, 5 cases) |
| **A** | `azure_openai/gpt-6-luna` | `azure_openai/gpt-6.1-sol` | `eval-20261114T103255Z-gpt-6-luna-a3864f` |
| **B** | `openrouter/minimax/minimax-m2.7` | `azure_openai/gpt-6.1-sol` | `eval-20261114T115429Z-minimax-minimax-m2-7-c3daa0` |
| **C** | `openrouter/minimax/minimax-m2.7` | `openrouter/minimax/minimax-m2.7` | `eval-20261114T155329Z-minimax-minimax-m2-7-d75193` |
| **D** | `openrouter/mistralai/mistral-small-3.2-24b-instruct` | `openrouter/minimax/minimax-m2.7` | `eval-20261114T212657Z-mistralai-mistral-small-3-2-24b-instruct-d5c476` |

*Proposes* is the model doing the search and propose the value, *Critiques* is the model that validate the proposal.

- **A** is GPT reference.
- **B** changes only the proposer.
- **C** is the configuration JRC could deploy without OpenAI.
- **D** tests a small Mistral model as the proposer.

Phoenix's, the observability stack, LLM spans (`attributes->'llm'->>'model_name'`) confirm that each run
called the models listed:
- Run A: 279 gpt-6-luna and 111 gpt-6.1-sol calls.
- Run B: 410 MiniMax and 128 sol calls.
- Run C: 420 MiniMax calls and nothing else.

Each run was started with:

```bash
cd Nomokrisis-evaluation_pipeline
EVAL_CRITIQUE_MODEL=<critique model> uv run nomokrisis-eval run-benchmark LT --year 2025 --model <proposer>
uv run nomokrisis-eval benchmark-report <run_id>
```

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
  the verbatim check) and adds its own English translation of the quote
  (`english_translation`) for the reviewer.
- **The search query is in English for LT.** FR parameters have
  law-language labels (1,277 machine-translated texts in
  `params.parameter_texts`), but LT parameters have none. The LT frame query
  is therefore EUROMOD's English text:
  - The BGE-M3 vector leg is multilingual, so it still finds Lithuanian law
    from an English query.
  - The full-text leg, which uses Lithuanian stemming, gets little from
    English words.
  - This affects every model equally, so it does not bias the comparison. It
    does probably cost recall for all of them (§8).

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

| LT 2024→2025, 117 parameters | A: GPT | B: MiniMax + sol | C: all-MiniMax | D: Mistral + MiniMax |
|---|---|---|---|---|
| **correct** | **77.8 %** (91) | 59.0 % (69) | **70.1 %** (82) | 7.7 % (9) |
| coverage | 79.3 % (88/111) | 61.3 % (68) | 73.0 % (81) | 2.7 % (3) |
| **precision** | **96.6 %** (85/88) | 92.6 % (63/68) | **93.8 %** (76/81) | 100 % (3/3) |
| change recall | 44.4 % (8/18) | 33.3 % (6) | 38.9 % (7) | 0 % |
| unchanged confirmed | 82.8 % (77/93) | 61.3 % (57) | 74.2 % (69) | 3.2 % (3) |
| findings (EUROMOD off the law) | 0 | 0 | 0 | 0 |
| different value + kept Y-1 | 3 | 5 | 5 | 0 |
| not found | 14 | 19 | 18 | 59 |
| rejected by the critique | 9 | 15 | 2 | 2 |
| **error (crash)** | **0** | **9** | **10** | **47** |
| LLM calls | 390 | 472 | 447 | 526 |
| prompt / completion tokens | 10.8 M / 0.20 M | 16.0 M / 0.40 M | 16.8 M / 0.67 M | 21.6 M / 1.66 M |
| mean time per case | 42 s | 122 s | 171 s | 1 009 s |
| wall time | 1 h 21 | 3 h 59 | ~4 h | 8 h 24 |

The matrices behind the rates:

```
                 same  different  kept-Y-1  not-found  rejected  error
A changed (18)      8          1         0          6         3      0
A kept    (93)     77          2         0          8         6      0
B changed           6          2         0          7         0      3
B kept             57          3         0         12        15      6
C changed           7          1         0          6         0      4
C kept             69          4         0         12         2      6
D changed           0          0         0          9         0      9
D kept              3          0         0         50         2     38
```

**Duration.** MiniMax is very slow, but it was served from OpenRouter, not the JRC.

**Cost.** OpenRouter billed **$17.59** for the smoke run and runs B, C and D
together. The key's spending endpoint does not break this down per run, and
run A's Azure cost was $22. MiniMax M2.7 lists at $0.21 / $0.84
per million input / output tokens, so a full LT run is a few dollars. It uses
about 1.5× GPT's prompt tokens, because it needs more retries and more `locate`
rounds.

## 4. The FR smoke run (5 cases)

The smoke run was a plumbing check before the long runs, too small to measure
anything:

- **Results.** 2 of 5 correct, no errors, all quotes verbatim.
- **One real error.** It answered `$tscerho_rate2` (FNAL contribution, firms of
  50 or more employees, 0,50 %) with 0,45 % quoted from CCH art. L313-1. That
  is the PEEC, a different employer levy. The MiniMax critique accepted it.
- **One sound abstention.** It abstained on `$tscsesi_rate13`, where GPT's
  8 Nov FR run had given a wrong value.

## 5. Why MiniMax loses ground

### 5.1 Crashes: provider limits, not model quality (14 of 19 errors in B+C)

Fourteen cases crashed with `400 … context window exceeds limit`, returned
by **GMICloud**. MiniMax M2.7 is listed at 196,608 tokens, yet the rejected
prompts were about 88k tokens, while prompts of 128k went through elsewhere.

- **The trigger.** OpenRouter routes MiniMax to Groq first. When Groq answered
  `429 rate-limited upstream`, OpenRouter fell back to GMICloud.
- **The limit.** GMICloud allows up to 176,947 output tokens, and the request
  set no `max_tokens`. The likely explanation is that GMICloud reserves that
  output budget inside the window, so the prompt only had about 20–90k tokens
  of room.
- **Runaway answers.** Without a cap, one MiniMax answer ran to 131,072
  output tokens (Groq's cap). 99 % of its calls stay under 7,740.

The other 5 errors are OpenRouter answers with no `choices` (a provider error
passed through as a 200 response), plus one structured-output validation
retry limit.

### 5.2 Quoting an old amending act instead of the law in force

The clearest reasoning error is on the income-disregard rates
`$bsa00_IncDisreg_rate2/4/5` (25 / 35 / 40 % in 2025). MiniMax answered 20 /
30 / 35 % in runs B and C:

- **What it quoted.** It quoted law **XIII-1733, art. 1**, a 2019 *amending*
  act: «1 straipsnis. 17 straipsnio pakeitimas … Pakeisti 17 straipsnio …
  išdėstyti taip: … 5) 35 procentai».
- **What GPT quoted.** The consolidated **PSPĮ art. 17**: «5) 40 procentų».
- **Why it happened.** In run C the consolidated article was not even among
  MiniMax's extracts. An amending act's article stays "in force" as an act
  forever, so retrieval returns it as current, while the article it rewrote
  was amended again later.
- **Why no check caught it.** The quote is verbatim, so the mechanical check
  passes. The MiniMax critique did not object, and in run B neither did
  gpt-6.1-sol.

The FR smoke run's FNAL/PEEC confusion (§4) is the same kind of error: a real
quote, from the wrong text.

### 5.3 A lenient critique

As critique, MiniMax rejected **2** proposals in run C. gpt-6.1-sol rejected
**15** of the same proposer's proposals in run B, and 9 of GPT's in run A.

- **Why C scores above B.** sol rejected many MiniMax proposals that had the
  right value but a citation it did not accept, while MiniMax accepted them.
- **The cost.** Errors like §5.2 get through.

The mechanical checks keep the overall precision at 93.8 %. Still, the
critique is the weaker of MiniMax's two roles.

### 5.4 Not specific to MiniMax

The following misses are shared by all models and are scoring or
ground-truth questions, not model failures:

- **Pension ages.** EUROMOD holds 64.66 and 64.83, while the law gives 64 years
  8 months = 64.667. Every model is scored wrong.
- **The `tin_schedule` / `tin_schedule_2` groups.** Every model mismatches
  them.

## 6. Why Mistral Small 3.2 fails

Phoenix shows that most of Mistral's 763 successful calls never produced a
usable answer:

- **No structured output.** It often wrote the JSON as plain text in a
  ```json block, or wrote Lithuanian prose, instead of calling the output
  tool.
- **Degenerate loops.** Some answers repeated one citation («sprendimas Nr.
  T3-65 … 5 punktas») until the 16,384-token limit. Others ended in a generic
  «I'm sorry, but I'm unable to assist with that… 😊».
- **Empty responses.** OpenRouter returned 144 empty responses (no `choices`).
  Some of its Mistral providers have 32k windows, against our 30–130k-token
  prompts.
- **Little reached the critique.** Only 32 proposals reached the MiniMax
  critique, and 59 cases ended as "not found".

A 24B instruction model does not cope with 100k-token prompts of foreign
legislation plus a strict output schema. **If JRC needs a Mistral model, test
a larger one** (Mistral Large / Medium). Small 3.2 is not worth tuning for
this pipeline.

## 7. Fixes made after the benchmark (in the code, not yet evaluated)

### 7.1 An output cap, and prompts trimmed to the model's window

`Nomoscope-agentic-workflow/pipeline/src/nomoscope_workflow/llm.py`:

- **`ROUTED_MAX_TOKENS = 16_384`** is sent as `max_tokens` on every OpenRouter
  request (`model_settings`). Providers then budget the prompt against
  window − 16k instead of their own default reservation. The cap also stops
  runaway answers.
- **`CONTEXT_WINDOWS`** records the token windows of the models a full
  retrieval can outgrow: MiniMax M2.7 196,608, Mistral Small 3.2 128,000.
  `prompt_budget_chars(model)` converts window − output cap − 4,096 tokens of
  headroom into characters, at 2.0 characters per token. MiniMax measured
  about 2.4 on Lithuanian law, so 2.0 errs on the safe side. **A model not
  listed is never trimmed**, so the GPT runs are unchanged.
- **`propose_with_llm` and `critique_with_llm`** pass the retrieved chunks
  through `prompts.fit_hits` when the model has a budget, and log a warning
  whenever chunks are dropped. `fit_hits` works like this:
  - **Dropped first:** the ranked search hits, lowest rank-fusion score first.
    These are the tail of the k ranked hits, the least likely to state the
    value.
  - **Dropped only as a last resort:** hits added on purpose (citation fast
    path, located sources, cross-references, implementing acts, same-act
    articles, later-in-year versions, sibling chunks), from the end of the
    list.
  - **Never dropped:** in the critique, the chunks the proposal cites.
  - **Unchanged:** the order of the hits, and any prompt that already fits.

The mechanical checks still run against the full retrieval, so trimming only
changes what the model sees. Tests are in `tests/test_llm.py`.

### 7.2 The critique prefers the consolidated article over an amending act

`prompts.py` (prompt version **0.14.0**):

- **Proposer.** A new rule, *CONSOLIDATED TEXT OVER AMENDING ACTS*:
  - Quote the consolidated article when it is among the extracts.
  - Quote an amending provision only if it enters into force in the year
    before the reference date or later.
  - Otherwise return "not found" and name the consolidated article in
    `missing_sources`. The existing `locate` step then fetches it from the
    corpus, which would have retrieved PSPĮ art. 17 in §5.2.
- **Critique.** A new *SUPERSEDED AMENDMENT* clause in the dates check fails a
  proposal quoting an amending provision that entered into force before
  1 January of the year before the reference date, and names the consolidated
  article to cite. It also fails one that contradicts the consolidated version
  of the same article. The FR income-year rules for finance-act articles are
  explicitly left unaffected.
- **Detection.** Amending provisions are recognised by their wording, with
  examples in the four pilot languages («Pakeisti … išdėstyti taip», «est
  ainsi modifié», «wordt als volgt gewijzigd», «Se modifica»). This is
  prompt-level, not a mechanical check. A mechanical version would need the
  ingesters to mark amending acts (§8).

## 8. Recommendations and next steps

1. **Re-run C on LT** with the fixes (prompt 0.14.0) and compare with this
   run. Expected effect:
   - Most of the 10 crashes go away.
   - The income-disregard rates should be found through `locate`.
   - Run A should be repeated too, to check the new prompt rule does not cost
     GPT anything.
2. **Pin OpenRouter providers** for MiniMax (`provider.order` / `only`), so a
   benchmark does not silently mix providers with different limits and
   quantisations: GMICloud serves fp8.
3. **Try `minimax/minimax-m3`**: 1M-token context, still cheap ($0.30 / $1.20
   per million tokens), with `structured_outputs` support.
4. **Translate LT parameter texts** (`translate-params`, as done for FR), so
   the full-text leg of retrieval gets a Lithuanian query. This should help
   every model.
5. **Mark amending acts at ingest** (an instrument or unit flag), to turn the
   §7.2 rule into a mechanical check that does not depend on the critique
   model's strength.
6. **Then run FR** (345 cases) with the best configuration. FR is harder
   (income-year rules, guidance documents) and is where the critique's
   leniency would cost most. *Done on 16 Nov 2026 for A and C, see §9: it
   did cost most.*

For a JRC deployment without OpenAI, **all-MiniMax M2.7 is a viable
candidate today**: about 8 points behind GPT on LT, with comparable precision,
a few dollars per country run. Most of the remaining gap is the two
issues fixed in §7.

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
- **Two incidents, both resumed.**
  - At `-j 4`, A hit the Azure rate limit on the gpt-6-luna deployment
    (`429 exceeded token rate limit`) on 54 cases, scattered through the run.
  - C ran out of OpenRouter credits (`402`) on its last 31 cases.
  - In both runs those error rows were deleted and the cases re-run with
    `nomokrisis-eval resume`: A at `-j 2`, C after a top-up. All 85 cases
    were scored on the re-run.
  - The figures below are the final ones.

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

- **The gap is much wider than on LT.**
  - On correct answers, MiniMax trails GPT by 26 points, against 8 on LT.
  - On precision it trails by 14 points, against 3 on LT. A quarter of the
    values MiniMax commits to are wrong, and its own critique accepted them
    all.
  - OpenFisca has a value for 13 of C's disagreements with EUROMOD, and sides
    with EUROMOD on 12 of them.
  - Unlike LT, the gap is not crashes.
- **FR is the first real test of change detection.** LT had only 18 changed
  parameters, FR has 188. GPT finds 64 % of them, MiniMax 31 %.
- **FR produces findings, LT produced none.** GPT has 15 values where
  EUROMOD is exactly one unit off the figure the quoted law states:
  - 3 in each of `bch00_fr`, `bsa00_fr` and `tinkt_fr`;
  - 2 in `bchyc_fr`;
  - 1 in each of `bchba_fr`, `bchcc_fr`, `bched_fr` and `tinty_fr`.

  They are candidates for the EUROMOD team, **not yet checked by a
  person**.
- **GPT's misses are mostly abstentions.** Of 105 legislative misses, 75 are
  "not found" and 17 are rejections. The weakest policies are:
  - `bhoey_fr` (chèque énergie): 11 of 17 not found;
  - `tscer_fr`: 9 not found;
  - `tscse_fr`: 9 not found and 7 wrong rates;
  - `bsa00_fr` and `sickcomp_fr`: 7 not found each;
  - `bunmt_fr`: 5 of 6 not found.

  Most "not found" results are corpus problems rather than model problems
  (see the debug-phoenix-trace skill), so these policies are the next places
  to look for missing acts. 7 of GPT's 13 wrong values are self-employed
  contribution rates (`tscse_fr`).
- **MiniMax gives up on whole policies GPT answers.**

  | Policy | MiniMax | GPT |
  |---|---|---|
  | `trewl_fr` | 7 of 10 not found | 10 of 10 right |
  | `xcc_fr` | 9 of 16 rejected | 16 of 16 right |
  | `bsa00_fr` | 13 of 20 not found | 7 not found |
  | `bsawk_fr` | 8 of 14 not found, 5 rejected | 8 of 14 right |
  | `bunmt_fr` | 6 of 6 not found | 5 of 6 not found |

### 9.4 How MiniMax gets FR values wrong

The 35 wrong values MiniMax's critique accepted fall into three patterns.

- **The later revaluation instead of the 1 July amount.** EUROMOD holds the
  APL amounts as `(a*9 + b*3)/12`. The scorer accepts `a`, the amount in
  force on 1 July, and OpenFisca agrees with it. MiniMax proposed `b`, the
  1 October 2025 revaluation, on 6 `bhotn_fr` parameters. For example,
  `$bho_rentL_lim1` was proposed as 333.14 where the 1 July amount is 329.71.
  GPT gave the 1 July amounts.
- **The right article, the wrong figure in it.**
  - `$tin_decote_lim1` / `lim2` (décote thresholds 1 964 / 3 248) were
    answered with the décote amounts 889 / 1 470.
  - `$bsa00_hp_amt2` was answered with an APL rent ceiling (395.77), and
    `$bsa00_hp_amt4` with the APL charges amount (59.97).
  - `$tin_imaxdep_lim1` / `lim2` got wrong figures. OpenFisca agrees with
    EUROMOD on both.
- **Older figures on income-year parameters.**
  - These are `$tinty_dedpens_maxamt` (4 321 for 4 399), `$tscxc_thres4` /
    `thres6` and `$tintapv_lowlim`.
  - OpenFisca has a value for three of them, and agrees with EUROMOD on all
    three.
  - The income-year rule (`temporal_basis: income_year`) is the
    hardest FR rule, and a weak critique does not enforce it.

This is the §5.3 leniency at scale: the critique accepts the
proposer's choice of figure as long as the quote is verbatim. §8 point 6 had
predicted it.

### 9.5 What FR says about the §7 fixes

- **§7.1 (output cap, prompt trimming) works on long FR prompts.** C's 3
  errors are all the model's own: 2 `Exceeded maximum output retries` and 1
  `Model token limit (16384) exceeded before any response`. None is a
  provider refusing a long prompt, against 10 of 10 in LT run C.
- **§7.2 (consolidated text over amending acts) cannot be judged from FR.**
  It needs the LT re-run of §8 point 1.

### 9.6 Consequences

1. **For France, GPT stays the reference.** All-MiniMax M2.7 is not a
   replacement on a country this hard: it scores 41 % success against 70 %.
   The LT conclusion ("a viable candidate") holds for LT only.
2. **A stronger critique is the lever to test first for MiniMax.** Most of
   C's FR loss is wrong values its own critique accepted (§9.4). Run B
   (MiniMax proposing, a stronger critique) on FR would measure how much of
   that a stronger critique recovers.
3. **Run Azure full-country benchmarks at `-j 2`**, or raise the
   gpt-6-luna deployment's token-rate quota. At `-j 4`, 16 % of FR cases
   failed on the rate limit.
4. **Review the 15 GPT findings** with the EUROMOD team. They are what the
   project is for.
5. **Look for corpus gaps in `bhoey_fr`, `tscer_fr`, `tscse_fr`, `bsa00_fr`,
   `sickcomp_fr` and `bunmt_fr`**, where GPT abstains most. Start with the
   debug-phoenix-trace skill on their not_found traces.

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
| **Panel** (new) | **200**: 50 each of FR, ES, IE and LT | EUROMOD's own value for the year | The one dataset every model is compared on. |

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

The report adds one line per country. Only GPT has been run on the panel so
far (§10.6).

**The Netherlands joined the panel on 24 Nov 2026** (§10.11): 50 parameters
drawn the same way, 38 changed, 10 unchanged, 2 new. The draw is made per
country, so the 200 cases of the other four are unchanged and
`run-benchmark panel` now runs 250. `run-benchmark NL, --year 2025` runs the
Dutch 50 alone.

### 10.3 Three fixes for the right values that were being refused

In the 16 Nov French run, about 38 of MiniMax's 54 rejected proposals had the
right value. Most were refused by the verbatim-quote check.

- **Typographic variants are one character.** The law reads «l’accueil»,
  the model types «l'accueil». The check now treats the variants of an
  apostrophe, a quotation mark or a dash as equal. Letters, digits and every
  other sign still match one for one. 7 of MiniMax's 20 final misquotes
  differed by nothing else, 6 of them with the right value (`quotes.py`).
- **A misquote of a circular gets its extra attempt.** A proposal refused for
  nothing but a misquote earns one more attempt. The informational line
  "supported by guidance only" was counted as an objection and cancelled it,
  on 31 of the 54 rejections: circulars and instructions are where the PDF
  tables are (`issues.py`).
- **Quoting a table.** A PDF table is often extracted one cell per line, a
  column at a time. MiniMax glued a row label to its figure («3 enfants
  ≤ 85 111») although other cells sit between them. The proposer is now told
  to quote one run of consecutive characters, the cell alone if need be, and
  the critique to read the table itself (prompt **0.15.0**).

The anti-hallucination guarantee is unchanged: a quote must still be found in
the cited chunk.

Trimming prompts to MiniMax's window (§7.1) is not a cause of its
abstentions: it hid the chunk GPT cited in only 4 of the 345 cases.

### 10.4 Newer open-weight models

Candidates were chosen on published specifications: open weights, a licence
a public body can use, a context window of 200k tokens or more, tool calling,
and a hosting footprint no larger than MiniMax M2.7.

| Model | Size on disk | Licence | Context | OpenRouter price in / out ($/M tokens) |
|---|---|---|---|---|
| MiniMax M2.7 (JRC today) | 230 GB | MiniMax non-commercial | 196k | 0.21 / 0.84 |
| DeepSeek V4 Flash 0731 | 167 GB | MIT | 1M | 0.06 / 0.18 |
| GLM-5.3-Flash | 204 GB at 4-bit, 328 GB at 8-bit | MIT | 1M | 0.04 / 0.078 |
| Qwen3.8-27B | 31 GB, one GPU | Apache 2.0 | 262k | 0.15 / 1.875 |
| Gemma 4 31B | 33 GB at 4-bit, one GPU | Apache 2.0 | 262k | 0.20 / 0.40 |

Not tested: MiniMax M3.1 Flash (larger than M2.7, and public benchmarks show
it answering almost every question rather than abstaining), the Qwen Max
models (no open weights), DeepSeek V4.1 and Kimi K3 (two to ten times the
size).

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

![Ready to accept, wrong proposals and left to the analyst, per model](jrc_models_ready_to_accept.svg)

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

Reading the table:

- **MiniMax M2.7 nearly doubles, but two things changed.** Wrong proposals
  fall from 5 to 1 and abstentions from 16 to 8. The 17 Nov run has a GPT
  critique where the 16 Nov run had MiniMax's own, and §5.3 and §9.4 showed
  MiniMax's critique is lenient: the fall in wrong proposals may be the
  critique's doing. The 17 Nov code is also 105 commits later and includes
  three earlier prompt revisions (0.14.1 to 0.14.3). The gain cannot be
  attributed to §10.3.
- **DeepSeek V4 Flash matches GPT's 16 Nov score** with 5 cases crashed.
- **The DeepSeek, GLM and one Qwen crash are a setting.** All are "token limit
  (16384) exceeded before any response": these are reasoning models and their
  thinking counts against the output cap of §7.1. The cap is now 65,536 for
  DeepSeek and GLM (`ROUTED_MAX_OUTPUT` in `nomos_llm/providers.py`). The
  crashed cases have not been re-run.
- **Qwen3.8-27B is the first single-GPU model that works** on this task. Its
  last 3 cases failed on the OpenRouter budget and are left out (37 cases).
- **Gemma 4 31B does not fill the answer structure.** 35 of 40 proposals were
  rejected for a missing start date, a missing chunk id or a value outside its
  unit's range, though 12 of them carried the right value. It fails as
  Mistral Small 3.2 did (§6).

Limits:

- 40 cases, one run per model. One case is 2.5 points, so only the large
  differences mean anything.
- GPT was not re-run on the 17 Nov code. "DeepSeek equals GPT" compares two
  code versions.
- The 17 Nov rows have a GPT critique (see above). No open model has yet been
  measured on the 17 Nov code doing both steps.
- OpenRouter providers were not pinned (§8 point 2). Quantisation and limits
  differ between providers of the same model.
- France only. No Lithuanian, Spanish or Irish text was tested with the new
  models.

### 10.6 The panel with GPT (17 Nov)

GPT (gpt-6-luna proposing, gpt-6.1-sol critiquing) is the first model run on
the panel, on the 17 Nov code. First run, without web search, run id:
`eval-20261117T112603Z-gpt-6-luna-ecfcd0`, 21.4 M prompt tokens and 0.38 M
completion tokens.

| Country | Ready to accept | Wrong proposals | Not found | Rejected |
|---|---|---|---|---|
| **All four** | **63.0 %** (121/192) | 6.2 % (8/129) | 57 | 6 |
| France | 85.7 % (42/49) | 8.7 % (4/46) | 2 | 1 |
| Lithuania | 83.0 % (39/47) | 0 % (0/39) | 5 | 3 |
| Spain | 57.1 % (28/49) | 6.7 % (2/30) | 18 | 1 |
| Ireland | 25.5 % (12/47) | 14.3 % (2/14) | 32 | 1 |

Reading the table:

- **The country matters more than the model.** France and Lithuania are above
  80 %. Spain and Ireland are held back by "not found", which is a corpus
  problem, not a wrong answer.
- **Ireland: the corpus is thin.** It holds 45 Irish acts, and 32 of 47
  parameters were not found.
- **Spain: the regional texts.** Most of the 18 not-found cases ask for an
  autonomous community's text on ceded taxes (Aragón, Cantabria, Murcia,
  Castilla y León…).
- **Web search was unavailable for this run.** The Tavily pay-as-you-go
  limit was spent (HTTP 433) on all 102 cases that tried a search, so no
  missing act could be fetched. The 17 Nov runs of §10.5 had the same
  handicap. A second run with web search follows below.

**A regression found by this run, and fixed.** On the first pass Lithuania
scored 57.4 % (27/47): ten parameters GPT had right on 14 Nov were not found.
Three Lithuanian acts ingested since then were stored under the title
«LIETUVOS RESPUBLIKOS», because the parser dropped a lower-case title line
(«LIETUVOS RESPUBLIKOS / socialinių paslaugų / ĮSTATYMAS»). That title is
contained in every Lithuanian request, so the lookup of a named source
returned the wrong act. Two fixes:

- The lookup ignores a title that is only the first words of another
  candidate's title, or that several candidates share (`locate.named_acts`).
- The Lithuanian parser keeps the whole title block.

The 18 Lithuanian not-found cases were then re-run in the same run: 12 were
answered correctly. The table above is the result after that re-run. About a
dozen Lithuanian acts still carry a wrong stored title until they are
refetched; the lookup fix makes this harmless.

**Second run, with web search restored.** Same panel, same code plus the
Lithuanian fix, run id `eval-20261117T154224Z-gpt-6-luna-f86a84` (20.0 M
prompt tokens, 0.44 M completion tokens). **This is the GPT reference for the
panel.**

![Ready to accept, wrong proposals and left to the analyst, per country, GPT](jrc_models_panel_gpt.svg)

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

![Ready to accept, wrong proposals and left to the analyst, per country, three models](jrc_models_panel.svg)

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
   the runs of §10.7 are the "before" figures.
2. **Spain**: check that regional parameters are searched in their
   community's texts.
3. **Model choice for JRC.** The panel does not show DeepSeek V4 Flash 0731
   scoring clearly above MiniMax M2.7. Its other advantages stand: MIT
   licence, 167 GB against 230 GB, 1M-token context. Before proposing the
   switch, repeat the panel once per model to measure the noise, and check
   DeepSeek's chat template and tool-call parser on JRC's serving stack (vLLM
   or SGLang). Its long outputs may also make it slower there.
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

What the re-runs show:

- **A current-state consolidation helps and hurts.** GPT gains 5 Irish
  social-welfare cases and loses 7 it had right, 6 of them Local Property
  Tax. Revised section 17 already carries the 2025 amendment (in force
  2 July 2025, after the reference date). GPT now sees that a consolidated
  text exists, and refuses the 2021 amending provision it accepted before.
  The open models apply that rule less strictly and keep these cases. The
  Commission's page links no earlier revision.
- **Spain moves by one to three cases, inside the noise.** Of GPT's 12
  regional cases still not ready: two are EUROMOD padding slots (a 9th or
  10th rate where the scale has five), several are yearly amounts that the
  consolidated text does not state (Balearic guaranteed income), and
  Cantabria, Valencia and Murcia's scales are still not held (two BOE ids
  loaded with no article, three do not exist in the API).
- No traces for the Irish GPT and MiniMax runs: Phoenix v21 turned
  authentication on by default (fixed in `docker-compose.yml`,
  `PHOENIX_ENABLE_AUTH: "false"`).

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
| Panel (192) | 122 → 126, 65.6 % | 121 → 127, 66.1 % | 120 → 124, 64.6 % |

Panel wrong proposals: GPT 11, MiniMax 12, DeepSeek 11 (they were 9 each).

What changed, case by case:

- **Cases won through a statutory instrument**, by all three models: the
  childcare subsidy maximum (S.I. 378 of 2019), the qualified-child income
  limit, and `$bma_thres1` (S.I. 747 of 2024, the yearly Change in Rates
  regulations). The HAP rent limits (S.I. 56 of 2017) are won by MiniMax
  (two) and DeepSeek (one); GPT still refuses them.
- **Cases won through the held figure**: the personal tax credit (GPT and
  MiniMax; DeepSeek found it and its own check rejected it).
- **Two new "wrong" proposals where the law probably is right.** All three
  models propose €191.10 for `$bunct_Rate3`, quoting Social Welfare Act 2024
  «the substitution of “€191.10” for “€181.70”»; EUROMOD holds 191.9, which
  reads like a typing slip. All three propose 2.11 % for
  `$tscer_prsiB_rate`, quoting S.I. 534 of 2024 (PRSI up 0.1 point on
  1 October 2024); EUROMOD still holds 2.01 %. Neither is one unit of
  precision away, so neither counts as an «EUROMOD off the law» finding.
  They are worth sending to the Irish national team.
- **One new wrong proposal caused by the as-made rule.** For
  `$bdict_suppl_4`, GPT and DeepSeek quote S.I. 677 of 2025, the 2026 rates:
  it comes into operation on 29 December 2025, so it falls inside system
  year 2025 («later in year»). GPT's check rejects its proposal; DeepSeek's
  passes. MiniMax reads the wrong row of the 2024 table. Irish weekly rates start in the first payment week of January,
  which can begin in late December.
- GPT loses three cases it had (two property-tax charges, the disability
  schedule) and wins three others in the same families: run-to-run
  variation.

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

**What was wrong, and what was changed.**

- **Indexed amounts were missing from the corpus.** A Dutch act keeps the
  base figure the legislator wrote, and a ministerial order replaces it each
  January and July. The law database (BWB) prints the amount in force as an
  editors' note: «per uur € 10,60 [per 1 januari 2025: € 14,06]». The parser
  dropped these notes. The minimum wage was proposed at € 1.653,60, its 2020
  base, and the check accepted it. The notes are now kept, marked `[Red: …]`.
- **Annexes were not loaded.** The childcare-allowance income table is
  bijlage I of the Besluit kinderopvangtoeslag. Annexes are now units like
  articles (193 loaded; registers over 120 000 characters are left out).
- **Only the 1 January version of each act was held.** The January text was
  then presented as in force all year. GPT knows the bijstand norm is raised
  on 1 July and refused the January amount. The 1 July versions are now
  loaded too.
- **EUROMOD NL holds the January amount** of everything indexed twice a year
  (bijstand couple norm: 1.922,07 on 1 January 2025, 1.955,80 on 1 July;
  EUROMOD holds 1922.07). Those 26 parameters, and 7 thresholds the law
  itself builds on the January minimum wage, are now read on 1 January
  (`start_of_year`, as for a few French parameters).
- **Every older version of an article was shown to the model as
  "repealed".** It is now shown as "superseded" when it has an end date.
- **Two rounding errors.** A ratio is rounded to the decimals EUROMOD holds
  (1.21428 against 1.2143 counted as a change). A sum of stated amounts is
  not rounded to whole euros (199,05 was cut to 199).
- **The web search ingested unrelated acts.** Search results that the
  selection step had rejected were still ingested as a fallback: 96 acts in
  the Dutch run of 23 Nov, most of them unrelated (the animals act, the
  civil code books 5 and 8). They are now dropped.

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
gained one:

- Two (`$bunmt_bonus3`, `$tscsepi_farmers_rate3`) already differed between
  runs 234 and 235: run-to-run noise.
- `$tpr_threshold4`: same texts retrieved, and the model now refuses the
  2024 table as evidence for 2025.
- `$tscxcnkrd_dedyem_rate` (deductible CSG, proposed 5,1 points instead of
  6,8): the web search of 18 Nov ingested the 2016 and 2017 versions of
  BOI-RSA-BASE-30-30. The corpus now holds three superseded versions of that
  commentary, each shown as in force with no end date, and they take 8 of
  the 15 search results. A later version of a BOFiP document does not close
  the earlier one.
- `$bched_lim1` (school allowance ceiling, proposed 35 004 instead of
  28 444): same texts retrieved in both runs. The model took the table of
  §1.1 of instruction DSS/2B/2024/181, which belongs to one territorial
  part of the instruction; the parser keeps «1.1» and loses the part
  heading above it (the instruction has two §3.1, two §3.2 and two §3.3).

The last two are proposals supported by guidance only, and shown as such to
the reviewer.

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

**The Staatscourant as a source (run 260).** BWB holds consolidated
regulations only. What a Minister announces is published in the Staatscourant
alone: the half-yearly «Mededeling … gewijzigde bedragen» states the gross AOW
pension and the Anw benefits, and a regulation's explanatory note sometimes
gives a figure no article states. The Dutch adapter now reads these
publications (`cli instrument nl stcrt-2024-39288`): a notice is cut into its
lettered sections, a regulation into its articles and annexes, and the
explanatory note is filed apart as guidance. Twenty SZW publications of
2023–2025 were loaded, and the web search may now find others on
officielebekendmakingen.nl (it loaded seven during the runs).

The gain is one case net, not the five expected:

| Parameter | Result | Why |
|---|---|---|
| Wlz premium rate (9,65 %) | Now ready | The rate is in a 2018 regulation that BWB does hold; it had never been loaded. The lookup of a named source now also returns the regulations made under the named article («bedoeld in artikel 11, derde lid, van de Wet financiering sociale verzekeringen»). |
| AOW pension, single and couple; Anw benefit | Still not found | The notice states the gross pension (€ 1.580,92). EUROMOD holds the amount with holiday allowance (1 683,38), and no official text found states the holiday allowance. The agent says so and proposes nothing. |
| Maximum daily wage (290,67) | Still not found | The explanatory note states it. GPT does not accept that the model's "ceiling on employer sick pay" is that amount; the link is Burgerlijk Wetboek 7:629, which is in the corpus. |
| Average health premium | New proposal, counted wrong | The note to the 2025 standard-premium regulation states the estimated average premium, € 1.880; EUROMOD holds 1 905. The proposal is labelled "guidance only". Which figure EUROMOD intends is for the national team. |

Two other cases moved between run 253 and run 260 without a change that
explains them (one gained, one lost): the run-to-run noise is about one
case in 50. A third fix came from reading run 259: «het twaalfvoud» now
states the operand 12 of a calculation.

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

**The two French causes, fixed on 24 Nov.** An earlier edition of a BOFiP
document now ends where the next edition held begins. A section of a
numbered document now opens on the headings above it, parts included
(«II - LE DÉPARTEMENT DE MAYOTTE»), and is cited with its part. All
contributed documents were reparsed and embedded again. The latest BOFiP
edition of BOI-RSA-BASE-30-30 is the 2017 one, which BOFiP has not updated:
it still reads 5,1 points where the tax code says 6,8.

Run 262 (24 Nov, GPT-6 Luna) then ran every French parameter EUROMOD holds
a 2025 value for, 345 cases: 83 % ready to accept (282 of 340), 14 wrong
proposals of 296, 17 cases where EUROMOD is one unit off the law. On the 50
panel cases inside it, 42 of 49 are ready (37 in run 261, 41 in run 235)
and 3 proposals are wrong (6 in run 261). Both cases above are right again:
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

**Shortening what a gap-fill retry reads.** It looks wasteful to send again
90 000 characters the model has just read and refused. It is not: of the
1 543 gap-fill proposals that found the value, 527 (34 %) cite an extract
the model had already read. Rules to guess which old extracts to keep (cited
before, named in the refusal, stating the figure EUROMOD holds, the 3, 5 or
8 best-ranked) were tested on the recorded runs: the best one still drops
the cited extract in 200 of the 527 cases. Gap-fill retries are left whole.

**Giving the critic fewer extracts** (`WORKFLOW_CRITIQUE_FOCUS`, off by
default). The critic could read only the extracts its checks can turn on:
the acts the proposal cites, the later versions and amendments, the texts
stating the proposed figure or the figure EUROMOD holds, and the three
best-ranked. That is 12 extracts instead of 32, about a third of the text.
It was tested by replaying 90 recorded critiques through gpt-6.1-sol, once
with all the extracts and once with the reduced set:

| 90 recorded critiques, gpt-6.1-sol | All extracts | Reduced set |
|---|---|---|
| Same verdict as the recorded one | 88 | 85 |
| Of the 55 proposals accepted on record: rejected | 1 | 0 |
| Of the 34 rejections confirmed with all extracts: kept | 34 | 30 |
| Prompt size | 100 % | 35 % |

The reduced set never rejected a proposal the full critique accepts, but it
let through 4 of 34 proposals the full critique rejects. Two of them needed
an extract that had been dropped (the article an amending order rewrote,
which carries the date the new amounts apply from); the two others had
every extract they needed and were simply judged less strictly. A critic
that lets wrong proposals through costs more than its tokens, so the
setting stays off. It is recorded on evaluation runs like the other
settings, so `nomokrisis-eval compare` can measure it on a panel.

The same replay with MiniMax M2.7 as the critic could not be completed:
OpenRouter's provider answered HTTP 429 or an invalid response to most
calls, as on 25 Nov. Only 7 pairs finished, and on those MiniMax did not
reproduce its own recorded verdict with all the extracts in 4 cases of 7,
so nothing can be read from them.

### 11.5 Checked on the live model

Four recorded MiniMax proposal prompts that had each needed two or more
calls were sent again to `openrouter/minimax/minimax-m2.7` with agent
0.10.0: each was answered in one call (41 000 to 53 000 prompt tokens
each). Two others failed on OpenRouter errors unrelated to the answer.

### 11.6 Measured on the panel (1–2 Dec 2026)

The 250-case panel was run four times with `openrouter/minimax/minimax-m2.7`
proposing and judging itself, in pairs: the new defaults against
`WORKFLOW_CRITIC_ON_REFUSED=true` (the critic called as before), so that
saving 2 is the only difference within a pair. Saving 1 is on in all four.

**OpenRouter errors.** The first pair (agent 0.10.0, 4 cases at once) lost
81 and 97 cases to provider errors and cannot be read. Two changes followed:

- agent 0.10.2: OpenRouter calls get 10 SDK retries instead of 2, and a
  rate limit or server error gets 6 attempts instead of 3;
- agent 0.10.3: OpenRouter's in-band errors (HTTP 200 with an `error` body
  instead of `choices`, which pydantic-ai reported as «Invalid response …
  choices Input should be a valid list») become the HTTP status they state,
  so the message is kept and a rate limit is retried like one. A tool call
  the host could not parse is sent once more to another host of the same
  model; for MiniMax M2.7 there is none today (see below).

The second pair (agent 0.10.2, 2 cases at once) lost 40 and 49 cases: 9 and
16 to rate limits, the rest to the error described next.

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

**Saving 1 cannot show on OpenRouter any more.** None of the answers of
the second pair breaks the schema sent to the model: each answer recorded
in Phoenix was checked against it (JSON Schema, date format included). The
answers that would have broken it never arrive. Since 25 Nov OpenRouter
serves MiniMax M2.7 through Groq alone (its endpoint list, 2 Dec). Groq
checks a tool call against the schema itself and answers «Upstream error
from Groq: Failed to call a function. Please adjust your prompt» instead of
passing the call on:

| MiniMax M2.7 calls in Phoenix | All | Refused by Groq | Rate-limited |
|---|---|---|---|
| 16–19 Nov | 4 062 | 0 | 0 |
| 25 Nov | 714 | 104 | 417 |
| 1 Dec | 1 170 | 325 | 141 |
| 2 Dec | 2 989 | 905 (30 %) | 497 |

That share matches the share of proposals that broke the schema while
other hosts served the model. Checked the same way on the 17 Nov panel run
(FR+ES+IE+LT, 200 cases, agent 0.9.2), 141 of 507 proposal answers break
it, 138 of them by a `"null"` string. Their prompts are 5.9 M of the run's
22.5 M proposal prompt tokens: **26 %**. That is what saving 1 avoids on
such a host, and it is a lower bound: a repeated prompt also carries the
refused answer, and the second answer can fail too. None of the 476
critique answers broke the schema.

On Groq the same answers end in a provider error: about 32 cases a run,
retried in full each time. Re-sending succeeds only by chance: of the cases
that failed so on 1 Dec, 24 failed in one run and passed in the other, and
16 failed in both.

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
