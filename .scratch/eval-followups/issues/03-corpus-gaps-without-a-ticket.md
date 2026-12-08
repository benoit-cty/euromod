# 03 — Corpus gaps with no ticket

Status: needs-triage
Type: task

Source: `.scratch/corpus-gaps-20261126/REPORT.md`, the analysis of 26 November 2026 on the shared database
(`nomos-core`): 397 parameters whose latest outcome was "not found". Spain's regional gaps became
`.scratch/es-regional-law/`. These are the rest. The per-parameter rows are in
`.scratch/corpus-gaps-20261126/not_found_parameters.csv`.

1. **Ireland: no current text of the Taxes Consolidation Act 1997.** The corpus holds `1997/act/39` as enacted only
   (checked in the dev database). The Law Reform Commission publishes no revised version of it, so the adapter's
   revised-acts path does not help; 5 Irish parameters need the current wording. No source has been identified.
2. **France: two articles of the Code de la sécurité sociale are not held**, R821-2 and D834-1 (checked in the dev
   database). Each is named by one parameter. They need their `LEGIARTI` ids to be ingested.
3. **Lithuania: 16 ingests failed** during the runs, all on a `<id>/asr` reference (listed in the report). Not
   investigated: whether the id form is wrong or TAR has no consolidated text for these acts.
4. **Spain: 8 parameters hit "embeddings build failed"** in the scout's ingest. Not investigated. The builds now take
   an advisory lock so that one model build uses the GPU at a time, which may have removed the cause; re-run before
   looking further.
5. **Spain: 33 national parameters are not found although the acts they name are held.** A retrieval question, set
   out of scope in `.scratch/es-regional-law/spec.md`.

Also recorded in the report and already tracked elsewhere: the Balearic Ley 1/2014 ingested by mistake
(`.scratch/es-regional-law/issues/11-rerun-and-measure.md`), and the 2021 wording of Lithuania's income tax law, left
out by design (`EUROMOD_WINDOW_START`).
