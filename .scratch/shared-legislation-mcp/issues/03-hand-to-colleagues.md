# 03 — Hand the server to colleagues

Status: ready-for-human
Blocked by: 02

## Steps

1. **Send the files:** `mcp-server/share/nomos_legislation_mcp.py` and `mcp-server/share/README.md`, through a team channel or shared drive. Do not send the repo.
2. **Send the connection string separately and privately:**
   ```
   postgresql://nomos_search_shared:<password>@pgdev.dev-srv.jrc:5432/nomos-core
   ```
3. **Tell them what to expect:**
   - semantic search works while the Nómos worker VDI is on;
   - otherwise keyword search, with a warning;
   - their search text is stored in the job table.
4. **After a week, look at use:**
   ```sql
   SELECT date_trunc('day', submitted_at), count(*), avg(finished_at - submitted_at)
   FROM ops.jobs WHERE submitted_by = 'nomos_search_shared' GROUP BY 1 ORDER BY 1;
   ```
   Slow answers mean the worker's queue is busy.

## Answer
