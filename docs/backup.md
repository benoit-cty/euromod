# Backup and restore

Run every command from the repo root. Dumps go to `../backups/`, beside the checkout, so they can never be committed.
On a remote server (JRC's PostgreSQL, run by JRC's IT team) backups are the server's; the commands below are for a local stack.

All persistent state lives in the one Postgres 17 + pgvector container (`nomotheca-legislation-db`, port 5434), which holds two databases:

- `legislation` — the RAG corpus (`public` schema), plus the `params` schema (parameters, review queue, decisions), the `eval` schema (golden set, evaluation runs) and the `ops` schema (jobs, worker state). `make upgrade` creates and updates them all.
- `phoenix` — Arize Phoenix trace storage.

## Backup

Logical dump (recommended — portable across Postgres versions, works while the stack is running):

```bash
mkdir -p ../backups
podman exec nomotheca-legislation-db pg_dump -U jrc -Fc -d legislation > ../backups/legislation_$(date +%Y%m%d).dump
podman exec nomotheca-legislation-db pg_dump -U jrc -Fc -d phoenix     > ../backups/phoenix_$(date +%Y%m%d).dump
```

`-Fc` (custom format) is compressed and restorable with `pg_restore`, including selective/parallel restore. For a plain-SQL dump instead (diff-friendly, restorable with `psql`):

```bash
podman exec nomotheca-legislation-db pg_dump -U jrc -d legislation > ../backups/legislation_$(date +%Y%m%d).sql
```

Whole-cluster alternative (both databases + roles in one file):

```bash
podman exec nomotheca-legislation-db pg_dumpall -U jrc > ../backups/cluster_$(date +%Y%m%d).sql
```

Volume-level (cold) backup — stop the DB first for a consistent snapshot; faster for full-disaster recovery but not portable across Postgres major versions:

```bash
podman stop nomotheca-legislation-db
podman run --rm -v euromod_pgdata:/data -v "$(pwd)/../backups":/backup:z docker.io/library/alpine \
  tar czf /backup/pgdata_$(date +%Y%m%d).tar.gz -C /data .
podman start nomotheca-legislation-db
```

(`euromod_pgdata` is the Compose-generated volume name for this repo directory — check with `podman volume ls | grep pgdata` if you cloned it elsewhere.)

## Restore

Into a running stack, from a custom-format dump (`--clean --if-exists` drops existing objects first, so this also works for overwriting a stack that already has data):

```bash
podman exec -i nomotheca-legislation-db pg_restore -U jrc -d legislation --clean --if-exists < ../backups/legislation_20260901.dump
podman stop nomoscope-phoenix

podman exec -i nomotheca-legislation-db psql -U jrc -d postgres -c "DROP DATABASE IF EXISTS phoenix;"
podman exec -i nomotheca-legislation-db psql -U jrc -d postgres -c "CREATE DATABASE phoenix OWNER jrc;"
podman exec -i nomotheca-legislation-db pg_restore -U jrc -d phoenix < ../backups/phoenix_20260901.dump

podman start nomoscope-phoenix
```

From a plain-SQL dump:

```bash
podman exec -i nomotheca-legislation-db psql -U jrc -d legislation < ../backups/legislation_20260901.sql
```

From scratch (e.g. after `podman-compose down -v`): bring the stack up first so the init scripts create the base `legislation`/`phoenix` databases, then restore — `pg_restore --clean` (or the dump's own `DROP SCHEMA`/`CREATE SCHEMA` statements) recreates `params`/`eval` along with everything else, so there's no need to run the app-level schema bootstraps separately first.

```bash
podman-compose up -d
podman exec -i nomotheca-legislation-db pg_restore -U jrc -d legislation --clean --if-exists < ../backups/legislation_20260901.dump
podman exec -i nomotheca-legislation-db pg_restore -U jrc -d phoenix     --clean --if-exists < ../backups/phoenix_20260901.dump
```

Volume-level restore (full disaster recovery — replaces everything, matching Postgres major version required):

```bash
podman-compose down
podman volume rm euromod_pgdata
podman run --rm -v euromod_pgdata:/data -v "$(pwd)/../backups":/backup:z docker.io/library/alpine \
  tar xzf /backup/pgdata_20260901.tar.gz -C /data
podman-compose up -d
```

## Notes

- With Docker, replace `podman` by `docker` and `podman-compose` by `docker compose` (container and volume names are the same; [docker.md](docker.md)). A database lives in one engine's volume: move it between engines with a dump.

- `podman-compose down -v` deletes the `pgdata` volume — never run it without a recent backup once a run holds real (non-seed) data.
- Everything is in the database: the review queue (`params.review_queue`), the decisions (`params.review_decisions`), the golden set (`eval.golden_selections`, `eval.golden_cases`), evaluation runs and the job log (`ops.*`). Nothing runtime lives on a workstation; the only file the UI writes is the EUROMOD export of accepted values, one per country, where the analyst chooses.
