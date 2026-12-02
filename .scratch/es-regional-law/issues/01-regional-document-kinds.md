# 01 — Spanish document kinds for regional jurisdictions

Status: ready-for-agent
Type: task (code)
Blocked by: —

## Why

A contributed document filed under a Spanish region (`ES-PV`, `ES-CB`, …) gets the **generic** kind table (`law`, `regulation`, `ministerial_order`, …), not Spain's. Checked on 26 November 2026:

```
kinds_for("ES")    -> ley, real_decreto, orden, convenio_colectivo, circular, consulta_vinculante, other
kinds_for("ES-PV") -> law, regulation, ministerial_order, collective_agreement, guidance, other   (DEFAULT_KINDS)
```

`kinds_for` (`Nomotheca-RAG/ingest/src/nomotheca_ingest/core/contributed/kinds.py`) looks the jurisdiction up by exact code and falls back to `DEFAULT_KINDS`. Spain's table also lacks the kinds regional law comes in: a regional *decreto* is not a *real decreto*, and *normas forales* have no kind at all.

## What to do

1. **`kinds_for`:** for a child jurisdiction (`ES-PV`), use the parent country's table (`ES`) before `DEFAULT_KINDS`. Derive the parent from the code prefix, or from `jurisdictions.parent_id` if the module already reads the database (it does not today; the prefix is enough).
2. **Spain's table:** add to `EsAdapter.contributed_kinds` (`countries/es/adapter.py`), at these levels:

   | Kind | Level |
   |---|---|
   | `ley_foral` | STATUTE |
   | `norma_foral` | STATUTE |
   | `decreto_legislativo` | STATUTE |
   | `decreto_ley` | STATUTE |
   | `decreto_foral_legislativo` | STATUTE |
   | `decreto` | GOVERNMENT_REGULATION |
   | `decreto_foral` | GOVERNMENT_REGULATION |
   | `resolucion` | MINISTERIAL_ORDER |

   Keep the existing kinds and their order rules (hierarchy order, `other` last).
3. **Source code:** `source_code_for("ES-PV")` gives `ES-PV-CONTRIB`, one source row per region. That is fine, but confirm `ensure_source` creates it under the region's jurisdiction id.
4. **Everything that reads the table:** the UI's kind select and any `job_types.json` / `nomergon job-types --write` output that lists kinds. Regenerate what is generated.
5. **Tests** in `Nomotheca-RAG/ingest/tests`:
   - `kinds_for("ES-PV")` equals `kinds_for("ES")`;
   - `trust_class_for("ES-CB", "decreto") == EVIDENCE`;
   - `trust_class_for("ES-CB", "other") == GUIDANCE`;
   - an unknown region (`XX-YY`) still gets `DEFAULT_KINDS`.

   Run the ingest suite (`cd Nomotheca-RAG/ingest && uv run pytest`) and the worker suite (`cd Nomergon-worker && uv run pytest`).
6. **Deploy to the worker:** `make worker-update` (rebuilds the image in about a minute). Then check from inside the container:
   ```bash
   podman exec nomergon-worker-direct /app/.venv/bin/python -c \
     "from nomotheca_ingest.core.contributed.kinds import kinds_for; print(list(kinds_for('ES-PV')))"
   ```

## Done when

`kinds_for('ES-PV')` inside the worker lists the Spanish kinds including `decreto` and `norma_foral`, and the tests pass.

## Log

| Date | What | Result |
|---|---|---|
