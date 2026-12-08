# Shared legislation MCP server: handover

Status: ready-for-human (server, installers and extension are on `main`; the grants were run on the shared server on 27 November 2026; the check as the shared login and the hand-over to colleagues remain, issues 01–03)
Created: 2026-11-27
Decisions: docs/adr/0004 (the worker is the only process that loads a model; the database is the bus)

## What this is

A one-file MCP server that lets colleagues outside the project ask their AI assistant (Claude Desktop, Claude Code, VS Code) about the Nómos legislation corpus: fiscal and social law of FR, ES with its regions, IE, LT and NL, with dated versions.

It runs **on each colleague's machine** and talks only to the shared PostgreSQL database. Colleagues install no model and no repo: semantic search works because the server writes the query as an `encode` job into `ops.jobs`, and the Nómos worker turns it into a vector. (This text was written when the worker ran on a GPU VDI; since December 2026 it runs in a VM with Podman, operated by a JRC developer. Read "the worker's machine" wherever it says VDI.) The search itself is the database's `search_chunks()`, the same function the pipeline uses.

```
colleague's assistant ──stdio──> nomos_legislation_mcp.py ──SQL──> PostgreSQL (nomos-core, JRC PostgreSQL DEV)
                                                                     ▲   ops.jobs: 'encode' rows
                                                                     │
                                                      Nomergon worker (GPU VDI) writes the query vector back
```

No VDI talks to another VDI, no port is opened, and no HTTP API is added: the same reasoning as ADR 0004.

## Files

| File | What | State |
|---|---|---|
| `mcp-server/share/nomos_legislation_mcp.py` | The server: one file, dependencies declared inline (`mcp`, `psycopg`), started with `uv run`. | Done, tested |
| `mcp-server/share/README.md` | Setup guide for colleagues: Claude Desktop, Claude Code, VS Code, troubleshooting. | Done |
| `Nomergon-worker/db/search_role_dba.sql` | Part 1: creates the `nomos_search` group and the `nomos_search_shared` login. Needs a DBA (CREATEROLE). | **Run on the shared server** (found 27 Nov) |
| `Nomergon-worker/db/search_role_grants.sql` | Part 2: grants, and row-level security on `ops.jobs`. Run by the table owner (`nomos-core`). | **Run on the shared server** on 27 Nov, as `nomos-core` (issue 01's Answer) |
| `mcp-server/share/vscode-extension/` | VS Code extension that bundles the server: registers it as an MCP server, keeps the connection string in VS Code's secret storage, has a *Check Setup* command. `npm run package` builds `nomos-legislation-0.1.0.vsix` (git-ignored). | Done, tested in VS Code 1.148 (27 Nov); not yet used in a real chat |
| `mcp-server/share/install.sh` | Sets the server up for Claude Code and OpenCode on Linux and macOS. | Done, tested (27 Nov) |
| `mcp-server/share/install.ps1` | The same for Windows. | Done; tested under PowerShell 7 on Linux only, **not on Windows** |
| `mcp-server/README.md` | Section pointing from the developer server to the shared one. | Done |
| `.scratch/shared-legislation-mcp/tools/` | `role_test.py`, `mcp_smoke.py`, `uv_check.py`: the tests below, re-runnable. | Done |

All of it is on `main`.

The developer server in `mcp-server/src/nomotheca_mcp/` is a separate program (`mcp-server/ARCHITECTURE.md`). Since 8 December 2026 it also serves Streamable HTTP (`make mcp`), each request carrying the caller's own database login, and a `nomos_search` login can use its search tools; see issue 04.

## The server

Five tools, all read-only:

| Tool | Does |
|---|---|
| `search_legislation` | Hybrid (default), keyword or meaning search. Filters: country or region (a country includes its regions), `as_of` date (each provision in its version in force that day), languages. 1–25 results, de-duplicated across languages. |
| `read_provision` | The whole provision behind a result, optionally in its version on another date or in another language, plus every version held. Text is capped at 20,000 characters. |
| `get_legislation_chunk` | One passage exactly as stored, with offsets, for checking a quotation. |
| `find_acts` | Acts held, by title or number fragment and country, with provision counts and the span of their versions. |
| `corpus_overview` | Acts per country, regions with acts, the embedding model, and whether the worker is alive. |

Behaviour worth knowing:

- **No worker:** `hybrid` falls back to keyword search and says so in a `warning`; `vector` refuses with a clear message.
- **Busy worker:** the encode wait times out after `NOMOS_ENCODE_TIMEOUT` seconds (default 60), cancels the job and says so.
- **Excluded content:** Country Reports (trust class `context`) are never returned, as in the pipeline. Guidance is returned, labelled `source_class: guidance`.
- **Settings:**
  - `NOMOS_DATABASE_URL`; without it, the line in a `database-url` file beside the server (written by the install scripts, so no assistant's configuration holds the password); `DATABASE_URL` is accepted last;
  - `--check` on the command line tests the connection, prints what the corpus holds and exits (the installers and the extension's *Check Setup* use it);
  - `NOMOS_ENCODE_TIMEOUT`;
  - `NOMOS_LOG_LEVEL` (default `WARNING`, so clients don't show log noise).
- **Connections:** each call opens and closes its own connection or two. There is no pool, which is deliberate for a stdio process that is idle most of the time.

## The database role

`nomos_search` (group, no login) may:

- `SELECT` the 8 legislation tables `search_chunks()` reads: `jurisdictions`, `instruments`, `legal_units`, `legal_unit_versions`, `unit_texts`, `chunks`, `embeddings`, `embedding_models`;
- read `ops.workers (worker_id, heartbeat_at)`;
- insert `ops.jobs (job_type, payload, priority)`, read `(id, job_type, status, result, error, submitted_by, submitted_at)`, and set `cancel_requested`.

Row-level security limits that to `encode` jobs it submitted itself, at priority 0–100, payload at most 20 kB.

It may **not**:

- read `params`, `eval`, `ops.job_events`, `fetch_snapshots`, or anyone's job payload (that is, other people's query text);
- start any other job type, or set a job's status or result;
- write any table.

`nomos_search_shared` is a login in that group:

- 30 connections;
- `statement_timeout` 30 s;
- `idle_in_transaction_session_timeout` 60 s;
- `lock_timeout` 5 s.

### What turning on row-level security does on the shared server

Part 2 enables row-level security on `ops.jobs`, which was **off** until it was run on 27 November. Policies apply only to roles that are not the table owner, and today the worker, the apps and the pipeline all connect as the owner, `nomos-core`. No other role had grants on `ops` when checked (26 Nov), so nothing else changes. If `Nomergon-worker/db/roles.sql` is applied later (per-analyst logins), its policies sit alongside these.

## Tests done (26 November 2026)

| Test | How | Result |
|---|---|---|
| Every tool against the shared database, owner login | `tools/mcp_smoke.py` | Pass: hybrid search on new Navarra text, `read_provision` with and without `as_of`, the "no version on that date" message, `find_acts`, keyword mode, 4 bad inputs with clear messages |
| A colleague's install | `tools/uv_check.py` on a lone copy, started with `uv run` | Pass: 31 packages installed on first start; semantic search found the National Training Fund Act s. 4 |
| Role permissions | `tools/role_test.py`: both SQL files applied to the **local** dev database, 35 checks, then everything dropped | 33/35 pass. The 2 others (`params.parameters`, `params.review_queue`) cannot run locally: no `params` schema there. On the shared server the group has no usage on `params`. |
| Server as the restricted login, with no worker | same script | Pass: overview, `find_acts`, keyword search; hybrid falls back with a warning |
| Encode round trip as the restricted login | same script, with a simulated worker | Pass |
| Lint | `ruff check` and `ruff format` (project config) | Pass |

## Tests done on the installers (27 November 2026)

| Test | How | Result |
|---|---|---|
| `--check` and the `database-url` file | Local dev database: by variable, by file (with a byte-order mark), no setting, wrong password, unreachable port. Shared database, owner login, read-only. | Pass |
| `install.sh` | Run in a throwaway home directory against the local dev database: install, re-run, connection string typed at the prompt, wrong password, bad input, uninstall | Pass. Claude Code then reported the server `✔ Connected`. The password is in the `database-url` file only. |
| `install.ps1` | PowerShell 7.4 in a container, with stand-ins for `uv`, `claude` and `opencode` that record how they are called: the same cases, plus an OpenCode without `--global` and a machine without uv | Pass |
| Extension, logic | `npm test` (8 tests), type check against `@types/vscode` 1.101 | Pass |
| Extension, in VS Code | `test/in-vscode.js` in VS Code 1.148 with a throwaway profile | Pass: it activates, VS Code accepts the provider, the connection string is handed over at start only, the server it launches answers with its 5 tools, *Check Setup* connects |

**Not tested:** the restricted login on the shared server (part 2 is run, but the checks as `nomos_search_shared` are not: issue 01, steps 4–5), the network path from a colleague's VDI to `pgdev.dev-srv.jrc:5432`, real use in Claude Desktop or in a VS Code chat (only a programmatic MCP client and the extension test), `install.ps1` on Windows and Windows PowerShell 5.1, and OpenCode actually loading the server: `opencode mcp add` writes the entry its documentation describes, but `opencode mcp list` (2.2.0) answered "No MCP servers configured" afterwards, also for an entry added by hand, so check `/mcps` in a real OpenCode session.

## To finish the rollout

The steps are tracked as issues:

| # | Issue | Who | State |
|---|---|---|---|
| 01 | Run part 2 (grants) on the shared server and verify as the shared login | owner of `nomos-core` | ready-for-human: grants run 27 Nov, steps 4–5 remain |
| 02 | Check a colleague's VDI can reach the database, and do a first real install | owner, with one colleague | ready-for-human, blocked by 01 |
| 03 | Hand the server to colleagues | owner | ready-for-human, blocked by 02 |
| 04 | Improvements worth considering | anyone | needs-triage |

## Known limits and risks

- **One shared login.** Every colleague appears as `nomos_search_shared` in `ops.jobs.submitted_by`, so usage can't be attributed. A personal login is one line (in `search_role_dba.sql`), needs a DBA, and the server needs no change.
- **Search text is stored.** Every semantic query is kept in `ops.jobs.payload`, which the owner login can read. The colleague guide says so; keep that sentence.
- **The worker is a single point of failure for semantic search.** When the GPU VDI is off, colleagues get keyword search only, with a warning.
- **Load.** Encode jobs use the worker's priority lane (in-process, warm model), so a search normally answers in 1–3 s. 40 encode jobs ran in the last 24 h (27 Nov) and 1,212 in total. A burst from many colleagues during a big `embed` job will be slower; the 60 s timeout covers it.
- **`ops.jobs` grows** by one row per semantic search. Nothing prunes it today; the same is true of the apps' encode jobs.
- **The password** for `nomos_search_shared` is set by the DBA. Send it to colleagues privately, never in the README or a repository.
- **No TLS** to JRC PostgreSQL DEV (as for the apps). The connection string carries the password in clear on the internal network.
- **Two servers to keep in step.** The one-file server repeats the `search_chunks()` call of `mcp-server/src/nomotheca_mcp/search.py`. If `search_chunks()` changes its signature, update both. `mcp_smoke.py` catches it.
