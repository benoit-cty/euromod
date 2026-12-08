# Risk Register & Decision Log

## 1. Risk register (initial)

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|-----------|--------|------------|
| R1 | LLM endpoint constraints (e.g. OpenAI-only via ALOHA) block the contractual multi-LLM comparison | M | H | Resolve the endpoint question at kick-off; fallback = open-weight models on JRC/Bedrock infra |
| R2 | Source-access friction (anti-bot middleware à la Anubis/Tricoteuses, scanned PDFs, OCR) delays ingestion | H | M | Prefer official bulk/open-data channels (DILA dumps, eISB); pick pilot countries with source survey done *before* committing |
| R3 | Activity 1 deadline (4 weeks incl. kick-off) too tight | M | M | Pre-draft schema before kick-off; scope to pilot needs only |
| R4 | Temporal consolidation unavailable for some countries (only amendment acts published) | M | H | Country selection criterion; adapter effort asymmetry documented in D2 |
| R5 | Hallucinated/unsupported citations undermine trust of modelling teams | M | H | Critique step, verbatim-quote rule, supportedness KPI, human-in-the-loop UI |
| R6 | Golden-set ground truth disputed or unavailable (past EUROMOD exports) | M | H | Request exports at kick-off; adjudication protocol with country experts |
| R7 | Scope creep: "extensible to all EU law / 27 countries" read as build-it-now | M | M | Architecture demonstrates extensibility; pilot delivers 5 adapters max, thin slices |
| R8 | JRC report clearance slower than 31 Dec deadline | M | M | Draft continuously; near-final by early Dec; clarify "draft vs cleared" at kick-off |
| R9 | IT-team availability/bandwidth mismatch on shared activities (2 & 3 UI) | M | M | Explicit division of labour at kick-off; interfaces specified so work parallelises |
| R10 | Non-codified parameters treated as RAG failures instead of a distinct source class | L | M | Provenance schema from Activity 1; routing KPI in Activity 4 |
| R11 | JRC insists on exhaustive upfront corpus (reading Activity 2 as "full RAG"), blowing the 20-day budget | M | H | Get the reviewer's written agreement on the "lazy RAG" reading at kick-off (outcome: [RAG_architecture_and_implementation.md](../Nomotheca-RAG/RAG_architecture_and_implementation.md) §2.1); fallback = bulk-ingest only 1–2 easy countries, lazy for the rest |
| R12 | Live agentic fetching hits anti-bot/rate limits at run time | M | M | Cache-first design (each source hit once); official bulk endpoints preferred; freeze cache before eval runs |

### Status, 30 Nov 2026

- **R1:** the multi-LLM comparison runs through `nomos-llm`, but JRC cannot use OpenAI models in production.
  The model question is now about production, not only the report ([roadmap.md](roadmap.md) §6).
- **R7:** three countries were added beyond the pilot (D-013). That work is outside the five-country scope
  the deliverables are judged on.
- **R8:** the early-December near-final draft is no longer reachable as planned.
- **R12** materialised: web search from the JRC network is blocked or throttled (D-018).

### Status, 8 Dec 2026

- **R1:** GPT@JRC now offers GLM-5.3-Flash and Qwen3.8-27B-FP8, and MiniMax will be removed from JRC.
- **R9:** the database is deployed and run by JRC's IT team; the worker runs in a VM, with Podman,
  operated by a JRC developer.

## 2. Decision log

Append a row as a decision lands; [roadmap.md](roadmap.md) links here. A decision with architectural
weight also gets an [ADR](adr/). "—" means the date was not recorded.

| # | Date | Decision | Options considered | Rationale | Where recorded |
|---|------|----------|--------------------|-----------|----------------|
| D-001 | — | Pilot countries: France, Spain, Netherlands, Ireland, Lithuania | The kick-off slate in [00](00_project-overview.md) §4.1 | Spread of access and language | CLAUDE.md |
| D-002 | — | Storage: one PostgreSQL 17 + pgvector for legislation, parameters, evaluation and jobs | PostgreSQL + pgvector, MongoDB | One database; nothing at runtime is a file | CLAUDE.md |
| D-003 | — | Workflow: a deterministic step pipeline with PydanticAI calls for proposing and critiquing, not a free-roaming agent | LangGraph, ALOHA, PydanticAI | Every provider (the multi-LLM comparison is contractual); typed structured output; testable with mock models | CLAUDE.md; re-confirmed as D-017 |
| D-004 | — | Temporal model: consolidated versions with validity intervals | Consolidated with intervals, amendment-diff chain | Point-in-time retrieval with `validity @> date` | Nomotheca-RAG/12_ingestion-architecture.md |
| D-005 | — | UI: Tauri 2 + Svelte 5 desktop apps that execute nothing | Desktop app, web app on JRC infrastructure | The analyst holds one credential, their own database login | [ADR 0004](adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md) |
| D-006 | — | Models are provider-prefixed strings; keys live on the worker only | — | Swap and compare models without code changes | CLAUDE.md; [jrc_models_benchmark.md](jrc_models_benchmark.md) |
| D-007 | 8 Sep 2026 | Guidance is citable evidence with a visible class | — | — | [ADR 0001](adr/0001-guidance-is-citable-evidence-with-a-visible-class.md) |
| D-008 | 8 Sep 2026 | Légifrance ELI URLs resolve through a browser fallback | — | — | [ADR 0002](adr/0002-legifrance-eli-urls-resolve-through-a-browser-fallback.md) |
| D-009 | 8 Sep 2026 | Regional acts are child jurisdictions, scoped by the parameter's region | — | — | [ADR 0003](adr/0003-regional-acts-are-child-jurisdictions-scoped-by-the-parameter-region.md) |
| D-010 | 22 Sep 2026 | Model access lives only in a worker fed by a Postgres job table | — | — | [ADR 0004](adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md) |
| D-011 | 29 Sep 2026 | Analysts edit parameter metadata; the export is a change set | — | — | [ADR 0005](adr/0005-analysts-edit-parameter-metadata-and-the-export-is-a-change-set.md) |
| D-012 | 4 Nov 2026 | Collective agreements are evidence | — | — | [ADR 0006](adr/0006-collective-agreements-are-evidence.md) |
| D-013 | 27 Nov 2026 | Ingest Estonia, Finland and Italy beyond the pilot (migration 0011); request Slovenia's PISRS API access | The EU survey's first tier | Official structured sources, no key needed | [EU_sources_survey.md](../Nomotheca-RAG/EU_sources_survey.md) |
| D-014 | 28 Nov 2026 | Keep BGE-M3 as the default embedding model for now; Qwen3-Embedding-0.6B is embedded beside it | BGE-M3, Qwen3 | Qwen3 is better overall (top 15: 71% vs 68% on 92 cases) but weak on Lithuanian. Open again after the deliverables. | [roadmap.md](roadmap.md) §4 |
| D-015 | 28 Nov 2026 | Do not let a model write the keyword-search words; halve the keyword weight instead (built 30 Nov 2026: migration `0012_search_chunks_fts_weight.sql`, `retrieval.FTS_WEIGHT = 0.5`) | Model-written words, halved weight, keyword search only as a fallback | On 92 cases model-written words gained what halving the weight gains, at an extra model call | [roadmap.md](roadmap.md) §4 |
| D-016 | 29 Nov 2026 | Close Spanish versions on BOE's own repeal date (`fecha_derogacion`) | Rule-based end dates for spent acts | The source states it; 2,245 versions closed. Spent but unrepealed acts are left to ranking. | Nomotheca-RAG/CLAUDE.md |
| D-017 | 30 Nov 2026 | Stay on PydanticAI; share tools across applications through MCP | LangGraph, OpenAI Agents SDK, Google ADK, Microsoft Agent Framework | Covers tool agents, MCP and durable execution; the others tie to a vendor or to LangChain | — |
| D-018 | 30 Nov 2026 | Find acts through each portal's own search API first; the self-hosted SearXNG only as a last resort | Tavily, SearXNG, portal APIs | Official ids, no scraping; from the JRC network SearXNG has only Google's programmable search, which throttles | [roadmap.md](roadmap.md) §4; `Nomergon-worker/searxng/settings.yml` |
| D-019 | 30 Nov 2026 | Changes that enter into force during the system year are proposed with their start date, and EUROMOD is asked to take them in | Hold the 1 January value (`start_of_year`), the value in force mid-year, a weighted average | Keep EUROMOD current with the law; asked of the EUROMOD team in [questions.md](../questions.md) G7. The parameters curated `start_of_year` to match EUROMOD's past practice (FR 8, several NL) are to be revisited, and the benchmark still scores such a proposal against EUROMOD's held value | questions.md G7 |
| D-020 | 30 Nov 2026 | One country-neutral model of legal instruments: form, norm level (decided by the maker), provision term, text state, dated relations including `implements` to the parent provision, trust class | One instrument type per level; consolidating as-made texts ourselves | An Irish S.I. is a form, not a level, and its provisions are articles or regulations by its own wording; an Act's «as may be prescribed» needs a link to the S.I. that prescribes it. Done for Ireland; the other adapters' enabling clauses are to follow | [ADR 0007](adr/0007-one-model-of-legal-instruments-across-countries.md) |

## 3. Assumptions made at kick-off

- A1: Contract start ≈ early July 2026 (D1 deadline 1 Aug = start + 4 weeks).
- A2: "Implementation" in Activity 2 means a working vertical slice + proposal doc, not production system for 5 countries.
- A3: Write-back to EUROMOD files is export-based, not direct modification. Settled: the export is a change set
  ([ADR 0005](adr/0005-analysts-edit-parameter-metadata-and-the-export-is-a-change-set.md)).
- A4: National legal texts are public data and may be sent to external LLM APIs. Not confirmed in writing;
  production at JRC uses JRC's own gateway (R1).
