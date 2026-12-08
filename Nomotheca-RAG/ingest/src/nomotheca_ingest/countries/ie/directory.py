"""The eISB Legislation Directory: what revoked or amended an Irish statutory instrument.

eISB publishes no consolidated S.I.s (see si.py), but its Legislation Directory
lists, per S.I., every later effect on it: «Revoked — S.I. No. 510 of 2018,
regs. 1(2), 30», «Reg. 15(2) substituted — S.I. No. 624 of 2017, reg. 2». One
page covers 50 S.I.s of a year (``/eli/isbc/si2011_651-700.html``), as a table
of four cells per row: the S.I. number, its title (in italics once the whole
S.I. is repealed), the effect (blank: the same effect as the row above) and
the instrument that made it, linked, with its provision.

A revocation or an amendment is not a status: it takes effect on a date, and a
text revoked in 2026 still answered for 2025. The page rarely says when («Revoked
on 31 January 2026» is the exception), so the parser emits typed relations
carrying what the page states — `core.status` resolves the date (the stated one,
else the effecting instrument's commencement) and closes a revoked S.I. only
when it has one. The page itself is as of its «Updated to …» date.

Source id ``isbc/si2011_651-700`` (`directory_id`); the page is archived like
any other snapshot and parses to relations only, never to an instrument.
"""

from __future__ import annotations

import html as html_lib
import re
from datetime import date

from nomotheca_ingest.core.ir import InstrumentRelationIR, ParsedDoc, SourceRef
from nomotheca_ingest.core.text import month_names
from nomotheca_ingest.countries.ie.si import unit_national_id

EISB_BASE = "https://www.irishstatutebook.ie"
DIRECTORY_PREFIX = "isbc/"
#: S.I.s per directory page.
PAGE_SIZE = 50
#: What `core.status` records as the relations' source.
SOURCE = "eISB Legislation Directory"

_SI_ID = re.compile(r"^(\d{4})/si/(\d{1,4})$")
_PAGE_ID = re.compile(r"^isbc/si(\d{4})_(\d+)-(\d+)$")
_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
_LINK = re.compile(r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>(.*)', re.DOTALL | re.IGNORECASE)
_HREF_SI = re.compile(r"/(\d{4})/en/si/(\d{1,4})\.html")
_HREF_ACT = re.compile(r"/(\d{4})/en/act/pub/(\d{1,4})/")
_TEXT_SI = re.compile(r"S\.I\.\s*No\.\s*(\d{1,4})\s+of\s+(\d{4})")
_TEXT_ACT = re.compile(r"^\s*(\d{1,3})/(\d{4})\b")
_UPDATED = re.compile(r"Updated to (\d{1,2} [A-Za-z]+ \d{4})")
_MONTHS = month_names(["en"])
_WHOLE = re.compile(
    r"^(?P<kind>Revoked|Repealed)(?P<saver> with savers?)?(?: on (?P<on>\d{1,2} [A-Za-z]+ \d{4}))?\.?$",
    re.IGNORECASE,
)
#: «Reg. 15(2) substituted», «Art. 90 amended», «Sch. 2 deleted», «Regs. 3 and 4 inserted».
_PROVISION = re.compile(
    r"^(?P<kind>Regs?|Arts?|Rules?|Paras?|Sch|Schs|Pt|Chp)[.,]?\s*(?P<which>.+?)\s+"
    r"(?P<verb>substituted|amended|inserted|deleted|revoked|repealed)\b",
    re.IGNORECASE,
)


def directory_id(si_id: str) -> str | None:
    """The directory page an S.I. is listed on: 2011/si/658 -> isbc/si2011_651-700."""
    match = _SI_ID.match(si_id)
    if not match:
        return None
    year, number = match.group(1), int(match.group(2))
    low = (number - 1) // PAGE_SIZE * PAGE_SIZE + 1
    return f"{DIRECTORY_PREFIX}si{year}_{low}-{low + PAGE_SIZE - 1}"


def is_directory(source_id: str) -> bool:
    return bool(_PAGE_ID.match(source_id))


def directory_url(source_id: str) -> str:
    return f"{EISB_BASE}/eli/{source_id}.html"


def _text(fragment: str) -> str:
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _date(text: str | None) -> date | None:
    if not text:
        return None
    day, month, year = text.split()
    number = _MONTHS.get(month.lower())
    return date(int(year), number, int(day)) if number else None


def _effecting(cell: str) -> tuple[str | None, str | None]:
    """(national id, provision) of the instrument a row's last cell links to."""
    match = _LINK.search(cell)
    if not match:
        return None, None
    href, label, rest = match.group(1), _text(match.group(2)), _text(match.group(3))
    national_id = None
    if found := _HREF_SI.search(href):
        national_id = f"{found.group(1)}/si/{int(found.group(2))}"
    elif found := _HREF_ACT.search(href):
        national_id = f"{found.group(1)}/act/{int(found.group(2))}"
    elif found := _TEXT_SI.search(label):
        national_id = f"{found.group(2)}/si/{int(found.group(1))}"
    elif found := _TEXT_ACT.match(label):
        national_id = f"{found.group(2)}/act/{int(found.group(1))}"
    provision = rest.lstrip(", ").strip() or None
    return national_id, provision


def parse_directory(payload: bytes, ref: SourceRef) -> ParsedDoc:
    """The relations one directory page states, for every S.I. it lists."""
    page_match = _PAGE_ID.match(ref.source_id)
    if page_match is None:
        raise ValueError(f"not a Legislation Directory page id: {ref.source_id!r}")
    year = page_match.group(1)
    page = payload.decode("utf-8", "replace")
    updated = _UPDATED.search(_text(page))
    updated_to = _date(updated.group(1)) if updated else None
    relations: list[InstrumentRelationIR] = []
    current: str | None = None
    last_effect = ""
    for row in _ROW.findall(page):
        cells = _CELL.findall(row)
        if len(cells) != 4:
            continue
        number = _text(cells[0])
        if number.isdigit():
            current, last_effect = f"{year}/si/{int(number)}", ""
        if current is None:
            continue
        effect = _text(cells[2]) or last_effect
        last_effect = effect
        if not effect or effect.lower().startswith("not affected"):
            continue
        by, by_provision = _effecting(cells[3])
        base = {
            "source": SOURCE,
            "page": ref.source_id,
            "effect": effect,
            "by_provision": by_provision,
            "updated_to": updated_to.isoformat() if updated_to else None,
        }
        if whole := _WHOLE.match(effect):
            on = _date(whole.group("on"))
            relations.append(
                InstrumentRelationIR(
                    relation_type="repeals",
                    from_ref=by or "",
                    to_ref=current,
                    metadata={**base, "on": on.isoformat() if on else None, "saver": bool(whole.group("saver"))},
                )
            )
        elif provision := _PROVISION.match(effect):
            verb = provision.group("verb").lower()
            if by is None:
                continue
            relations.append(
                InstrumentRelationIR(
                    relation_type="inserts" if verb == "inserted" else "amends",
                    from_ref=by,
                    to_ref=current,
                    metadata={
                        **base,
                        "provision": f"{provision.group('kind')}. {provision.group('which')}".replace("..", "."),
                        "verb": verb,
                    },
                    to_unit=unit_national_id(current, provision.group("kind"), provision.group("which")),
                )
            )
    return ParsedDoc(
        ref=ref,
        relations=relations,
        metadata={"directory_page": ref.source_id, "updated_to": updated_to.isoformat() if updated_to else None},
    )
