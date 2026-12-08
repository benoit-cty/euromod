---
format:
  typst:
    grid:
      body-width: 6in
      margin-width: 0.4in
      gutter-width: 0.15in
---

# Nómos: what has to be hosted

**Audience:** the JRC / EUROMOD IT team.

**Purpose:** describe what the Nómos prototype needs to run, how it is deployed at JRC
today, and what is still open.

---

## Introduction

**Nómos** is a prototype, built under a JRC expert contract, that partially automates
updating the fiscal parameters of **EUROMOD** when national legislation changes. It
**ingests** official legislation from the public portals, archives each source document
and splits it into searchable, translated, vector-indexed passages. An **agentic workflow**
takes one EUROMOD parameter at a time, retrieves the relevant passages and asks an LLM to
propose the updated value, with a verbatim quote that is checked character for character
against the stored text. A **desktop validation application** shows each proposal, its
citation and its source text to an analyst, who accepts or rejects it. An **evaluation
pipeline** scores the chain against a golden set, which is how models are compared.

**Nómos never writes into EUROMOD.** Proposals go into a review queue; only values a human
accepted are exported, as a change set file the analyst saves.

**Why one central database.** The corpus is expensive to build and shared; a citation is a
pointer into it (a chunk id plus character offsets) and must resolve to the same text months
later; the audit trail of human decisions is a contractual deliverable; evaluation results
are comparable only when every run drew on the same corpus and parameter store.

---

## 1. Deployment at JRC (as of 8 December 2026)

| Part | Where it runs | Who operates it |
|---|---|---|
| PostgreSQL database | JRC's PostgreSQL service | JRC IT team |
| Worker (`Nomergon`) | A virtual machine, with Podman | A JRC developer |
| Desktop applications | Analyst workstations / VDI | Each analyst |
| LLM endpoint | GPT@JRC (`https://api-gpt.jrc.ec.europa.eu/v1`) | JRC |

The development stack (one `docker-compose.yml` that starts PostgreSQL, pgAdmin, Phoenix,
SearXNG and the worker on one machine) remains the reference for a developer's own box. See
[`podman.md`](podman.md) and [`docker.md`](docker.md).

Against a database the IT team runs, the repository's `.env` sets `WORKFLOW_DATABASE_URL`
to the remote server, plus `WORKER_DATABASE_URL` and `PHOENIX_DATABASE_URL` for the
containers. `make migrate` then acts on that server, and an empty one gets its schema once
with `make db-init`, after a DBA has run `CREATE EXTENSION vector` (§3.2). After a code
update, `make upgrade` brings the database up to the checkout; nobody runs SQL by hand.

{{< pagebreak >}}

## 2. Components

| Component | What it is | Where it runs | Needed? |
|-----|---|---|---|
| 1 **Database** | PostgreSQL 17 + pgvector: legal texts, chunks, embeddings, the parameter store, the review queue, evaluation results, the job queue | JRC PostgreSQL service | **Mandatory, shared** |
| 2 **Worker** (`Nomergon`) | One container that executes every job: ingestion, embedding, translation, workflow runs, evaluation, chat answers. **The only process that holds model credentials, loads a model or reaches the internet** | The VM, under Podman | **Mandatory, shared** |
| 3 **Validation application** (`Nomoscope`) | Tauri 2 desktop application (Rust + Svelte), not a web application | Analyst workstation | Yes: the human-in-the-loop step |
| 4 **RAG chat** | A second small Tauri desktop application: questions about the corpus, answered by the worker | Analyst workstation | Optional |
| 5 **MCP server** (`nomos-mcp`) | Lets an analyst's own AI assistant search the corpus and submit a finding as a pending proposal. Over HTTP it holds no credential: each request carries the analyst's PostgreSQL login | With the worker (`make mcp`, port 8765) or on the analyst's machine (stdio) | Optional |
| 6 **Arize Phoenix** | LLM observability: one trace per LLM call (prompt, tokens, latency) | One container beside the worker | Not to run, but see §9 |
| 7 **SearXNG** | Self-hosted web search used by the worker's "scout" and by the chat. No key | One container beside the worker | Optional (`WORKFLOW_SCOUT`) |
| 8 **pgAdmin** | Database web console | Development stack only | No |
| 9 **Embeddings model** | BGE-M3, 1024-dimension vectors | Inside the worker, on its GPU (CPU fallback) | Yes, §7 |
| 10 **LLM endpoint** | A model behind an OpenAI-compatible API | GPT@JRC, reached only from the worker | Yes, §8 |

The ingestion, workflow and evaluation command-line tools are not separate deployables:
they ship inside the worker image.

{{< pagebreak >}}

## 3. The database

### 3.1 Version and layout

* **PostgreSQL 16 or later** (developed and tested on **17**).
* Two logical databases. On the development stack they are `legislation` and `phoenix`; on
  JRC's server they are named `nomos-core` and `nomos-phoenix`.

| Database | Contents | Who writes |
|---|---|---|
| core (`legislation` / `nomos-core`) | `public`: instruments, texts, chunks, embeddings, fetch snapshots. `params`: the EUROMOD parameter store, proposals, the review queue, decisions. `eval`: golden cases and evaluation runs. `ops`: jobs, job events, workers, LLM settings | the worker; analysts through a few functions (§4) |
| Phoenix (`phoenix` / `nomos-phoenix`) | LLM trace storage | Phoenix only |

### 3.2 Extensions

| Extension | Why |
|---|---|
| **`vector` (pgvector ≥ 0.7)** | Vector search. 0.7+ is required: vectors are stored as `halfvec(1024)` with an HNSW index. **It is the one untrusted extension: a DBA must create it** |
| `pg_trgm` | Fuzzy matching of legal citations and identifiers |
| `btree_gist` | UUID equality inside GiST exclusion constraints (temporal validity) |
| `unaccent` | Diacritics-insensitive full-text search |
| `ltree` | Legal hierarchy paths (book, title, chapter, article) |

The schema also creates per-language full-text search configurations on the standard
PostgreSQL stemmers. No third-party dictionary is needed.

### 3.3 Sizing

**Recommended instance: 4 vCPU, 16 GB RAM, 100 GB SSD.**

Measured on the development database on 8 December 2026 (five pilot countries plus the
Estonian, Finnish and Italian corpora): 3 754 instruments, 326 489 retrieval chunks,
**6.5 GB** for the core database and **4.9 GB** for Phoenix.

| Table | Size | Note |
|---|---|---|
| `embeddings` | 2.1 GB | `halfvec(1024)` vectors + HNSW. BGE-M3 covers every chunk; four other models cover a 14 482-chunk comparison subset |
| `chunks` | 1.5 GB | retrieval units + full-text index |
| `unit_texts` | 1.3 GB | original and machine-translated text + full-text index |
| `fetch_snapshots` | 0.6 GB | raw archived payloads (provenance) |
| `params.*` | 150 MB | parameter store (3 211 parameters), proposals, review queue |

That is about **20 KB per chunk** all in. A corpus for 27 countries at the pilot's density
would be a few tens of GB; **100 GB** leaves room for WAL, vacuum and an HNSW rebuild
(which needs twice the index while it runs). Nothing needs high IOPS: ingestion and
embedding are batch writes, the workflow and the applications read.

**RAM.** Retrieval ranks vectors inside a country-scoped candidate set and the
applications' semantic search walks the HNSW index; both want vectors and indexes in the
page cache. Suggested settings on 16 GB: `shared_buffers = 4GB`,
`effective_cache_size = 12GB`, `maintenance_work_mem = 2GB`, `work_mem = 64MB`.

**Connections.** A few analysts and one worker (three job slots by default,
`WORKER_CONCURRENCY`) stay well under the default `max_connections = 100`.

**Phoenix traces** grow with every run (4.9 GB after the pilot's benchmarks). Set a
retention policy in Phoenix rather than sizing for it.

### 3.4 Backup

A standard nightly backup with point-in-time recovery is enough. The corpus can be
re-ingested from official sources, but that is slow and re-embedding costs GPU hours. The
tables that cannot be regenerated are the human ones: `params.review_decisions`
(append-only decisions), `params.parameter_edits`, `params.external_findings`, and the
golden-case verdicts in `eval.golden_cases`. The dump and restore commands for the
development stack are in [`backup.md`](backup.md).

{{< pagebreak >}}

## 4. Database accounts

The development stack uses one all-powerful `jrc` user. A shared deployment uses separate
roles; the ready-to-run grants are
[`Nomergon-worker/db/roles.sql`](../Nomergon-worker/db/roles.sql). It is idempotent and is
re-run after an upgrade that adds a function.

| Role | Rights | Used by |
|---|---|---|
| owner | Owns the schemas, runs `make db-init` / `make upgrade` | the developer who operates the deployment |
| `nomos_worker` | Read and write on the tables of `public`, `params`, `eval`, `ops` (no DDL) | the worker |
| `nomos_reviewer` | A group role, no login. Reads everything. Writes only through the items listed below | the desktop applications and the MCP server, via the analyst logins |
| `<analyst>` | One login per analyst, member of `nomos_reviewer` | each analyst |
| `nomos_search` | A narrower group for the one-file search server shared with colleagues outside the project: reads the corpus, submits `encode` jobs ([`search_role_dba.sql`](../Nomergon-worker/db/search_role_dba.sql), [`search_role_grants.sql`](../Nomergon-worker/db/search_role_grants.sql)) | `mcp-server/share` |
| Phoenix owner | Owner of the Phoenix database only | the Phoenix container |

What a reviewer may write, and nothing else:

* a decision on a review item, through `params.decide_review_item()` (one transaction:
  the audit row and the queue item);
* a correction of a parameter's metadata, through `params.edit_parameter()`;
* a finding from their assistant as a pending proposal, through
  `params.submit_external_finding()`;
* a job request (`INSERT` on `ops.jobs`) and the cancellation of their own jobs
  (row-level security);
* the verdict columns of a golden case in `eval.golden_cases`;
* the LLM settings (which models, which endpoint address; never a key), through
  `ops.set_llm_settings()`.

Every one of these records the analyst's own database identity (`session_user`), which is
why one login per analyst is worth having.

**Connection security.** The Python components accept a standard PostgreSQL URL, so
`?sslmode=require` works for the worker. **The desktop applications connect without TLS
today** (the Rust client is built with `NoTls`), and JRC's development server does not
offer TLS. Encrypting the workstation-to-database path needs a code change in the
applications, or a network-level answer (VPN, dedicated subnet). An analyst's login is
typed into the application and kept in memory for the session; it is not written to disk.

{{< pagebreak >}}

## 5. Who connects to what

| Client | Host | Connections |
|---|---|---|
| Validation application, RAG chat | Analyst workstation | PostgreSQL only. They spawn no process and hold no model credential |
| Worker | The VM | PostgreSQL; outbound HTTPS to the official legislation portals (Légifrance / DILA, BOE, eISB, e-tar.lt, wetten.overheid.nl, …); HTTPS to the LLM endpoint; SearXNG or Tavily if the scout's web search is on. **The only machine that needs the internet and the only one that holds API keys** |
| MCP server over HTTP | With the worker | Listens on 8765 (`--tls-cert` / `--tls-key` for HTTPS); opens a PostgreSQL session with the login each request carries |
| Phoenix | Beside the worker | Its own PostgreSQL database; receives OTLP traces from the worker on 6006 (HTTP) / 4317 (gRPC) |
| SearXNG | Beside the worker | Outbound web search; reached by the worker only |

There is **no HTTP API between the applications and the worker**: the database is the bus.
A job is a row the application inserts and the worker claims; progress is rows the
application polls. The MCP server is the one HTTP surface, and it is optional.

## 6. The worker

Everything that calls a model, loads a model or fetches from the internet runs in the
worker. It claims queued jobs (`SELECT … FOR UPDATE SKIP LOCKED`, priority first) into
`WORKER_CONCURRENCY` parallel slots (default 3), runs each as a subprocess of the
command-line tools, and writes progress into `ops.job_events`.

| Job type | What it does | Needs |
|---|---|---|
| `workflow` | Agentic runs: one per (country, parameter, system year) | LLM + BGE-M3 |
| `ingest` | Fetch, parse, chunk and load an act or a contributed document | internet |
| `embed` | Embed every chunk that has no vector | BGE-M3 on the GPU |
| `translate` | Translate legal texts not yet in English | LLM |
| `translate-params` | Translate EUROMOD parameter texts into a national language | LLM |
| `encode` | Encode one search query; answered in-process on its own lane, model kept warm | BGE-M3 |
| `chat` | One turn of the RAG chat | LLM + BGE-M3 |
| `eval` | Score the workflow against the golden set | LLM + BGE-M3 |
| `draft-golden` | Draft golden cases | LLM |
| `impact` | Environmental-impact report over the traced LLM calls | none |

`embed`, `translate` and `translate-params` run one of each at a time, and every embedding
build takes a database advisory lock, so one build uses the GPU at a time.

**Operating it.** The same image serves every machine:

| Machine | Command | Container |
|---|---|---|
| NVIDIA GPU, Container Toolkit installed (CDI) | `make up-gpu` | `nomergon-worker-cdi` |
| NVIDIA GPU, no administrator rights (a VDI) | `make up-gpu-direct` | `nomergon-worker-direct` |
| No GPU | `make up-cpu` | `nomergon-worker-cpu` |

* **Configuration** is the repository's `.env`. The worker re-reads it for every job, so a
  new key, model or endpoint needs no restart. Only the `WORKER_*` settings (except
  `WORKER_MODELS`) and the database URLs need `make worker-restart`, which recreates the
  worker alone.
* **A code update** is `git pull` then `make worker-update` (about a minute), which also
  upgrades the database.
* **Batches** (translation, embedding) are resumable jobs submitted by hand:
  `make batch`. There is deliberately no scheduler yet.
* **Monitoring:** `make status`, `make jobs`, `make logs`.

**Sizing.** One NVIDIA GPU with 8–16 GB is ample for BGE-M3; on CPU embedding is roughly
twenty times slower. 16 GB RAM. Disk: the image, the model cache (about 2.5 GB) and, for
French collective agreements, the local copy of the DILA KALI dumps (about 1.8 GB), on
persistent volumes.

{{< pagebreak >}}

## 7. Embeddings

**Model: `BAAI/bge-m3`** (MIT licence), 1024 dimensions, multilingual. It is used in batch
(every chunk once) and at query time (every workflow run and every search). Both happen
inside the worker, so there is one encoder version for everybody; a query must be encoded
by the model that embedded the corpus.

VRAM: about 4 GB in fp16. PyTorch on CUDA; OpenVINO or plain CPU as fallback.

The stored dimension is fixed at 1024, but the model is a registry entry: other models are
fitted to 1024 dimensions (truncated or zero-padded) and indexed separately, which is how
the embedding comparison was run. Changing the production model means re-embedding the
corpus, not changing the schema.

## 8. LLM endpoint

### 8.1 How the software talks to a model

A model is a **provider-prefixed string**: `jrc/…`, `azure_openai/…`, `anthropic/…`,
`openai/…`, `openrouter/…`, `together/…`, and `mock/…` for key-less demos. Nothing in the
pipeline knows the provider.

GPT@JRC is the `jrc/` prefix, configured on the worker only:

```bash
JRC_LLM_BASE_URL=https://api-gpt.jrc.ec.europa.eu/v1
JRC_LLM_API_KEY=<token issued by the gateway>
WORKFLOW_MODEL=jrc/<served model name>      # the default everywhere
WORKER_MODELS=jrc/<another model>,…         # further models analysts may pick
```

Any other OpenAI-compatible endpoint (a second gateway, a vLLM or Ollama server) is
declared in `.env` with no code: `<NAME>_LLM_BASE_URL` declares the prefix `<name>/`, with
optional `<NAME>_LLM_API_KEY`, `<NAME>_LLM_RESPONSES_MODELS` and `<NAME>_LLM_MAX_RETRIES`.

The worker publishes the models it may use; the applications offer that list and nothing
else. An analyst can change which models are offered, and an endpoint's address, from the
applications' *LLM settings* dialog. A key never leaves the worker's `.env`, and the
address of an endpoint whose key is in the `.env` cannot be changed from an application.

### 8.2 What the model is used for

| Use | Volume |
|---|---|
| `propose` | One or more calls per parameter per run; structured output, long context (tens of thousands of tokens of legal extracts) |
| `critique` | About one call per proposal; may be a different model |
| Translation of non-English legal text | The volume driver: every ingested text, once |
| Scout, chat, golden-case drafting | Occasional |

Requirements: **function calling / structured output**, a **long context window**, and
solid **multilingual** ability in EU languages.

### 8.3 Models on GPT@JRC

As told to the project on 8 December 2026:

* GPT@JRC now offers **GLM-5.3-Flash** and **Qwen3.8-27B-FP8** (served as
  `glm-5.3-flash` and `qwen3.8-27b-fp8`, through chat completions).
* **MiniMax will be removed** from JRC.

The gateway's GPT models are reached through the Responses API and its open-weight models
through chat completions; the worker routes by model name. Measured results per model are
in [`jrc_models_benchmark.md`](jrc_models_benchmark.md).

### 8.4 Hardware tiers for a self-hosted model

Sizes and licences as checked in July 2026; verify before buying.

**One workstation GPU (≤ 24 GB)**

| Model | Size (total / active) | Licence | VRAM (Q4) | Languages |
|---|---|---|---|---|
| EuroLLM-9B | 9B | Apache 2.0 | ~6 GB | All 24 EU official languages + 11 |
| Teuken-7B (OpenGPT-X) | 7B | Apache 2.0 | ~5 GB | All 24 EU official languages |
| Qwen3-14B | 14B | Apache 2.0 | ~9 GB | 119 |
| Mistral Small 3.2 | 24B | Apache 2.0 | ~15 GB | ~30, strong EU coverage |
| Gemma 3 27B | 27B | Gemma Terms of Use | ~16 GB | 140+ |
| gpt-oss-20b | 21B / 3.6B (MoE) | Apache 2.0 | ~16 GB | English-centric |

**One server GPU (48–96 GB)**

| Model | Size (total / active) | Licence | VRAM (Q4/FP8) | Languages |
|---|---|---|---|---|
| Qwen3-32B | 32B | Apache 2.0 | ~20 GB | 119 |
| Qwen3-30B-A3B | 30B / 3B (MoE) | Apache 2.0 | ~20 GB | 119 |
| Llama 3.3 70B | 70B | Llama Community Licence | ~40–48 GB | 8 (no Lithuanian, no Irish) |
| gpt-oss-120b | 117B / 5.1B (MoE) | Apache 2.0 | ~80 GB | English-centric |

**Multi-GPU node**

| Model | Size (total / active) | Licence | VRAM | Languages |
|---|---|---|---|---|
| Mistral Large 3 | 675B / 41B (MoE) | Apache 2.0 | ~8× H200 (FP8) | 40+ |
| Qwen3-235B-A22B | 235B / 22B (MoE) | Apache 2.0 | ~150 GB+ | 119 |
| DeepSeek R1 / V3.1 | 671B / 37B (MoE) | MIT | ~400 GB+ quantized | Strong EN/ZH |

Notes: EuroLLM and Teuken are the only open models trained from scratch on all 24 EU
official languages. The Llama licence has a 700 M monthly-active-user cap and branding
obligations; Gemma's terms are not OSI-approved. A mixture-of-experts model needs VRAM for
all its parameters but computes only the active ones. Keep 2–5 GB of headroom for long RAG
contexts; BGE-M3 needs about 4 GB more if it shares the GPU.

### 8.5 External APIs

The system also works against external APIs. That is a data-governance decision, not a
technical one: what is sent is published legislation plus EUROMOD parameter metadata (no
personal data), but it leaves the JRC perimeter.

{{< pagebreak >}}

## 9. Phoenix, SearXNG, pgAdmin

**Phoenix** collects an OpenTelemetry trace of every LLM call. It is not needed to run,
but the multi-model comparison of Activity 5 and the environmental-impact figures are
computed from these traces, and diagnosing a wrong proposal means opening its trace. Its
state is in its PostgreSQL database, so it is covered by the database backup. Needs: one
container, about 1 GB RAM, ports 6006 and 4317 reachable from the worker.

* **Authentication.** Since version 21 Phoenix turns authentication on by default. The
  compose file disables it (`PHOENIX_ENABLE_AUTH: "false"`) because the worker sends no API
  key. On a shared machine, keep its ports on an internal network or behind a proxy.
* **Pin a version** for a deployment; the compose file tracks `:latest`, as it does for
  pgAdmin and SearXNG.

**SearXNG** gives the scout and the chat a web search with no key and no per-query cost.
Web text is never evidence: the scout only reads document ids off result URLs and ingests
the act from its official portal. From the JRC network only its Google programmable-search
engine answers (`Nomergon-worker/searxng/settings.yml`). `WORKFLOW_SCOUT` is
`off`, `llm`, `tavily` or `searxng`.

**pgAdmin** is a convenience of the development stack. Any PostgreSQL client replaces it.

The development stack ships demo credentials (`jrc` / `jrc`, `admin@euromod.eu` / `admin`)
and publishes the database, pgAdmin and Phoenix ports on every interface. Both are
unsuitable beyond a developer's machine; see [`security_audit.md`](security_audit.md).

## 10. Workstations

| Item | Requirement |
|---|---|
| OS | Windows 10/11, macOS or Linux |
| Software | The desktop application(s). No Python, no model, no GPU |
| Network | PostgreSQL to the database. Nothing else |
| Local disk | The export files the analyst chooses to save |

On a machine where the application is built from source without administrator rights (a
JRC VDI), `make ui` and `make rag-ui` build and run it inside a container that holds the
WebKitGTK development libraries.

## 11. Security and data protection

* **Data classification: public.** Published national legislation, EUROMOD parameter
  values and Country Reports. No personal data, no microdata.
* **Outbound traffic** comes from the worker only.
* **No write path into EUROMOD.** Accepted values are exported as files.
* **Audit trail.** Every proposal carries its citations; every human decision is appended
  to `params.review_decisions` under the analyst's own login.
* **Secrets.** API keys exist in the worker's `.env` only. A workstation holds the
  analyst's own database password and nothing else.
* **Least privilege.** A reviewer can read, decide, edit metadata, submit and cancel their
  own jobs, verify a golden case and change the LLM settings (§4).
* **Known weaknesses** are listed with their status in
  [`security_audit.md`](security_audit.md).

## 12. Open points

| Point | State |
|---|---|
| TLS between workstations and the database | Not supported by the applications today (§4) |
| One login per analyst on JRC's server, with `roles.sql` applied | To confirm with the IT team |
| Backup policy of the JRC database | To confirm with the IT team |
| Where Phoenix runs at JRC, and its trace retention | To decide |
| Pinned image versions (Phoenix, SearXNG) | Not done |
| A scheduler for the nightly batches | Deliberately not built |
| Replacement for MiniMax in the runs that used it | GLM-5.3-Flash and Qwen3.8-27B-FP8 are the candidates |
