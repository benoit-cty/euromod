# EUROMOD legislation MCP server

Model Context Protocol tools for the shared legislation database. The server
accepts English queries and supports full-text, multilingual vector, or
reciprocal-rank-fused hybrid retrieval. Ranking is the database's
`search_chunks()`, the same function the agentic workflow retrieves evidence
with: Country Reports (trust class `context`) are never returned, and every hit
carries its `source_trust_class`. It returns citable chunk IDs, provenance, and
the component ranks used to build each result.

The server **never loads a model** (ADR 0004). A hybrid or vector query is
encoded by submitting an `encode` job to `ops.jobs`; the Nomergon worker keeps
BGE-M3 warm in its priority lane, writes `{"halfvec": "[...]"}` into the job's
`result`, and the server polls the row every 100 ms. Full-text calls need no
worker at all.

## Tools

- `search_legislation` searches bounded legislation chunks with optional country,
  point-in-time, and language filters. `hybrid` is the default mode.
- `get_legislation_chunk` resolves one exact chunk UUID for citation and quote
  verification.

The server exposes no arbitrary SQL. Search and chunk lookup run on a read-only
connection with a 30-second statement timeout; job submission uses a second,
autocommit connection with the same login.

## Requirements

- PostgreSQL with the legislation schema, `params`, and `ops` (applied by
  `docker compose up -d` at the repo root; on an existing dev database run
  `docker exec -i nomotheca-legislation-db psql -U jrc -d legislation < Nomergon-worker/db/ops_schema.sql`).
- **A login in `nomos_reviewer`** (`Nomergon-worker/db/roles.sql`): the server
  needs SELECT everywhere, INSERT on `ops.jobs` and UPDATE of `cancel_requested`
  on its own jobs. Read-only logins can only serve `mode="full_text"`. The dev
  stack's `jrc` superuser works as-is.
- **A running Nomergon worker** for `hybrid` / `vector` modes. The server checks
  `ops.workers.heartbeat_at` (within 60 s) before submitting and refuses with a
  clear error naming the worker when none is alive; it does not queue a job that
  nothing will run.
- Embeddings of the default model (`embedding_models.is_default`, BGE-M3) built
  for the corpus, which is itself an `embed` job the worker runs. The server
  encodes queries with that same model (`model_id` in the encode payload).

## Run

```bash
cd ..
docker compose up -d
# start the worker, see Nomergon-worker/README.md
cd mcp-server
uv sync --all-packages     # the workspace (repo-root uv.lock), one .venv for every package
uv run nomotheca-legislation-mcp
```

Configuration:

- `DATABASE_URL` defaults to `postgresql://jrc:jrc@localhost:5434/legislation`;
  in a shared deployment it carries the analyst's own login.
- `EUROMOD_ENCODE_TIMEOUT` seconds to wait for the worker to encode one query
  (default `60`). On expiry the job's `cancel_requested` is set and the tool
  fails with the worker's status (busy behind a batch, or gone).

The old `EUROMOD_EMBEDDING_MODEL` / `EUROMOD_EMBEDDING_BACKEND` /
`EUROMOD_EMBEDDING_DEVICE` variables are gone: the model path is the worker's
`WORKER_EMBEDDING_MODEL_PATH`.

## Test and debug

```bash
uv sync --all-packages     # the workspace (repo-root uv.lock), one .venv for every package
uv run pytest
uv run mcp dev src/nomotheca_mcp/server.py
```

`tests/test_encoder.py` drives the polling loop with a fake connection (no
database). Its last test is a smoke test that skips itself unless the dev
Postgres at `localhost:5434` with `ops.jobs` is reachable; it inserts a real
`encode` job, completes it from a thread the way the worker would, and reads
the vector back.

The repository's `.vscode/mcp.json` also registers the stdio server for VS Code.

## A one-file version to share with colleagues

[`share/nomos_legislation_mcp.py`](share/nomos_legislation_mcp.py) is a self-contained
server for people outside the project: one file, started with `uv run`, with its
two dependencies declared inline. It calls the same `search_chunks()` and the same
`encode` job as this package, adds `read_provision`, `find_acts` and
`corpus_overview`, and falls back to keyword search with a warning when no worker
is alive. Setup instructions for colleagues are in [`share/README.md`](share/README.md).

Three ways to install it sit beside it: a VS Code extension that bundles the server
([`share/vscode-extension/`](share/vscode-extension/), `npm run package` builds the
`.vsix`), and [`share/install.sh`](share/install.sh) / [`share/install.ps1`](share/install.ps1),
which set it up for Claude Code and OpenCode. The scripts keep the connection string
in a `database-url` file beside the installed server, which the server reads when
`NOMOS_DATABASE_URL` is not set; `--check` tests a setup from the command line.

It is meant to run under a search-only login: the `nomos_search` group, created by
[`Nomergon-worker/db/search_role_dba.sql`](../Nomergon-worker/db/search_role_dba.sql)
(a DBA) and granted by
[`Nomergon-worker/db/search_role_grants.sql`](../Nomergon-worker/db/search_role_grants.sql)
(the database owner). That group can read the legislation tables and submit
`encode` jobs, nothing else.
