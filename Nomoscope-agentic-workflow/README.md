# Agentic Workflow + Validation UI (Activity 3) — working prototype

Implements the architecture of [03_activity3_agentic-workflow.md](../docs/03_activity3_agentic-workflow.md):
a **structured pipeline with LLM steps, not a free-roaming agent**, plus a
desktop validation UI. Human validation is the product, not a fallback.

```
Nomoscope-agentic-workflow/
├── pipeline/    Python (uv): frame → retrieve → propose → critique → diff → enqueue
├── ui/          Tauri 2 (Rust) + Svelte 5 validation UI
├── rag-ui/      Tauri 2 + Svelte 5 chat with the corpus (see rag-ui/README.md)
├── shared/      front-end shared by the two apps (styles, shell, labels, jobs)
├── CLAUDE.md    the rules of the pipeline, one per bullet, with the symbol that implements each
└── data/        golden-set seed fixtures only (data/parameters/eval, read by
                 `nomokrisis-eval import-golden`)
```

Nothing runtime is a file: the review queue is `params.review_queue`, the
decisions are `params.review_decisions`, and runs are jobs the worker executes
(ADR 0004). The only file the UI writes is the EUROMOD export. Configuration is
the repo-root `.env` (template [../.env.example](../.env.example)).

## Quick start

```bash
make up-gpu                # repo root: Postgres + pgAdmin + Phoenix + the worker (make up-cpu without a GPU)

cd Nomoscope-agentic-workflow/pipeline
uv sync --all-packages     # the workspace (repo-root uv.lock), one .venv for every package
uv run nomoscope-workflow run-targets group:FR:tinkt_fr:tin_schedule 'euromod://FR/tin_fr/def_const/$tinrt_cdhr' --year 2025 --model mock/extractor
                                                        # mock model: no API key needed; one run = one system year;
                                                        # from the UI the same run is a `workflow` job the worker executes
uv run nomoscope-workflow run-country ES --year 2025 --model mock/extractor   # every parameter of Spain
uv run nomoscope-workflow queue

make ui                    # repo root: the validation UI (upgrades the database first)
# or, by hand:
cd Nomoscope-agentic-workflow/ui && npm install && npm run tauri dev   # WSL: prefix LIBGL_ALWAYS_SOFTWARE=1
```

Without `--model`, a run uses `WORKFLOW_MODEL` from `.env`, which is usually a billed model.

Traces: http://localhost:6006 → project `nomoscope-agentic-workflow`.

Parameters always come from the parameter store (`params.*`): ingest first
(`ingest-params` + `curate-params`, see below), then `run-targets` or
`run-country`. Both skip parameters EUROMOD holds as n/a in that year unless
`--include-na` is given.

Real LLM: `--force --model anthropic/claude-sonnet-5-5` on either command, or
any other provider-prefixed string (`azure_openai/…`, `openai/…`,
`openrouter/…`, `together/…`, `jrc/…`, or an endpoint declared in `.env` with
`<NAME>_LLM_BASE_URL`). See the repo-root `.env.example`.

## 1. Workflow, step by step

One run = one `(country, parameter, system year)` — mirroring EUROMOD’s
one-software-version-per-year model (`--year 2025`). Before running, the CLI prints a **corpus
readiness banner**: which finance-act vintages (for Y and for Y+1) are in the
corpus and how many of their chunks are embedded, so “N income-year parameters
will be provisional” is said once, up front. Steps are plain functions driven
by an explicit control flow; each is a span in the trace (`frame`, `retrieve`,
`propose`, `first_pass`, `widen`, `critique`, `scout`, `locate`, `diff`,
`enqueue`, and `national_team_source` or `derived` for a short-circuited run)
([pipeline/src/nomoscope_workflow/pipeline.py](pipeline/src/nomoscope_workflow/pipeline.py)):

| Step | Kind | Input → output | Failure mode & handling |
|---|---|---|---|
| **derived check** | code | current value / raw EUROMOD string scanned for `$parameter` references (`$PSS * 4`) | referenced → routing `derived`, no retrieval/LLM spent: legislation never states formula values, only their anchor parameter |
| **frame** | code | Activity 1 record → search query + known citations | no labels → falls back to model_target |
| **retrieve** | SQL | citation fast path (pg_trgm, similarity > 0.55) then hybrid FTS ∥ vector merged by RRF k=60 (vector top-3 guaranteed into the result: ts_rank_cd has no IDF, so common fiscal terms would otherwise crowd out the semantically-best chunk), all pre-filtered by `validity @> as_of`, jurisdiction, lang, and reduced to **one version per article** (`DISTINCT ON (instrument, citation)` keeping the latest `lower(validity)`: the same article can exist twice — a new consolidation per amendment, and a different structural path when fetched standalone — leaving two open-ended `in_force` versions where the superseded text can outrank its replacement). FTS ORs the query terms; the query vector (BGE-M3, `WORKFLOW_EMBEDDING_MODEL_ID=1`) comes from the worker's `encode` job (`WORKFLOW_ENCODER=db`, `encode_client`), or from a local encoder subprocess when a developer runs without the worker; FTS-only fallback when unavailable. Retrieval then adds the legs described in [CLAUDE.md](CLAUDE.md): later-in-year versions, cross-referenced and implementing articles, delegated instruments, amending texts and texts stating the held figure | no hits → skip straight to diff, routing `not_found` |
| **propose** | **LLM** | record + retrieved chunks → `ProposalDraft` (structured output: value, valid_from, legal_status, chunk_id, verbatim extract, quote + translation, confidence) | model can return `found=false`; never guesses |
| **first_pass / widen** | code | only with `WORKFLOW_FIRST_PASS_K` > 0 (an experiment, off by default): the first proposal reads the k best-ranked hits plus every hit retrieval added on purpose; anything short of an accepted proposal puts all hits back | off at 0: the step does not run |
| **critique** | code + **LLM** | mechanical checks: extract is a verbatim quote of the cited chunk (offsets computed against `unit_texts.content`), dates consistent, units/brackets sane, schema-valid — then an LLM pass for semantic issues | verdict `fail` → another proposal while attempts remain (`MAX_PROPOSAL_ATTEMPTS = 2`, plus one for a failure that is only a misquote, a later amendment put in view, or a proposal the mechanical checks refused before the critic was asked), then goes to the human with the failed critique attached. A `provisional` result is never retried |
| **scout** (gap-fill) | **LLM** + web + ingest | when the corpus is missing the establishing text (`WORKFLOW_SCOUT=llm\|searxng\|tavily`, see *Gap-fill* below): the LLM names the official act, **steered by what the proposal said it lacked** (`ProposalDraft.missing_sources`) and told which citations we already hold; the web search (the self-hosted SearXNG or Tavily) covers official domains only and instrument ids are harvested from result URLs (per-country rules in `scout_sources.COUNTRY_SOURCES` — FR: legifrance.gouv.fr / `JORFTEXT…`, LT: e-seimas.lrs.lt / `TAR.…`), LLM-ranked against the result titles, then **archive-first ingested** via `nomotheca_ingest` (+ incremental BGE-M3 embedding). The **locate** step then looks the named sources up in the corpus (`locate.locate_named_units`), whether or not anything was ingested, and retrieval and the proposal run again. Repeats up to `WORKFLOW_SCOUT_MAX_ROUNDS` times | web text is never evidence — only discovery; quotes still verify against the DB. Every round's needs, queries and ingested ids are recorded on the review item. A country absent from `COUNTRY_SOURCES` cannot gap-fill at all |
| **diff** | code | proposal vs current value → routing `unchanged \| changed \| new \| not_found \| provisional \| national_team_source \| derived`. On `unchanged` the proposal keeps the validity window already in force: the citation re-confirms the value, it does not restart it, so no new `valid_from` is proposed. `provisional` (income-year params whose enacting act is missing) keeps the found value visible but no `proposed_record` — nothing acceptable to export | national-team-sourced values are never overwritten by the pipeline |
| **enqueue** | code | full `ReviewItem` (side-by-side values, critique, retrieval trace incl. source texts, merged candidate record with `lineage`) → one `params.review_queue` row keyed `<country>_<target>_<system year>` | re-runs of the same system year overwrite that item; an already-reviewed one is never clobbered (unless `--force`) |

The anti-hallucination rule from the activity doc is mechanical, not prompt-only:
`supporting_extract` must be found character-for-character (whitespace-insensitive)
inside the cited chunk, or `citation_verified=false` and the critique fails.

### Income-year parameters (`temporal_basis: income_year`)

`temporal_basis` has three values: `in_force` (the default), `income_year` and
`start_of_year`. The flag is **curated: the EUROMOD export does not carry it**,
and the export is read-only. The source of truth is
[`pipeline/curation/<CC>.curation.yaml`](pipeline/curation/FR.curation.yaml),
applied onto `params.parameters.temporal_basis` after ingest:

```bash
uv run nomoscope-workflow ingest-params ../../extracted_parameters/enriched/FR.enriched.json
uv run nomoscope-workflow curate-params curation/FR.curation.yaml   # idempotent
```

The ingest upsert never touches the column, so the flag survives a re-ingest of
a new export; the overlay makes it survive a database reset and records *why*
each parameter is tagged.

**`income_year`** (the FR income-tax family: barème, top rate, CDHR…). The
income year is the law's label, **not** the year of the incomes EUROMOD taxes.
System year 2025 holds the schedule enacted by the finance act for 2025 and
applies it to 2025 incomes; French law labels that schedule «impôt 2025 sur les
revenus 2024», so the text to find is the one for income year 2024. That mapping
is decided once, in `schema.income_year_for` (`INCOME_YEAR_OFFSET = -1`), and
everything below derives from it instead of re-deriving `as_of.year ± 1`:

- **retrieve/scout** use a shifted date: versions in force on 1 July of the
  year *following* the income year (mid-2025 for income year 2024, when
  LF 2025 is consolidated), so the retroactive act is the one selected;
- **propose** back-dates `valid_from` to 1 January of the income year (the
  OpenFisca convention); publication after the income year is expected, not an
  inconsistency;
- **critique** replaces the in-force date check with two mechanical ones:
  `valid_from` must fall inside the income year, and the cited version must have
  entered into force on or after 1 December of the income year (the budget-act
  window: LF 2025 slipped to February 2025 and still passes). Two exceptions
  pass an older version. The cited text **names the income year itself** («à
  compter de l'imposition des revenus de l'année 2025»). Or the cited text is a
  **consolidated code article in force on the retrieval date**, with a corpus
  snapshot at least that fresh (`temporal._consolidated_in_force`): that is the
  text the assessment applies, however old its version start, unless its
  application note names the *next* income year.
  Otherwise an older version means *likely the previous year's value, act not
  yet in the corpus*: the item routes to **`provisional`** (distinct from
  `not_found`), the scout gets a chance to ingest the missing act, no LLM retry
  is spent, and the UI blocks Accept with an explanation.

**`start_of_year`** is for parameters EUROMOD holds at their 1 January value
(`schema.start_of_year_as_of`): retrieval, the critique's date check and the
prompt use 1 January of the system year, and no later-in-year version is added.

The one-year offset of EUROMOD *datasets* (FR_2024_b1 holds 2023 incomes) is an
input-data and uprating concern and plays no role in parameter dating.

### Gap-fill: ingesting more law when the corpus falls short

The corpus is never complete, and pre-ingesting everything is not an option —
so the agent fetches what it turns out to need, mid-run. This is the scout, and
it is a loop, not a single shot:

```
retrieve → propose → critique
     ↑                   │  still missing the establishing text?
     │                   ↓
     └─ locate ← ingest ← scout (LLM + official-domain web search)
```

**What starts a round** (`pipeline._needs_gap_fill`) — three situations, all
meaning *fetch more law and try again*:

- no proposal at all, or the analyst returned `found=false`;
- the item routed `provisional` (the act for this income year has not reached
  the corpus, so only last year's value was found);
- a proposal exists but the critique failed **for a source-availability
  reason** — the cited chunk was not among the hits, or nothing ties the cited
  article to the income year.

A proposal that survives the critique never starts a round, and neither does
one the critique rejected on its own merits: fetching more law cannot fix a
unit error, and spending an ingest on it would be waste.

**What the scout hunts.** Not the parameter label — *what the analyst just said
it was missing*. `ProposalDraft.missing_sources` is a structured list of the
documents needed, named in the law's own words ("l'arrêté fixant le plafond
annuel de la sécurité sociale pour 2025", "article L. 241-3 du code de la
sécurité sociale"); the prose `reasoning` is the fallback, and the critique's
own issues are the last resort. The scout is also given the citations already
in the database, so it does not spend its ingest budget re-fetching them. The
model routinely knows exactly which act it lacks — this is what makes that
knowledge actionable rather than prose in a trace.

**Why more than one round.** Values hide behind chains of cross-reference: the
code article names an implementing order, which names another. Each round is
driven by what the *previous* round's proposal still lacked, so the chain
resolves one hop at a time instead of stopping after the first. The loop ends
as soon as a proposal survives the critique, when a round ingests nothing new
(another round would ask the same question), or at the round cap.

**Budget.** `WORKFLOW_SCOUT_MAX_ROUNDS` (default 2) rounds, each ingesting at
most `WORKFLOW_SCOUT_MAX_INGEST` (default 2) instruments. Ids already tried in
this run — ingested or failed — are never retried in a later round. Each round
costs an ingest plus an incremental embedding pass, which is why the defaults
are low; raise them for a backfill, not for an interactive run.

**What does not change.** Web search and the LLM only ever *discover* which
official document to fetch. The text itself always enters through Nomotheca's
archive-first ingest (fetch → snapshot → parse → chunk), and the proposal's
`supporting_extract` is still verified character-for-character against the
database. Nothing the scout reads on the web can become evidence, and
`missing_sources` names documents, never values.

### Parameters no legislation states (`source_type: national_team`)

Not every EUROMOD parameter is legislation-derivable. Lithuanian childcare fees
(`xcc_lt`) are set by each municipal council, so no national act exists to cite.
Left unflagged, such a parameter costs a full run per year and lands as
`not_found` every time. The export leaves `source_type` empty, so this is
curated in the same overlay and applied by the same command
([`pipeline/curation/LT.curation.yaml`](pipeline/curation/LT.curation.yaml)):

```yaml
source_type:
  - type: national_team
    note: why this quantity has no legal source
    targets: [euromod://LT/xcc_lt/def_const/$xcc_amt1, …]
```

It applies to **every** value of the target. The run short-circuits before
retrieval and routes `national_team_source`: the value stays visible in the
queue and is never overwritten. Re-run `curate-params` after every
`ingest-params`.

### Units the export gets wrong (`unit`)

The FR export delivers every parameter named `*rate*` (146 of them, all holding
fractions) with unit `currency`; the IE and LT exports have the same defect (48
and 54 parameters). The unit is a hint on every LLM call: the proposal prompt
normalises "11 %" to 0.11 only for `"/1"`, and the critique range-checks only a
`"/1"`. The correction is a third overlay rule in the same file:

```yaml
unit:
  - unit: "/1"
    note: why the export's unit is wrong, and how membership was decided
    targets: [euromod://FR/tinkt_fr/def_const/$tin_rate3, …]
```

Membership is decided by value, never by name alone: every value of every year
must be a fraction in [0,1], a `N%` literal, a fraction literal or a
`$`-formula. The unit must be one of `paramdb.KNOWN_UNITS` (`/1`, `/100`,
`currency`, `currency/{hour,day,week,month,year}`, `ratio`); anything else is
rejected as a typo. Why `/100`, `currency/hour` and `ratio` exist is in
[CLAUDE.md](CLAUDE.md). Runs read the unit from the store, so a re-run picks a
curation up; rebuild the golden set after curating
(`nomokrisis-eval build-*-dataset`). The defect is reported to the economists:
the overlay is a bridge until a corrected export lands.

## 2. Orchestrator: plain Python + PydanticAI (thin)

- The step sequence (retry loop, not-found short-circuit) is explicit Python
  control flow, with no orchestration framework. LLM steps are **PydanticAI**
  agents with structured output straight into the Pydantic schemas. Every step
  is an ordinary function, so swapping the orchestration style is cheap.
- **Multi-provider by config string** (`WORKFLOW_MODEL=<provider>/<model>`):
  anthropic, openai, azure_openai, openrouter, together, `jrc/` (JRC's own
  gateway) and any OpenAI-compatible endpoint declared in `.env`
  (`<NAME>_LLM_BASE_URL`), plus `mock/` for key-less demos and deterministic
  tests. Endpoint flexibility is the hard requirement from Activity 5; nothing
  in the pipeline knows the provider (the provider code is the workspace
  package `nomos-llm`).
- **MCP**: the repo has its own MCP server ([../mcp-server/](../mcp-server/README.md))
  for an analyst's assistant: search, the parameter list, the hand-off prompt,
  and a finding submitted as a pending proposal. It reuses this pipeline's
  quote check and routing (`nomoscope_workflow/external.py`).

## 3. Data contracts

- **In**: Activity 1 parameter records ([../Param_Schema/](../Param_Schema/)),
  pydantic-validated ([schema.py](pipeline/src/nomoscope_workflow/schema.py)).
- **Retrieval**: the legislation DB ([../Nomotheca-RAG/db/schema.sql](../Nomotheca-RAG/db/schema.sql));
  citations carry `jrc_database_id` = `chunks.id`, offsets refer to
  `unit_texts.content`. The vector leg encodes queries with BGE-M3
  (`WORKFLOW_EMBEDDING_MODEL_ID=1`) through the worker's `encode` job.
- **Out**: the same Activity 1 JSON with the new dated value appended, the
  previous open-ended value closed, and `lineage` machine-filled
  (run_id, prompt_version, agent_version, model, confidence, retrieval_trace,
  review fields). Export-first: nothing writes into EUROMOD files.

## 4. Validation UI (ui/)

Tauri 2 + Svelte 5. **The app executes nothing and holds one credential, the
analyst's own Postgres login** (ADR 0004): it reads and writes rows, and every
piece of work (a run, an ingest, an embedding build, an evaluation) is a row in
`ops.jobs` that the worker executes. The Rust side talks to Postgres only; the
queue item stays loosely typed there so its schema can evolve pipeline-side.
The front-end shared with the chat app lives in `shared/`.

Six everyday pages, and four more behind the ribbon's "Show expert tools" switch:

- **Overview** — where things stand and what to do next.
- **Review** — the queue, filterable by country, routing, status and text.
  The detail panel shows current and proposed value side by side, the critique,
  the verbatim quote highlighted inside the retrieved legal text, the
  provenance (run, model, prompt version, confidence) and a link to the run's
  Phoenix trace. Each retrieved hit lists the language renderings the database
  holds; the highlight stays on the cited rendering, because a translation is
  a reading aid, not evidence. Runs of the same parameter for other years
  collapse into one row. «Copy a prompt for an AI assistant» builds a research
  prompt from the item (text only, no model call).
- **Decisions**, in the detail panel — the proposal is an editable form
  (validity dates, legal and source status, value, each reference with its
  chunk id and supporting extract). Accept / Reject / Escalate to national
  team, plus Revert edits; accepting a modified proposal is recorded as
  `edited`. Accept requires `valid_from`, `legal_status` and at least one
  reference with a `supporting_extract` (or a national-team source), and is
  blocked on a `provisional` item. **The database write is the decision:**
  `params.decide_review_item()` inserts the audit row in
  `params.review_decisions` (append-only) and updates the queue item in one
  transaction, with the reviewer taken from `session_user`. A decision the
  database refuses fails with its error and the item stays pending; there is no
  local copy.
- **Guidance on proposals** — when every citation of a proposal comes from a
  `guidance` instrument, the item carries a **guidance only** badge and each
  citation shows its class. Accept stays available: for a circular-governed
  scheme the circular is the operative text (ADR 0001).
- **Parameters** — every parameter of the `params` schema, with the value
  EUROMOD holds and the latest run. Select some and launch an update: it
  submits a `workflow` job, follows its events, then refreshes. A parameter's
  metadata (unit, source type, texts; never identity or values) is corrected
  through `params.edit_parameter()` (ADR 0005).
- **Legislation** — library status per country and point-in-time search over
  the legislation DB: full text, vectors or hybrid, with country, language and
  date filters. The query vector comes from an `encode` job.
- **Add sources** — add an act by its official id or URL, or contribute a
  document (URL or file; jurisdiction, language, title, kind, date in force).
  The form asks the ingester's `route` first: an official portal's act is
  handed to its adapter, a whole code is refused with a hint. The **kind** is
  stated in the country's own words and the **source-trust class follows from
  it**; nobody states a trust level, and `other` is guidance, never evidence
  (ADR 0001). The ingest is an `ingest` job followed by an `embed` job. Fields
  and the class table: [Nomotheca-RAG/ingest/README.md](../Nomotheca-RAG/ingest/README.md).
- **History** — `params.review_decisions`, newest first.
- **Golden set** (expert) — the human gate on drafted evaluation ground truth
  (`eval.golden_cases`). Accept sets `verified`; Reject records `reviewed_by`
  and leaves it false, so "a human said no" stays distinct from "nobody has
  looked". Only the verdict columns are written.
- **Evaluation** (expert) — scores by model and language, on the golden set, a
  country benchmark or the panel.
- **Impact** (expert) — estimated energy and carbon cost of the LLM calls.
- **Jobs** (expert) — everything the worker has run or is running, with its log.

The ribbon's **LLM settings** dialog (both apps) changes the models and the
endpoint addresses the worker uses, never a key (`ops.set_llm_settings`). The
**export** writes one `<CC>_changes_<date>.json` per country through a folder
picker (`params.euromod_change_set`, ADR 0005); it is the only file the app
writes. At startup the app compares the database with the schema files it was
built from and names what `make upgrade` would apply.

## 5. Observability — Arize Phoenix

Why Phoenix: [ADR 0008](../docs/adr/0008-phoenix-is-the-observability-backend.md).
Implementation ([tracing.py](pipeline/src/nomoscope_workflow/tracing.py)):

- One **trace per run** with one span per step (the names are listed in §1);
  retrieval spans carry the candidate chunks and scores, the root span carries
  run_id / model / prompt_version, the KPI slicing axes for Activities 4–5.
- PydanticAI agent runs are instrumented natively (`Agent.instrument_all()`)
  and mapped to OpenInference spans by
  `openinference-instrumentation-pydantic-ai`; pipeline steps use plain OTel
  spans, so **mock runs trace identically to LLM runs**.
- Exit strategy: everything is OTLP; pointing `PHOENIX_COLLECTOR_ENDPOINT`
  elsewhere re-homes the traces without re-instrumentation. Phoenix down ≠
  pipeline down (tracing degrades to no-op with a console note).
- **Environmental impact** ([impact.py](pipeline/src/nomoscope_workflow/impact.py)):
  `uv run nomoscope-workflow impact` estimates energy/CO₂eq of all traced LLM
  calls with [EcoLogits](https://ecologits.ai) over the Phoenix span token
  counts, offline and after the fact; the UI's **Impact** page shows the same
  report through an `impact` job, and evaluation runs store per-case
  energy/CO₂eq next to the KPIs. Models missing from the EcoLogits registry
  are listed as not-estimated, never silently dropped. Knobs:
  `PHOENIX_DATABASE_URL`, `ECOLOGITS_ELECTRICITY_MIX_ZONE` (default `EEE`).

## 6. Security & guardrails

- Schema enforcement at every LLM boundary (structured output into pydantic).
- Verbatim-quote rule checked mechanically against the corpus.
- The gap-fill scout never uses web text as evidence: search results only
  nominate official instrument ids, the text enters through Nomotheca's
  archive-first ingest, and quotes verify against the database as always.
- No write-back without human acceptance; export-first even then.
- Reviewed queue items are immutable to re-runs; the decision log is
  append-only; national-team values route around the pipeline entirely.

## 7. Testing

```bash
cd Nomoscope-agentic-workflow/pipeline && uv run --with pytest pytest   # mock extraction, diff, queue
cd Nomoscope-agentic-workflow/ui/src-tauri && cargo test                # decision/export round-trip
cd Nomoscope-agentic-workflow/ui && npm test                            # node --test, incl. ../shared/lib/*.test.js
cd Nomoscope-agentic-workflow/rag-ui && npm test                        # chat markdown, messages, extract location
```
