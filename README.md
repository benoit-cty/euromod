# Nómos

JRC expert-contract prototype that partially automates updating and validating EUROMOD
fiscal parameters from legislation. Project codename: **Nómos**. The top-level folders below carry a codename prefix
kept alongside the original descriptive name for readability:

| Codename | Folder | What it is |
|---|---|---|
| Nomotheca (+ Nomosync) | [Nomotheca-RAG/](Nomotheca-RAG/) | Legislation DB (Nomotheca) + its ingestion pipeline (Nomosync); package `nomotheca-ingest` (Activity 2) |
| Nomoscope | [Nomoscope-agentic-workflow/](Nomoscope-agentic-workflow/) | Agentic workflow + validation UI (Activity 3) |
| Nomokrisis | [Nomokrisis-evaluation_pipeline/](Nomokrisis-evaluation_pipeline/) | Evaluation pipeline (Activity 4) |
| Nomergon | [Nomergon-worker/](Nomergon-worker/) | The worker: the one process that runs every job (ingestion, embedding, translation, workflow runs, evaluation) and the only one that holds model credentials or loads a model ([ADR 0004](docs/adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md)) |
| — | [mcp-server/](mcp-server/) | MCP server for an analyst's own assistant: search the corpus, list parameters, submit a finding as a pending proposal ([docs/mcp-claude.md](docs/mcp-claude.md)) |
| — | [nomos-llm/](nomos-llm/) | Small shared package: provider access for every LLM call ([docs/llm-providers.md](docs/llm-providers.md)) |

Where to read next: the glossary is [CONTEXT.md](CONTEXT.md), decisions are in
[docs/adr/](docs/adr/) and [docs/07_risks-and-decisions.md](docs/07_risks-and-decisions.md),
the plan is [docs/roadmap.md](docs/roadmap.md).

### Why these names

Every name is built on the Greek root **νόμος (_nómos_)**, "law" — fitting for a system that
reads and reasons over fiscal legislation.

- **Nómos** (νόμος, "law") — the project as a whole.
- **Nomotheca** — _nómos_ + _thēkē_ (θήκη, "repository/case", as in _bibliotheca_): **the law library**, i.e. the legislation database.
- **Nomosync** — _nómos_ + _sync_: **keeping the law in sync**, i.e. the ingestion pipeline that fetches, snapshots and loads legislation into Nomotheca. It is a pipeline within the Nomotheca-RAG subproject, not a separate package — the code ships as `nomotheca-ingest`.
- **Nomoscope** — _nómos_ + _-scope_ (_skopein_, "to examine/observe"): **the law examiner**, i.e. the agentic workflow that inspects legislation and proposes parameter updates.
- **Nomokrisis** — _nómos_ + _krisis_ (κρίσις, "judgment/decision", root of _critic_): **the judgment of the law**, i.e. the evaluation pipeline that scores the proposals.
- **Nomergon** — _nómos_ + _érgon_ (ἔργον, "work"): **the work of the law**, i.e. the worker that executes every job the others submit. The desktop UI never runs anything itself: it inserts a job row into the shared database and the worker picks it up.

## Quick start

The main commands run from the repo root through `make` (`make` alone lists them;
on Windows, run them in WSL). The containers run on **Podman** (`podman` +
`podman-compose`, see [docs/podman.md](docs/podman.md) for the install and the GPU's
CDI setup). API keys come from the repo-root `.env`, read by the worker only:

```sh
git clone <repository-url> nomos && cd nomos
cp .env.example .env        # then set the keys the worker needs

make up-gpu                 # Postgres + pgAdmin + Phoenix + the worker on the NVIDIA GPU
make up-cpu                 #   ... or the worker on the CPU (no NVIDIA runtime needed)
                            # both also bring the database schema up to the checkout (`make upgrade`)

make update COUNTRY=FR YEAR=2025        # agentic update of every parameter of a country
make ui                                 # validation UI (review the proposals)
make rag-ui                             # RAG chat over the legislation corpus

make batch                  # nightly batch: translate the corpus to English, then embed
make translate              #   ... or each step alone
make embed
make stop-batch             # stop it (cancel), e.g. from a 07:30 cron entry; nothing done is lost
```

`make update` takes `MODEL=` (one the worker publishes: `make status`), `LIMIT=<n>`
for a smoke run and `FORCE=1` to re-run already-reviewed items; `MODEL=mock/extractor`
needs no key. `make translate` uses `EUROMOD_TRANSLATE_MODEL`, else `WORKFLOW_MODEL`,
from `.env`. Every run is a job the worker executes: `make jobs`, `make logs`, and the
UI's Jobs page show its log. `make down` stops the stack and keeps the data.

- Database interface: pgAdmin: http://localhost:5050 (admin@euromod.eu / admin)
- Phoenix (LLM traces / evals): http://localhost:6006

On a fresh database, seed the golden set from the fixtures kept in git (`podman exec nomergon-worker-cdi /app/.venv/bin/nomokrisis-eval import-golden`).

The underlying commands, without `make`: `podman-compose --profile gpu-cdi up -d`
(or `--profile cpu`), `podman exec nomergon-worker-cdi /app/.venv/bin/nomergon submit
workflow --wait country=FR year=2025` (`nomergon-worker-cpu` for the CPU worker), `cd Nomoscope-agentic-workflow/ui && npm install && npm run
tauri dev` (WSL: prefix `LIBGL_ALWAYS_SOFTWARE=1`), `nomergon submit translate`,
`nomergon submit embed`.

**Docker** runs the same compose file and `make` targets (picked automatically when
`podman` is absent, or `ENGINE=docker`); the GPU worker is then the service `worker`
(profile `gpu`, container `nomergon-worker`). See [docs/docker.md](docs/docker.md),
which also translates every Podman command below — the likely route for a server
deployment.

## Backup and restore

All persistent state is in the one Postgres container. Dump, restore and
volume-level recovery commands are in [docs/backup.md](docs/backup.md).
`podman-compose down -v` deletes the database: never run it without a recent backup.

## Agentic workflow (Activity 3)

Working prototype in [Nomoscope-agentic-workflow/](Nomoscope-agentic-workflow/): PydanticAI-based pipeline
(frame → retrieve → propose → critique → diff → enqueue) over the legislation DB,
traced to Arize Phoenix, plus a Tauri (Rust) + Svelte validation UI with review
queue, side-by-side diff, citation viewer, audit log and a database explorer tab.
See [Nomoscope-agentic-workflow/README.md](Nomoscope-agentic-workflow/README.md).

```bash
# a run is a job the worker executes (mock model, no API key needed):
podman exec nomergon-worker-cdi /app/.venv/bin/nomergon submit workflow --wait \
  --payload '{"targets": ["group:FR:tinkt_fr:tin_schedule"], "year": 2025, "model": "mock/extractor"}'
# or, from a checkout with the stack up, directly:
uv sync --all-packages     # one workspace, one lockfile, one .venv at the repo root
cd Nomoscope-agentic-workflow/pipeline
uv run nomoscope-workflow run-targets group:FR:tinkt_fr:tin_schedule --year 2025 --model mock/extractor
cd ../ui && npm install && npm run tauri dev
```

## PDF from Markdown

Download Quarto from https://quarto.org/docs/download/

Convert it_needs_for_deployment.md:

```sh
cd docs
sed 's/^```mermaid$/```{mermaid}/' it_needs_for_deployment.md > it_needs_for_deployment.qmd
quarto render it_needs_for_deployment.qmd --to typst \
  -M toc:true -M toc-depth:2 -M papersize:a4 \
  -M shift-heading-level-by:-1 -M date:2026-09-22
rm it_needs_for_deployment.qmd
```

Convert Param_Schema/parameter_report.md:

```sh
cd Param_Schema
sed 's/^```mermaid$/```{mermaid}/' parameter_report.md > parameter_report.qmd
quarto render parameter_report.qmd --to typst \
  -M toc:true -M toc-depth:2 -M papersize:a4 \
  -M shift-heading-level-by:-1 -M date:2026-07-29
rm parameter_report.qmd
```

Convert Nomotheca-RAG/RAG_architecture_and_implementation.md:
```sh
cd Nomotheca-RAG
quarto render RAG_architecture_and_implementation.md --to typst \
  -M toc:true -M toc-depth:2 -M papersize:a4 \
  -M shift-heading-level-by:-1 -M date:2026-09-29
```

## Debugging a run

To understand why a pipeline run failed, copy its Phoenix trace id and ask the skill:

`/debug-phoenix-trace <trace-id>`

## Licence and hosting

- Code licence: EUPL v1.2.
- The code is on a private GitHub repository; the move to JRC GitLab is an open
  question for JRC ([questions.md](questions.md), G3).

## Ideas not started

- Compare the Country Reports to the legislation.
- Document the time an adapter takes.
- VIGIL, a reflective runtime for self-healing LLM agents: https://openreview.net/pdf?id=bE8nRXcWC1
- GraphRAG.
