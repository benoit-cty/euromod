# Nómos MCP server

A Model Context Protocol server over the shared Nómos database. An analyst's own
assistant (Claude or another MCP client) uses it to:

- search the legislation with the pipeline's hybrid search;
- list a country's EUROMOD parameters, with the value held and the review state;
- get the research brief the review UI builds for one parameter («Copy a prompt
  for an AI assistant»);
- submit the value it found, under the analyst's name, as a proposal a human
  then accepts or rejects in the review UI.

To connect Claude to a running server, read [docs/mcp-claude.md](../docs/mcp-claude.md).
How it fits into Nómos and what it may write: [ARCHITECTURE.md](ARCHITECTURE.md).

## Tools

- `search_legislation`: bounded search over citable chunks, with country,
  point-in-time and language filters. `hybrid` is the default mode.
- `get_legislation_chunk`: one chunk by UUID.
  Both give `source_url`, the text's page on the official portal, in the version
  quoted where the portal serves past versions (`links.py`); null for an uploaded file.
- `list_parameters`: parameters of a country for a system year; `review` narrows
  to `not_found`, `provisional`, `never_run`, `to_review`, `reviewed` or a routing.
- `get_research_prompt`: the brief for one `euromod://…` or `group:<id>` target.
- `submit_finding`: queues a finding as a pending proposal. The quote must be in
  the cited chunk.
- `check_source`, `add_source`, `ingest_status`: add a text from its public
  URL, as jobs for the worker. An act of an official portal is imported as
  legislation; any other document is always guidance.
- `connection_status`: the login in use and what it may do.

Prompt: `research_parameter(model_target, year)`.

What each tool writes is the table in [ARCHITECTURE.md](ARCHITECTURE.md).

## Requirements

- The stack up and the database at the checkout's schema: `make up` (or
  `make upgrade` on a running one). `submit_finding` needs
  `params.submit_external_finding()`, which `make upgrade` creates.
- **A login in `nomos_reviewer`** (`Nomergon-worker/db/roles.sql`) for every
  tool. On a database where roles are applied, the owner runs `roles.sql` again
  after upgrading: it grants EXECUTE on the new function. The dev stack's `jrc`
  superuser works as it is.
- **A running Nomergon worker** for `hybrid` and `vector` search. Without one the
  tool says so; `mode="full_text"` needs no worker.
- A worker running this checkout's code (`make worker-update`). An older worker
  does not know a queue item can carry an external finding and would replace a
  pending one on a re-run.

## Run

```bash
uv sync --all-packages          # from the repo root: one .venv for every package
make mcp                        # HTTP on http://127.0.0.1:8765/mcp
```

or by hand, from `mcp-server/`:

```bash
uv run nomos-mcp --http --host 0.0.0.0 --port 8765 \
    --tls-cert /path/cert.pem --tls-key /path/key.pem    # a shared server
uv run nomos-mcp                                         # stdio, for one person
```

Over HTTP every request must carry the caller's own database login:
`Authorization: Basic <base64 of login:password>`. The server uses its
configured database address and the caller's login; it never falls back to a
login of its own.

Configuration (environment):

| Variable | Meaning | Default |
| --- | --- | --- |
| `NOMOS_DATABASE_URL` (or `DATABASE_URL`) | The database. Over HTTP only its host, port and name are used. Over stdio it carries the login | `postgresql://jrc:jrc@localhost:5434/legislation` |
| `NOMOS_MCP_HOST`, `NOMOS_MCP_PORT` | Where `--http` listens | `127.0.0.1`, `8765` |
| `NOMOS_MCP_TLS_CERT`, `NOMOS_MCP_TLS_KEY` | PEM files; both set means HTTPS | none |
| `NOMOS_MCP_ALLOWED_HOSTS` | Comma-separated `Host` values to accept (`nomos.example:8765`); set it when the server has a public name | any |
| `EUROMOD_ENCODE_TIMEOUT` | Seconds to wait for the worker to encode a query | `60` |
| `NOMOS_LOG_LEVEL` | Log level | `WARNING` |

These are read from the process environment. They are not in the repository's
`.env.example`, which lists the worker's and the pipeline's settings.

A request carries a database password. On anything but localhost, serve HTTPS or
put a TLS proxy in front.

## Test

```bash
uv run pytest
```

The tests of the login rules, the tool registration and the 401 answer need
nothing. The others use the dev Postgres at `localhost:5434` and skip themselves
without it. `tests/test_handoff.py` runs the review UI's JavaScript prompt
builder with `node` and compares it with the Python one. The finding itself
(quote check, routing, the SQL function) is tested with the pipeline:
`Nomoscope-agentic-workflow/pipeline/tests/test_external.py`.

To try the server by hand:

```bash
curl -s localhost:8765/healthz
curl -s -u jrc:jrc -H 'content-type: application/json' -H 'accept: application/json, text/event-stream' \
     -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' localhost:8765/mcp
```

## A one-file version to share with colleagues

[`share/nomos_legislation_mcp.py`](share/nomos_legislation_mcp.py) is a separate,
search-only stdio server for people outside the project: one file started with
`uv run`, its dependencies declared inline (MCP SDK 1.x). It has the search tools
plus `read_provision`, `find_acts` and `corpus_overview`, and none of the
parameter or submission tools. Setup for colleagues: [`share/README.md`](share/README.md).
It runs under the search-only `nomos_search` group
(`Nomergon-worker/db/search_role_dba.sql`, `search_role_grants.sql`).
