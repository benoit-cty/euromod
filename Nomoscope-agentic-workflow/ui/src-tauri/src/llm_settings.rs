//! The LLM settings dialog: which models are the default and the roles' models,
//! which models the pickers offer, and the address and routing of an
//! OpenAI-compatible endpoint, changed while everything runs.
//!
//! The app never holds a key and never talks to a model (ADR 0004): it writes
//! `ops.llm_settings` through `ops.set_llm_settings` (one transaction, every
//! change audited under the login in `ops.llm_setting_changes`, any key or
//! worker setting refused), and the worker lays those settings over its `.env`
//! for each new job. What the worker makes of them comes back through rows it
//! publishes: `ops.worker_models.problem` (why a model cannot be called) and
//! `ops.workers.llm_settings` (its `.env`'s LLM settings, the endpoints whose
//! key it holds, the app settings it ignores). Compiled into the RAG chat too.

use crate::pg::{describe, rows_to_json};
use postgres::GenericClient;
use serde::Deserialize;
use serde_json::{json, Value};

#[derive(Deserialize)]
pub struct SavePayload {
    /// `{SETTING: "value" | null}`; null or "" goes back to the worker's `.env`.
    pub changes: Value,
}

/// A missing relation means a database the new worker has not started on yet.
fn explain(e: postgres::Error) -> String {
    let text = describe(e);
    if text.contains("does not exist") {
        format!(
            "{text}. This database has no LLM settings yet: they appear when an up-to-date \
             worker starts on it (it applies ops_schema.sql)."
        )
    } else {
        text
    }
}

/// The app's settings, the worker's view of them, the models it publishes
/// with their problems, and the latest changes.
pub fn load<C: GenericClient>(client: &mut C) -> Result<Value, String> {
    let overrides = client
        .query(
            "SELECT key, value, set_by, set_at::text AS set_at FROM ops.llm_settings ORDER BY key",
            &[],
        )
        .map_err(explain)?;
    let changes = client
        .query(
            "SELECT key, old_value, new_value, changed_by, changed_at::text AS changed_at
             FROM ops.llm_setting_changes ORDER BY id DESC LIMIT 25",
            &[],
        )
        .map_err(explain)?;
    // The worker that heartbeat last and has published its settings.
    let worker = client
        .query(
            "SELECT worker_id, llm_settings,
                    heartbeat_at > now() - interval '60 seconds' AS alive
             FROM ops.workers WHERE llm_settings IS NOT NULL
             ORDER BY heartbeat_at DESC LIMIT 1",
            &[],
        )
        .map_err(explain)?;
    let models = client
        .query(
            "SELECT model, is_default, problem FROM ops.worker_models
             WHERE kind = 'llm' ORDER BY is_default DESC, model",
            &[],
        )
        .map_err(explain)?;
    Ok(json!({
        "overrides": rows_to_json(&overrides)?,
        "changes": rows_to_json(&changes)?,
        "worker": rows_to_json(&worker)?.into_iter().next(),
        "models": rows_to_json(&models)?,
    }))
}

/// Save a set of changes in one call: all of them or, if one is refused, none.
/// Returns the settings as they now are.
pub fn save<C: GenericClient>(client: &mut C, payload: &SavePayload) -> Result<Value, String> {
    if !payload.changes.is_object() {
        return Err("LLM settings: expected {\"SETTING\": value}".to_string());
    }
    let row = client
        .query_one(
            "SELECT ops.set_llm_settings($1::jsonb)",
            &[&payload.changes],
        )
        .map_err(|e| format!("nothing was saved: {}", explain(e)))?;
    Ok(row.get::<_, Value>(0))
}

#[cfg(test)]
mod tests {
    use super::*;
    use postgres::{Client, NoTls};

    fn test_client() -> Option<Client> {
        let url = std::env::var("WORKFLOW_DATABASE_URL")
            .unwrap_or_else(|_| "postgresql://jrc:jrc@localhost:5434/legislation".to_string());
        let mut client = Client::connect(&url, NoTls).ok()?;
        let ready = client
            .query_one(
                "SELECT to_regprocedure('ops.set_llm_settings(jsonb)') IS NOT NULL",
                &[],
            )
            .ok()?;
        ready.get::<_, bool>(0).then_some(client)
    }

    /// Save, read back, refuse a key — inside a transaction that is rolled
    /// back, so a running worker never sees it (skipped without the schema).
    #[test]
    fn save_load_and_refuse_a_key() {
        let Some(mut client) = test_client() else {
            eprintln!("skipped: no database with ops.set_llm_settings");
            return;
        };
        let mut tx = client.transaction().unwrap();
        tx.execute("DELETE FROM ops.llm_settings", &[]).unwrap();
        let saved = save(
            &mut tx,
            &SavePayload {
                changes: json!({"WORKFLOW_MODEL": "mock/extractor", "LOCAL_LLM_BASE_URL": "http://h:1/v1"}),
            },
        )
        .unwrap();
        assert_eq!(saved["WORKFLOW_MODEL"], "mock/extractor");
        let loaded = load(&mut tx).unwrap();
        assert_eq!(loaded["overrides"].as_array().unwrap().len(), 2);
        assert_eq!(loaded["changes"][0]["key"], "LOCAL_LLM_BASE_URL");

        tx.execute("SAVEPOINT refused", &[]).unwrap();
        let err = save(
            &mut tx,
            &SavePayload {
                changes: json!({"WORKFLOW_MODEL": null, "JRC_LLM_API_KEY": "k"}),
            },
        )
        .unwrap_err();
        assert!(err.contains("JRC_LLM_API_KEY"), "{err}");
        tx.execute("ROLLBACK TO SAVEPOINT refused", &[]).unwrap();
        tx.rollback().unwrap();
    }
}
