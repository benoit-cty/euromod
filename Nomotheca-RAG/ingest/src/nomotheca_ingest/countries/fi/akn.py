"""Reading Finlex Akoma Ntoso 3.0 payloads: namespaces, text, tables, dates, metadata.

Pure functions over ``xml.etree`` elements; nothing here knows what a version
or a unit is (see ``wordings.py`` and ``parser.py``).
"""

from __future__ import annotations

import gzip
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date

from nomotheca_ingest.core.text import pipe_rows

AKN = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"
FINLEX = "{http://data.finlex.fi/schema/finlex}"

#: Finnish month names as they stand in a commencement clause («1 päivänä
#: tammikuuta 2025»), without the partitive ending.
MONTHS = {
    "tammikuu": 1,
    "helmikuu": 2,
    "maaliskuu": 3,
    "huhtikuu": 4,
    "toukokuu": 5,
    "kesäkuu": 6,
    "heinäkuu": 7,
    "elokuu": 8,
    "syyskuu": 9,
    "lokakuu": 10,
    "marraskuu": 11,
    "joulukuu": 12,
}

#: «1.6.2026», the date form of Finlex's editorial notes and version labels.
NUMERIC_DATE = r"(\d{1,2})\.(\d{1,2})\.(\d{4})"
_NUMERIC_DATE_RE = re.compile(NUMERIC_DATE)
#: «tulee voimaan 1 päivänä tammikuuta 2025»: an act's own commencement clause.
_COMMENCEMENT_RE = re.compile(r"tul(?:ee|i|evat) voimaan (\d{1,2}) päivänä ([a-zäö]+?)ta (\d{4})")
#: «on voimassa 31 päivään joulukuuta 2025»: the end of a temporary act.
_EXPIRY_RE = re.compile(r"voimassa (\d{1,2}) päivään ([a-zäö]+?)ta (\d{4})")
_SPACE_RE = re.compile(r"\s+")


def decode(payload: bytes) -> bytes:
    """Return the payload's XML or JSON bytes, inflating a gzip body.

    The API gateway answers ``content-encoding: gzip`` whether or not the
    client asked for it. httpx inflates it; a client that does not (plain curl)
    hands over the compressed bytes, and so would a snapshot archived that way.
    """
    return gzip.decompress(payload) if payload[:2] == b"\x1f\x8b" else payload


def parse(payload: bytes) -> ET.Element:
    """Parse a payload into its ``<akomaNtoso>`` root."""
    return ET.fromstring(decode(payload))


def tag(element: ET.Element) -> str:
    """An element's name without its namespace."""
    name = element.tag
    return name.rsplit("}", 1)[-1] if isinstance(name, str) else ""


def squeeze(value: str) -> str:
    """Collapse every run of whitespace, no-break and thin spaces included.

    Finnish amounts are grouped with spaces («21 200», sometimes a no-break
    one): one plain space keeps a figure quotable character for character.
    """
    return _SPACE_RE.sub(" ", value.replace("­", "")).strip()


def inline_text(element: ET.Element | None) -> str:
    """An element's text with inline markup flattened; nested tables left out."""
    if element is None:
        return ""
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        if node.text:
            parts.append(node.text)
        for child in node:
            if tag(child) != "table":
                walk(child)
            if child.tail:
                parts.append(child.tail)

    walk(element)
    return squeeze("".join(parts))


def table_rows(table: ET.Element) -> list[str]:
    """Render a table one row per line, so a figure stays beside its row heading."""
    return pipe_rows(
        ([inline_text(cell) for cell in row if tag(cell) in {"td", "th"}] for row in table.iter(f"{AKN}tr")),
        edges=True,
    )


#: Elements that only group other blocks of text.
_WRAPPERS = frozenset({"content", "intro", "wrapUp", "blockContainer", "hcontainer", "formula", "preamble", "list"})


def lines_of(element: ET.Element) -> list[str]:
    """Flatten one block element into lines of text.

    One line per paragraph; a table, beside a paragraph or inside one, one
    line per row; an editors' ``<block name="noteAuthorial">`` marked as theirs.
    """
    name = tag(element)
    if name == "table":
        return table_rows(element)
    if name in _WRAPPERS:
        return [line for child in element for line in lines_of(child)]
    text = inline_text(element)
    if name == "block" and element.get("name") == "noteAuthorial":
        return [editorial(text)] if text else []
    lines = [text] if text else []
    for table in element.iter(f"{AKN}table"):
        lines.extend(table_rows(table))
    return lines


def editorial(text: str) -> str:
    """Mark a line as Finlex's editors', not the legislator's."""
    return f"[Finlex: {text}]"


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------


def iso_date(value: str | None) -> date | None:
    """Parse an ISO date attribute, None when absent or malformed."""
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def numeric_dates(text: str) -> list[date]:
    """Every «d.m.yyyy» date in a text, in order; impossible dates are skipped."""
    found: list[date] = []
    for day, month, year in _NUMERIC_DATE_RE.findall(text):
        try:
            found.append(date(int(year), int(month), int(day)))
        except ValueError:
            continue
    return found


def _worded_date(match: re.Match[str] | None) -> date | None:
    if match is None:
        return None
    month = MONTHS.get(match.group(2))
    try:
        return date(int(match.group(3)), month, int(match.group(1))) if month else None
    except ValueError:
        return None


def commencement_date(text: str) -> date | None:
    """The first «tulee voimaan N päivänä …kuuta YYYY» date of a commencement clause."""
    return _worded_date(_COMMENCEMENT_RE.search(text))


def expiry_date(text: str) -> date | None:
    """The last day in force a commencement clause states («voimassa 31 päivään …»)."""
    return _worded_date(_EXPIRY_RE.search(text))


# ---------------------------------------------------------------------------
# Statute ids
# ---------------------------------------------------------------------------

_HREF_RE = re.compile(r"/(\d{4})/(\d+)(?:/|$)")
_LABEL_RE = re.compile(NUMERIC_DATE + r"/(\d+)")


def statute_key(year: int | str, number: int | str) -> str:
    """«702/2024» as Finlex writes it in an eId suffix and a version id: ``20240702``."""
    return f"{int(year):04d}{int(number):04d}"


def statute_number(key: str) -> str:
    """``20240702`` as a Finn cites it: «702/2024»."""
    return f"{int(key[4:])}/{key[:4]}"


def key_from_href(href: str | None) -> str | None:
    """``/akn/fi/act/statute/2024/702`` -> ``20240702``."""
    match = _HREF_RE.search(href or "")
    return statute_key(match.group(1), match.group(2)) if match else None


def label_issue_date(label: str | None) -> date | None:
    """The date of issue in a version label: «5.12.2024/702» -> 5 December 2024."""
    match = _LABEL_RE.search(label or "")
    if match is None:
        return None
    try:
        return date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Document metadata
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Commencement:
    """One amending statute's own entry-into-force and application clause."""

    #: «5.12.2024/702»: date of issue and number, as the block's heading prints it.
    label: str
    paragraphs: tuple[str, ...]

    @property
    def text(self) -> str:
        return " ".join(self.paragraphs)


@dataclass(slots=True)
class ActMeta:
    """What a Finlex document says about itself, outside its provisions."""

    year: int
    number: str
    #: ``statute-consolidated`` (informational, kept up to date) or ``statute`` (as enacted).
    collection: str
    title: str
    #: The version id of a consolidated text, ``""`` for a text never amended.
    version: str
    lang: str
    #: ``act``, ``decree``, ``decision``… and the Finnish word Finlex shows for it.
    type_code: str
    type_label: str
    eli: str | None = None
    #: The day this text was made: the date of issue of the statute a
    #: consolidated version is named after, of the act itself otherwise.
    as_of: date | None = None
    issued: date | None = None
    published: date | None = None
    in_force_from: date | None = None
    #: Last day in force of a temporary act.
    in_force_until: date | None = None
    #: The statute that repealed the act («1122/2022») and the day that one took effect.
    repealed_by: str | None = None
    repealed_from: date | None = None
    is_in_force: bool | None = None
    authoritative: bool | None = None
    branch: str | None = None
    preamble: str = ""
    #: Amending statute -> (entry into force, last day in force), as Finlex's table has it.
    amendments: dict[str, tuple[date | None, date | None]] = field(default_factory=dict)
    #: Amending statute -> its commencement clause, printed at the end of a consolidated text.
    commencements: dict[str, Commencement] = field(default_factory=dict)

    @property
    def national_id(self) -> str:
        """``1992/1535``: year first, as in every Finlex URL, ELI and AKN path."""
        return f"{self.year}/{self.number}"

    @property
    def statute_number(self) -> str:
        """``1535/1992``: number first, as a Finn cites it."""
        return f"{self.number}/{self.year}"

    @property
    def consolidated(self) -> bool:
        return self.collection == "statute-consolidated"


_EXPRESSION_RE = re.compile(r"/akn/fi/act/([a-z-]+)/(\d{4})/([^/]+)/([a-z]{3})@([0-9A-Za-z]*)")


def provisions(root: ET.Element) -> ET.Element | None:
    """The wrapper holding an act's provisions (``statuteProvisionsWrapper``)."""
    body = root.find(f"./{AKN}act/{AKN}body")
    if body is None:
        return None
    for child in body:
        if tag(child) == "hcontainer" and child.get("name") in {"statuteProvisionsWrapper", "statuteTextWrapper"}:
            return child
    return body


def content_absent(root: ET.Element) -> bool:
    """True for a consolidated record that is metadata only.

    ``<body><hcontainer name="contentAbsent"/></body>``: Finlex lists the
    statute among its consolidated texts, with its dates, but keeps the text
    in the as-enacted collection only (the 2021 decrees on the 2022 health
    insurance and pension contribution rates).
    """
    body = root.find(f"./{AKN}act/{AKN}body")
    return body is not None and any(child.get("name") == "contentAbsent" for child in body)


def read_meta(root: ET.Element) -> ActMeta:
    """Read identification, type, validity and the amendment tables of a document."""
    identification = root.find(f".//{AKN}identification")
    if identification is None:
        raise ValueError("Finlex payload has no <identification> block")
    expression = identification.find(f"{AKN}FRBRExpression")
    work = identification.find(f"{AKN}FRBRWork")
    uri = _value(expression, "FRBRuri") or _value(work, "FRBRuri") or ""
    match = _EXPRESSION_RE.search(uri)
    if match is None:
        raise ValueError(f"Finlex payload names no act expression: {uri!r}")
    collection, year, number, lang, version = match.groups()

    proprietary = root.find(f".//{AKN}proprietary")
    type_code, type_label = _statute_type(root, proprietary)
    own = proprietary.find(f"{FINLEX}inForce") if proprietary is not None else None
    preamble = root.find(f"./{AKN}act/{AKN}preamble")
    meta = ActMeta(
        year=int(year),
        number=number,
        collection=collection,
        title=inline_text(root.find(f".//{AKN}preface//{AKN}docTitle")) or f"{number}/{year}",
        version=version,
        lang=lang,
        type_code=type_code,
        type_label=type_label,
        eli=_alias(work),
        as_of=_alias_date(expression) or _frbr_date(work, "dateIssued"),
        issued=_frbr_date(work, "dateIssued"),
        published=_frbr_date(work, "datePublished"),
        in_force_from=_date_of(own, "dateEntryIntoForce"),
        in_force_until=_date_of(own, "dateInForceEnd"),
        is_in_force=_flag(proprietary.find(f"{FINLEX}isInForce") if proprietary is not None else None),
        authoritative=_flag(work.find(f"{AKN}FRBRauthoritative") if work is not None else None),
        branch=_branch(root, proprietary),
        preamble=" ".join(lines_of(preamble)) if preamble is not None else "",
    )
    if proprietary is not None:
        repeal = proprietary.find(f"{FINLEX}repealedBy/{FINLEX}statuteReference")
        if repeal is not None:
            key = key_from_href(_href(repeal.find(f"{FINLEX}ref")))
            meta.repealed_by = statute_number(key) if key else inline_text(repeal.find(f"{FINLEX}ref")) or None
            meta.repealed_from = _date_of(repeal.find(f"{FINLEX}inForce"), "dateEntryIntoForce")
        for reference in proprietary.findall(f"{FINLEX}amendedBy/{FINLEX}statuteReference"):
            key = key_from_href(_href(reference.find(f"{FINLEX}ref")))
            if key:
                meta.amendments[key] = (
                    _date_of(reference.find(f"{FINLEX}inForce"), "dateEntryIntoForce"),
                    _date_of(reference.find(f"{FINLEX}inForce"), "dateInForceEnd"),
                )
    meta.commencements = _commencements(root)
    # The statute a version is named after is in its URI; its date of issue
    # heads its commencement clause. The expression's own ELI alias carries the
    # same date (``…/ajantasa/2024-12-05/fin``) but can lag a version behind
    # (Sairausvakuutuslaki fin@20260985 was served with the alias and
    # FRBRversionNumber of 703/2026), so it is only the fallback.
    named_after = meta.commencements.get(version)
    meta.as_of = (label_issue_date(named_after.label) if named_after else None) or meta.as_of
    return meta


def _commencements(root: ET.Element) -> dict[str, Commencement]:
    """The amending statutes' commencement clauses a consolidated text ends with.

    One ``<hcontainer name="entryIntoForce" eId="entryIntoForce_20240702">`` per
    statute: its heading is the statute's date of issue and number, its
    paragraphs the clause itself («Tämä laki tulee voimaan … Lakia sovelletaan
    ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa.»).
    """
    found: dict[str, Commencement] = {}
    for block in root.iter(f"{AKN}hcontainer"):
        if block.get("name") != "entryIntoForce":
            continue
        match = re.fullmatch(r"entryIntoForce_(\d{8})", block.get("eId") or "")
        if match is None:
            continue
        label = inline_text(block.find(f"{AKN}heading")).rstrip(":").strip()
        paragraphs = tuple(line for child in block if tag(child) == "content" for line in lines_of(child))
        if match.group(1) in found:
            previous = found[match.group(1)]
            paragraphs = previous.paragraphs + paragraphs
            label = previous.label or label
        found[match.group(1)] = Commencement(label=label, paragraphs=paragraphs)
    return found


def own_commencement(root: ET.Element) -> str:
    """An act's own commencement clause, when it is printed after the sections.

    ``<hcontainer name="entryIntoForce">`` directly under the body: every act
    as enacted that does not number its commencement as a section, and a
    consolidated text that was never amended. (The clauses of *amending*
    statutes sit one level down, see ``_commencements``.)
    """
    body = root.find(f"./{AKN}act/{AKN}body")
    if body is None:
        return ""
    lines: list[str] = []
    for child in body:
        if tag(child) == "hcontainer" and child.get("name") == "entryIntoForce":
            lines.extend(line for part in child if tag(part) == "content" for line in lines_of(part))
    return " ".join(lines)


def _statute_type(root: ET.Element, proprietary: ET.Element | None) -> tuple[str, str]:
    """``("decree", "Asetus")`` from ``<finlex:typeStatute refersTo="#decree">``."""
    node = proprietary.find(f"{FINLEX}typeStatute") if proprietary is not None else None
    ref = (node.get("refersTo") or "").lstrip("#") if node is not None else ""
    for concept in root.iter(f"{AKN}TLCConcept"):
        if ref and concept.get("eId") == ref:
            code = (concept.get("href") or "").rsplit("type-statute.", 1)[-1]
            return code or ref, concept.get("showAs") or ""
    return ref, ""


def _branch(root: ET.Element, proprietary: ET.Element | None) -> str | None:
    node = proprietary.find(f"{FINLEX}administrativeBranch") if proprietary is not None else None
    ref = (node.get("refersTo") or "").lstrip("#") if node is not None else ""
    for organization in root.iter(f"{AKN}TLCOrganization"):
        if ref and organization.get("eId") == ref:
            return organization.get("showAs")
    return None


def _value(parent: ET.Element | None, name: str) -> str | None:
    node = parent.find(f"{AKN}{name}") if parent is not None else None
    return node.get("value") if node is not None else None


def _alias(work: ET.Element | None) -> str | None:
    if work is None:
        return None
    for alias in work.findall(f"{AKN}FRBRalias"):
        if alias.get("name") == "eli":
            return alias.get("value")
    return None


def _alias_date(expression: ET.Element | None) -> date | None:
    """The date inside an expression's ELI alias (``…/ajantasa/2024-12-05/fin``)."""
    match = re.search(r"/(\d{4}-\d{2}-\d{2})/", _alias(expression) or "")
    return iso_date(match.group(1)) if match else None


def _frbr_date(parent: ET.Element | None, name: str) -> date | None:
    if parent is None:
        return None
    for node in parent.findall(f"{AKN}FRBRdate"):
        if node.get("name") == name:
            return iso_date(node.get("date"))
    return None


def _date_of(parent: ET.Element | None, name: str) -> date | None:
    node = parent.find(f"{FINLEX}{name}") if parent is not None else None
    return iso_date(node.get("date")) if node is not None else None


def _flag(node: ET.Element | None) -> bool | None:
    return None if node is None else node.get("value") == "true"


def _href(node: ET.Element | None) -> str | None:
    return node.get("href") if node is not None else None
