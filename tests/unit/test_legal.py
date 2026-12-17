"""Company law details of the seller (managing directors, register court, supervisory board)
and the guarantee that no text on the visual invoice is ever truncated."""

import io
from itertools import combinations

import pytest
from lxml import etree
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics

from autoferd.cii import NS, build_xml
from autoferd.legal import (
    is_capital_company,
    is_registered_company,
    legal_info_parts,
    legal_info_text,
    register_text,
)
from autoferd.model import Address, Invoice, Party
from autoferd.pdf_render import (
    PAGE_W,
    _footer_layout,
    _header_layout,
    render_pdf,
)
from autoferd.samples import sample_at, sample_de, sample_en
from autoferd.validate import WARNING, check_fields, check_xsd

SELLER_PARTY = "//ram:SellerTradeParty"


def pdf_text(data: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)


def codes(invoice: Invoice) -> dict:
    return {f.code: f for f in check_fields(invoice)}


class TestLegalForms:
    @pytest.mark.parametrize("name", ["Muster GmbH", "Muster gGmbH", "Muster UG "
                                      "(haftungsbeschränkt)", "Beispiel AG", "Muster SE",
                                      "Muster GmbH & Co. KG", "Muster KGaA", "Alpen FlexCo",
                                      "MUSTER GMBH", "Muster Gmbh", "Alpen Ges.m.b.H.",
                                      "Alpen GesmbH", "Alpen Gesellschaft m.b.H.",
                                      "Beispiel AG & Co. KG", "Beispiel SE (Deutschland)"])
    def test_capital_companies(self, name):
        assert is_capital_company(name) and is_registered_company(name)

    @pytest.mark.parametrize("name", ["SE Consulting Muster", "Hof AG-Nord Lieferdienst",
                                      "AG Beispiel Verlag", "GmbHaus Muster"])
    def test_ag_and_se_only_as_legal_form(self, name):
        assert not is_registered_company(name)

    @pytest.mark.parametrize("name, board", [("Beispiel AG", True), ("Beispiel SE", True),
                                             ("Beispiel AG, Niederlassung Wien", True),
                                             ("Beispiel AG & Co. KG", False),
                                             ("Muster GmbH", False)])
    def test_board_led(self, name, board):
        parts = legal_info_parts(Party(name, managing_directors="Max Muster"), "en")
        assert parts == [("Board: " if board else "Management: ") + "Max Muster"]

    @pytest.mark.parametrize("name", ["Tiroler Bau KG", "Meier OHG", "Hans Meier e.K.",
                                      "Schmidt e. Kfm.", "Huber e.U."])
    def test_registered_partnerships_and_merchants(self, name):
        assert is_registered_company(name) and not is_capital_company(name)

    @pytest.mark.parametrize("name", ["Lena Beispiel", "Agrar Hof", "SEO-Agentur Muster",
                                      "Grafikdesign Muster", "Hagel Versand"])
    def test_no_legal_form(self, name):
        assert not is_registered_company(name)


class TestLegalText:
    def test_german_gmbh(self):
        seller = sample_de().seller
        assert legal_info_parts(seller, "de") == [
            "Geschäftsführung: Erika Mustermann, Max Beispiel",
            "Registergericht: Amtsgericht Berlin-Charlottenburg, HRB 123456 B"]

    def test_english_invoice(self):
        seller = sample_de().seller
        seller.supervisory_board_chair = "Dr. Max Rat"
        assert legal_info_text(seller, "en") == (
            "Management: Erika Mustermann, Max Beispiel · Chair of the supervisory board: "
            "Dr. Max Rat · Register court: Amtsgericht Berlin-Charlottenburg, HRB 123456 B")

    def test_board_for_ag(self):
        seller = Party("Beispiel Handel AG", managing_directors="Max Vorstand")
        assert legal_info_parts(seller, "de") == ["Vorstand: Max Vorstand"]

    def test_austrian_company_register(self):
        assert legal_info_parts(sample_at().seller, "de")[-1] == (
            "Firmenbuchgericht: Handelsgericht Wien, FN 123456 a")

    def test_register_number_alone_stays_in_footer_column(self):
        seller = Party("Muster GmbH", legal_id="HRB 1")
        assert register_text(seller) == "" and legal_info_parts(seller, "de") == []

    def test_empty(self):
        assert legal_info_text(Party(), "de") == ""


class TestXml:
    def test_bt33_after_name_and_schema_valid(self):
        inv = sample_de()
        xml = build_xml(inv)
        party = etree.fromstring(xml).xpath(SELLER_PARTY, namespaces=NS)[0]
        children = [etree.QName(c).localname for c in party]
        assert children[children.index("Name") + 1] == "Description"
        assert party.findtext("ram:Description", namespaces=NS) == legal_info_text(
            inv.seller, "de")
        assert not check_xsd(xml)

    def test_in_invoice_language(self):
        inv = sample_en()
        inv.seller.managing_directors = "Jane Doe"
        party = etree.fromstring(build_xml(inv)).xpath(SELLER_PARTY, namespaces=NS)[0]
        assert party.findtext("ram:Description", namespaces=NS).startswith("Management: ")

    def test_no_description_without_details(self):
        inv = sample_de()
        inv.seller.managing_directors = inv.seller.register_court = ""
        party = etree.fromstring(build_xml(inv)).xpath(SELLER_PARTY, namespaces=NS)[0]
        assert party.find("ram:Description", NS) is None

    def test_buyer_never_gets_a_description(self):
        inv = sample_de()
        inv.buyer.managing_directors = "Someone"
        buyer = etree.fromstring(build_xml(inv)).xpath("//ram:BuyerTradeParty", namespaces=NS)
        assert buyer[0].find("ram:Description", NS) is None


class TestValidation:
    def test_samples_are_complete(self):
        for inv in (sample_de(), sample_at()):
            assert not {"AF-95", "AF-96"} & codes(inv).keys()

    def test_missing_managing_directors_warns(self):
        inv = sample_de()
        inv.seller.managing_directors = ""
        finding = codes(inv)["AF-95"]
        assert finding.level == WARNING and finding.field == "seller.managing_directors"

    def test_missing_register_court_warns(self):
        inv = sample_de()
        inv.seller.register_court = ""
        finding = codes(inv)["AF-96"]
        assert finding.level == WARNING and finding.field == "seller.register_court"

    def test_missing_register_number_points_to_number(self):
        inv = sample_de()
        inv.seller.legal_id = ""
        assert codes(inv)["AF-96"].field == "seller.legal_id"

    def test_merchant_needs_register_but_no_directors(self):
        inv = sample_de()
        inv.seller.name = "Hans Meier e.K."
        inv.seller.managing_directors = inv.seller.register_court = ""
        found = codes(inv)
        assert "AF-96" in found and "AF-95" not in found

    def test_austria_register_only(self):
        inv = sample_at()
        inv.seller.managing_directors = inv.seller.register_court = ""
        found = codes(inv)
        assert "AF-95" not in found and "UGB" in found["AF-96"].message

    def test_old_footer_line_points_to_the_seller_fields(self):
        # older invoices and templates carry the details in the free footer line
        inv = sample_de()
        inv.seller.managing_directors = inv.seller.register_court = ""
        inv.design.footer_note = ("Geschäftsführer: Erika Mustermann · Amtsgericht Berlin "
                                  "HRB 123456 B")
        found = codes(inv)
        assert "footer line" in found["AF-95"].message
        assert "footer line" in found["AF-96"].message
        assert "AF-97" not in found

    def test_details_in_footer_and_seller_tab_are_printed_twice(self):
        inv = sample_de()
        inv.design.footer_note = "Geschäftsführung: Erika Mustermann, Max Beispiel"
        finding = codes(inv)["AF-97"]
        assert finding.level == WARNING and finding.field == "design.footer_note"

    @pytest.mark.parametrize("footer", ["", "Es gelten unsere AGB.", "Thank you!"])
    def test_ordinary_footer_line_is_fine(self, footer):
        inv = sample_de()
        inv.design.footer_note = footer
        assert "AF-97" not in codes(inv)

    def test_sole_trader_and_other_countries_not_checked(self):
        inv = sample_de()
        inv.seller.name = "Lena Beispiel Grafikdesign"
        inv.seller.managing_directors = inv.seller.register_court = ""
        assert not {"AF-95", "AF-96"} & codes(inv).keys()
        inv.seller.name = "Polder GmbH"
        inv.seller.address = Address("Kade 1", "", "1011 AB", "Amsterdam", "NL")
        assert not {"AF-95", "AF-96"} & codes(inv).keys()

    def test_warning_does_not_block_export(self):
        from autoferd.builder import build

        inv = sample_de()
        inv.seller.managing_directors = ""
        assert build(inv, schematron=False).pdf.startswith(b"%PDF")


class TestPdf:
    def test_footer_by_default(self):
        inv = sample_de()
        footer = " ".join(t.text for t in _footer_layout(inv).texts)
        header = " ".join(t.text for t in _header_layout(inv).texts)
        assert "Geschäftsführung: Erika Mustermann" in footer
        assert "Geschäftsführung" not in header
        assert "HRB 123456 B" in footer   # once, in the company details
        assert footer.count("HRB 123456 B") == 1

    def test_block_at_the_top(self):
        inv = sample_de()
        inv.design.legal_info_top = True
        footer = " ".join(t.text for t in _footer_layout(inv).texts)
        header = " ".join(t.text for t in _header_layout(inv).texts)
        assert "Geschäftsführung: Erika Mustermann, Max Beispiel" in header
        assert "Geschäftsführung" not in footer and "HRB" not in footer

    def test_printed_text_matches_xml(self):
        inv = sample_de()
        inv.seller.supervisory_board_chair = "Dr. Max Rat"
        text = pdf_text(render_pdf(inv)).replace("\n", " ")
        for part in legal_info_parts(inv.seller, "de"):
            assert part in text


def _box(t):
    width = pdfmetrics.stringWidth(t.text, t.font, t.size)
    left = {"left": t.x, "right": t.x - width, "center": t.x - width / 2}[t.align]
    return left, t.y - 0.22 * t.size, left + width, t.y + 0.75 * t.size


def _overlap(a, b) -> bool:
    return a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5


def _stress_invoice(top: bool) -> Invoice:
    inv = sample_de()
    long_word = "Donaudampfschifffahrtsgesellschaftskapitänsmützenhersteller"
    inv.seller.name = "Muster Software und Beratung für sehr lange Firmennamen GmbH & Co. KG"
    inv.seller.managing_directors = ", ".join(f"Geschäftsführerin{i} Beispiel" for i in range(9))
    inv.seller.supervisory_board_chair = "Prof. Dr. Aufsichtsratsvorsitzende Beispielname"
    inv.seller.register_court = "Amtsgericht " + long_word
    inv.seller.email = "rechnungseingang-und-buchhaltung@" + long_word.lower() + ".example"
    inv.seller.address.line2 = "Gebäude C, 3. Obergeschoss, Eingang über den Hinterhof links"
    inv.buyer.name = "Beispiel Handel AG mit einem Namen, der niemals in eine Zeile passt"
    inv.buyer.address.line1 = long_word + "straße 123"
    inv.order_reference = "BESTELLUNG-" + long_word.upper()
    inv.contract_reference = "Rahmenvertrag Nummer 17 über Softwarepflege und Beratung 2026"
    inv.design.footer_note = " ".join(f"Fußnote{i}" for i in range(40))
    inv.design.legal_info_top = top
    return inv


class TestNothingIsTruncated:
    @pytest.mark.parametrize("top", [False, True])
    def test_every_text_is_complete(self, top):
        inv = _stress_invoice(top)
        text = pdf_text(render_pdf(inv))
        flat = text.replace("\n", "").replace(" ", "")
        assert "…" not in text
        expected = [inv.seller.name, inv.buyer.name, inv.order_reference,
                    inv.seller.email, inv.design.footer_note,
                    *legal_info_parts(inv.seller, "de")]
        for value in expected:
            assert value.replace(" ", "") in flat, value

    @pytest.mark.parametrize("top", [False, True])
    def test_texts_stay_on_the_page_and_do_not_overlap(self, top):
        inv = _stress_invoice(top)
        footer = _footer_layout(inv)
        header = _header_layout(inv)
        for texts in (header.texts, footer.texts):
            boxes = [_box(t) for t in texts]
            for left, _bottom, right, _top in boxes:
                assert left >= 15 and right <= PAGE_W - 15
            for (a, ta), (b, tb) in combinations(zip(boxes, texts, strict=True), 2):
                assert not _overlap(a, b), (ta.text, tb.text)
        # the footer grows and the content area ends above it
        assert all(t.y < footer.rule_y for t in footer.texts)
        assert footer.bottom_margin > footer.rule_y
        lowest_header = min(t.y for t in header.texts)
        assert header.content_top > 842 - lowest_header

    def test_default_layout_unchanged(self):
        inv = sample_de()
        inv.seller.managing_directors = inv.seller.register_court = ""
        footer = _footer_layout(inv)
        assert round(footer.bottom_margin / 2.8346, 1) == 32.0
