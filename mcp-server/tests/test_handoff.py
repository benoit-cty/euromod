"""The Python research prompt is the review UI's, word for word.

`handoff.py` ports `ui/src/lib/handoff.js`; this runs the JavaScript on the
same items and compares the texts. Skipped where node is not installed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from nomotheca_mcp import handoff

HANDOFF_JS = Path(__file__).resolve().parents[2] / "Nomoscope-agentic-workflow/ui/src/lib/handoff.js"

PARAMETER = {
    "country": "FR",
    "model_target": "euromod://FR/bch00_fr/def_const/$bch00_age14plus_amt",
    "name": "$bch00_age14plus_amt",
    "unit": "currency/month",
    "value_type": "scalar",
    "temporal_basis": "in_force",
    "texts": {
        "label": {"en": "Additional base amount if child is over 14"},
        "short_label": {"en": "$bch00_age14plus_amt"},
        "description": {"en": "Monthly increment of the allocation familiale."},
        "explanation": {"en": "EUROMOD function group: Constants"},
    },
    "law_texts": [
        {"lang": "fr", "field": "label", "origin": "machine_translation", "content": "Majoration pour âge"},
        {"lang": "fr", "field": "explanation", "origin": "curated", "content": "not shown"},
        {"lang": "en", "field": "label", "origin": "export", "content": "not shown either"},
    ],
    "history": [
        {"system_year": year, "valid_from": f"{year}-01-01", "valid_to": None, "value": value, "raw": raw}
        for year, value, raw in [
            (2019, 65.0, "65#m"),
            (2020, 65.5, ""),
            (2021, 66.37, "66.37#m"),
            (2022, None, "(70.27+67.57)/2#m"),
            (2023, 71.36, None),
            (2024, 74.0, "74#m"),
            (2025, None, None),
        ]
    ],
    "group_role": None,
}

MEMBERS = [
    {**PARAMETER, "name": "$tin_rate1", "group_role": "rate 1", "temporal_basis": "income_year", "law_texts": []},
    {
        **PARAMETER,
        "name": "$tin_upthres1",
        "group_role": "upper_threshold 1",
        "temporal_basis": "income_year",
        "history": [{"system_year": None, "valid_from": "2024-01-01", "value": 11294.0, "raw": None}],
    },
]

CASES = [
    # the queue item alone, a refusal with scout notes and a trace
    (
        {
            "country": "ES",
            "model_target": "euromod://ES/ConstDef_es/def_const/$UB_QperMin",
            "label": "$UB_QperMin",
            "system_year": 2025,
            "as_of": "2025-07-01",
            "value_type": "scalar",
            "unit": "months",
            "routing": "not_found",
            "current_value": {"value": 12.0, "valid_from": "2005-01-01", "references": []},
            "proposed_value": None,
            "critique": {"issues": ["no value proposed", "model: Article 269.1 states the scale in days."]},
            "scout": {"needs": ["artículo 266 de la LGSS"], "reasoning": "The threshold is 360 days."},
            "retrieval_trace": [
                {"citation": "LGSS Artículo 266", "validity": "[2016-01-02,)"},
                {"citation": "LGSS Artículo 266", "validity": "[2016-01-02,)"},
                {"context_header": "LGSS Artículo 269"},
            ]
            + [{"citation": f"Ley {n}"} for n in range(14)],
        },
        None,
    ),
    # a proposal the reviewer doubts, with the parameter's context
    (
        {
            "country": "FR",
            "model_target": PARAMETER["model_target"],
            "label": PARAMETER["model_target"],
            "as_of": "2026-07-01",
            "value_type": "scalar",
            "unit": "currency/month",
            "routing": "changed",
            "current_value": {"value": 76.51},
            "proposed_value": {
                "value": 77.0,
                "valid_from": "2026-04-01",
                "references": [{"title": "Instruction DSS/2B/2026", "supporting_extract": "77 €"}],
            },
            "critique": {"issues": ["note: the value is rounded"]},
        },
        {"parameters": [PARAMETER]},
    ),
    # a schedule: every member, the income-year wording, a bracket list as the held value
    (
        {
            "country": "FR",
            "model_target": "group:FR:tinkt_fr:tin_schedule",
            "system_year": 2025,
            "value_type": "bracket_schedule",
            "unit": "currency",
            "routing": "provisional",
            "current_value": {
                "value": [{"threshold": 0.0, "rate": 0.0, "amount": None}, {"threshold": 11496.0, "rate": 0.11}]
            },
            "proposed_value": {"value": [{"threshold": 0.0, "rate": 0.0}], "references": []},
        },
        {"parameters": MEMBERS},
    ),
    # a country with no portal list, a routing with no label, a start-of-year parameter
    (
        {
            "country": "SI",
            "model_target": "euromod://SI/x/def_const/$y",
            "system_year": 2025,
            "routing": "some_new_routing",
            "current_value": {"value": True},
        },
        {"parameters": [{**PARAMETER, "country": "SI", "temporal_basis": "start_of_year", "history": []}]},
    ),
]


def test_the_prompt_is_the_review_ui_prompt():
    node = shutil.which("node")
    if node is None or not HANDOFF_JS.is_file():
        pytest.skip("node or the review UI's handoff.js is not available")
    script = (
        f"import {{ buildHandoffPrompt }} from {json.dumps(HANDOFF_JS.as_uri())};"
        "let input = ''; process.stdin.on('data', (d) => (input += d));"
        "process.stdin.on('end', () => process.stdout.write(JSON.stringify("
        "JSON.parse(input).map(([item, context]) => buildHandoffPrompt(item, context)))));"
    )
    done = subprocess.run(
        [node, "--input-type=module", "-e", script],
        input=json.dumps(CASES),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    for (item, context), expected in zip(CASES, json.loads(done.stdout), strict=True):
        assert handoff.build_prompt(item, context) == expected


def test_a_parameter_never_run_gets_a_prompt_that_says_so():
    context = {"parameters": [PARAMETER]}
    item = handoff.item_from_parameter(context, PARAMETER["model_target"], 2024)
    prompt = handoff.build_prompt(item, context)
    assert "Nothing: the pipeline has not been run" in prompt
    assert "could not settle it" not in prompt
    assert "SAME AS EUROMOD (74#m)?" in prompt


def test_the_addendum_names_the_submission_and_the_human_gate():
    text = handoff.mcp_addendum("group:FR:tinkt_fr:tin_schedule", 2025, "FR")
    assert 'submit_finding(model_target="group:FR:tinkt_fr:tin_schedule", year=2025' in text
    assert "wait for their agreement" in text
    assert "a reviewer still accepts or rejects it" in text
