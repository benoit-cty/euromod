"""The re-applied schema files are named the same way in the three places that record or check them."""

import re
from pathlib import Path

from nomoscope_workflow import paramdb, schema_files

ROOT = Path(__file__).resolve().parents[3]
KEYS = [schema_files.OPS_SCHEMA, schema_files.PARAMS_SCHEMA, schema_files.EVAL_SCHEMA]


def test_keys_are_repository_paths():
    for key in KEYS:
        assert (ROOT / key).is_file(), key
    assert ROOT / schema_files.PARAMS_SCHEMA == paramdb.SCHEMA_SQL


def test_makefile_upgrades_the_same_files_in_order():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    block = re.search(r"^SCHEMA_FILES = (.*?)\n\n", makefile, re.S | re.M)
    assert block, "SCHEMA_FILES not found in the Makefile"
    assert block.group(1).replace("\\", " ").split() == KEYS


def test_review_ui_checks_the_same_files():
    rust = (ROOT / "Nomoscope-agentic-workflow/ui/src-tauri/src/schema_check.rs").read_text(encoding="utf-8")
    assert re.findall(r'^\s*"([^"]+\.sql)",$', rust, re.M) == KEYS
