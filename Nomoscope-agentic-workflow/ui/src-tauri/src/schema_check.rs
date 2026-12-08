//! Is the database as recent as the code this app was built from?
//!
//! A colleague who pulls new code gets queries against tables, columns and
//! views their database does not have yet (`eval.run_headline`, 1 Dec 2026),
//! and the page that needs them fails. `make upgrade` (also run by `make ui`,
//! `make up-*` and `make worker-update`) brings the database up to the
//! checkout; this check says, at startup, what is still behind and how to fix
//! it. It never changes anything: the UI holds the analyst's login (ADR 0004).
//!
//! Two kinds of change exist. The legislation DB's numbered migrations are
//! recorded in `schema_migrations`; the list this app expects is read from
//! `Nomotheca-RAG/db/migrations/` by `build.rs`. The ops, params and eval
//! schemas are whole files re-applied when they change, each recorded by its
//! sha256 in `public.schema_files` (`nomoscope_workflow/schema_files.py`, the
//! Makefile's `upgrade`); the files are compiled in here and hashed by the
//! server, so both sides hash the same bytes.

use postgres::Client;

include!(concat!(env!("OUT_DIR"), "/migrations.rs"));

/// (repository path, contents) of each re-applied schema file, the keys of
/// `public.schema_files`.
const SCHEMA_FILES: &[(&str, &str)] = &[
    (
        "Nomergon-worker/db/ops_schema.sql",
        include_str!("../../../../Nomergon-worker/db/ops_schema.sql"),
    ),
    (
        "Nomoscope-agentic-workflow/pipeline/db/params_schema.sql",
        include_str!("../../../pipeline/db/params_schema.sql"),
    ),
    (
        "Nomokrisis-evaluation_pipeline/db/eval_schema.sql",
        include_str!("../../../../Nomokrisis-evaluation_pipeline/db/eval_schema.sql"),
    ),
];

/// What the database lacks compared to this build: migration names and
/// schema-file paths, empty when it is up to date. A check that cannot run
/// (a login that may not read the bookkeeping tables) reports nothing rather
/// than a false alarm.
pub fn behind(client: &mut Client) -> Vec<String> {
    let mut missing = Vec::new();

    let migrations: Vec<&str> = MIGRATIONS.to_vec();
    if let Ok(rows) = client.query(
        "SELECT m FROM unnest($1::text[]) AS m
         WHERE m NOT IN (SELECT name FROM public.schema_migrations)
         ORDER BY m",
        &[&migrations],
    ) {
        missing.extend(
            rows.iter()
                .map(|r| format!("migration {}", r.get::<_, String>(0))),
        );
    }

    let files: Vec<&str> = SCHEMA_FILES.iter().map(|(f, _)| *f).collect();
    let bodies: Vec<&str> = SCHEMA_FILES.iter().map(|(_, b)| *b).collect();
    let recorded = client
        .query_one("SELECT to_regclass('public.schema_files') IS NOT NULL", &[])
        .map(|r| r.get::<_, bool>(0));
    match recorded {
        Ok(true) => {
            if let Ok(rows) = client.query(
                "SELECT e.file
                 FROM unnest($1::text[], $2::text[]) AS e(file, body)
                 LEFT JOIN public.schema_files s USING (file)
                 WHERE s.sha256 IS DISTINCT FROM encode(sha256(convert_to(e.body, 'UTF8')), 'hex')
                 ORDER BY e.file",
                &[&files, &bodies],
            ) {
                missing.extend(rows.iter().map(|r| r.get::<_, String>(0)));
            }
        }
        // Never upgraded since the table was introduced: every file is due.
        Ok(false) => missing.extend(files.iter().map(|f| f.to_string())),
        Err(_) => {}
    }
    missing
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn migrations_are_listed_in_order() {
        assert!(!MIGRATIONS.is_empty());
        assert!(MIGRATIONS.windows(2).all(|w| w[0] < w[1]));
        assert!(MIGRATIONS.iter().all(|m| !m.ends_with(".sql")));
    }

    /// Against the live stack after `make upgrade`: nothing is behind.
    /// Skips when the database is down.
    #[test]
    fn upgraded_database_is_not_behind() {
        let url = std::env::var("WORKFLOW_DATABASE_URL")
            .unwrap_or_else(|_| "postgresql://jrc:jrc@localhost:5434/legislation".to_string());
        let Ok(mut client) = crate::pg::connect(&url) else {
            return;
        };
        let missing = behind(&mut client);
        assert!(missing.is_empty(), "run `make upgrade`: {missing:?}");
    }
}
