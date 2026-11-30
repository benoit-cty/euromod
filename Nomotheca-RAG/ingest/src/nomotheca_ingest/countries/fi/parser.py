"""Parser for Finlex open-data payloads into legislation IR.

Three payload shapes, told apart by the source id and the document itself
(see ``fetcher.py``):

- an act's newest consolidated text, fetched for the bare id ``1992/1535``.
  When the act has dated versions it is read for one thing only, the table of
  its amending statutes with their entry into force, and hands that to
- the version list (``1992/1535/versions``), which picks the versions current
  at the EUROMOD policy dates (``versions.select_versions``);
- one text: a consolidated version (``1992/1535/fin@20240702``), a
  consolidated text that was never amended (the yearly acts: «Laki vuoden 2025
  tuloveroasteikosta» is ``2024/701`` and has no version at all), or an act as
  enacted, which is what the bare id fetches when Finlex has no consolidated
  text (an amending statute) and what ``2021/1016/alkup`` names when the
  consolidated record holds dates but no text.

One unit per section (§, pykälä). A consolidated version prints several
wordings of an amended section side by side; ``wordings.Provisions`` turns
that into the section's text on each day something changed, and each such
state is one version with the validity of the law, not of the document.
Versions are loaded oldest document first and carry a hash of their legal
text as ``source_version_id``, so a section that is the same in two sampled
versions is one row, dated by the document nearest the change.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from typing import Any

from nomotheca_ingest.core.ir import (
    InstrumentIR,
    ParsedDoc,
    Snapshot,
    SourceRef,
    TextIR,
    UnitIR,
    VersionIR,
    VersionStatus,
)
from nomotheca_ingest.core.text import UniqueCitations, path_token, sha256_hex
from nomotheca_ingest.countries.fi import akn
from nomotheca_ingest.countries.fi.fetcher import AS_ENACTED_SUFFIX, VERSION_LIST_SUFFIX
from nomotheca_ingest.countries.fi.versions import select_versions
from nomotheca_ingest.countries.fi.wordings import Period, Provisions, Wording, vouched

# Short citation labels for the acts EUROMOD FI cites most, keyed by the id in
# Finlex URLs (year/number). Only labels that are certain: the abbreviations
# Finnish tax and social-security writing uses (the Country Report lists YEL
# and MYEL itself), and acts whose title is already one word. Every other act
# is cited by its title and number («Laki toimeentulotuesta (1412/1997) 7 §»):
# longer, but nobody has to guess which act a nickname means.
KNOWN_ACTS: dict[str, str] = {
    "1992/1535": "TVL",
    "2004/1224": "SVL",
    "2002/1290": "TTL",
    "2007/568": "KEL",
    "2006/395": "TyEL",
    "2006/1272": "YEL",
    "2006/1280": "MYEL",
    "1992/796": "Lapsilisälaki",
    "1994/65": "Opintotukilaki",
    "1993/477": "Äitiysavustuslaki",
}

#: Heading of the commencement clauses appended to a consolidated section, as
#: finlex.fi titles them.
COMMENCEMENT_HEADING = "Muutossäädösten voimaantulo ja soveltaminen:"
#: A commencement clause is quoted whole up to about this many characters; a
#: statute's long transitional rules for other sections are cut, and marked.
COMMENCEMENT_CAP = 900
#: A title longer than this makes an unreadable citation; the number stands in.
MAX_TITLE_IN_CITATION = 140

_LANGS = {"fin": "fi", "swe": "sv"}
#: Unit metadata keys for the containers above a section, in Finnish.
_CONTAINER_NAMES = {"part": "osa", "chapter": "luku"}
_SECTION_SIGN_RE = re.compile(r"\s*§")
#: The numbers that show where an act's numbering starts again.
_FIRST_SECTION = "1 §"
_FIRST_CHAPTER = "1 luku"
_VERSION_URI_RE = re.compile(r"/akn/fi/act/statute-consolidated/(\d{4})/([^/]+)/fin@(\w*)")
#: «Tämä laki tulee voimaan …»: the act's own commencement, not one it quotes.
_OWN_CLAUSE_RE = re.compile(
    r"Tämä (?:laki|asetus|päätös|ilmoitus|työjärjestys)[^.]*?(?:tulee|tuli) voimaan[^.]*\."
)


def parse_finlex(payload: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
    """Parse archived Finlex bytes into a parsed document IR."""
    if snapshot.http_status not in (None, 200) or not payload:
        # The 404 that sent the fetcher to the act as enacted is archived too,
        # under the same reference. A live run never parses it (the fetcher
        # returns the answer that worked); `reparse` replays every snapshot.
        return ParsedDoc(ref=ref, metadata={"skipped_http_status": snapshot.http_status})
    if ref.source_id.endswith(VERSION_LIST_SUFFIX):
        return _parse_version_list(payload, ref)
    root = akn.parse(payload)
    meta = akn.read_meta(root)
    if akn.content_absent(root):
        return _parse_empty_record(meta, ref)
    if "@" not in ref.source_id and meta.consolidated and meta.version:
        return _parse_plan(meta, ref)
    _restate_validity(meta, ref)
    return _parse_act(root, meta, ref, snapshot)


# ---------------------------------------------------------------------------
# A consolidated record with no text: dates only
# ---------------------------------------------------------------------------

#: The validity Finlex states on a consolidated record, handed to the text as enacted.
_VALIDITY_FIELDS = ("in_force_from", "in_force_until", "repealed_from")


def _parse_empty_record(meta: akn.ActMeta, ref: SourceRef) -> ParsedDoc:
    """Send the run to the act as enacted, with the dates this record states.

    The consolidated collection lists some statutes with metadata only
    (``contentAbsent``). Their text is in the as-enacted collection, which in
    turn says nothing of when the act was in force or repealed: the two halves
    are put together here.
    """
    if ref.source_id.endswith(AS_ENACTED_SUFFIX):
        raise ValueError(f"Finlex holds no text for {meta.national_id}, consolidated or as enacted")
    validity = {name: day.isoformat() for name in _VALIDITY_FIELDS if (day := getattr(meta, name)) is not None}
    if meta.repealed_by:
        validity["repealed_by"] = meta.repealed_by
    child = {
        "source_id": f"{meta.national_id}{AS_ENACTED_SUFFIX}",
        "source_type": "instrument",
        "title": f"{meta.title} (alkuperäinen säädös)",
        "metadata": validity,
    }
    return ParsedDoc(ref=ref, metadata={"child_refs": [child], "title": meta.title, "content_absent": True})


def _restate_validity(meta: akn.ActMeta, ref: SourceRef) -> None:
    """Give an act as enacted the validity its consolidated record stated."""
    for name in _VALIDITY_FIELDS:
        stated = akn.iso_date(ref.metadata.get(name))
        if stated is not None and getattr(meta, name) is None:
            setattr(meta, name, stated)
    meta.repealed_by = meta.repealed_by or ref.metadata.get("repealed_by")


# ---------------------------------------------------------------------------
# The newest text of an act with dated versions: the amendment table only
# ---------------------------------------------------------------------------


def _parse_plan(meta: akn.ActMeta, ref: SourceRef) -> ParsedDoc:
    """Hand the amending statutes' dates on to the version list.

    Nothing is loaded from this document here: it is fetched again as the
    newest version, last, so that every section is first dated by the oldest
    document that prints it.
    """
    in_force = {key: day.isoformat() for key, (day, _) in meta.amendments.items() if day is not None}
    issued = {
        key: day.isoformat()
        for key, clause in meta.commencements.items()
        if (day := akn.label_issue_date(clause.label)) is not None
    }
    child = {
        "source_id": f"{meta.national_id}{VERSION_LIST_SUFFIX}",
        "source_type": "version_index",
        "title": f"ajantasaversiot ({meta.title})",
        "metadata": {
            "in_force": in_force,
            "issued": issued,
            "own_start": meta.in_force_from.isoformat() if meta.in_force_from else None,
        },
    }
    return ParsedDoc(
        ref=ref,
        metadata={
            "child_refs": [child],
            "title": meta.title,
            "newest_version": meta.version,
            "amending_statutes": len(meta.amendments),
        },
    )


# ---------------------------------------------------------------------------
# The version list
# ---------------------------------------------------------------------------


def listed_versions(payload: bytes, national_id: str) -> list[str]:
    """The Finnish version ids of one act in a version-list payload.

    The payload is the API's JSON array of ``{"akn_uri", "status"}`` rows, or
    the fetcher's merge of every page of it (``{"versions": [...]}``).
    """
    data = json.loads(akn.decode(payload).decode("utf-8"))
    rows = data.get("versions", []) if isinstance(data, dict) else data
    found: list[str] = []
    for row in rows:
        match = _VERSION_URI_RE.search(row.get("akn_uri", "") if isinstance(row, dict) else str(row))
        if match and f"{match.group(1)}/{match.group(2)}" == national_id and match.group(3) not in found:
            found.append(match.group(3))
    return found


def _parse_version_list(payload: bytes, ref: SourceRef) -> ParsedDoc:
    """Expose the versions an act needs for the EUROMOD policy dates, oldest first.

    Each version is told the day the next one was made (``until``): from then
    on that one is the witness (``wordings.vouched``).
    """
    national_id = ref.source_id.removesuffix(VERSION_LIST_SUFFIX)
    versions = listed_versions(payload, national_id)
    in_force = {key: date.fromisoformat(day) for key, day in (ref.metadata.get("in_force") or {}).items()}
    issued = ref.metadata.get("issued") or {}
    own_start = akn.iso_date(ref.metadata.get("own_start"))
    selected = select_versions(versions, in_force, own_start=own_start)
    child_refs = []
    for version, following in zip(selected, [*selected[1:], None]):
        until = issued.get(following) or (in_force[following].isoformat() if following in in_force else None)
        child_refs.append(
            {
                "source_id": f"{national_id}/fin@{version}",
                "source_type": "consolidation",
                "title": f"ajantasaversio {akn.statute_number(version)}" if version else "alkuperäinen ajantasaversio",
                "metadata": {"until": until} if until else {},
            }
        )
    return ParsedDoc(ref=ref, metadata={"child_refs": child_refs, "versions_available": len(versions)})


# ---------------------------------------------------------------------------
# One text
# ---------------------------------------------------------------------------


def _parse_act(root: ET.Element, meta: akn.ActMeta, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
    """Split one text into per-section units, each with the versions it vouches for."""
    wrapper = akn.provisions(root)
    if wrapper is None:
        raise ValueError(f"Finlex document {ref.source_id!r} has no <body>")
    clause = akn.own_commencement(root)
    start, end = _validity(meta, wrapper, clause)
    lang = _LANGS.get(meta.lang, meta.lang)
    metadata = _instrument_metadata(meta)

    units: list[UnitIR] = []
    if end is not None and end < start:
        # Repealed before its first day: «Laki vuoden 2023 tuloveroasteikosta»
        # exists twice, and 620/2021 gave way to 1122/2022 on the day both
        # were to start. The instrument is recorded, with no text to cite.
        metadata["never_in_force"] = True
    else:
        provisions = Provisions(wrapper, meta, start=start, end=end)
        short = _short_citation(meta)
        until = akn.iso_date(ref.metadata.get("until"))
        # A text with no versions carries its own commencement clause with each section.
        note = f"Voimaantulo: {clause}" if clause and not meta.version else ""
        units = _section_units(provisions, meta, short, lang, snapshot, note, until)
        if not units:
            units = _whole_text_unit(wrapper, meta, short, lang, snapshot, start, end)
        if clause:
            units.append(_commencement_unit(clause, meta, short, lang, snapshot, start, end, len(units) + 1))

    instrument = InstrumentIR(
        jurisdiction=ref.jurisdiction,
        source_code=ref.source_code,
        instrument_type=instrument_type(meta),
        national_id=meta.national_id,
        eli=meta.eli,
        title={lang: meta.title},
        adoption_date=meta.issued,
        publication_date=meta.published,
        units=units,
        metadata=metadata,
    )
    return ParsedDoc(
        ref=ref,
        instruments=[instrument],
        metadata={"sections": len(units), "collection": meta.collection, "version": meta.version},
    )


def instrument_type(meta: akn.ActMeta) -> str:
    """Finlex's statute type in the country's own words, ASCII.

    ``typeStatute`` only says decree; who issued it is in the title, and that
    is what tells a Government decree from a ministerial one.
    """
    title = meta.title.casefold()
    if meta.type_code == "act":
        return "laki"
    if meta.type_code == "decree":
        if title.startswith("valtioneuvoston asetus"):
            return "valtioneuvoston_asetus"
        if title.startswith("tasavallan presidentin asetus"):
            return "tasavallan_presidentin_asetus"
        if "ministeriön asetus" in title:
            return "ministerion_asetus"
        return "asetus"
    if meta.type_code == "decision":
        return "valtioneuvoston_paatos" if title.startswith("valtioneuvoston päätös") else "paatos"
    return path_token(meta.type_label or meta.type_code or "saados", fold=True)


def _instrument_metadata(meta: akn.ActMeta) -> dict[str, Any]:
    data: dict[str, Any] = {
        "saadosnumero": meta.statute_number,
        "collection": meta.collection,
        "version": meta.version,
        "type_statute": meta.type_code,
        "finlex_url": _portal_url(meta),
        "authoritative": meta.authoritative,
        "is_in_force": meta.is_in_force,
        "administrative_branch": meta.branch,
        "preamble": meta.preamble or None,
        "in_force_from": meta.in_force_from.isoformat() if meta.in_force_from else None,
        "in_force_until": meta.in_force_until.isoformat() if meta.in_force_until else None,
        "repealed_by": meta.repealed_by,
        "repealed_from": meta.repealed_from.isoformat() if meta.repealed_from else None,
    }
    return {key: value for key, value in data.items() if value is not None}


def _portal_url(meta: akn.ActMeta) -> str:
    """The act's page on finlex.fi: consolidated text, or the statute book."""
    book = "" if meta.consolidated else "saadoskokoelma/"
    return f"https://www.finlex.fi/fi/lainsaadanto/{book}{meta.year}/{meta.number}"


def _short_citation(meta: akn.ActMeta) -> str:
    """How the act is cited: its abbreviation, else title and number, else kind and number."""
    known = KNOWN_ACTS.get(meta.national_id)
    if known:
        return known
    if len(meta.title) <= MAX_TITLE_IN_CITATION:
        return f"{meta.title} ({meta.statute_number})"
    return f"{meta.type_label or 'Säädös'} {meta.statute_number}"


def _validity(meta: akn.ActMeta, wrapper: ET.Element, clause: str) -> tuple[date, date | None]:
    """First and last day in force of the act itself.

    A consolidated text states its entry into force in its metadata, and its
    end either there (a temporary act) or as the statute that repealed it. An
    act as enacted only in its own words: the sentence «Tämä laki tulee
    voimaan 1 päivänä tammikuuta 2025 [ja on voimassa 31 päivään joulukuuta
    2025].» of the commencement clause printed after its sections, or of a
    section saying so; failing that, the day it was published. Only that
    sentence is read: the clause of an amending statute goes on to date single
    provisions («Lain 64 a § … on voimassa 31 päivään joulukuuta 2029»), which
    is not the act's own end.

    The last day may precede the first: an act repealed before it took effect.
    """
    start, end = meta.in_force_from, meta.in_force_until
    if start is None:
        own = _OWN_CLAUSE_RE.search(clause) or _OWN_CLAUSE_RE.search(akn.inline_text(wrapper))
        sentence = own.group(0) if own else ""
        start = akn.commencement_date(sentence)
        end = end or akn.expiry_date(sentence)
    start = start or meta.published or meta.issued
    if start is None:
        raise ValueError(f"Finlex document {meta.national_id} states no entry into force and no date of issue")
    if meta.repealed_from is not None:
        repealed_end = meta.repealed_from - timedelta(days=1)
        end = repealed_end if end is None else min(end, repealed_end)
    return start, end


def _section_units(
    provisions: Provisions,
    meta: akn.ActMeta,
    short: str,
    lang: str,
    snapshot: Snapshot,
    note: str,
    until: date | None,
) -> list[UnitIR]:
    """One unit per section, with one version per state the document vouches for."""
    paths = provisions.unit_paths()
    numbers = {path: _number(provisions.newest(path)[-1]) for path in paths}
    depth = _qualifier_depth(provisions, paths, numbers)
    citations = UniqueCitations()
    units: list[UnitIR] = []
    for ordinal, path in enumerate(paths, start=1):
        periods = vouched(provisions.timeline(path), since=meta.as_of if meta.version else None, until=until)
        if not periods:
            continue
        containers = provisions.newest(path)[:-1]
        qualifier = " ".join(_number(wording) for wording in _innermost(containers, depth))
        citation = citations.claim(" ".join(part for part in (short, qualifier, numbers[path]) if part))
        ltree = ".".join(path_token(key) for key in path)
        national_id = f"{meta.national_id}/{ltree}"
        metadata = {
            _CONTAINER_NAMES.get(akn.tag(wording.element), akn.tag(wording.element)): _heading(wording)
            for wording in containers
            if wording.element is not None and _heading(wording)
        }
        units.append(
            UnitIR(
                unit_type="pykala",
                path=ltree,
                citation=citation,
                ordinal=ordinal,
                national_id=national_id,
                metadata=metadata,
                versions=_versions(periods, provisions, meta, national_id, citation, lang, snapshot, note),
            )
        )
    return units


def _versions(
    periods: list[Period],
    provisions: Provisions,
    meta: akn.ActMeta,
    national_id: str,
    citation: str,
    lang: str,
    snapshot: Snapshot,
    note: str,
) -> list[VersionIR]:
    """Turn a unit's periods into versions, each identified by its legal text."""
    versions: list[VersionIR] = []
    for period in periods:
        state = period.state
        lines = list(state.lines)
        clauses = provisions.commencement_lines(state, COMMENCEMENT_CAP)
        if clauses:
            lines.extend([COMMENCEMENT_HEADING, *clauses])
        if note:
            lines.append(note)
        amendment: dict[str, Any] = {"statutes": [akn.statute_number(key) for key in state.statutes]}
        if state.note:
            amendment["finlex_note"] = state.note
        versions.append(
            VersionIR(
                valid_from=period.start,
                valid_to=period.end,
                status=VersionStatus.REPEALED if state.repealed else VersionStatus.IN_FORCE,
                source_version_id=f"{national_id}:{period.identity}",
                citation_label=citation,
                fetch_snapshot_id=snapshot.id,
                amendment_note=amendment | _origin(meta),
                texts=[TextIR(lang=lang, content="\n".join(lines))],
            )
        )
    return versions


def _origin(meta: akn.ActMeta) -> dict[str, Any]:
    """Which Finlex text a version was read from: a consolidated version, or the act as enacted."""
    return {"finlex_version": meta.version} if meta.consolidated else {"as_enacted": True}


def _qualifier_depth(provisions: Provisions, paths: list[tuple[str, ...]], numbers: dict) -> int:
    """How many container numbers a section number needs to name it in this act.

    Tuloverolaki numbers its sections straight through («TVL 124 §»).
    Sairausvakuutuslaki starts again at 1 § in every chapter, so a section is
    cited with its chapter («SVL 11 luku 1 §»); one form for the whole act.

    The form is read off the act's numbering, not off whether numbers happen
    to collide in one document: sections restart per chapter when more than
    one chapter has a «1 §», and chapters restart per part when more than one
    part has a «1 luku». Deciding by collisions made the form a property of
    the version — one mis-numbered or twice-printed section turned every
    citation of that version into «SVL III OSA 12 luku 9 a §» while the other
    versions of the same sections said «SVL 12 luku 9 a §». A real duplicate
    is left to `UniqueCitations`, which marks that one unit alone.
    """
    restarting = {path[:-1] for path in paths if len(path) > 1 and numbers[path] == _FIRST_SECTION}
    if len(restarting) < 2:
        return 0
    first_chapters = {
        chapter[:-1]
        for chapter in {path[:-1] for path in paths if len(path) > 2}
        if _number(provisions.newest(chapter)[-1]) == _FIRST_CHAPTER
    }
    return 2 if len(first_chapters) > 1 else 1


def _innermost(containers: list[Wording], depth: int) -> list[Wording]:
    """The ``depth`` containers nearest a section: its chapter, then its part."""
    return containers[len(containers) - depth :] if depth else []


def _number(wording: Wording) -> str:
    """A provision's own number: «124 §», «11 luku», «VI OSA».

    One space before the sign, whatever the source has: Työttömyysturvalaki
    13 luku 1 § is «1§» in a 2021 version and «1 §» since, and a citation is a key.
    """
    if wording.element is None:
        return ""
    return _SECTION_SIGN_RE.sub(" §", akn.inline_text(wording.element.find(f"{akn.AKN}num")))


def _heading(wording: Wording) -> str:
    """A chapter's or part's number and heading: «1 luku Valtionvero ja yhteisön tulovero»."""
    element = wording.element
    if element is None:
        return ""
    heading = akn.inline_text(element.find(f"{akn.AKN}heading"))
    return " ".join(part for part in (_number(wording), heading) if part)


def _whole_text_unit(
    wrapper: ET.Element,
    meta: akn.ActMeta,
    short: str,
    lang: str,
    snapshot: Snapshot,
    start: date,
    end: date | None,
) -> list[UnitIR]:
    """A text with no sections (a short decision, a notice) is one unit."""
    lines = akn.lines_of(wrapper)
    if not lines:
        return []
    return [_plain_unit("teksti", "teksti", short, "\n".join(lines), meta, lang, snapshot, start, end, 1)]


def _commencement_unit(
    clause: str,
    meta: akn.ActMeta,
    short: str,
    lang: str,
    snapshot: Snapshot,
    start: date,
    end: date | None,
    ordinal: int,
) -> UnitIR:
    """A commencement clause printed after the sections is a unit of its own."""
    citation = f"{short} voimaantulosäännös"
    return _plain_unit("voimaantulosaannos", "voimaantulo", citation, clause, meta, lang, snapshot, start, end, ordinal)


def _plain_unit(
    unit_type: str,
    path: str,
    citation: str,
    content: str,
    meta: akn.ActMeta,
    lang: str,
    snapshot: Snapshot,
    start: date,
    end: date | None,
    ordinal: int,
) -> UnitIR:
    """A unit that is not a section: one version, as long as the act itself."""
    national_id = f"{meta.national_id}/{path}"
    return UnitIR(
        unit_type=unit_type,
        path=path,
        citation=citation,
        ordinal=ordinal,
        national_id=national_id,
        versions=[
            VersionIR(
                valid_from=start,
                valid_to=end + timedelta(days=1) if end else None,
                source_version_id=f"{national_id}:{sha256_hex(content)[:20]}",
                citation_label=citation,
                fetch_snapshot_id=snapshot.id,
                amendment_note=_origin(meta),
                texts=[TextIR(lang=lang, content=content)],
            )
        ],
    )
