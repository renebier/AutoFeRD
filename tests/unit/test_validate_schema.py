"""XSD, Schematron and PDF validation, including protection against hostile XML."""

import io
from decimal import Decimal as D

from lxml import etree
from reportlab.pdfgen import canvas

from autoferd.builder import build_to_file
from autoferd.cii import NS, build_xml
from autoferd.samples import sample_de, sample_direct_debit, sample_en, sample_xrechnung
from autoferd.validate import (
    ERROR,
    FIELDS,
    PDF,
    XSD,
    check_schematron,
    check_xsd,
    parse_xml,
    validate_invoice,
    validate_pdf,
)
from tests.conftest import needs_schematron


def _modify(xml: bytes, path: str, value: str) -> bytes:
    root = etree.fromstring(xml)
    root.find(path, NS).text = value
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")


class TestXsd:
    def test_valid(self, invoice):
        assert check_xsd(build_xml(invoice)) == []

    def test_not_wellformed(self):
        findings = check_xsd(b"<broken>")
        assert len(findings) == 1 and findings[0].code == "XML" and findings[0].level == ERROR

    def test_schema_violation_reported_with_line(self, invoice):
        root = etree.fromstring(build_xml(invoice))
        doc = root.find("rsm:ExchangedDocument", NS)
        doc.insert(0, etree.Element(f"{{{NS['ram']}}}Unknown"))
        findings = check_xsd(etree.tostring(root))
        assert findings and all(f.source == XSD and f.code == "XSD" for f in findings)
        assert findings[0].message.startswith("Line ")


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
        # …with the EN16931 profile the same identifier would be reported
        assert "FX-SCH-A-000556" in {f.code for f in check_schematron(build_xml(inv), "EN16931")}

    def test_new_features_clean(self):
        for inv in (sample_direct_debit(), sample_en()):
            findings = check_schematron(build_xml(inv), inv.profile)
            assert [str(f) for f in findings if f.level == ERROR] == []

    def test_report_marks_schematron_checked(self, invoice):
        report = validate_invoice(invoice)
        assert report.schematron_checked and not report.has_errors

    def test_own_and_schematron_findings_not_duplicated(self):
        inv = sample_de()
        inv.items[0].vat_category = "AE"
        inv.buyer.vat_id = ""
        report = validate_invoice(inv)
        assert [f.source for f in report.findings if f.code == "BR-AE-02"] == [FIELDS]


def test_validate_invoice_without_schematron(invoice):
    report = validate_invoice(invoice, schematron=False)
    assert not report.schematron_checked and not report.findings


def test_validate_invoice_without_items_skips_xml(invoice):
    invoice.items = []
    report = validate_invoice(invoice)
    assert {f.source for f in report.findings} == {FIELDS}


class TestValidatePdf:
    def test_generated_pdf_clean(self, tmp_path, invoice):
        build_to_file(invoice, tmp_path / "r.pdf")
        assert validate_pdf(tmp_path / "r.pdf").findings == []

    def test_plain_pdf_rejected(self, tmp_path):
        buf = io.BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(10, 10, "not an invoice")
        c.save()
        (tmp_path / "plain.pdf").write_bytes(buf.getvalue())
        report = validate_pdf(tmp_path / "plain.pdf")
        assert report.has_errors and report.errors[0].source == PDF

    def test_xrechnung_pdf(self, tmp_path):
        build_to_file(sample_xrechnung(), tmp_path / "x.pdf")
        assert not validate_pdf(tmp_path / "x.pdf").has_errors

    def test_invalid_content_detected(self, tmp_path, invoice):
        # deliberately build an invoice with a wrong VAT rate, without validation
        invoice.items[0].vat_rate = D("0")
        build_to_file(invoice, tmp_path / "bad.pdf", strict=False)
        report = validate_pdf(tmp_path / "bad.pdf")
        if report.schematron_checked:
            assert report.has_errors


XXE = b"""<?xml version="1.0"?>
<!DOCTYPE r [<!ENTITY secret SYSTEM "file:///etc/passwd">]>
<r>&secret;</r>"""

BILLION_LAUGHS = b"""<?xml version="1.0"?>
<!DOCTYPE r [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">
<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;"><!ENTITY d "&c;&c;&c;&c;&c;&c;&c;&c;&c;&c;">]>
<r>&d;&d;&d;&d;&d;&d;&d;&d;&d;&d;</r>"""


class TestHostileXml:
    """XML from foreign PDFs is untrusted: no external entities, no entity expansion."""

    def test_external_entity_not_resolved(self):
        root = parse_xml(XXE)
        assert "root:" not in (root.text or "")

    def test_entities_not_expanded(self):
        root = parse_xml(BILLION_LAUGHS)
        assert len(etree.tostring(root)) < 10_000

    def test_check_xsd_does_not_resolve_entities(self):
        findings = check_xsd(XXE)
        assert findings and all("root:" not in f.message for f in findings)

    def test_pdf_with_doctype_rejected(self, tmp_path, invoice, monkeypatch):
        import facturx

        monkeypatch.setattr(facturx, "get_xml_from_pdf",
                            lambda data, check_xsd=False: ("factur-x.xml", XXE))
        build_to_file(invoice, tmp_path / "r.pdf")
        report = validate_pdf(tmp_path / "r.pdf")
        assert [f.code for f in report.errors] == ["XML"]
        assert "DOCTYPE" in report.errors[0].message
