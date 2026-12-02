"""Which wording of a Finlex provision was in force when.

A Finlex consolidated text is not the law on one day. A version is minted
each time an amending statute is *published*, so it prints the new wording
first, an editors' note saying when that wording starts, and then the wording
it replaces — which may still be the one in force:

    <subsection eId="…sec_124__subsec_3v20260393">  … tuloveroprosentti on 4,66.
    <hcontainer name="noteAuthorial">  L:lla 393/2026 muutettu 3 momentti tuli
                                       voimaan 1.6.2026. Aiempi sanamuoto kuuluu:
    <subsection eId="…sec_124__subsec_3v20240702">  … tuloveroprosentti on 4,67.
    <hcontainer name="noteAuthorial">  L:lla 702/2024 muutettu 3 momentti tuli
                                       voimaan 1.1.2025. Aiempi sanamuoto kuuluu:
    <subsection eId="…sec_124__subsec_3v20221302">  … tuloveroprosentti on 4,68.

Read as one text, that section states three rates. Here every element that
can be amended is a *slot* (same eId once the ``v<statute>`` suffix is taken
off) holding its *wordings*, each with the day it starts and, for a temporary
one, the day it ends. A section's text on a date takes, slot by slot, the
wording in force that day (``Provisions.state``); its timeline is that text at
every date on which some wording of it starts or lapses
(``Provisions.timeline``); and of that timeline a document is believed only
for its own time (``vouched``).

Where a wording's dates come from, best first:

1. the editors' note printed after it («tuli voimaan 1.6.2026», «on
   väliaikaisesti voimassa 1.1.2026–31.12.2026»), or the date inside a
   placeholder («105 a § on kumottu L:lla 5.12.2024/702, joka tuli voimaan
   1.1.2025», «58 b § oli väliaikaisesti voimassa 1.1.2020–31.12.2022 …»);
2. the document's ``finlex:amendedBy`` table: the entry into force of the
   statute its eId suffix names. One date per statute, so a statute that
   starts some provisions later (619/2021: 1 July 2021, but its tax scale
   changes 1 January 2023) is only right through 1.;
3. that statute's own commencement clause, then the date it was issued.

A wording with no suffix of its own is as old as the element around it.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, timedelta

from nomotheca_ingest.core.text import path_token, sha256_hex
from nomotheca_ingest.countries.fi.akn import (
    AKN,
    FINLEX,
    NUMERIC_DATE,
    ActMeta,
    commencement_date,
    editorial,
    inline_text,
    label_issue_date,
    lines_of,
    numeric_dates,
    squeeze,
    statute_key,
    statute_number,
    tag,
)

#: The elements Finlex builds an act from, as met in the 164 documents archived
#: on 27 Nov 2026. Containers hold sections; a section is the unit; the rest
#: are its parts. Each may exist in several wordings.
CONTAINERS = frozenset({"part", "chapter"})
UNIT_TAGS = frozenset({"section"})
_SLOTTED = (
    CONTAINERS
    | UNIT_TAGS
    | {
        "subsection",
        "paragraph",
        "subparagraph",
        "intro",
        "wrapUp",
        "heading",
        "crossHeading",
    }
)

#: Slots that are a line of text, not a provision with parts of its own.
_LEAVES = frozenset({"heading", "crossHeading"})

_SUFFIX_RE = re.compile(r"v(\d{8})(?=(?:_\d+)?$)")
#: «L:lla 393/2026 muutettu 3 momentti …», «A:lla 12/2024 lisätty 2 § …».
_AMENDING_NOTE_RE = re.compile(r"^\S{1,14}:lla \d+/\d{4} (?:väliaikaisesti )?(muutettu|lisätty|kumottu)\b")
#: «1 momentti on L:lla 873/2026 väliaikaisesti muutetussa muodossaan voimassa …».
_TEMPORARY_NOTE_RE = re.compile(r"^.{1,80}? (?:on|oli) \S{1,14}:lla \d+/\d{4} väliaikaisesti muutetussa muodossaan\b")
_WINDOW_RE = re.compile(NUMERIC_DATE + r"\s*[–—-]\s*" + NUMERIC_DATE)
_UNTIL_RE = re.compile(r"voimassa (?:väliaikaisesti )?" + NUMERIC_DATE + r" saakka")
_EARLIER = "Aiempi sanamuoto kuuluu:"
#: What an amending act prints where it leaves the amended act's text out.
OMISSION = "– – – – – – – – – – – – – –"
#: eId-style prefixes for the elements of an act as enacted, which carry no eId.
_KEY_PREFIX = {"section": "sec", "chapter": "chp", "part": "part"}
#: A list item's slot name: its number, and Finlex's count of a repeated one.
_ITEM_KEY_RE = re.compile(r"para_([0-9a-z]+?)(?:_\d+)?$")
_NUM_WORDS_RE = re.compile(r"§|\bluku\b|\bosa\b|\s+", re.IGNORECASE)
#: «105 a § on kumottu L:lla 5.12.2024/702, joka tuli voimaan 1.1.2025.»
_REPEAL_RE = re.compile(r"^.{1,60}? on kumottu \S{1,14}:lla ")
#: «58 b § oli väliaikaisesti voimassa 1.1.2020–31.12.2022 L:lla 1557/2019.»
_LAPSE_RE = re.compile(r"^.{1,60}? oli väliaikaisesti voimassa " + NUMERIC_DATE + r"\s*[–—-]\s*" + NUMERIC_DATE)
#: The part of a repeal placeholder that says when: it reads «tulee» before the
#: day and «tuli» after, and is dropped later on. The validity carries it.
_REPEAL_DAY_RE = re.compile(r"(?:, joka| ja) (?:tuli|tulee) voimaan " + NUMERIC_DATE)
#: «5.12.2024/702»: a statute's date of issue and number.
_LABEL_RE = re.compile(NUMERIC_DATE + r"/\d+")
#: The statute a repeal placeholder names, as a label («on kumottu L:lla
#: 30.12.2015/1653»: issued 30 December 2015, number 1653) or bare («L:lla 1653/2015»).
_REPEALED_BY_LABEL_RE = re.compile(r"on kumottu \S{1,14}:lla (" + NUMERIC_DATE + r"/(\d+))")
_REPEALED_BY_NUMBER_RE = re.compile(r"on kumottu \S{1,14}:lla (\d+)/(\d{4})(?!\d)")
#: What stands for the law in the identity of a section that is only a placeholder.
_NO_TEXT = "(kumottu)"
#: The provision a dating note names: «lisätty 5 momentti», «muutettu 105 a §»,
#: «1 momentti on L:lla …». Kind word -> the prefix of that kind's slot name.
_NAMED_RE = re.compile(r"(?:(?:muutettu|lisätty|kumottu) |^)(\d+(?: [a-z])?) (momentti|kohta|alakohta|luku|§)")
_KIND_PREFIX = {"momentti": "subsec", "kohta": "para", "alakohta": "subpara", "luku": "chp", "§": "sec"}


@dataclass(frozen=True, slots=True)
class Remark:
    """An editors' note that dates nothing: printed with the text, never part of the law."""

    text: str


@dataclass(slots=True)
class Wording:
    """One wording of a slot: an element, and the days it is in force."""

    element: ET.Element | None
    #: ``20240702``: the statute that gave this wording, from the eId suffix.
    statute: str | None = None
    #: «5.12.2024/702», shown where Finlex prints it.
    label: str | None = None
    #: First day in force; None = as old as the wording around it.
    start: date | None = None
    #: Last day in force of a temporary wording.
    end: date | None = None
    #: The editors say this slot was added, not amended: nothing stood here before.
    added: bool = False
    #: Not a wording but the editors' placeholder for one: the provision was
    #: repealed, or was temporary and has lapsed.
    placeholder: bool = False
    #: The editors' note that dates this wording, as printed.
    note: str | None = None
    #: Their other notes printed after it (a repealed act the text still names, …).
    remarks: list[str] = field(default_factory=list)
    #: An earlier wording quoted inside a note has no element, only this text.
    quoted: str = ""
    #: Printed away from the other wordings of its slot: whether it is one of
    #: them is for its note to say (see ``Provisions._rehome``).
    stray: bool = False
    #: The element's children in order: slots, plain content, remarks, omission marks.
    items: list[Slot | ET.Element | Remark | str] = field(default_factory=list)

    def slot(self, key: str) -> Slot | None:
        for item in self.items:
            if isinstance(item, Slot) and item.key == key:
                return item
        return None

    def in_force(self, on: date) -> bool:
        return (self.start is None or self.start <= on) and (self.end is None or on <= self.end)


@dataclass(slots=True)
class Slot:
    """One amendable place in the text and every wording of it the document prints."""

    key: str
    kind: str
    wordings: list[Wording] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class State:
    """A unit's text on one day."""

    #: The provisions alone: what makes two states the same law.
    legal: tuple[str, ...]
    #: The provisions with the editors' remarks in place.
    lines: tuple[str, ...]
    #: Statutes whose wording the text carries, oldest first.
    statutes: tuple[str, ...]
    repealed: bool = False
    note: str | None = None


#: A slot's place in the text has no wording the document prints for that day.
UNKNOWN = "unknown"
#: The provision did not exist that day.
ABSENT = "absent"


@dataclass(frozen=True, slots=True)
class Period:
    """One state of a unit and the days it holds: ``[start, end)``."""

    start: date
    end: date | None
    state: State
    #: The same text held before in this document's timeline (a temporary
    #: wording lapsed and the old one is back): a version of its own.
    again: bool = False

    @property
    def identity(self) -> str:
        """What makes this the same version in another document: its legal text."""
        digest = sha256_hex("\n".join(self.state.legal))[:20]
        return f"{digest}@{self.start.isoformat()}" if self.again else digest


def slot_key(element: ET.Element, position: int) -> tuple[str, str | None]:
    """An element's slot name and the statute its eId suffix names.

    ``part_3__chp_5__sec_106v20251141`` -> ``("sec_106", "20251141")``.

    A section is named from its printed number, not from its eId: «105 a §»
    -> ``sec_105a``. The two agree in 17 783 of the 17 794 sections archived on
    27 Nov 2026, and where they do not the number is right. Työttömyysturvalaki
    5 luku 4 § («Palkansaajan työssäoloehdon kertyminen», the wording of
    statute 1300/2023) is served as ``…sec_6v20231300`` in four versions made
    from June 2024 to May 2026: by its eId it is a newer wording of 6 §, the
    entrepreneur's entitlement, and for two years 6 § would have read as 4 §. The earlier
    wording of a section enacted afresh is served as ``…sec_14v20220678_2``.
    The statute still comes from the eId.

    A list item (kohta) prints its number too, but keeps its eId's name unless
    the two disagree: numbers repeat where a subsection holds two lists, which
    the eId tells apart (``…para_1``, ``…para_1_2``). They disagree for two
    items (6 of the 19 936 numbered elements archived), each under a
    neighbour's eId.
    Työttömyysturvalaki 2 a luku 9 § has, since statute 1416/2025, a new item
    «1 a)» served as ``…para_2v20251416`` before item «2)», ``…para_2v20241102``:
    by the eId the new item is a newer wording of item 2, which then vanishes
    from 1 March 2026; 1 luku 5 § serves «10 a)» as ``…para_11v20230685``. A
    subsection (momentti) prints no number: see `_follows_under_its_eid`.

    An act as enacted carries no eId: its chapters are named from their number
    as well, anything else by position, and each is a slot of its own.
    """
    name = tag(element)
    number = _NUM_WORDS_RE.sub("", inline_text(element.find(f"{AKN}num")))
    e_id = element.get("eId")
    if e_id:
        last = e_id.rsplit("__", 1)[-1]
        match = _SUFFIX_RE.search(last)
        key = _SUFFIX_RE.sub("", last)
        if name in UNIT_TAGS and number:
            key = f"sec_{path_token(number)}"
        elif name == "paragraph":
            printed = path_token(number.rstrip(")")) if number else ""
            served = _ITEM_KEY_RE.match(key)
            if printed and served and served.group(1) != printed:
                key = f"para_{printed}"
        return key, match.group(1) if match else None
    if name in _KEY_PREFIX and number:
        return f"{_KEY_PREFIX[name]}_{path_token(number)}", None
    return f"{name}_{position}", None


def _follows_under_its_eid(
    key: str,
    statute: str | None,
    previous_key: str | None,
    previous_statute: str | None,
    noted: bool,
) -> bool:
    """Whether an element named like the one before it is the next provision, not that one's other wording.

    Finlex prints a new wording, an editors' note, then the wording it
    replaces: the newer statute first. Two elements of one name with no note
    between them, the older statute first, are therefore two provisions, the
    second under the first's eId. Laki lasten kotihoidon ja yksityisen hoidon
    tuesta 5 § is served, since statute 1231/2022, as ``…subsec_1v20000562``
    (the home care supplement, 168,19 euros) followed by ``…subsec_1v20221231``
    (the private care supplement, 221,22 euros): taken as one subsection in two
    wordings, the first amount vanishes on 1 March 2023. Tuloverolaki 149 a §
    has ``…subsec_4v19941109`` and ``…subsec_4v19951565`` the same way. In the
    164 documents archived on 27 Nov 2026 a repeated name follows a note 1 285
    times; these two sections (13 documents) are the only ones in this order
    without one. The opposite order without a note (Tuloverolaki 34 a § in
    fin@20250386, where the note is missing and a later version has it) stays
    an earlier wording.
    """
    if noted or key != previous_key or not statute or not previous_statute:
        return False
    return statute > previous_statute


def read_note(text: str) -> tuple[date | None, date | None, bool, str] | None:
    """Read an editors' note that dates the wording before it.

    Returns (first day, last day, added, earlier wording quoted in the note),
    or None for a note about something else («AsuntotuotantoL 247/1966 on
    kumottu AravaL:lla 1189/1993.»).
    """
    amending = _AMENDING_NOTE_RE.match(text)
    if amending is None and _TEMPORARY_NOTE_RE.match(text) is None:
        return None
    head, _, quoted = text.partition(_EARLIER)
    window = _WINDOW_RE.search(head)
    if window is not None:
        # «on väliaikaisesti voimassa 1.1.2026–31.12.2026»
        days = numeric_dates(window.group(0))
        start, end = (days[0], days[1]) if len(days) == 2 else (None, None)
    else:
        # «tuli voimaan 1.6.2026», the bare «muutettu 3 momentti 1.6.2026», and
        # «… ja on voimassa väliaikaisesti 31.12.2029 saakka».
        days = numeric_dates(head)
        start = days[0] if days else None
        until = _UNTIL_RE.search(head)
        last = numeric_dates(until.group(0)) if until else []
        end = last[0] if last else None
    if start is None:
        return None
    if end is not None and end < start:
        end = None
    return start, end, bool(amending and amending.group(1) == "lisätty"), quoted.strip()


class Provisions:
    """The provisions of one Finlex document, slot by slot, with their dates."""

    def __init__(self, wrapper: ET.Element, meta: ActMeta, *, start: date, end: date | None = None) -> None:
        self.meta = meta
        self.start = start
        self.end = end
        self.root = Wording(element=wrapper, start=start, end=end)
        self._build(self.root, None)

    # -- reading the document ------------------------------------------------

    def _build(self, wording: Wording, inherited: str | None) -> None:
        """Sort an element's children into slots, content and notes."""
        element = wording.element
        if element is None:
            return
        own = wording.statute or inherited
        slots: dict[str, Slot] = {}
        last: Wording | None = None
        previous_key: str | None = None
        #: The statute of the slotted element before this one, and whether an
        #: editors' note has been printed since.
        previous_statute: str | None = None
        noted = False
        for position, child in enumerate(element):
            name = tag(child)
            if name == "hcontainer" and child.get("name") == "noteAuthorial":
                self._note(inline_text(child), last, wording, slots)
                noted = True
                continue
            if name == "hcontainer" and child.get("name") == "omission":
                wording.items.append(OMISSION)
                last = None
                continue
            if name not in _SLOTTED:
                wording.items.append(child)
                last = None
                continue
            key, statute = slot_key(child, position)
            if _follows_under_its_eid(key, statute, previous_key, previous_statute, noted):
                key = f"{key}_after_{position}"
            stray = key in slots and key != previous_key
            if stray and not child.get("eId"):
                key, stray = f"{key}_{position}", False  # an act as enacted repeating a number
            previous_key, previous_statute, noted = key, statute, False
            slot = slots.get(key)
            if slot is None:
                slot = slots[key] = Slot(key=key, kind=name)
                wording.items.append(slot)
            last = Wording(
                element=child,
                statute=statute,
                label=child.get(f"{FINLEX}originalVersionLabel"),
                stray=stray,
            )
            slot.wordings.append(last)
            self._date_placeholder(last)
            if last.start is None and statute and statute != own:
                last.start = self._statute_start(statute, last.label)
            if name not in _LEAVES:
                self._build(last, statute or own)

    def _note(self, text: str, last: Wording | None, parent: Wording, slots: dict[str, Slot]) -> None:
        """File an editors' note: on the wording it dates, or as a remark."""
        if not text:
            return
        if last is None:
            parent.items.append(Remark(text))
            return
        dated = read_note(text)
        if dated is None:
            last.remarks.append(text)
            return
        start, end, added, quoted = dated
        last.start, last.end, last.added, last.note = start, end, added, text.partition(_EARLIER)[0].strip()
        if last.stray:
            self._rehome(last, text, parent, slots)
        if quoted:
            # The earlier wording is given in the note itself, not as an element.
            for slot in slots.values():
                if last in slot.wordings:
                    slot.wordings.append(Wording(element=None, quoted=quoted))

    def _rehome(self, stray: Wording, note: str, parent: Wording, slots: dict[str, Slot]) -> None:
        """Give a wording printed away from its slot a slot of its own, when its note says so.

        Wordings of one slot are normally printed together, and normally share
        an eId. Both fail, in opposite ways. Tuloverolaki 105 a § is printed as
        two wordings, then the two of 105 §, then two more: one section's chain,
        cut in two, and the eId is right. Lapsilisälaki 7 § prints, after its
        fourth subsection, a temporary fifth whose eId says ``subsec_1``: taken
        at its word it would replace «Lapsilisä on lasta kohden 94,88 euroa»
        for the whole of 2023. The editors' note tells them apart: «muutettu
        105 a §» agrees with the eId, «lisätty 5 momentti» does not. Where they
        disagree the sentence is believed over the generated id.
        """
        named = _NAMED_RE.search(note.partition(_EARLIER)[0])
        home = next((slot for slot in slots.values() if stray in slot.wordings), None)
        if named is None or home is None:
            return
        key = f"{_KIND_PREFIX[named.group(2)]}_{named.group(1).replace(' ', '')}"
        if key == home.key or not key.startswith(home.key.split("_", 1)[0] + "_"):
            return
        home.wordings.remove(stray)
        stray.stray = False
        slot = slots.get(key)
        if slot is None:
            slot = slots[key] = Slot(key=key, kind=home.kind)
            parent.items.append(slot)
        slot.wordings.append(stray)

    def _date_placeholder(self, wording: Wording) -> None:
        """Recognise the editors' placeholder for a repealed or lapsed provision, and date it.

        «105 a § on kumottu L:lla 5.12.2024/702, joka tuli voimaan 1.1.2025.»
        starts on the day it names (the first date that is not the repealing
        statute's own label; without one, when that statute took effect).
        «58 b § oli väliaikaisesti voimassa 1.1.2020–31.12.2022 L:lla
        1557/2019.» stands where a temporary provision was: it starts the day
        after, and what the provision said is no longer printed.
        """
        element = wording.element
        if element is None or any(tag(child) in _SLOTTED - _LEAVES for child in element):
            return
        text = " ".join(line for child in element if tag(child) == "content" for line in lines_of(child))
        if _REPEAL_RE.match(text):
            found = numeric_dates(_LABEL_RE.sub("", text))
            wording.placeholder = True
            if found:
                wording.start = found[0]
            else:
                # No day in the sentence: the repeal took effect when the
                # statute it names did. (The eId suffix names the last statute
                # to touch the element, which need not be that one.)
                wording.start = self._repeal_start(text) or wording.start
        elif _LAPSE_RE.match(text):
            window = numeric_dates(text)
            wording.placeholder = True
            wording.start = window[1] + timedelta(days=1)

    def _repeal_start(self, sentence: str) -> date | None:
        """The entry into force of the statute a repeal placeholder names."""
        labelled = _REPEALED_BY_LABEL_RE.search(sentence)
        if labelled is not None:
            return self._statute_start(statute_key(labelled.group(4), labelled.group(5)), labelled.group(1))
        numbered = _REPEALED_BY_NUMBER_RE.search(sentence)
        if numbered is not None:
            return self._statute_start(statute_key(numbered.group(2), numbered.group(1)), None)
        return None

    def _statute_start(self, statute: str, label: str | None) -> date | None:
        """The day an amending statute's wordings start, by the best source the document has."""
        tabled = self.meta.amendments.get(statute, (None, None))[0]
        if tabled is not None:
            return tabled
        clause = self.meta.commencements.get(statute)
        stated = commencement_date(clause.text) if clause else None
        return stated or label_issue_date(label or (clause.label if clause else None))

    # -- the text on one day -------------------------------------------------

    def pick(self, slot: Slot, on: date) -> Wording | str:
        """The wording of a slot in force on a date, else ABSENT or UNKNOWN.

        Among the wordings in force, the one that started last; printed first
        when two start together (a statute amended before it took effect: both
        wordings share the day, only the later statute's ever applied).
        """
        live = [(w.start or date.min, -index, w) for index, w in enumerate(slot.wordings) if w.in_force(on)]
        if live:
            return max(live, key=lambda item: item[:2])[2]
        begun = [w for w in slot.wordings if w.start is not None and w.start <= on]
        deciding = max(begun, key=lambda w: w.start) if begun else min(slot.wordings, key=lambda w: w.start or date.min)
        # A slot the editors call «lisätty» has no text before its first day,
        # nor after a temporary addition lapses. Anything else had a wording
        # the document does not print.
        return ABSENT if deciding.added else UNKNOWN

    def render(self, wording: Wording, on: date, *, unit: bool = False) -> State | str:
        """A wording's text on a date, its slots resolved; UNKNOWN when one cannot be.

        A provision's number leads the first line of its text («124 § Veron
        määräytyminen», «1) vuonna 2020 …»). Finlex's label of the statute a
        wording comes from follows it as on finlex.fi: after the number for a
        whole section («124 a § (22.5.2015/654)»), at the end for a part of one.
        A placeholder is printed but is no part of the law: two documents that
        word it differently («tulee voimaan», «tuli voimaan», nothing) still
        show the same state.
        """
        if wording.element is None:
            return State((wording.quoted,), (wording.quoted,), ())
        if wording.placeholder:
            printed = [
                squeeze(_REPEAL_DAY_RE.sub("", line.replace(_EARLIER, "")))
                for item in wording.items
                if isinstance(item, ET.Element) and tag(item) != "num"
                for line in lines_of(item)
            ]
            statutes = (wording.statute,) if wording.statute else ()
            return State((_NO_TEXT,) if unit else (), tuple(printed), statutes, True, wording.note)
        legal: list[str] = []
        lines: list[str] = []
        statutes: set[str] = {wording.statute} if wording.statute else set()
        labelled = bool(wording.label)
        # The number waiting for its first line of text: once for the law,
        # once for what is printed (a placeholder is printed only).
        heads = ["", ""]
        if tag(wording.element) in _LEAVES:
            text = inline_text(wording.element)
            legal, lines = ([text], [text]) if text else ([], [])

        def add(produced: list[str], printed: list[str]) -> None:
            if produced:
                legal.extend(_with_marker(heads[0], produced))
                heads[0] = ""
            if printed:
                lines.extend(_with_marker(heads[1], printed))
                heads[1] = ""

        for item in wording.items:
            if isinstance(item, Remark):
                lines.append(editorial(item.text))
            elif isinstance(item, str):
                add([item], [item])
            elif isinstance(item, Slot):
                chosen = self.pick(item, on)
                if chosen == ABSENT:
                    continue
                inner = UNKNOWN if isinstance(chosen, str) else self.render(chosen, on)
                if isinstance(inner, str):
                    return UNKNOWN
                statutes.update(inner.statutes)
                add(list(inner.legal), list(inner.lines))
            elif tag(item) == "num":
                number = inline_text(item)
                if unit and labelled:
                    number, labelled = f"{number} ({wording.label})", False
                heads = [number, number]
            else:
                produced = lines_of(item)
                add(produced, produced)
        add([heads[0]] if heads[0] else [], [heads[1]] if heads[1] else [])
        if labelled and legal and not legal[-1].endswith(f"({wording.label})"):
            legal[-1] = f"{legal[-1]} ({wording.label})"
            # On the provision's own last line, above any remark printed after it.
            own = [i for i, line in enumerate(lines) if not line.startswith("[Finlex:")]
            if own:
                lines[own[-1]] = f"{lines[own[-1]]} ({wording.label})"
        lines.extend(editorial(remark) for remark in wording.remarks)
        return State(tuple(legal), tuple(lines), tuple(sorted(statutes)), False, wording.note)

    # -- units and their timelines -------------------------------------------

    def unit_paths(self) -> list[tuple[str, ...]]:
        """Slot paths of every section, under whichever wording of its chapter."""
        paths: dict[tuple[str, ...], None] = {}

        def walk(wording: Wording, path: tuple[str, ...]) -> None:
            for item in wording.items:
                if not isinstance(item, Slot):
                    continue
                if item.kind in UNIT_TAGS:
                    paths.setdefault((*path, item.key))
                elif item.kind in CONTAINERS:
                    for inner in item.wordings:
                        walk(inner, (*path, item.key))

        walk(self.root, ())
        return list(paths)

    def _chain(self, path: tuple[str, ...]) -> list[Slot]:
        """Every slot on the way to a unit, across all wordings of its containers."""
        found: list[Slot] = []
        level = [self.root]
        for key in path:
            slots = [slot for wording in level if (slot := wording.slot(key)) is not None]
            found.extend(slots)
            level = [wording for slot in slots for wording in slot.wordings]
        return found

    def newest(self, path: tuple[str, ...]) -> list[Wording]:
        """The wordings along a path, container by container, then the unit: one per key.

        At each level the wording printed first is taken — among those that
        lead on to the unit. A chapter replaced as a whole is printed in both
        wordings, and a section of the old one is not in the new one:
        Sairausvakuutuslaki's 9 luku 12 § ended with the old chapter on
        1 August 2022. Following the newest chapter regardless stopped one
        level short, and the chapter's number («9 luku») was then read as the
        section's.
        """

        def descend(wording: Wording, keys: tuple[str, ...]) -> list[Wording] | None:
            if not keys:
                return []
            slot = wording.slot(keys[0])
            for candidate in slot.wordings if slot is not None else ():
                rest = descend(candidate, keys[1:])
                if rest is not None:
                    return [candidate, *rest]
            return None

        chain = descend(self.root, path)
        if chain is None:
            raise KeyError(f"no wording of {'.'.join(path)} in this document")
        return chain

    def state(self, path: tuple[str, ...], on: date) -> State | str:
        """A unit's text on a date, ABSENT, or UNKNOWN."""
        wording = self.root
        for key in path:
            slot = wording.slot(key)
            if slot is None:
                return ABSENT
            chosen = self.pick(slot, on)
            if isinstance(chosen, str):
                return chosen
            wording = chosen
        return self.render(wording, on, unit=True)

    def timeline(self, path: tuple[str, ...]) -> list[Period]:
        """The states of a unit this document shows, each with its days.

        The text is taken at every date on which a wording on the unit's path
        or inside it starts, or lapses. A date whose text cannot be told — some
        slot was worded otherwise then, and the document does not print how —
        yields nothing, so a document never claims more history than it shows.
        Equal neighbouring texts are one period.
        """
        dates = {self.start}
        for slot in self._chain(path):
            _collect_dates(slot, dates, deep=slot.kind in UNIT_TAGS)
        last_day = self.end
        ordered = sorted(d for d in dates if d >= self.start and (last_day is None or d <= last_day))
        periods: list[Period] = []
        previous: State | str = ABSENT
        seen: set[tuple[str, ...]] = set()
        for index, day in enumerate(ordered):
            current = self.state(path, day)
            following = ordered[index + 1] if index + 1 < len(ordered) else None
            if following is None and last_day is not None:
                following = last_day + timedelta(days=1)
            same = isinstance(current, State) and isinstance(previous, State) and current.legal == previous.legal
            if same and periods:
                periods[-1] = Period(periods[-1].start, following, periods[-1].state, periods[-1].again)
            elif isinstance(current, State) and current.legal:
                periods.append(Period(day, following, current, current.legal in seen))
                seen.add(current.legal)
            previous = current
        return periods

    def commencement_lines(self, state: State, cap: int) -> list[str]:
        """The commencement clauses of the statutes a state's wording comes from."""
        lines: list[str] = []
        for statute in state.statutes:
            clause = self.meta.commencements.get(statute)
            if clause is None or not clause.paragraphs:
                continue
            kept: list[str] = []
            for paragraph in clause.paragraphs:
                if kept and len(" ".join([*kept, paragraph])) > cap:
                    kept.append("[…]")
                    break
                kept.append(paragraph)
            lines.append(f"{clause.label or statute_number(statute)}: {' '.join(kept)}")
        return lines


def vouched(periods: list[Period], *, since: date | None, until: date | None) -> list[Period]:
    """Keep the periods a document can vouch for: those of its own time.

    A consolidated version shows the law on the day it was made (``since``),
    what was then known to come, and, as «aiempi sanamuoto», some of what went
    before. Only the first two are safe. The past is not: once a temporary
    wording has lapsed Finlex prints the permanent one as if it had never been
    set aside (Tuloverolaki 93 § in a 2024 version shows the 2015 wording as
    the predecessor of the 2024 one, though a temporary 8 400 euro ceiling
    applied through 2023). The future is safe only until the next version
    ingested (``until``), which knows of amendments this one could not: a
    period starting later is left to it, and a period reaching past it is left
    open for it to close. Statute 619/2021 set the basic allowance at 3 540
    euros from 2023; statute 1123/2022 made it 3 870 before that day came.
    """
    kept: list[Period] = []
    for period in periods:
        if since is not None and period.end is not None and period.end <= since:
            continue
        if until is not None and period.start >= until:
            continue
        if until is not None and period.end is not None and period.end > until:
            period = Period(period.start, None, period.state, period.again)
        kept.append(period)
    return kept


def _collect_dates(slot: Slot, dates: set[date], *, deep: bool) -> None:
    """Add every day on which a wording of a slot (``deep``: or under it) starts or has lapsed."""
    for wording in slot.wordings:
        if wording.start is not None:
            dates.add(wording.start)
        if wording.end is not None:
            dates.add(wording.end + timedelta(days=1))
        if deep:
            for item in wording.items:
                if isinstance(item, Slot):
                    _collect_dates(item, dates, deep=True)


def _with_marker(marker: str, lines: list[str]) -> list[str]:
    """Put a provision's number («1)», «124 §») on the first line of its text."""
    if not marker:
        return lines
    if not lines:
        return [marker]
    return [f"{marker} {lines[0]}", *lines[1:]]
