# 12 — Budget acts from the daily gazette: what remains, and the regional golden cases

Status: ready-for-human
Type: task
Blocked by: —

## Where this comes from

The effort `es-autonomous-communities` (September–November 2026) is closed: regions are child jurisdictions, retrieval
is scoped by the parameter's region, the resolver knows regional aliases (ADR 0003), and an act BOE published but never
consolidated is read from the daily gazette (`countries/es/diario.py`, with the fallback in `countries/es/fetcher.py`
when the consolidated API answers 404). Four things were left open. Checked on 8 December 2026 against the code and the
dev database.

## Open

1. **The regional golden cases still expect `not_found`, and the acts are now in the corpus.** The five budget acts are
   ingested in the dev database: Asturias `BOE-A-2025-3124`, País Vasco `BOE-A-2025-940`, Madrid `BOE-A-2025-5524`,
   Aragón `BOE-A-2025-12536`, Canarias `BOE-A-2023-5961`. Golden cases 14, 16 and 17 of `golden_set_ES.md`
   (`es_bsarg_rg24_basic_amt`, `es_bsarg_rg53_amt1`, `es_bsarg_rg70_amt1`) are verified and expect `not_found`.
   Decide per case whether the amount is now stated in the region's own act. If it is, the case becomes a positive that
   must cite that act (Aragón: 802 €/month from `DL 1/2025 Aragón`; Balears and Canarias: the adversarial pair with the
   same 733,60 €). That is a change of ground truth, so it goes through the selection and a human re-verification.
   Balears has no budget act among the five: check whether its amount is stated anywhere in scope before changing it.
2. **Nothing closes last year's budget law.** A gazette text has one version with an open end, so Canarias's Ley 7/2022
   (in force 1 January 2023) is still open-ended beside any later budget law. Decide before ingesting two vintages for
   one region: close the older version at the successor's `fecha_vigencia` on ingest, or accept overlapping versions and
   let the critique's budget-act window arbitrate.
3. **An ELI of an unconsolidated act is still refused.** `EsResolver._boe_id` raises for an ELI that BOE publishes but
   does not consolidate (`countries/es/resolver.py`); only a bare `BOE-A-…` id reaches the gazette fallback. The step
   that was planned, and not built: return a reference the fetcher sends to the gazette, so the scout can pass the ELI
   it found.
4. **Is the shared database in the same state?** Points 1 and 2 were checked on the dev database only. Run the same
   check on `nomos-core` before changing a golden case.

## Not open

- The golden cases themselves: all five regional cases are verified (`eval.golden_cases`, dev database).
- Regional decretos, órdenes and resoluciones that BOE does not carry: issues 03–10.

## Answer
