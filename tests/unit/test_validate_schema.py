"""XSD-, Schematron- und PDF-Prüfung."""

import io
from decimal import Decimal as D

from lxml import etree
from reportlab.pdfgen import canvas

from autoferd.builder import build_to_file
from autoferd.cii import NS, build_xml
from autoferd.samples import sample_de, sample_xrechnung
from autoferd.validate import ERROR, check_schematron, check_xsd, validate_invoice, validate_pdf
from tests.conftest import needs_schematron


def _modify(xml: bytes, path: str, value: str) -> bytes:
    root = etree.fromstring(xml)
    root.find(path, NS).text = value
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")


class TestXsd:
    def test_valid(self, invoice):
        assert check_xsd(build_xml(invoice)) == []

    def test_not_wellformed(self):
        findings = check_xsd(b"<kaputt>")
        assert len(findings) == 1 and findings[0].code == "XML" and findings[0].level == ERROR

    def test_schema_violation_reported_with_line(self, invoice):
        root = etree.fromstring(build_xml(invoice))
        doc = root.find("rsm:ExchangedDocument", NS)
        doc.insert(0, etree.Element(f"{{{NS['ram']}}}Unbekannt"))
        findings = check_xsd(etree.tostring(root))
        assert findings and all(f.source == "XSD" and f.code == "XSD" for f in findings)
        assert "Zeile" in findings[0].message


@needs_schematron
class TestSchematron:
    def test_clean(self, any_sample):
        findings = check_schematron(build_xml(any_sample), any_sample.profile)
        assert [f for f in findings if f.level == ERROR] == []

    def test_detects_wrong_total(self, invoice):
        xml = _modify(build_xml(invoice),
                      ".//ram:SpecifiedTradeSettlementHeaderMonetarySummation/"
                      "ram:GrandTotalAmount", "9999.99")
        rules = {f.code for f in check_schematron(xml) if f.level == ERROR}
        assert "BR-CO-15" in rules

    def test_detects_wrong_tax_amount(self, invoice):
        xml = _modify(build_xml(invoice), ".//ram:ApplicableHeaderTradeSettlement/"
                      "ram:ApplicableTradeTax/ram:CalculatedAmount", "1.00")
        assert any(f.level == ERROR for f in check_schematron(xml))

    def test_xrechnung_guideline_rule_ignored(self):
        inv = sample_xrechnung()
        findings = check_schematron(build_xml(inv), "XRECHNUNG")
        assert "FX-SCH-A-000556" not in {f.code for f in findings}
        # …beim Profil EN16931 würde dieselbe Kennung beanstandet
        assert "FX-SCH-A-000556" in {f.code for f in check_schematron(build_xml(inv), "EN16931")}

    def test_report_marks_schematron_checked(self, invoice):
        report = validate_invoice(invoice)
        assert report.schematron_checked and not report.has_errors

    def test_own_and_schematron_findings_not_duplicated(self):
        inv = sample_de()
        inv.items[0].vat_category = "AE"
        inv.buyer.vat_id = ""
        report = validate_invoice(inv)
        assert [f.source for f in report.findings if f.code == "BR-AE-02"] == ["Pflichtangaben"]


def test_validate_invoice_without_schematron(invoice):
    report = validate_invoice(invoice, schematron=False)
    assert not report.schematron_checked and not report.findings


def test_validate_invoice_without_items_skips_xml(invoice):
    invoice.items = []
    report = validate_invoice(invoice)
    assert {f.source for f in report.findings} == {"Pflichtangaben"}


class TestValidatePdf:
    def test_generated_pdf_clean(self, tmp_path, invoice):
        build_to_file(invoice, tmp_path / "r.pdf")
        assert validate_pdf(tmp_path / "r.pdf").findings == []

    def test_plain_pdf_rejected(self, tmp_path):
        buf = io.BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(10, 10, "keine Rechnung")
        c.save()
        (tmp_path / "plain.pdf").write_bytes(buf.getvalue())
        report = validate_pdf(tmp_path / "plain.pdf")
        assert report.has_errors and report.errors[0].source == "PDF"

    def test_xrechnung_pdf(self, tmp_path):
        build_to_file(sample_xrechnung(), tmp_path / "x.pdf")
        assert not validate_pdf(tmp_path / "x.pdf").has_errors

    def test_invalid_content_detected(self, tmp_path, invoice):
        # Rechnung bewusst ohne Vorprüfung mit falschem Steuersatz bauen
        invoice.items[0].vat_rate = D("0")
        build_to_file(invoice, tmp_path / "bad.pdf", strict=False)
        report = validate_pdf(tmp_path / "bad.pdf")
        if report.schematron_checked:
            assert report.has_errors
