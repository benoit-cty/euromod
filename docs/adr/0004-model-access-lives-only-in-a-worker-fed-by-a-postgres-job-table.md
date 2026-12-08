---
status: accepted
date: 2026-09-22
---

# Model access lives only in a worker fed by a Postgres job table

Until now every model call happened on the analyst's workstation. The Tauri UI holds no key
and loads no model, but it spawns `uv run` children (workflow runs, ingestion, embedding
builds, translation, a long-lived BGE-M3 query encoder) that inherit its environment, load
`.env`, and therefore need every provider key and a 2.5 GB model on each machine. Nightly
batches had no machine to run on, and JRC's internal GPUs were unreachable from a laptop.

We decided that **a fourth subproject, Nomergon (the worker), is the only process that holds
model credentials or loads a model**. It runs on a server (a Docker container with NVIDIA GPU
access, the same image for JRC and for local dev). **The UI never executes anything**: it
inserts a row into `ops.jobs` and polls `ops.jobs` / `ops.job_events`; the worker claims rows
with `FOR UPDATE SKIP LOCKED`, runs each job as a subprocess of the existing CLIs, and streams
their progress into `ops.job_events`. **The workstation holds exactly one credential, its
per-analyst Postgres login**, and the roles are least-privilege: `nomos_reviewer` may read,
append decisions, submit jobs and cancel its own; only `nomos_worker` writes the corpus, the
parameter store and the queue. **There is no HTTP API.** All runtime state that used to be a
file on the machine that ran the job (review queue items, decisions log, eval run manifests,
materialized parameter files, built golden cases and their sources) becomes rows; the only
file the workstation ever writes is the EUROMOD export, one file per country.

## Considered options

- **Model endpoints only** (TEI for BGE-M3, vLLM behind an OpenAI-compatible API), the
  pipeline still running on the workstation. Rejected as the first step: the workstation
  still needs a token per endpoint, nightly batches still need a host, and every analyst
  machine still needs the Python pipeline. Endpoints remain a later backend *of the worker*:
  the `EmbeddingBackend` protocol already admits an HTTP implementation, and an
  OpenAI-compatible LLM is the `jrc/` prefix.
- **An HTTP job API** (FastAPI or axum) in front of the worker. Rejected: it is a second
  network surface for JRC IT to approve when direct Postgres access from workstations is
  already the one thing they must allow; a job row is the API. The trade-off is that a reader
  looking for "the API" finds a table. Think of it as an asynchronous bus, as one would use
  Redis, except the bus is the database that already holds everything else and survives
  restarts (today's run state is an in-memory map that dies with the app).
- **A shared filesystem** between worker and workstations so the file-based review queue
  survives unchanged. Rejected: a network share is a second thing to approve and a locking
  hazard, and the queue as rows makes "a decision the DB refuses fails outright" one
  transaction instead of a three-step protocol.
- **`LISTEN/NOTIFY` for live progress.** Deferred: the UI's Postgres crate is synchronous, and
  polling by last-seen event id is one mechanism that survives a dropped connection. The
  `encode` job (a query vector for the UI's search) runs in a priority lane with the model
  kept warm, and a 100 ms poll is within budget.

## Consequences

- One worker, one job at a time (plus the in-process `encode` lane): embedding, translation
  and scouted workflow runs share one GPU, and two at once already OOM an 11 GB card.
  Analysts sometimes wait behind a translation batch; the job list says why.
  *Amended 10 Nov 2026:* the worker now runs `WORKER_CONCURRENCY` slots in parallel; only
  `embed`, `translate` and `translate-params` stay one of each at a time, and the GPU is
  serialised where it is used — an advisory lock held by every `embeddings build`, the
  scout's included.
- No automatic requeue. A job whose worker died is marked failed at the next start; a human
  resubmits. Embedding and translation are resumable by construction (they select what is
  missing at startup), so nothing is lost.
- Nightly batches are jobs like any other, submitted by hand for now; scheduling is a later,
  separate decision.
- Subprocess per job resets the module-level latches (Tavily quota, "vector leg disabled")
  that would otherwise stick for the life of a long-lived process.
- The model list an analyst can pick from is published by the worker, not typed: free-text
  model strings are how the Azure deployment mix-up went unnoticed for a month (see
  `llm.py`). `jrc/<served name>` is its own prefix for the same reason, even though the
  endpoint is OpenAI-compatible.
- The golden-set drafter is rewritten on `llm.run_agent`, losing the Anthropic-only
  server-side fallback, so that "all LLM calls in one place" means one code path, not one
  machine. The MCP server submits `encode` jobs and so needs a login, not a read-only one.
- Per-analyst logins make `submitted_by` and each decision's reviewer come from
  `current_user`, replacing the `REVIEWER`/`USER` env-var guess.
- *Amended 26 Nov 2026:* the model list is no longer set in the worker's `.env` alone. The
  apps' **LLM settings** dialog (ribbon, Connection group) writes `ops.llm_settings` through
  `ops.set_llm_settings` — the roles' models, `WORKER_MODELS`, and an OpenAI-compatible
  endpoint's `<NAME>_LLM_BASE_URL` / `_RESPONSES_MODELS` / `_MAX_RETRIES`, audited in
  `ops.llm_setting_changes` — and the worker lays them over its `.env` for every new job.
  Any analyst may change them. The workstation still holds no key: the function refuses
  every other setting, and the worker keeps the `.env`'s address for an endpoint whose key
  the `.env` holds, so a login cannot redirect a key to another server.
- *Amended 8 Dec 2026:* the MCP server gains one write besides the `encode` job. An analyst's
  own assistant can submit the value it found as a **pending proposal** in the review queue
  (`params.submit_external_finding`, `nomoscope_workflow/external.py`): the quote is verified
  in the cited chunk by the pipeline's own check, the item is marked as an external
  assistant's, and a human still accepts or rejects it in the UI. Over HTTP the server holds
  no credential: each request carries the analyst's own Postgres login and the session is
  opened with it, so rights and `session_user` are the analyst's, as in the UI. The server
  still loads no model and holds no key. See `mcp-server/ARCHITECTURE.md`.
  The same day it gained the UI's *Add sources* as well (`check_source`, `add_source`,
  `ingest_status`): these write nothing themselves, they submit `route`, `ingest` and `embed`
  jobs, and a document that is not an official portal's act is always filed as guidance.
- *Amended 8 Dec 2026, on "There is no HTTP API":* the rejected option was an HTTP job API in
  front of the worker, a second way to reach the worker and a place for a service credential.
  The MCP server over HTTP is neither: it executes nothing, holds no credential, and is one
  more client of the same tables, limited by the caller's own role. It is still a network
  surface that carries Postgres passwords, so it needs TLS off localhost, and it is optional:
  the applications do not use it.
- *Corrections recorded elsewhere:* the reviewer is stamped from `session_user`, not
  `current_user` (ADR 0005: inside a `SECURITY DEFINER` function `current_user` is the
  owner). A reviewer may now also edit a parameter's metadata (ADR 0005), submit an external
  finding and change the LLM settings (the two amendments above); the list of grants is
  `Nomergon-worker/db/roles.sql`. Podman is the default engine; Docker stays supported.
