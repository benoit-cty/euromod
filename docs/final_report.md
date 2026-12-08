# Nómos — final report


## 1. Context of the project

- Client: JRC.B.2 (Fiscal Policy Analysis Unit), Seville. Expert contract, July to
  December 2026.
- EUROMOD: the EU tax-benefit microsimulation model. Each year the country teams read the
  new finance acts, decrees and codes in their own language and type the changed figures
  (tax bands, benefit amounts, contribution rates) into the parameter files.
- Why it is costly: about 17 000 parameters over 27 countries, many languages, sources of
  uneven quality, and no recorded link from a parameter to the article it comes from.
- Not every parameter is in the law: some come from the national team or are derived by
  the model. The report must state this early, because it limits what any automation can do.
- The six activities of the contract and their deliverables (table from
  [00_project-overview.md](00_project-overview.md) §2).
- The five pilot countries and why they were chosen (access and language): France,
  Spain with its regions, Ireland, Lithuania, the Netherlands.
- Constraints given by JRC: no OpenAI model in production, several LLMs to compare, JRC
  GitLab, workstations without admin rights.
- `TODO` dates of acceptance of deliverables 1 and 2, date of the Seville meeting.
- `TODO` co-authors and JRC clearance route.

## 2. Main goal

- Partly automate the yearly update: for one parameter and one system year, find the
  value in the law and propose it with the article that states it.
- A person decides. The system proposes, an analyst accepts or rejects, and nothing is
  written into EUROMOD files (export-first: a change set per country).
- Every proposal carries a verbatim quote, checked character for character against the
  stored text. A proposal that cannot be traced to the law is refused by code, not by a
  model.
- Measure it: a validation dataset and KPIs, scored by deterministic code (no LLM judge),
  across countries and across models.
- The two numbers the report leads with: **ready to accept** (right value with its legal
  quote) and **wrong proposals** (§8).
- By-product worth reporting: values where EUROMOD differs from the law
  (findings for the national teams).

## 3. Secondary goal: a generic RAG tool for law

- The legislation database and its search are usable on their own: the RAG chat
  application, the database explorer of the review application, the MCP server for
  colleagues.
- What makes it specific to law:
  - a text is held by version, with its dates in force, so a question is answered as of a
    date;
  - one model of legal instruments across countries (act, decree, statutory instrument,
    collective agreement, circular), with the links between them (amends, implements);
  - each source has a trust class: evidence, guidance or context;
  - citations are in the country's own form and point to an exact passage;
  - original language kept, English machine translation beside it.
- **State the limits clearly:**
  - **It is not a generic RAG for JRC documents.** It reads legislation and the few
    document kinds listed above. Reports, papers, e-mails or datasets are out of scope,
    and the parsing, the temporal model and the ranking would not suit them.
  - **It was not designed for many users.** A handful of analysts, one worker, one GPU,
    jobs run one after another. No load test was made.
  - **It does not hold every law.** The corpus is driven by what the EUROMOD parameters
    need: fiscal and social legislation of the pilot countries, completed on demand when
    a run names a missing act. An answer of "not found" can mean "not ingested".
- `TODO` corpus figures at the freeze (instruments, chunks, per country).

## 4. Global architecture

- One PostgreSQL database (pgvector) that everything reads and writes; why a central
  database rather than files (shared corpus, stable citations, audit trail, comparable
  runs).
- Six Python packages in one workspace. Three form a line, ingest → agentic workflow →
  evaluation; the worker runs all three; `nomos-llm` holds provider access; the MCP
  server is the sixth.
- Two desktop applications (review, chat). They execute nothing and hold one credential,
  the analyst's database login (ADR 0004).
- An MCP server for an analyst's own assistant: search the corpus, list the parameters,
  add a source, and submit a finding, which is a pending proposal and never a decision
  ([mcp-server/ARCHITECTURE.md](../mcp-server/ARCHITECTURE.md)).
- The worker is the only process with model keys, the embedding model and internet
  access. Work is a row in a job table.
- Data contract between the parts: the Activity 1 parameter format.
- Model access: provider-prefixed model names, any OpenAI-compatible endpoint declared in
  configuration, nothing in the pipeline knows the provider.
- Observability: every model call traced in Arize Phoenix.
- Design rules to list with their reason (one line each, link to the ADR):
  human-gated and export-first; mechanical quote check; trust classes; regional scoping;
  nothing at run time is a file.
- Figures: `nomos-architecture-light.svg`, `nomos-architecture-poster.svg`,
  `nomos-rag-chat-architecture.svg`.
- Sources: [CLAUDE.md](../CLAUDE.md), [CONTEXT.md](../CONTEXT.md), [adr/](adr/).

## 5. Parameter format (Activity 1)

- What the format holds: identity, values by year, unit, source type, temporal basis,
  provenance.
- The EUROMOD export, and the curation overlay for what the export lacks or gets wrong
  (units of rate parameters, temporal basis, parameters defined inside functions,
  bracket schedules grouped into one record).
- Temporal bases and why they exist: in force, income year (France), start of year.
- Analyst edits to metadata are rows, and the export back is a change set (ADR 0005).
- Open questions sent to the EUROMOD team (`questions.md`). `TODO` their answers.
- Source: [Param_Schema/](../Param_Schema/), deliverable 1.

## 6. Legislation database and ingestion (Activity 2, Nomotheca)

- Archive first: fetch, snapshot, parse, cut into passages, load, embed, translate.
- Shared core and one adapter per country; what adding a country costs
  (`TODO` effort figure from Estonia, Finland, Italy, added 27 Nov).
- Per-country sources and their difficulties: Légifrance/DILA and KALI (FR), BOE and the
  autonomous communities (ES), eISB, statutory instruments and the Law Reform
  Commission's revised acts (IE), e-tar (LT), BWB and the Staatscourant (NL).
- Temporal model: versions, in-force dates, amending acts against consolidated texts.
- Search: full text plus BGE-M3 vectors, fused by rank; following cross-references,
  implementing acts and later versions.
- Multilingual choice: search in the law's language, translate for the reviewer only.
- Embedding model comparison (BGE-M3 against Qwen3-Embedding) and the keyword-weight
  measurement (roadmap §4).
- Contributed documents and guidance publishers; Country Reports as context only.
- Source: `Nomotheca-RAG/RAG_architecture_and_implementation.pdf`,
  [Nomotheca-RAG/CLAUDE.md](../Nomotheca-RAG/CLAUDE.md), ADR 0001, 0003, 0006, 0007.

## 7. Agentic workflow and review application (Activity 3, Nomoscope)

- A fixed pipeline, not a free agent: frame → retrieve → propose → critique → diff →
  enqueue. Two model steps only; the rest is code and SQL.
- The mechanical checks: verbatim quote, dates, range, arithmetic over quoted operands.
- Gap filling: when the value is not found, the named source is looked up in the corpus,
  then on the official portals (the scout), ingested and tried again.
- Rules learned from the runs: an old amending provision is not the law in force; the
  amount in force, not an average; the held-figure search; the income-year rule.
- Review application: queue, proposal with its quote and source text, accept or reject,
  append-only audit log, golden set page, job submission, LLM settings.
- RAG chat application (links to §3).
- Screenshots from `docs/screenshots/`; the 90-second video.
- Source: [Nomoscope-agentic-workflow/CLAUDE.md](../Nomoscope-agentic-workflow/CLAUDE.md),
  ADR 0004, 0005.

## 8. Worker (Nomergon)

- Why one worker: keys, GPU and internet access in one place; workstations stay passive.
- Job table, priorities, parallel slots, one GPU build at a time, logs and results as rows.
- Published model list; settings changed from the application without a restart.
- Same image for the development machine and for JRC (GPU, GPU without admin rights, CPU).
- Source: [Nomergon-worker/README.md](../Nomergon-worker/README.md).

## 9. Evaluation pipeline (Activity 4, Nomokrisis)

- Three datasets and what each is for: golden set (113 hand-checked parameters,
  regression test), country benchmark (every parameter of one country), panel (250
  parameters, 50 per country, fixed stratified draw: the dataset for comparing models).
- The benchmark task: blind update from year Y−1 to Y, scored against EUROMOD's own
  value.
- Scoring by deterministic code; value normalisation; no LLM judge.
- Metrics and how to read them (ready to accept, wrong proposals, left to the analyst;
  coverage, precision and change recall as diagnostics).
- OpenFisca as a second source that corroborates and never serves as evidence.
- Limits to state: one run per configuration in most cases, run-to-run noise of one or
  two cases per country, the metric certifies value and quote but not the start date,
  analyst time saved was not measured.
- Source: [04_activity4_validation.md](04_activity4_validation.md),
  [Nomokrisis-evaluation_pipeline/CLAUDE.md](../Nomokrisis-evaluation_pipeline/CLAUDE.md),
  `golden_set_<CC>.md`.

## 10. JRC deployment

- What is deployed today (as told by JRC on 8 Dec 2026):
  - the database, deployed and run by JRC's IT team (JRC PostgreSQL DEV: `nomos-core`,
    `nomos-phoenix`);
  - the worker, in a VM with Podman, operated by a JRC developer;
  - GPT@JRC as the model gateway (`jrc/` prefix). It now offers GLM-5.3-Flash and
    Qwen3.8-27B-FP8, and MiniMax will be removed.
  - `TODO` where the two applications run (the route for a VDI without admin rights
    exists: `make ui` in a container), and the exact state at the date of the report.
- Minimal deployment: one PostgreSQL 17 with pgvector, one Linux VM for the worker and
  Phoenix, the desktop application, one authorised model endpoint.
- Sizing: pilot database under 1 GB; about 15 GB estimated for 27 countries; 100 GB to
  provision.
- Database roles: worker role, reviewer group, one login per analyst.
- How a database follows the code (`make upgrade`, numbered migrations).
- What was hard on the JRC side, as lessons: no admin rights, no NVIDIA container
  toolkit, no TLS on the database, one extension needing a DBA, web search blocked from
  the JRC network.
- Security audit: summary table and what is fixed. Points that must be closed before a
  shared deployment: job payloads, default credentials, TLS. `TODO` fix status.
- Code audit: one paragraph and the fix status.
- Source: [it_needs_for_deployment.md](it_needs_for_deployment.md),
  [podman.md](podman.md), [docker.md](docker.md),
  [security_audit.md](security_audit.md), [code_audit.md](code_audit.md).

## 11. Evaluation results

Source: [jrc_models_benchmark.md](jrc_models_benchmark.md). Section numbers below are
that document's.

- **Question asked.** JRC cannot use OpenAI models in production: can an open-weight
  model replace GPT (gpt-6-luna proposing, gpt-6.1-sol checking)? Runs went through
  OpenRouter, since the contractor has no access to the JRC network (the JRC
  deployment of §10 is operated by JRC staff).
- **JRC's model list changed on 8 Dec.** GPT@JRC offers GLM-5.3-Flash and Qwen3.8-27B-FP8
  and will remove MiniMax. Both new models were measured on 40 cases only, so the final
  runs should cover them; the MiniMax figures below remain as a comparison point.
- **Headline, four-country panel, 192 legislative parameters (§10.7, §10.10).**

  | Ready to accept | GPT | DeepSeek V4 Flash | MiniMax M2.7 |
  |---|---|---|---|
  | 18 Nov | 64.1 % | 62.0 % | 59.9 % |
  | 19 Nov, after the Irish and Spanish corpus work | 65.6 % | 64.6 % | 66.1 % |

  Wrong proposals on 19 Nov: 11, 11 and 12. The three models are within the noise of one
  run. **The model is no longer what limits the score.**
- **The country matters more than the model.** GPT on 24 Nov (run 261, and run 260 for
  NL): Lithuania 87 %, France 76 %, Netherlands 66 %, Spain 65 %, Ireland 40 %. The
  low scores are corpus problems (no consolidated Irish text, missing regional acts in
  Spain), not wrong answers.
- **Full-country runs.**
  - Lithuania, 117 parameters, 14 Nov: GPT 77.8 % correct, all-MiniMax 70.1 %.
  - France, 345 parameters, 16 Nov: GPT 65.2 %, all-MiniMax 38.8 %.
  - France again, 24 Nov, GPT: 83 % ready to accept (282 of 340), 14 wrong proposals of
    296, 17 values where EUROMOD is one unit off the law.
  - The gain from 16 to 24 Nov came from corpus and pipeline fixes, with the same model.
- **Hallucination.** No invented quote in any run: the quote check makes it impossible.
  What remains is a real quote from the wrong text (an old amending act, the wrong row
  of a table, a later revaluation).
- **Models that do not work on this task.** Mistral Small 3.2 and Gemma 4 31B do not
  fill the answer structure on long legal prompts. Qwen3.8-27B is the first single-GPU
  model that works (40-case sample only). GLM-5.3-Flash was measured on 40 cases.
- **Weak point of the open models: checking their own proposals.** They apply the rules
  less strictly than gpt-6.1-sol (§5.3, §9.4), hence more wrong proposals in the first
  runs.
- **Findings for the national teams.** 17 French values one unit off the law; Irish
  `$bunct_Rate3` (191.9 held, 191.10 in the Act) and `$tscer_prsiB_rate`; Dutch maximum
  premium wage, and four amounts typed with a space. None checked by a person yet.
- **Cost and speed.** A country run costs a few dollars to about 22 dollars at list
  price. Where the tokens go (§11.1) and the two savings: lenient reading of answers,
  about a quarter of MiniMax's proposal tokens on a host that passes answers on, and
  skipping the critic after a mechanical refusal, about 2 %.
- **Limits to state.** Provider errors and rate limits on OpenRouter (the MiniMax Dutch
  run did not finish); providers not pinned; speed on JRC hardware not measured; the
  Dutch rows are on a newer prompt than the four-country total.
- Figures: `jrc_summary_simple.svg`, `jrc_summary_by_country.svg`,
  `nomos-evaluation-overview.svg`.
- `TODO` the final runs: panel of 250 on frozen code and corpus, prompt 0.20.0, with the
  models JRC chooses. They replace the figures above (roadmap §2). The roadmap quotes
  163 of 250 (65 %) for a 25 Nov panel run that the benchmark document does not
  describe: check which run it is before citing it.
- `TODO` results by retrieval strategy and human-review metrics, both in the contract
  outline. The first has partial figures (roadmap §4); the second has none.

## 12. Perspectives of future improvement

The items, their measurements and their state are in [roadmap.md](roadmap.md) §4 (next
quarter) and §5 (long term); write this chapter from there, grouped as below. Only what
the roadmap does not say is noted here.

- **Accuracy:** refusing by code a quote from an old amending provision (the search for
  later amendments is built and goes in §7; the check still relies on the critique model,
  and the open models apply it less strictly); parent-act links for the other countries;
  real section dates for the Irish principal Acts; derived values assembled from several
  acts (Dutch tax credits, health-care allowance).
- **Search:** rare-word weighting, ranking down text that has run out, the embedding
  model, reuse of articles already found. The halved keyword weight is built: report it
  in §6 with its measurement, not here.
- **Finding missing acts:** each portal's own search API in place of web search.
- **Cost:** one request per article, fewer refusals on the first proposal, the tiered
  first call, a live measurement of the lenient reading. The two savings already made
  are results, in §11.
- **Evaluation:** panel runs of the models JRC now serves (GLM-5.3-Flash,
  Qwen3.8-27B-FP8); repeat runs to measure noise; later years' values kept out of the
  parameter descriptions; the time an analyst spends checking a proposal.
- **Coverage:** Estonia, Finland and Italy from corpus to runs, Slovenia, then the order
  of the EU sources survey; effort per new country.
- **Other JRC models** (EDGE-M3, DIRECT).
- **Operations:** a scheduler for the nightly jobs, the open points of the security
  audit, a production model served at JRC.
- If the RAG tool is to serve more users or other document kinds, say what would have to
  be redesigned (links to §3).

## 13. Conclusion

- What was delivered against the six activities.
- The answer to the main question, in the two headline numbers, with the final figures.
- What the pilot showed:
  - the quote check removes invented sources;
  - the corpus limits the score more than the model does;
  - open-weight models are close to GPT on this task;
  - some parameters are not in any act, and that is a structural limit.
- What it is not: not an automatic update, not a general document RAG, not a complete
  law database.
- What JRC has to decide next: production model, hosting, which countries, who maintains
  the corpus.

## Annexes (to list)

- Parameter schema.
- KPI tables per country and per model, with run ids.
- Per-country adapter notes.
- ADR list.
- Glossary ([vocabulary.md](vocabulary.md), [CONTEXT.md](../CONTEXT.md)).
