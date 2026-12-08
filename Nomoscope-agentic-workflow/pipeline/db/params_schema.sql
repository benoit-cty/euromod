-- ============================================================================
-- EUROMOD parameter store — "params" schema in the legislation DB (port 5434)
-- ============================================================================
-- Implements Param_Schema/08_schema-proposal-for-validation.md §10:
--   parameters, model_values, parameter_usage, proposals, references,
--   extraction_runs, review_decisions.
-- ("references" is a reserved SQL keyword, so that table is named
--  proposal_references.)
--
-- Data ownership follows the doc's stages:
--   Stage A (received)      -> parameters, model_values, parameter_usage.
--     Ingested from extracted_parameters/enriched/<CC>.enriched.json and
--     treated as read-only source data: re-ingest replaces. Two overlays
--     write metadata back on top after every ingest: the curation YAML
--     (curate-params) and the analyst's UI edits (parameter_edits, ADR 0005).
--   Stage B (deterministic) -> normalized columns on those tables
--     (value_numeric, value_kind, model_release, system_year, parsed
--     model_address parts). Raw received fields are always preserved.
--   Stage C (agent)         -> extraction_runs, proposals, proposal_references.
--     One extraction_runs row per (country, parameter, as_of) pipeline run;
--     phoenix_trace_id links it to the full agent trace in Phoenix
--     (http://localhost:6006), which shares this Postgres instance.
--   Stage D (human)         -> review_decisions, append-only. The validation
--     UI writes here on every Accept/Reject/Edit through
--     params.decide_review_item(), which writes the audit row and the queue
--     item in one transaction: a decision that never reached the audit log
--     never looks accepted. There is no local copy.
--
-- Applied idempotently by `nomoscope-workflow init-param-db`.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS params;

-- ----------------------------------------------------------------------------
-- parameters — one row per exported EUROMOD constant (received + normalized)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.parameters (
    id                      bigserial PRIMARY KEY,
    country                 text NOT NULL,             -- received information.country
    model_target            text NOT NULL UNIQUE,      -- canonical id: euromod://FR/tinkt_fr/def_const/$tin_upthres1
    parameter_key           text,                      -- received information.parameter_id (export >= 0.2.0): 'FR:tinkt_fr:def_const:$tin_upthres1'
    -- Stage B: structured model_address parsed from model_target (doc §4)
    policy                  text,                      -- 'tinkt_fr'
    function                text,                      -- 'def_const'
    name                    text,                      -- '$tin_upthres1'
    spine_order             text,
    value_type              text NOT NULL,             -- 'scalar' throughout the FR export
    unit                    text,                      -- received; corrected by curate-params and by UI edits (parameter_edits)
    unit_structured         jsonb,                     -- Stage B convenience view {quantity,currency,period,euromod_suffix}
    label                   jsonb,                     -- language-keyed, as received
    short_label             jsonb,
    description             jsonb,
    explanation             jsonb,
    classification          jsonb,                     -- received enrichment {category,confidence,reason,classifier}
    coicop                  jsonb,                     -- {code,label,version,param_type}: 227 consumption-tax parameters
    last_confirmed_valid_on date,
    enrichment_lineage      jsonb,                     -- received enrichment provenance
    parameter_group         jsonb,                     -- optional display hint (doc §7); EUROMOD-team-validated only
    -- Curated, NOT in the EUROMOD export (the ingest upsert never touches it,
    -- so a hand-set value survives re-ingest). 'income_year' = system year is
    -- the income year and the enacting finance act is published the following
    -- year (FR income tax family); retrieval and critique shift accordingly.
    -- Set from the versioned overlay, NOT by hand (a hand-run UPDATE is lost on
    -- `docker compose down -v` and invisible to review):
    --   uv run nomoscope-workflow curate-params curation/<CC>.curation.yaml
    temporal_basis          text NOT NULL DEFAULT 'in_force'
                            CHECK (temporal_basis IN ('in_force', 'income_year', 'start_of_year')),
    source_file             text NOT NULL,             -- provenance of the ingest
    ingested_at             timestamptz NOT NULL DEFAULT now()
);
-- Additive migration for databases created before export 0.2.0 support
-- (CREATE TABLE IF NOT EXISTS does not add columns to an existing table).
ALTER TABLE params.parameters ADD COLUMN IF NOT EXISTS parameter_key text;
ALTER TABLE params.parameters ADD COLUMN IF NOT EXISTS temporal_basis text NOT NULL DEFAULT 'in_force';
-- 'start_of_year' (Nov 2026): EUROMOD Y holds the value in force in Y-1.
ALTER TABLE params.parameters DROP CONSTRAINT IF EXISTS parameters_temporal_basis_check;
ALTER TABLE params.parameters ADD CONSTRAINT parameters_temporal_basis_check
    CHECK (temporal_basis IN ('in_force', 'income_year', 'start_of_year'));
CREATE INDEX IF NOT EXISTS parameters_country_idx ON params.parameters (country);
CREATE INDEX IF NOT EXISTS parameters_policy_idx  ON params.parameters (country, policy);
CREATE UNIQUE INDEX IF NOT EXISTS parameters_key_idx ON params.parameters (parameter_key)
    WHERE parameter_key IS NOT NULL;

-- ----------------------------------------------------------------------------
-- parameter_groups — received group definitions (export >= 0.2.0; doc §7).
-- Display/retrieval hints validated by the EUROMOD team; components reference
-- parameters by their received parameter_key.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.parameter_groups (
    id          bigserial PRIMARY KEY,
    group_id    text NOT NULL UNIQUE,      -- 'FR:tscse_fr:sched_schedule'
    country     text NOT NULL,
    kind        text,                      -- 'bracket_schedule', ...
    policy      text,
    instances   jsonb NOT NULL DEFAULT '[]',
    components  jsonb NOT NULL DEFAULT '[]',  -- [{parameter_id, role, band_index}, ...]
    source_file text NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- model_values — received values[] history. NEVER overwritten by proposals
-- (doc §5): the agent writes to proposals, the reviewer decides.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.model_values (
    id                    bigserial PRIMARY KEY,
    parameter_id          bigint NOT NULL REFERENCES params.parameters(id) ON DELETE CASCADE,
    seq                   integer NOT NULL,            -- position in the received values[] array
    -- received value, verbatim (jsonb preserves number vs string): 11496 | "n/a" | "$PSS * 4"
    value_raw             jsonb NOT NULL,
    -- Stage B normalization (doc §6): null means "no normalized scalar", not zero
    value_numeric         double precision,
    value_kind            text NOT NULL CHECK (value_kind IN ('numeric','n_a','expression')),
    raw_euromod_value     text,                        -- lineage.model_answer: '11496#y', '1801.80#m'
    model_release         text,                        -- Stage B: 'J2.19' parsed from lineage.model
    system_year           integer,                     -- Stage B: only for single-year model intervals
    valid_from            date NOT NULL,               -- model applicability interval, NOT a legal date (doc §5)
    valid_to              date,
    legal_status          text,
    source_type           text,                        -- 'national_team' here routes around the pipeline
    official_journal_date date,
    received_references   jsonb NOT NULL DEFAULT '[]',
    lineage               jsonb NOT NULL DEFAULT '{}', -- received lineage, verbatim
    UNIQUE (parameter_id, seq)
);
CREATE INDEX IF NOT EXISTS model_values_param_idx ON params.model_values (parameter_id, valid_from);

-- ----------------------------------------------------------------------------
-- parameter_usage — received usage graph, stored separately (doc §9 option 2)
-- so agent/UI payloads stay compact. One row per edge.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.parameter_usage (
    id                bigserial PRIMARY KEY,
    parameter_id      bigint NOT NULL REFERENCES params.parameters(id) ON DELETE CASCADE,
    relation          text NOT NULL CHECK (relation IN ('defined_in','used_by')),
    policy            text NOT NULL,
    function          text NOT NULL,
    function_comment  text,
    group_name        text,                    -- defined_in rows
    used_in_parameter text,                    -- used_by rows: the consuming parameter's name
    systems           text[] NOT NULL DEFAULT '{}',
    source            text                     -- e.g. 'spine'
);
CREATE INDEX IF NOT EXISTS parameter_usage_param_idx ON params.parameter_usage (parameter_id);

-- ----------------------------------------------------------------------------
-- parameter_texts — derived language renderings of received label/description
-- fields (Stage B enrichment; see Param_Schema/openfisca_france_usage.md §5).
-- The received jsonb on params.parameters stays untouched; rows here carry
-- provenance. Retrieval prefers the law-language rendering when present so
-- the FTS leg of hybrid search stops being cross-language.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.parameter_texts (
    id           bigserial PRIMARY KEY,
    parameter_id bigint NOT NULL REFERENCES params.parameters(id) ON DELETE CASCADE,
    lang         text NOT NULL,               -- BCP-47 primary tag: 'fr','nl',...
    field        text NOT NULL CHECK (field IN ('label','short_label','description')),
    content      text NOT NULL,
    origin       text NOT NULL CHECK (origin IN ('machine_translation','openfisca','manual')),
    engine       text,                        -- provider-prefixed model for machine_translation
    created_at   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (parameter_id, lang, field, origin)
);
CREATE INDEX IF NOT EXISTS parameter_texts_param_idx ON params.parameter_texts (parameter_id, lang);

-- ----------------------------------------------------------------------------
-- external_* — curated external parameter corpora (OpenFisca country packages
-- and compatible sources; see Param_Schema/openfisca_france_usage.md).
-- Stored under their own corpus-native identity: NO mapping to EUROMOD is
-- required at ingest time. parameter_links carries the sparse, human-validated
-- mapping and is initially empty.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.external_corpora (
    id          bigserial PRIMARY KEY,
    kind        text NOT NULL,                  -- 'openfisca'
    country     text NOT NULL,
    repo_url    text,
    commit_sha  text,                           -- pinned for reproducibility
    license     text,
    ingested_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (kind, country)
);

CREATE TABLE IF NOT EXISTS params.external_parameters (
    id          bigserial PRIMARY KEY,
    corpus_id   bigint NOT NULL REFERENCES params.external_corpora(id) ON DELETE CASCADE,
    path        text NOT NULL,                  -- dotted corpus path: 'impot_revenu.bareme_ir_depuis_1945.bareme'
    value_kind  text NOT NULL CHECK (value_kind IN ('scalar','bracket_schedule')),
    description text,
    short_label text,
    unit        text,
    metadata    jsonb NOT NULL DEFAULT '{}',    -- received metadata minus reference (stored relationally)
    UNIQUE (corpus_id, path)
);

-- One row per (component, date): scalars use component 'value'; scales store
-- each band part separately ('brackets[2].rate'), which is exactly the grain
-- EUROMOD scalar constants are matched against (value-fingerprint matching).
CREATE TABLE IF NOT EXISTS params.external_values (
    id                    bigserial PRIMARY KEY,
    external_parameter_id bigint NOT NULL REFERENCES params.external_parameters(id) ON DELETE CASCADE,
    component             text NOT NULL DEFAULT 'value',
    valid_from            date NOT NULL,
    value_numeric         double precision,     -- NULL = expired/no scalar
    value_raw             jsonb,
    UNIQUE (external_parameter_id, component, valid_from)
);
CREATE INDEX IF NOT EXISTS external_values_numeric_idx ON params.external_values (value_numeric)
    WHERE value_numeric IS NOT NULL;            -- fingerprint-matching probe

CREATE TABLE IF NOT EXISTS params.external_references (
    id                    bigserial PRIMARY KEY,
    external_parameter_id bigint NOT NULL REFERENCES params.external_parameters(id) ON DELETE CASCADE,
    valid_from            date,                 -- NULL for undated references
    title                 text,
    href                  text,
    national_id           text,                 -- LEGIARTI/JORFTEXT/... parsed from href
    official_journal_date text                  -- raw; occasionally lists several dates
);
CREATE INDEX IF NOT EXISTS external_references_natid_idx ON params.external_references (national_id)
    WHERE national_id IS NOT NULL;

-- Sparse EUROMOD <-> external mapping. Automated methods only ever suggest;
-- a row counts as validated once validated_by is set.
CREATE TABLE IF NOT EXISTS params.parameter_links (
    id                    bigserial PRIMARY KEY,
    parameter_id          bigint NOT NULL REFERENCES params.parameters(id) ON DELETE CASCADE,
    external_parameter_id bigint NOT NULL REFERENCES params.external_parameters(id) ON DELETE CASCADE,
    component             text NOT NULL DEFAULT 'value',  -- external component matched
    match_method          text NOT NULL CHECK (match_method IN
                            ('manual','fingerprint','structure','embedding_suggested','llm_suggested')),
    score                 real,
    validated_by          text,
    validated_at          timestamptz,
    created_at            timestamptz NOT NULL DEFAULT now(),
    UNIQUE (parameter_id, external_parameter_id, component)
);
-- euromod_value = factor * external_value. Most links are plain identities
-- (factor 1); EUROMOD also stores derived constants ($tsc_group2_lim is three
-- times the monthly PSS), and those only line up with a scale recorded here.
ALTER TABLE params.parameter_links ADD COLUMN IF NOT EXISTS factor double precision NOT NULL DEFAULT 1;
-- Year offset applied to the EUROMOD system year to reach the external
-- corpus's date key (OpenFisca dates income-tax parameters by income year).
-- Diagnostic only: expected values are derived from temporal_basis, never
-- from this column.
ALTER TABLE params.parameter_links ADD COLUMN IF NOT EXISTS year_offset smallint NOT NULL DEFAULT 0;
ALTER TABLE params.parameter_links ADD COLUMN IF NOT EXISTS note text;

-- ----------------------------------------------------------------------------
-- extraction_runs — one row per agentic pipeline run for one
-- (country, parameter, as_of). phoenix_trace_id is the OTel trace id
-- (32 hex chars) of the run's root span: the link from a proposal to the
-- full agent process (frame -> retrieve -> propose -> critique -> diff)
-- in Phoenix. NULL when tracing was disabled or Phoenix was down.
-- Soft link: `docker compose down -v` wipes Phoenix traces but not the
-- durable evidence (supporting extract + chunk id on proposal_references).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.extraction_runs (
    id               bigserial PRIMARY KEY,
    run_id           text NOT NULL UNIQUE,       -- pipeline run id: '2026-07-15T10:02Z#fr-a1b2c3'
    parameter_id     bigint REFERENCES params.parameters(id),  -- NULL if the target isn't ingested
    country          text NOT NULL,
    model_target     text NOT NULL,
    as_of            date NOT NULL,
    model            text NOT NULL,              -- provider-prefixed: 'anthropic/...', 'mock/extractor'
    critique_model   text,
    prompt_version   text,
    agent_version    text,
    phoenix_project  text,
    phoenix_trace_id text,                       -- lower-case 32-hex OTel trace id
    routing          text,                       -- unchanged|changed|new|not_found|national_team_source|derived
    critique_verdict text,                       -- pass|fail
    item_id          text,                       -- params.review_queue.item_id
    retrieval_trace  jsonb,                      -- chunk ids/scores, content stripped
    started_at       timestamptz NOT NULL,
    finished_at      timestamptz
);
CREATE INDEX IF NOT EXISTS extraction_runs_target_idx ON params.extraction_runs (model_target, as_of);
CREATE INDEX IF NOT EXISTS extraction_runs_trace_idx  ON params.extraction_runs (phoenix_trace_id)
    WHERE phoenix_trace_id IS NOT NULL;

-- ----------------------------------------------------------------------------
-- proposals — agent-generated candidate values (Stage C). A proposal never
-- touches model_values; proposed_value NULL = the agent abstained.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.proposals (
    id                     bigserial PRIMARY KEY,
    proposal_id            text NOT NULL UNIQUE,   -- '<run_id>/<item_id>'
    run_pk                 bigint NOT NULL REFERENCES params.extraction_runs(id) ON DELETE CASCADE,
    parameter_id           bigint REFERENCES params.parameters(id),
    model_target           text NOT NULL,
    proposed_value         jsonb,                  -- scalar | bracket list | bool | string
    proposed_value_numeric double precision,       -- normalized scalar when applicable
    effective_from         date,                   -- LEGAL dates, only when the source establishes them (doc §5)
    effective_to           date,
    legal_status           text,                   -- doc §8 lifecycle vocabulary
    source_class           text NOT NULL,          -- legislation|administrative_guidance|official_statistics|national_team|other
    official_journal_date  date,
    confidence             real,
    reasoning              text,                   -- agent's own account; evidence lives in proposal_references
    created_at             timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS proposals_target_idx ON params.proposals (model_target);
CREATE INDEX IF NOT EXISTS proposals_param_idx  ON params.proposals (parameter_id)
    WHERE parameter_id IS NOT NULL;

-- ----------------------------------------------------------------------------
-- proposal_references — evidence attached to a proposal (doc §8: "references").
-- The per-run evidence history: the review queue keeps only the latest run of
-- a parameter-year, these rows keep what every run cited.
-- For legislation-sourced proposals the anti-hallucination rule is mechanical:
-- supporting_extract occurs character-for-character in the cited chunk
-- (public.chunks.id = jrc_chunk_id), offsets into unit_texts.content.
-- jrc_chunk_id is a soft reference; retention of cited chunks is enforced by
-- public.citation_registry, not by an FK here.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.proposal_references (
    id                 bigserial PRIMARY KEY,
    proposal_pk        bigint NOT NULL REFERENCES params.proposals(id) ON DELETE CASCADE,
    title              text NOT NULL,             -- canonical citation: 'CGI, art. 197'
    href               text,
    legal_unit_ref     text,
    jrc_chunk_id       uuid,                      -- public.chunks.id (a.k.a. jrc_database_id)
    supporting_extract text,
    extract_start      integer,                   -- offsets into unit_texts.content
    extract_end        integer,
    reviewer_note      text
);
CREATE INDEX IF NOT EXISTS proposal_references_proposal_idx ON params.proposal_references (proposal_pk);

-- ----------------------------------------------------------------------------
-- review_decisions — Stage D, append-only and the system of record for human
-- decisions. Rows are only ever inserted; an empty set for a proposal means
-- "pending". Columns carry the whole audit entry the UI produces, including the
-- reviewer's edits, because this log is future training/validation data.
-- The UI's decision fails outright if this insert does (decide_review_item),
-- so the table is never behind what the queue shows. It is the only copy.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.review_decisions (
    id          bigserial PRIMARY KEY,
    proposal_pk bigint REFERENCES params.proposals(id),
    item_id     text,                             -- review-queue id, for decisions on abstain/not_found items
    run_id      text,                             -- the extraction run the reviewer was looking at
    model_target text,
    as_of       date,
    routing     text,
    action      text NOT NULL CHECK (action IN
                  ('accepted','rejected','edited','escalated','needs_revision')),
    reviewer    text,
    note        text,
    edited_value  jsonb,                          -- reviewer's replacement value, null on a plain accept
    edited_fields jsonb,                          -- patch of validity dates / legal status / references
    confidence  real,                             -- the proposal's confidence, denormalised for KPI queries
    critique_verdict text,
    decided_at  timestamptz,
    logged_at   timestamptz NOT NULL DEFAULT now(),
    CHECK (proposal_pk IS NOT NULL OR item_id IS NOT NULL)
);
-- Columns added after the table shipped; ALTER keeps existing DBs migrating on
-- apply_schema() rather than needing a docker compose down -v.
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS run_id text;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS model_target text;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS as_of date;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS routing text;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS edited_value jsonb;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS edited_fields jsonb;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS confidence real;
ALTER TABLE params.review_decisions ADD COLUMN IF NOT EXISTS critique_verdict text;
CREATE INDEX IF NOT EXISTS review_decisions_proposal_idx ON params.review_decisions (proposal_pk)
    WHERE proposal_pk IS NOT NULL;
CREATE INDEX IF NOT EXISTS review_decisions_item_idx ON params.review_decisions (item_id, decided_at DESC);
-- A replayed decision must not duplicate rows: one decision per
-- (item, instant). Append-only still holds — re-deciding an item yields a new
-- decided_at, so both rows survive.
CREATE UNIQUE INDEX IF NOT EXISTS review_decisions_replay_idx
    ON params.review_decisions (item_id, decided_at)
    WHERE item_id IS NOT NULL AND decided_at IS NOT NULL;

-- proposal_review, a view no UI or package read, was dropped on 16 Nov 2026.
DROP VIEW IF EXISTS params.proposal_review;

-- ----------------------------------------------------------------------------
-- review_queue — the review queue itself (ADR 0004). One row per queue item,
-- keyed like the old file name (`<country>_<target>_<system year>`), holding
-- the ReviewItem as JSON so the item schema can evolve pipeline-side without a
-- lockstep UI release. The worker writes items (a re-run replaces a pending
-- item, never a decided one unless forced); the UI reads them and decides
-- through decide_review_item below. Nothing about the queue lives on disk.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.review_queue (
    item_id      text PRIMARY KEY,
    country      text NOT NULL,
    model_target text NOT NULL,
    system_year  integer,
    routing      text,
    status       text NOT NULL DEFAULT 'pending' CHECK (status IN
                   ('pending', 'accepted', 'rejected', 'edited', 'escalated')),
    run_id       text,
    created_at   timestamptz NOT NULL,
    updated_at   timestamptz NOT NULL DEFAULT now(),
    item         jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS review_queue_country_idx ON params.review_queue (country, model_target);
CREATE INDEX IF NOT EXISTS review_queue_status_idx  ON params.review_queue (status);

-- Record one human decision and update its queue item, atomically.
--   p_item_id  the queue item
--   p_item     the updated ReviewItem the UI computed (status, decision block,
--              reviewer edits applied) — stored verbatim
--   p_entry    the audit entry: keys of the UI's audit entry
--              (action, note, edited_value, edited_fields, routing, model_target,
--              as_of, run_id, confidence, critique_verdict, decided_at, logged_at)
-- The reviewer is always session_user, the analyst's login: the entry's
-- `reviewer` key is ignored. Not current_user — inside a SECURITY DEFINER
-- function that is the function's owner, so every decision would be stamped
-- with the schema owner's name.
-- Idempotent on (item_id, decided_at) exactly like the old insert; returns the
-- audit row id, or NULL when that decision was already recorded. Raises when
-- the item does not exist, so a decision on a vanished item fails outright,
-- and when the queued run is not the entry's run_id (a re-run replaced the
-- proposal after the reviewer opened it).
-- SECURITY DEFINER: nomos_reviewer holds EXECUTE on this and no UPDATE on the
-- queue — a decision is the only way an analyst changes a queue row.
CREATE OR REPLACE FUNCTION params.decide_review_item(p_item_id text, p_item jsonb, p_entry jsonb)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = params, public
AS $$
DECLARE
    v_action      text := p_entry ->> 'action';
    v_run_id      text := p_entry ->> 'run_id';
    v_proposal_pk bigint;
    v_queued_run  text;
    v_decided_at  timestamptz := coalesce((p_entry ->> 'decided_at')::timestamptz,
                                          (p_entry ->> 'logged_at')::timestamptz, now());
    v_id          bigint;
BEGIN
    IF v_action IS NULL OR v_action NOT IN ('accepted', 'rejected', 'edited', 'escalated', 'needs_revision') THEN
        RAISE EXCEPTION 'decision entry has no valid action (%)', v_action;
    END IF;
    -- Lock the row: a re-run replacing it waits for this decision, or this
    -- decision sees the re-run. Never sign off a proposal the reviewer did not
    -- see: the entry's run_id is the run the UI decided on (code audit D7).
    SELECT run_id INTO v_queued_run FROM params.review_queue WHERE item_id = p_item_id FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'review item % is not in the queue', p_item_id;
    END IF;
    IF v_queued_run IS DISTINCT FROM v_run_id THEN
        RAISE EXCEPTION 'review item % was re-run since it was opened (run % now, % decided on): reload it',
            p_item_id, v_queued_run, v_run_id;
    END IF;
    IF v_run_id IS NOT NULL THEN
        SELECT id INTO v_proposal_pk FROM params.proposals
        WHERE proposal_id = v_run_id || '/' || p_item_id;
    END IF;
    INSERT INTO params.review_decisions
        (proposal_pk, item_id, run_id, model_target, as_of, routing, action,
         reviewer, note, edited_value, edited_fields, confidence,
         critique_verdict, decided_at, logged_at)
    VALUES
        (v_proposal_pk, p_item_id, v_run_id,
         p_entry ->> 'model_target', (p_entry ->> 'as_of')::date, p_entry ->> 'routing',
         v_action, session_user, p_entry ->> 'note',
         CASE WHEN p_entry ? 'edited_value' AND p_entry -> 'edited_value' <> 'null'::jsonb
              THEN p_entry -> 'edited_value' END,
         CASE WHEN p_entry ? 'edited_fields' AND p_entry -> 'edited_fields' <> 'null'::jsonb
              THEN p_entry -> 'edited_fields' END,
         (p_entry ->> 'confidence')::real, p_entry ->> 'critique_verdict',
         v_decided_at, coalesce((p_entry ->> 'logged_at')::timestamptz, now()))
    ON CONFLICT DO NOTHING
    RETURNING id INTO v_id;
    UPDATE params.review_queue
       SET item = p_item,
           status = CASE v_action WHEN 'needs_revision' THEN 'escalated' ELSE v_action END,
           routing = coalesce(p_item ->> 'routing', routing),
           updated_at = now()
     WHERE item_id = p_item_id;
    RETURN v_id;
END;
$$;

-- ----------------------------------------------------------------------------
-- external_findings — proposals that did not come from a pipeline run: an
-- analyst's own assistant (an MCP client) found a value and the MCP server
-- submitted it on the analyst's behalf (nomoscope_workflow/external.py).
-- Append-only, one row per submission, holding the item as queued: the queue
-- keeps only the latest proposal of a parameter-year, this table keeps every
-- finding and who submitted it.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.external_findings (
    id              bigserial PRIMARY KEY,
    item_id         text NOT NULL,
    model_target    text NOT NULL,
    system_year     integer NOT NULL,
    run_id          text NOT NULL,            -- the id the finding carries in the queue
    replaced_run_id text,                     -- the pending run it replaced, if any
    submitted_by    text NOT NULL,            -- session_user
    submitted_at    timestamptz NOT NULL DEFAULT now(),
    item            jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS external_findings_item_idx ON params.external_findings (item_id, submitted_at DESC);

-- Queue an external finding as the PENDING proposal of its parameter-year.
--   p_item          the ReviewItem external.build_item computed
--   p_replaces_run  run_id of the queue row the caller read (NULL: none existed)
-- A finding is a proposal, never a decision: the item is stored as pending and
-- a human still accepts or rejects it in the review UI. Refused when
--   - the item is not an external assistant's (lineage.proposed_by), has no
--     value, or cites nothing with a quote;
--   - its id is not the one its country, target and system year give;
--   - a cited chunk is unknown or belongs to a 'context' instrument (a Country
--     Report is never evidence);
--   - the queue row was decided (a finding never replaces a human decision), or
--     was re-run or replaced since the caller read it.
-- The quote itself is verified by the caller (quotes.quote_span, the pipeline's
-- own check), as decide_review_item stores the item the UI computed.
-- submitted_by / submitted_at are stamped here from session_user — not
-- current_user, the function's owner — whatever the caller wrote.
-- SECURITY DEFINER: nomos_reviewer holds EXECUTE on this and no INSERT or
-- UPDATE on the queue. Returns the item id.
CREATE OR REPLACE FUNCTION params.submit_external_finding(p_item jsonb, p_replaces_run text)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = params, public
AS $$
DECLARE
    v_item_id  text := p_item ->> 'id';
    v_target   text := p_item ->> 'model_target';
    v_country  text := p_item ->> 'country';
    v_year     integer := (p_item ->> 'system_year')::integer;
    v_run_id   text := p_item ->> 'run_id';
    v_expected text;
    v_status   text;
    v_queued   text;
    v_found    boolean;
    v_ref      jsonb;
    v_class    text;
    v_item     jsonb;
BEGIN
    IF v_item_id IS NULL OR v_target IS NULL OR v_country IS NULL OR v_year IS NULL OR v_run_id IS NULL THEN
        RAISE EXCEPTION 'external finding lacks id, country, model_target, system_year or run_id';
    END IF;
    -- queue_store.item_id: <country>_<slug of the target>_<system year>
    v_expected := lower(v_country) || '_'
        || lower(trim(both '_' from regexp_replace(v_target, '[^A-Za-z0-9]+', '_', 'g')))
        || '_' || v_year;
    IF v_item_id <> v_expected THEN
        RAISE EXCEPTION 'external finding id % is not the id of its parameter and year (%)', v_item_id, v_expected;
    END IF;
    IF p_item #>> '{proposed_value,lineage,proposed_by}' IS DISTINCT FROM 'external_assistant' THEN
        RAISE EXCEPTION 'only a proposal marked as an external assistant''s can be submitted here';
    END IF;
    IF coalesce(p_item #> '{proposed_value,value}', 'null'::jsonb) = 'null'::jsonb THEN
        RAISE EXCEPTION 'external finding has no value';
    END IF;
    IF jsonb_array_length(coalesce(p_item #> '{proposed_value,references}', '[]'::jsonb)) = 0 THEN
        RAISE EXCEPTION 'external finding cites no text';
    END IF;
    FOR v_ref IN SELECT * FROM jsonb_array_elements(p_item #> '{proposed_value,references}') LOOP
        IF coalesce(v_ref ->> 'supporting_extract', '') = '' OR v_ref ->> 'jrc_database_id' IS NULL THEN
            RAISE EXCEPTION 'every reference of an external finding needs a chunk id and a quote';
        END IF;
        SELECT i.source_trust_class INTO v_class
          FROM chunks c
          JOIN unit_texts t          ON t.id = c.unit_text_id
          JOIN legal_unit_versions v ON v.id = t.version_id
          JOIN legal_units u         ON u.id = v.legal_unit_id
          JOIN instruments i         ON i.id = u.instrument_id
         WHERE c.id::text = v_ref ->> 'jrc_database_id';
        IF NOT FOUND THEN
            RAISE EXCEPTION 'cited chunk % is not in the legislation database', v_ref ->> 'jrc_database_id';
        END IF;
        IF v_class = 'context' THEN
            RAISE EXCEPTION 'cited chunk % belongs to a Country Report: never evidence', v_ref ->> 'jrc_database_id';
        END IF;
    END LOOP;

    SELECT status, run_id INTO v_status, v_queued FROM params.review_queue WHERE item_id = v_item_id FOR UPDATE;
    v_found := FOUND;
    IF v_found AND v_status <> 'pending' THEN
        RAISE EXCEPTION 'review item % was already reviewed (%): a finding does not replace a decision',
            v_item_id, v_status;
    END IF;
    IF (v_found AND v_queued IS DISTINCT FROM p_replaces_run) OR (NOT v_found AND p_replaces_run IS NOT NULL) THEN
        RAISE EXCEPTION 'review item % changed since it was read (run % now): read it again', v_item_id, v_queued;
    END IF;

    v_item := (p_item - 'decision')
        || jsonb_build_object(
               'status', 'pending',
               'external_finding',
               coalesce(p_item -> 'external_finding', '{}'::jsonb)
                   || jsonb_build_object('submitted_by', session_user::text, 'submitted_at', now()));
    INSERT INTO params.review_queue
        (item_id, country, model_target, system_year, routing, status, run_id, created_at, item)
    VALUES
        (v_item_id, v_country, v_target, v_year, v_item ->> 'routing', 'pending', v_run_id, now(), v_item)
    ON CONFLICT (item_id) DO UPDATE SET
        country = EXCLUDED.country, model_target = EXCLUDED.model_target,
        system_year = EXCLUDED.system_year, routing = EXCLUDED.routing, status = 'pending',
        run_id = EXCLUDED.run_id, created_at = EXCLUDED.created_at, item = EXCLUDED.item,
        updated_at = now();
    INSERT INTO params.external_findings
        (item_id, model_target, system_year, run_id, replaced_run_id, submitted_by, item)
    VALUES (v_item_id, v_target, v_year, v_run_id, p_replaces_run, session_user, v_item);
    RETURN v_item_id;
END;
$$;

-- ----------------------------------------------------------------------------
-- parameter_edits — an analyst's metadata corrections, made in the UI (ADR 0005).
-- Append-only, one row per edit of one field; the latest row per
-- (model_target, field) is the override in force. Only metadata is editable —
-- unit, source_type and the language-keyed texts — never model_target,
-- parameter_key or a value: a value changes only through a review decision.
-- Keyed by model_target with no foreign key, so an edit outlives a re-ingest
-- (which rewrites these columns from the export) and is put back by
-- reapply_parameter_edits(), after ingest-params and after curate-params: a
-- human edit wins over the export and over the YAML overlay.
-- `previous` is what the parameter store held just before the edit; the
-- EUROMOD change set reports the first `previous` against the latest `value`.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS params.parameter_edits (
    id           bigserial PRIMARY KEY,
    model_target text NOT NULL,
    field        text NOT NULL CHECK (field IN
                   ('unit', 'source_type', 'label', 'short_label', 'description', 'explanation')),
    value        jsonb,                           -- a JSON string (unit, source_type) or a {lang: text} object
    previous     jsonb,
    reviewer     text NOT NULL DEFAULT session_user,
    note         text,
    edited_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS parameter_edits_target_idx
    ON params.parameter_edits (model_target, field, edited_at DESC, id DESC);

-- The structured view of a unit, as curate-params writes it
-- (paramdb._curated_unit_structured): the export's own shape for "/1".
CREATE OR REPLACE FUNCTION params.unit_structured_for(p_unit text)
RETURNS jsonb
LANGUAGE sql IMMUTABLE
AS $$
    SELECT CASE
        WHEN p_unit = '/1' THEN '{"quantity": "rate", "scale": "/1"}'::jsonb
        WHEN p_unit = '/100' THEN '{"quantity": "rate", "scale": "/100"}'::jsonb
        WHEN p_unit = 'ratio' THEN '{"quantity": "ratio"}'::jsonb
        WHEN p_unit LIKE '%/%' THEN jsonb_build_object(
            'quantity', CASE split_part(p_unit, '/', 1) WHEN 'currency' THEN 'money'
                             ELSE split_part(p_unit, '/', 1) END,
            'period', substr(p_unit, strpos(p_unit, '/') + 1))
    END
$$;

-- What the store holds now for one editable field of a parameter. source_type
-- sits on the value rows; the parameter's is its newest row's (curation sets
-- all rows alike).
CREATE OR REPLACE FUNCTION params.parameter_field(p_model_target text, p_field text)
RETURNS jsonb
LANGUAGE sql STABLE
AS $$
    SELECT CASE p_field
        WHEN 'unit'        THEN to_jsonb(p.unit)
        WHEN 'label'       THEN p.label
        WHEN 'short_label' THEN p.short_label
        WHEN 'description' THEN p.description
        WHEN 'explanation' THEN p.explanation
        WHEN 'source_type' THEN (SELECT to_jsonb(v.source_type) FROM params.model_values v
                                 WHERE v.parameter_id = p.id
                                 ORDER BY v.valid_from DESC, v.seq DESC LIMIT 1)
    END
    FROM params.parameters p WHERE p.model_target = p_model_target
$$;

-- Write one field onto the store (no audit row: edit_parameter and
-- reapply_parameter_edits own that). Not granted to anyone.
CREATE OR REPLACE FUNCTION params.apply_parameter_field(p_model_target text, p_field text, p_value jsonb)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    CASE p_field
    WHEN 'unit' THEN
        -- A money unit keeps what the export said about it (currency, #suffix);
        -- a rate or ratio is dimensionless, so nothing carries over.
        UPDATE params.parameters
           SET unit = p_value #>> '{}',
               unit_structured = CASE WHEN p_value #>> '{}' IN ('/1', '/100', 'ratio')
                   THEN params.unit_structured_for(p_value #>> '{}')
                   ELSE nullif(coalesce(unit_structured - 'quantity' - 'period' - 'scale', '{}'::jsonb)
                               || coalesce(params.unit_structured_for(p_value #>> '{}'), '{}'::jsonb),
                               '{}'::jsonb) END
         WHERE model_target = p_model_target;
    WHEN 'source_type' THEN
        UPDATE params.model_values v SET source_type = p_value #>> '{}'
          FROM params.parameters p
         WHERE v.parameter_id = p.id AND p.model_target = p_model_target;
    WHEN 'label' THEN
        UPDATE params.parameters SET label = p_value WHERE model_target = p_model_target;
    WHEN 'short_label' THEN
        UPDATE params.parameters SET short_label = p_value WHERE model_target = p_model_target;
    WHEN 'description' THEN
        UPDATE params.parameters SET description = p_value WHERE model_target = p_model_target;
    WHEN 'explanation' THEN
        UPDATE params.parameters SET explanation = p_value WHERE model_target = p_model_target;
    END CASE;
END;
$$;

-- Record and apply one metadata edit. Validates what the pipeline relies on:
-- a unit from paramdb.KNOWN_UNITS (the proposer normalises and the critique
-- range-checks against it), a source_type from schema.SourceType, a text field
-- as a {lang: text} object. Returns the edit's id, or NULL when the value is
-- already the one in the store. Raises on an unknown parameter or field.
-- The reviewer is session_user (see decide_review_item for why not current_user).
-- SECURITY DEFINER: nomos_reviewer holds EXECUTE on this and no UPDATE on
-- params.parameters — an edit is the only way an analyst changes a parameter.
CREATE OR REPLACE FUNCTION params.edit_parameter(
    p_model_target text, p_field text, p_value jsonb, p_note text DEFAULT NULL)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = params, public
AS $$
DECLARE
    v_previous jsonb;
    v_id       bigint;
BEGIN
    IF p_field IS NULL OR p_field NOT IN
       ('unit', 'source_type', 'label', 'short_label', 'description', 'explanation') THEN
        RAISE EXCEPTION 'field % is not editable (unit, source_type, label, short_label, description, explanation)', p_field;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM params.parameters WHERE model_target = p_model_target) THEN
        RAISE EXCEPTION 'parameter % is not in the parameter store', p_model_target;
    END IF;
    IF p_field = 'unit' AND (jsonb_typeof(p_value) IS DISTINCT FROM 'string' OR p_value #>> '{}' NOT IN
       ('/1', '/100', 'currency', 'currency/hour', 'currency/day', 'currency/week',
        'currency/month', 'currency/year', 'ratio')) THEN
        RAISE EXCEPTION 'unknown unit %', p_value;
    END IF;
    IF p_field = 'source_type' AND (jsonb_typeof(p_value) IS DISTINCT FROM 'string' OR p_value #>> '{}' NOT IN
       ('legislation', 'national_team', 'administrative_guidance', 'official_statistics',
        'parliamentary_bill', 'government_announcement', 'other')) THEN
        RAISE EXCEPTION 'unknown source_type %', p_value;
    END IF;
    IF p_field IN ('label', 'short_label', 'description', 'explanation') AND (
       jsonb_typeof(p_value) IS DISTINCT FROM 'object'
       OR EXISTS (SELECT 1 FROM jsonb_each(p_value) e WHERE jsonb_typeof(e.value) <> 'string')) THEN
        RAISE EXCEPTION '% must be a {language: text} object', p_field;
    END IF;
    v_previous := params.parameter_field(p_model_target, p_field);
    IF v_previous IS NOT DISTINCT FROM p_value THEN
        RETURN NULL;
    END IF;
    INSERT INTO params.parameter_edits (model_target, field, value, previous, reviewer, note)
    VALUES (p_model_target, p_field, p_value, v_previous, session_user, nullif(p_note, ''))
    RETURNING id INTO v_id;
    PERFORM params.apply_parameter_field(p_model_target, p_field, p_value);
    RETURN v_id;
END;
$$;

-- A SECURITY DEFINER function is executable by PUBLIC unless revoked; the
-- reviewer role gets it back by name in Nomergon-worker/db/roles.sql.
REVOKE EXECUTE ON FUNCTION params.edit_parameter(text, text, jsonb, text) FROM PUBLIC;

-- Put every edit in force back onto the store; run by paramdb after
-- ingest_file and apply_curation, which both rewrite these columns. Returns the
-- number of (parameter, field) overrides applied.
CREATE OR REPLACE FUNCTION params.reapply_parameter_edits(p_country text DEFAULT NULL)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    r record;
    n integer := 0;
BEGIN
    FOR r IN
        SELECT DISTINCT ON (e.model_target, e.field) e.model_target, e.field, e.value
          FROM params.parameter_edits e
          JOIN params.parameters p ON p.model_target = e.model_target
         WHERE p_country IS NULL OR p.country = p_country
         ORDER BY e.model_target, e.field, e.edited_at DESC, e.id DESC
    LOOP
        PERFORM params.apply_parameter_field(r.model_target, r.field, r.value);
        n := n + 1;
    END LOOP;
    RETURN n;
END;
$$;

-- ----------------------------------------------------------------------------
-- euromod_change_set — what goes back to EUROMOD, and nothing else: one row per
-- parameter that changed, with
--   metadata  {field: {from, to, reviewer, edited_at, note}} — the analyst's
--             edits whose net effect is a change (an edit reverted is gone);
--   values    only the value rows a human accepted in the review queue as a
--             change (routing changed/new) or edited, each with the system
--             year and the decision — an accepted `unchanged` confirms, it
--             changes nothing.
-- Historical values and untouched fields are left out. Both exports read this
-- view (the UI's store::export_records and queue_store.export_change_set), so
-- they cannot drift.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW params.euromod_change_set AS
WITH edits AS (
    SELECT e.model_target, e.field,
           (array_agg(e.previous ORDER BY e.edited_at, e.id))[1]  AS from_value,
           (array_agg(e.value ORDER BY e.edited_at DESC, e.id DESC))[1] AS to_value,
           (array_agg(e.reviewer ORDER BY e.edited_at DESC, e.id DESC))[1] AS reviewer,
           max(e.edited_at) AS edited_at,
           (array_agg(e.note ORDER BY e.edited_at DESC, e.id DESC))[1] AS note
      FROM params.parameter_edits e
     GROUP BY e.model_target, e.field
),
metadata AS (
    SELECT model_target,
           jsonb_object_agg(field, jsonb_build_object(
               'from', from_value, 'to', to_value, 'reviewer', reviewer,
               'edited_at', edited_at, 'note', note) ORDER BY field) AS metadata
      FROM edits
     WHERE from_value IS DISTINCT FROM to_value
     GROUP BY model_target
),
accepted AS (
    SELECT q.model_target, q.country,
           jsonb_agg(jsonb_build_object(
               'system_year', q.system_year,
               'item_id', q.item_id,
               'routing', q.routing,
               'decision', q.item -> 'decision',
               'value', CASE
                   WHEN v.val #> '{lineage,retrieval_trace}' IS NULL THEN v.val
                   -- only the hits the value cites: the rest of the top-k is noise
                   ELSE jsonb_set(v.val, '{lineage,retrieval_trace}', coalesce((
                       SELECT jsonb_agg(h)
                         FROM jsonb_array_elements(v.val #> '{lineage,retrieval_trace}') h
                        WHERE h ->> 'chunk_id' IN (
                            SELECT r ->> 'jrc_database_id'
                              FROM jsonb_array_elements(coalesce(v.val -> 'references', '[]'::jsonb)) r)
                   ), '[]'::jsonb))
                   END)
             ORDER BY q.system_year, q.item_id) AS vals
      FROM params.review_queue q
      CROSS JOIN LATERAL (SELECT q.item -> 'proposed_record' -> 'values' -> -1 AS val) v
     WHERE q.status IN ('accepted', 'edited')
       AND (q.routing IN ('changed', 'new') OR q.status = 'edited')
       AND q.item ? 'proposed_record'
     GROUP BY q.model_target, q.country
)
SELECT coalesce(p.country, a.country)              AS country,
       coalesce(m.model_target, a.model_target)    AS model_target,
       p.parameter_key,
       coalesce(m.metadata, '{}'::jsonb)           AS metadata,
       coalesce(a.vals, '[]'::jsonb)               AS "values"
  FROM metadata m
  FULL JOIN accepted a ON a.model_target = m.model_target
  LEFT JOIN params.parameters p ON p.model_target = coalesce(m.model_target, a.model_target);
