# 03 — País Vasco

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## País Vasco (`ES-PV`)

26 parameters not found: 12 no checkable value, 10 only in State law, 4 in region, round number only (check by hand). **Work list: 5.**

Notes:

- **Do not ingest foral IRPF texts for `tin_rg21_*`.** EUROMOD holds the State's general scale for these (see the spec's warning). The checker finding them `only in State law` is the expected answer, not a gap. Leave them for issue 11.
- Work the `bchrg_reg21_*` child benefits instead. The pipeline named Gobierno Vasco *Decreto 30/2015* and *Decreto 27/2023* (ayudas a familias con hijos), published in the BOPV. Neither is in BOE's consolidated database.
- Basque texts are bilingual. Ingest the Spanish (`es`) version.

Official sources:

- BOPV, Boletín Oficial del País Vasco (Gobierno Vasco decrees): `euskadi.eus/bopv`
- BOTHA (Álava): `araba.eus/botha`
- BOB (Bizkaia): `bizkaia.eus`
- BOG (Gipuzkoa): `egoitza.gipuzkoa.eus/gao-bog`
- Legegunea, Basque legislation portal: `legegunea.euskadi.eus`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bchrg_reg21_amt1` |  | 1200.0 | only in State law | LIRPF Artículo 81 | not held: Decreto 27/2023 |
| `$bchrg_reg21_amt2` |  | 2400.0 | only in State law | LIRPF Artículo 58 | not held: Decreto 27/2023; Decreto 30/2015 |
| `$bchrg_reg21_lim1` |  | 20000.0 | only in State law | LIRPF Disposición adicional quincuagésima octava | not held: Decreto 30/2015 |
| `$bchrg_reg21_amt4` |  | 2000.0 | round number only | Ley 14/2022 País Vasco Disposición derogatoria | not held: Decreto 30/2015 |
| `$bchrg_reg21_lim2` |  | 30000.0 | round number only | 8/2024 Disposición adicional decimoséptima | not held: Decreto 30/2015; Decreto 27/2023 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-PV
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
