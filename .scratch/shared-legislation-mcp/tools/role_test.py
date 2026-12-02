"""Permission test for the search-only role, on the LOCAL dev database only.

Creates nomos_search / nomos_search_shared on postgresql://jrc:jrc@localhost:5434/legislation
from Nomergon-worker/db/search_role_dba.sql and search_role_grants.sql, checks 35 things the
login may and may not do, drives the shared MCP server as that login (with a simulated worker
for the encode round trip), then drops everything it created. Never point it at the shared server.

Run from the repo root:
    .venv/bin/python .scratch/shared-legislation-mcp/tools/role_test.py mcp-server/share/nomos_legislation_mcp.py

Last run, 26 Nov 2026: 33/35 passed. The two others (params.parameters, params.review_queue)
cannot run locally because the dev database has no params schema.
"""
import asyncio
import json
import os
import secrets
import sys
import threading
import time

import psycopg
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ADMIN = "postgresql://jrc:jrc@localhost:5434/legislation"
PW = secrets.token_urlsafe(12)
USER_URL = f"postgresql://nomos_search_shared:{PW}@localhost:5434/legislation"
server_file = sys.argv[1]
dba_sql = open("Nomergon-worker/db/search_role_dba.sql").read().replace("'CHANGE-ME'", f"'{PW}'")
grants_sql = open("Nomergon-worker/db/search_role_grants.sql").read()
results = []
def check(name, ok, detail=""):
    results.append(ok); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))

def expect_error(conn, sql, needle, name):
    try:
        with conn.transaction():
            conn.execute(sql)
        check(name, False, "no error raised")
    except psycopg.Error as e:
        msg = str(e).splitlines()[0]
        check(name, needle in msg, msg[:110])

admin = psycopg.connect(ADMIN, autocommit=True)
rls_before = admin.execute("select relrowsecurity from pg_class where oid='ops.jobs'::regclass").fetchone()[0]
stop = threading.Event()
try:
    admin.execute(dba_sql)
    admin.execute(grants_sql)
    print("applied both scripts; RLS on ops.jobs before:", rls_before)
    admin.execute(grants_sql); check("grants script can be run twice", True)
    owner_job = admin.execute("insert into ops.jobs (job_type, payload) values ('encode', '{\"query\":\"owner\"}') returning id").fetchone()[0]

    u = psycopg.connect(USER_URL, autocommit=True)
    check("login works; statement_timeout from role", u.execute("show statement_timeout").fetchone()[0] == "30s")
    for t in ("jurisdictions", "instruments", "legal_units", "legal_unit_versions", "unit_texts", "chunks", "embeddings", "embedding_models"):
        u.execute(f"select count(*) from {t}")
    check("can read the 8 legislation tables", True)
    u.execute("select * from search_chunks('income tax', NULL::halfvec(1024), 1, NULL, NULL, NULL, 8, true)"); check("can run search_chunks()", True)
    u.execute("select jurisdiction_tree('ES')"); check("can run jurisdiction_tree()", True)
    u.execute("select worker_id, heartbeat_at from ops.workers"); check("can read worker heartbeat", True)
    jid = u.execute("insert into ops.jobs (job_type, payload, priority) values ('encode', '{\"query\":\"t\",\"model_id\":1}', 100) returning id").fetchone()[0]
    row = u.execute("select status, result, error from ops.jobs where id=%s", (jid,)).fetchone()
    check("can submit an encode job and read its status", row[0] == "queued")
    check("submitted_by is the login", admin.execute("select submitted_by from ops.jobs where id=%s", (jid,)).fetchone()[0] == "nomos_search_shared")
    u.execute("update ops.jobs set cancel_requested = true where id=%s and status='queued'", (jid,))
    check("can cancel its own job", admin.execute("select cancel_requested from ops.jobs where id=%s", (jid,)).fetchone()[0] is True)
    check("cannot see another login's job", u.execute("select count(*) from ops.jobs where id=%s", (owner_job,)).fetchone()[0] == 0)
    cur = u.execute("update ops.jobs set cancel_requested = true where id=%s", (owner_job,))
    check("cannot cancel another login's job", cur.rowcount == 0)
    expect_error(u, "insert into ops.jobs (job_type, payload) values ('workflow', '{}')", "row-level security", "cannot submit a workflow job")
    expect_error(u, "insert into ops.jobs (job_type, payload) values ('ingest', '{}')", "row-level security", "cannot submit an ingest job")
    expect_error(u, "insert into ops.jobs (job_type, payload, priority) values ('encode', '{}', 30000)", "row-level security", "cannot jump the queue with a huge priority")
    expect_error(u, "insert into ops.jobs (job_type, payload, status) values ('encode', '{}', 'succeeded')", "permission denied", "cannot set a job's status")
    expect_error(u, "insert into ops.jobs (job_type, payload, submitted_by) values ('encode', '{}', 'jrc')", "permission denied", "cannot submit as someone else")
    expect_error(u, f"update ops.jobs set status='succeeded' where id={jid}", "permission denied", "cannot change a job's status")
    expect_error(u, f"update ops.jobs set result='{{}}' where id={jid}", "permission denied", "cannot write a job's result")
    expect_error(u, "select payload from ops.jobs", "permission denied", "cannot read job payloads (others' queries)")
    expect_error(u, f"delete from ops.jobs where id={jid}", "permission denied", "cannot delete jobs")
    expect_error(u, "select count(*) from params.parameters", "permission denied", "cannot read the parameter store")
    expect_error(u, "select count(*) from params.review_queue", "permission denied", "cannot read the review queue")
    expect_error(u, "select count(*) from ops.job_events", "permission denied", "cannot read job logs")
    expect_error(u, "select count(*) from fetch_snapshots", "permission denied", "cannot read raw archives")
    expect_error(u, "update instruments set title = title", "permission denied", "cannot change legislation rows")
    expect_error(u, "delete from chunks", "permission denied", "cannot delete legislation rows")
    expect_error(u, "create table public.x (a int)", "permission denied", "cannot create tables")
    try:
        u.execute("select count(*) from eval.runs"); check("cannot read evaluation data", False)
    except psycopg.Error as e:
        check("cannot read evaluation data", "permission denied" in str(e) or "does not exist" in str(e), str(e).splitlines()[0][:80])
    u.close()

    # --- the MCP server itself, running as the restricted login
    async def call(s, name, args):
        res = await s.call_tool(name, args); text = res.content[0].text if res.content else ""
        return {"ERROR": text} if res.isError else json.loads(text)
    def fake_worker():
        w = psycopg.connect(ADMIN, autocommit=True)
        cols = w.execute("select column_name, data_type from information_schema.columns where table_schema='ops' and table_name='workers' and is_nullable='NO' and column_default is null").fetchall()
        vals = {c: ("mcp-role-test" if t == "text" else None) for c, t in cols}
        vals["worker_id"] = "mcp-role-test"
        names = list(vals)
        w.execute(f"insert into ops.workers ({', '.join(names)}, heartbeat_at) values ({', '.join(['%s'] * len(names))}, now())", [vals[n] if vals[n] is not None else "x" for n in names])
        vec = "[" + ",".join(["0.03125"] * 1024) + "]"
        while not stop.is_set():
            w.execute("update ops.workers set heartbeat_at = now() where worker_id='mcp-role-test'")
            w.execute("update ops.jobs set status='succeeded', result=%s::jsonb, finished_at=now() where job_type='encode' and status='queued' and submitted_by='nomos_search_shared' and not cancel_requested", (json.dumps({"halfvec": vec}),))
            time.sleep(0.05)
        w.close()
    async def mcp_run():
        params = StdioServerParameters(command=sys.executable, args=[server_file], env={**os.environ, "NOMOS_DATABASE_URL": USER_URL})
        async with stdio_client(params) as (r, wr):
            async with ClientSession(r, wr) as s:
                await s.initialize()
                ov = await call(s, "corpus_overview", {}); check("MCP corpus_overview as restricted login", "countries" in ov, str(ov)[:90])
                check("MCP reports semantic search unavailable (no worker)", ov.get("meaning_based_search_available") is False)
                fa = await call(s, "find_acts", {"country": "ES"}); check("MCP find_acts as restricted login", "acts" in fa, str(fa)[:80])
                ft = await call(s, "search_legislation", {"query": "income tax", "mode": "full_text"}); check("MCP full-text search as restricted login", ft.get("mode_used") == "full_text", str(ft)[:80])
                hy = await call(s, "search_legislation", {"query": "income tax", "country": "ES"})
                check("MCP hybrid falls back to keywords with a warning when no worker runs", hy.get("mode_used") == "full_text" and "warning" in hy, str(hy.get("warning"))[:70])
                ve = await call(s, "search_legislation", {"query": "income tax", "mode": "vector"}); check("MCP vector mode says clearly that no worker runs", "ERROR" in ve and "worker" in ve["ERROR"], str(ve)[:110])
                t = threading.Thread(target=fake_worker, daemon=True); t.start(); time.sleep(0.6)
                hy2 = await call(s, "search_legislation", {"query": "income tax", "country": "ES"})
                check("MCP hybrid search with a (simulated) worker: encode job round trip as restricted login", hy2.get("mode_used") == "hybrid" and "warning" not in hy2, str(hy2)[:120])
                stop.set(); t.join(timeout=3)
    asyncio.run(mcp_run())
finally:
    stop.set(); time.sleep(0.2)
    c = psycopg.connect(ADMIN, autocommit=True)
    for sql in ("delete from ops.jobs where submitted_by='nomos_search_shared' or payload->>'query'='owner'", "delete from ops.workers where worker_id='mcp-role-test'",
                "drop policy if exists jobs_search_read on ops.jobs", "drop policy if exists jobs_search_submit on ops.jobs", "drop policy if exists jobs_search_cancel on ops.jobs",
                "drop owned by nomos_search", "drop owned by nomos_search_shared", "drop role if exists nomos_search_shared", "drop role if exists nomos_search"):
        try: c.execute(sql)
        except psycopg.Error as e: print("cleanup:", sql[:50], "->", str(e).splitlines()[0][:90])
    if not rls_before: c.execute("alter table ops.jobs disable row level security")
    left = c.execute("select (select count(*) from pg_roles where rolname like 'nomos_search%'), (select count(*) from pg_policies where tablename='jobs' and schemaname='ops'), (select relrowsecurity from pg_class where oid='ops.jobs'::regclass)").fetchone()
    print("after cleanup -> roles left:", left[0], "| policies on ops.jobs:", left[1], "| RLS on:", left[2])
print(f"\n{sum(results)}/{len(results)} checks passed")
