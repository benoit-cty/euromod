"""Which section a quoted amending provision states (amendments.amended_section), no database."""

from __future__ import annotations

from nomoscope_workflow.amendments import amended_section

# Finance Act 2011 s. 3 inserts Part 18D; the quote sits in the inserted section 531AM.
INSERTED = (
    "3. The Principal Act is amended by inserting the following after Part 18C:\n"
    "“531AL. In this Part — ...\n"
    "531AM. (1) Universal social charge shall not be payable for a tax year by an individual who proves "
    "to the satisfaction of the Revenue Commissioners that his or her aggregate income does not exceed €4,004."
)
# Finance Act 2024 s. 5: a substitution in one named section.
SUBSTITUTED = (
    "Section 5. Amendment of section 473B of Principal Act (rent tax credit)\n"
    "5. (1) Section 473B of the Principal Act is amended— (a) in subsection (1), in the definition of "
    "“specified amount”— (i) in paragraph (a), by the substitution of “€10,000” for “€5,000”"
)
# Finance Act 2015 s. 2 amends two sections; the €13,000 is in the first one.
TWO_SECTIONS = (
    "2. Part 18D of the Principal Act is amended— (a) in section 531AM— (i) in subsection (2), by substituting "
    "“€13,000” for “€12,012”, and (b) in section 531AN— (i) in subsection (3) by substituting “€18,668”"
)
# A revised act's own section, with an F-note: not an amending provision.
REVISED = "13.— (1) Section 12 applies... F1[Substituted (31.12.2025)] the rate in section 13A is 11.15 per cent."


def test_the_inserted_section_label_before_the_quote():
    assert amended_section(INSERTED, INSERTED.index("Universal social charge")) == "531AM"


def test_a_substitution_in_a_named_section():
    assert amended_section(SUBSTITUTED, SUBSTITUTED.index("“€10,000”")) == "473B"


def test_a_provision_amending_two_sections_is_matched_on_the_quoted_one():
    assert amended_section(TWO_SECTIONS, TWO_SECTIONS.index("“€13,000”")) == "531AM"
    assert amended_section(TWO_SECTIONS, TWO_SECTIONS.index("“€18,668”")) == "531AN"


def test_without_a_quote_position_the_first_section_counts():
    assert amended_section(SUBSTITUTED) == "473B"


def test_a_text_with_no_amending_wording_is_not_an_amending_provision():
    assert amended_section(REVISED, 10) is None


def test_subsection_is_never_taken_for_a_section():
    text = "Section 6 is amended in subsection (2) by substituting “€90” for “€80”."
    assert amended_section(text, text.index("“€90”")) == "6"


def test_a_cross_reference_inside_the_inserted_section_is_not_the_amended_section():
    text = INSERTED.replace("Universal social charge", "Subject to section 848A, universal social charge")
    assert amended_section(text, text.index("universal social charge")) == "531AM"


def test_a_section_with_a_parenthetical_before_of_the_principal_act():
    text = (
        "8. (1) Section 65A(1) (amended by section 9(1) of the Act of 2023) of the Principal Act is amended— "
        "(a) in paragraph (a), by the substitution of “€191.90” for “€179.90”"
    )
    assert amended_section(text, text.index("“€191.90”")) == "65A"


def test_a_registers_provision_maps_onto_our_unit_citations():
    import re

    from nomoscope_workflow.amendments import provision_patterns

    def cited(provision, citation):
        return any(re.search(p, citation) for p in provision_patterns(provision))

    assert cited("reg. 2(a)(i)", "Social Welfare Regulations 2024 (S.I. No. 1 of 2024), reg. 2")
    assert cited("regs. 1(2), 30", "X (S.I. No. 1 of 2024), reg. 30")
    # the term is the S.I.'s own: a register's «Art.» finds «reg.» and the reverse
    assert cited("arts. 3 and 4", "X (S.I. No. 1 of 2024), reg. 4")
    assert cited("reg. 90", "Contributions Regulations 1996 (S.I. No. 312 of 1996), art. 90")
    assert not cited("reg. 9", "X (S.I. No. 1 of 2024), reg. 90")
    assert not cited("reg. 4", "X (S.I. No. 1 of 2024), Sch. 4")
    assert cited("s. 5", "Finance Act 2015, s. 5")
    assert cited("reg. 4(b), Sch. 2", "X (S.I. No. 1 of 2024), Sch. 2")
    assert provision_patterns(None) == []
