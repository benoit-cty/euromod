"""Parser for Normattiva payloads into legislation IR.

Two payload shapes, distinguished by the source id (see ``fetcher.py``):

- an act's page on normattiva.it (``urn:nir:stato:legge:2024-12-30;207``): the
  article tree, read for the list of what to fetch. No text is taken from it;
- one article's version chain (``…;207~art1``): a JSON bundle of the open-data
  API's answers, one per dated version of the article, each with the article's
  HTML and **its own validity dates** (``articoloDataInizioVigenza`` /
  ``articoloDataFineVigenza``). That is where the text comes from.

Normattiva versions the *article*, not the act: the income tax code has 249
dated states, and an article is rewritten only on a few of them. Reading the
article chain gives each version its true legal dates and never loads an
unchanged article twice — nothing here is sampled.

Normattiva prints text an amendment inserted between double parentheses,
``((33 per cento))``. The markers are editorial, not law, and a figure must be
quotable character for character, so they are removed from the stored text
(``TextIR.content``, built by ``render.py``); the API's HTML, markers included,
stays in ``content_html``. See ``Nomotheca-RAG/Italy_sources_analysis.md``.
"""

from __future__ import annotations

import html as html_lib
import json
import re
from dataclasses import dataclass, field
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
from nomotheca_ingest.core.text import UniqueCitations, path_token
from nomotheca_ingest.countries.it.render import (
    PAGE_COMMI,
    Rendered,
    is_repeal_stub,
    render_article,
    squash,
    strip_tags,
    unmark,
)

PORTAL = "https://www.normattiva.it"

# Versions that ended before this date are not fetched: the walk along an
# article's chain starts at the version in force on this day. EUROMOD needs
# the 2022+ window (same choice as the Lithuanian adapter).
WINDOW_START = date(2022, 1, 1)

# The API's sentinels on the two validity fields.
OPEN_ENDED = "99999999"
NOT_YET = "0"

# An annex longer than this is a register, not a rule (a budget law's «Stati di
# previsione»). The tables EUROMOD reads (ISEE's scala di equivalenza) are far
# below it.
MAX_ANNEX_CHARS = 120_000

# Annexes of a budget law that are accounts, never fetched.
SKIPPED_ANNEXES = re.compile(r"^\s*(?:stat[oi] di previsione|quadr[oi] general[ei]|elenc[oh]i?\b)", re.IGNORECASE)

# Short citation labels for the acts EUROMOD IT cites most, keyed by URN. Every
# other act is cited by its abbreviated type, number and year («D.Lgs.
# 230/2021»), which is how Italian practice cites it. The second element lists
# the names a citation may use for it (resolver aliases).
KNOWN_ACTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917": (
        "TUIR",
        ("TESTO UNICO DELLE IMPOSTE SUI REDDITI", "D.P.R. 917/1986", "DPR 917/1986"),
    ),
    "urn:nir:stato:decreto.legislativo:2021-12-29;230": (
        "D.Lgs. 230/2021",
        ("ASSEGNO UNICO E UNIVERSALE", "ASSEGNO UNICO"),
    ),
    "urn:nir:stato:decreto.legislativo:2023-12-30;216": ("D.Lgs. 216/2023", ()),
    "urn:nir:stato:decreto.legge:2023-05-04;48": ("D.L. 48/2023", ("ASSEGNO DI INCLUSIONE",)),
    "urn:nir:stato:decreto.legge:2019-01-28;4": ("D.L. 4/2019", ("REDDITO DI CITTADINANZA",)),
    "urn:nir:stato:decreto.legislativo:2015-03-04;22": ("D.Lgs. 22/2015", ("NASPI",)),
    "urn:nir:stato:decreto.del.presidente.del.consiglio.dei.ministri:2013-12-05;159": (
        "D.P.C.M. 159/2013",
        ("REGOLAMENTO ISEE", "DPCM 159/2013"),
    ),
    "urn:nir:stato:legge:2021-12-30;234": ("L. 234/2021", ("LEGGE DI BILANCIO 2022",)),
    "urn:nir:stato:legge:2022-12-29;197": ("L. 197/2022", ("LEGGE DI BILANCIO 2023",)),
    "urn:nir:stato:legge:2023-12-30;213": ("L. 213/2023", ("LEGGE DI BILANCIO 2024",)),
    "urn:nir:stato:legge:2024-12-30;207": ("L. 207/2024", ("LEGGE DI BILANCIO 2025",)),
    "urn:nir:stato:legge:2025-12-30;199": ("L. 199/2025", ("LEGGE DI BILANCIO 2026",)),
    # The income tax code that replaces the TUIR from 1 January 2027. It is
    # annex 1 of the decree that approves it, hence the «:1»: its articles are
    # …;117:1~art11, cited «TUIR 2026 art. 11».
    "urn:nir:stato:decreto.legislativo:2026-06-19;117:1": ("TUIR 2026", ("D.LGS. 117/2026",)),
}

# How Italian practice abbreviates an act's type in a citation.
ABBREVIATIONS: dict[str, str] = {
    "LEGGE": "L.",
    "LEGGE COSTITUZIONALE": "L. cost.",
    "DECRETO-LEGGE": "D.L.",
    "DECRETO LEGISLATIVO": "D.Lgs.",
    "DECRETO DEL PRESIDENTE DELLA REPUBBLICA": "D.P.R.",
    "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI": "D.P.C.M.",
    "DECRETO": "D.M.",
    "DECRETO MINISTERIALE": "D.M.",
    "REGIO DECRETO": "R.D.",
    "REGIO DECRETO-LEGGE": "R.D.L.",
    "REGIO DECRETO LEGISLATIVO": "R.D.Lgs.",
    "DECRETO LEGISLATIVO LUOGOTENENZIALE": "D.Lgs.Lgt.",
    "DECRETO LEGISLATIVO DEL CAPO PROVVISORIO DELLO STATO": "D.Lgs.C.P.S.",
}

MONTHS_IT: dict[str, int] = {
    "gennaio": 1,
    "febbraio": 2,
    "marzo": 3,
    "aprile": 4,
    "maggio": 5,
    "giugno": 6,
    "luglio": 7,
    "agosto": 8,
    "settembre": 9,
    "ottobre": 10,
    "novembre": 11,
    "dicembre": 12,
}


# ---------------------------------------------------------------------------
# Identifiers
# ---------------------------------------------------------------------------

URN_PATTERN = re.compile(
    r"urn:nir:(?P<authority>[a-z.]+):(?P<kind>[a-z.]+):(?P<date>\d{4}-\d{2}-\d{2});(?P<number>\d+)"
    r"(?P<part>(?::\d+)?~art\d+[a-z]*)?",
)
_ELI_ID = re.compile(r"(?<!\d)(?P<y>\d{4})/(?P<m>\d{2})/(?P<d>\d{2})/(?P<code>\d{2,3}[A-Za-z]\d{4,5})(?![0-9A-Za-z])")
_PART = re.compile(r"^(?::(?P<annex>\d+))?~art(?P<number>\d+)(?P<suffix>[a-z]*)$")
# «DECRETO LEGISLATIVO 29 dicembre 2021, n. 230», as the portal and the API title an act.
_DESCRIPTION = re.compile(
    r"^(?P<kind>[^\d]+?)\s+(?P<day>\d{1,2})\s+(?P<month>[A-Za-zÀ-ÿ]+)\s+(?P<year>\d{4})\s*,\s*n\.\s*(?P<number>\d+)",
)


def normalise_id(raw: str) -> str:
    """The source id an identifier names: a URN, or ``YYYY/MM/DD/<codice redazionale>``.

    Accepts what a reviewer or the scout hands over: a bare URN, the portal's
    permalink (``…/uri-res/N2Ls?urn:nir:…``), a URN with a version or comma
    suffix (``!vig=2025-01-01``, ``~art1-com4``: both dropped, the adapter
    reads every version of the whole article), or the ELI id shared by
    normattiva.it and gazzettaufficiale.it (``eli/id/2024/12/31/24G00229/sg``).
    """
    value = raw.strip()
    found = URN_PATTERN.search(value.lower())
    if found:
        return found.group(0)
    eli = _ELI_ID.search(value)
    if eli:
        return f"{eli['y']}/{eli['m']}/{eli['d']}/{eli['code'].upper()}"
    msg = (
        f"Not a Normattiva id: {raw!r}. Expected a URN (urn:nir:stato:legge:2024-12-30;207, "
        "optionally ~art1) or the ELI id YYYY/MM/DD/<codice redazionale> (2024/12/31/24G00229)."
    )
    raise ValueError(msg)


def split_urn(source_id: str) -> tuple[str, str]:
    """``(act URN, part)``; part is ``~art11``, ``:1~art1`` or ''."""
    found = URN_PATTERN.fullmatch(source_id)
    if not found:
        return source_id, ""
    part = found.group("part") or ""
    return source_id[: len(source_id) - len(part)], part


def is_article_id(source_id: str) -> bool:
    """True for the id of one article (or annex part) of an act."""
    return bool(split_urn(source_id)[1])


def canonical_urn(kind: str, adopted: date, number: int | str) -> str:
    """The URN the open-data API accepts for an act.

    The API wants the authority ``stato`` and the act's type spelled out, for
    every act it holds: ``urn:nir:stato:decreto.del.presidente.della.repubblica:
    1986-12-22;917``. The portal's own links use shorter authority forms
    (``presidente.repubblica:decreto``), which the API refuses with code 1003.
    """
    slug = re.sub(r"[\s\-']+", ".", kind.strip().lower()).strip(".")
    return f"urn:nir:stato:{slug}:{adopted.isoformat()};{int(number)}"


def parse_description(text: str) -> tuple[str, date, int] | None:
    """«LEGGE 30 dicembre 2024, n. 207» → (type, date of the act, number)."""
    found = _DESCRIPTION.match(squash(text))
    if not found:
        return None
    month = MONTHS_IT.get(found["month"].lower())
    if month is None:
        return None
    return found["kind"].strip().upper(), date(int(found["year"]), month, int(found["day"])), int(found["number"])


def short_label(urn: str, kind: str, adopted: date, number: int) -> str:
    """How units of this act are cited: «TUIR», else «D.Lgs. 230/2021»."""
    known = KNOWN_ACTS.get(urn)
    if known:
        return known[0]
    abbreviation = ABBREVIATIONS.get(kind.upper(), kind.title())
    return f"{abbreviation} {number}/{adopted.year}"


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------


def parse_normattiva(payload: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
    """Parse archived Normattiva bytes into a parsed document IR."""
    if is_article_id(normalise_id(ref.source_id)):
        return _parse_article_bundle(payload, ref, snapshot)
    return _parse_act_page(payload, ref)


# ---------------------------------------------------------------------------
# The act's page: the article tree
# ---------------------------------------------------------------------------

_PAGE_TITLE = re.compile(r"<title>\s*(.*?)\s*-\s*Normattiva\s*</title>", re.S | re.I)
_PAGE_IDS = re.compile(
    r"atto\.dataPubblicazioneGazzetta=(\d{4}-\d{2}-\d{2})&(?:amp;)?atto\.codiceRedazionale=([0-9A-Za-z]+)"
)
_TREE_ITEM = re.compile(r"<li(?:\s+class=\"(?P<cls>[^\"]*)\")?[^>]*>(?P<body>.*?)(?=<li[\s>]|</ul>)", re.S)
_TREE_LINK = re.compile(r"showArticle\('(?P<href>/atto/caricaArticolo\?[^']*)'[^>]*>(?P<label>[^<]*)<", re.S)
_ARTICLE_LABEL = re.compile(
    r"^(?:art\.?\s*)?(?P<number>\d+)[\s\-]*(?P<suffix>[a-z][a-z ]*?)?\s*(?:\(commi\s+\d+\s*-\s*\d+\))?$"
)


@dataclass(slots=True)
class ActPage:
    """What an act's page states about the act: identity and article tree."""

    urn: str
    kind: str
    adopted: date
    number: int
    codice_redazionale: str | None
    data_gu: str | None
    subtitle: str
    entries: list[dict[str, Any]] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def read_act_page(payload: bytes) -> ActPage:
    """Read an act page's identity and tree. Raises on the portal's error page."""
    page = payload.decode("utf-8", errors="replace")
    title = _PAGE_TITLE.search(page)
    described = parse_description(html_lib.unescape(title.group(1))) if title else None
    if described is None:
        # The portal answers an unknown or expired request with a page titled
        # «Normattiva - Errore» and status 200.
        shown = squash(html_lib.unescape(title.group(1))) if title else "no <title>"
        msg = f"Not a Normattiva act page ({shown!r}): the act was not found, or the portal answered with an error page"
        raise ValueError(msg)
    kind, adopted, number = described
    ids = _PAGE_IDS.search(page)
    subtitle = re.search(r'id="titoloAtto".*?</div>\s*<h3[^>]*>(.*?)</h3>', page, re.S)
    act = ActPage(
        urn=canonical_urn(kind, adopted, number),
        kind=kind,
        adopted=adopted,
        number=number,
        data_gu=ids.group(1) if ids else None,
        codice_redazionale=ids.group(2).upper() if ids else None,
        subtitle=_clean_subtitle(html_lib.unescape(strip_tags(subtitle.group(1)))) if subtitle else "",
    )
    _read_tree(page, act)
    return act


def _read_tree(page: str, act: ActPage) -> None:
    """Fill ``act.entries`` from the page's ``<div id="albero">``.

    One entry per article or annex, in the act's order. The tree lists every
    version of an article (``orig.``, ``agg.1`` …, class ``agg-…``): those are
    skipped, the chain is read from the API by date. A long article shows as
    several ``(commi 1-100)`` pages; they are one article here.
    """
    start = page.find('id="albero"')
    if start < 0:
        return
    end = page.find('class="modal', start)
    tree = page[start : end if end > 0 else len(page)]
    by_id: dict[str, dict[str, Any]] = {}
    containers: list[str] = []
    annex_label = ""
    for item in _TREE_ITEM.finditer(tree):
        cls = item.group("cls") or ""
        body = item.group("body")
        if cls.startswith("agg-"):
            continue
        link = _TREE_LINK.search(body)
        if link is None:
            heading = unmark(squash(html_lib.unescape(strip_tags(body))))
            if cls.startswith("box_allegati"):
                annex_label = heading
                containers = []
            elif cls.startswith("condiv") and heading:
                containers = _container_trail(containers, heading)
            continue
        pairs = html_lib.unescape(link.group("href")).split("?", 1)[1].split("&")
        query = dict(pair.split("=", 1) for pair in pairs if "=" in pair)
        label = squash(html_lib.unescape(link.group("label")))
        flag = query.get("art.flagTipoArticolo", "0")
        entry = _tree_entry(act.urn, label, flag, query, annex_label, containers)
        if entry is None:
            # A label the URN grammar cannot express («2 bis.1»): said, not hidden.
            act.skipped.append(label)
            continue
        if entry.pop("skip", False):
            act.skipped.append(entry["title"])
            continue
        held = by_id.get(entry["source_id"])
        if held is None:
            by_id[entry["source_id"]] = entry
        elif entry["pages"] > held["pages"]:
            held["pages"] = entry["pages"]
        elif held["flag"] == "-1" and flag == "0":
            # The approving decree's own «Art. 1» and article 1 of the text it
            # approves share a URN; the API serves the approved text's.
            by_id[entry["source_id"]] = entry
    act.entries = list(by_id.values())
    # Two annexes may carry one label («Tabella», «Tabella»), and a citation is
    # a key: the loader matches a unit by it. Each article is loaded from its
    # own document, so the names are made unique here, where all are in view.
    names = UniqueCitations()
    for ordinal, entry in enumerate(act.entries, start=1):
        entry["ordinal"] = ordinal
        if entry["annex"] and "~art" in entry["source_id"] and entry["title"] == entry["annex"]:
            entry["annex"] = entry["title"] = names.claim(entry["annex"])


def _tree_entry(
    urn: str, label: str, flag: str, query: dict[str, str], annex_label: str, containers: list[str]
) -> dict[str, Any] | None:
    """One tree link as a child reference, or None for a link we cannot address."""
    found = _ARTICLE_LABEL.match(label.lower())
    page_no = int(query.get("art.progressivo") or 0)
    if flag not in {"0", "-1"}:
        # An annex: flagTipoArticolo is its ordinal. A code approved by decree
        # is filed as an annex whose parts are its articles (the 2026 income
        # tax code: «Testo unico imposte sui redditi», links «art. 1» …);
        # otherwise the annex is one part, labelled like its box.
        title = annex_label or label
        if found is None and label and annex_label and label != annex_label:
            title = f"{annex_label}, {label}"  # an annex of the annexed text: «…, Allegato D»
        if found is not None and label != annex_label:
            suffix = (found["suffix"] or "").replace(" ", "")
            return {
                "source_id": f"{urn}:{flag}~art{found['number']}{suffix}",
                "source_type": "article",
                "title": f"{title}, art. {_display_number(found['number'], suffix)}",
                "annex": annex_label or f"allegato {flag}",
                "annex_article": True,
                "flag": flag,
                "pages": max(page_no, 1),
                "containers": list(containers),
            }
        return {
            "source_id": f"{urn}:{flag}~art{query.get('art.idArticolo', '1')}",
            "source_type": "article",
            "title": title,
            "annex": title,
            "flag": flag,
            "pages": 1,
            "containers": [],
            "skip": bool(SKIPPED_ANNEXES.match(title)),
        }
    if found is None:
        return None
    suffix = (found["suffix"] or "").replace(" ", "")
    return {
        "source_id": f"{urn}~art{found['number']}{suffix}",
        "source_type": "article",
        "title": f"art. {_display_number(found['number'], suffix)}",
        "annex": None,
        "flag": flag,
        "pages": max(page_no, 1),
        "containers": list(containers),
    }


_CONTAINER_WORDS = ("parte", "libro", "titolo", "capo", "sezione")
_CONTAINER_SPLIT = re.compile(r"\s+(?=(?:PARTE|LIBRO|TITOLO|CAPO|SEZIONE)\s+[IVXLCDM\d]+\b)", re.IGNORECASE)


def _container_rank(heading: str) -> int:
    first = heading.split(" ", 1)[0].lower().rstrip(":")
    return _CONTAINER_WORDS.index(first) if first in _CONTAINER_WORDS else len(_CONTAINER_WORDS)


def _container_trail(open_trail: list[str], heading: str) -> list[str]:
    """The headings above an article after a new tree heading.

    The tree prints «TITOLO I … Capo I …» in one heading when a title opens and
    «Capo II …» alone afterwards: each level replaces the open trail from its
    own rank down.
    """
    trail = list(open_trail)
    for level in _CONTAINER_SPLIT.split(heading):
        rank = _container_rank(level)
        trail = [old for old in trail if _container_rank(old) < rank]
        trail.append(level)
    return trail


def _parse_act_page(payload: bytes, ref: SourceRef) -> ParsedDoc:
    """Expose an act's articles and annexes as the next fetch generation."""
    act = read_act_page(payload)
    shared = {
        "codice_redazionale": act.codice_redazionale,
        "data_gu": act.data_gu,
    }
    child_refs = [{**entry, **shared} for entry in act.entries]
    return ParsedDoc(
        ref=ref,
        metadata={
            "child_refs": child_refs,
            "urn": act.urn,
            "codice_redazionale": act.codice_redazionale,
            "data_gu": act.data_gu,
            "articles": len(child_refs),
            "skipped_annexes": act.skipped,
        },
    )


# ---------------------------------------------------------------------------
# One article's version chain (the API bundle)
# ---------------------------------------------------------------------------


def read_bundle(payload: bytes) -> dict[str, Any]:
    """Decode an article bundle written by ``fetcher.fetch_article``."""
    bundle = json.loads(payload.decode("utf-8"))
    if not isinstance(bundle, dict) or "responses" not in bundle:
        msg = "Not a Normattiva article bundle (no 'responses')"
        raise ValueError(msg)
    return bundle


def select_document(body: Any, data_gu: str | None = None) -> dict[str, Any] | None:
    """The act's entry in one API answer.

    A URN can name two documents: a budget law and its «Ripubblicazione …
    corredato delle relative note» share type, date and number. The API then
    answers with ``lista`` instead of ``atto``; the act is the entry published
    on the expected Gazzetta date, else the one that is not a republication.
    """
    data = (body or {}).get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        return None
    if data.get("atto"):
        return data["atto"]
    candidates = [item for item in data.get("lista") or [] if isinstance(item, dict)]
    if not candidates:
        return None
    if data_gu:
        for item in candidates:
            if _gazette_date(item) == data_gu:
                return item
    originals = [item for item in candidates if not squash(item.get("sottoTitolo") or "").startswith("Ripubblicazione")]
    return (originals or candidates)[0]


def version_end(document: dict[str, Any]) -> date | None:
    """Last day a version is in force (inclusive), None when open-ended."""
    return _api_date(document.get("articoloDataFineVigenza"))


def _gazette_date(document: dict[str, Any]) -> str | None:
    try:
        return date(int(document["annoGU"]), int(document["meseGU"]), int(document["giornoGU"])).isoformat()
    except (KeyError, TypeError, ValueError):
        return None


def _api_date(value: Any) -> date | None:
    """``20250101`` → date; the sentinels (``0``, ``99999999``) and junk → None."""
    text = str(value or "").strip()
    if len(text) != 8 or text == OPEN_ENDED or not text.isdigit():
        return None
    try:
        return date(int(text[:4]), int(text[4:6]), int(text[6:]))
    except ValueError:
        return None


@dataclass(slots=True)
class _Version:
    """One dated version of an article, rendered."""

    start: date
    end: date | None  # inclusive
    rendered: Rendered
    html: str


def _parse_article_bundle(payload: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc:
    """Turn one article's version chain into its unit(s) and dated versions."""
    bundle = read_bundle(payload)
    data_gu = ref.metadata.get("data_gu")
    documents = [
        document
        for response in bundle["responses"]
        if response.get("status") == 200 and (document := select_document(response.get("body"), data_gu))
    ]
    versions: dict[date, _Version] = {}
    for document in documents:
        start = _api_date(document.get("articoloDataInizioVigenza"))
        if start is None:
            # «Art. 16 ter NON ANCORA ESISTENTE O VIGENTE»: asked for a date
            # before the article existed. Its end date told the walk where the
            # first real version starts; it is not a version.
            continue
        article_html = document.get("articoloHtml") or ""
        versions[start] = _Version(
            start=start,
            end=version_end(document),
            rendered=render_article(article_html),
            html=article_html,
        )
    if not documents or not versions:
        return ParsedDoc(ref=ref, metadata={"not_found": True, "requests": len(bundle["responses"])})

    act_urn, part = split_urn(normalise_id(ref.source_id))
    instrument = _instrument(documents[0], ref, act_urn)
    short = short_label(instrument.national_id or act_urn, *_identity(documents[0]))
    chain = [versions[start] for start in sorted(versions)]
    units = _units(chain, ref, instrument.national_id or act_urn, part, short, snapshot)
    instrument.units = units
    return ParsedDoc(
        ref=ref,
        instruments=[instrument] if units else [],
        metadata={"versions": len(chain), "units": len(units), "requests": len(bundle["responses"])},
    )


def _identity(document: dict[str, Any]) -> tuple[str, date, int]:
    """(type, date of the act, number) from an API answer."""
    kind = squash(document.get("tipoProvvedimentoDescrizione") or "")
    adopted = date(
        int(document["annoProvvedimento"]), int(document["meseProvvedimento"]), int(document["giornoProvvedimento"])
    )
    return kind.upper(), adopted, int(document["numeroProvvedimento"])


def _instrument(document: dict[str, Any], ref: SourceRef, act_urn: str) -> InstrumentIR:
    """The instrument row, from any one of the act's API answers."""
    kind, adopted, number = _identity(document)
    urn = canonical_urn(kind, adopted, number)
    data_gu = ref.metadata.get("data_gu") or _gazette_date(document)
    codice = ref.metadata.get("codice_redazionale") or _codice_in(document.get("sottoTitolo") or "")
    eli_id = f"{data_gu.replace('-', '/')}/{codice}" if data_gu and codice else None
    description = squash(document.get("titolo") or "") or f"{kind} {adopted.isoformat()}, n. {number}"
    subtitle = _clean_subtitle(document.get("sottoTitolo") or "")
    metadata = {
        "urn": urn,
        "requested_urn": act_urn if act_urn != urn else None,
        "codice_redazionale": codice,
        "data_gu": data_gu,
        "numero_gu": document.get("numeroGU"),
        "eli_id": eli_id,
        "normattiva_url": f"{PORTAL}/uri-res/N2Ls?{urn}",
    }
    return InstrumentIR(
        jurisdiction=ref.jurisdiction,
        source_code=ref.source_code,
        instrument_type=path_token(kind),
        national_id=urn,
        eli=f"{PORTAL}/eli/id/{eli_id}/CONSOLIDATED" if eli_id else None,
        title={"it": f"{description}. {subtitle}".strip() if subtitle else description},
        adoption_date=adopted,
        publication_date=date.fromisoformat(data_gu) if data_gu else None,
        metadata={key: value for key, value in metadata.items() if value is not None},
    )


def _codice_in(subtitle: str) -> str | None:
    """The codice redazionale some subtitles end with: «… 2025-2027. (24G00229)»."""
    found = re.search(r"\((\d{2,3}[A-Z]\d{4,5})\)\s*$", subtitle.strip())
    return found.group(1) if found else None


def _clean_subtitle(subtitle: str) -> str:
    """An act's subject on one line, without the trailing codice redazionale."""
    return re.sub(r"\s*\(\d{2,3}[A-Z]\d{4,5}\)\s*$", "", squash(subtitle))


def _units(chain: list[_Version], ref: SourceRef, urn: str, part: str, short: str, snapshot: Snapshot) -> list[UnitIR]:
    """The unit(s) of one article: the article itself, or its commi when it is paged."""
    found = _PART.match(part)
    annex = found["annex"] if found else None
    number = _display_number(found["number"], found["suffix"]) if found else part
    ordinal = int(ref.metadata.get("ordinal") or 0)
    containers = [text for text in ref.metadata.get("containers") or [] if text]
    base_metadata: dict[str, Any] = {"containers": containers} if containers else {}

    annexed_article = annex is not None and (
        bool(ref.metadata.get("annex_article")) or any(version.rendered.is_article() for version in chain)
    )
    if annexed_article:
        # An article of a text annexed to the act that approves it (a code, a
        # testo unico). The approving act has an article 1 of its own, so the
        # annex is part of the citation: a known code's label, else its ordinal
        # (never the name the tree gives it, which a direct fetch does not know).
        known = KNOWN_ACTS.get(f"{urn}:{annex}")
        citation = f"{known[0]} art. {number}" if known else f"{short} allegato {annex} art. {number}"
        path = f"all_{annex}.art_{path_token(number)}"
        unit_type = "articolo"
        if ref.metadata.get("annex"):
            base_metadata = {**base_metadata, "annex": squash(ref.metadata["annex"])}
    elif annex is not None:
        # The tree names the part («Allegato 1», «…, Allegato D»); without it the part is numbered.
        named = squash(ref.metadata.get("annex") or "")
        label = named or f"Allegato {annex}"
        citation = f"{short} {_lower_first(label)}" + (f", parte {number}" if number != "1" and not named else "")
        path = f"all_{annex}" + (f".parte_{path_token(number)}" if number != "1" else "")
        chain = [version for version in chain if len(version.rendered.text()) <= MAX_ANNEX_CHARS]
        unit_type = "allegato"
    else:
        citation = f"{short} art. {number}"
        path = f"art_{path_token(number)}"
        unit_type = "articolo"
    national_id = f"{urn}{part}"

    if (annex is None or annexed_article) and any(version.rendered.is_paged() for version in chain):
        return _comma_units(chain, ref, national_id, citation, path, ordinal, base_metadata, snapshot)

    versions = [
        VersionIR(
            valid_from=version.start,
            valid_to=_exclusive(version.end),
            status=_status(version.rendered.is_repealed()),
            source_version_id=f"{national_id}@{version.start:%Y%m%d}",
            citation_label=citation,
            fetch_snapshot_id=snapshot.id,
            texts=[TextIR(lang="it", content=text, content_html=version.html or None)],
        )
        for version in chain
        if (text := version.rendered.text())
    ]
    if not versions:
        return []
    return [
        UnitIR(
            unit_type=unit_type,
            path=path,
            citation=citation,
            ordinal=ordinal,
            national_id=national_id,
            metadata=base_metadata,
            versions=versions,
        )
    ]


def _comma_units(
    chain: list[_Version],
    ref: SourceRef,
    national_id: str,
    citation: str,
    path: str,
    ordinal: int,
    base_metadata: dict[str, Any],
    snapshot: Snapshot,
) -> list[UnitIR]:
    """One unit per comma of a paged article, each with its own dated versions.

    The API dates the *article*: a budget law's article 1 gets a new version
    whenever any of its 900 commi changes. A comma's own version runs over
    every consecutive article version in which its text is the same, so an
    untouched comma is one version, not thirty.

    The open-data API serves the first page only (commi 1 to 100) whatever the
    date asked. ``pages`` in the unit metadata says how many the article has;
    see the analysis document for the route to the others.
    """
    pages = int(ref.metadata.get("pages") or 0)
    holder_metadata = {
        **base_metadata,
        "paged_article": True,
        "pages": pages or None,
        "commi_held": f"1-{PAGE_COMMI}",
        "truncated": pages != 1,
    }
    holder = UnitIR(
        unit_type="articolo",
        path=path,
        citation=citation,
        ordinal=ordinal,
        national_id=national_id,
        is_container=True,
        metadata={key: value for key, value in holder_metadata.items() if value is not None},
    )
    labels = sorted({label for version in chain for label in version.rendered.commi()}, key=_comma_order)
    citations = UniqueCitations()
    units = [holder]
    for position, label in enumerate(labels, start=1):
        comma_citation = citations.claim(f"{citation}, comma {label}")
        comma_id = f"{national_id}-com{label.replace('-', '')}"
        versions = _comma_versions(chain, label, comma_id, comma_citation, snapshot)
        if not versions:
            continue
        units.append(
            UnitIR(
                unit_type="comma",
                path=f"{path}.com_{path_token(label)}",
                citation=comma_citation,
                ordinal=position,
                parent_path=path,
                national_id=comma_id,
                metadata=base_metadata,
                versions=versions,
            )
        )
    return units


def _comma_versions(
    chain: list[_Version], label: str, comma_id: str, citation: str, snapshot: Snapshot
) -> list[VersionIR]:
    """The dated versions of one comma: runs of article versions with the same text."""
    runs: list[tuple[date, date | None, str]] = []  # (start, inclusive end, text)
    for version in chain:
        text = version.rendered.comma_text(label)
        if not text:
            continue
        contiguous = bool(runs) and runs[-1][1] is not None and runs[-1][1] + timedelta(days=1) == version.start
        if contiguous and runs[-1][2] == text:
            runs[-1] = (runs[-1][0], version.end, text)
        else:
            runs.append((version.start, version.end, text))
    return [
        VersionIR(
            valid_from=start,
            valid_to=_exclusive(end),
            status=_status(is_repeal_stub(text)),
            source_version_id=f"{comma_id}@{start:%Y%m%d}",
            citation_label=citation,
            fetch_snapshot_id=snapshot.id,
            texts=[TextIR(lang="it", content=text)],
        )
        for start, end, text in runs
    ]


# The Latin ordinals Italian drafting numbers inserted commi and articles with.
_LATIN = [
    "bis",
    "ter",
    "quater",
    "quinquies",
    "sexies",
    "septies",
    "octies",
    "novies",
    "decies",
    "undecies",
    "duodecies",
    "terdecies",
    "quaterdecies",
    "quinquiesdecies",
    "sexiesdecies",
    "septiesdecies",
    "duodevicies",
    "undevicies",
    "vicies",
]


def _comma_order(label: str) -> tuple[int, int, str]:
    """Sort key putting «5-bis» after «5» and before «6», whenever it was inserted."""
    number, _, suffix = label.partition("-")
    word = suffix.split(".", 1)[0]
    rank = _LATIN.index(word) + 1 if word in _LATIN else (len(_LATIN) + 1 if word else 0)
    return int(number), rank, suffix


def _exclusive(end: date | None) -> date | None:
    """The API's last day in force → the exclusive upper bound the schema stores."""
    return end + timedelta(days=1) if end is not None else None


def _status(repealed: bool) -> VersionStatus:
    return VersionStatus.REPEALED if repealed else VersionStatus.IN_FORCE


def _display_number(number: str, suffix: str) -> str:
    """``16`` + ``ter`` → «16-ter», the way the act prints it."""
    return f"{number}-{suffix}" if suffix else number


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]
