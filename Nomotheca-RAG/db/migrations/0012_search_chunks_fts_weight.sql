-- 0012 — search_chunks() takes the weight of its keyword leg (roadmap, 30 Nov 2026).
--
-- ts_rank_cd has no IDF: a common fiscal word counts as much as a rare one, so
-- long texts repeating «tax», «rate», «per cent» crowd the FTS leg and the
-- fusion. On 92 retrieval cases (golden cases with the frame step's own query)
-- the right article was in the top 15 for 59% of cases with both legs at full
-- weight and for 70% with the FTS leg's RRF term halved (Qwen3: 63% → 72%) —
-- as good as a gate that runs keyword search only when the vector leg fails.
-- The workflow passes 0.5 (nomoscope_workflow.retrieval.FTS_WEIGHT); the review
-- UI and the MCP server, where a person types exact words, keep the default 1.0.
--
-- A new parameter is a new signature: the old one is dropped so that a call
-- naming fewer arguments resolves to this function alone. Execution is
-- PUBLIC's by default, as before; no grant names the function.
--
-- Fresh volumes get it from schema.sql; an existing database from here
-- (`make migrate`). Idempotent.

BEGIN;

DROP FUNCTION IF EXISTS search_chunks(text, halfvec, integer, text[], text[], date, integer, boolean, boolean, integer);
CREATE OR REPLACE FUNCTION search_chunks(
    p_query           text,
    p_qvec            halfvec(1024),
    p_model_id        integer,
    p_jurisdictions   text[]  DEFAULT NULL,
    p_langs           text[]  DEFAULT NULL,
    p_as_of           date    DEFAULT NULL,
    p_k               integer DEFAULT 8,
    p_use_fts         boolean DEFAULT true,
    p_include_context boolean DEFAULT false,
    p_candidates      integer DEFAULT 50,
    p_fts_weight      float8  DEFAULT 1.0
) RETURNS TABLE (chunk_id uuid, score float8, fts_rank bigint, fts_score float8,
                 vec_rank bigint, vec_distance float8)
LANGUAGE sql STABLE PARALLEL SAFE AS
$$
WITH live_version AS MATERIALIZED (
    SELECT DISTINCT ON (i.id, coalesce(u.citation, u.id::text),
                        CASE WHEN p_as_of IS NULL THEN v.id END)
           v.id AS version_id
    FROM legal_unit_versions v
    JOIN legal_units u   ON u.id = v.legal_unit_id
    JOIN instruments i   ON i.id = u.instrument_id
    JOIN jurisdictions j ON j.id = i.jurisdiction_id
    WHERE (p_as_of IS NULL OR v.validity @> p_as_of)
      AND (p_jurisdictions IS NULL OR j.code = ANY(p_jurisdictions))
      AND (p_include_context OR i.source_trust_class <> 'context')
    ORDER BY i.id, coalesce(u.citation, u.id::text),
             CASE WHEN p_as_of IS NULL THEN v.id END, lower(v.validity) DESC
),
candidate AS MATERIALIZED (
    SELECT c.id AS chunk_id, c.tsv, c.search_config
    FROM chunks c
    JOIN unit_texts t    ON t.id = c.unit_text_id
    JOIN live_version lv ON lv.version_id = t.version_id
    WHERE p_langs IS NULL OR t.lang = ANY(p_langs)
),
fts AS (
    SELECT chunk_id, row_number() OVER (ORDER BY s DESC, chunk_id) AS r, s
    FROM (
        -- 1|32: log-length normalisation, then rank/(rank+1). Without the
        -- length term, long amending acts that repeat common fiscal words
        -- outrank the short implementing act that actually sets the value.
        SELECT chunk_id,
               ts_rank_cd(tsv, websearch_to_tsquery(search_config, fts_or_query(p_query)), 1|32)::float8 AS s
        FROM candidate
        WHERE p_use_fts AND tsv @@ websearch_to_tsquery(search_config, fts_or_query(p_query))
    ) ranked
    ORDER BY r
    LIMIT greatest(p_candidates, p_k)
),
vec AS (
    SELECT chunk_id, row_number() OVER (ORDER BY d, chunk_id) AS r, d
    FROM (
        SELECT e.chunk_id, (e.embedding <=> p_qvec)::float8 AS d
        FROM embeddings e
        JOIN candidate USING (chunk_id)
        WHERE p_qvec IS NOT NULL AND e.model_id = p_model_id
    ) ranked
    ORDER BY r
    LIMIT greatest(p_candidates, p_k)
)
SELECT chunk_id,
       (coalesce(p_fts_weight / (60 + fts.r), 0) + coalesce(1.0 / (60 + vec.r), 0)
        + CASE WHEN vec.r <= 3 THEN 1.0 ELSE 0 END)::float8 AS score,
       fts.r, fts.s, vec.r, vec.d
FROM fts FULL OUTER JOIN vec USING (chunk_id)
ORDER BY 2 DESC, chunk_id
LIMIT p_k
$$;

COMMIT;
