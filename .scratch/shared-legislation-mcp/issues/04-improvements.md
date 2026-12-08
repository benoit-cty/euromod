# 04 — Improvements worth considering

Status: needs-triage

None of these is needed for the rollout. Each is a choice for the owner.

- **Personal logins** instead of the shared one, so use can be attributed and one person's access revoked:
  ```sql
  CREATE ROLE <name> LOGIN PASSWORD '…' IN ROLE nomos_search;
  ```
  Needs a DBA. No server change.
- **Prune old `encode` jobs** (all submitters, the apps' too), for example a monthly `DELETE … WHERE job_type = 'encode' AND finished_at < now() - interval '30 days'`. The worker owner would run it; there is no scheduler today.
- **Package it** in the repo's `uv` workspace or as a wheel if colleagues ask for updates often. Today a new version means re-sending one file.
- **One server instead of two:** make `mcp-server/src/nomotheca_mcp` import the shared file's tools, or the reverse, so `search_chunks()` is called in one place. The shared file is still on MCP SDK 1.x; the main server is on 2.x.
- **An HTTP variant, so colleagues install nothing.** Partly overtaken: since 8 December 2026 the main server (`mcp-server/`, `make mcp`) serves Streamable HTTP, holds no credential, and opens each session with the caller's own Postgres login (ADR 0004, amendment of 8 December; `mcp-server/ARCHITECTURE.md`). A `nomos_search` login can use its search tools. What is left to decide is whether colleagues get that address instead of this one-file server; it needs TLS and JRC IT's agreement on the network path.
- **Refuse queries that are too long** (the row-level security policy already caps the payload at 20 kB).

## Answer
