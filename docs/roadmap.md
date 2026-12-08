# Nómos roadmap

The one living plan for the project: where each deliverable stands, what comes next and in which order,
and what is waiting on a decision. It links the detailed documents rather than repeating them.

- **Last updated:** 8 Dec 2026.
- **Keep it current:** update it at each fortnightly call with JRC.
- **Where the details live:** decisions in the [decision log](07_risks-and-decisions.md#2-decision-log),
  decisions with architectural weight in an [ADR](adr/), work items as issues under `.scratch/`.

The contract plan in [00_project-overview.md](00_project-overview.md) remains the reference for scope and
acceptance. This roadmap tracks progress against it and carries the plan beyond 31 Dec 2026.

## 1. Where we stand (8 Dec 2026)

**Seven days remain before the 15 Dec deadline of Activities 3 and 4.** The system is built and
measured; neither deliverable document is written. Writing them is now the critical path.

### Deliverables

| # | Activity | Deadline | Status | Evidence |
|---|---|---|---|---|
| 1 | Policy parameter format | 1 Aug 2026 | Document written. Acceptance not recorded here. | [Param_Schema/parameter_report.pdf](../Param_Schema/parameter_report.pdf) (29 Jul) |
| 2 | RAG architecture & implementation | 15 Nov 2026 | Document written; system running for 5 pilot countries. Acceptance not recorded here. | [Nomotheca-RAG/RAG_architecture_and_implementation.pdf](../Nomotheca-RAG/RAG_architecture_and_implementation.pdf) (29 Sep) |
| 3 | Agentic workflow: architecture documentation | **15 Dec 2026** | System built and evaluated. **The deliverable document is not yet assembled.** | Outline in [03_activity3_agentic-workflow.md](03_activity3_agentic-workflow.md) §4; material in `Nomoscope-agentic-workflow/` (README, CLAUDE.md), [llm-providers.md](llm-providers.md), [ADR 0004](adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md), [ADR 0005](adr/0005-analysts-edit-parameter-metadata-and-the-export-is-a-change-set.md), [ADR 0007](adr/0007-one-model-of-legal-instruments-across-countries.md), [ADR 0008](adr/0008-phoenix-is-the-observability-backend.md) |
| 4 | Validation dataset + KPI report | **15 Dec 2026** | Dataset in place: golden set for the 5 pilot countries, 250-case benchmark panel. **The KPI report is not yet written, and its final runs are not made.** | `Nomokrisis-evaluation_pipeline/golden_set_<CC>.md`, [jrc_models_benchmark.md](jrc_models_benchmark.md), `.scratch/eval-followups/` |
| 5 | Technical report (co-authored) | **31 Dec 2026** | Chapter notes written 8 Dec; no chapter drafted. | [final_report.md](final_report.md) |
| 6 | On-site meeting, Seville | 31 Dec 2026 | Not recorded here. | — |

### Done since 30 Nov

- **Everything is on `main`.** The branch `test-amending-with-anthropic` (the Estonian, Finnish and
  Italian adapters, migration 0011, the LLM settings dialog, SearXNG, the Spanish repeal-date fix) was
  merged on 8 Dec (pull request #1), then `feat/mcp` (pull request #2: the MCP server over HTTP, with
  `add_source` and `submit_finding`).
- **The JRC deployment exists** (as told by JRC on 8 Dec): the database is deployed and run by JRC's IT
  team, and the worker runs in a VM, with Podman, operated by a JRC developer.
- **The documentation was checked against the code** (8 Dec): superseded plans and finished issue folders
  were removed, and the remaining documents corrected.
- **A database follows the checkout by itself.** `make upgrade` runs with `make up*`, `make worker-update`
  and both applications, and the review application names what is missing at startup.
- **Later amendments and parent acts are followed in retrieval** (agent 0.9.4–0.9.6, ADR 0007), and the
  workflow's keyword weight is halved (migration 0012, agent 0.9.10). Both were items of section 4.
- **Token use measured and reduced** (agent 0.10.0–0.10.4, [jrc_models_benchmark.md](jrc_models_benchmark.md) §11):
  - A model's answer is read leniently, so a spelling slip (`"null"` for no value) no longer costs a second
    call. On recorded MiniMax M2.7 answers that is about 26 % of its proposal tokens.
  - The critic is not called on a proposal the mechanical checks already refuse: 2 % fewer prompt tokens on
    190 panel cases, same accuracy.
  - OpenRouter errors are retried and reported as what they are.
- **Two runs can be compared case by case**: `nomokrisis-eval compare`, with the workflow settings recorded
  on each run.
- **Review application:** a legislation reader, and the corpus shown per year and per kind of text.
- **A Lithuanian quote-check bug is fixed** (2 Dec), and the stack builds on Ubuntu 24.04.
- **The prompt moved from 0.17.0 to 0.20.0** (30 Nov). The development machine's database holds no GPT panel run on it;
  the shared JRC database was not checked for this update.

### The system in numbers

- **Accuracy:** the last full GPT panel is still the one of 25 Nov (gpt-6.1-sol, prompt 0.16.0, 250
  parameters): the right value for **163 (65%)**, 53 with no value found.
  - The four December panel runs are MiniMax M2.7 through OpenRouter, made to measure tokens. They lost 40
    to 97 cases each to provider errors and are not accuracy figures.
- **Corpus:** the 5 pilot countries (FR, ES with its regions, NL, IE, LT), plus Estonia, Finland and Italy.
  - The three new countries are ingested and embedded.
  - They have no EUROMOD parameter export yet, so the workflow cannot run on them.
- **Models:** JRC cannot use OpenAI models in production.
  - On the 18–19 Nov panel (200 parameters, four countries), DeepSeek V4 Flash and MiniMax M2.7 came within
    one run's noise of GPT ([jrc_models_benchmark.md](jrc_models_benchmark.md) §10.7–10.10).
  - **MiniMax M2.7 can no longer be measured reliably through OpenRouter.** Since 25 Nov it is served by
    Groq alone, which refuses about 30 % of its calls and rate-limits others (§11.6). A final MiniMax run
    would need MiniMax's own API.
  - **JRC's model list changed** (as told by JRC on 8 Dec): GPT@JRC now offers GLM-5.3-Flash and
    Qwen3.8-27B-FP8, and MiniMax will be removed from JRC.
  - The GLM 5.3 and Qwen 3.8 runs of 26 Nov: state not checked for this update.

### Housekeeping that cannot wait

- **The tiered-first-call experiment is unfinished** (`.scratch/first-pass-tiered-evidence/`). The French
  baseline run is one case short and the Irish one stopped at 20 of 50. Finish or drop it before the
  freeze: it is off by default (`WORKFLOW_FIRST_PASS_K=0`) and must stay off in the final runs.

## 2. Now → 15 Dec 2026: Activities 3 and 4

Seven days. In this order, and the two documents can be written while the runs are going:

1. **Deploy the worker from `main`** (`make worker-update`), at JRC too.
2. **Choose the models for the final runs, today.**
   - GPT stays as the reference.
   - DeepSeek V4 Flash is the open-weight candidate that can be run now.
   - GLM-5.3-Flash and Qwen3.8-27B-FP8 are the models JRC can now run on its own gateway: they are the
     candidates that matter for production.
   - MiniMax M2.7 will be removed from JRC. The report keeps its November figures and says why; a new run
     is no longer needed for the production question.
3. **Freeze code and corpus, then run the 250-case panel** on prompt 0.20.0 with those models.
   - Risk R12 asks for a frozen cache during evaluation runs.
   - Azure runs at 2 cases at a time (rate limits at 4).
   - These runs are the numbers of the KPI report. A panel run takes several hours per model: start by
     10 Dec to leave time for one repeat.
4. **Write the KPI report (Activity 4).**
   - Lead with the two client numbers: **ready to accept** and **wrong proposals**
     ([jrc_models_benchmark.md](jrc_models_benchmark.md) §10.1).
   - Then the KPI framework of [04_activity4_validation.md](04_activity4_validation.md) §2, per country and per model.
   - Build it from the final runs, the golden set and the evaluation reviews.
   - Fallback if the final runs slip: the November panel figures, stated as such.
5. **Assemble the architecture documentation (Activity 3)** following [03](03_activity3_agentic-workflow.md) §4.
   - The ADRs and package docs already hold most of the content.
   - The architecture posters in `docs/` can serve as figures.
   - It does not depend on the runs: start it now.

Hold every improvement in section 4 until both documents are out.

## 3. 15 → 31 Dec 2026: Activity 5, the technical report

- **Write the report from the notes** in [final_report.md](final_report.md). Most chapters come from the
  two December documents.
- **Agree co-authorship and clearance with JRC now.** The early-December target for a near-final draft was
  missed (risk R8). To agree: authorship and credit, the JRC technical-report template and publication
  channel, and whether 31 Dec means a draft or a cleared report. The language is English; the figures are
  the architecture diagrams of the earlier deliverables.
- **Points the notes leave open:** results by retrieval strategy, and human-review metrics (no data).
- **Write its roadmap chapter from sections 4 and 5 below.**

## 4. After the contract: next quarter (Q1 2027)

Ordered by measured effect where there is one.

| Item | Why | State |
|---|---|---|
| **Parent-act links for the other countries** (ADR 0007) | Ireland's S.I.s now record their maker, their provisions' own term and an `implements` link to each parent section (1 135 links); retrieval follows them down. The other adapters' enabling clauses («Vu le code…, notamment son article…», «Gelet op artikel…», «… seaduse § … alusel») are not read yet. | Ireland done 30 Nov; others proposed |
| **Give the Irish principal Acts real section dates** (eISB Legislation Directory for Acts, `isbc/{year}_{no}`) | No section of the Taxes Consolidation Act 1997 or the Social Welfare Consolidation Act 2005 has a text in force in 2025: the as-enacted text is closed at 2022 (`countries/ie/parser.py`, BASELINE_ACTS), and a revised SWCA section starts at its latest amendment, often in 2026. The retrieval steps that follow a section to the S.I.s made under it or to the texts amending it (30 Nov) can only fire from a section in force; on the 30 Nov re-run they fired from TCA s. 15 and from S.I.s, never from the SWCA. | Proposed |
| **Keep later years' values out of the parameter descriptions used in a blind benchmark** | Several Irish descriptions, written from a later export, state the 2025 and 2026 values («up from 8.9% in 2025», «Current value €198.90/week»). A blind 2025 run then reads the answer in its own prompt. The 30 Nov description corrections state no year's figure. | Found 30 Nov; not addressed |
| **Find acts through each portal's own search API**; SearXNG only as a last resort | The scout's web search is off. SearXNG works, but from the JRC network only Google's programmable search answers, and it cut us off after about 20 queries (30 Nov). Portal searches return official ids and have no such limit. | Direction agreed 30 Nov. Spain (BOE) and Lithuania (data.gov.lt) probed live; the Dutch and Italian searches are already in the adapters. |
| **Run the parameters of one article as one request** | Parameters that read the same article (the rates of one schedule, the amounts of one decree) are each run alone. One request per article would divide the evidence cost by the group size: the largest saving left ([benchmark](jrc_models_benchmark.md) §11.7). | Proposed |
| **Refuse less often on the first proposal** | Proposals after a gap-fill round are 35 % of the prompt tokens, and 72 % of them end "not found" again. Sending them less text is not safe (§11.4). | Proposed |
| **Tiered first call**: fewer extracts first, the rest only if needed (`WORKFLOW_FIRST_PASS_K`) | On the French 50 with k=8: 12 % fewer tokens on the cases settled at once, 29 % more on the 22 % that needed the rest, 4 % more overall. | Built 1 Dec, off by default; comparison unfinished (`.scratch/first-pass-tiered-evidence/`) |
| **Measure the lenient reading on a host that passes answers on** | The 26 % saving for MiniMax is computed on recorded answers, not measured live. It needs a switch for the lenient reading, and a host that passes answers on unchanged (MiniMax's own API; another model on GPT@JRC would do as well). | Proposed |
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
- **Deployment at JRC:** the database is run by JRC's IT team and the worker by a JRC developer, in a VM
  with Podman. What remains is in [it_needs_for_deployment.md](it_needs_for_deployment.md): the production
  model question above and the shared database roles (`Nomergon-worker/db/roles.sql`).
- **Keeping the corpus current:** nightly embedding and translation jobs are still submitted by hand. There is
  deliberately no scheduler yet.

## 6. Waiting on a decision or a person

| Question | Who | Where |
|---|---|---|
| Which models may production use, and which go into the final comparison? | Hannes with JRC B.2 | [jrc_models_benchmark.md](jrc_models_benchmark.md) |
| Is a final MiniMax M2.7 run still wanted, now that JRC will remove MiniMax? It would need MiniMax's own API key. | Hannes | [jrc_models_benchmark.md](jrc_models_benchmark.md) §11.6 |
| Acceptance of deliverables 1 and 2; co-authorship and clearance of the report | JRC B.2 | [00](00_project-overview.md) §4.5, [section 3](#3-15--31-dec-2026-activity-5-the-technical-report) |
| The EUROMOD team's answers on the working hypotheses (system year, income year, rates) | EUROMOD team | [questions.md](../questions.md) |
| EUROMOD parameter exports for Estonia, Finland, Italy | EUROMOD team | — |
| A PISTE account (France's official Légifrance API) for portal search | Hannes | [roadmap §4](#4-after-the-contract-next-quarter-q1-2027) |
| A paid search key (Brave or Tavily) for what portal search cannot cover, or none | Hannes | `Nomergon-worker/searxng/settings.yml` |
| Resume the translation of the Estonian, Finnish and Italian texts? | Hannes | — |
| PISRS API access (Slovenia) | Slovenian ministry | `Nomotheca-RAG/Slovenia_sources_analysis.md` |

## 7. Work in progress (`.scratch/`)

Finished folders were removed on 8 Dec 2026 (contributed documents, the worker's contracts, the first
autonomous-communities work, the three benchmark reviews); git history keeps them.

| Folder | Subject | State |
|---|---|---|
| `es-regional-law/` | Agents find Spanish regional law on the web and ingest it. Also holds what was left of the autonomous-communities work (issue 12) and the BOE regional coverage table. | Not started: issues ready for an agent, the re-run for a human |
| `shared-legislation-mcp/` | MCP server for colleagues | Built and merged; the roll-out to colleagues waits on a human |
| `first-pass-tiered-evidence/` | Tiered first call: fewer extracts on the first model call | Unfinished experiment; two baseline runs to complete or drop |
| `corpus-gaps-20261126/` | Parameters with no source found, and what each asked for | Summary and two CSV files |
| `eval-followups/` | Open items left by the French and Lithuanian benchmark reviews and by the corpus-gaps report | Needs triage |
