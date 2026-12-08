---
name: debug-phoenix-trace
description: Diagnose a Nomoscope workflow run from an Arize Phoenix trace id — inspect the trace's spans straight in the phoenix DB (Postgres in the podman container), cross-check the legislation corpus, and identify which known failure mode caused a not_found. Use whenever the user gives a Phoenix trace id or asks why a workflow run failed.
argument-hint: <trace-id>
---

# Debug a workflow run from a Phoenix trace id

The argument is a Phoenix trace id (32 hex chars, e.g. `0eeb79ae87efb09d1156918824483f43`).
Inspect it straight in the `phoenix` DB inside the shared Postgres container
(`nomotheca-legislation-db`, host port 5434) — faster and more scriptable than the UI.
The dev box runs Podman; with Docker the same commands start with `docker exec`.

## 1. Inspect the trace

```bash
# Locate the trace (project + wall-clock)
podman exec nomotheca-legislation-db psql -U jrc -d phoenix -c "
  SELECT t.trace_id, p.name, t.start_time, t.end_time
  FROM traces t JOIN projects p ON p.id = t.project_rowid
  WHERE t.trace_id = '<TRACE_ID>';"

# Span timeline — the pipeline steps appear as span names: frame, retrieve,
# propose, first_pass, widen, critique, scout, locate, diff, enqueue
# (national_team_source or derived for a run that short-circuits). Look for
# the span whose duration dominates and for repeated scout→locate→propose
# (the gap-fill loop)
podman exec nomotheca-legislation-db psql -U jrc -d phoenix -c "
  SELECT s.name, s.span_kind, s.status_code, s.start_time, s.end_time
  FROM spans s JOIN traces t ON t.id = s.trace_rowid
  WHERE t.trace_id = '<TRACE_ID>' ORDER BY s.start_time;"

# Step inputs/outputs live in spans.attributes (JSONB):
# attributes->'input'->>'value' and attributes->'output'->>'value'
# are the step's JSON payloads. Key reads:
# - propose output: found=false + reasoning → retrieval never surfaced the act
# - critique output: issues[] + verdict
# - scout output: queries / urls / candidate_ids / ingested / errors —
#   errors like "embeddings build timed out" or discarded candidate ids
#   in urls are usually the root cause
# - locate output: located — the named sources found in the corpus we hold
# - diff output: routing (unchanged / changed / new / not_found / provisional /
#   national_team_source / derived)
podman exec nomotheca-legislation-db psql -U jrc -d phoenix -t -c "
  SELECT jsonb_pretty(s.attributes) FROM spans s
  JOIN traces t ON t.id = s.trace_rowid
  WHERE t.trace_id = '<TRACE_ID>' AND s.name = 'scout';"

# Which model really answered (compare with the model the run was asked for,
# and with eval.runs.resolved_model for an evaluation run)
podman exec nomotheca-legislation-db psql -U jrc -d phoenix -c "
  SELECT DISTINCT s.name, s.attributes->'llm'->>'model_name'
  FROM spans s JOIN traces t ON t.id = s.trace_rowid
  WHERE t.trace_id = '<TRACE_ID>' AND s.attributes->'llm' IS NOT NULL;"
```

## 2. Cross-check the legislation DB

Most `not_found` runs are corpus problems, not LLM problems:

```bash
# Chunk + embedding coverage of an instrument the scout claims it ingested
# (chunks without embeddings are invisible to the vector leg of retrieval)
podman exec nomotheca-legislation-db psql -U jrc -d legislation -c "
  SELECT i.national_id, count(DISTINCT c.id) chunks, count(DISTINCT e.chunk_id) embedded
  FROM instruments i
  JOIN legal_units lu ON lu.instrument_id = i.id
  JOIN legal_unit_versions v ON v.legal_unit_id = lu.id
  JOIN unit_texts ut ON ut.version_id = v.id
  JOIN chunks c ON c.unit_text_id = ut.id
  LEFT JOIN embeddings e ON e.chunk_id = c.id
  WHERE i.national_id = '<ID>' GROUP BY i.national_id;"

# Is the value anywhere in the corpus at all? (regex over chunk content)
podman exec nomotheca-legislation-db psql -U jrc -d legislation -c "
  SELECT c.id, left(c.content, 120)
  FROM chunks c WHERE c.content ~ '<VALUE_REGEX>';"
# If 0 rows: the act that sets the value was never ingested → gap-fill it,
# e.g. cd Nomotheca-RAG/ingest && uv run python -m nomotheca_ingest.cli \
#      instrument fr LEGIARTI…/JORFTEXT…
```

## 3. Known failure modes

(a) **Embeddings backlog.** The scout ingests an instrument but the follow-up
embeddings build times out — new chunks then exist without vectors, and the
retrieval retry ranks old embedded chunks above them (the vector top-3 slot
only reaches embedded chunks). Clear the backlog with an `embed` job, which
embeds exactly the chunks that have no vector, on the worker's GPU:

```bash
cd Nomergon-worker && uv run nomergon submit embed --wait
# or inside the worker: podman exec nomergon-worker-cdi /app/.venv/bin/nomergon submit embed --wait
```

Never hand-run `cli embeddings build` while the worker is embedding or an
evaluation is running: there is one GPU. The scout's own limit is
`WORKFLOW_SCOUT_EMBED_TIMEOUT` (default 1800 s).

(b) **Id filtered out.** The scout's web search finds the right consolidated
code article but the id is discarded by the country `id_pattern` in
`scout_sources.py` — compare the `urls` list in the scout span against
`candidate_ids`.

(c) **The value genuinely lives elsewhere** (annual arrêté vs. code article) —
verify with the regex corpus search before touching pipeline code.

(d) **`no scout source rules for <CC>`** in the scout span's `errors`: the
country has no entry in `scout_sources.COUNTRY_SOURCES`, so gap-fill never ran. Add
one (domains, `id_pattern`, `act_kinds`, and `ingest_suffix`/`known_key` where
the portal id is not what the ingester fetches or not what the loader stores)
— see Step 5 of the `add-country` skill.

(e) **The parameter has no legal source at all.** Values the national team
assumes rather than reads off a law (LT childcare fees, set by municipal
council resolutions) will be `not_found` on every run forever. Tell-tale: the
regex/term search finds the concept only in incidental clauses, and the
parameter's own description points at a non-legislative schedule. The fix is
not retrieval — flag it `source_type: national_team` in
`Nomoscope-agentic-workflow/pipeline/curation/<CC>.curation.yaml`, apply with
`curate-params`, and the run short-circuits to `national_team_source` before
spending an LLM call.

(f) **The scout searched nothing.** `WORKFLOW_SCOUT=off`, or Tavily answered
HTTP 432 (plan quota spent): the scout span says so once and makes no further
web call. Check the scout span's `queries` and `errors` before blaming the model.

(g) **The act is in the corpus but ranked below k.** The refusal names an act
we hold. The `locate` step should have put it in front of the retry: read its
`located` list. Empty means the need was worded so that neither the title nor
the article number matched.

(h) **No version in force on the reference date.** The article exists but its
versions start later or ended earlier. Check `legal_unit_versions.validity`
for the unit; an `in_force` parameter also gets versions starting by
31 December (`method="later_in_year"`).

(i) **`provisional`.** An `income_year` parameter whose finance act for the
year is not in the corpus: the value found is likely last year's. It is a
corpus state, not a model failure; ingest the act.

(j) **Guidance only.** Every citation is a `guidance` instrument: the critique
adds an informational issue, and the verdict and routing do not change. Not a
failure.

(k) **Rejected for a later amendment.** The critique's issues carry
`note: later amendment in view`: the quote comes from an amending provision
and a later text amends the same section. The run gets one more attempt; if it
still fails, the later text is the one to quote.

## 4. Verify the fix

Re-run just the affected parameter and compare the new trace with the same
queries. Without `--model` the run uses `WORKFLOW_MODEL` from `.env`, which is
usually billed: pass the model the failing run used on purpose, or
`mock/extractor` to check retrieval alone.

```bash
cd Nomoscope-agentic-workflow/pipeline && \
  uv run nomoscope-workflow run-targets '<model_target>' --year <system year> --model mock/extractor --force
```
