//! The legislation DB (Nomotheca-RAG/db/schema.sql) as a library: corpus
//! statistics and per-country readiness, and the instruments a contributed
//! document can be said to implement. Read-only.

use crate::pg::{describe, row_to_json, rows_to_json};
use postgres::Client;
use serde_json::{json, Value};

/// Corpus totals, per-jurisdiction breakdown, embedding coverage and the
/// per-country readiness of the two non-legislative inputs (Country Report,
/// enriched parameter store).
pub fn stats(client: &mut Client) -> Result<Value, String> {
    let totals = client
        .query_one(
            "SELECT (SELECT count(*) FROM jurisdictions WHERE parent_id IS NULL) AS jurisdictions,
                    (SELECT count(*) FROM instruments)          AS instruments,
                    (SELECT count(*) FROM legal_units)          AS legal_units,
                    (SELECT count(*) FROM legal_unit_versions)  AS versions,
                    (SELECT count(*) FROM legal_unit_versions
                      WHERE upper_inf(validity))                AS versions_in_force,
                    (SELECT count(*) FROM unit_texts)           AS unit_texts,
                    (SELECT count(*) FROM chunks)               AS chunks,
                    (SELECT count(*) FROM embeddings)           AS embeddings,
                    (SELECT count(*) FROM citation_registry)    AS citations_registered",
            &[],
        )
        .map_err(describe)?;

    let by_country = client
        .query(
            "SELECT coalesce(p.code, j.code) AS code, coalesce(p.name, j.name) AS name,
                    count(DISTINCT i.id)::bigint  AS instruments,
                    count(DISTINCT u.id)::bigint  AS legal_units,
                    count(DISTINCT v.id)::bigint  AS versions,
                    count(DISTINCT v.id) FILTER (WHERE upper_inf(v.validity))::bigint AS in_force,
                    count(DISTINCT t.id)::bigint  AS texts,
                    count(DISTINCT v.id) FILTER (WHERE t.id IS NOT NULL)::bigint  AS text_versions,
                    count(DISTINCT v.id) FILTER (WHERE t.lang = 'en')::bigint     AS en_versions,
                    count(DISTINCT t.id) FILTER (WHERE t.authenticity = 'authentic')::bigint            AS authentic,
                    count(DISTINCT t.id) FILTER (WHERE t.authenticity = 'official_translation')::bigint AS official_translation,
                    count(DISTINCT t.id) FILTER (WHERE t.authenticity = 'machine_translation')::bigint  AS machine_translation,
                    count(DISTINCT c.id)::bigint  AS chunks,
                    count(DISTINCT e.chunk_id)::bigint AS embedded_chunks
             FROM jurisdictions j
             LEFT JOIN jurisdictions p       ON p.id = j.parent_id
             LEFT JOIN instruments i         ON i.jurisdiction_id = j.id
             LEFT JOIN legal_units u         ON u.instrument_id = i.id
             LEFT JOIN legal_unit_versions v ON v.legal_unit_id = u.id
             LEFT JOIN unit_texts t          ON t.version_id = v.id
             LEFT JOIN chunks c              ON c.unit_text_id = t.id
             LEFT JOIN embeddings e          ON e.chunk_id = c.id
             -- Child jurisdictions (Spain's autonomous communities, ADR 0003)
             -- roll up into their country: one row per country the UI and the
             -- Ingest tab's jurisdiction picker know about.
             GROUP BY 1, 2 ORDER BY 1",
            &[],
        )
        .map_err(describe)?;

    let models = client
        .query(
            "SELECT m.id::int, m.name, m.provider, m.stored_dim::int, m.is_default,
                    count(e.chunk_id)::bigint AS embedded_chunks
             FROM embedding_models m
             LEFT JOIN embeddings e ON e.model_id = m.id
             GROUP BY m.id, m.name, m.provider, m.stored_dim, m.is_default
             ORDER BY m.id",
            &[],
        )
        .map_err(describe)?;

    // The languages the store is configured to index. The Contributed-document
    // form offers these and nothing else: a text stored under a language with
    // no FTS config is invisible to full-text search.
    let languages = client
        .query("SELECT lang FROM lang_fts_config ORDER BY lang", &[])
        .map_err(describe)?;

    // Non-legislative inputs the pipeline needs beside the law corpus: the
    // EUROMOD Country Report (instrument_type = 'country_report', a separate
    // corpus class excluded from evidence retrieval) and the enriched
    // parameter store loaded by `ingest-params`. Shown per country so a
    // missing one is visible before a run silently under-performs.
    let country_reports = client
        .query(
            "SELECT coalesce(p.code, j.code) AS code,
                    count(DISTINCT i.id)::bigint       AS reports,
                    count(DISTINCT c.id)::bigint       AS chunks,
                    count(DISTINCT e.chunk_id)::bigint AS embedded_chunks,
                    max(i.created_at)::date::text      AS ingested_on,
                    string_agg(DISTINCT i.national_id, ', ') AS ids
             FROM jurisdictions j
             LEFT JOIN jurisdictions p       ON p.id = j.parent_id
             LEFT JOIN instruments i         ON i.jurisdiction_id = j.id
                                            AND i.instrument_type = 'country_report'
             LEFT JOIN legal_units u         ON u.instrument_id = i.id
             LEFT JOIN legal_unit_versions v ON v.legal_unit_id = u.id
             LEFT JOIN unit_texts t          ON t.version_id = v.id
             LEFT JOIN chunks c              ON c.unit_text_id = t.id
             LEFT JOIN embeddings e          ON e.chunk_id = c.id
             GROUP BY 1 ORDER BY 1",
            &[],
        )
        .map_err(describe)?;

    // The params schema lives in this same DB but is created by
    // `nomoscope-workflow init-param-db`; absent it, report "not initialised"
    // rather than failing the whole stats call.
    let params_schema: bool = client
        .query_one("SELECT to_regclass('params.parameters') IS NOT NULL", &[])
        .map_err(describe)?
        .get(0);

    let params_by_country = if params_schema {
        client
            .query(
                "SELECT p.country,
                        count(DISTINCT p.id)::bigint AS parameters,
                        count(v.id)::bigint          AS model_values,
                        count(DISTINCT p.id) FILTER (WHERE p.temporal_basis = 'income_year')::bigint
                                                     AS income_year,
                        max(p.ingested_at)::date::text AS ingested_on,
                        string_agg(DISTINCT p.source_file, ', ') AS source_files
                 FROM params.parameters p
                 LEFT JOIN params.model_values v ON v.parameter_id = p.id
                 GROUP BY p.country ORDER BY p.country",
                &[],
            )
            .map_err(describe)?
    } else {
        Vec::new()
    };

    // Merge on country code, keyed off the jurisdictions list so a country
    // with neither input still shows a row; then the parameters of a country
    // that has no jurisdictions row yet.
    let mut parameters: Vec<(String, Value)> = Vec::new();
    for row in &params_by_country {
        let (code, rest) = split_key(row_to_json(row)?, "country");
        parameters.push((code, rest));
    }
    let mut inputs: Vec<Value> = Vec::new();
    for row in &country_reports {
        let (code, report) = split_key(row_to_json(row)?, "code");
        let params = parameters
            .iter()
            .find(|(c, _)| *c == code)
            .map(|(_, p)| p.clone());
        inputs.push(json!({ "code": code, "country_report": report, "parameters": params }));
    }
    for (code, params) in parameters {
        if !inputs.iter().any(|i| i["code"] == code.as_str()) {
            inputs.push(json!({ "code": code, "country_report": null, "parameters": params }));
        }
    }

    Ok(json!({
        "totals": row_to_json(&totals)?,
        "by_country": rows_to_json(&by_country)?,
        "languages": languages.iter().map(|r| r.get::<_, String>("lang")).collect::<Vec<_>>(),
        "embedding_models": rows_to_json(&models)?,
        "model_inputs": {
            "params_schema": params_schema,
            "by_country": inputs,
        },
    }))
}

/// Take `key` out of a row object: (its text, the rest of the row).
fn split_key(mut row: Value, key: &str) -> (String, Value) {
    let code = row
        .as_object_mut()
        .and_then(|o| o.remove(key))
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_default();
    (code, row)
}

/// Instruments a contributed document could be said to implement.
///
/// Read-only, matching a fragment of the title or of the national id. Context
/// instruments are excluded: a Country Report describes the EUROMOD model, so
/// nothing implements one.
pub fn search_instruments(
    client: &mut Client,
    country: &str,
    query: &str,
    limit: i64,
) -> Result<Value, String> {
    let pattern = format!("%{}%", query.trim());
    let rows = client
        .query(
            "SELECT i.national_id,
                    i.instrument_type,
                    i.source_trust_class,
                    i.title_search           AS title,
                    i.publication_date::text AS publication_date
             FROM instruments i
             JOIN jurisdictions j ON j.id = i.jurisdiction_id
             WHERE (j.code = upper($1)
                    OR j.parent_id = (SELECT id FROM jurisdictions WHERE code = upper($1)))
               AND i.source_trust_class <> 'context'
               AND i.national_id IS NOT NULL
               AND (i.title_search ILIKE $2 OR i.national_id ILIKE $2)
             ORDER BY (i.national_id ILIKE $2) DESC, i.publication_date DESC NULLS LAST
             LIMIT $3",
            &[&country, &pattern, &limit],
        )
        .map_err(|e| format!("instrument search failed: {}", describe(e)))?;

    Ok(json!({ "instruments": rows_to_json(&rows)? }))
}

/// First system year of the Overview's per-country coverage grid. Versions
/// in force before it still count in an instrument's own validity span.
const COVERAGE_FROM_YEAR: i32 = 2016;

/// What the library holds for one country (its child jurisdictions included,
/// ADR 0003): one row per instrument — type, trust class, date, the span its
/// versions cover, the system years it has text in force for, and whether its
/// text is searchable (embedded) and translated. The Overview's expanded
/// country card groups and filters these client-side.
pub fn country_instruments(client: &mut Client, country: &str) -> Result<Value, String> {
    let rows = client
        .query(
            "WITH inst AS (
                 SELECT i.id, i.national_id, i.instrument_type, i.source_trust_class,
                        j.code AS jurisdiction,
                        -- the title in an original language (a machine-translated
                        -- English title sorts last)
                        coalesce(i.title->>(SELECT k FROM jsonb_object_keys(i.title) k ORDER BY k = 'en', k LIMIT 1),
                                 i.title_search) AS title,
                        coalesce(i.adoption_date, i.publication_date) AS dated,
                        i.created_at
                 FROM instruments i
                 JOIN jurisdictions j ON j.id = i.jurisdiction_id
                 WHERE j.code = upper($1)
                    OR j.parent_id = (SELECT id FROM jurisdictions WHERE code = upper($1))
             ), ver AS (
                 SELECT u.instrument_id, u.is_container, u.id AS unit_id, v.id AS version_id, v.validity
                 FROM inst i
                 JOIN legal_units u         ON u.instrument_id = i.id
                 JOIN legal_unit_versions v ON v.legal_unit_id = u.id
             ), spans AS (
                 SELECT instrument_id,
                        count(DISTINCT unit_id) FILTER (WHERE NOT is_container) AS articles,
                        count(*) AS versions,
                        min(lower(validity)) AS valid_from,
                        CASE WHEN bool_or(upper_inf(validity)) THEN NULL
                             ELSE max(upper(validity)) END AS valid_to,
                        coalesce(bool_or(validity @> current_date), false) AS in_force_today
                 FROM ver GROUP BY instrument_id
             ), years AS (
                 SELECT instrument_id, array_agg(DISTINCT y ORDER BY y) AS years
                 FROM ver
                 CROSS JOIN LATERAL generate_series(
                     greatest($2, coalesce(extract(year FROM lower(validity))::int, $2)),
                     least(extract(year FROM current_date)::int + 1,
                           coalesce(extract(year FROM upper(validity) - 1)::int,
                                    extract(year FROM current_date)::int + 1))) y
                 GROUP BY instrument_id
             ), texts AS (
                 -- searchable = embedded by the default model, the one that
                 -- encodes the queries (one row per chunk, so no DISTINCT)
                 SELECT ver.instrument_id,
                        count(c.id)        AS chunks,
                        count(e.chunk_id)  AS embedded_chunks,
                        coalesce(bool_or(t.lang = 'en'), false) AS has_english
                 FROM ver
                 JOIN unit_texts t     ON t.version_id = ver.version_id
                 LEFT JOIN chunks c    ON c.unit_text_id = t.id
                 LEFT JOIN embeddings e ON e.chunk_id = c.id
                                       AND e.model_id = (SELECT id FROM embedding_models
                                                         WHERE is_default LIMIT 1)
                 GROUP BY ver.instrument_id
             )
             SELECT i.id::text                         AS id,
                    i.national_id, i.instrument_type, i.source_trust_class, i.jurisdiction, i.title,
                    i.dated::text                      AS dated,
                    i.created_at::date::text           AS ingested_on,
                    coalesce(s.articles, 0)::bigint    AS articles,
                    coalesce(s.versions, 0)::bigint    AS versions,
                    s.valid_from::text                 AS valid_from,
                    s.valid_to::text                   AS valid_to,
                    coalesce(s.in_force_today, false)  AS in_force_today,
                    coalesce(y.years, '{}')            AS years,
                    coalesce(t.chunks, 0)::bigint      AS chunks,
                    coalesce(t.embedded_chunks, 0)::bigint AS embedded_chunks,
                    coalesce(t.has_english, false)     AS has_english
             FROM inst i
             LEFT JOIN spans s ON s.instrument_id = i.id
             LEFT JOIN years y ON y.instrument_id = i.id
             LEFT JOIN texts t ON t.instrument_id = i.id
             ORDER BY coalesce(i.dated, s.valid_from) DESC NULLS LAST, i.title",
            &[&country, &COVERAGE_FROM_YEAR],
        )
        .map_err(|e| format!("country library failed: {}", describe(e)))?;

    Ok(json!({
        "country": country.to_uppercase(),
        "from_year": COVERAGE_FROM_YEAR,
        "instruments": rows_to_json(&rows)?,
    }))
}

/// One instrument as a table of contents (the Legislation page's reader,
/// opened from the Overview's library list): the instrument's header and
/// every unit it holds, in document order (parent before child, siblings by
/// ordinal), each with the span its versions cover. The texts themselves are
/// read one unit at a time ([unit_versions]): a code holds thousands.
pub fn instrument_articles(client: &mut Client, instrument_id: &str) -> Result<Value, String> {
    let header = client
        .query_opt(
            "SELECT i.id::text AS id, i.national_id, i.instrument_type, i.source_trust_class,
                    j.code AS jurisdiction, i.title, i.eli,
                    i.adoption_date::text AS adoption_date,
                    i.publication_date::text AS publication_date,
                    s.code AS source, s.name AS source_name,
                    i.created_at::date::text AS ingested_on
             FROM instruments i
             JOIN jurisdictions j ON j.id = i.jurisdiction_id
             JOIN sources s       ON s.id = i.source_id
             WHERE i.id = ($1::text)::uuid",
            &[&instrument_id],
        )
        .map_err(|e| format!("instrument read failed: {}", describe(e)))?
        .ok_or_else(|| format!("no instrument {instrument_id}"))?;

    let units = client
        .query(
            "WITH RECURSIVE tree AS (
                 -- roots: no parent, or a parent outside this instrument
                 SELECT u.id, 0 AS depth,
                        ARRAY[lpad(u.ordinal::text, 10, '0') || ' ' || u.citation] AS sort_key
                 FROM legal_units u
                 WHERE u.instrument_id = ($1::text)::uuid
                   AND (u.parent_id IS NULL
                        OR NOT EXISTS (SELECT 1 FROM legal_units p
                                       WHERE p.id = u.parent_id AND p.instrument_id = u.instrument_id))
                 UNION ALL
                 SELECT c.id, t.depth + 1,
                        t.sort_key || (lpad(c.ordinal::text, 10, '0') || ' ' || c.citation)
                 FROM legal_units c JOIN tree t ON c.parent_id = t.id
             ), ver AS (
                 SELECT v.legal_unit_id,
                        count(*) AS versions,
                        min(lower(v.validity)) AS valid_from,
                        CASE WHEN bool_or(upper_inf(v.validity)) THEN NULL
                             ELSE max(upper(v.validity)) END AS valid_to,
                        coalesce(bool_or(v.validity @> current_date), false) AS in_force_today,
                        (array_agg(v.citation_label ORDER BY lower(v.validity) DESC NULLS LAST))[1] AS latest_label
                 FROM legal_unit_versions v JOIN tree t ON t.id = v.legal_unit_id
                 GROUP BY v.legal_unit_id
             )
             SELECT u.id::text AS unit_id, u.unit_type, u.citation,
                    coalesce(ver.latest_label, u.citation) AS label,
                    u.is_container, t.depth,
                    coalesce(ver.versions, 0)::bigint AS versions,
                    ver.valid_from::text AS valid_from,
                    ver.valid_to::text AS valid_to,
                    coalesce(ver.in_force_today, false) AS in_force_today
             FROM tree t
             JOIN legal_units u ON u.id = t.id
             LEFT JOIN ver ON ver.legal_unit_id = u.id
             ORDER BY t.sort_key",
            &[&instrument_id],
        )
        .map_err(|e| format!("instrument articles failed: {}", describe(e)))?;

    Ok(json!({
        "instrument": row_to_json(&header)?,
        "units": rows_to_json(&units)?,
    }))
}

/// Every version of one unit, newest first, each with all its language
/// renderings (authentic first) and where its text was fetched from.
pub fn unit_versions(client: &mut Client, unit_id: &str) -> Result<Value, String> {
    let rows = client
        .query(
            "SELECT v.id::text AS version_id,
                    v.validity::text AS validity,
                    lower(v.validity)::text AS valid_from,
                    upper(v.validity)::text AS valid_to,
                    v.version_status,
                    v.citation_label,
                    v.source_version_id,
                    v.amendment_note,
                    s.url AS fetched_from,
                    s.retrieved_at::date::text AS retrieved_on,
                    r.trigger AS fetch_trigger,
                    coalesce((
                        SELECT jsonb_agg(jsonb_build_object(
                                   'lang', t.lang, 'authenticity', t.authenticity,
                                   'mt_engine', t.mt_engine, 'content', t.content)
                               ORDER BY (t.authenticity = 'authentic') DESC, t.lang)
                        FROM unit_texts t WHERE t.version_id = v.id), '[]'::jsonb) AS texts
             FROM legal_unit_versions v
             JOIN fetch_snapshots s ON s.id = v.fetch_snapshot_id
             JOIN fetch_runs r      ON r.id = s.run_id
             WHERE v.legal_unit_id = ($1::text)::uuid
             ORDER BY lower(v.validity) DESC NULLS LAST",
            &[&unit_id],
        )
        .map_err(|e| format!("article versions failed: {}", describe(e)))?;

    Ok(json!({ "unit_id": unit_id, "versions": rows_to_json(&rows)? }))
}

#[cfg(test)]
mod tests {
    fn client() -> Option<postgres::Client> {
        let url = std::env::var("WORKFLOW_DATABASE_URL")
            .unwrap_or_else(|_| "postgresql://jrc:jrc@localhost:5434/legislation".to_string());
        crate::pg::connect(&url).ok()
    }

    /// The statistics' row→JSON mapping against the live stack.
    #[test]
    fn stats_smoke() {
        let Some(mut client) = client() else { return };
        let stats = match super::stats(&mut client) {
            Ok(stats) => stats,
            // a container whose /dev/shm is too small for the parallel joins
            Err(e) if e.contains("shared memory") => return eprintln!("skipped: {e}"),
            Err(e) => panic!("stats failed: {e}"),
        };
        assert!(stats["totals"]["chunks"].is_i64());
        assert!(stats["by_country"].is_array());
        assert!(stats["model_inputs"]["by_country"].is_array());
    }

    #[test]
    fn instrument_search_excludes_context_instruments() {
        let Some(mut client) = client() else { return };
        let result = super::search_instruments(&mut client, "FR", "", 50).unwrap();

        let classes: Vec<String> = result["instruments"]
            .as_array()
            .unwrap()
            .iter()
            .map(|row| row["source_trust_class"].as_str().unwrap().to_string())
            .collect();
        assert!(!classes.contains(&"context".to_string()), "{classes:?}");
    }

    #[test]
    fn country_instruments_smoke() {
        let Some(mut client) = client() else { return };
        let result = match super::country_instruments(&mut client, "fr") {
            Ok(r) => r,
            Err(e) if e.contains("shared memory") => return eprintln!("skipped: {e}"),
            Err(e) => panic!("country_instruments failed: {e}"),
        };
        assert_eq!(result["country"], "FR");
        for row in result["instruments"].as_array().unwrap() {
            assert!(row["years"].is_array(), "{row}");
            assert!(row["articles"].is_i64(), "{row}");
        }
    }

    /// The reader: an instrument's units, then the first article's versions.
    #[test]
    fn instrument_reader_smoke() {
        let Some(mut client) = client() else { return };
        let Ok(rows) = client.query(
            "SELECT i.id::text FROM instruments i
             WHERE EXISTS (SELECT 1 FROM legal_units u WHERE u.instrument_id = i.id) LIMIT 1",
            &[],
        ) else {
            return;
        };
        let Some(row) = rows.first() else { return };
        let id: String = row.get(0);
        let toc = super::instrument_articles(&mut client, &id).unwrap();
        assert_eq!(toc["instrument"]["id"], id.as_str());
        let units = toc["units"].as_array().unwrap();
        assert!(!units.is_empty());
        let unit = units[0]["unit_id"].as_str().unwrap();
        let versions = super::unit_versions(&mut client, unit).unwrap();
        for v in versions["versions"].as_array().unwrap() {
            assert!(v["texts"].is_array(), "{v}");
        }
        assert!(
            super::instrument_articles(&mut client, "00000000-0000-0000-0000-000000000000")
                .is_err()
        );
    }
}
