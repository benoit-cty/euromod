# 05 — Navarra

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Navarra (`ES-NC`)

20 parameters not found: 11 no checkable value, 3 in region, 3 in region, round number only (check by hand), 2 only in State law, 1 not in corpus. **Work list: 1.**

Notes:

- **Do not chase `tin_rg22_*` thresholds and rates** further. EUROMOD holds the State's general scale (see the spec's warning). Navarra's foral IRPF text (Decreto Foral Legislativo 4/2008) was ingested on 26 November and is not where these values come from.
- The real target is `$bsarg_rg22_basic_amt` (Renta Garantizada, 790.28 €/month in 2025): an annual update, probably in the Ley Foral de Presupuestos 2025 or a Navarra government agreement. The pipeline named *Ley Foral 16/2024* and *Decreto Foral 26/2018*.

Official sources:

- BON, Boletín Oficial de Navarra: `bon.navarra.es`
- LexNavarra, consolidated law: `lexnavarra.navarra.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bsarg_rg22_basic_amt` | Navarra GMI basic amount  | 790.28 | not in corpus |  | held: Ley Foral 15/2016 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-NC
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
