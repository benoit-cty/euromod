-- Search-only access to the Nómos legislation database — part 1 of 2.
--
-- WHO RUNS THIS: a database administrator (it needs CREATEROLE; the database
-- owner login cannot create roles on JRC PostgreSQL DEV).
-- THEN: the database owner runs search_role_grants.sql, which gives the group
-- its permissions. Until that second file is run these roles can do nothing.
--
-- What it creates
--   nomos_search         a group with no login. It carries the permissions.
--   nomos_search_shared  one login shared by colleagues who use the Nómos
--                        legislation MCP server (mcp-server/share/). To give a
--                        person their own login later, create it the same way:
--                        CREATE ROLE <name> LOGIN PASSWORD '...' IN ROLE nomos_search;
--
-- What the group will be allowed to do (granted in part 2): read the
-- legislation tables, and ask the worker to turn a search query into a vector
-- (an 'encode' row in ops.jobs). It cannot read the parameter store, the review
-- queue or the evaluation data, start any other kind of job, or change a row.

-- Replace the password before running. Do not commit the real one.
CREATE ROLE nomos_search NOLOGIN;
CREATE ROLE nomos_search_shared LOGIN PASSWORD 'CHANGE-ME' IN ROLE nomos_search CONNECTION LIMIT 30;

-- Guard rails for a login several people share: a runaway query stops after
-- 30 s, a forgotten transaction after 60 s. One MCP call holds at most two
-- connections for a moment, so 30 connections is ample for a team.
ALTER ROLE nomos_search_shared SET statement_timeout = '30s';
ALTER ROLE nomos_search_shared SET idle_in_transaction_session_timeout = '60s';
ALTER ROLE nomos_search_shared SET lock_timeout = '5s';

-- Also needed, outside SQL: pg_hba.conf must let nomos_search_shared reach the
-- Nómos database (nomos-core on JRC PostgreSQL DEV) from the colleagues' machines.

-- To remove everything later (after the owner has run the "Undo" block at the
-- end of search_role_grants.sql):
--   DROP ROLE nomos_search_shared;
--   DROP ROLE nomos_search;
