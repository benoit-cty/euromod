-- Search-only access to the Nómos legislation database — part 2 of 2.
--
-- WHO RUNS THIS: the owner of the Nómos tables (nomos-core on JRC PostgreSQL
-- DEV, jrc on the dev stack), connected to the Nómos database, AFTER a database
-- administrator has created the nomos_search group (search_role_dba.sql).
-- Safe to run again: every statement is idempotent.
--
-- The group gets exactly what the shared MCP server (mcp-server/share/) uses:
--   1. read the legislation corpus;
--   2. see whether a worker is alive;
--   3. submit an 'encode' job (the worker turns a search query into a vector),
--      read that job's result, and cancel it.
-- Nothing in params, eval or the rest of ops is granted.

BEGIN;

-- 1. The legislation corpus, read-only. search_chunks() runs with the caller's
--    rights, so the caller needs SELECT on the tables it reads. Schema public
--    is usable by every role by PostgreSQL's default; if your server revoked
--    that, its owner must also run: GRANT USAGE ON SCHEMA public TO nomos_search;
GRANT SELECT ON
    jurisdictions, instruments, legal_units, legal_unit_versions,
    unit_texts, chunks, embeddings, embedding_models
TO nomos_search;

-- 2. Worker liveness: two columns, not the worker's settings.
GRANT USAGE ON SCHEMA ops TO nomos_search;
GRANT SELECT (worker_id, heartbeat_at) ON ops.workers TO nomos_search;

-- 3. The job table, by column. The group can set a job's type, payload and
--    priority and nothing else: status, result, worker and submitter keep
--    their defaults (queued, CURRENT_USER). It cannot read payloads, so
--    people sharing the login do not see each other's query text.
GRANT SELECT (id, job_type, status, result, error, submitted_by, submitted_at) ON ops.jobs TO nomos_search;
GRANT INSERT (job_type, payload, priority) ON ops.jobs TO nomos_search;
GRANT UPDATE (cancel_requested) ON ops.jobs TO nomos_search;
GRANT USAGE ON SEQUENCE ops.jobs_id_seq TO nomos_search;

--    Row-level security narrows those column rights to 'encode' jobs the login
--    submitted itself. The table's owner and superusers are not subject to it,
--    so the worker and the apps, which connect as the owner, are unaffected.
--    (roles.sql enables the same switch and adds its own policies for
--    nomos_worker and nomos_reviewer; policies for different roles coexist.)
ALTER TABLE ops.jobs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS jobs_search_read ON ops.jobs;
CREATE POLICY jobs_search_read ON ops.jobs FOR SELECT TO nomos_search
    USING (submitted_by = current_user);

DROP POLICY IF EXISTS jobs_search_submit ON ops.jobs;
CREATE POLICY jobs_search_submit ON ops.jobs FOR INSERT TO nomos_search
    WITH CHECK (
        job_type = 'encode'
        AND submitted_by = current_user
        AND status = 'queued'
        AND worker_id IS NULL
        AND priority BETWEEN 0 AND 100
        AND length(payload::text) <= 20000
    );

DROP POLICY IF EXISTS jobs_search_cancel ON ops.jobs;
CREATE POLICY jobs_search_cancel ON ops.jobs FOR UPDATE TO nomos_search
    USING (submitted_by = current_user AND job_type = 'encode')
    WITH CHECK (submitted_by = current_user AND job_type = 'encode');

COMMIT;

-- ---------------------------------------------------------------------------
-- Check it, connected as nomos_search_shared:
--   SELECT count(*) FROM chunks;                         -- a number
--   SELECT count(*) FROM params.parameters;              -- ERROR: permission denied for schema params
--   INSERT INTO ops.jobs (job_type, payload) VALUES ('workflow', '{}');
--                                                        -- ERROR: new row violates row-level security policy
--   INSERT INTO ops.jobs (job_type, payload, priority)
--     VALUES ('encode', '{"query": "test", "model_id": 1}', 100) RETURNING id, status;   -- a row, 'queued'
--
-- ---------------------------------------------------------------------------
-- Undo (as the owner), before a DBA drops the roles:
--   DROP POLICY IF EXISTS jobs_search_read   ON ops.jobs;
--   DROP POLICY IF EXISTS jobs_search_submit ON ops.jobs;
--   DROP POLICY IF EXISTS jobs_search_cancel ON ops.jobs;
--   REVOKE ALL ON ops.jobs, ops.workers FROM nomos_search;
--   REVOKE ALL ON SEQUENCE ops.jobs_id_seq FROM nomos_search;
--   REVOKE ALL ON jurisdictions, instruments, legal_units, legal_unit_versions,
--                 unit_texts, chunks, embeddings, embedding_models FROM nomos_search;
--   REVOKE USAGE ON SCHEMA ops FROM nomos_search;
--   -- Only if no other role relies on policies on ops.jobs (roles.sql not applied):
--   -- ALTER TABLE ops.jobs DISABLE ROW LEVEL SECURITY;
