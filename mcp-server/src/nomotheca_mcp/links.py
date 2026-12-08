"""The public web page of a legal text, for a reader to open.

The URL a text was fetched from is often an API call, an XML file or a path on
someone's disk, so the page is built from the ids each ingest adapter stores.
Only columns the search-only login may read are used (``nomos_search`` has no
right on ``sources`` or ``fetch_snapshots``). Where the portal serves past
versions, the link names the version quoted. No rule, no link: ``None`` is
better than a page that may show another text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

LEGIFRANCE = "https://www.legifrance.gouv.fr"
BOE = "https://www.boe.es/buscar"
WETTEN = "https://wetten.overheid.nl"

#: The columns `TextIds` is read from, over the aliases i, u and v of search.py.
TEXT_IDS_SQL = """jsonb_build_object(
           'instrument_type', i.instrument_type, 'trust_class', i.source_trust_class,
           'act_id', i.national_id, 'act_eli', i.eli, 'act_metadata', i.metadata,
           'unit_id', u.national_id,
           'version_id', v.source_version_id, 'version_eli', v.eli_version,
           'version_metadata', v.metadata, 'amendment_note', v.amendment_note,
           'valid_from', lower(v.validity), 'valid_to', upper(v.validity))"""


@dataclass(frozen=True, slots=True)
class TextIds:
    """What the database says identifies one version of one provision."""

    instrument_type: str = ""
    trust_class: str = "evidence"
    act_id: str | None = None
    act_eli: str | None = None
    act_metadata: dict[str, Any] = field(default_factory=dict)
    unit_id: str | None = None
    version_id: str | None = None
    version_eli: str | None = None
    version_metadata: dict[str, Any] = field(default_factory=dict)
    amendment_note: dict[str, Any] = field(default_factory=dict)
    valid_from: str | None = None
    valid_to: str | None = None  # exclusive, as in the database


def public_url(ids: TextIds) -> str | None:
    """The official page showing this text, or None when none is known."""
    if ids.trust_class == "context":
        return None
    act = ids.act_id or ""
    if ids.act_metadata.get("contributed"):
        return _contributed(ids)
    if act.startswith(("LEGITEXT", "JORFTEXT", "KALITEXT")):
        return _legifrance(ids)
    if re.fullmatch(r"[A-Z]+-[A-Za-z]-\d{4}-\d+", act):
        return _boe(ids)
    if act.startswith("BWBR"):
        return _wetten(ids)
    if ids.act_metadata.get("dokumento_id"):
        return _etar(ids)
    if act.startswith("urn:nir:"):
        return _normattiva(ids)
    if act_page := ids.version_metadata.get("globaal_id"):  # Estonia: one id per consolidated text
        return f"https://www.riigiteataja.ee/akt/{act_page}"
    # Staatscourant and Finlex store the page itself; Ireland mints a page per section as its ELI.
    page = ids.act_metadata.get("portal_url") or ids.act_metadata.get("finlex_url")
    return _web(page) or _web(ids.version_eli) or _web(ids.act_eli)


def _web(url: str | None) -> str | None:
    """The URL if a browser can open it: not a file path, not an id with a stray space (a misread section number)."""
    return url if url and re.fullmatch(r"https?://\S+", url) else None


def _contributed(ids: TextIds) -> str | None:
    """A document added from a URL: its version id is ``<url>@<content hash>``. An uploaded file has no page."""
    return _web((ids.version_id or "").rpartition("@")[0]) or _web(ids.act_id)


def _legifrance(ids: TextIds) -> str | None:
    """Légifrance gives each version of an article its own id, so the page is the version quoted."""
    article = ids.version_id or ""
    if article.startswith("LEGIARTI"):
        return f"{LEGIFRANCE}/{'codes' if ids.instrument_type == 'code' else 'loda'}/article_lc/{article}"
    if article.startswith("JORFARTI"):
        return f"{LEGIFRANCE}/jorf/article_jo/{article}"
    if article.startswith("KALIARTI"):
        return f"{LEGIFRANCE}/conv_coll/article/{article}"
    return None


def _boe(ids: TextIds) -> str:
    """The consolidated act at the version quoted, opened on the article; else the act as published.

    ``p`` is the day the amendment was *published*. Given the day it took
    effect, BOE shows today's text without a word; the stored ``eli_version``
    ends in that day, so it is not used.
    """
    if ids.act_metadata.get("boe_source") == "diario":
        return f"{BOE}/doc.php?id={ids.act_id}"
    published = ids.amendment_note.get("fecha_publicacion")
    version = f"&p={published}&tn=1" if published else ""
    block = (ids.unit_id or "").partition("/")[2]
    return f"{BOE}/act.php?id={ids.act_id}{version}" + (f"#{quote(block)}" if block else "")


def _wetten(ids: TextIds) -> str:
    """The act on a day the version quoted was in force, opened on the article (a Juriconnect reference)."""
    if ids.valid_to:
        day = (date.fromisoformat(ids.valid_to) - timedelta(days=1)).isoformat()
    else:  # still in force: the consolidation we hold, unless the version starts after it
        held = re.search(r"\d{4}-\d{2}-\d{2}$", ids.act_metadata.get("wetten_url") or "")
        day = max(held.group(0) if held else "", ids.valid_from or "")
    article = (ids.unit_id or "").removeprefix(f"{ids.act_id}-")
    if day and re.fullmatch(r"\d[\w.:]*", article):
        return f"{WETTEN}/jci1.3:c:{ids.act_id}&artikel={article}&g={day}&z={day}"
    return f"{WETTEN}/{ids.act_id}" + (f"/{day}" if day else "")


def _etar(ids: TextIds) -> str:
    """The consolidated edition quoted: the version id is ``<act>/<edition>/<section>``, ``orig`` as adopted."""
    act = ids.act_metadata["dokumento_id"]
    parts = (ids.version_id or "").split("/")
    edition = parts[1] if len(parts) > 2 and parts[0] == act and parts[1] != "orig" else None
    return f"https://www.e-tar.lt/portal/lt/legalAct/{act}" + (f"/{edition}" if edition else "")


def _normattiva(ids: TextIds) -> str:
    """The article's permalink, in the wording in force from the version's first day."""
    vigenza = f"!vig={ids.valid_from}" if ids.valid_from else ""
    return f"https://www.normattiva.it/uri-res/N2Ls?{ids.unit_id or ids.act_id}{vigenza}"
