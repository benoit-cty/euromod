"""Build the two client charts of docs/jrc_models_benchmark.md (§10.7–10.11, §12, §13.3).

    python docs/jrc_summary_charts.py      # writes jrc_summary_simple.svg, jrc_summary_by_country.svg

Counts come from `nomokrisis-eval benchmark-report <run>`: ready to accept,
wrong proposals and left to the analyst, over the legislation-based cases.
"""

from html import escape
from pathlib import Path

HERE = Path(__file__).parent
BLUE, RED, GREY = "#2a78d6", "#d03b3b", "#c3c2b7"
INK, MUTED, FAINT, RULE, BG = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#fcfcfb"
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

DEC, NOV = "8–15 Dec 2026", "17–25 Nov 2026"

# (name, note, when). The December runs share one code version; the November
# runs used older code and an older corpus, so the charts keep the two apart.
MODELS = [
    ("GPT (baseline)", "Reference. Not usable at JRC.", DEC),
    ("Qwen3.8-27B", "Offered by GPT@JRC. Open weights.", DEC),
    ("GLM-5.3-FlashX-Legal", "Not the GLM that GPT@JRC offers.", DEC),
    ("Mistral Large 4", "Probably too large for JRC.", DEC),
    ("DeepSeek V4 Flash", "Open weights, MIT licence.", NOV),
    ("MiniMax M2.7", "Being removed from GPT@JRC.", NOV),
]

# (ready, wrong, total) per model, in the order of MODELS; None = not finished.
# December: runs 304 (GPT), 301 (Qwen), 302 (GLM Legal), 306 (Mistral).
# November: DeepSeek 237 (LT, FR), 243 (ES), 246 (IE), 264 (NL); MiniMax 236
# (LT, FR), 242 (ES), 245 (IE). MiniMax's Dutch run 263 is unfinished.
COUNTRIES = [
    (
        "Lithuania",
        "Consolidated law in the corpus",
        [(40, 1, 47), (41, 0, 47), (40, 1, 47), (43, 1, 47), (37, 0, 47), (36, 0, 47)],
    ),
    (
        "France",
        "Consolidated codes in the corpus",
        [(43, 3, 49), (37, 3, 49), (43, 4, 49), (43, 5, 49), (38, 5, 49), (35, 4, 49)],
    ),
    (
        "Spain",
        "Regional texts only in part",
        [(37, 2, 49), (30, 1, 49), (34, 6, 49), (39, 4, 49), (27, 2, 49), (29, 2, 49)],
    ),
    (
        "Netherlands",
        "Indexed amounts as editors' notes",
        [(34, 5, 50), (33, 3, 50), (33, 10, 50), (37, 6, 50), (32, 4, 50), None],
    ),
    (
        "Ireland",
        "Regulations added, held as made",
        [(18, 6, 47), (24, 4, 47), (24, 9, 47), (25, 8, 47), (23, 4, 47), (27, 6, 47)],
    ),
]
FOUR = ("Lithuania", "France", "Spain", "Ireland")


def totals(names):
    out = []
    for m in range(len(MODELS)):
        rows = [c[2][m] for c in COUNTRIES if c[0] in names]
        out.append(None if any(r is None for r in rows) else tuple(map(sum, zip(*rows))))
    return out


def pct(n, total):
    return round(100 * n / total)


def bar(x0, width, y, h, counts, label, *, big, rx):
    """Three stacked segments, 2 px apart, ending at x0 + width."""
    ready, wrong, total = counts
    left = total - ready - wrong
    parts, x = [], x0
    segs = [
        (ready, BLUE, "ready to accept", "#ffffff"),
        (wrong, RED, "wrong", "#ffffff"),
        (left, GREY, "left to the analyst", INK),
    ]
    for i, (n, colour, what, ink) in enumerate(segs):
        if not n:
            continue
        w = n / total * width - (2 if i else 0)
        if i:
            x += 2
        parts.append(
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{rx}" fill="{colour}">'
            f"<title>{escape(label)}: {n} of {total} {what}</title></rect>"
        )
        if w > (22 if pct(n, total) > 9 else 14):
            first = i == 0
            size = (26 if first else 15) if big else 11.5
            weight = (700 if first else 400) if big else (600 if first else 400)
            ty = y + (h / 2 + (9.4 if first else 5.4) if big else 13.5)
            parts.append(
                f'<text x="{x + w / 2:.1f}" y="{ty:.1f}" font-size="{size}" font-weight="{weight}" '
                f'fill="{ink}" text-anchor="middle">{pct(n, total)}</text>'
            )
        x += w
    return parts


def svg(w, h, title, desc, body):
    return (
        "\n".join(
            [
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
                f'font-family="{FONT}" role="img" aria-labelledby="t d">',
                f'<title id="t">{escape(title)}</title>',
                f'<desc id="d">{escape(desc)}</desc>',
                f'<rect width="{w}" height="{h}" fill="{BG}"/>',
                *body,
                "</svg>",
            ]
        )
        + "\n"
    )


def legend(y, size, sq, xs, third):
    items = [(BLUE, "Ready to accept: right value with its legal quote"), (RED, "Wrong proposal"), (GREY, third)]
    return [
        f'<rect x="{x}" y="{y}" width="{sq}" height="{sq}" rx="2" fill="{c}"/>'
        f'<text x="{x + sq + 7}" y="{y + sq - 1.5}" font-size="{size}" fill="{MUTED}">{escape(t)}</text>'
        for x, (c, t) in zip(xs, items)
    ]


def simple():
    title = "Qwen, which JRC can use, comes close to GPT"
    body = [
        f'<text x="24" y="40" font-size="22" font-weight="600" fill="{INK}">{title}</text>',
        f'<text x="24" y="66" font-size="14" fill="{MUTED}">Out of 100 EUROMOD parameters set by legislation, '
        "how many can the agent update on its own?</text>",
        f'<text x="24" y="86" font-size="14" fill="{MUTED}">192 parameters from France, Spain, Ireland and '
        "Lithuania, the same for every model · update from 2024 to 2025</text>",
        *legend(110, 13, 13, (24, 408, 550), "Left to the analyst"),
    ]
    headings = {
        DEC: "Latest runs · 8 and 15 Dec 2026 · same code for the four models",
        NOV: "Earlier runs · 17–19 Nov 2026 · older code and legislation database, not directly comparable",
    }
    y, when = 148, None
    for (name, note, date), counts in zip(MODELS, totals(FOUR)):
        if date != when:
            if when:
                body.append(f'<line x1="24" y1="{y - 8}" x2="916" y2="{y - 8}" stroke="{RULE}"/>')
                y += 8
            body.append(
                f'<text x="24" y="{y + 12}" font-size="14" font-weight="600" fill="{MUTED}">{headings[date]}</text>'
            )
            y, when = y + 28, date
        body += [
            f'<text x="24" y="{y + 20}" font-size="16" font-weight="600" fill="{INK}">{escape(name)}</text>',
            f'<text x="24" y="{y + 39}" font-size="12.5" fill="{MUTED}">{escape(note)}</text>',
            *bar(300, 600, y, 46, counts, name, big=True, rx=4),
        ]
        y += 66
    five = [
        f"{name.split(' (')[0]} {pct(c[0], c[2])}"
        for (name, _, date), c in zip(MODELS, totals([c[0] for c in COUNTRIES]))
        if date == DEC
    ]
    body.append(f'<line x1="24" y1="{y}" x2="916" y2="{y}" stroke="{RULE}"/>')
    for i, (line, ink) in enumerate(
        [
            ("One run per model: gaps of a few points are inside the run-to-run variation.", MUTED),
            (f"With the Netherlands added (242 parameters), ready to accept in December: {', '.join(five)}.", MUTED),
            ("In November, GPT had 66 ready to accept and 6 wrong on the same 192 parameters.", MUTED),
            (
                "Ready to accept = the proposal has the right value and a quote checked word for word in the law. "
                "Wrong = a different value passed the checks.",
                FAINT,
            ),
            ("GPT is checked by a second GPT model; every other model checks its own proposals.", FAINT),
        ]
    ):
        body.append(f'<text x="24" y="{y + 24 + 18 * i}" font-size="12.5" fill="{ink}">{escape(line)}</text>')
    return svg(
        940,
        y + 114,
        title,
        "Per 100 legislation-based parameters of the four-country panel: proposals ready to accept, wrong "
        "proposals and parameters left to the analyst, for GPT, Qwen3.8-27B, GLM-5.3-FlashX-Legal and Mistral Large 4 "
        "in Dec 2026, and for DeepSeek V4 Flash and MiniMax M2.7 on 17–19 Nov 2026 with older code.",
        body,
    )


def by_country():
    x0, width, row, era_gap, step, top = 366, 534, 22, 8, 164, 118
    groups = [("All four countries", "192 parameters, without the Netherlands", None, totals(FOUR))] + [
        (name, f"{next(c for c in counts if c)[2]} parameters", note, counts) for name, note, counts in COUNTRIES
    ]
    bottom = top + len(groups) * step - 20
    body = [
        f'<text x="24" y="34" font-size="18" font-weight="600" fill="{INK}">The result depends on the country more than on the model</text>',
        f'<text x="24" y="56" font-size="13" fill="{MUTED}">Per 100 legislation-based parameters · system year 2024 → 2025 '
        "· runs of 8 and 15 Dec 2026, and of 17–25 Nov 2026 where marked «Nov»</text>",
        *legend(76, 12.5, 12, (24, 387, 519), "Left to the analyst: not found, rejected or error"),
    ]
    for i in range(5):
        x = x0 + i * width / 4
        body += [
            f'<line x1="{x:.1f}" y1="110" x2="{x:.1f}" y2="{bottom}" stroke="{RULE}" stroke-width="1"/>',
            f'<text x="{x:.1f}" y="{bottom + 16}" font-size="11.5" fill="{FAINT}" text-anchor="middle">{i * 25}</text>',
        ]
    y = top
    for name, size, note, counts in groups:
        body += [
            f'<text x="24" y="{y + 13}" font-size="13.5" font-weight="600" fill="{INK}">{escape(name)}</text>',
            f'<text x="24" y="{y + 30}" font-size="11.5" fill="{MUTED}">{size}</text>',
        ]
        if note:
            body.append(
                f'<text x="24" y="{y + 46}" font-size="11.5" font-style="italic" fill="{MUTED}">{escape(note)}</text>'
            )
        for r, ((model, _, date), c) in enumerate(zip(MODELS, counts)):
            ry = y + r * row + (era_gap if date == NOV else 0)
            label = f"{model} · Nov" if date == NOV else model
            body.append(
                f'<text x="{x0 - 12}" y="{ry + 13}" font-size="12" fill="{MUTED}" text-anchor="end">{escape(label)}</text>'
            )
            if c is None:
                body.append(
                    f'<text x="{x0 + 6}" y="{ry + 13}" font-size="11.5" font-style="italic" fill="{FAINT}">not finished: OpenRouter rate limits</text>'
                )
            else:
                body += bar(x0, width, ry, 18, c, f"{name}, {label}", big=False, rx=3)
        y += step
    foot = bottom + 40
    for i, line in enumerate(
        [
            "Ground truth is EUROMOD's own 2025 value. One run per model; about 50 cases per country, so one case is 2 points.",
            "The November runs used older code and an older legislation database: compare them with the December runs with care.",
            "GPT: gpt-6.1-terra proposes, gpt-6.1-sol checks. Every other model checks its own proposals, as on a one-model server.",
            "GLM-5.3-FlashX-Legal is not the GLM-5.3-Flash that GPT@JRC offers.",
        ]
    ):
        body.append(f'<text x="24" y="{foot + 16 * i}" font-size="11.5" fill="{FAINT}">{escape(line)}</text>')
    return svg(
        940,
        foot + 64,
        "Share of parameters ready to accept on the five-country panel",
        "Per 100 legislation-based parameters: ready to accept, wrong proposals, and left to the analyst, for "
        "GPT, Qwen3.8-27B, GLM-5.3-FlashX-Legal and Mistral Large 4 (Dec 2026) and DeepSeek V4 Flash and MiniMax M2.7 (Nov 2026) "
        "on Lithuania, France, Spain, the Netherlands and Ireland, 2024 to 2025. MiniMax has no finished Dutch run.",
        body,
    )


if __name__ == "__main__":
    (HERE / "jrc_summary_simple.svg").write_text(simple())
    (HERE / "jrc_summary_by_country.svg").write_text(by_country())
