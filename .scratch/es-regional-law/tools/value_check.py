"""Does the value EUROMOD holds for a Spanish regional parameter appear in the corpus?

Read-only. For each not-found Spanish parameter of one region (from
.scratch/corpus-gaps-20261126/not_found_parameters.csv), it renders the value
EUROMOD holds for 2025 the ways a Spanish text writes it (1.200,00 / 1200 /
9,5 for a 0.095 rate) and looks for it in the text of every provision of that
region that is in force on the date given, then in the State's (ES) provisions.

This is the acceptance test of the regional-law ingestion effort: a parameter
is "covered" when its value appears in a provision of its own region in force
on the date. It says nothing about whether the pipeline will find it.

Statuses: "in region" (every number found); "in region, round number only"
(found, but 400 or 18 % also appear by coincidence: open the provision);
"partly in region"; "only in State law"; "not in corpus"; and "no checkable
value" (0 or EUROMOD's 99999999999 placeholder: an unused bracket or a benefit
the region does not have, which no text states — not an ingestion target).

Usage (from the repo root, with the repo .env):
    .venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CB
    .venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CB --as-of 2025-07-01 --csv out.csv
    .venv/bin/python .scratch/es-regional-law/tools/value_check.py all
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[3]
GAPS = ROOT / ".scratch/corpus-gaps-20261126/not_found_parameters.csv"
REGIONS = {
    "Andalucía": "ES-AN", "Aragón": "ES-AR", "Asturias": "ES-AS", "Cantabria": "ES-CB", "Ceuta": "ES-CE",
    "Castilla y León": "ES-CL", "Castilla-La Mancha": "ES-CM", "Canarias": "ES-CN", "Cataluña": "ES-CT",
    "Extremadura": "ES-EX", "Galicia": "ES-GA", "Illes Balears": "ES-IB", "Región de Murcia": "ES-MC",
    "Comunidad de Madrid": "ES-MD", "Melilla": "ES-ML", "Navarra": "ES-NC", "País Vasco": "ES-PV",
    "La Rioja": "ES-RI", "Comunitat Valenciana": "ES-VC",
}


def database_url() -> str:
    for line in (ROOT / ".env").read_text().splitlines():
        m = re.match(r"\s*WORKFLOW_DATABASE_URL\s*=\s*(.+)", line)
        if m:
            return m.group(1).strip().strip("'\"")
    sys.exit("WORKFLOW_DATABASE_URL not found in .env")


def numbers(raw: str) -> list[float]:
    """The numbers a held value carries: a scalar, or the thresholds and rates of a schedule."""
    raw = (raw or "").strip()
    if not raw:
        return []
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return []
    found: list[float] = []

    def walk(v: object) -> None:
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, float)):
            found.append(float(v))
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)

    walk(value)
    return found


def trivial(n: float) -> bool:
    """Values a text never states as such: zero, one, EUROMOD's open-ended placeholders."""
    return n in (0.0, 1.0) or abs(n) >= 9_999_999


def spellings(n: float, is_rate: bool) -> list[str]:
    """How a Spanish legal text may write this number."""
    out: set[str] = set()

    def es(x: float) -> list[str]:
        forms = set()
        if abs(x - round(x)) < 1e-9:
            i = int(round(x))
            plain = str(i)
            dotted = f"{i:,}".replace(",", ".")
            forms |= {plain, dotted, dotted + ",00", plain + ",00"}
        else:
            for decimals in (1, 2, 3, 4):
                s = f"{x:,.{decimals}f}"
                if abs(float(s.replace(",", "")) - x) < 1e-9:
                    whole, frac = s.split(".")
                    forms |= {f"{whole.replace(',', '.')},{frac}", f"{whole.replace(',', '')},{frac}"}
                    if decimals == 1:
                        forms |= {f"{whole.replace(',', '.')},{frac}0", f"{whole.replace(',', '')},{frac}0"}
                    break
        return [f for f in forms if f]

    out |= set(es(n))
    if is_rate and 0 < n < 1:
        out |= set(es(round(n * 100, 6)))
    return sorted(out, key=len, reverse=True)


def weak(n: float, is_rate: bool) -> bool:
    """A round number turns up in unrelated text (a preamble, another amount); its match proves little."""
    x = round(n * 100, 6) if is_rate and 0 < n < 1 else n
    return abs(x - round(x)) < 1e-9 and (round(x) % 100 == 0 or abs(x) < 100)


def pattern(forms: list[str]) -> re.Pattern[str]:
    alts = "|".join(re.escape(f) for f in forms)
    # not part of a longer number: no digit, and no ".d" / ",d" continuation, on either side
    return re.compile(rf"(?<![\d.,])(?:{alts})(?![\d]|[.,]\d)")


def load_texts(conn: psycopg.Connection, code: str, as_of: date) -> list[tuple[str, str]]:
    return conn.execute(
        """
        SELECT u.citation, t.content
        FROM unit_texts t
        JOIN legal_unit_versions v ON v.id = t.version_id
        JOIN legal_units u ON u.id = v.legal_unit_id
        JOIN instruments i ON i.id = u.instrument_id
        JOIN jurisdictions j ON j.id = i.jurisdiction_id
        WHERE j.code = %s AND v.validity @> %s::date AND i.source_trust_class <> 'context'
          AND t.authenticity = 'authentic'
        """,
        (code, as_of),
    ).fetchall()


def check_region(conn, region_name: str, code: str, rows: list[dict], as_of: date, national) -> list[dict]:
    texts = load_texts(conn, code, as_of)
    results = []
    for r in rows:
        nums = [n for n in numbers(r["value_euromod_holds"]) if not trivial(n)]
        is_rate = "/1" in (r["unit"] or "") or "rate" in r["parameter"].lower() or "perc" in r["parameter"].lower()
        if not nums:
            results.append({**r, "status": "no checkable value", "where": ""})
            continue
        hits, national_hits = [], []
        for n in nums:
            pat = pattern(spellings(n, is_rate))
            cite = next((c for c, t in texts if pat.search(t)), None)
            hits.append(cite)
            if cite is None:
                national_hits.append(next((c for c, t in national if pat.search(t)), None))
        found = [h for h in hits if h]
        all_weak = all(weak(n, is_rate) for n in nums)
        if len(found) == len(nums):
            status = "in region, round number only (check by hand)" if all_weak else "in region"
        elif found:
            status = f"partly in region ({len(found)}/{len(nums)} numbers)"
        elif any(national_hits):
            status = "only in State law"
        else:
            status = "not in corpus"
        where = "; ".join(sorted(set(found)))[:200] or "; ".join(sorted({h for h in national_hits if h}))[:200]
        results.append({**r, "status": status, "where": where})
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("region", help="ES-CB, ES-PV, … or 'all'")
    ap.add_argument("--as-of", default="2025-07-01", help="date the provision must be in force (default 2025-07-01)")
    ap.add_argument("--csv", help="also write the per-parameter result to this CSV file")
    ap.add_argument("--quiet", action="store_true", help="print the summary only")
    args = ap.parse_args()
    as_of = date.fromisoformat(args.as_of)

    rows = [r for r in csv.DictReader(GAPS.open(encoding="utf-8")) if r["country"] == "ES" and r["region"] in REGIONS]
    wanted = list(REGIONS.items()) if args.region == "all" else [(n, c) for n, c in REGIONS.items() if c == args.region.upper()]
    if not wanted:
        sys.exit(f"unknown region {args.region!r}; use one of: {', '.join(sorted(REGIONS.values()))} or all")

    all_results = []
    totals: Counter = Counter()
    with psycopg.connect(database_url(), options="-c default_transaction_read_only=on -c statement_timeout=120000") as conn:
        national = load_texts(conn, "ES", as_of)
        for name, code in wanted:
            mine = [r for r in rows if r["region"] == name]
            if not mine:
                continue
            res = check_region(conn, name, code, mine, as_of, national)
            all_results += [{**r, "region_code": code} for r in res]
            c = Counter(r["status"].split(" (")[0] for r in res)
            totals.update(c)
            print(f"{code} {name}: {len(res)} parameters | " + ", ".join(f"{k}: {v}" for k, v in c.most_common()))
            if not args.quiet:
                for r in sorted(res, key=lambda r: (r["status"], r["parameter"])):
                    print(f"    {r['status']:<32} {r['parameter']:<28} {r['value_euromod_holds'][:40]:<40} {r['where'][:90]}")
    if len(wanted) > 1:
        print("ALL: " + ", ".join(f"{k}: {v}" for k, v in totals.most_common()))
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            cols = ["region_code", "parameter", "policy", "verdict", "value_euromod_holds", "status", "where", "description"]
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(all_results)


if __name__ == "__main__":
    main()
