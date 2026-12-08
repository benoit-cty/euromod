"""The public page of a text (links.py), one case per portal, with ids as the adapters store them."""

from __future__ import annotations

import pytest
from nomotheca_mcp.links import TextIds, public_url
from nomotheca_mcp.search import _SEARCH_SQL

IRPF = {"act_id": "BOE-A-2006-20764", "unit_id": "BOE-A-2006-20764/a63"}
WET_IB = {
    "act_id": "BWBR0011353",
    "act_metadata": {"wetten_url": "https://wetten.overheid.nl/BWBR0011353/2026-02-21"},
}
GPM = {"act_id": "IX-1007", "act_metadata": {"dokumento_id": "TAR.C677663D2202"}}
TAR = "https://www.e-tar.lt/portal/lt/legalAct/TAR.C677663D2202"
ISB = "https://www.irishstatutebook.ie/eli"
LRC = "https://revisedacts.lawreform.ie/eli/2012/act/52"
TUIR = "urn:nir:presidente.repubblica:decreto:1986-12-22;917"
UNEDIC = "https://www.unedic.org/storage/uploads/circulaire.pdf"


@pytest.mark.parametrize(
    ("ids", "expected"),
    [
        pytest.param(
            {"act_id": "LEGITEXT000006069577", "instrument_type": "code", "version_id": "LEGIARTI000051200000"},
            "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000051200000",
            id="fr-code",
        ),
        pytest.param(
            {"act_id": "JORFTEXT000038396885", "instrument_type": "decret", "version_id": "LEGIARTI000047569978"},
            "https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000047569978",
            id="fr-consolidated-decree",
        ),
        pytest.param(
            {"act_id": "JORFTEXT000036339197", "instrument_type": "loi", "version_id": "JORFARTI000036339322"},
            "https://www.legifrance.gouv.fr/jorf/article_jo/JORFARTI000036339322",
            id="fr-journal-officiel",
        ),
        pytest.param(
            {"act_id": "KALITEXT000043145809", "version_id": "KALIARTI000043145816"},
            "https://www.legifrance.gouv.fr/conv_coll/article/KALIARTI000043145816",
            id="fr-collective-agreement",
        ),
        pytest.param(
            # p is the publication day (28 Nov 2014), not the day in force the stored ELI ends in
            IRPF
            | {
                "amendment_note": {"fecha_publicacion": "20141128"},
                "version_eli": "https://www.boe.es/eli/es/l/2006/11/28/35/con/20150101",
                "valid_from": "2015-01-01",
            },
            "https://www.boe.es/buscar/act.php?id=BOE-A-2006-20764&p=20141128&tn=1#a63",
            id="es-consolidated",
        ),
        pytest.param(
            {
                "act_id": "DOGV-r-2025-90320",
                "unit_id": "DOGV-r-2025-90320/titulo_iii.articulo_56",
                "act_metadata": {"boe_source": "diario"},
            },
            "https://www.boe.es/buscar/doc.php?id=DOGV-r-2025-90320",
            id="es-as-published",
        ),
        pytest.param(
            {
                "act_id": "2026/act/9",
                "act_eli": f"{ISB}/2026/act/9",
                "version_eli": f"{ISB}/2026/act/9/section/62/enacted/en/html",
            },
            f"{ISB}/2026/act/9/section/62/enacted/en/html",
            id="ie-section",
        ),
        pytest.param(
            {"version_eli": f"{LRC}/section/17 17/revised/en/html", "act_eli": f"{LRC}/revised/en/html"},
            f"{LRC}/revised/en/html",
            id="ie-misread-section-number",
        ),
        pytest.param(
            GPM | {"version_id": "TAR.C677663D2202/RhdBlVKPJQ/str_6"}, f"{TAR}/RhdBlVKPJQ", id="lt-consolidated-edition"
        ),
        pytest.param(GPM | {"version_id": "TAR.C677663D2202/orig/str_6"}, TAR, id="lt-as-adopted"),
        pytest.param(
            WET_IB | {"unit_id": "BWBR0011353-2.10", "valid_from": "2024-01-01", "valid_to": "2025-01-01"},
            "https://wetten.overheid.nl/jci1.3:c:BWBR0011353&artikel=2.10&g=2024-12-31&z=2024-12-31",
            id="nl-past-version",
        ),
        pytest.param(
            WET_IB | {"unit_id": "BWBR0011353-2.10", "valid_from": "2026-01-01"},
            "https://wetten.overheid.nl/jci1.3:c:BWBR0011353&artikel=2.10&g=2026-02-21&z=2026-02-21",
            id="nl-in-force",
        ),
        pytest.param(
            WET_IB | {"unit_id": "BWBR0011353-bijlage-1", "valid_from": "2026-01-01"},
            "https://wetten.overheid.nl/BWBR0011353/2026-02-21",
            id="nl-annex",
        ),
        pytest.param(
            {
                "act_id": "stcrt-2025-17636",
                "act_metadata": {"portal_url": "https://zoek.officielebekendmakingen.nl/stcrt-2025-17636.html"},
            },
            "https://zoek.officielebekendmakingen.nl/stcrt-2025-17636.html",
            id="nl-staatscourant",
        ),
        pytest.param(
            {"act_id": "tt-123", "version_metadata": {"globaal_id": "120122024005"}},
            "https://www.riigiteataja.ee/akt/120122024005",
            id="ee",
        ),
        pytest.param(
            {"act_metadata": {"finlex_url": "https://www.finlex.fi/fi/lainsaadanto/1992/1535"}},
            "https://www.finlex.fi/fi/lainsaadanto/1992/1535",
            id="fi",
        ),
        pytest.param(
            {"act_id": TUIR, "unit_id": f"{TUIR}~art13", "valid_from": "2025-01-01"},
            f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}~art13!vig=2025-01-01",
            id="it",
        ),
        pytest.param(
            {"act_id": UNEDIC, "act_metadata": {"contributed": True}, "version_id": f"{UNEDIC}@7c983b16786f0ff8"},
            UNEDIC,
            id="document-from-the-web",
        ),
    ],
)
def test_the_page_of_a_text(ids: dict, expected: str) -> None:
    assert public_url(TextIds(**ids)) == expected


def test_an_uploaded_file_has_no_link_and_its_path_is_not_shown() -> None:
    ids = TextIds(
        act_id="file:6e25",
        act_metadata={"contributed": True, "origin": "file:///home/someone/accord.pdf"},
        version_id="file:6e25@6e25a1091d76a9b6",
    )
    assert public_url(ids) is None


def test_a_country_report_has_no_link() -> None:
    assert public_url(TextIds(act_id="CR-FR-Y16", trust_class="context", act_eli="https://example.org")) is None


def test_the_link_needs_no_table_a_search_only_login_cannot_read() -> None:
    """nomos_search has no right on these (Nomergon-worker/db/search_role_grants.sql)."""
    assert "fetch_snapshots" not in _SEARCH_SQL
    assert "sources" not in _SEARCH_SQL
