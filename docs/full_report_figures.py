"""Build the technical figures of docs/full_report.md.

    python docs/full_report_figures.py

Writes the full_*.svg files next to this file, with the helpers and the look of
econ_report_figures.py (blue = law and data, amber = language model, green =
human decision, red = wrong). The report also reuses the econ_*.svg figures.
Counts: docs/jrc_models_benchmark.md §9.2, §10.9 to §10.11 (history), §11.1
(tokens); caps and limits: the constants of nomoscope_workflow and nomergon.
"""

from econ_report_figures import (
    AMBER,
    BG,
    BLUE,
    FAINT,
    FONT,
    GREEN,
    GREY,
    HEADER,
    HERE,
    INK,
    MUTED,
    PALE_AMBER,
    PALE_BLUE,
    PALE_GREEN,
    PALE_GREY,
    RED,
    RULE,
    arrow,
    box,
    lines,
    svg,
    text,
    title,
)

W = 1100
MONO = "font-family=\"'Ubuntu Mono', 'DejaVu Sans Mono', monospace\""


def card(b, x, y, w, h, head, rows, fill=BG, stroke=GREY, size=12.5, head_size=14, gap=17, dash=False):
    """A box with a bold heading and muted lines."""
    b.append(box(x, y, w, h, fill, stroke, dash=dash))
    b.append(text(x + 12, y + 23, head, head_size, weight=700))
    b.append(lines(x + 12, y + 43, rows, size, gap, fill=MUTED))


def path(d, color=MUTED, dash=False, head=True):
    extra = (' stroke-dasharray="5 4"' if dash else "") + (' marker-end="url(#arrow)"' if head else "")
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{extra}/>'


def legend(b, x, y, items):
    for label, fill, stroke in items:
        b.append(box(x, y - 11, 14, 14, fill, stroke, 3))
        b.append(text(x + 21, y, label, 12.5, MUTED))
        x += 21 + 7 * len(label) + 24


def database():
    b = []
    title(
        b,
        "One PostgreSQL server: four schemas, and a separate database for the traces",
        "Every part reads and writes here. There is no other channel between them.",
    )
    cols = [
        (
            "public",
            "the legislation",
            BLUE,
            [
                "jurisdictions, sources",
                "fetch_runs, fetch_snapshots",
                "instruments",
                "legal_units",
                "legal_unit_versions",
                "unit_texts",
                "chunks",
                "embeddings",
                "instrument_relations",
            ],
            ["Written by the ingester", "(worker only)"],
        ),
        (
            "params",
            "EUROMOD and the review",
            GREEN,
            [
                "parameters, model_values",
                "parameter_groups, _texts, _usage",
                "extraction_runs, proposals",
                "review_queue",
                "review_decisions",
                "parameter_edits",
                "external_findings",
                "external_* (OpenFisca)",
                "euromod_change_set (view)",
            ],
            ["Written by the workflow; decisions", "and edits through SQL functions"],
        ),
        (
            "eval",
            "the evaluation",
            AMBER,
            [
                "golden_selections",
                "golden_cases",
                "runs, run_cases",
                "results, scored_results",
                "run_headline, run_summary",
                "run_difficulty, run_hazards",
                "embedding_cases, _runs",
                "law_findings",
            ],
            ["Written by the evaluation;", "an analyst verifies golden cases"],
        ),
        (
            "ops",
            "the work to do",
            MUTED,
            [
                "jobs",
                "job_events",
                "workers",
                "worker_models",
                "llm_settings",
                "llm_setting_changes",
            ],
            ["The applications insert jobs;", "the worker runs them"],
        ),
    ]
    b.append(box(20, 98, 1060, 338, PALE_GREY, RULE))
    b.append(text(36, 120, "database of the project (legislation; nomos-core at JRC)", 12.5, MUTED, 600))
    for i, (name, sub, color, tables, who) in enumerate(cols):
        x = 36 + i * 260
        b.append(box(x, 132, 248, 288, BG, color))
        b.append(text(x + 12, 156, name, 16, color, 700))
        b.append(text(x + 12, 174, sub, 12.5, MUTED))
        b.append(f"<g {MONO}>" + lines(x + 12, 200, tables, 12.5, 18) + "</g>")
        b.append(lines(x + 12, 392, who, 12, 16, fill=MUTED, italic=True))
    b.append(box(20, 450, 1060, 52, BG, GREY))
    b.append(text(36, 471, "phoenix", 14, weight=700))
    b.append(text(36, 490, "separate database, owned by Arize Phoenix", 12.5, MUTED))
    b.append(
        text(
            400,
            481,
            "One trace per run, one span per step and per model call: prompts, answers, tokens, timings.",
            12.5,
            MUTED,
        )
    )
    svg("full_database.svg", W, 516, b)


def ingestion():
    b = []
    title(
        b,
        "Ingestion: what is shared and what each country brings",
        "The archive comes first: a text can be read again by a better parser without downloading it again.",
    )
    steps = [
        ("Resolve", ["a citation becomes", "an identifier of the", "official portal"], "adapter"),
        ("Fetch", ["politely: one host,", "retries, conditional", "requests"], "adapter"),
        ("Archive", ["raw bytes with their", "SHA-256, URL and", "date"], "core"),
        ("Parse", ["pure function: bytes", "in, neutral structure", "out"], "adapter"),
        ("Load", ["one transaction per", "version, can be", "replayed safely"], "core"),
        ("Cut", ["passages of 6 000", "characters at most,", "with their offsets"], "core"),
    ]
    bw, gap, y = 155, 22, 110
    for i, (name, rows, kind) in enumerate(steps):
        x = 30 + i * (bw + gap)
        fill, stroke = (PALE_BLUE, BLUE) if kind == "core" else (PALE_AMBER, AMBER)
        card(b, x, y, bw, 104, f"{i + 1}. {name}", rows, fill, stroke)
        if i:
            b.append(arrow(x - gap + 3, y + 52, x - 3, y + 52))
    legend(
        b,
        30,
        244,
        [("shared core", PALE_BLUE, BLUE), ("country adapter", PALE_AMBER, AMBER)],
    )
    # Structure held.
    b.append(text(30, 288, "What is loaded", 14.5, weight=700))
    levels = [
        ("Instrument", ["Code général des impôts", "type, level, trust class"]),
        ("Unit", ["article 197", "place in the act's tree"]),
        ("Version", ["16/02/2025–21/02/2026", "never two on one day"]),
        ("Text", ["French, authentic", "English, machine"]),
        ("Passage", ["start and end offsets", "word index"]),
        ("Vector", ["1 024 numbers", "one set per model"]),
    ]
    for i, (name, rows) in enumerate(levels):
        x = 30 + i * (bw + gap)
        card(b, x, 302, bw, 72, name, rows, BG, GREY, size=11.5, gap=15)
        if i:
            b.append(arrow(x - gap + 3, 338, x - 3, 338))
    b.append(path("M462 217 V229 H637", BLUE, dash=True, head=False))
    b.append(arrow(637, 230, 637, 217, BLUE))
    b.append(text(650, 238, "reparse: replay the archive, no network", 12, MUTED))
    b.append(
        text(
            30,
            404,
            "Vectors and English translations are filled in later, as separate jobs, for the passages that lack them.",
            12.5,
            MUTED,
        )
    )
    svg("full_ingestion.svg", W, 420, b)


def retrieval():
    b = []
    title(
        b,
        "Retrieval: two rankings, one fusion, then the links of the law",
        "Filters come before any ranking, so a text that is out of scope can never be quoted.",
    )
    card(
        b,
        30,
        104,
        230,
        126,
        "Filters (SQL)",
        [
            "jurisdiction: the country, and",
            "the region if there is one",
            "in force on the reference date",
            "language of the law",
            "never the class “context”",
        ],
        PALE_GREY,
        GREY,
    )
    card(b, 320, 100, 230, 62, "By words: 50 best", ["full text, any of the words"], PALE_BLUE, BLUE)
    card(b, 320, 172, 230, 62, "By meaning: 50 best", ["cosine distance, BGE-M3"], PALE_BLUE, BLUE)
    b.append(arrow(263, 150, 316, 131))
    b.append(arrow(263, 184, 316, 203))
    b.append(box(610, 104, 250, 126, PALE_BLUE, BLUE))
    b.append(text(622, 127, "Fusion by rank", 14, weight=700))
    b.append(
        lines(
            622,
            149,
            ["0.5 / (60 + rank by words)", "+ 1 / (60 + rank by meaning)", "+ 1 for the 3 nearest by meaning"],
            12.5,
            18,
            fill=INK,
        )
    )
    b.append(text(622, 214, "15 passages kept", 12.5, MUTED))
    b.append(arrow(553, 131, 606, 150))
    b.append(arrow(553, 203, 606, 184))
    card(
        b,
        900,
        104,
        170,
        126,
        "Cited article",
        ["if the parameter", "already names its", "source, that article", "is placed first"],
        PALE_BLUE,
        BLUE,
    )
    b.append(arrow(897, 167, 864, 167))
    b.append(arrow(735, 233, 735, 262))
    b.append(box(30, 266, 1040, 246, BG, INK))
    b.append(text(46, 290, "Passages added on purpose, each with its own limit", 14.5, weight=700))
    legs = [
        ("Articles a passage refers to", "4 per article, 8 in all, two hops", "“the rate set in article D. 633-3”"),
        (
            "Orders applying a retrieved article",
            "6 acts of the last year, 2 passages each",
            "the decree that sets the RSA amount",
        ),
        ("Instruments made under a provision", "6 passages, 2 per instrument", "an Irish S.I. made under section 290"),
        ("Later amendments of a section", "6 passages, 2 per section", "Irish acts, published as passed"),
        ("Versions later in the year", "8 passages, after 1 July", "the energy voucher order of 31 July"),
        (
            "Texts stating the figure EUROMOD holds",
            "4 passages, 3 digits or more",
            "“the substitution of €191.10 for €181.70”",
        ),
        ("Articles of the same act", "3 per article, 6 in all", "“the aid mentioned in article 1”"),
        ("Sources the model says it lacks", "only after a “not found”", "looked up in the corpus, then on the portals"),
    ]
    for i, (head, cap, example) in enumerate(legs):
        x = 46 + (i % 2) * 516
        y = 304 + (i // 2) * 51
        b.append(box(x, y, 496, 44, PALE_AMBER if i == 7 else PALE_BLUE, RULE))
        b.append(text(x + 10, y + 18, head, 13, weight=700))
        b.append(text(x + 486, y + 18, cap, 12, MUTED, anchor="end"))
        b.append(text(x + 10, y + 35, example, 12, MUTED, italic=True))
    svg("full_retrieval.svg", W, 528, b)


def workflow():
    b = []
    title(
        b,
        "One run: one parameter, one system year",
        "Amber steps call a language model. The rest is code and SQL, including checks that can refuse an answer.",
    )
    bw, bh, y = 154, 100, 130
    steps = [
        ("frame", ["writes the query from", "the parameter's", "texts"], PALE_BLUE, BLUE),
        ("retrieve", ["15 passages and those", "reached through", "links"], PALE_BLUE, BLUE),
        ("propose", ["value, date, quote,", "or “not found” with", "what is missing"], PALE_AMBER, AMBER),
        ("critique", ["checks by code, then", "a model if they", "pass"], PALE_AMBER, AMBER),
        ("diff", ["against the value", "EUROMOD holds:", "gives the routing"], PALE_BLUE, BLUE),
        ("enqueue", ["writes the item", "for a person", "to decide"], PALE_GREEN, GREEN),
    ]
    xs = [30 + i * 177 for i in range(6)]
    for i, ((name, rows, fill, stroke), x) in enumerate(zip(steps, xs)):
        card(b, x, y, bw, bh, name, rows, fill, stroke, head_size=15)
        if i:
            b.append(arrow(x - 20, y + 50, x - 3, y + 50))
    # Retry loop above.
    b.append(path(f"M{xs[3] + 77} {y} V{y - 20} H{xs[2] + 77} V{y - 4}", dash=True))
    b.append(text(xs[3] + 88, y - 14, "refused: again, with the reason", 12, MUTED))
    # Early exits.
    b.append(box(30, 262, 331, 86, PALE_GREY, GREY))
    b.append(text(42, 284, "Not sent to a model at all", 13.5, weight=700))
    b.append(
        lines(
            42,
            303,
            [
                "value set by the national team",
                "value computed from another parameter ($PSS * 4)",
                "both go straight to diff, with their routing",
            ],
            12,
            16,
            fill=MUTED,
        )
    )
    # Gap fill.
    b.append(box(384, 284, 508, 136, BG, AMBER, dash=True))
    b.append(text(398, 306, "Gap filling: “not found”, at most 2 rounds", 13.5, weight=700))
    card(
        b,
        398,
        320,
        232,
        86,
        "scout",
        ["searches the official portals", "and downloads at most", "2 acts into the library"],
        PALE_AMBER,
        AMBER,
        size=12,
        gap=16,
    )
    card(
        b,
        646,
        320,
        232,
        86,
        "locate",
        ["looks the named act or", "article up in the library,", "puts it in front"],
        PALE_BLUE,
        BLUE,
        size=12,
        gap=16,
    )
    b.append(arrow(632, 363, 643, 363))
    b.append(path(f"M{xs[3] + 100} {y + bh} V280"))
    b.append(text(xs[3] + 110, 262, "not found", 12, MUTED))
    b.append(path(f"M{xs[2] + 50} 284 V{y + bh + 4}"))
    b.append(text(xs[2] + 60, 262, "propose again", 12, MUTED))
    # Mechanical checks.
    b.append(box(30, 440, 1040, 118, PALE_BLUE, BLUE))
    b.append(text(46, 463, "The checks made by code, inside critique", 14.5, weight=700))
    checks = [
        ("Quote", ["found character for", "character in the", "cited passage"]),
        ("Operands", ["of a computed value:", "each one quoted, the", "quote stating it"]),
        ("Arithmetic", ["recomputed, with a", "closed list of", "constants"]),
        ("Dates", ["fit the system year", "and the parameter's", "temporal basis"]),
        ("Range", ["a rate lies between", "−1 and 1, unless its", "unit says otherwise"]),
        ("Later texts", ["amendments of the", "quoted section are", "put in view"]),
    ]
    for i, (head, rows) in enumerate(checks):
        x = 46 + i * 172
        b.append(text(x, 487, head, 13, BLUE, 700))
        b.append(lines(x, 505, rows, 12, 16, fill=MUTED))
    svg("full_workflow.svg", W, 572, b)


def temporal():
    b = []
    title(
        b,
        "Which law answers for system year 2025? Three temporal bases",
        "The basis is curated for each parameter. It decides the date on which the library is read.",
    )
    left, right = 250, 1060
    span = (right - left) / 30  # months from July 2024 to December 2026

    def at(year, month, day=1):
        return left + ((year - 2024) * 12 + (month - 7) + (day - 1) / 31) * span

    for year, month, label in [
        (2024, 7, "Jul 2024"),
        (2025, 1, "Jan 2025"),
        (2025, 7, "Jul 2025"),
        (2026, 1, "Jan 2026"),
        (2026, 7, "Jul 2026"),
    ]:
        x = round(at(year, month), 1)
        b.append(f'<line x1="{x}" y1="112" x2="{x}" y2="392" stroke="{RULE}"/>')
        b.append(text(x, 106, label, 12.5, MUTED, anchor="middle"))
    xa, xz = at(2025, 1), at(2026, 1)
    b.append(f'<rect x="{xa:.1f}" y="112" width="{xz - xa:.1f}" height="280" fill="{PALE_BLUE}" opacity="0.6"/>')
    b.append(text((xa + xz) / 2, 408, "system year 2025", 12.5, BLUE, 700, "middle"))

    def row(y, name, rows, start, end, anchor, note, bar):
        b.append(text(30, y + 14, name, 15, weight=700))
        b.append(lines(30, y + 33, rows, 12, 16, fill=MUTED))
        b.append(box(round(start, 1), y + 8, round(end - start, 1), 24, BG, BLUE))
        b.append(text(round(end - 10, 1), y + 25, bar, 12, BLUE, anchor="end"))
        b.append(f'<circle cx="{anchor:.1f}" cy="{y + 20}" r="8" fill="{AMBER}"/>')
        b.append(text(round(start, 1), y + 52, note, 12, MUTED))

    row(
        124,
        "in_force",
        ["the default"],
        at(2025, 1),
        at(2026, 1),
        at(2025, 7),
        "read on 1 July; versions starting by 31 December are added and marked",
        "versions in force",
    )
    row(
        214,
        "start_of_year",
        ["values EUROMOD holds as", "they stood in January"],
        at(2025, 1),
        at(2025, 7),
        at(2025, 1),
        "read on 1 January; a revision in June or July belongs to the next system year",
        "version of January",
    )
    row(
        304,
        "income_year",
        ["French income tax: the law", "names the income of 2024"],
        at(2025, 2, 16),
        at(2026, 2, 21),
        at(2025, 7),
        "CGI art. 197 in force 16 Feb 2025 to 21 Feb 2026: “revenus de 2024”, which EUROMOD applies in 2025",
        "for 2024 income",
    )
    b.append(f'<circle cx="38" cy="426" r="7" fill="{AMBER}"/>')
    b.append(text(52, 430, "date on which the library is read", 12.5, MUTED))
    svg("full_temporal.svg", W, 444, b)


def job():
    b = []
    title(
        b,
        "The life of a job",
        "An application only inserts a row and reads rows. The worker does the rest.",
    )
    states = [
        (30, "queued", ["inserted by an", "application, the MCP", "server or the command", "line"], PALE_GREEN, GREEN),
        (
            300,
            "running",
            ["claimed with FOR UPDATE", "SKIP LOCKED, highest", "priority first; one", "subprocess per job"],
            PALE_AMBER,
            AMBER,
        ),
        (790, "succeeded", ["@result line stored in", "ops.jobs.result"], PALE_BLUE, BLUE),
    ]
    for x, name, rows, fill, stroke in states:
        card(b, x, 116, 200, 110 if len(rows) > 2 else 72, name, rows, fill, stroke, head_size=15)
    card(
        b,
        790,
        200,
        280,
        72,
        "failed",
        ["non-zero exit, or a worker silent for 60 s;", "never put back in the queue by itself"],
        BG,
        RED,
    )
    card(b, 790, 284, 280, 72, "cancelled", ["SIGTERM, 10 s later SIGKILL, to the", "whole process group"], BG, GREY)
    b.append(arrow(233, 170, 296, 170))
    b.append(arrow(503, 152, 786, 152))
    b.append(path("M503 190 H640 V236 H786"))
    b.append(path("M620 190 V320 H786"))
    b.append(text(516, 142, "exit code 0", 12, MUTED))
    b.append(text(650, 228, "error", 12, MUTED))
    b.append(text(630, 312, "cancel requested", 12, MUTED))
    card(
        b,
        300,
        252,
        290,
        104,
        "ops.job_events",
        ["every output line, as it comes", "@progress {json} lines feed the", "progress bar; kept 30 days"],
        PALE_GREY,
        GREY,
    )
    b.append(arrow(400, 229, 400, 248))
    b.append(text(30, 396, "Lanes", 14.5, weight=700))
    lanes = [
        ("3 parallel slots", ["workflow, ingest, eval,", "draft-golden, impact,", "chat (priority 50)"], BG, GREY),
        ("One of each at a time", ["embed, translate,", "translate-params: they", "share one backlog"], BG, GREY),
        (
            "GPU lock",
            ["an advisory lock lets one", "embedding build use the", "GPU, the scout's included"],
            PALE_AMBER,
            AMBER,
        ),
        (
            "Warm encoder",
            ["encode (priority 100), in", "the worker's own process,", "polled every 50 ms"],
            PALE_BLUE,
            BLUE,
        ),
    ]
    for i, (head, rows, fill, stroke) in enumerate(lanes):
        card(b, 30 + i * 265, 408, 245, 98, head, rows, fill, stroke)
    svg("full_job.svg", W, 522, b)


def deployment():
    b = []
    title(
        b,
        "Where each part runs at JRC, and who opens which connection",
        "As reported by JRC on 8 December 2026. Dashed: exists in the code, use at JRC not confirmed.",
    )
    b.append(box(20, 96, 1060, 386, BG, GREY))
    b.append(text(36, 118, "JRC network", 13, MUTED, 600))
    b.append(box(40, 132, 270, 330, PALE_GREEN, GREEN))
    b.append(text(54, 156, "Analyst's workstation or VDI", 14, weight=700))
    card(
        b, 54, 170, 242, 84, "Review application", ["holds the analyst's database", "login and nothing else"], BG, GREEN
    )
    card(b, 54, 264, 242, 84, "RAG chat", ["same rule; a question is", "a job in the database"], BG, GREEN)
    card(
        b,
        54,
        358,
        242,
        90,
        "Analyst's own assistant",
        ["through the MCP server:", "searches, submits findings"],
        BG,
        GREEN,
        dash=True,
    )
    b.append(box(420, 132, 280, 190, PALE_BLUE, BLUE))
    b.append(text(434, 156, "PostgreSQL 17 + pgvector", 14, weight=700))
    b.append(text(434, 174, "run by JRC's IT team", 12.5, MUTED))
    card(b, 434, 188, 252, 56, "nomos-core", ["law, parameters, reviews, jobs"], BG, BLUE)
    card(b, 434, 254, 252, 56, "nomos-phoenix", ["traces"], BG, BLUE)
    b.append(box(420, 340, 280, 122, PALE_AMBER, AMBER))
    b.append(text(434, 364, "Virtual machine, Podman", 14, weight=700))
    b.append(text(434, 382, "run by a JRC developer", 12.5, MUTED))
    b.append(
        lines(434, 406, ["worker: model keys, BGE-M3, internet", "SearXNG (web search); Phoenix: to decide"], 12.5, 18)
    )
    card(
        b,
        800,
        132,
        262,
        118,
        "GPT@JRC",
        ["OpenAI-compatible gateway", "GLM-5.3-Flash", "Qwen3.8-27B-FP8", "(MiniMax to be removed)"],
        PALE_AMBER,
        AMBER,
    )
    b.append(arrow(298, 210, 416, 210))
    b.append(path("M298 300 H360 V230 H416"))
    b.append(text(318, 201, "SQL 5432", 12, MUTED))
    b.append(path("M298 400 H416", dash=True))
    b.append(text(310, 391, "MCP 8765", 12, MUTED))
    b.append(arrow(560, 340, 560, 326))
    b.append(text(570, 336, "SQL", 12, MUTED))
    b.append(path("M703 385 H750 V190 H796"))
    b.append(text(758, 300, "HTTPS", 12, MUTED))
    card(
        b,
        800,
        520,
        262,
        88,
        "Official portals",
        ["Légifrance, BOE, eISB, e-TAR,", "wetten.overheid.nl, gazettes"],
        PALE_GREY,
        GREY,
    )
    b.append(path("M703 430 H930 V516"))
    b.append(text(720, 422, "HTTPS, outbound only", 12, MUTED))
    card(
        b,
        40,
        500,
        690,
        108,
        "What the design rules out",
        [
            "a workstation calls a model, reaches a portal or runs an embedding;",
            "a key is stored in the database or on a workstation;",
            "a machine outside opens a connection into the JRC network.",
        ],
        BG,
        GREY,
        gap=18,
    )
    svg("full_deployment.svg", W, 624, b)


def tokens():
    b = []
    title(
        b,
        "Where the prompt tokens go: the largest share is spent after a first “not found”",
        "Prompt tokens by step, all models, runs of 18 to 25 November 2026 (158.5 million in all)",
    )
    rows = [
        ("First proposal", 50.0, "31 %", "1 669 calls"),
        ("Proposal after a gap-filling round", 55.7, "35 %", "1 108 calls"),
        ("Proposal retried on the same passages", 5.3, "3 %", "176 calls"),
        ("Critique", 45.2, "28 %", "1 466 calls"),
        ("Scout (queries, choice of acts)", 2.3, "1 %", "2 346 calls"),
    ]
    left, scale = 330, 9.6
    for i, (label, value, share, calls) in enumerate(rows):
        y = 104 + i * 38
        b.append(text(left - 12, y + 18, label, 13.5, anchor="end"))
        w = value * scale
        b.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="26" rx="3" fill="{BLUE}"/>')
        b.append(text(left + w + 10, y + 18, f"{value:.1f} M", 13.5, weight=700))
        b.append(text(left + w + 72, y + 18, f"{share} · {calls}", 12.5, MUTED))
    svg("full_tokens.svg", W, 306, b)


def progress():
    b = []
    title(
        b,
        "Ready to accept, before and after a week of work on the library and the code",
        "GPT (gpt-6-luna, checked by gpt-6.1-sol), November 2026. Share of the parameters set by legislation.",
    )
    rows = [
        ("France, all parameters", "16 to 24 Nov, 340 parameters", 235 / 340, 282 / 340),
        ("France, panel", "17 to 24 Nov, 49 parameters", 41 / 49, 37 / 49),
        ("Ireland, panel", "17 to 24 Nov, 47 parameters", 13 / 47, 19 / 47),
        ("Spain, panel", "17 to 24 Nov, 49 parameters", 27 / 49, 32 / 49),
        ("The Netherlands, panel", "first to third run, 50 parameters", 27 / 50, 33 / 50),
        ("Lithuania, panel", "17 to 24 Nov, 47 parameters", 42 / 47, 41 / 47),
    ]
    left, right, top = 330, 1040, 120
    sc = right - left
    bottom = top + len(rows) * 46
    for g in (0, 25, 50, 75, 100):
        x = left + g / 100 * sc
        b.append(f'<line x1="{x}" y1="{top - 8}" x2="{x}" y2="{bottom}" stroke="{RULE}"/>')
        b.append(text(x, bottom + 18, f"{g} %", 12, FAINT, anchor="middle"))
    for i, (name, note, before, after) in enumerate(rows):
        y = top + i * 46 + 16
        b.append(text(30, y, name, 14, weight=700))
        b.append(text(30, y + 17, note, 12, MUTED))
        xa, xb = left + before * sc, left + after * sc
        b.append(f'<line x1="{xa:.1f}" y1="{y + 4}" x2="{xb:.1f}" y2="{y + 4}" stroke="{GREY}" stroke-width="5"/>')
        b.append(f'<circle cx="{xa:.1f}" cy="{y + 4}" r="7" fill="{BG}" stroke="{MUTED}" stroke-width="2.5"/>')
        b.append(f'<circle cx="{xb:.1f}" cy="{y + 4}" r="7" fill="{BLUE}"/>')
        s = 1 if after >= before else -1
        b.append(
            text(round(xa - 14 * s, 1), y + 9, f"{before * 100:.0f}", 13, MUTED, anchor="end" if s > 0 else "start")
        )
        b.append(text(round(xb + 14 * s, 1), y + 9, f"{after * 100:.0f}", 13, BLUE, 700, "start" if s > 0 else "end"))
    b.append(f'<circle cx="{left + 6}" cy="98" r="6" fill="{BG}" stroke="{MUTED}" stroke-width="2.5"/>')
    b.append(text(left + 20, 103, "before", 12.5, MUTED))
    b.append(f'<circle cx="{left + 96}" cy="98" r="6" fill="{BLUE}"/>')
    b.append(text(left + 110, 103, "after", 12.5, MUTED))
    svg("full_progress.svg", W, bottom + 34, b)


def rag_chat():
    """nomos-rag-chat-architecture.svg in this look; edit the content there, not here."""
    s = (HERE / "nomos-rag-chat-architecture.svg").read_text(encoding="utf-8")
    for old, new in [
        ('<rect width="1600" height="96" fill="rgb(0,68,148)"/>', f'<rect width="1600" height="96" fill="{HEADER}"/>'),
        (
            '<rect y="96" width="1600" height="5" fill="rgb(255,214,23)"/>',
            f'<rect y="95" width="1600" height="2" fill="{GREY}"/>',
        ),
        (
            ".title { font-size: 32px; font-weight: 400; fill: #fff; }",
            ".title { font-size: 30px; font-weight: 700; fill: #000; }",
        ),
        ("fill: rgb(214,226,240);", f"fill: {MUTED};"),
        ("Nómos RAG chat — ask", "Nómos RAG chat: ask"),
        ("Arial, 'Helvetica Neue', Helvetica, sans-serif", FONT),
        ("rgb(0,68,148)", BLUE),
    ]:
        if old not in s:
            raise SystemExit(f"nomos-rag-chat-architecture.svg no longer contains: {old}")
        s = s.replace(old, new)
    (HERE / "full_rag_chat.svg").write_text(s, encoding="utf-8")
    print("wrote full_rag_chat.svg")


if __name__ == "__main__":
    rag_chat()
    database()
    ingestion()
    retrieval()
    workflow()
    temporal()
    job()
    deployment()
    tokens()
    progress()
