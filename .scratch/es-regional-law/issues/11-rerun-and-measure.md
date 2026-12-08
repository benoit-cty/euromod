# 11 — Re-run the parameters and measure; open questions

Status: ready-for-human
Type: task
Blocked by: 03, 04, 05, 06, 07, 08, 09, 10

## Why a human

Re-running the pipeline spends LLM budget, and the open questions below need EUROMOD's Spain team. Agents do neither.

## 1. Re-run

Re-run the Spanish regional parameters that agents changed, plus the 20 whose missing act was ingested on 26 November 2026. That is every parameter whose region issue logs an ingest, or that `tools/value_check.py` now reports `in region`.

- Same model and year as the 10–11 November run, for a fair comparison: system year 2025.
- Submit one `workflow` job per batch of targets through the worker (`nomergon submit workflow targets=… year=2025 model=…`), or from the review UI.

Then compare:

- **Not found:** 271 regional parameters before, against the count after.
- **Value check:** `.venv/bin/python .scratch/es-regional-law/tools/value_check.py all --quiet`, against `baseline_20261126.csv`.
- **Mistakes:** whatever proposals cite a newly ingested act. Check a sample by hand: right region, right year, quote matches.

## 2. Questions for EUROMOD's Spain team

1. **País Vasco and Navarra income tax.** `tin_rg21_*` and `tin_rg22_*` hold the State's general scale (Ley 35/2006, art. 63), not the foral scales the territories apply. Is that deliberate? If so, these parameters should be marked as a model convention (`national_team_source` in `curation/ES.curation.yaml`) rather than left `not_found` forever.
2. **The 144 zero and placeholder parameters** (unused tax brackets, `99999999999`, benefits a region does not have). Should the pipeline route them from EUROMOD's own data instead of searching law that states nothing? This is a pipeline change, a separate effort.

## 3. Clean-up

- Delete agents' `MISTAKE` rows, and the Balearic Ley 1/2014 (`BOE-A-2014-3754`, assistance dogs). There is no delete command; it needs SQL by the owner, cascading from the instrument to its units, versions, texts, chunks and embeddings. Write it carefully and run it in a transaction.
- Close `.scratch/es-autonomous-communities/issues/06` if the BOE daily-gazette fallback is confirmed to work.

## Answer
