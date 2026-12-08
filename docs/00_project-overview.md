# JRC Expert Contract — Project Overview & Master Plan

**Client:** JRC.B.2 (Fiscal Policy Analysis Unit), Directorate B, Seville
**Goal:** Pipeline that partially automates the update & validation of EUROMOD (and potentially EDGE-M3 / DIRECT) fiscal parameters via a multilingual RAG system + agentic workflow, for 5 pilot member states.
**Status:** the scope and deliverables below are the contract's and still hold; progress against them is in [roadmap.md](roadmap.md).

---

## 1. Mission in one sentence

Build (with the JRC.B.2 IT team) a temporally-aware, multilingual RAG over fiscal legislation of 5 EU member states, plug it into an agentic workflow that proposes parameter updates in a structured format, expose the proposals in a validation UI, and evaluate the whole thing with a KPI-driven validation dataset and a co-authored technical report.

## 2. Deliverables, effort and deadlines

| # | Activity | Units | € | Deadline | Deliverable |
|---|----------|-------|---|----------|-------------|
| 1 | Policy Parameter format | 15 | - | **1 Aug 2026** | Spec document for parameter format |
| 2 | RAG architecture & implementation | 100 | - | **15 Nov 2026** | Architecture proposal document (interim payment after 1+2) |
| 3 | Agentic workflow | 80 | - | **15 Dec 2026** | Architecture documentation |
| 4 | Validation | 35 | - | **15 Dec 2026** | Validation dataset + KPI report |
| 5 | Technical report | 30 | - | **31 Dec 2026** | Co-authored report (multi-country, multi-LLM eval) |
| 6 | On-site meeting Seville (≤3 days) | 30 | - | **31 Dec 2026** | Meeting (best timed during Activities 1–2) |



## 3. Critical-path reading of the timeline

- Activity 1 is due **4 weeks after start** → it must begin at kick-off. It is small (15 units) but everything downstream (RAG output contract, agent output schema, validation ground truth) depends on the parameter format. Treat it as the keystone deliverable.
- Activity 2 is the biggest block (100 units) and gates the interim payment. Architecture proposal is the deliverable — not a finished system — so scope the document as "proposal serving as basis for implementation", with implementation happening jointly with the IT team.
- Activities 3 & 4 land on the same date (15 Dec). Validation dataset construction should start *during* Activity 2 (golden set of parameters per country), not after Activity 3.
- Activity 6 (Seville visit) is explicitly tied to Activities 1–2 → propose scheduling it **September/October 2026**, when the architecture proposal is in draft form and in-person whiteboarding has maximum value.

## 4. Cross-cutting decisions asked at kick-off (history)

These were the questions of July 2026. What was decided is in the decision log,
[07_risks-and-decisions.md](07_risks-and-decisions.md); what is still open is in
[roadmap.md](roadmap.md) §6 and [questions.md](../questions.md).

1. **Country selection** — criteria stated in the contract: variation in *accessibility* and *language*. The slate proposed for discussion was France, Ireland, one "hard access" case (Greece or Bulgaria), one structured-portal case (Estonia or Finland) and one large or federal case (Spain or Germany). **Decided (D-001): France, Spain, the Netherlands, Ireland, Lithuania.** Estonia, Finland and Italy were added later as corpus adapters, outside the pilot (D-013).
2. **Which models are in scope for parameters?** The contract says "fiscal models" (EUROMOD, EDGE-M3, DIRECT). The format was written for EUROMOD, to extend to the others; that extension is still open.
3. **Ground truth of parameters** — not all EUROMOD parameters are legislation-derivable; some are national-team-sourced. The parameter format carries provenance metadata for that reason.
4. **Infrastructure constraints** — the contract asks for JRC GitLab; the code is still on a private GitHub repository (open question G3 in [questions.md](../questions.md)). Multi-provider LLM access is a contractual need, since the report compares several LLMs (D-006).
5. **Definition of "done" per deliverable** — acceptance criteria in writing (payment is acceptance-gated). Acceptance of deliverables 1 and 2 is still to be recorded ([roadmap.md](roadmap.md) §6).

## 5. Working rhythm

- Fortnightly progress calls with JRC (contractual). Standing agenda: progress vs. plan / blockers / decisions needed / next fortnight.
- Documentation written continuously, not at deadline.

## 6. Where the documents are

| Document | What it is |
|---|---|
| [roadmap.md](roadmap.md) | The living plan: deliverable status, next steps, open decisions |
| [07_risks-and-decisions.md](07_risks-and-decisions.md) | Risk register and decision log |
| [adr/](adr/) | Decisions with architectural weight |
| [../Param_Schema/parameter_report.md](../Param_Schema/parameter_report.md) | Deliverable 1: the policy parameter format |
| [../Nomotheca-RAG/RAG_architecture_and_implementation.md](../Nomotheca-RAG/RAG_architecture_and_implementation.md) | Deliverable 2: RAG architecture and implementation |
| [03_activity3_agentic-workflow.md](03_activity3_agentic-workflow.md) | Original plan of Activity 3, kept as the outline of its document |
| [04_activity4_validation.md](04_activity4_validation.md) | Original plan of Activity 4, kept for its KPI framework |
| [final_report.md](final_report.md) | Activity 5: chapter notes of the technical report |
| [jrc_models_benchmark.md](jrc_models_benchmark.md) | Model comparison results |
| [it_needs_for_deployment.md](it_needs_for_deployment.md) | What a deployment at JRC needs |
| [vocabulary.md](vocabulary.md), [../CONTEXT.md](../CONTEXT.md) | Glossary |
| [../questions.md](../questions.md) | Open questions for the EUROMOD team |

The plans of Activities 1, 2 and 5 and the kick-off question list were removed in December 2026:
the delivered documents above replace them.

## 7. Architecture

![Nómos architecture](nomos-architecture-light.svg)

One PostgreSQL database holds the legislation, the parameters, the review queue, the evaluation
and the job table. Six Python packages work on it:

- **Nomotheca** (`Nomotheca-RAG/ingest`): fetches, archives, parses and loads legislation; eight country adapters (the five pilots, plus Estonia, Finland and Italy).
- **Nomoscope** (`Nomoscope-agentic-workflow/pipeline`): the workflow, frame → retrieve → propose → critique → diff → enqueue.
- **Nomokrisis** (`Nomokrisis-evaluation_pipeline`): scores the workflow against the golden set and the benchmarks.
- **Nomergon** (`Nomergon-worker`): the worker. It runs every job of the three packages above and is the only process with model keys, the embedding model and internet access.
- `nomos-llm`: provider access for every LLM call.
- `mcp-server`: search and findings for an analyst's own assistant.

Two desktop applications (review, RAG chat) execute nothing: they read the database and submit jobs
([ADR 0004](adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md)).
The larger figures are `nomos-architecture-poster.svg` and `nomos-rag-chat-architecture.svg`.
The detailed description is in the root [CLAUDE.md](../CLAUDE.md).
