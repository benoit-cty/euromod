"""The eISB Legislation Directory: relations per S.I., dates kept as the page states them (no network)."""

from __future__ import annotations

from nomotheca_ingest.core.ir import SourceRef
from nomotheca_ingest.countries.ie.adapter import IeAdapter
from nomotheca_ingest.countries.ie.directory import directory_id, directory_url, parse_directory

# Trimmed from /eli/isbc/si2011_651-700.html (S.I. No. 658 of 2011, the USC Regulations),
# plus a dated revocation and an Act as the actor in the shape the 2007 pages use.
PAGE = """
<p>Updated to 11 November 2026</p>
<table>
<tr><td valign="top"><a name="a657_2011"> </a>657</td><td valign="top"><b><a href="/../2011/en/si/0657.html"> Welfare of Greyhounds Act 2011 (Commencement) Order 2011</a></b></td>
<td valign="top">Not affected</td><td valign="top">&nbsp;</td></tr>
<tr><td align="left" valign="top"><a name="a658_2011" id="a658_2011"> </a>658</td>
<td valign="top"><i><a href="/../2011/en/si/0658.html"> Universal Social Charge Regulations 2011</a></i></td>
<td valign="top">Revoked</td>
<td valign="top"><a href="http://www.irishstatutebook.ie/2018/en/si/0510.html">S.I. No. 510 of 2018</a>, regs. 1(2), 30</td></tr>
<tr><td>&nbsp;</td><td>&nbsp;</td><td valign="top">Reg. 15(2) substituted</td>
<td valign="top"><a href="http://www.irishstatutebook.ie/2017/en/si/0624.html">S.I. No. 624 of 2017</a>, reg. 2</td></tr>
<tr><td>&nbsp;</td><td>&nbsp;</td><td valign="top">&nbsp;</td>
<td valign="top"><a href="http://www.irishstatutebook.ie/2016/en/si/0654.html">S.I. No. 654 of 2016</a>, reg. 2</td></tr>
<tr><td>&nbsp;</td><td>&nbsp;</td><td valign="top">Art. 17(3) deleted</td>
<td valign="top"><a href="http://www.irishstatutebook.ie/2015/en/si/0619.html">S.I. No. 619 of 2015</a>, reg. 2(a)(iii)</td></tr>
<tr><td valign="top">659</td><td valign="top"><i><a href="/../2011/en/si/0659.html"> Some Order 2011</a></i></td>
<td valign="top">Revoked on 31 January 2026</td>
<td valign="top"><a href="http://www.irishstatutebook.ie/2014/en/act/pub/0029/index.html">29/2014</a>, s. 5</td></tr>
<tr><td valign="top">660</td><td valign="top"><i>Another Order 2011</i></td>
<td valign="top">Revoked with savers</td>
<td valign="top"><a href="http://www.irishstatutebook.ie/2019/en/si/0012.html">S.I. No. 12 of 2019</a>, reg. 9</td></tr>
</table>
"""


def _doc():
    ref = SourceRef(
        jurisdiction="IE", source_code="IE-EISB", source_id="isbc/si2011_651-700", source_type="status_page"
    )
    return parse_directory(PAGE.encode(), ref)


def test_an_si_is_listed_on_its_page_of_fifty():
    assert directory_id("2011/si/658") == "isbc/si2011_651-700"
    assert directory_id("2019/si/152") == "isbc/si2019_151-200"
    assert directory_id("2019/si/150") == "isbc/si2019_101-150"
    assert directory_id("2007/act/5") is None
    assert directory_url("isbc/si2011_651-700") == "https://www.irishstatutebook.ie/eli/isbc/si2011_651-700.html"


def test_a_revocation_names_its_repealer_and_no_date_it_does_not_state():
    doc = _doc()
    (revoked,) = [r for r in doc.relations if r.to_ref == "2011/si/658" and r.relation_type == "repeals"]
    assert revoked.from_ref == "2018/si/510"
    assert revoked.metadata["on"] is None  # core.status dates it by the repealer's commencement
    assert revoked.metadata["by_provision"] == "regs. 1(2), 30"
    assert revoked.metadata["updated_to"] == "2026-11-11"
    assert doc.instruments == []


def test_provision_effects_carry_down_blank_rows_and_name_the_unit():
    amends = [r for r in _doc().relations if r.to_ref == "2011/si/658" and r.relation_type == "amends"]
    assert [(r.from_ref, r.metadata["provision"], r.metadata["verb"], r.to_unit) for r in amends] == [
        ("2017/si/624", "Reg. 15(2)", "substituted", "2011/si/658/reg_15"),
        ("2016/si/654", "Reg. 15(2)", "substituted", "2011/si/658/reg_15"),  # blank effect cell: same as the row above
        ("2015/si/619", "Art. 17(3)", "deleted", "2011/si/658/reg_17"),  # an article is a reg_<n> unit too
    ]


def test_a_stated_date_an_act_as_actor_and_a_saver():
    relations = {r.to_ref: r for r in _doc().relations if r.relation_type == "repeals"}
    dated = relations["2011/si/659"]
    assert dated.from_ref == "2014/act/29"
    assert dated.metadata["on"] == "2026-01-31"
    assert relations["2011/si/660"].metadata["saver"] is True
    assert "2011/si/657" not in {r.to_ref for r in _doc().relations}  # «Not affected»


def test_the_adapter_reads_each_page_once_and_only_for_statutory_instruments():
    refs = IeAdapter().status_refs(["2011/si/658", "2011/si/659", "2019/si/152", "2005/act/26"])
    assert [r.source_id for r in refs] == ["isbc/si2011_651-700", "isbc/si2019_151-200"]
    assert {r.source_type for r in refs} == {"status_page"}
