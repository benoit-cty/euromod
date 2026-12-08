# 02 — Pilot: one regional gazette document, end to end

Status: ready-for-agent
Type: task
Blocked by: 01

## Why

No Spanish regional text has yet entered the corpus as a contributed document. Before eight agents do it in parallel, one agent proves the path and finds the traps:

- PDF versus HTML parsing;
- articles split into units;
- `valid_from`;
- how editions chain;
- the value check.

## What to do

1. **Pick the pilot:** Cantabria, `$bchrg_reg13_*` (regional child benefit). The pipeline asked for *Decreto 23/2007* on 9 parameters, and it is not in BOE's consolidated database. Find it on the Boletín Oficial de Cantabria (`boc.cantabria.es`), plus whatever later act sets the 2025 amounts. Follow the spec's loop and rules.
2. **Ingest the HTML version if the gazette offers one, otherwise the PDF,** as a contributed document under `ES-CB`, kind `decreto`.
3. **Inspect what was loaded** (read-only SQL):
   - number of units;
   - their citations (are articles cut as `Artículo 1`, `Artículo 2`…?);
   - one unit's text;
   - `valid_from`;
   - the source-trust class (must be `evidence`).
4. **Embed** (`nomergon submit embed --wait`), then run `tools/value_check.py ES-CB`.
5. **Try a second edition** of the same text only if one is needed for 2025, and check how `contributed/series.py` chained them.
6. **Write findings under `## Answer`:**
   - what parsed well and what did not;
   - whether HTML or PDF is better on this gazette;
   - any field the spec's command gets wrong;
   - corrections to make to `spec.md`. Make them yourself if they are factual: commands, field names.

   If parsing is unusable (one unit for the whole decree, or tables torn apart), say exactly how, set `Status: needs-info`, and stop. The region issues must not start on a broken path.

## Done when

At least one Cantabria parameter that was `only in State law` or `round number only` reads `in region` from a provision of the ingested decree, and the Answer section says whether the region issues can start.

## Log

| Date | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Parameters it serves | Value check after |
|---|---|---|---|---|---|---|---|---|
