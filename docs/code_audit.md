# Code audit — Nómos monorepo

Date: 15 November 2026, on the working tree of `main` at `1880a77` (plus uncommitted changes to the Makefile, compose file, worker Dockerfile and READMEs).

## Fix status (16–17 November 2026)

Every defect below carries its outcome (**Fixed**, **Partly fixed** or **Kept**, with the reason). In short:

- **All 18 defects (D1–D18) are fixed**, each with a test; two more found while fixing are in section 4 (N1 fixed; N2 fixed in the parser since, the rows already loaded not re-checked).
- **Search, quotes, values, job types** each have one implementation: `search_chunks()` in SQL, `quotes.py`, `values.py`, `JobSpec`. Tests keep the copies that must stay separate (encode priority, vocabularies, country tables) in step.
- **Structure**: the pipeline steps are module-level and tested directly. These were split up: `pipeline.py`, `retrieval.py`, `scout.py`, `critique`, the eval CLI and `score_item`, the ingest CLI, contributed, embeddings and the ES parser, and the UI's `db.rs` and large components.
- **Repository**: one uv workspace and lockfile, plus `nomos-llm` for provider access. Also new: `make test` / `make lint` / `make migrate`, a CI workflow, migration tracking and a reference/demo seed split. The Triangulator is kept on branch `archive/triangulator`.
- **Deliberately not done**:
  - Per-country adapters for the workflow's French idiom: it is grouped in `idiom.py` instead.
  - Importing ingest in-process from the scout: the subprocess boundary is kept for GPU, lock and cancel isolation.
  - Renaming the five database env vars.
  - A type checker.
  - Splitting `ParamsTab.svelte` and the two `draft_case` functions.
- **Run locally**: `make test` is green (Python suites, both apps' JS and Rust tests). The worker image was rebuilt from the final tree and runs mock workflow jobs. The Tauri apps and their new CSP were built and tested but not launched at the time.

## Scope and method

The audit looks for four things: missing factorization, files and functions that are too large, weak or wrong design patterns, and dead code. It covers the five Python packages of the time (`nomos-llm`, the sixth workspace member, was created by the fixes), the SQL schemas, the two Tauri/Svelte apps and the repository layout. `08 - EUROMOD Triangulator` was inventoried, not audited.

How it was done:

- Every source module of the five packages and both apps was read. `ruff` (rules F, C901, PLR09xx) and `vulture` were used as leads only.
- Each dead-code claim was confirmed by a repo-wide grep excluding `.venv*`, `node_modules` and `target`.
- `cargo check --all-targets` was run on both Tauri crates (0 warnings). Three ingest findings were checked with read-only `SELECT`s on the dev database.
- No test suite, build or application was run. Findings marked *by reading* were not reproduced.

Paths are relative to the repository root. Line numbers are those of the working tree on the date above. Severity: **high** = causes wrong results or blocks change; **medium** = recurring maintenance cost; **low** = tidy-up.

Section 1 lists behaviour defects found along the way. They are outside the four categories asked for, but several were more urgent than any refactoring.

---

## Summary

The architecture described in `CLAUDE.md` holds where it matters: the verbatim-quote rule ends in one function on every path, evidence SQL filters on the trust class, the UI spawns nothing and writes only through the sanctioned functions, and no SQL is built from user input. The code is mostly free of commented-out blocks and TODO debris.

The problems are concentrated in six places:

1. **Hybrid search exists in four diverged copies** (pipeline, eval, UI, MCP server). The MCP copy returns Country Report chunks as citable, and the UI and MCP copies use the HNSW query shape `CLAUDE.md` forbids.
2. **The pipeline's steps are closures inside one 619-line function.** `critique`, 283 lines, enforces the anti-hallucination rule and has no direct test.
3. **The quote-verification sequence is written three times** (main citation, derivation operands, chat), and the chat copy is weaker.
4. **Country adapters repeat each other.** Four fetchers carry the same retry loop, three adapters the same `expand()`, and the TUI re-implements the ingest pipeline.
5. **Shared front-end code is copied between the two apps** while the Rust is shared through `#[path]`. Inside the review UI, "run a job and show its progress" is built three times.
6. **The repository carries a lot of dead weight**: a non-importable MCP package, 234 files of retired file-era data, and the Triangulator at 73 % of tracked files.

Largest files and functions:

| File | Lines | Largest function |
|---|---|---|
| `Nomoscope-agentic-workflow/pipeline/src/nomoscope_workflow/pipeline.py` | 1 756 | `build_workflow` 619, of which `critique` 283 |
| `…/nomoscope_workflow/retrieval.py` | 1 491 | `locate_named_units` 117 |
| `Nomokrisis-evaluation_pipeline/src/nomokrisis_eval/cli.py` | 1 182 | `report` 93 |
| `…/nomoscope_workflow/paramdb.py` | 1 150 | `load_group_record` 113 |
| `Nomoscope-agentic-workflow/ui/src-tauri/src/db.rs` | 1 066 | `stats` 220 |
| `Nomotheca-RAG/ingest/src/nomotheca_ingest/cli.py` | 944 | `build_chunk_embeddings` 157, 19 parameters |
| `…/nomoscope_workflow/scout.py` | 940 | `run` 132 |
| `…/nomotheca_ingest/core/contributed.py` | 804 | `ingest_document` 151 |
| `…/ui/src/lib/components/DetailPanel.svelte` | 780 | — |
| `…/ui/src/lib/components/IngestTab.svelte` | 714 | — |

---

## 1. Defects found along the way

These are behaviour problems, listed first because they outrank the refactoring.

| # | Severity | Defect | Where | Status |
|---|---|---|---|---|
| D1 | high | A failed ingest leaves no trace. The `failed` status is written inside the transaction that psycopg rolls back when the exception is re-raised, so the run row and every snapshot of that run disappear. The dev database holds 3 965 `succeeded` runs and not one `failed`. Archive-first does not hold on failure. | `nomotheca_ingest/core/pipeline.py:85-104`, `core/country_reports.py:127-165`, `core/contributed.py:636-729` | **Fixed** — `core/db.fetch_run()` keeps the run row and snapshots on an autocommit connection and loads on its own; used by the pipeline, Country Reports, contributed documents and the TUI. Test: `tests/test_fetch_run.py` |
| D2 | high | The MCP search has no `source_trust_class <> 'context'` filter and does not return the class. Country Report chunks come back as "citable fiscal legislation". | `mcp-server/src/nomotheca_mcp/search.py:38-57, 202-224` | **Fixed** — the MCP search calls `search_chunks()`, which excludes `context`; `source_trust_class` is returned. Live test `test_country_reports_are_never_returned` |
| D3 | high | `readiness.py` still uses the pre-offset income-year model: it checks the finance act for Y+1 for system year Y. The banner announces "N income-year parameters will be provisional" when LF 2026 is missing for a 2025 run, which is false. | `nomoscope_workflow/readiness.py:3-7, 81` against `schema.py:57-72` | **Fixed** — `readiness.vintages_for` derives the income-year vintage from `schema.income_year_for`; for 2025 it probes LF 2025 only, for both families. Test: `tests/test_readiness.py` |
| D4 | high | With `-j 4` on the host, eval threads share one query-encoder subprocess pipe with no lock. Two cases can read each other's query vector. Inside the worker (`WORKFLOW_ENCODER=db`) the path is not taken. | `nomoscope_workflow/query_encoder.py:139-148`, `nomokrisis_eval/runner.py:293` | **Fixed** — each subprocess (encoder and reranker) has a lock held for its request/response pair. Test: `test_threads_never_read_each_others_vector` |
| D5 | high | One encode failure (a 60 s timeout while the GPU is busy is enough) sets `_disabled` for the rest of the process. An eval run is one process with hundreds of cases, so the rest of the run is FTS-only and nothing in `eval.results` records it. | `query_encoder.py:160-174` | **Fixed** — only an encoder that cannot start disables the leg; any other failure pauses it `WORKFLOW_ENCODER_COOLDOWN` s (30) and the next query retries. FTS-only hits now carry `method="fts"`, and `CaseResult.vector_leg` / the summary's `fts_only` count record it per case |
| D6 | high | The worker image and the package test environments run different dependency versions. Tests run on pydantic-ai 2.14.1, openai 2.46, anthropic 0.116, transformers 4.57; the image runs 2.47.0, 3.17.0, 1.7.0 and 5.0.0. | the five `uv.lock` files | **Fixed** — one uv workspace (root `pyproject.toml`) and one root `uv.lock`, seeded from the worker's lock so the versions the image ran are kept; the image installs from it (`uv sync --package nomergon-worker`). Image rebuilt, worker recreated, mock workflow jobs run |
| D7 | medium/high | Accept can record a proposal the reviewer never saw. `save_decision` sends only `item_id`; the item is re-read and `params.decide_review_item` overwrites it with no check on `run_id`. A re-run between load and click is signed off unseen. | `ui/src-tauri/src/store.rs:224-226`, `pipeline/db/params_schema.sql:501-506` | **Fixed** — the UI sends the `run_id` on screen; `store::check_seen_run` refuses a re-run item, and `decide_review_item` locks the row (`FOR UPDATE`) and raises when the queued run is not the entry's. Tests: `a_rerun_since_opening_is_refused`, `decision_round_trip_smoke` |
| D8 | medium | Database errors reach the user as "db error". `postgres::Error`'s `Display` prints only the kind; `store.rs` has a `describe()` helper for this and no other module uses it. Two error-string matches (`db.rs:273`, `db.rs:790`) can therefore never fire. | `ui/src-tauri/src/db.rs`, `jobs.rs`, `golden.rs`, `rag-ui/…/conversations.rs` | **Fixed** — new `ui/src-tauri/src/pg.rs` (`connect` + `describe`, compiled into both apps) replaces the five `connect()` copies; every Postgres error goes through `describe`, so the two string matches fire |
| D9 | medium | The UI and MCP vector legs use `ORDER BY e.embedding <=> q LIMIT n` beside filters, the shape that walks HNSW and filters afterwards. Both hard-code `model_id = 1`. | `ui/src-tauri/src/db.rs:899-911`, `mcp-server/src/nomotheca_mcp/search.py:81-86` | **Fixed** — both call `search_chunks()` (vector leg ranked in a window function) with the default model from `embedding_models.is_default`, and send that `model_id` in the encode payload. `retrieval._ACT_NEAREST_SQL` hardened the same way |
| D10 | medium | Machine translations go stale. A version counts as translated when any target-language row exists, and nothing stores the source text's hash. After `reparse`, the English row and its chunks keep the old text. | `nomotheca_ingest/core/translate.py:179-200, 269-289` | **Fixed** — each machine translation stores `metadata.source_content_hash`; a differing source hash makes the version pending again, and the new translation replaces the row in place. `migrations/0006` stamped the 25 721 existing rows with their source's current hash (already-stale rows cannot be detected). Test: `tests/test_translate_staleness.py` |
| D11 | medium | Cancelling a job signals only the direct child. A grandchild started by the scout (an ingest or an embeddings build) keeps running, possibly on the GPU and holding the advisory lock, while the job reads `cancelled`. | `nomergon/runner.py:175-186, 285-296` | **Fixed** — the job runs in its own session; cancel/stop SIGTERMs then SIGKILLs the process group, and the group is swept when the job ends. Test: `test_cancel_also_stops_what_the_job_started` |
| D12 | medium | The worker's encode lane opens one connection and never reconnects. After a Postgres restart it logs a traceback every second while the heartbeat still reports a live worker. | `nomergon/encoder.py:77-93` | **Fixed** — the lane drops a broken connection and reconnects with back-off (1 s → 30 s); waits use the stop event. Test: `tests/test_encode_lane.py` |
| D13 | medium | `save_drafted_case` commits the new ground truth, then resets the verdict in a second statement. A crash between the two leaves a changed expectation with the old approval. | `nomokrisis_eval/golden_store.py:183-203` | **Fixed** — `save_drafted_case` locks the row and writes the case and the verdict reset in one transaction. Test: `test_a_failed_verdict_reset_leaves_the_old_ground_truth` |
| D14 | medium | An eval run passes `manifest.as_of` for every case and ignores each case's own `as_of`. Golden builders also anchor on 1 June while production `--year` runs anchor on 1 July. | `nomokrisis_eval/runner.py:248-250`, `cli.py:256, 288` | **Fixed** — each case runs and is scored (constants included) on its own `as_of`; `schema.system_year_anchor` (1 July) is the one anchor for `--year`, the benchmark and both golden builders. A verdict survives an anchor move inside the same system year when the expectation is unchanged |
| D15 | medium | The static system prompts still say `valid_from` is "1 January of the reference year (the income year)", while the parameter block demands 1 January of Y−1. | `nomoscope_workflow/prompts.py:52-53, 124-125` | **Fixed** — both system prompts now say 1 January of the income year the parameter block names (the year before the system year); `PROMPT_VERSION` 0.14.1. Test: `test_static_prompts_agree_with_the_income_year_offset` |
| D16 | medium | Partial HNSW indexes exist only for models 1 and 99. Models 2, 5, 6 and 8 hold 14 482 vectors each with no index; `ensure_embedding_model` inserts the row only. | `nomotheca_ingest/core/embeddings.py:511-535`, `Nomotheca-RAG/db/schema.sql:328` | **Fixed** — `ensure_embedding_model` creates `emb_hnsw_m<id>` with the row; `db/migrations/0005_hnsw_every_model.sql` backfilled 2, 5, 6, 8 (applied to the dev DB) |
| D17 | low | `JobsTab` parses Postgres timestamps with `Date.parse`, which `labels.js:65-74` says WebKit refuses. | `ui/src/lib/components/JobsTab.svelte:96-97` | **Fixed** — `duration()` uses `labels.parseTimestamp` |
| D18 | low | `DetailPanel` re-seeds its form on the `item` object identity, so the ribbon's Refresh discards unsaved corrections and the note. | `ui/src/lib/components/DetailPanel.svelte:133-141` | **Fixed** — the form re-seeds on a content key (item id, run, status, decision time), not on object identity, so Refresh keeps unsaved edits |

---

## 2. Findings by package

The per-finding tables of the original sections 2 to 9 (cross-package duplication, ingest, workflow, evaluation, worker, MCP server, desktop applications, repository dead weight) were removed from this document on 8 December 2026: nearly every finding was fixed on 16–17 November and the fixes are recorded in the commits and tests of those days. The full text is in the git history of this file (`git log -- docs/code_audit.md`).

What they led to, in one list:

- **One implementation each** for hybrid search (`search_chunks()` in SQL, called by the pipeline, the evaluation, the UI and the MCP server), quote checking (`quotes.py`), value parsing (`values.py`) and job types (`JOB_SPECS`, with tests against the SQL lists and the UI's `job_types.json`).
- **Ingest:** `fetch_run()`, one retrying fetch, one `BaseAdapter.expand`, the TUI calling the pipeline, the `cli/` and `core/contributed/` packages, `reparse` for every country through the stored `SourceRef`.
- **Workflow:** module-level steps with an injected proposer and critic, `framing.py`, `temporal.py`, `derivation.py`, `routing.py`, `corpus.py`, `locate.py`, `crossrefs.py`, `issues.py`, `idiom.py`, `scout_sources.py`, `web.py`.
- **Evaluation:** `commands/` modules, `golden_drafting`, `parameter_store`, `summary`, a scoring hash in the run's `eval_version`.
- **Worker:** typed payloads owning `to_argv()`, a typed `ingest` payload, process-group cancellation.
- **Desktop applications:** `pg.rs`, the `db/` modules, the shared front-end directory `Nomoscope-agentic-workflow/shared/`, a content security policy.
- **Repository:** one uv workspace and lockfile, `nomos-llm`, `make test` / `make lint` / `make migrate`, a CI workflow, migration tracking, the Triangulator on branch `archive/triangulator`.

Kept by decision: the file-era golden fixtures (`dataset/`, `golden_sources/`, `Nomoscope-agentic-workflow/data/parameters/`) stay tracked as the seed for a fresh database (`nomokrisis-eval import-golden`).

---

## 3. What was found sound

- **The verbatim rule.** Every path that accepts a quote ends in `retrieval.verify_extract` against the chunk finally named. Resolution and re-pointing never bypass it.
- **The derivation evaluator** is a strict AST whitelist with no `eval`.
- **Trust class and scope.** All evidence SQL in the workflow filters `source_trust_class <> 'context'` and takes a jurisdiction array. Country Reports are read only through `country_report_search`.
- **ADR 0004 in the apps.** No process spawn, no key read, no model load. The only file write is the export behind the folder picker. The only SQL writes are the sanctioned functions, the job insert, the cancel flag and the golden verdict columns.
- **SQL injection.** None found. The few formatted statements interpolate module constants; all values are bound.
- **The Azure deployment rule** holds: the environment variable is only a default for a bare prefix.
- **Scoring** matches the documented rules: 1e-9 tolerance, the law-versus-EUROMOD finding, period completion, any-of citations.
- **Well-factored modules**: ingest's `core/routing.py`, `core/ir.py`, `core/chunker.py`, the embedding and reranker registries, `es/regions.py`, `fr/kali.py`; the workflow's `config.py`, `queue_store.py`, `regions.py`; the UI's `store.rs` with its pure `compute_decision`.
- **No circular imports, no `sys.path` edits, no DDL in Python or Rust strings.**

---

## 4. Found while fixing (16 November 2026)

| # | Severity | Finding | Status |
|---|---|---|---|
| N1 | medium | `locate_named_units` picked acts by title similarity alone. Ley 18/1991 «del Impuesto sobre la Renta de las Personas Físicas», ingested since the test was written, scored 0.72 against a need naming «Ley 35/2006» (0.47), so LIRPF art. 66 was not located (`test_locate_live` red). | **Fixed** — an act number the need spells out (`retrieval.act_numbers`: «35/2006», «n° 2025-127») selects that act outright |
| N2 | medium | Repealed ES acts loaded through the BOE daily-gazette fallback carry `estatus_derogacion: N` and open-ended versions: Ley 18/1991 (140 versions) and Ley 40/1998 (133) are «in force» on every date, so retrieval can quote a repealed IRPF article as current law. | **Fixed in the parser** (status reviewed 8 Dec 2026): both ES parsers now read BOE's `fecha_derogacion` (`es/consolidated.py`, `es/diario.py`). Not verified: whether the rows already loaded for Ley 18/1991 and Ley 40/1998 were closed (it needs a re-ingest or `reparse`, and a check in the database) |


## 5. Not checked

- No test suite was run and test bodies were mostly skimmed. Claims about missing coverage rest on test names and imports.
- Defects marked *by reading* were not reproduced. No `EXPLAIN` was run for the HNSW findings.
- Not read in full: `openfisca.py`, `openfisca_match.py`, the function bodies of `params_schema.sql`, `handoff.js`, `highlight.js`, the worker and eval READMEs, `roles.sql`.
- The Triangulator's scripts and the provenance of its scraped HTML were not audited.
- Git history was not searched for large deleted blobs or secrets.
