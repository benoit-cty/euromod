"""Which version of each re-runnable schema file a database has: ``public.schema_files``.

The legislation DB's one-shot changes are numbered migrations, recorded in
``schema_migrations``. The ops, params and eval schemas are instead whole files
that are re-applied (``nomergon init-db``, ``nomoscope-workflow init-param-db``,
``nomokrisis-eval init-db``, ``make upgrade``). Each application records the
file's sha256 here, so ``make upgrade`` can skip an unchanged file and the
review UI can tell that the database is older than the code it was built from.

The key is the file's path from the repository root, the same in the
Makefile, here and in the UI (``ui/src-tauri/src/schema_check.rs``).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import psycopg

#: Created by whichever applies a schema file first; readable by every login
#: (the UI reads it with the analyst's own).
DDL = """
CREATE TABLE IF NOT EXISTS public.schema_files (
    file       text PRIMARY KEY,
    sha256     text NOT NULL,
    applied_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT ON public.schema_files TO PUBLIC;
"""

OPS_SCHEMA = "Nomergon-worker/db/ops_schema.sql"
PARAMS_SCHEMA = "Nomoscope-agentic-workflow/pipeline/db/params_schema.sql"
EVAL_SCHEMA = "Nomokrisis-evaluation_pipeline/db/eval_schema.sql"


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(conn: psycopg.Connection[Any], key: str, path: Path) -> None:
    """Record that ``path`` (repository path ``key``) was just applied, in the caller's transaction."""
    conn.execute(DDL)
    conn.execute(
        """
        INSERT INTO public.schema_files (file, sha256) VALUES (%s, %s)
        ON CONFLICT (file) DO UPDATE SET sha256 = EXCLUDED.sha256, applied_at = now()
        """,
        (key, sha256_of(path)),
    )
