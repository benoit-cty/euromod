# 01 — Run part 2 (grants) on the shared server and verify as the shared login

Status: ready-for-human (steps 1–3 done on 27 Nov 2026, see the Answer; steps 4–5 remain and need the shared login's password)
Blocked by: — (part 1 was found done on 27 Nov 2026: both roles exist with the right limits)

## Why a human

It changes permissions on the shared database and turns on row-level security on `ops.jobs`. Read the spec's section "What turning on row-level security does on the shared server" first.

## Steps

1. **Check the state is still as found on 27 November.** As `nomos-core`:
   ```sql
   SELECT rolname, rolcanlogin, rolconnlimit FROM pg_roles WHERE rolname LIKE 'nomos_search%';   -- 2 rows
   SELECT relrowsecurity FROM pg_class WHERE oid = 'ops.jobs'::regclass;                          -- false
   SELECT count(*) FROM pg_policies WHERE schemaname = 'ops' AND tablename = 'jobs';              -- 0
   ```
2. **Run the grants** as `nomos-core` on `nomos-core`, with psql or pgAdmin's query tool:
   ```bash
   psql "postgresql://nomos-core:<password>@pgdev.dev-srv.jrc:5432/nomos-core" -f Nomergon-worker/db/search_role_grants.sql
   ```
   It is one transaction and safe to run again.
3. **Check the worker and apps still work.** Submit one search from the RAG chat or review UI, or run:
   ```bash
   podman exec <worker container> /app/.venv/bin/nomergon jobs   # `podman ps` names it
   ```
   They connect as the owner, so nothing should change.
4. **Verify as `nomos_search_shared`** with the four checks at the bottom of `search_role_grants.sql`. Expected:
   - a count of chunks;
   - `permission denied for schema params`;
   - `new row violates row-level security policy` for a `workflow` job;
   - an `encode` row created as `queued`.

   Then cancel that test row:
   ```sql
   UPDATE ops.jobs SET cancel_requested = true WHERE id = <id>;
   ```
5. **Run the full server as the shared login:**
   ```bash
   .venv/bin/python .scratch/shared-legislation-mcp/tools/mcp_smoke.py mcp-server/share/nomos_legislation_mcp.py \
     "postgresql://nomos_search_shared:<password>@pgdev.dev-srv.jrc:5432/nomos-core"
   ```
   All tools should answer, and `semantic: True` should show while the worker runs.

## If something breaks

Run the Undo block at the end of `search_role_grants.sql`. It removes the policies and grants. Only disable row-level security if no other policies exist on `ops.jobs`.

## Answer

Done 27 Nov 2026, as `nomos-core`. Before: both roles present, row-level security off, no policies, no other role with grants on `ops.jobs`. After: row-level security on (not forced), the three `jobs_search_*` policies, the group can read the legislation tables and `ops`, cannot read job payloads, set a job's status, or use `params`/`eval`. `mcp_smoke.py` as the owner still passed (hybrid search through the worker), so the worker and apps are unaffected. Not done here: steps 4–5 as `nomos_search_shared` (the password is not in this repo); a colleague's `install.ps1` re-run is that test.
