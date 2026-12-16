"""Build the figures of docs/final_report_economist_draft.md.

    python docs/econ_report_figures.py

Writes econ_pipeline.svg, econ_blind_test.svg, econ_outcomes.svg,
econ_results_panel.svg and econ_architecture.svg next to this file. The counts
are those of docs/jrc_models_benchmark.md §12 and §13.3 (runs 301, 302 and
304 of 8 Dec 2026, run 306 of 15 Dec). The look is the application's: the
colours are the light theme of
Nomoscope-agentic-workflow/shared/styles.css (blue = law and data, amber =
language model, green = human decision, red = wrong), on its 5 px corners.
econ_architecture.svg is nomos-architecture-light.svg in that look; edit the
content there, not here.
"""

import re
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
# --accent, --err, --border-strong
BLUE, RED, GREY = "#0452ac", "#c62828", "#c7d0d3"
# --text, --muted, --muted, --border, --bg
INK, MUTED, FAINT, RULE, BG = "#000000", "#5a6066", "#5a6066", "#d6d6d6", "#ffffff"
# --accent-soft, --panel-2, --warn, --warn-soft, --ok, --ok-soft, --header-bg
PALE_BLUE, PALE_GREY = "#eaf3ff", "#f0f0f0"
AMBER, PALE_AMBER, GREEN, PALE_GREEN, HEADER = "#b05a00", "#fff0dc", "#2e7d32", "#e2f3e2", "#def0f8"
FONT = "'Segoe UI', Ubuntu, 'Open Sans', 'Helvetica Neue', Arial, sans-serif"

# (ready, wrong, legislative parameters) in the order of MODELS.
MODELS = ["GPT (reference)", "Qwen3.8-27B", "GLM-5.3-FlashX-Legal", "Mistral Large 4"]
RESULTS = [
    ("Five countries", "242 parameters", [(172, 17, 242), (165, 11, 242), (174, 30, 242), (187, 24, 242)]),
    ("Lithuania", "47 parameters", [(40, 1, 47), (41, 0, 47), (40, 1, 47), (43, 1, 47)]),
    ("France", "49 parameters", [(43, 3, 49), (37, 3, 49), (43, 4, 49), (43, 5, 49)]),
    ("Spain", "49 parameters", [(37, 2, 49), (30, 1, 49), (34, 6, 49), (39, 4, 49)]),
    ("Netherlands", "50 parameters", [(34, 5, 50), (33, 3, 50), (33, 10, 50), (37, 6, 50)]),
    ("Ireland", "47 parameters", [(18, 6, 47), (24, 4, 47), (24, 9, 47), (25, 8, 47)]),
]


def text(x, y, s, size=14, fill=INK, weight=400, anchor="start", italic=False):
    style = ' font-style="italic"' if italic else ""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}"{style}>{escape(s)}</text>'
    )


def lines(x, y, rows, size=13, gap=None, **kw):
    gap = gap or round(size * 1.4)
    return "".join(text(x, y + i * gap, row, size, **kw) for i, row in enumerate(rows))


def box(x, y, w, h, fill=BG, stroke=RULE, rx=5, width=1.5, dash=False):
    d = ' stroke-dasharray="6 5"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{width}"{d}/>'
    )


def arrow(x1, y1, x2, y2, color=MUTED):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2" marker-end="url(#arrow)"/>'


def svg(name, w, h, body):
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'font-family="{FONT}">'
        f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{MUTED}"/>'
        f"</marker></defs>"
        f'<rect width="{w}" height="{h}" fill="{BG}"/>'
    )
    (HERE / name).write_text(head + "".join(body) + "</svg>\n", encoding="utf-8")
    print("wrote", name)


def title(body, head, sub):
    body.append(
        f'<rect width="1100" height="80" fill="{HEADER}"/><rect y="79" width="1100" height="1.5" fill="{GREY}"/>'
    )
    body.append(text(30, 37, head, 21, weight=700))
    body.append(text(30, 61, sub, 14, MUTED))


def pipeline():
    w, h = 1100, 400
    b = []
    title(
        b,
        "From the law to a proposed value, in six steps",
        "The machine reads and proposes. A person decides. Nothing is written into EUROMOD without an accept.",
    )
    steps = [
        (
            "1",
            "The law",
            ["Official portals of", "each country: acts,", "decrees, codes,", "circulars"],
            PALE_GREY,
            GREY,
        ),
        (
            "2",
            "Legislation library",
            ["Every text stored by", "version, with the", "dates it is in force,", "in its own language"],
            PALE_GREY,
            GREY,
        ),
        ("3", "Search", ["The passages that", "may state one", "parameter for", "one year"], PALE_BLUE, BLUE),
        (
            "4",
            "Proposal",
            ["A language model", "gives a value and the", "sentence that states", "it, or “not found”"],
            PALE_AMBER,
            AMBER,
        ),
        (
            "5",
            "Automatic checks",
            ["The quoted sentence", "must be in the text,", "word for word. Dates", "and sums verified"],
            PALE_BLUE,
            BLUE,
        ),
        (
            "6",
            "Human review",
            ["An analyst accepts,", "corrects or rejects,", "with the quote and", "the source in view"],
            PALE_GREEN,
            GREEN,
        ),
    ]
    bw, gap, x0, y0, bh = 155, 22, 30, 130, 160
    for i, (n, name, rows, fill, stroke) in enumerate(steps):
        x = x0 + i * (bw + gap)
        b.append(box(x, y0, bw, bh, fill, stroke))
        b.append(f'<circle cx="{x + 22}" cy="{y0 + 26}" r="13" fill="{MUTED if stroke == GREY else stroke}"/>')
        b.append(text(x + 22, y0 + 31, n, 14, "#fff", 700, "middle"))
        b.append(text(x + 14, y0 + 62, name, 14.5, weight=700))
        b.append(lines(x + 14, y0 + 86, rows, 12.5, 17, fill=MUTED))
        if i:
            b.append(arrow(x - gap + 3, y0 + bh / 2, x - 3, y0 + bh / 2))
    # Phases under the boxes.
    spans = [
        (0, 1, "Built once per country, then kept up to date", GREY),
        (2, 4, "Run for each parameter and each system year", BLUE),
        (5, 5, "Human", GREEN),
    ]
    for a, z, label, color in spans:
        xa = x0 + a * (bw + gap)
        xz = x0 + z * (bw + gap) + bw
        b.append(f'<line x1="{xa}" y1="{y0 - 14}" x2="{xz}" y2="{y0 - 14}" stroke="{color}" stroke-width="4"/>')
        b.append(text(xa, y0 - 24, label, 12.5, MUTED, 600))
    # Retry loop and export.
    x5 = x0 + 4 * (bw + gap)
    x4 = x0 + 3 * (bw + gap)
    yb = y0 + bh
    b.append(
        f'<path d="M{x5 + bw / 2} {yb} V{yb + 34} H{x4 + bw / 2} V{yb + 4}" fill="none" stroke="{MUTED}" '
        f'stroke-width="2" stroke-dasharray="5 4" marker-end="url(#arrow)"/>'
    )
    b.append(
        text(
            (x4 + x5 + bw) / 2,
            yb + 54,
            "A check fails: the model tries again with the reason.",
            12.5,
            MUTED,
            anchor="middle",
        )
    )
    b.append(
        text(
            (x4 + x5 + bw) / 2,
            yb + 72,
            "Still failing: no proposal, the analyst looks it up as today.",
            12.5,
            MUTED,
            anchor="middle",
        )
    )
    x6 = x0 + 5 * (bw + gap)
    b.append(arrow(x6 + bw / 2, yb, x6 + bw / 2, yb + 38))
    b.append(box(x6 - 10, yb + 42, bw + 20, 46, "#fff", GREEN))
    b.append(text(x6 + bw / 2, yb + 62, "List of accepted changes", 12.5, weight=700, anchor="middle"))
    b.append(text(x6 + bw / 2, yb + 79, "exported for EUROMOD", 12.5, MUTED, anchor="middle"))
    x1 = x0
    b.append(text(x1, yb + 54, "Not every parameter is in the law. Those set by the national", 12.5, MUTED))
    b.append(text(x1, yb + 72, "team or derived by the model are set aside, not guessed.", 12.5, MUTED))
    svg("econ_pipeline.svg", w, h, b)


def blind_test():
    w, h = 1100, 470
    b = []
    title(
        b,
        "The test: redo last year's update without seeing the answer",
        "For each parameter, the system gets EUROMOD's values up to 2024 and must find the 2025 value in the law.",
    )
    # Parameter card.
    b.append(box(30, 100, 250, 220, "#fff", GREY))
    b.append(text(46, 128, "One EUROMOD parameter", 14.5, weight=700))
    b.append(text(46, 146, "figures for illustration", 12, FAINT, italic=True))
    for i, (year, value) in enumerate([("2022", "1 180"), ("2023", "1 210"), ("2024", "1 245")]):
        y = 176 + i * 30
        b.append(text(46, y, year, 14, MUTED))
        b.append(text(262, y, value, 14, anchor="end", weight=600))
        b.append(f'<line x1="46" y1="{y + 9}" x2="262" y2="{y + 9}" stroke="{RULE}"/>')
    b.append(box(40, 250, 230, 54, PALE_GREY, MUTED, 6, 1.5, dash=True))
    b.append(text(52, 273, "2025", 14, MUTED))
    b.append(text(258, 273, "hidden", 14, MUTED, 700, "end"))
    b.append(text(52, 293, "the value EUROMOD's team entered", 11.5, FAINT))
    # Workflow.
    b.append(arrow(284, 190, 348, 190))
    b.append(text(316, 180, "sees", 12, MUTED, anchor="middle"))
    b.append(box(352, 120, 240, 140, PALE_BLUE, BLUE))
    b.append(text(368, 148, "The system", 14.5, weight=700))
    b.append(
        lines(
            368,
            172,
            ["searches the law in force", "in 2025, proposes a value", "with its quote, and runs", "its checks"],
            13,
            18,
            fill=MUTED,
        )
    )
    b.append(arrow(596, 190, 668, 190))
    # Comparison.
    b.append(box(672, 120, 398, 140, "#fff", INK))
    b.append(text(688, 148, "Compared by code, not by a model", 14.5, weight=700))
    b.append(
        lines(
            688,
            172,
            [
                "Proposed 2025 value  =  EUROMOD's 2025 value ?",
                "Same number after normalising units, periods",
                "and formulas. No tolerance beyond rounding",
                "noise. No language model judges the answer.",
            ],
            13,
            18,
            fill=MUTED,
        )
    )
    b.append(
        f'<path d="M155 304 V352 H871 V264" fill="none" stroke="{MUTED}" stroke-width="2" '
        f'stroke-dasharray="5 4" marker-end="url(#arrow)"/>'
    )
    b.append(text(513, 344, "used only for scoring, after the system has answered", 12.5, MUTED, anchor="middle"))
    # Three things the truth can be.
    cards = [
        (30, "Value changed in 2025", "The hard case: a new figure must be found\nin a new or amended text."),
        (385, "Value kept from 2024", "The system must confirm it with a quote,\nnot assume it."),
        (
            740,
            "Not set by legislation",
            "The system should say so and propose\nnothing. Not counted in the two numbers.",
        ),
    ]
    for x, head, sub in cards:
        b.append(box(x, 380, 330, 72, PALE_GREY, RULE))
        b.append(text(x + 14, 404, head, 13.5, weight=700))
        b.append(lines(x + 14, 423, sub.split("\n"), 12, 16, fill=MUTED))
    svg("econ_blind_test.svg", w, h, b)


def outcomes():
    w, h = 1100, 520
    b = []
    title(
        b,
        "How one run is counted: the reference model on the 250-parameter panel",
        "GPT, 8 December 2026. Each parameter ends in exactly one of the boxes on the right.",
    )

    def node(x, y, bw, bh, n, label, sub, fill, stroke, bold=True, ink=INK, sub_ink=MUTED):
        b.append(box(x, y, bw, bh, fill, stroke))
        b.append(text(x + 14, y + 30, n, 22, ink, 700))
        b.append(text(x + 14, y + 50, label, 13, ink, 700 if bold else 400))
        if sub:
            b.append(lines(x + 14, y + 67, sub, 11.5, 15, fill=sub_ink))

    node(30, 215, 150, 90, "250", "parameters", ["50 per country"], "#fff", INK)
    node(250, 130, 200, 90, "242", "set by legislation", ["a value to find in the law"], "#fff", INK)
    node(250, 400, 200, 76, "8", "not set by legislation", ["set aside, in neither number"], PALE_GREY, GREY, False)
    node(
        530,
        100,
        220,
        90,
        "189",
        "proposals",
        ["a value the system stands", "behind: all checks passed"],
        PALE_BLUE,
        BLUE,
    )
    node(530, 270, 220, 76, "53", "no proposal", ["not found, or refused by the checks"], PALE_GREY, GREY)
    node(
        830,
        90,
        240,
        84,
        "172",
        "ready to accept",
        ["right value with its legal quote"],
        BLUE,
        BLUE,
        ink="#fff",
        sub_ink="#fff",
    )
    node(
        830,
        184,
        240,
        76,
        "17",
        "wrong proposal",
        ["a different value passed the checks"],
        RED,
        RED,
        ink="#fff",
        sub_ink="#fff",
    )
    node(
        830,
        270,
        240,
        92,
        "53",
        "left to the analyst",
        ["47 not found · 6 refused by the", "checks · 0 errors"],
        GREY,
        GREY,
        sub_ink=INK,
    )
    for x1, y1, x2, y2 in [
        (180, 250, 246, 180),
        (180, 270, 246, 432),
        (450, 170, 526, 148),
        (450, 185, 526, 300),
        (750, 135, 826, 130),
        (750, 160, 826, 218),
        (750, 308, 826, 308),
    ]:
        b.append(arrow(x1, y1, x2, y2))
    # The two headline numbers.
    b.append(box(530, 386, 540, 104, "#fff", INK))
    b.append(text(546, 412, "The two numbers of this report", 13.5, weight=700))
    b.append(text(546, 440, "Ready to accept", 13, BLUE, 700))
    b.append(text(690, 440, "172 of 242 parameters set by legislation", 13, MUTED))
    b.append(text(1054, 440, "71.1 %", 15, weight=700, anchor="end"))
    b.append(text(546, 468, "Wrong proposals", 13, RED, 700))
    b.append(text(690, 468, "17 of the 189 proposals made", 13, MUTED))
    b.append(text(1054, 468, "9.0 %", 15, weight=700, anchor="end"))
    b.append(
        lines(
            30,
            352,
            [
                "“Right” and “wrong” are measured",
                "against EUROMOD's own 2025",
                "value, which can itself differ",
                "from the law.",
            ],
            11.5,
            15,
            fill=FAINT,
        )
    )
    svg("econ_outcomes.svg", w, h, b)


def results():
    row, group_gap, left, right = 30, 26, 420, 1050
    scale = (right - left) / 100
    h = 156 + len(RESULTS) * (len(MODELS) * row + group_gap) + 70
    w = 1100
    b = []
    title(
        b,
        "Four models, five countries: what happens to 100 parameters set by legislation",
        "Update from system year 2024 to 2025 · runs of 8 and 15 December 2026 · same parameters for every model",
    )
    for i, (label, color) in enumerate(
        [
            ("Ready to accept: right value with its legal quote", BLUE),
            ("Wrong proposal", RED),
            ("Left to the analyst: not found, refused or error", GREY),
        ]
    ):
        x = 30 + [0, 400, 560][i]
        b.append(f'<rect x="{x}" y="94" width="14" height="14" rx="3" fill="{color}"/>')
        b.append(text(x + 22, 106, label, 13.5, MUTED))
    y = 136
    for g in (0, 25, 50, 75, 100):
        x = left + g * scale
        b.append(f'<line x1="{x}" y1="{y - 6}" x2="{x}" y2="{h - 76}" stroke="{RULE}"/>')
        b.append(text(x, h - 58, str(g), 12, FAINT, anchor="middle"))
    for name, note, rows in RESULTS:
        b.append(text(30, y + 20, name, 15.5, weight=700))
        b.append(text(30, y + 39, note, 12.5, MUTED))
        for model, (ready, wrong, total) in zip(MODELS, rows):
            left_out = total - ready - wrong
            b.append(text(left - 12, y + 19, model, 13.5, MUTED, anchor="end"))
            x = left
            for count, color, ink in ((ready, BLUE, "#fff"), (wrong, RED, "#fff"), (left_out, GREY, INK)):
                share = 100 * count / total
                bw = share * scale
                if bw > 0:
                    b.append(
                        f'<rect x="{x + 1:.1f}" y="{y + 3}" width="{max(bw - 2, 1):.1f}" height="{row - 8}" rx="3" fill="{color}"/>'
                    )
                    if bw > 24:
                        b.append(
                            text(
                                round(x + bw / 2, 1),
                                y + 19,
                                f"{share:.0f}",
                                13,
                                ink,
                                700 if color == BLUE else 400,
                                "middle",
                            )
                        )
                x += bw
            y += row
        y += group_gap
    b.append(
        lines(
            30,
            h - 30,
            [
                "Ground truth is EUROMOD's own 2025 value. One run per model; with about 50 parameters per country, one parameter is 2 points.",
                "GPT: gpt-6.1-terra proposes, gpt-6.1-sol checks. The three other models check their own proposals, as on a server hosting one model.",
            ],
            12,
            17,
            fill=FAINT,
        )
    )
    svg("econ_results_panel.svg", w, h, b)


def architecture():
    s = (HERE / "nomos-architecture-light.svg").read_text(encoding="utf-8")

    def swap(old, new):
        nonlocal s
        if old not in s:
            raise SystemExit(f"nomos-architecture-light.svg no longer contains: {old}")
        s = s.replace(old, new)

    # The flat title banner becomes the light header of the other figures.
    swap('<rect width="1600" height="96" fill="rgb(0,68,148)"/>', f'<rect width="1600" height="96" fill="{HEADER}"/>')
    swap(
        '<rect y="96" width="1600" height="5" fill="rgb(255,214,23)"/>',
        f'<rect y="95" width="1600" height="2" fill="{GREY}"/>',
    )
    swap(
        ".title { font-size: 32px; font-weight: 400; fill: #fff; }",
        ".title { font-size: 30px; font-weight: 700; fill: #000; }",
    )
    swap("fill: rgb(214,226,240);", f"fill: {MUTED};")
    swap("Nómos — from the law", "Nómos: from the law")
    swap("LLM endpoints — any provider", "Language models, any provider")
    swap("Arial, 'Helvetica Neue', Helvetica, sans-serif", FONT)
    swap("rgb(0,68,148)", BLUE)
    # The worker's title bar follows the rounded frame.
    swap("M290,210 h850 v38 h-850 z", "M290,248 v-33 a5,5 0 0 1 5,-5 h840 a5,5 0 0 1 5,5 v33 z")
    s = re.sub(r'<rect (x="\d+" y="\d+" width="\d+" height="\d+")', r'<rect \1 rx="5"', s)
    (HERE / "econ_architecture.svg").write_text(s, encoding="utf-8")
    print("wrote econ_architecture.svg")


if __name__ == "__main__":
    pipeline()
    blind_test()
    outcomes()
    results()
    architecture()
