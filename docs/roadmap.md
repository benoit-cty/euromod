# Nómos roadmap

The one living plan for the project: where each deliverable stands, what comes next and in which order,
and what is waiting on a decision. It links the detailed documents rather than repeating them.

- **Last updated:** 30 Nov 2026.
- **Keep it current:** update it at each fortnightly call with JRC.
- **Where the details live:** decisions in the [decision log](07_risks-and-decisions.md#2-decision-log),
  decisions with architectural weight in an [ADR](adr/), work items as issues under `.scratch/`.

The contract plan in [00_project-overview.md](00_project-overview.md) remains the reference for scope and
acceptance. This roadmap tracks progress against it and carries the plan beyond 31 Dec 2026.

## 1. Where we stand (30 Nov 2026)

### Deliverables

| # | Activity | Deadline | Status | Evidence |
|---|---|---|---|---|
| 1 | Policy parameter format | 1 Aug 2026 | Document written. Acceptance not recorded here. | [Param_Schema/parameter_report.pdf](../Param_Schema/parameter_report.pdf) (29 Jul) |
| 2 | RAG architecture & implementation | 15 Nov 2026 | Document written; system running for 5 pilot countries. Acceptance not recorded here. | [Nomotheca-RAG/RAG_architecture_and_implementation.pdf](../Nomotheca-RAG/RAG_architecture_and_implementation.pdf) (29 Sep) |
| 3 | Agentic workflow: architecture documentation | **15 Dec 2026** | System built and evaluated. **The deliverable document is not yet assembled.** | Outline in [03_activity3_agentic-workflow.md](03_activity3_agentic-workflow.md) §4; material in `Nomoscope-agentic-workflow/` (README, CLAUDE.md, `models_choice.md`, `observability.md`), [ADR 0004](adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md), [ADR 0005](adr/0005-analysts-edit-parameter-metadata-and-the-export-is-a-change-set.md) |
| 4 | Validation dataset + KPI report | **15 Dec 2026** | Dataset in place: golden set for the 5 pilot countries, 250-case benchmark panel. **The KPI report is not yet written.** | `Nomokrisis-evaluation_pipeline/golden_set_<CC>.md`, [jrc_models_benchmark.md](jrc_models_benchmark.md), `.scratch/eval-review-*` |
| 5 | Technical report (co-authored) | **31 Dec 2026** | Outline only. The contract plan aimed for a near-final draft in early December. | [05_activity5_technical-report.md](05_activity5_technical-report.md) |
| 6 | On-site meeting, Seville | 31 Dec 2026 | Not recorded here. | — |

### The system in numbers

- **Accuracy:** the 25 Nov benchmark panel (gpt-6.1-sol, prompt 0.16.0, 250 parameters) gave the right value
  for **163 (65%)**.
  - 53 ended with no value found.
  - In 24 of those 53, 18 of them Irish, the figure was in a text the model was shown and it refused anyway.
    Prompt 0.17.0 targets that case and has only been tried on 7 parameters.
- **Corpus:** the 5 pilot countries (FR, ES with its regions, NL, IE, LT), plus Estonia, Finland and Italy,
  added 27 Nov.
  - The three new countries are ingested and embedded.
  - They have no EUROMOD parameter export yet, so the workflow cannot run on them.
- **Models:** JRC cannot use OpenAI models in production.
  - On the 18 Nov panel (200 parameters, four countries), two open-weight models came close to GPT.
    The share of parameters **ready to accept** was 64% for GPT, 62% for DeepSeek V4 Flash and 60% for
    MiniMax M2.7, within one run's noise.
  - The open models make more wrong proposals: 9–11% of their answers, against 6% for GPT
    ([jrc_models_benchmark.md](jrc_models_benchmark.md) §10).
  - GLM 5.3 and Qwen 3.8 runs from 26 Nov never finished.

### Housekeeping that cannot wait

- **83 uncommitted changes** on branch `test-amending-with-anthropic`. They include:
  - the Estonian, Finnish and Italian adapters;
  - migration `0011_ee_fi_it.sql`, which is **already applied to the shared JRC database**;
  - the LLM settings dialog;
  - SearXNG support;
  - the Spanish repeal-date fix.

  A lost working copy would leave the shared database ahead of every checkout.
- **The worker runs older code.** `make worker-update` deploys the Spanish repeal-date fix and SearXNG support.

## 2. Now → 15 Dec 2026: Activities 3 and 4

In this order:

1. **Commit, review and merge** the branch above.
2. **Deploy the worker** (`make worker-update`). Close the two unfinished runs of 26 Nov.
3. **Choose the models for the final runs.**
   - DeepSeek V4 Flash and MiniMax M2.7 are the open-weight candidates.
   - GPT stays as the reference.
4. **Freeze code and corpus, then run the 250-case panel** on prompt 0.17.0 with those models.
   - Risk R12 asks for a frozen cache during evaluation runs.
   - These runs are the numbers of the KPI report.
5. **Write the KPI report (Activity 4).**
   - Lead with the two client numbers: **ready to accept** and **wrong proposals**
     ([jrc_models_benchmark.md](jrc_models_benchmark.md) §10.1).
   - Then the KPI framework of [04_activity4_validation.md](04_activity4_validation.md) §2, per country and per model.
   - Build it from the final runs, the golden set and the evaluation reviews.
6. **Assemble the architecture documentation (Activity 3)** following [03](03_activity3_agentic-workflow.md) §4.
   - The ADRs and package docs already hold most of the content.
   - The architecture posters in `docs/` can serve as figures.

Hold every improvement in section 4 until both documents are out, unless it moves a KPI before the freeze.

## 3. 15 → 31 Dec 2026: Activity 5, the technical report

- **Write the report** following the outline in [05](05_activity5_technical-report.md) §1. Most chapters come
  from the two December documents.
- **Agree co-authorship and clearance with JRC now.** The early-December target for a near-final draft is no
  longer reachable as planned (risk R8).
- **Write its roadmap chapter from sections 4 and 5 below.**

## 4. After the contract: next quarter (Q1 2027)

Ordered by measured effect where there is one.

| Item | Why | State |
|---|---|---|
| **Look for later amendments of a section before an old amendment is quoted** | On the 30 Nov Irish re-run, 2 of 8 wrong values quoted an outdated amendment: the USC threshold from Finance Act 2011 and the rent credit from Finance Act 2022. The later amendments (Finance Act 2015 s. 2, Finance Act 2024 s. 5) were in the corpus but never in view. Prompt 0.17.0 lets an old amendment through when no later one is in view; a deterministic search for later texts amending the same section would close that gap. | Built 30 Nov (agent 0.9.4–0.9.6, with the Legislation Directory's relations) |
| **Parent-act links for the other countries** (ADR 0007) | Ireland's S.I.s now record their maker, their provisions' own term and an `implements` link to each parent section (1 135 links); retrieval follows them down. The other adapters' enabling clauses («Vu le code…, notamment son article…», «Gelet op artikel…», «… seaduse § … alusel») are not read yet. | Ireland done 30 Nov; others proposed |
| **Give the Irish principal Acts real section dates** (eISB Legislation Directory for Acts, `isbc/{year}_{no}`) | No section of the Taxes Consolidation Act 1997 or the Social Welfare Consolidation Act 2005 has a text in force in 2025: the as-enacted text is closed at 2022 (`countries/ie/parser.py`, BASELINE_ACTS), and a revised SWCA section starts at its latest amendment, often in 2026. The retrieval steps that follow a section to the S.I.s made under it or to the texts amending it (30 Nov) can only fire from a section in force; on the 30 Nov re-run they fired from TCA s. 15 and from S.I.s, never from the SWCA. | Proposed |
| **Keep later years' values out of the parameter descriptions used in a blind benchmark** | Several Irish descriptions, written from a later export, state the 2025 and 2026 values («up from 8.9% in 2025», «Current value €198.90/week»). A blind 2025 run then reads the answer in its own prompt. The 30 Nov description corrections state no year's figure. | Found 30 Nov; not addressed |
| **Halve the keyword-search weight in the workflow's search** (an option of `search_chunks()`, so the UI keeps full weight) | On 92 retrieval cases, the right article is in the top 15 for 59% of cases today and 70% at half weight. Same direction with Qwen3: 63% → 72%. | Built 30 Nov (migration 0012, `retrieval.FTS_WEIGHT`, agent 0.9.10) |
| **Find acts through each portal's own search API**; SearXNG only as a last resort | The scout's web search is off. SearXNG works, but from the JRC network only Google's programmable search answers, and it cut us off after about 20 queries (30 Nov). Portal searches return official ids and have no such limit. | Direction agreed 30 Nov. Spain (BOE) and Lithuania (data.gov.lt) probed live; the Dutch and Italian searches are already in the adapters. |
| **Reuse the articles already found for a parameter** | 720 parameters in the review queue have a citation whose quote was checked; 575 distinct benchmark cases were answered right. Nothing reads them back on the next run. | Proposed |
| **Rank down text that has run out**: past budget laws, older acts of a yearly series, old amending acts | About 30% of what counts as in force on 1 Jul 2025 looks dead and takes 12% of what the model is shown, yet only 1 of 189 citations was dead text. This costs search slots more than correctness. Spain's formally repealed acts are already closed (29 Nov). | Measured; the ranking change is not built |
| **Rare-word weighting in keyword search**, then re-test model-written search words | Today a common term counts as much as a rare one. Model-written words gave no gain on their own (28 Nov). | Proposed |
| **Embedding model** | Qwen3-Embedding-0.6B is embedded beside BGE-M3. Better overall (top-15 71% vs 68%) but weak on Lithuanian. | Decision pending. BGE-M3 stays the default. |
| **Estonia, Finland, Italy: from corpus to runs** | Needs EUROMOD parameter exports, curation, golden sets, and the English translations (GLM translation paused at about 139 of 7,317 texts). | Waiting on exports |
| **Slovenia** | Source analysis done; PISRS API access requested 27 Nov. | Waiting on access |
| Open issue folders | See section 7 below. | — |

## 5. Long term (2027 onwards)

- **More member states**, in the order of [EU_sources_survey.md](../Nomotheca-RAG/EU_sources_survey.md) §2:
  - Czechia and Austria come next.
  - Several countries need a person to act first (§3 of the survey). Austria needs an e-mail to RIS, for example.
- **Other JRC models** (EDGE-M3, DIRECT): open since the kick-off questions. The parameter format was written
  to extend to them.
- **Deployment at JRC:** see [it_needs_for_deployment.md](it_needs_for_deployment.md). This includes the
  production model question above and the shared database roles (`Nomergon-worker/db/roles.sql`).
- **Keeping the corpus current:** nightly embedding and translation jobs are still submitted by hand. There is
  deliberately no scheduler yet.

## 6. Waiting on a decision or a person

| Question | Who | Where |
|---|---|---|
| Which models may production use, and which go into the final comparison? | Hannes with JRC B.2 | [jrc_models_benchmark.md](jrc_models_benchmark.md) |
| Acceptance of deliverables 1 and 2; co-authorship and clearance of the report | JRC B.2 | [00](00_project-overview.md) §4.5, [05](05_activity5_technical-report.md) §2 |
| The EUROMOD team's answers on the working hypotheses (system year, income year, rates) | EUROMOD team | [questions.md](../questions.md) |
| EUROMOD parameter exports for Estonia, Finland, Italy | EUROMOD team | — |
| A PISTE account (France's official Légifrance API) for portal search | Hannes | [roadmap §4](#4-after-the-contract-next-quarter-q1-2027) |
| A paid search key (Brave or Tavily) for what portal search cannot cover, or none | Hannes | `Nomergon-worker/searxng/settings.yml` |
| Resume the translation of the Estonian, Finnish and Italian texts? | Hannes | — |
| PISRS API access (Slovenia) | Slovenian ministry | `Nomotheca-RAG/Slovenia_sources_analysis.md` |

## 7. Work in progress (`.scratch/`)

| Folder | Subject | State |
|---|---|---|
| `es-regional-law/` | Agents find Spanish regional law on the web and ingest it | 10 issues ready for an agent, 1 for a human |
| `es-autonomous-communities/` | Regional decrees as citable evidence | In progress; 1 issue ready for an agent |
| `shared-legislation-mcp/` | MCP server for colleagues | Built and tested; database role half set up; 3 items for a human |
| `contributed-documents/` | Contributed documents in the Ingest tab | 1 issue ready for an agent |
| `corpus-gaps-20261126/` | Parameters with no source found, and what each asked for | Report |
| `eval-review-*` (3) | Reviews of the Luna, FR and LT benchmarks | Each waits on a human |
| `nomergon-worker/` | The worker's contracts | Done (22 Sep) |
