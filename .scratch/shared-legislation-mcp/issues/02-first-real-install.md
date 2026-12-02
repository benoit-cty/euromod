# 02 — Check a colleague's VDI can reach the database, and do a first real install

Status: ready-for-human
Blocked by: 01

## Steps, with one colleague on their own VDI

1. **Network:** `nc -vz pgdev.dev-srv.jrc 5432` (or `Test-NetConnection pgdev.dev-srv.jrc -Port 5432` on Windows). If it fails, the DBA must allow `nomos_search_shared` from that network in `pg_hba.conf`, or JRC IT must open the path. A connection that opens but answers "no pg_hba.conf entry" is the DBA's side.
2. **uv:** `uv --version`. If missing, install it (see `mcp-server/share/README.md`). Behind the proxy, `HTTPS_PROXY` must be set for the first start, which downloads two packages.
3. **Install:** follow `mcp-server/share/README.md` for their client. This is the first test with a real Claude Desktop or VS Code.
4. **Use it:** ask "Use the Nómos tools to tell me what the legislation corpus covers", then one real question in their domain.
5. **Correct the README** with anything that was unclear or wrong: Windows paths, proxy, client config keys.

## Answer
