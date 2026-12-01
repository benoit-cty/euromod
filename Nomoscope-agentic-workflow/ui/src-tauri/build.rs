use std::path::Path;

fn main() {
    // The legislation-DB migrations this build expects the database to have
    // recorded (schema_check.rs): one name per Nomotheca-RAG/db/migrations/*.sql.
    let dir = Path::new("../../../Nomotheca-RAG/db/migrations");
    println!("cargo:rerun-if-changed={}", dir.display());
    let mut names: Vec<String> = std::fs::read_dir(dir)
        .map(|entries| {
            entries
                .filter_map(|e| e.ok())
                .filter_map(|e| {
                    let name = e.file_name().into_string().ok()?;
                    name.strip_suffix(".sql").map(str::to_string)
                })
                .collect()
        })
        .unwrap_or_default();
    names.sort();
    let out = Path::new(&std::env::var("OUT_DIR").unwrap()).join("migrations.rs");
    let list: Vec<String> = names.iter().map(|n| format!("{n:?}")).collect();
    std::fs::write(
        out,
        format!("pub const MIGRATIONS: &[&str] = &[{}];\n", list.join(", ")),
    )
    .unwrap();

    tauri_build::build()
}
