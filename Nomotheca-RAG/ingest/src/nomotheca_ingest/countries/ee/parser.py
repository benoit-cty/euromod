"""Parser for Riigi Teataja payloads into legislation IR.

Three payload shapes, distinguished by the source id (see ``fetcher.py``):

- one published text reached by its bare ``globaalID``: read only for the act
  it belongs to (its group of consolidated texts), or, when it has no group
  (an amending act), parsed as it was published;
- an act's version list, a page of the documented search;
- one dated consolidated version, whose paragraphs (§) become the units.

Estonia republishes the *whole* act for every validity period, so the same
unchanged paragraph arrives in every sampled version. What keeps it to one
row is the amendment note Riigi Teataja prints under each provision
(``muutmismarge``: the amending publication and the day it took effect): a
paragraph starts on the latest of those days, and that day is its version
identity (``source_version_id``). On ten sampled versions of the income tax
act, a paragraph's text differs between two versions exactly when that day
differs (942 comparisons, no exception).

Nothing here raises on a payload it cannot use: an archive replay
(``cli reparse``) reads every snapshot, failed attempts included. The
problem is stated in ``doc.metadata["problem"]`` and the adapter's ``expand``
fails the ingest on it.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, timedelta
from html.parser import HTMLParser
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
from nomotheca_ingest.core.text import UniqueCitations, fold_accents, path_token, pipe_rows
from nomotheca_ingest.countries.ee.acts import KNOWN_ACTS, POLICY_DATES
from nomotheca_ingest.countries.ee.fetcher import (
    MAX_PAGES,
    PORTAL,
    group_of,
    index_id,
    is_index,
    is_version,
    national_id,
    page_of,
)

__all__ = ["KNOWN_ACTS", "POLICY_DATES", "parse_rt", "select_versions"]

LANG = "et"

# Structural levels a paragraph can sit under, outermost first.
CONTAINER_TAGS = ("osa", "peatykk", "jagu", "jaotis", "alljaotis")

# Numbering and headings: read where they are needed, never as running text.
# An erratum note (veaparandus: «an obvious inaccuracy in the word … was corrected»)
# is the editors' bookkeeping; it comes and goes between versions of an unchanged text.
_SKIP_TAGS = frozenset(
    {"paragrahvNr", "loigeNr", "alampunktNr", "kuvatavNr", "paragrahvPealkiri", "viideURID", "veaparandus"}
)

# What the search key of a version list is made of (see fetcher.search_key).
_SEARCH_FIELDS = ("lyhend", "pealkiri", "dokument", "valjaandja")

# An explicit line break inside running text. The XML is indented, so a raw
# newline means nothing; this marker survives whitespace folding instead.
_BREAK = "\ue000"

# The longest run of repealed paragraphs («§ 14.–§ 19. [Kehtetud …]») that is
# written out paragraph by paragraph.
_MAX_RANGE = 300

# An act in force since this day may have been sampled before Riigi Teataja
# folded its provisions amending other acts (see `_Units._range`): two years
# before the first policy date.
OMITTED_RUNS_SINCE = date(POLICY_DATES[0].year - 2, 1, 1)


def parse_rt(payload: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
    """Parse archived Riigi Teataja bytes into a parsed document IR."""
    if snapshot.http_status not in (None, 200):
        return _unusable(ref, f"HTTP {snapshot.http_status}")
    if is_index(ref.source_id):
        return _parse_index(payload, ref)
    if b"<oigusakt" not in payload[:2000]:
        return _unusable(ref, "not an act's XML")
    try:
        root = _strip_namespaces(ET.fromstring(payload))
    except ET.ParseError as exc:
        return _unusable(ref, f"malformed XML: {exc}")
    meta = _Meta.read(root)
    if is_version(ref.source_id):
        return _parse_text(root, meta, ref, snapshot, group=group_of(ref.source_id))
    if meta.group is not None:
        return _parse_pointer(meta, ref)
    return _parse_text(root, meta, ref, snapshot, group=None)


def _unusable(ref: SourceRef, problem: str) -> ParsedDoc:
    """A snapshot with nothing to load, and why (the adapter fails the ingest on it)."""
    return ParsedDoc(ref=ref, metadata={"problem": f"{ref.source_id}: {problem}"})


# ---------------------------------------------------------------------------
# Act metadata
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Meta:
    """What one text's ``metaandmed`` block says about the act and this version."""

    globaal_id: str
    group: int | None
    title: str
    kind: str  # dokumentLiik: seadus, määrus, korraldus…
    text_kind: str  # tekstiliik: terviktekst, algtekst, algtekst-terviktekst
    issuer: str
    abbreviation: str
    act_number: str
    adopted: date | None
    entered_into_force: date | None
    first_published: date | None
    first_publication: str  # «RT I 1999, 101, 903»
    valid_from: date | None
    valid_to: date | None  # last day in force

    @classmethod
    def read(cls, root: ET.Element) -> _Meta:
        meta = root.find("metaandmed")
        if meta is None:
            meta = ET.Element("metaandmed")
        text_kind = _clean(meta.findtext("tekstiliik"))
        # A consolidated text names its first publication under <vastuvoetud>;
        # an original text is that publication.
        origin = meta.find("vastuvoetud/avaldamismarge")
        if origin is None and text_kind.startswith("algtekst"):
            origin = meta.find("avaldamismarge")
        group = _clean(meta.findtext("terviktekstiGrupiID"))
        return cls(
            globaal_id=_clean(meta.findtext("globaalID")),
            group=int(group) if group.isdigit() else None,
            title=_inline(root.find("aktinimi/nimi/pealkiri")),
            kind=_clean(meta.findtext("dokumentLiik")),
            text_kind=text_kind,
            issuer=_clean(meta.findtext("valjaandja")),
            abbreviation=_clean(meta.findtext("lyhend")),
            act_number=_clean(meta.findtext("vastuvoetud/aktiNr")),
            adopted=_date(meta.findtext("vastuvoetud/aktikuupaev")),
            entered_into_force=_date(meta.findtext("vastuvoetud/joustumine")),
            first_published=_date(origin.findtext("avaldamineKuupaev")) if origin is not None else None,
            first_publication=_publication(origin) if origin is not None else "",
            valid_from=_date(meta.findtext("kehtivus/kehtivuseAlgus")),
            valid_to=_date(meta.findtext("kehtivus/kehtivuseLopp")),
        )


def _strip_namespaces(root: ET.Element) -> ET.Element:
    """Drop the schema namespace: laws, regulations and amending acts each have
    their own (tyviseadus_…, maarus_…, muutmisseadus_…) over the same elements."""
    for element in root.iter():
        if "}" in element.tag:
            element.tag = element.tag.split("}", 1)[1]
    return root


def _clean(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _date(value: str | None) -> date | None:
    """Parse an XML date; some carry a zone suffix (``2026-11-30+02:00``)."""
    text = (value or "").strip()[:10]
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _dmy(value: date) -> str:
    return value.strftime("%d.%m.%Y")


def _publication(node: ET.Element) -> str:
    """A Riigi Teataja publication reference, the way the gazette prints it.

    Since 2010 a publication is cited by its day («RT I, 30.06.2023, 107»),
    before that by year and issue («RT I 2003, 88, 587»).
    """
    part = _clean(node.findtext("RTosa"))
    article = _clean(node.findtext("RTartikkel"))
    published = _date(node.findtext("avaldamineKuupaev"))
    if published is not None:
        pieces = [part, _dmy(published), article]
        return ", ".join(piece for piece in pieces if piece)
    year, issue = _clean(node.findtext("RTaasta")), _clean(node.findtext("RTnr"))
    head = " ".join(piece for piece in (part, year) if piece)
    return ", ".join(piece for piece in (head, issue, article) if piece)


# ---------------------------------------------------------------------------
# A text reached by its bare id: which act is this?
# ---------------------------------------------------------------------------


def _parse_pointer(meta: _Meta, ref: SourceRef) -> ParsedDoc:
    """Point at the version list of the act this text belongs to.

    The text itself is not loaded here: whichever of an act's hundred versions
    a URL happened to name, the same sampled versions are ingested.
    """
    # The abbreviation is the exact search key; the curated one covers a text that states none.
    abbreviation = meta.abbreviation or (KNOWN_ACTS[meta.group][0] if meta.group in KNOWN_ACTS else "")
    key = {"lyhend": abbreviation, "pealkiri": meta.title, "dokument": meta.kind, "valjaandja": meta.issuer}
    child = {
        "source_id": index_id(meta.group),
        "source_type": "version_index",
        "title": f"{meta.title}: redaktsioonid",
        "metadata": {name: value for name, value in key.items() if value},
    }
    return ParsedDoc(
        ref=ref,
        metadata={"child_refs": [child], "globaal_id": meta.globaal_id, "tekstiliik": meta.text_kind},
    )


# ---------------------------------------------------------------------------
# Version list (a page of the documented search)
# ---------------------------------------------------------------------------


def select_versions(
    rows: list[dict[str, Any]], horizon: date, targets: tuple[date, ...] = POLICY_DATES
) -> list[dict[str, Any]]:
    """The versions of one act to ingest, oldest first.

    ``rows`` are the act's own search rows (see `_row`). Kept: the version in
    force on each target date and on ``horizon`` (the day of the fetch), and
    the last version that has started, which for a repealed act is its final
    text. Never kept: a version that starts after the horizon. Riigi Teataja
    publishes future versions as soon as their amending act is out, and such
    a version can be replaced before its day comes (the search flags the
    replaced ones ``mitteJoustunud``); loaded early it would stand as law
    that never was.
    """
    limit = horizon.isoformat()
    texts = sorted((row for row in rows if not row["repeal"] and row["start"] <= limit), key=lambda row: row["start"])
    chosen: dict[str, dict[str, Any]] = {}
    for target in [*(day for day in targets if day <= horizon), horizon]:
        day = target.isoformat()
        for row in texts:
            if row["start"] <= day and (row["end"] is None or day <= row["end"]):
                chosen[row["id"]] = row
    if texts:
        chosen[texts[-1]["id"]] = texts[-1]
    return sorted(chosen.values(), key=lambda row: row["start"])


def _row(raw: dict[str, Any]) -> dict[str, Any] | None:
    """One search row, reduced to what selection needs; None when it has no start."""
    validity = raw.get("kehtivus") or {}
    start = validity.get("algus")
    if not start or raw.get("globaalID") is None:
        return None
    return {
        "id": str(raw["globaalID"]),
        "start": str(start)[:10],
        "end": str(validity["lopp"])[:10] if validity.get("lopp") else None,
        # kehtivKehtetus: not a text but the record that the act stands repealed from `start`.
        "repeal": bool(raw.get("kehtivKehtetus")),
        # mitteJoustunud: a planned version that never took effect as published.
        "never_in_force": bool(raw.get("mitteJoustunud")),
    }


def _parse_index(payload: bytes, ref: SourceRef) -> ParsedDoc:
    """Pick, from an act's version list, the versions the EUROMOD window needs."""
    try:
        data = json.loads(payload.decode("utf-8"))
        raw_rows = list(data["aktid"])
    except (ValueError, KeyError, TypeError):
        return _unusable(ref, "the search did not answer a result list")
    group, page = group_of(ref.source_id), page_of(ref.source_id)
    act_id = national_id(group)
    found: dict[str, dict[str, Any]] = {row["id"]: row for row in ref.metadata.get("carry") or []}
    for raw in raw_rows:
        if raw.get("terviktekstID") == group:
            row = _row(raw)
            if row is not None:
                found[row["id"]] = row

    listing = data.get("metaandmed") or {}
    total, size = int(listing.get("kokku") or 0), int(listing.get("limiit") or 0)
    key = {name: ref.metadata[name] for name in _SEARCH_FIELDS if ref.metadata.get(name)}
    if raw_rows and size and page * size < total and page < MAX_PAGES:
        # A fuzzy title search can run past one page. The act's rows found so
        # far travel with the next page's reference, and the last page selects.
        child = {
            "source_id": index_id(group, page + 1),
            "source_type": "version_index",
            "title": f"redaktsioonid, leht {page + 1}",
            "metadata": {
                **key,
                **{name: ref.metadata[name] for name in ("horizon", "as_of") if ref.metadata.get(name)},
                "carry": list(found.values()),
            },
        }
        return ParsedDoc(ref=ref, metadata={"child_refs": [child], "versions_found": len(found)})

    rows = [row for row in found.values() if not row["never_in_force"]]
    if not rows:
        searched = key or "the curated abbreviation"
        problem = (
            "it is a planned version that never took effect; use the act's current riigiteataja.ee/akt/<id>"
            if found
            else f"the search by {searched} lists no text of this group"
        )
        return _unusable(ref, problem)
    horizon = _date(ref.metadata.get("horizon")) or POLICY_DATES[-1]
    repeals = [row["start"] for row in rows if row["repeal"] and row["start"] <= horizon.isoformat()]
    repealed_from = min(repeals) if repeals else None
    # A citation is resolved at a date: the version in force then is wanted too.
    asked = _date(ref.metadata.get("as_of"))
    selected = select_versions(rows, horizon, (*POLICY_DATES, asked) if asked else POLICY_DATES)
    if not selected:
        return _unusable(ref, f"no version of this group had started by {horizon.isoformat()}")
    texts = sorted((row for row in rows if not row["repeal"]), key=lambda row: row["start"])
    child_refs = []
    for index, row in enumerate(selected):
        metadata: dict[str, Any] = {"repealed_from": repealed_from} if repealed_from else {}
        if index:
            # The versions passed over since the previous sampled one: the
            # version's parser asks for those a paragraph needs (see `_between`).
            since = selected[index - 1]["start"]
            skipped = [_brief(other) for other in texts if since < other["start"] < row["start"]]
            if skipped:
                metadata.update(since=since, between=skipped)
        child_refs.append(_version_ref(act_id, row, metadata))
    return ParsedDoc(
        ref=ref,
        metadata={
            "child_refs": child_refs,
            "versions_available": sum(1 for row in rows if not row["repeal"]),
            "repealed_from": repealed_from,
            "horizon": horizon.isoformat(),
        },
    )


def _brief(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": row["id"], "start": row["start"], "end": row["end"]}


def _version_ref(act_id: str, row: dict[str, Any], metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "source_id": f"{act_id}/{row['id']}",
        "source_type": "consolidation",
        "title": f"redaktsioon {row['start']} – {row['end'] or '…'}",
        "metadata": metadata,
    }


def _between(act_id: str, ref: SourceRef, steps: dict[str, tuple[list[date], date]]) -> list[dict[str, Any]]:
    """The versions passed over by the sampling that some paragraph needs.

    Sampling is exact on the sampled dates and can be wrong between them: a
    paragraph amended twice between two samples (the child allowance of PHS
    § 17: 80 euros from 1 February 2023, the age limit from 1 July 2023) shows
    only its last state, and the state before it would be held as in force
    until then. The notes of the later sample give the first change away, so
    the version in force on that day is fetched too, and the paragraph's
    version in it is told when it ended (``until``). Not seen: a subsection
    amended twice between two samples, whose note names the second change only.
    """
    skipped = ref.metadata.get("between") or []
    passed_on = {"since": ref.metadata.get("since")}
    if ref.metadata.get("repealed_from"):
        passed_on["repealed_from"] = ref.metadata["repealed_from"]
    children: dict[str, dict[str, Any]] = {}
    for unit_id, (days, start) in steps.items():
        for day in days:
            row = _covering(skipped, day)
            if row is None:
                continue
            if row["id"] not in children:
                earlier = [other for other in skipped if other["start"] < row["start"]]
                children[row["id"]] = _version_ref(act_id, row, {**passed_on, "between": earlier, "until": {}})
            # The paragraph's version in that text lasted until its next change.
            following = [later for later in (*days, start) if row["end"] is None or later.isoformat() > row["end"]]
            children[row["id"]]["metadata"]["until"][unit_id] = min(following, default=start).isoformat()
    return sorted(children.values(), key=lambda child: child["source_id"])


def _covering(rows: list[dict[str, Any]], day: date) -> dict[str, Any] | None:
    """The version in force on a day, among the versions passed over."""
    at = day.isoformat()
    return next((row for row in rows if row["start"] <= at and (row["end"] is None or at <= row["end"])), None)


# ---------------------------------------------------------------------------
# One text: a dated consolidated version, or an act as published
# ---------------------------------------------------------------------------


def _parse_text(root: ET.Element, meta: _Meta, ref: SourceRef, snapshot: Snapshot, *, group: int | None) -> ParsedDoc:
    """Split one text into per-paragraph units, each with its own start date."""
    # A text with no group (an amending act) is one publication and keeps its own number.
    act_id = national_id(group) if group is not None else (meta.globaal_id or ref.source_id)
    label = _act_label(meta, group)
    repealed_from = _date(ref.metadata.get("repealed_from"))
    if group is None and meta.valid_to is not None:
        # Nothing follows a text that has no group: its last day is the act's.
        repealed_from = meta.valid_to + timedelta(days=1)
    builder = _Units(
        meta=meta,
        act_id=act_id,
        label=label,
        snapshot=snapshot,
        repealed_from=repealed_from,
        as_published=group is None,
        replacements=_replacements(root),
        since=_date(ref.metadata.get("since")),
        until={unit: day for unit, raw in (ref.metadata.get("until") or {}).items() if (day := _date(raw))},
        fills_a_gap="until" in ref.metadata,
    )
    sisu = root.find("sisu")
    units = builder.build(sisu) if sisu is not None else []
    child_refs = _between(act_id, ref, builder.steps)
    state = {
        "paragraphs": len(units),
        "valid_from": meta.valid_from.isoformat() if meta.valid_from else None,
        "valid_to": meta.valid_to.isoformat() if meta.valid_to else None,
        **({"child_refs": child_refs} if child_refs else {}),
    }
    if not units:
        if builder.fills_a_gap:
            # The paragraphs asked for are not in this text (not yet added, or folded): nothing to load.
            return ParsedDoc(ref=ref, metadata=state)
        # The record that an act stands repealed is such a text: metadata and an empty <sisu/>.
        return _unusable(ref, "the text has no provision with a validity start")
    # A version fetched to fill a gap is loaded after the sampled ones. It must
    # not leave its own number as the act's current text (the loader merges
    # the metadata of each load over the last).
    current = not builder.fills_a_gap

    instrument = InstrumentIR(
        jurisdiction=ref.jurisdiction,
        source_code=ref.source_code,
        instrument_type=_instrument_type(meta),
        national_id=act_id,
        # Riigi Teataja mints ELI URIs for its English translations only.
        eli=None,
        title={LANG: meta.title or act_id},
        adoption_date=meta.adopted,
        publication_date=meta.first_published,
        units=units,
        metadata={
            key: value
            for key, value in {
                "grupi_id": str(group) if group is not None else None,
                "globaal_id": meta.globaal_id if current else None,
                "lyhend": meta.abbreviation or (KNOWN_ACTS[group][0] if group in KNOWN_ACTS else None),
                "valjaandja": meta.issuer,
                "akti_nr": meta.act_number,
                "avaldatud": meta.first_publication,
                "tekstiliik": meta.text_kind if current else None,
                "url": f"{PORTAL}/akt/{meta.globaal_id}" if meta.globaal_id and current else None,
                "repealed_from": repealed_from.isoformat() if repealed_from else None,
                "as_published": True if group is None else None,
            }.items()
            if value
        },
    )
    return ParsedDoc(ref=ref, instruments=[instrument], metadata=state)


def _instrument_type(meta: _Meta) -> str:
    """The act's kind in the words of the adapter's contributed-kinds table."""
    kind = path_token(meta.kind, fold=True)
    if kind == "maarus":
        issuer = meta.issuer.lower()
        if issuer == "vabariigi valitsus":
            return "vabariigi_valitsuse_maarus"
        if issuer.endswith("minister"):
            return "ministri_maarus"
    return kind if kind != "unknown" else "oigusakt"


# Nominative -> genitive for the issuers whose acts carry a number, as a
# citation needs them («Vabariigi Valitsuse 19.12.2024 määrus nr 87»).
_GENITIVE_ENDINGS = (("valitsus", "valitsuse"), ("minister", "ministri"), ("pank", "panga"), ("kohus", "kohtu"))


def _genitive(issuer: str) -> str:
    for ending, genitive in _GENITIVE_ENDINGS:
        if issuer.lower().endswith(ending):
            stem, tail = issuer[: -len(ending)], issuer[-len(ending) :]
            return stem + (genitive.capitalize() if tail[0].isupper() else genitive)
    return issuer


def _act_label(meta: _Meta, group: int | None) -> str:
    """The short name an act is cited by.

    A law by its abbreviation (the curated one first, so a citation never
    changes between versions), a numbered act by issuer, date and number, the
    Estonian way, anything else by its title.
    """
    if group in KNOWN_ACTS:
        return KNOWN_ACTS[group][0]
    if meta.abbreviation:
        return meta.abbreviation
    if meta.act_number and meta.adopted and meta.issuer and meta.kind:
        return f"{_genitive(meta.issuer)} {_dmy(meta.adopted)} {meta.kind} nr {meta.act_number}"
    return meta.title or (meta.globaal_id and f"RT {meta.globaal_id}") or "õigusakt"


@dataclass(frozen=True, slots=True)
class _Note:
    """One amendment note (muutmismarge): what the gazette prints in brackets."""

    text: str  # «[RT I, 30.06.2023, 107 - jõust. 01.01.2025]»
    in_force: date | None
    publication: str
    repeals: bool  # «Kehtetu - …»
    #: «kehtis kuni 30.04.2022»: the last day of a temporary provision, whose
    #: text the gazette then removes while the note keeps its in-force date.
    expired: date | None = None

    @property
    def dated(self) -> date | None:
        """The day the provision took the state this note describes."""
        if self.expired is not None and (self.in_force is None or self.expired >= self.in_force):
            return self.expired + timedelta(days=1)
        return self.in_force


def _note(node: ET.Element) -> _Note:
    """Render an amendment note the way Riigi Teataja displays it.

    The words around the reference are kept: they are where the gazette says
    that a change applies retroactively («rakendatakse tagasiulatuvalt 2024.
    aasta 1. jaanuarist») or that a provision is repealed («Kehtetu -»).
    """
    parts: list[str] = []
    in_force: date | None = None
    publication = ""
    lead = ""
    for child in node:
        if child.tag == "tavatekst":
            text = _inline(child)
            if text:
                if not parts:
                    lead = text
                parts.append(text)
        elif child.tag == "avaldamismarge":
            publication = _publication(child)
            if publication:
                parts.append(publication)
        elif child.tag == "joustumine":
            in_force = _date(child.text)
            if in_force is not None:
                parts.append(f"- jõust. {_dmy(in_force)}")
    rendered = ""
    for part in parts:
        glue = "" if not rendered or part[0] in ",;.)" else " "
        rendered += glue + part
    expiry = _EXPIRED.search(rendered)
    return _Note(
        text=f"[{rendered}]",
        in_force=in_force,
        publication=publication,
        repeals=lead.lower().startswith("kehtetu"),
        expired=date(int(expiry.group(3)), int(expiry.group(2)), int(expiry.group(1))) if expiry else None,
    )


_EXPIRED = re.compile(r"\bkehtis kuni (\d{1,2})\.(\d{1,2})\.(\d{4})")

# «seaduses asendatud sõna „haigekassa” sõnaga „Tervisekassa” vastavas käändes»:
# the word a replacement throughout the act put in.
_REPLACED_BY = re.compile(r"(?:sõnaga|sõnadega|tekstiosaga|lühendiga)\s+[„“\"]([^”“\"]+)[”“\"]")


def _replacements(root: ET.Element) -> tuple[tuple[_Note, tuple[str, ...]], ...]:
    """The act-wide replacements of a word, each with the stems to look for.

    Such a change is noted once, on the act («in the act the word „haigekassa”
    is replaced by „Tervisekassa” in the corresponding case», 1 April 2023),
    and on no paragraph: 55 paragraphs of the Health Insurance Act changed
    that day with their own notes untouched. A paragraph that holds the new
    word is dated by the note; the word is matched on its stem, since it is
    declined in the text.
    """
    found = []
    for node in root.findall("muutmismarge"):
        note = _note(node)
        if note.in_force is None or "asendatud" not in note.text:
            continue
        stems = []
        for term in _REPLACED_BY.findall(note.text):
            longest = max(re.findall(r"[^\W\d_]+", term), key=len, default="")
            stem = (longest[:-3] if len(longest) > 6 else longest).lower()
            if len(stem) >= 4:
                stems.append(stem)
        if stems:
            found.append((note, tuple(stems)))
    return tuple(found)


@dataclass(frozen=True, slots=True)
class _Place:
    """Where a paragraph sits: the headings above it and what they were amended by."""

    headings: dict[str, str] = field(default_factory=dict)
    notes: tuple[_Note, ...] = ()


@dataclass(slots=True)
class _Units:
    """Builds the units of one text."""

    meta: _Meta
    act_id: str
    label: str
    snapshot: Snapshot
    repealed_from: date | None
    as_published: bool = False
    replacements: tuple[tuple[_Note, tuple[str, ...]], ...] = ()
    #: The start of the previously sampled version, when versions lie between it and this one.
    since: date | None = None
    #: Unit id -> the day its version in this text ended (a text fetched between two samples).
    until: dict[str, date] = field(default_factory=dict)
    #: A text fetched between two samples gives the paragraphs it was asked
    #: for and no other. It is loaded after the sampled texts: any other
    #: paragraph of it would write its older reading, and its snapshot, over a
    #: version the later texts share with it.
    fills_a_gap: bool = False
    #: Unit id -> (the days it changed after `since` and before its start here, that start).
    steps: dict[str, tuple[list[date], date]] = field(default_factory=dict)
    _citations: UniqueCitations = field(default_factory=UniqueCitations)
    _seen: set[str] = field(default_factory=set)
    _units: list[UnitIR] = field(default_factory=list)

    def build(self, sisu: ET.Element) -> list[UnitIR]:
        preamble = sisu.find("preambul")
        if preamble is not None:
            # A regulation opens on its legal basis («Määrus kehtestatakse
            # töölepingu seaduse § 29 lõike 5 alusel»): which delegation it uses.
            self._add("preambul", "preambul", f"{self.label} preambul", _lines(preamble), (), _Place())
        paragraphs = list(_paragraphs(sisu, _Place()))
        index = 0
        while index < len(paragraphs):
            paragraph, place = paragraphs[index]
            closer = paragraphs[index + 1] if index + 1 < len(paragraphs) else None
            if _opens_range(paragraph) and closer is not None and _not_in_force(closer[0]):
                self._range(paragraph, closer[0], place)
                index += 2
                continue
            self._paragraph(paragraph, place)
            index += 1
        if not paragraphs:
            # An act with no paragraph (an order, an old decision): one unit.
            body = [line for child in sisu if child.tag != "preambul" for line in _lines(child)]
            if body:
                self._add("tekst", "tekst", self.label, body, (), _Place())
        return self._units

    def _paragraph(self, paragraph: ET.Element, place: _Place) -> None:
        number = _number(paragraph.find("paragrahvNr"))
        heading = _inline(paragraph.find("paragrahvPealkiri"))
        shown = _inline(paragraph.find("kuvatavNr")) or f"§ {number}."
        limit = self.meta.valid_from
        notes = tuple(_note(node) for node in paragraph.iter("muutmismarge"))
        dates = [note.in_force for note in notes if note.in_force is not None]
        if limit is not None and dates and min(dates) > limit:
            # Every dated note is still to come: a paragraph the gazette prints
            # ahead of its day (RPKS § 7¹, published in 2019 for 1 January 2024).
            # It is loaded from the first sampled version in which it is in
            # force, like every planned text. The same shape, a never-amended
            # paragraph with one announced subsection, cannot be told apart
            # and waits too.
            return
        body = _blocks(paragraph, limit)
        own = [_note(node) for node in paragraph.findall("muutmismarge")]
        # Repealed, or a temporary provision past its last day: nothing but the note is left.
        repealed = any(note.repeals or note.expired for note in own) and not any(
            child.tag in {"loige", "sisuTekst"} for child in paragraph
        )
        above = next((note for note in place.notes if note.repeals), None)
        if above is not None and not repealed:
            # A repealed chapter: the note is on the chapter, not on each paragraph.
            body.append(above.text)
            repealed = True
        header = f"{shown} {heading}".strip()
        if len(body) == 1 and body[0].startswith("[") and not heading:
            lines = [f"{header} {body[0]}"]  # «§ 23¹. [Kehtetu - RT I, …]», as the gazette sets it
        else:
            lines = [header, *body]
        unit_id = paragraph.get("id") or f"para{path_token(number, fold=True)}"
        metadata = {**place.headings, **({"pealkiri": heading} if heading else {})}
        self._add(
            "paragrahv", unit_id, f"{self.label} § {number}", lines, notes, place, repealed=repealed, metadata=metadata
        )

    def _range(self, opener: ET.Element, closer: ET.Element, place: _Place) -> None:
        """«§ 14.–§ 19. [Kehtetud - …]»: a run of paragraphs the gazette folds into one line.

        The run is written out again, one stub per paragraph, so that a
        paragraph held from an earlier version learns what became of it
        instead of staying open for ever. Two kinds of run exist: repealed
        paragraphs, dated by their note, and «[Käesolevast tekstist välja
        jäetud.]», the provisions amending other acts, which a new act's first
        versions print in full and later ones leave out. Those carry no note:
        the stub takes the paragraph's own start and replaces its text, so the
        spent amendments do not stand as law in force (TöMS § 36–50, printed
        in full until June 2025). Only a young act can have been sampled with them
        printed; for an older one the run makes no unit (fifty stubs for the
        Employment Contracts Act of 2009 would be noise).
        """
        notes = tuple(_note(node) for node in closer.findall("muutmismarge"))
        repeal = next((note for note in notes if note.repeals), None)
        said = repeal.text if repeal is not None else " ".join(_blocks(closer, None))
        began = self.meta.entered_into_force or self.meta.adopted
        if not said or (repeal is None and (began is None or began < OMITTED_RUNS_SINCE)):
            return
        for base, index in _run(opener.find("paragrahvNr"), closer.find("paragrahvNr")):
            number = base + _script(index, _SUPERSCRIPT)
            self._add(
                "paragrahv",
                # The id Riigi Teataja gives the paragraph when it stands alone: para37, para37b1.
                f"para{base}" + (f"b{index}" if index else ""),
                f"{self.label} § {number}",
                [f"§ {number}. {said}"],
                (repeal,) if repeal is not None else (),
                place,
                repealed=repeal is not None,
                metadata=dict(place.headings),
            )

    def _add(
        self,
        unit_type: str,
        unit_id: str,
        citation: str,
        lines: list[str],
        notes: tuple[_Note, ...],
        place: _Place,
        *,
        repealed: bool = False,
        metadata: dict[str, str] | None = None,
    ) -> None:
        content = "\n".join(line for line in lines if line).strip()
        token = path_token(unit_id)
        if not content or token in self._seen or (self.fills_a_gap and unit_id not in self.until):
            return
        self._seen.add(token)
        lowered = content.lower()
        replaced = tuple(note for note, stems in self.replacements if any(stem in lowered for stem in stems))
        dating = (*notes, *place.notes, *replaced)
        start, basis, source = self._start(dating)
        if start is None:
            return
        if self.since is not None:
            earlier = sorted({note.dated for note in dating if note.dated and self.since < note.dated < start})
            if earlier:
                self.steps[unit_id] = (earlier, start)
        citation = self._citations.claim(citation)
        ends = [day for day in (self.repealed_from, self.until.get(unit_id)) if day is not None and day > start]
        valid_to = min(ends, default=None)
        amendment: dict[str, Any] = {"start_basis": basis}
        if source:
            amendment["avaldamismarge"] = source
        if self.as_published:
            amendment["as_published"] = True
        self._units.append(
            UnitIR(
                unit_type=unit_type,
                path=token,
                citation=citation,
                ordinal=len(self._units) + 1,
                national_id=f"{self.act_id}/{unit_id}",
                metadata=metadata or {},
                versions=[
                    VersionIR(
                        valid_from=start,
                        # Open-ended unless the act itself has ended, or this
                        # text was fetched to fill a gap and is told its end:
                        # the next version of the paragraph closes this one in the loader.
                        valid_to=valid_to,
                        # A version the act's repeal ended is closed like one a later version supersedes.
                        status=VersionStatus.REPEALED if repealed or valid_to else VersionStatus.IN_FORCE,
                        source_version_id=f"{self.act_id}/{unit_id}@{start.isoformat()}",
                        citation_label=citation,
                        fetch_snapshot_id=self.snapshot.id,
                        amendment_note=amendment,
                        texts=[TextIR(lang=LANG, content=content)],
                        metadata={"globaal_id": self.meta.globaal_id} if self.meta.globaal_id else {},
                    )
                ],
            )
        )

    def _start(self, notes: tuple[_Note, ...]) -> tuple[date | None, str, str]:
        """When this wording of a unit took effect, how that is known, and by which act.

        The latest in-force date among the amendment notes on the unit and on
        the chapters above it (a chapter repealed or reworded as a whole is
        noted once, on the chapter). A unit never amended started with the
        act; where the gazette states no entry into force for the act (it
        «enters into force pursuant to § 50»), the day it was adopted stands
        in, a constant, never the start of the version being read.
        """
        limit = self.meta.valid_from
        dated = [note for note in notes if note.dated is not None and (limit is None or note.dated <= limit)]
        if dated:
            latest = max(dated, key=lambda note: note.dated)
            return latest.dated, "amendment", latest.publication
        original = self.meta.text_kind.startswith("algtekst")
        if not original:
            candidates = ((self.meta.entered_into_force, "act_entry_into_force"), (self.meta.adopted, "act_adoption"))
            for candidate, basis in candidates:
                if candidate is not None and (limit is None or candidate <= limit):
                    return candidate, basis, ""
        fallback = limit or self.meta.entered_into_force or self.meta.adopted
        return fallback, "version_start", ""


def _paragraphs(node: ET.Element, place: _Place):
    """Yield every paragraph with the headings and amendment notes of the levels above it."""
    for child in node:
        if child.tag == "paragrahv":
            yield child, place
        elif child.tag in CONTAINER_TAGS:
            notes = tuple(_note(item) for item in child.findall("muutmismarge"))
            below = _Place(headings={**place.headings, child.tag: _heading(child)}, notes=(*place.notes, *notes))
            yield from _paragraphs(child, below)
        elif child.tag not in {"preambul", "muutmismarge"}:
            yield from _paragraphs(child, place)


def _heading(container: ET.Element) -> str:
    """A container's heading («1. peatükk ÜLDSÄTTED»)."""
    shown = _inline(container.find("kuvatavNr"))
    title = _inline(container.find(f"{container.tag}Pealkiri"))
    return f"{shown} {title}".strip()


def _not_in_force(paragraph: ET.Element) -> bool:
    number = paragraph.find("paragrahvNr")
    return number is not None and number.get("kehtiv") == "0"


def _opens_range(paragraph: ET.Element) -> bool:
    """«§ 14. –»: the first paragraph of a folded run, a dash for its whole text."""
    return _not_in_force(paragraph) and "".join(_blocks(paragraph, None)).strip() in {"–", "-", "‒", "—"}


def _run(first: ET.Element | None, last: ET.Element | None) -> list[tuple[str, str]]:
    """The paragraphs of a folded run, as (number, superscript index) pairs.

    «§ 14.–§ 19.» is 14 to 19; «§ 37.–§ 37⁷.» is 37, 37¹ … 37⁷. Any other
    shape (an index on both ends of different paragraphs) gives its two ends
    only: what lies between cannot be told from the fold.
    """
    ends = [_numbering(first), _numbering(last)]
    (low, low_index), (high, high_index) = ends
    if all(_is_count(part) for part in (low, high, low_index or "0", high_index or "0")):
        indices = range(int(low_index or 0), int(high_index or 0) + 1)
        if low == high and 0 < len(indices) <= _MAX_RANGE:
            return [(low, str(index) if index else "") for index in indices]
        numbers = range(int(low), int(high) + 1)
        if not low_index and not high_index and 0 < len(numbers) <= _MAX_RANGE:
            return [(str(number), "") for number in numbers]
    return [end for end in dict.fromkeys(ends) if end[0]]


def _numbering(node: ET.Element | None) -> tuple[str, str]:
    """A paragraph's number and superscript index as the XML states them («37», «7»)."""
    if node is None:
        return "", ""
    return _clean(node.text), _clean(node.get("ylaIndeks"))


def _is_count(text: str) -> bool:
    """Plain digits only: «⁷».isdigit() is true and int() refuses it."""
    return text.isascii() and text.isdigit()


def _number(node: ET.Element | None) -> str:
    """A provision's number with its superscript index («23¹» for § 23 prim)."""
    if node is None:
        return ""
    return _clean(node.text) + _script(node.get("ylaIndeks") or "", _SUPERSCRIPT)


# ---------------------------------------------------------------------------
# Text rendering
# ---------------------------------------------------------------------------


def _blocks(node: ET.Element, limit: date | None) -> list[str]:
    """Flatten a provision into lines: one per subsection, clause and amendment note.

    ``limit`` is the first day of the version being read. A subsection or
    clause whose only note takes effect after it is announced, not in force
    (SHS § 144 lõige 5¹, printed from July 2022 for 1 September 2022), and is
    left out until a version that starts on or after its day.
    """
    lines: list[str] = []
    for child in node:
        tag = child.tag
        if tag in _SKIP_TAGS:
            continue
        if tag == "muutmismarge":
            lines.append(_note(child).text)
        elif tag in {"loige", "alampunkt"}:
            if _announced(child, limit):
                continue
            # The number stays on the first line of its own text, so a quoted
            # extract carries «(1)» or «3)» with the sentence.
            marker = _inline(child.find("kuvatavNr"))
            inner = _blocks(child, limit)
            if inner:
                lines.append(f"{marker} {inner[0]}".strip())
                lines.extend(inner[1:])
            elif marker:
                lines.append(marker)
        elif tag == "sisuTekst" or not len(child):
            lines.extend(_lines(child))
        else:
            lines.extend(_blocks(child, limit))
    return lines


def _announced(provision: ET.Element, limit: date | None) -> bool:
    """True when every dated note of a subsection or clause lies after ``limit``."""
    if limit is None:
        return False
    dates = [note.in_force for note in map(_note, provision.iter("muutmismarge")) if note.in_force is not None]
    return bool(dates) and min(dates) > limit


def _lines(node: ET.Element | None) -> list[str]:
    """An element's running text, cut at its explicit line breaks."""
    if node is None:
        return []
    parts: list[str] = []
    _flatten(node, parts)
    return [line for line in (_clean(piece) for piece in "".join(parts).split(_BREAK)) if line]


def _inline(node: ET.Element | None) -> str:
    """An element's text on one line."""
    return " ".join(_lines(node))


def _flatten(node: ET.Element, parts: list[str]) -> None:
    if node.tag == "fail":
        # A formula published as a picture (RPKS § 11: «RPKS_valem.png»), its
        # bytes base64 in the XML. The text cannot be recovered; say that a
        # formula stands here rather than drop the clause or load the bytes.
        parts.append(f"[pilt: {node.get('failNimi') or 'fail'}]")
        return
    if node.tag == "HTMLKonteiner":
        parts.append(_BREAK + _BREAK.join(_html_lines(node.text or "")) + _BREAK)
        return
    if node.text and not _is_indent(node.text):
        # kuvatavNr keeps its superscript as markup inside CDATA: «(1<sup>1</sup>)».
        parts.append(_markup(node.text) if _INLINE_MARKUP.search(node.text) else node.text)
    for child in node:
        tag = child.tag
        if tag == "viideURID":
            pass  # the link target; the link's words are in kuvatavTekst
        elif tag == "sup":
            parts.append(_script(_inline(child), _SUPERSCRIPT))
        elif tag == "sub":
            parts.append(_script(_inline(child), _SUBSCRIPT))
        elif tag == "reavahetus":
            parts.append(_BREAK)
        elif tag == "muutmismarge":
            parts.append(_BREAK + _note(child).text + _BREAK)
        else:
            _flatten(child, parts)
        if child.tail and not _is_indent(child.tail):
            parts.append(child.tail)


_INLINE_MARKUP = re.compile(r"</?(?:sup|sub|i|b|u|br)\b", re.IGNORECASE)


def _is_indent(text: str) -> bool:
    """Whitespace with a line break in it: the XML's indentation, not a space of the text."""
    return not text.strip() and "\n" in text


_SUPERSCRIPT = str.maketrans("0123456789+-=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ")
_SUBSCRIPT = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")


def _script(text: str, table: dict[int, int]) -> str:
    """Superscript or subscript digits as their own characters.

    «§ 20<sup>1</sup>» is paragraph 20 prim, a different paragraph from § 201:
    flattened to plain digits the reference would name the wrong one.
    """
    text = text.strip()
    if text and all(ord(char) in table for char in text):
        return text.translate(table)
    return text


def _markup(text: str) -> str:
    """Inline HTML inside a text node (a displayed number) as plain text."""
    return " ".join(_html_lines(text))


class _HtmlText(HTMLParser):
    """HTML held in an ``HTMLKonteiner`` as lines, table rows one per line.

    Riigi Teataja keeps what its schema has no element for as HTML: tables
    (the pension-age table of RPKS § 7) and the numbered amendments of an
    amending act. A figure stays on the line of its row heading, so a proposal
    can quote the row verbatim.
    """

    _BLOCKS = frozenset({"p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "center"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self._line: list[str] = []
        self._tables: list[list[list[str]]] = []
        self._row: list[list[str]] = []
        self._cell: list[list[str]] = []
        self._script: list[dict[int, int]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._break()
            self._tables.append([])
            self._row.append([])
            self._cell.append([])
        elif tag == "tr" and self._tables:
            self._row[-1] = []
        elif tag in {"td", "th"} and self._tables:
            self._cell[-1] = []
        elif tag == "sup":
            self._script.append(_SUPERSCRIPT)
        elif tag == "sub":
            self._script.append(_SUBSCRIPT)
        elif tag == "br" or tag in self._BLOCKS:
            self._break()

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._tables:
            self._row[-1].append(_clean("".join(self._cell[-1])))
            self._cell[-1] = []
        elif tag == "tr" and self._tables:
            if self._row[-1]:
                self._tables[-1].append(self._row[-1])
            self._row[-1] = []
        elif tag == "table" and self._tables:
            rows = self._tables.pop()
            self._row.pop()
            self._cell.pop()
            rendered = pipe_rows(_drop_empty_columns(rows), edges=True)
            if self._tables:
                self._cell[-1].append(" ".join(rendered))  # a table inside a cell
            else:
                self.lines.extend(rendered)
        elif tag in {"sup", "sub"} and self._script:
            self._script.pop()
        elif tag in self._BLOCKS:
            self._break()

    def handle_data(self, data: str) -> None:
        if self._script:
            data = _script(data, self._script[-1])
        (self._cell[-1] if self._tables else self._line).append(data)

    def _break(self) -> None:
        """End the current line; inside a table cell a break is only a space."""
        if self._tables:
            self._cell[-1].append(" ")
            return
        line = _clean("".join(self._line))
        if line:
            self.lines.append(line)
        self._line = []

    def close(self) -> None:
        super().close()
        self._break()


def _html_lines(html: str) -> list[str]:
    parser = _HtmlText()
    parser.feed(html)
    parser.close()
    return parser.lines


def _drop_empty_columns(rows: list[list[str]]) -> list[list[str]]:
    """Remove the columns no row fills (spacer cells of a laid-out table)."""
    width = max((len(row) for row in rows), default=0)
    keep = [index for index in range(width) if any(index < len(row) and row[index] for row in rows)]
    return [[row[index] if index < len(row) else "" for index in keep] for row in rows]


def act_aliases() -> dict[str, int]:
    """Abbreviation and title of each known act, upper-cased and accent-folded, to its group."""
    aliases: dict[str, int] = {}
    for group, (abbreviation, title) in KNOWN_ACTS.items():
        aliases[fold_accents(abbreviation).upper()] = group
        aliases[fold_accents(title).upper()] = group
    return aliases
