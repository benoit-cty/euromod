-- Nomergon: the job table that is the only channel between the workstation
-- (validation UI, developer CLIs, MCP server) and the worker. ADR 0004.
--
-- Applied idempotently by `nomergon init-db` and by the worker at startup; also
-- mounted into the dev stack's docker-entrypoint-initdb.d. Roles, grants and
-- row-level security live in roles.sql (they name cluster-level roles).

CREATE SCHEMA IF NOT EXISTS ops;

-- One row per job. The UI inserts, the worker claims and completes.
--   priority: higher first; the `encode` lane uses 100, everything else 0
--   status:   queued -> running -> succeeded | failed | cancelled
--   payload:  structured per job_type (validated by the worker, see
--             nomergon/jobs.py); the UI only ever describes a job
--   progress: the latest `@progress {json}` line the subprocess printed
--   result:   job-type specific (encode: {"halfvec": "[...]"}; impact: the
--             report; workflow: {"item_ids": [...]}; chat: the answer, its
--             verified quotes, sources, web results and discoveries)
CREATE TABLE IF NOT EXISTS ops.jobs (
    id               bigserial PRIMARY KEY,
    job_type         text NOT NULL CHECK (job_type IN (
                         'workflow', 'ingest', 'embed', 'translate', 'translate-params',
                         'encode', 'eval', 'draft-golden', 'impact', 'chat')),
    payload          jsonb NOT NULL DEFAULT '{}'::jsonb,
    priority         smallint NOT NULL DEFAULT 0,
    status           text NOT NULL DEFAULT 'queued' CHECK (status IN (
                         'queued', 'running', 'succeeded', 'failed', 'cancelled')),
    submitted_by     text NOT NULL DEFAULT current_user,
    submitted_at     timestamptz NOT NULL DEFAULT now(),
    started_at       timestamptz,
    finished_at      timestamptz,
    worker_id        text,
    cancel_requested boolean NOT NULL DEFAULT false,
    progress         jsonb,
    result           jsonb,
    error            text
);
-- CREATE TABLE IF NOT EXISTS leaves an existing table's CHECK as it was: widen
-- the job-type list of a database created before a type existed. A no-op once
-- the list is current, so a worker that does not own the table (nomos_admin
-- does, in a shared deployment) still starts; the admin applies this file
-- once after an upgrade. The three lists here are the job types of
-- nomergon/jobs.py (JOB_SPECS); tests/test_job_specs.py keeps them equal.
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid = 'ops.jobs'::regclass AND conname = 'jobs_job_type_check'
      AND (SELECT bool_and(pg_get_constraintdef(oid) LIKE '%''' || t || '''%')
           FROM unnest(ARRAY[
               'workflow', 'ingest', 'embed', 'translate', 'translate-params',
               'encode', 'eval', 'draft-golden', 'impact', 'chat']) AS t)
  ) THEN
    ALTER TABLE ops.jobs DROP CONSTRAINT IF EXISTS jobs_job_type_check;
    ALTER TABLE ops.jobs ADD CONSTRAINT jobs_job_type_check CHECK (job_type IN (
        'workflow', 'ingest', 'embed', 'translate', 'translate-params',
        'encode', 'eval', 'draft-golden', 'impact', 'chat'));
  END IF;
END $$;
CREATE INDEX IF NOT EXISTS jobs_queued_idx ON ops.jobs (priority DESC, id) WHERE status = 'queued';
CREATE INDEX IF NOT EXISTS jobs_submitted_idx ON ops.jobs (submitted_by, submitted_at DESC);
CREATE INDEX IF NOT EXISTS jobs_running_idx ON ops.jobs (worker_id) WHERE status = 'running';

-- Log lines and progress events, appended by the worker, polled by the UI
-- (`WHERE job_id = $1 AND id > $last ORDER BY id`). stream: stdout | stderr |
-- system (worker-side notes: started, killed, exit code) | progress (`data`
-- holds the parsed JSON, `line` the raw text). Pruned after 30 days.
CREATE TABLE IF NOT EXISTS ops.job_events (
    id       bigserial PRIMARY KEY,
    job_id   bigint NOT NULL REFERENCES ops.jobs(id) ON DELETE CASCADE,
    at       timestamptz NOT NULL DEFAULT now(),
    stream   text NOT NULL CHECK (stream IN ('stdout', 'stderr', 'system', 'progress')),
    line     text NOT NULL,
    data     jsonb
);
CREATE INDEX IF NOT EXISTS job_events_job_idx ON ops.job_events (job_id, id);
-- The 30-day prune deletes by age; keep it an index range scan, not a table walk.
CREATE INDEX IF NOT EXISTS job_events_at_idx ON ops.job_events (at);

-- Heartbeat. One row per worker process; a `running` job whose worker's
-- heartbeat is stale is marked failed at the next worker start (no requeue).
CREATE TABLE IF NOT EXISTS ops.workers (
    worker_id      text PRIMARY KEY,
    hostname       text NOT NULL,
    started_at     timestamptz NOT NULL DEFAULT now(),
    heartbeat_at   timestamptz NOT NULL DEFAULT now(),
    current_job_id bigint,
    device         text,                  -- 'cuda:NVIDIA GeForce ...' | 'cpu'
    version        text
);

-- The models the worker is configured to serve (WORKER_MODELS), published at
-- startup. The UI's model picker reads this and offers nothing else.
CREATE TABLE IF NOT EXISTS ops.worker_models (
    model        text PRIMARY KEY,           -- provider-prefixed: 'jrc/mistral-small-3.2'
    kind         text NOT NULL CHECK (kind IN ('llm', 'embedding')),
    is_default   boolean NOT NULL DEFAULT false,
    published_by text NOT NULL,              -- worker_id
    published_at timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------- LLM settings ----
-- The LLM connection settings an analyst may change from the apps' settings
-- dialog while everything runs: which models are the default and the roles'
-- models, which models the pickers offer, and the address and routing of an
-- OpenAI-compatible endpoint. The worker reads this table every poll and lays
-- it over its .env for each new job (nomergon/settings.py apply_overrides).
-- Never a key: API keys, the built-in providers' addresses and the worker's
-- own settings stay in the worker's .env (ADR 0004), and an endpoint whose key
-- is in the .env keeps the .env's address, so a key is never sent elsewhere.
-- Written only through ops.set_llm_settings (one transaction, every change
-- appended to ops.llm_setting_changes under session_user).
CREATE TABLE IF NOT EXISTS ops.llm_settings (
    key     text PRIMARY KEY,
    value   text NOT NULL,
    set_by  text NOT NULL DEFAULT session_user,
    set_at  timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS ops.llm_setting_changes (
    id          bigserial PRIMARY KEY,
    key         text NOT NULL,
    old_value   text,
    new_value   text,               -- NULL: back to the worker's .env
    changed_by  text NOT NULL DEFAULT session_user,
    changed_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS llm_setting_changes_at_idx ON ops.llm_setting_changes (changed_at DESC);

-- What the worker publishes for the dialog: per model, why it cannot be called
-- (a missing key, an undeclared prefix; NULL = callable), and per worker the
-- LLM settings of its .env (the allow-listed keys only, addresses without a
-- password), the endpoints whose key it holds and the app settings it ignores.
-- Added by a guarded ALTER so the file stays a no-op once current.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'ops' AND table_name = 'worker_models' AND column_name = 'problem') THEN
    ALTER TABLE ops.worker_models ADD COLUMN problem text;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'ops' AND table_name = 'workers' AND column_name = 'llm_settings') THEN
    ALTER TABLE ops.workers ADD COLUMN llm_settings jsonb;
  END IF;
END $$;

-- The functions are (re)created only when their version comment differs, so a
-- worker that does not own them still starts; bump the version with the body.
-- nomergon/settings.py override_problem mirrors ops.llm_setting_problem, and
-- tests/test_db_smoke.py compares the two.
DO $do$
BEGIN
  IF coalesce(obj_description(to_regprocedure('ops.set_llm_settings(jsonb)'), 'pg_proc'), '')
       = 'nomergon llm settings v1' THEN
    RETURN;
  END IF;

  -- NULL when `p_value` may be stored under `p_key` (NULL value = remove), else why not.
  CREATE OR REPLACE FUNCTION ops.llm_setting_problem(p_key text, p_value text)
  RETURNS text LANGUAGE plpgsql IMMUTABLE AS $fn$
  DECLARE
    model_re constant text := '^[a-z][a-z0-9_]*/[^[:space:],]+$';
    endpoint text;
    item text;
  BEGIN
    IF p_value IS NOT NULL AND p_value ~ '[[:cntrl:]]' THEN
      RETURN format('%s: no line breaks or control characters', p_key);
    END IF;
    IF p_value IS NOT NULL AND length(p_value) > 2000 THEN
      RETURN format('%s: at most 2000 characters', p_key);
    END IF;
    IF p_key IN ('WORKFLOW_MODEL', 'WORKFLOW_CRITIQUE_MODEL', 'EVAL_CRITIQUE_MODEL',
                 'EVAL_BUILDER_MODEL', 'EUROMOD_TRANSLATE_MODEL') THEN
      IF p_value IS NULL OR p_value ~ model_re THEN
        RETURN NULL;
      END IF;
      RETURN format('%s is one model, "<provider>/<model>", not %s', p_key, p_value);
    END IF;
    IF p_key = 'WORKER_MODELS' THEN
      FOREACH item IN ARRAY coalesce(string_to_array(p_value, ','), '{}') LOOP
        IF btrim(item) <> '' AND btrim(item) !~ model_re THEN
          RETURN format('WORKER_MODELS: %s is not "<provider>/<model>"', btrim(item));
        END IF;
      END LOOP;
      RETURN NULL;
    END IF;
    endpoint := substring(p_key FROM '^([A-Z][A-Z0-9_]*)_LLM_(?:BASE_URL|RESPONSES_MODELS|MAX_RETRIES)$');
    IF endpoint IS NULL THEN
      RETURN format('%s cannot be set from the app: API keys and the worker''s own settings stay in its .env', p_key);
    END IF;
    IF lower(endpoint) IN ('anthropic', 'openai', 'azure_openai', 'openrouter', 'together', 'mock') THEN
      RETURN format('%s/ is a built-in provider, not an endpoint', lower(endpoint));
    END IF;
    IF p_value IS NULL THEN
      RETURN NULL;
    END IF;
    IF p_key LIKE '%\_LLM\_BASE\_URL' AND p_value !~ '^https?://[^[:space:]@/]+(/[^[:space:]@]*)?$' THEN
      RETURN format('%s is an http(s) address with no user or password in it', p_key);
    END IF;
    IF p_key LIKE '%\_LLM\_MAX\_RETRIES' AND p_value !~ '^[0-9]{1,3}$' THEN
      RETURN format('%s is a whole number (0-999)', p_key);
    END IF;
    RETURN NULL;
  END
  $fn$;

  -- Apply {key: value | null} in one transaction; null or '' removes the key
  -- (the worker's .env applies again). Refuses the whole set if one is invalid.
  -- Returns the settings as they now are.
  CREATE OR REPLACE FUNCTION ops.set_llm_settings(p_changes jsonb)
  RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = ops, pg_temp AS $fn$
  DECLARE
    k text;
    v jsonb;
    val text;
    old text;
    problem text;
  BEGIN
    IF jsonb_typeof(p_changes) IS DISTINCT FROM 'object' THEN
      RAISE EXCEPTION 'LLM settings: expected {"SETTING": "value" | null}';
    END IF;
    FOR k, v IN SELECT * FROM jsonb_each(p_changes) LOOP
      IF jsonb_typeof(v) NOT IN ('string', 'null') THEN
        RAISE EXCEPTION 'LLM settings: % must be text or null', k;
      END IF;
      val := nullif(btrim(v #>> '{}'), '');
      problem := ops.llm_setting_problem(k, val);
      IF problem IS NOT NULL THEN
        RAISE EXCEPTION 'LLM settings not saved: %', problem;
      END IF;
      SELECT s.value INTO old FROM ops.llm_settings s WHERE s.key = k FOR UPDATE;
      CONTINUE WHEN old IS NOT DISTINCT FROM val;
      IF val IS NULL THEN
        DELETE FROM ops.llm_settings WHERE key = k;
      ELSE
        INSERT INTO ops.llm_settings (key, value, set_by, set_at)
        VALUES (k, val, session_user, now())
        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, set_by = EXCLUDED.set_by, set_at = EXCLUDED.set_at;
      END IF;
      INSERT INTO ops.llm_setting_changes (key, old_value, new_value, changed_by)
      VALUES (k, old, val, session_user);
    END LOOP;
    RETURN coalesce((SELECT jsonb_object_agg(key, value) FROM ops.llm_settings), '{}'::jsonb);
  END
  $fn$;

  REVOKE ALL ON FUNCTION ops.set_llm_settings(jsonb) FROM PUBLIC;
  COMMENT ON FUNCTION ops.set_llm_settings(jsonb) IS 'nomergon llm settings v1';
END $do$;
