# Nomergon — the worker

Nomergon is the Nómos worker: **the one process that holds model
credentials, loads models and talks to the internet** ([ADR 0004](../docs/adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md)).
The validation UI, the RAG chat, the MCP server and developer tooling never execute anything:
they insert a row into `ops.jobs` and poll `ops.jobs` / `ops.job_events`. The
worker claims rows (`FOR UPDATE SKIP LOCKED`), runs each job as a subprocess of
the existing CLIs (`nomotheca_ingest.cli`, `nomoscope_workflow.cli`,
`nomokrisis_eval.cli`, from its own interpreter, never `uv run`), streams their
stdout/stderr into `ops.job_events`, and answers `encode` jobs in-process with
BGE-M3 kept warm. There is no HTTP API: the job table is the bus.

`WORKER_CONCURRENCY` job slots (default 3), plus the encode lane. Jobs run in
parallel except `embed`, `translate` and `translate-params`, one of each at a
time (each walks a shared backlog, so two would do and bill the same work
twice). The GPU is guarded where it is used: every `embeddings build` (an
`embed` job, or the scout's cache-miss build inside a `workflow`/`eval` job)
takes a Postgres advisory lock and waits for the previous one, and the FR KALI
dump copy is synced under a file lock. No automatic requeue: a
job whose worker died is marked `failed` at the next start and a human
resubmits (embedding and translation resume by construction).

## Job types

| job_type | payload | runs |
|---|---|---|
| `workflow` | `{"targets": [...], "year": 2025, "model": null, "force": false}`, or `{"country": "FR", "year": 2025, "limit": null, "include_na": false, …}` for every parameter of a country | `nomoscope_workflow.cli run-targets …` / `run-country …` |
| `ingest` | `{"command": "instrument"\|"citation"\|"document"\|"route", …typed fields}`, see [The ingest payload](#the-ingest-payload) | `nomotheca_ingest.cli <command> … --database-url …` |
| `embed` | `{"model_id": 1, "batch_size": 16, "limit": null, "dry_run": false, "precision": "auto", "authentic_only": false}` (embeds only chunks with no vector for `model_id`; `uv run nomergon submit embed --wait`) | `nomotheca_ingest.cli embeddings build --backend torch …` |
| `translate` | `{"model": "…", "target_lang": "en", "limit": null, "jurisdictions": null, "concurrency": null, "request_timeout": 120, "dry_run": false}` | `nomotheca_ingest.cli translate run …` |
| `translate-params` | `{"country": "FR", "lang": "fr", "model": "…", "batch_size": 20, "limit": null, "force": false}` | `nomoscope_workflow.cli translate-params …` |
| `encode` | `{"query": "…", "model_id": 1}`, optionally with `"sentences": [...]` (clients send the corpus's default `model_id`) | in-process (priority 100) |
| `eval` | `{"as_of": "…", "model": "…", "countries": [], "languages": [], "include_drafts": false, "notes": null}` or `{"resume": "<run_id>"}` | `nomokrisis_eval.cli run` / `resume` |
| `draft-golden` | `{"source": "openfisca"\|"curated"\|"document", "country": "FR", …}` | `nomokrisis_eval.cli build-*-dataset` |
| `impact` | `{"project": "", "since": null, "until": null, "zone": ""}` | `nomoscope_workflow.cli impact --json` |
| `chat` | `{"messages": [{"role": "user", "content": "…"}], "conversation_id": "…", "country": "FR", "as_of": "2025-06-01", "model": null, "web": true}` | `nomoscope_workflow.cli chat <scratch>/chat.json` (priority 50; the RAG chat, `rag-ui`) |

The examples above show the usual fields. The binding definition is
[`job_types.json`](job_types.json): names, priorities, flags and each payload's
JSON Schema, generated for the desktop UI by `uv run nomergon job-types --write`
(kept current by a test). The Pydantic models and the argv are in
[`src/nomergon/jobs.py`](src/nomergon/jobs.py); its `JOB_SPECS` table is the one
list of job types (payload model, package, result source, default priority,
singleton), and a test keeps the SQL `CHECK` in `db/ops_schema.sql` equal to it.

Where a job's result comes from: `workflow`, `ingest`, `eval`, `draft-golden`,
`impact` and `chat` print one `@result {json}` line last, copied into
`ops.jobs.result`; `embed` and `translate` report through `@progress` lines;
`encode` writes its vectors as the result; `translate-params` has none.

A job with no `model` runs on the worker's default: `WORKFLOW_MODEL` when set,
else the first of `WORKER_MODELS`. The critique pass uses
`WORKFLOW_CRITIQUE_MODEL`, which falls back to the same default.

### The ingest payload

An `ingest` job runs one of four `nomotheca_ingest.cli` commands, and the
worker builds its argv from typed fields — a submitter (the reviewer role)
never reaches another command or flag, nor `--database-url`:

| command | fields (required in bold) | argv |
|---|---|---|
| `instrument` | **`jurisdiction`**, **`national_id`**, `source_code`, `max_items` | `instrument <jurisdiction> <national_id> [--source-code …] [--max-items …]` |
| `citation` | **`jurisdiction`**, **`citation`**, **`as_of`** (date), `source_code`, `max_items` | `citation <jurisdiction> <citation> <as_of> [--source-code …] [--max-items …]` |
| `document` | **`source`**, **`jurisdiction`**, **`lang`**, **`title`**, **`kind`**, **`valid_from`** (date), `implements` | `document <source> --jurisdiction … --lang … --title … --kind … --valid-from … [--implements …] --progress-json` |
| `route` | `source` (none: the kinds table only) | `route [<source>]`; its `@result` line is the job's result |

e.g. `{"command": "instrument", "jurisdiction": "fr", "national_id": "JORFTEXT000051168007", "max_items": 500}`.
A field the command does not take is refused, as is a positional value
starting with `-`. A `source` is an http(s) URL, or a file inside
`WORKER_DOCUMENT_DIR` (unset: URLs only) — the ingester reads any path it is
given into the shared corpus, and the worker's environment holds every key.

The desktop apps still send the older `{"command": …, "args": [...]}` form
(`DocumentForm.svelte`, `rag-ui/src/lib/chat.js`). It is accepted, but read
through an allow-list into the same fields, never passed through: per command
the positionals above in order, and only the flags in the argv column
(`--progress-json` is implied); anything else fails the job's validation.

Lifecycle: `queued → running → succeeded | failed | cancelled`. Lines the child
prints become `ops.job_events` rows (`stream` stdout|stderr|system|progress);
`@progress {json}` is also copied into `ops.jobs.progress`, `@result {json}`
into `ops.jobs.result`. Exit 0 → `succeeded`, otherwise `failed` with the last
20 stderr lines as `error`. A cancel is SIGTERM, 10 s, SIGKILL → `cancelled`.

## Running the worker

### In a container (the same image for JRC and the dev box)

From the repo root. Podman is the default engine ([docs/podman.md](../docs/podman.md));
Docker runs the same compose file ([docs/docker.md](../docs/docker.md)).

```bash
make up-gpu           # stack + worker on the NVIDIA GPU (CDI: container nomergon-worker-cdi)
make up-gpu-direct    # the same without the NVIDIA Container Toolkit (a VDI: nomergon-worker-direct)
make up-cpu           # stack + worker on the CPU (nomergon-worker-cpu)
make logs             # follow the worker's log
make status           # workers, published models, and whether the worker sees the current .env
make worker-restart   # recreate the worker alone
make worker-update    # after a code change: upgrade the database, rebuild the image, recreate the worker
```

The worker services sit behind compose profiles (`gpu-cdi`, `gpu-direct`, `gpu`
for Docker, `cpu`) because a GPU reservation fails on a box without the NVIDIA
runtime before the container starts, and the stack must still come up there.
The GPU services build `nomergon-worker` with the CUDA 12.6 torch wheels; the
`cpu` profile builds `nomergon-worker-cpu` (`WORKER_VARIANT=cpu`) with the
CPU-only wheel, which skips ~4 GB of nvidia-* libraries.

The container reads the repo-root `.env` (`env_file`) and also mounts it
read-only at `/app/.env`: **the worker re-reads it for every job**, so a new
key, model or endpoint needs no restart and stops no running job. Only the
`WORKER_*` settings (except `WORKER_MODELS`) and the database URLs shape the
worker process itself and need `make worker-restart`. Never recreate the worker
with a plain `up -d <service>`: without `--no-deps` the compose tool may restart
Postgres and kill every running job. `WORKER_DATABASE_URL`,
`PHOENIX_COLLECTOR_ENDPOINT` and `PHOENIX_DATABASE_URL` are set in the compose
file to the in-network names unless `.env` points them elsewhere.

BGE-M3 is downloaded from the Hugging Face hub on first run into the `hf-cache`
volume (`HF_HOME=/models`). The image is built from the repo root
(`build.context: .`) and installs the six workspace packages into one
environment from the root `uv.lock`; it needs outbound internet at run time
(legislation sources, LLM APIs, the hub).

### On the host (development)

```bash
cd Nomergon-worker
uv sync --all-packages --extra gpu   # torch cu126 wheels (~4 GB of nvidia-* libs), run on CPU too
uv sync --all-packages --extra cpu   # or: CPU-only torch, no nvidia-* libs
uv run nomergon init-db    # ops schema (idempotent; the worker does it at start too)
WORKER_MODELS=mock/extractor uv run nomergon serve
```

It reads the repo-root `.env`, like every package, and publishes `WORKFLOW_MODEL` first (the default) and then `WORKER_MODELS`. It re-reads the file for every job.
The local `Nomotheca-RAG/ingest/models/bge-m3` checkout is used when present,
else `BAAI/bge-m3` from the hub. CUDA when torch sees a usable GPU (a wheel
with no kernels for the card falls back to the CPU with a warning), else CPU.

## Submitting and following jobs

```bash
nomergon submit encode query="barème de l'impôt sur le revenu" --wait
nomergon submit workflow targets=euromod://FR/tin_fr/def_const/\$tinrt_cdhr year=2025 model=mock/extractor --wait
nomergon submit ingest command=instrument jurisdiction=fr national_id=JORFTEXT000051168007 max_items=500
nomergon submit impact --wait
nomergon submit eval --payload '{"as_of":"2025-06-01","model":"mock/extractor","countries":["FR"]}'

nomergon jobs --limit 20        # id, type, status, submitted_by, submitted_at, progress
nomergon events 42 --follow     # stream the log until the job is final
nomergon cancel 42
nomergon cancel --type translate --type embed   # every queued/running job of those types
nomergon status                 # workers (heartbeat age) + published models
nomergon prune-events           # events older than WORKER_EVENT_RETENTION_DAYS
```

`key=value` pairs are JSON where they parse (`year=2025`, `force=true`),
plain strings otherwise, and a comma list for list
fields (`targets=a,b`); `--payload '<json>'` gives the whole payload at once.
`--wait` prints the events as they land and exits 0 on `succeeded`.

From Python (worker side; the pipeline has its own copy in
`nomoscope_workflow/encode_client.py` because the dependency direction is
worker → packages):

```python
from nomergon import client, db
with db.connect(url) as conn:
    job_id = client.submit(conn, "encode", {"query": "…"}, priority=100)
    row = client.wait(conn, job_id, timeout=60, poll=0.1)   # row["result"]["halfvec"]
```

## Nightly batches (by hand, for now)

There is no scheduler (ADR 0004). Submit in the evening; the worker runs them
one after the other and the log is in `ops.job_events`:

```bash
nomergon submit embed                                    # every chunk missing a fresh bge-m3 vector
nomergon submit translate model=openrouter/google/gemma-4-31b-it:free target_lang=en
nomergon submit translate-params country=FR lang=fr model=azure_openai/gpt-5.6-luna
nomergon jobs                                            # next morning
```

Both `embed` and `translate` select what is still missing at start, so a
failed or cancelled batch is simply resubmitted. A cancel loses at most the text
being translated or the batch being embedded (each is committed as it lands), so a
batch that runs past the night is stopped in the morning by a cron entry on the host:

```cron
30 7 * * 1-5  make -C /path/to/repo stop-batch   # = nomergon cancel --type translate --type translate-params --type embed
```

No batch running is not an error. The next `make batch` resumes where it stopped.

## Environment

| variable | default | meaning |
|---|---|---|
| `WORKER_DATABASE_URL` | `WORKFLOW_DATABASE_URL`, else `postgresql://jrc:jrc@localhost:5434/legislation` | the one database (also exported to every child as `WORKFLOW_DATABASE_URL`, `EUROMOD_DATABASE_URL`, `EVAL_DATABASE_URL`) |
| `WORKFLOW_MODEL` | `mock/extractor` | the default model of every role; published first in `ops.worker_models` |
| `WORKER_MODELS` | empty | comma-separated provider-prefixed LLMs published after `WORKFLOW_MODEL` (the apps' LLM settings dialog may override both, with the model roles and endpoint addresses: `ops.llm_settings`) |
| `WORKER_EMBEDDING_MODEL_PATH` | local `Nomotheca-RAG/ingest/models/bge-m3` if present, else `BAAI/bge-m3` | BGE-M3 for the encode lane and `embed` jobs |
| `WORKER_CONCURRENCY` | `3` | job slots run in parallel (`embed`, `translate`, `translate-params` stay one of each at a time) |
| `WORKER_DOCUMENT_DIR` | unset | the one directory an `ingest` job may read a contributed file from; unset = http(s) URLs only |
| `WORKER_POLL_SECONDS` | `1.0` | job-claim poll interval |
| `WORKER_ENCODE_POLL_SECONDS` | `0.05` | encode-lane poll interval |
| `WORKER_HEARTBEAT_SECONDS` | `10` | `ops.workers.heartbeat_at` refresh |
| `WORKER_STALE_SECONDS` | `60` | a running job whose worker's heartbeat is older is `failed` at the next start |
| `WORKER_EVENT_RETENTION_DAYS` | `30` | `ops.job_events` pruning window (daily, and `nomergon prune-events`) |
| `WORKER_ID` | `<hostname>-<pid>` | the worker's identity in `ops.workers` / `ops.jobs.worker_id` |
| `NOMOS_REPO_ROOT` | walk up from the package | where the workspace packages live (the container sets `/app`) |
| provider keys | — | `ANTHROPIC_API_KEY`, `AZURE_OPENAI_*`, `OPENROUTER_API_KEY`, `JRC_LLM_BASE_URL`/`JRC_LLM_API_KEY`, `TAVILY_API_KEY` (or no key: `SEARXNG_URL` for the self-hosted `searxng` service), … as documented in the repo-root `.env.example`; the worker is the only process that holds them |

Every child also gets `PYTHONUNBUFFERED=1`, `NOMOS_PYTHON=<the worker's
interpreter>`, `WORKFLOW_ENCODER=db` and `WORKER_JOB_ID`, and runs from its
package directory (`Nomotheca-RAG/ingest`, `Nomoscope-agentic-workflow/pipeline`
or `Nomokrisis-evaluation_pipeline`) so relative paths resolve.

## Database roles

[`db/ops_schema.sql`](db/ops_schema.sql) is applied by `nomergon init-db`, by
the worker at start, and by the dev db container on a fresh volume.
[`db/roles.sql`](db/roles.sql) is for a shared deployment, run by the schemas'
owner after every schema (legislation, params, eval, ops) is in place, and
again after an upgrade that adds a function (it is idempotent):

```bash
psql "$ADMIN_URL" -f Nomergon-worker/db/roles.sql
psql "$ADMIN_URL" -c "ALTER ROLE nomos_worker PASSWORD '…'"
psql "$ADMIN_URL" -c "CREATE ROLE alice LOGIN PASSWORD '…' IN ROLE nomos_reviewer"
```

The worker then connects as `nomos_worker` (`WORKER_DATABASE_URL=postgresql://nomos_worker:…@host/legislation`);
each analyst's UI connects with their own login, which may read everything,
decide a review item, edit a parameter's metadata, submit an external finding,
submit jobs and cancel its own (row-level security on `ops.jobs`), verify a
golden case and change the LLM settings. `roles.sql` is the list. The
`nomos_search` group (`db/search_role_dba.sql`, `db/search_role_grants.sql`) is
a narrower one for the shared one-file search server. The dev stack's `jrc` superuser
needs none of this.

## Tests

```bash
cd Nomergon-worker && uv run pytest
```

`tests/test_jobs.py` and `tests/test_runner.py` need nothing; `tests/test_db_smoke.py`
runs against the Postgres at `WORKER_DATABASE_URL` (default: the dev stack)
and is skipped when none answers. Nothing in the tests calls a billed model.
