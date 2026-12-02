"""Irish statutory instruments, as made, from eISB.

Many Irish amounts are not in any Act: the Act says «as may be prescribed»
and a Minister's regulations state the figure (qualified-adult income limits,
the Housing Assistance Payment rent limits, the childcare subsidy rates). eISB
serves an S.I. as one print-style HTML page — no XML, unlike an Act — where
every paragraph is a ``<p>`` in a layout table and a real table is a nested
``<table>``. There is no structure markup, so the text is cut on what the
drafting itself guarantees: after the enacting words («hereby make the
following Regulations»), regulations are numbered 1., 2., 3. … in order, and a
centred «SCHEDULE n» opens a schedule.

Source id ``2007/si/142``. The text is as made: an S.I. amended or revoked
later is not marked so here (eISB publishes no consolidation, and the Law
Reform Commission revises very few S.I.s), which the version's
``amendment_note`` records; the Legislation Directory's relations say what
changed it (`directory.py`).

What the S.I. says about itself before its provisions is kept (ADR 0007,
`enabling.py`): who made it and so its norm level, the parent Act sections it
is made under — one `implements` relation per section, from the day it comes
into operation —, and the term its provisions go by («article 90» in the 1996
PRSI regulations, «reg. 4» in most Regulations, «r.» in Rules), which the
citation uses. The unit's identity (``reg_<n>``) does not change with the term.
"""

from __future__ import annotations

import re
from datetime import date
from html.parser import HTMLParser

from nomotheca_ingest.core.ir import (
    InstrumentIR,
    InstrumentRelationIR,
    ParsedDoc,
    Snapshot,
    SourceRef,
    TextIR,
    UnitIR,
    VersionIR,
    VersionStatus,
)
from nomotheca_ingest.core.text import UniqueCitations, month_names, pipe_rows
from nomotheca_ingest.countries.ie import enabling as enabling_clause

EISB_BASE = "https://www.irishstatutebook.ie"

_SI_ID_RE = re.compile(r"^(\d{4})/si/(\d+)$")
_MONTHS = month_names(["en"])
_VOID = frozenset({"img", "br", "hr", "col", "meta", "link", "input"})

_TITLE_RE = re.compile(r"S\.I\. No\. \d+/\d{4}\s*-\s*(.+)")
_IN_EXERCISE_RE = re.compile(r"\bin exercise of\b", re.IGNORECASE)
_ENACTING_RE = re.compile(r"\bhereby\b[^.]{0,80}\b(?:follow|as follows)", re.IGNORECASE)
_NUMBERED_RE = re.compile(r"^(\d{1,3}[A-Z]?)\.\s*(?=\S)")
_SCHEDULE_RE = re.compile(r"^(?:(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH) )?SCHEDULE(?: (\d+[A-Z]?))?$")
_ORDINALS = {"FIRST": "1", "SECOND": "2", "THIRD": "3", "FOURTH": "4", "FIFTH": "5", "SIXTH": "6"}
_SEAL_RE = re.compile(r"^(?:GIVEN under|Given under|GIVEN this|Dated this|L\.S\.)")
_NOTE_RE = re.compile(r"^EXPLANATORY NOTE", re.IGNORECASE)
_DATE = r"(\d{1,2})(?:st|nd|rd|th)?(?: day of)? (\w+),? (\d{4})"
_OPERATION_RE = re.compile(r"comes? into (?:operation|effect|force) on (?:the )?" + _DATE)
_MADE_RE = re.compile(r"(?:GIVEN under|Given under|GIVEN this|Dated this)[^\n]*\n?[^\n]*?" + _DATE)
_NOTICE_RE = re.compile(r"Iris Oifigiúil[”\"’]? of " + _DATE)


def is_si(source_id: str) -> bool:
    return _SI_ID_RE.match(source_id) is not None


def si_url(source_id: str) -> str:
    """The whole instrument on one page."""
    return f"{EISB_BASE}/eli/{source_id}/made/en/print"


def si_eli(source_id: str) -> str:
    return f"{EISB_BASE}/eli/{source_id}"


#: A register's «Reg.», «Art.», «Rule», «Para.», «Cl.» name a numbered provision, «Sch.» a schedule.
_PROVISION_KINDS = {"reg", "regulation", "art", "article", "rule", "r", "para", "paragraph", "cl", "clause"}
_SCHEDULE_KINDS = {"sch", "schedule"}


def unit_national_id(si_id: str, kind: str, which: str) -> str | None:
    """The national id of the unit «Reg. 15(2)» or «Sch. 2» names in an S.I.; None for a Part or Chapter.

    A provision is ``<si>/reg_<n>`` whatever the S.I. calls it, so a register's
    «Art. 17» finds the 1996 regulations' article 17.
    """
    number = re.match(r"\s*(\d{1,4}[A-Z]{0,3})", which)
    key = kind.lower().rstrip(".")
    if key.endswith("s") and key[:-1] in _PROVISION_KINDS | _SCHEDULE_KINDS:
        key = key[:-1]  # «Regs.», «Arts.», «Schs.»
    if number is None:
        return None
    if key in _PROVISION_KINDS:
        return f"{si_id}/reg_{number.group(1)}"
    if key in _SCHEDULE_KINDS:
        return f"{si_id}/sched_{number.group(1)}"
    return None


class _Blocks(HTMLParser):
    """The page's content as a list of blocks: ("p", text, centred) or ("table", rows, False).

    A stream, not a tree: the layout table never closes its rows, so a tree
    would nest thousands deep.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.blocks: list[tuple[str, object, bool]] = []
        self._in_title = False
        self._content = False
        self._tables = 0  # 1 = the layout table, 2+ = a real table
        self._text: list[str] | None = None
        self._centred = False
        self._rows: list[list[str]] = []
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "title":
            self._in_title = True
        if tag == "div" and "act-content" in values.get("class", ""):
            self._content = True
        if not self._content:
            return
        if tag == "table":
            self._flush()
            self._tables += 1
            if self._tables == 2:
                self._rows = []
        elif self._tables >= 2:
            if tag == "tr":
                self._rows.append([])
            elif tag in ("td", "th"):
                self._cell = []
        elif tag == "p":
            self._flush()
            self._text = []
            self._centred = "text-align:center" in values.get("style", "")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if not self._content:
            return
        if tag == "table" and self._tables:
            self._tables -= 1
            if self._tables == 1:
                rows = pipe_rows(self._rows)
                if rows:
                    self.blocks.append(("table", rows, False))
            elif self._tables == 0:
                self._flush()
                self._content = False
        elif self._tables >= 2 and tag in ("td", "th") and self._cell is not None:
            if self._rows:
                self._rows[-1].append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "p":
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        elif self._cell is not None:
            self._cell.append(data)
        elif self._text is not None:
            self._text.append(data)

    def _flush(self) -> None:
        if self._text is not None:
            text = " ".join("".join(self._text).split())
            if text:
                self.blocks.append(("p", text, self._centred))
        self._text = None


def _date(match: re.Match | None) -> date | None:
    if match is None:
        return None
    month = _MONTHS.get(match.group(2).lower())
    try:
        return date(int(match.group(3)), month, int(match.group(1))) if month else None
    except ValueError:
        return None


def parse_si(payload: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
    """Cut one statutory instrument into its numbered provisions and schedules."""
    match = _SI_ID_RE.match(ref.source_id)
    if match is None:
        raise ValueError(f"not a statutory instrument id: {ref.source_id!r}")
    year, number = int(match.group(1)), match.group(2)
    try:
        html = payload.decode("utf-8")
    except UnicodeDecodeError:
        html = payload.decode("cp1252", errors="replace")
    page = _Blocks()
    page.feed(html)
    page.close()
    blocks = page.blocks
    if not blocks:
        raise ValueError(f"eISB page for {ref.source_id!r} has no content (no div.act-content)")

    title_match = _TITLE_RE.search(" ".join(page.title.split()))
    title = title_match.group(1).strip() if title_match else f"S.I. No. {number} of {year}"
    name = f"{title} (S.I. No. {number} of {year})"

    flat = "\n".join(text if kind == "p" else "\n".join(text) for kind, text, _ in blocks)
    made = _date(_MADE_RE.search(flat)) or _date(_NOTICE_RE.search(flat)) or date(year, 1, 1)
    stated = [d for d in map(_date, _OPERATION_RE.finditer(flat)) if d is not None]
    valid_from = min(stated) if stated else made

    # The provisions start after the enacting words; without them (a rare
    # scheme or notice) the whole text is one unit.
    start = next(
        (i + 1 for i, (kind, text, _) in enumerate(blocks) if kind == "p" and _ENACTING_RE.search(text)),
        0,
    )
    # The enabling clause: from the paragraph saying «in exercise of the
    # powers» (its own, or the enacting one) to the enacting words.
    preamble = [text for kind, text, _ in blocks[:start] if kind == "p"]
    first = next((i for i, text in enumerate(preamble) if _IN_EXERCISE_RE.search(text)), max(len(preamble) - 1, 0))
    enacting = " ".join(preamble[first:])
    units: list[tuple[str, str, list[str]]] = []  # (unit_type, label, lines)
    expected = 1
    in_schedule = False
    pending: list[str] = []  # centred headings waiting for the provision they introduce
    for kind, text, centred in blocks[start:]:
        if kind == "table":
            (units[-1][2] if units else pending).extend(text)
            continue
        if _NOTE_RE.match(text):
            break  # the explanatory note is not part of the instrument
        schedule = _SCHEDULE_RE.match(text) if centred else None
        if schedule:
            in_schedule = True
            label = schedule.group(2) or _ORDINALS.get(schedule.group(1) or "", "")
            units.append(("schedule", label, [text]))
            pending = []
            continue
        if _SEAL_RE.match(text):
            in_schedule = False
            expected = -1  # signature block: nothing more until a schedule
            continue
        if in_schedule:
            units[-1][2].append(text)
            continue
        if expected < 0:
            continue
        numbered = _NUMBERED_RE.match(text)
        label = numbered.group(1) if numbered else ""
        # The next number, or a lettered insert after the last one (7A after 7):
        # a numbered item inside a provision starts over and opens nothing.
        if label == str(expected) or (label[-1:].isalpha() and label[:-1] == str(expected - 1)):
            if label == str(expected):
                expected += 1
            # A side heading sits on its own line before the number it titles;
            # without a centred style it was read as the previous provision's end.
            if units and not pending and units[-1][0] == "regulation" and len(units[-1][2]) > 1:
                last = units[-1][2][-1]
                if len(last) < 100 and last[-1:] not in ".;:,—" and " | " not in last:
                    pending = [units[-1][2].pop()]
            units.append(("regulation", label, [*pending, text]))
            pending = []
        elif centred and (not units or len(text) < 120):
            pending.append(text)
        elif units:
            units[-1][2].append(text)
        else:
            pending.append(text)
    if not units:
        units = [("regulation", "1", [text if kind == "p" else "\n".join(text) for kind, text, _ in blocks[start:]])]

    provisions_text = "\n".join("\n".join(lines) for unit_type, _, lines in units if unit_type != "schedule")
    term = enabling_clause.provision_term(provisions_text, title)
    abbreviation = enabling_clause.PROVISION_ABBREVIATION[term]
    made_by = enabling_clause.maker(enacting) if enacting else None
    parents = enabling_clause.enabling(enacting) if enacting else []

    citations = UniqueCitations()
    paths: set[str] = set()
    ir_units: list[UnitIR] = []
    for ordinal, (unit_type, label, lines) in enumerate(units, start=1):
        content = "\n".join(lines).strip()
        if not content:
            continue
        if unit_type == "schedule":
            citation = citations.claim(f"{name}, Sch. {label}".rstrip() if label else f"{name}, Sch.")
            token = f"sched_{label or ordinal}"
        else:
            citation = citations.claim(f"{name}, {abbreviation} {label}")
            token = f"reg_{label}"
        path = token.lower()
        if path in paths:
            path = f"{path}_{ordinal}"
        paths.add(path)
        ir_units.append(
            UnitIR(
                unit_type="schedule" if unit_type == "schedule" else term,
                path=path,
                citation=citation,
                ordinal=ordinal,
                national_id=f"{ref.source_id}/{token}",
                versions=[
                    VersionIR(
                        valid_from=valid_from,
                        valid_to=None,
                        status=VersionStatus.IN_FORCE,
                        source_version_id=f"{ref.source_id}/{token}/made",
                        eli_version=f"{si_eli(ref.source_id)}/made/en/html",
                        citation_label=citation,
                        fetch_snapshot_id=snapshot.id,
                        amendment_note={
                            "as_made": True,
                            "effective_date_basis": "comes_into_operation" if stated else "made",
                        },
                        texts=[TextIR(lang="en", content=content)],
                    )
                ],
            )
        )

    instrument = InstrumentIR(
        jurisdiction=ref.jurisdiction,
        source_code=ref.source_code,
        instrument_type="statutory_instrument",
        national_id=ref.source_id,
        eli=si_eli(ref.source_id),
        title={"en": name},
        adoption_date=made,
        publication_date=made,
        units=ir_units,
        metadata={
            "si_number": number,
            "si_year": str(year),
            "as_made": True,
            "made_by": made_by,
            "norm_level": enabling_clause.norm_level(made_by).value,
            "provision_term": term,
            "enabling": [
                {"act": parent.act, "national_id": parent.national_id, "provisions": parent.provisions}
                for parent in parents
            ],
        },
    )
    relations = [
        InstrumentRelationIR(
            relation_type="implements",
            from_ref=ref.source_id,
            to_ref=parent.national_id,
            to_title=None if parent.national_id else parent.act,
            to_unit=f"{parent.national_id}/section/{provision}" if parent.national_id and provision else None,
            to_provision=f"section/{provision}" if provision and not parent.national_id else None,
            effective_date=valid_from,
            metadata={
                "source": "enabling words",
                "act": parent.act,
                "provision": f"s. {provision}" if provision else None,
                "made_by": made_by,
            },
        )
        for parent in parents
        for provision in (parent.provisions or [None])
    ]
    return ParsedDoc(
        ref=ref,
        instruments=[instrument],
        relations=relations,
        metadata={"provisions": len(ir_units), "as_made": True},
    )
