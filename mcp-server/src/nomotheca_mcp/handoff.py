"""The hand-off research prompt, as the review UI builds it.

A port of `Nomoscope-agentic-workflow/ui/src/lib/handoff.js` (the detail
panel's «Copy a prompt for an AI assistant»): everything a review item knows
about a parameter, as one block of text for an assistant that will research
the value. `tests/test_handoff.py` runs the JavaScript on the same fixtures and
compares the two texts, so a change of wording there fails here until it is
ported.

Two things differ from the UI, both outside `build_prompt`'s shared path:
a parameter that was never run has no queue item (`item_from_parameter`), and
the assistant reading this prompt is connected to Nómos, so `mcp_addendum`
tells it to search the corpus first and how to submit what it finds.
"""

from __future__ import annotations

import json
import re
from typing import Any

# Official portals per country — handoff.js COUNTRY_SOURCES, itself the list the
# scout searches (scout_sources.COUNTRY_SOURCES).
COUNTRY_SOURCES: dict[str, dict[str, Any]] = {
    "FR": {
        "lang": "French",
        "portals": [
            "legifrance.gouv.fr (lois, décrets, arrêtés, codes, conventions collectives KALI)",
            "bofip.impots.gouv.fr (doctrine)",
            "legislation.lassuranceretraite.fr (Cnav circulars)",
            "unedic.org (circulars)",
        ],
    },
    "ES": {
        "lang": "Spanish",
        "portals": [
            "boe.es (Boletín Oficial del Estado: consolidated legislation and the daily gazette)",
            "the autonomous community’s own official bulletin for a regional parameter",
        ],
    },
    "NL": {
        "lang": "Dutch",
        "portals": [
            "wetten.overheid.nl (Basiswettenbestand)",
            "zoek.officielebekendmakingen.nl (Staatscourant, Staatsblad)",
        ],
    },
    "IE": {
        "lang": "English",
        "portals": [
            "irishstatutebook.ie (Acts and Statutory Instruments)",
            "gov.ie / revenue.ie (official rates published by the department)",
        ],
    },
    "LT": {"lang": "Lithuanian", "portals": ["e-tar.lt (Teisės aktų registras)", "e-seimas.lrs.lt"]},
    "BE": {
        "lang": "French and Dutch",
        "portals": ["ejustice.just.fgov.be (Moniteur belge / Belgisch Staatsblad)"],
    },
    "EE": {
        "lang": "Estonian",
        "portals": ["riigiteataja.ee (Riigi Teataja: acts and regulations, consolidated texts)"],
    },
    "FI": {"lang": "Finnish", "portals": ["finlex.fi (statutes and decrees, as enacted and consolidated)"]},
    "IT": {
        "lang": "Italian",
        "portals": [
            "normattiva.it (State acts as amended)",
            "gazzettaufficiale.it (Gazzetta Ufficiale: ministerial decrees Normattiva does not hold)",
        ],
    },
}

LAW_LANG = {"FR": "fr", "ES": "es", "NL": "nl", "IE": "en", "LT": "lt", "BE": "fr", "EE": "et", "FI": "fi", "IT": "it"}

# shared/lib/labels.js
COUNTRIES = {
    "BE": "Belgium",
    "EE": "Estonia",
    "ES": "Spain",
    "FI": "Finland",
    "FR": "France",
    "IE": "Ireland",
    "IT": "Italy",
    "LT": "Lithuania",
    "NL": "Netherlands",
}
ROUTING_LABELS = {
    "changed": "Change proposed",
    "new": "New value",
    "unchanged": "No change",
    "derived": "Calculated",
    "not_found": "Not found",
    "provisional": "Needs newer law",
    "national_team_source": "National team",
}


def _temporal_basis(basis: str, year: int) -> str:
    if basis == "income_year":
        return (
            f"the value EUROMOD applies to the incomes of {year}. The law labels it by the income year one year "
            f"earlier: it is in the act/article for «income {year - 1}» (e.g. the finance act for {year})."
        )
    if basis == "start_of_year":
        return f"the value in force on 1 January {year} (not a revision later in {year})."
    return (
        f"the value in force during {year}. EUROMOD reads it on 1 July {year}; a change entering into force "
        f"later in {year} counts too — then give both values and their dates."
    )


def _plain(value: Any) -> Any:
    """Numbers as JavaScript prints them: 11496.0 is 11496."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    return value


def _text(value: Any) -> str:
    """JavaScript's String(value), or JSON.stringify for an object."""
    value = _plain(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def _routing_label(routing: str | None) -> str:
    if routing in ROUTING_LABELS:
        return ROUTING_LABELS[routing]
    if routing in (None, ""):
        return "—"
    text = str(routing).replace("_", " ")  # labels.js humanize
    return text[:1].upper() + text[1:]


def _en(texts: dict | None, field: str) -> str | None:
    t = (texts or {}).get(field)
    if not t:
        return None
    if isinstance(t, str):
        return t
    return t.get("en") or next(iter(t.values()), None)


def _show_value(entry: dict | None) -> str:
    if not entry:
        return "—"
    if entry.get("raw") not in (None, ""):
        return str(entry["raw"])
    return "n/a" if entry.get("value") is None else _text(entry["value"])


def _item_value(pv: dict | None) -> str:
    if not pv or pv.get("value") is None:
        return "—"
    return _text(pv["value"])


def _describe_parameter(p: dict, country: str, *, member: bool = False) -> list[str]:
    lines = []
    if member:
        role = f" ({p['group_role']})" if p.get("group_role") else ""
        lines.append(f"- {p.get('name') or p.get('model_target')}{role}")
    pad = "  " if member else ""
    # a short label that is just the variable name says nothing
    short = _en(p.get("texts"), "short_label")
    labels = []
    for label in (short if short != p.get("name") else None, _en(p.get("texts"), "label")):
        if label and label not in labels:
            labels.append(label)
    if labels:
        lines.append(f"{pad}Label: {' — '.join(labels)}")
    description = _en(p.get("texts"), "description")
    if description:
        lines.append(f"{pad}Description: {description}")
    explanation = _en(p.get("texts"), "explanation")
    if explanation:
        lines.append(f"{pad}EUROMOD note: {explanation}")
    law_lang = LAW_LANG.get(country)
    for t in p.get("law_texts") or []:
        if t["lang"] == law_lang and t["lang"] != "en" and t["field"] in ("label", "description"):
            lines.append(f"{pad}In the law’s language ({t['origin'].replace('_', ' ', 1)}): {t['content']}")
    if p.get("unit"):
        lines.append(f"{pad}Unit in EUROMOD: {p['unit']}")
    history = (p.get("history") or [])[-6:]
    if history:
        held = "; ".join(
            f"{h['system_year'] if h.get('system_year') is not None else (h.get('valid_from') or '')[:4]}: "
            f"{_show_value(h)}"
            for h in history
        )
        lines.append(f"{pad}Values EUROMOD has held: {held}")
    return lines


def _unique_citations(trace: list[dict] | None) -> list[str]:
    seen: dict[str, str] = {}
    for hit in trace or []:
        key = hit.get("citation") or hit.get("context_header")
        if not key or key in seen:
            continue
        seen[key] = f"{key} ({hit['validity']})" if hit.get("validity") else key
    return list(seen.values())


def item_from_parameter(context: dict, target: str, year: int) -> dict:
    """A stand-in for the queue item of a parameter the pipeline never ran.

    Carries what the parameter store knows — never a routing, so the prompt
    says no run exists instead of reporting an outcome.
    """
    params = context.get("parameters") or []
    first = params[0] if params else {}
    held = None
    if len(params) == 1:
        history = first.get("history") or []
        of_year = [h for h in history if h.get("system_year") == year]
        entry = (of_year or history or [None])[-1]
        if entry is not None:
            held = {"value": entry.get("raw") if entry.get("raw") not in (None, "") else entry.get("value")}
    return {
        "country": first.get("country") or target.removeprefix("group:").removeprefix("euromod://")[:2].upper(),
        "model_target": target,
        "system_year": year,
        "label": first.get("name") if len(params) == 1 else None,
        "value_type": "bracket_schedule" if target.startswith("group:") else first.get("value_type"),
        "unit": first.get("unit"),
        "routing": None,
        "current_value": held,
    }


def build_prompt(item: dict, context: dict | None = None) -> str:
    """The prompt text for one review item — `buildHandoffPrompt(item, context)`."""
    country = item.get("country")
    year = item.get("system_year") or int((item.get("as_of") or "0")[:4])
    params = (context or {}).get("parameters") or []
    is_group = (item.get("model_target") or "").startswith("group:") or len(params) > 1
    basis = (params[0].get("temporal_basis") if params else None) or "in_force"
    sources = COUNTRY_SOURCES.get(country)
    never_run = item.get("routing") is None
    out: list[str] = []

    out.append(
        "I maintain EUROMOD, the EU tax-benefit microsimulation model. I need the legal value of one "
        f"{'tax/benefit schedule' if is_group else 'policy parameter'} for "
        f"{COUNTRIES.get(country, country or '—')} ({country}), "
        f"system year {year}, found in the official legislation and quoted word for word. "
        + (
            "Please research it."
            if never_run
            else "Our automated legislation assistant could not settle it, so please research it on the web."
        )
    )

    out += ["", "## The parameter"]
    out.append(f"EUROMOD id: {item.get('model_target')}")
    if item.get("label") and item["label"] != item.get("model_target"):
        out.append(f"Name: {item['label']}")
    out.append(f"Value type: {item.get('value_type') or '—'} · unit: {item.get('unit') or '—'}")
    if not params:
        out.append(f"Value EUROMOD holds now: {_item_value(item.get('current_value'))}")
    elif is_group:
        out.append("Members of the schedule:")
        for p in params:
            out += _describe_parameter(p, country, member=True)
    else:
        out += _describe_parameter(params[0], country)
    out.append(f"What is wanted: {_temporal_basis(basis, year)}")

    out += ["", "## What our assistant already tried"]
    if never_run:
        out.append("Nothing: the pipeline has not been run for this parameter and year.")
    else:
        out.append(f"Outcome: {_routing_label(item.get('routing'))}.")
    proposed = item.get("proposed_value")
    if proposed:
        ref = (proposed.get("references") or [None])[0]
        out.append(
            f"It proposed {_item_value(proposed)} from {proposed.get('valid_from') or '?'}"
            + (f", citing {ref.get('title') or ref.get('legal_unit_ref') or 'a text'}" if ref else "")
            + ". Check it independently; do not take it as given."
        )
        if ref and ref.get("supporting_extract"):
            out.append(f"Its quote: «{ref['supporting_extract']}»")
    for issue in (item.get("critique") or {}).get("issues") or []:
        if re.fullmatch(r"no value proposed", issue, re.IGNORECASE):
            continue
        out.append("- " + re.sub(r"^model:\s*", "Its reasoning: ", issue, count=1, flags=re.IGNORECASE))
    scout = item.get("scout") or {}
    if scout.get("needs"):
        out.append("It said it was missing:")
        out += [f"- {need}" for need in scout["needs"]]
    if scout.get("reasoning"):
        out.append(f"Its search notes: {scout['reasoning']}")
    read = _unique_citations(item.get("retrieval_trace"))
    if read:
        out.append(
            f"Texts it read (our corpus, {len(read)}): {'; '.join(read[:12])}" + ("; …" if len(read) > 12 else "")
        )

    out += ["", "## How to answer"]
    if sources:
        out.append(
            f"Use official primary sources, in {sources['lang']} where the law is: {'; '.join(sources['portals'])}."
        )
    else:
        out.append("Use official primary sources: the national official journal and consolidated legislation portal.")
    unit = item.get("unit")
    out += [
        "- The source of truth is the legal text (act, decree, order, collective agreement) or, failing that, "
        "official administrative guidance (circular, ministry publication) — say which it is.",
        "- Do NOT use the EUROMOD Country Report, OpenFisca, news or commercial sites as evidence; "
        "they may point you to the law, nothing more.",
        f"- Give the value in EUROMOD’s unit ({unit or 'as above'}). If the law states it in another unit or "
        "EUROMOD holds a modelling convention (days vs months, a monthly vs yearly amount, a percentage as a "
        "fraction), quote the law’s figure and show the conversion explicitly.",
        "- If the value is computed (a base × a coefficient, a revaluation), give each operand with its own "
        "verbatim quote and the arithmetic.",
        "- If you cannot find a text stating it, say so plainly. Do not guess and do not fall back on the value "
        "EUROMOD holds.",
        "",
        "Reply with this block (the quote copied character for character, in the original language):",
        "",
        "VALUE: <number or schedule, in EUROMOD’s unit>",
        "UNIT: <unit>",
        "IN FORCE FROM: <YYYY-MM-DD> (to <YYYY-MM-DD> if it ends within the year)",
        "SOURCE: <act title, number and date — article/paragraph>",
        "SOURCE TYPE: legislation | administrative guidance",
        "OFFICIAL URL: <link to the official text, ideally the article>",
        "QUOTE: «<verbatim extract stating the figure>»",
        "CONVERSION / DERIVATION: <none, or the arithmetic with each operand’s quote>",
        f"SAME AS EUROMOD ({_item_value(item.get('current_value'))})?: yes | no — <one line>",
        "CONFIDENCE AND CAVEATS: <one or two lines>",
    ]
    return "\n".join(out)


def mcp_addendum(target: str, year: int, country: str | None) -> str:
    """What an assistant connected to this server does beyond the UI's prompt."""
    return "\n".join(
        [
            "",
            "## You are connected to Nómos",
            "You have the Nómos tools, so work in this order:",
            f'1. Search our legislation library first: search_legislation(query, country="{country or ""}", '
            f'as_of="{year}-07-01"), in the law’s language as well as in English. A result’s chunk_id and '
            "content are what a finding cites; get_legislation_chunk returns one chunk again.",
            "2. Use the web only for what the library lacks, on the official portals above. A text found on the "
            "web is a lead: a finding can only cite a chunk of the library. If the text is not in the library, "
            "show its official URL to the person you work for and, with their agreement, call add_source(url): "
            "an act on an official portal needs the URL alone, a circular or other guidance document also its "
            "title, language, kind and start date. When ingest_status says it is searchable, search again. "
            "A statute that no official portal page gives, or a file, is added by them in the review "
            "application (Add sources).",
            "3. Show the reply block above to the person you work for and wait for their agreement.",
            f'4. Then call submit_finding(model_target="{target}", year={year}, …) with the value, its start date, '
            "the chunk_id and the quote copied exactly from that chunk’s content. It is recorded under their "
            "name as a proposal waiting for review; a reviewer still accepts or rejects it in the review "
            "application. A quote that is not in the chunk is refused, with the passage it resembles.",
            "Never submit a value you could not quote, and never submit the value EUROMOD holds because nothing "
            "else was found.",
        ]
    )
