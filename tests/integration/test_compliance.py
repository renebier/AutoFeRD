"""Compliance catalogue: every variant must pass all ZUGFeRD / EN 16931 rules, and the
visual PDF must match the embedded XML exactly (in the invoice language)."""

import io
import re
from decimal import Decimal

import facturx
import pytest
from lxml import etree
from pypdf import PdfReader

from autoferd.builder import build
from autoferd.cii import NS
from autoferd.codes import PROFILES, VAT_SHOWN
from autoferd.i18n import tr
from autoferd.pdf_render import fmt_money, fmt_rate
from autoferd.validate import validate_pdf
from tests.conftest import needs_schematron
from tests.variants import VARIANTS

ALLOWED_WARNINGS = {
    "BR-O-02",   # documented note for supplies not subject to VAT
    "AT-11-i",   # Austrian small business without UID
}
VAT_LINE = re.compile(r"(USt \d+(,\d+)? % auf|VAT \d+(\.\d+)?% on)")


@pytest.fixture(scope="module", params=list(VARIANTS), ids=list(VARIANTS))
def built(request):
    invoice = VARIANTS[request.param]()
    result = build(invoice)  # strict: aborts on errors
    text = "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(result.pdf)).pages)
    xml = etree.fromstring(result.xml)
    return invoice, result, text, xml


def _amount(xml, path) -> Decimal | None:
    value = xml.findtext(path, namespaces=NS)
    return Decimal(value) if value is not None else None


@needs_schematron
def test_rules_pass(built):
    _, result, _, _ = built
    assert result.report.schematron_checked
    assert not result.report.errors, result.report.as_text()
    unexpected = [f for f in result.report.warnings if f.code not in ALLOWED_WARNINGS]
    assert not unexpected, [str(f) for f in unexpected]


def test_pdf_container(built, tmp_path):
    invoice, result, _, _ = built
    filename, xml = facturx.get_xml_from_pdf(result.pdf, check_xsd=True)
    assert filename == PROFILES[invoice.profile]["filename"] and xml == result.xml
    path = tmp_path / "r.pdf"
    path.write_bytes(result.pdf)
    assert not validate_pdf(path).errors


def test_amounts_match_xml(built):
    invoice, _, text, xml = built
    lang = invoice.language
    summ = ".//ram:SpecifiedTradeSettlementHeaderMonetarySummation"
    grand = _amount(xml, f"{summ}/ram:GrandTotalAmount")
    due = _amount(xml, f"{summ}/ram:DuePayableAmount")
    assert f"{tr('Total amount', lang)} {fmt_money(grand, lang=lang)}" in text
    if _amount(xml, f"{summ}/ram:TotalPrepaidAmount"):
        assert f"{tr('Amount due', lang)} {fmt_money(due, lang=lang)}" in text
    for tag, label in (("AllowanceTotalAmount", "Allowance"), ("ChargeTotalAmount", "Charge")):
        if _amount(xml, f"{summ}/ram:{tag}") is not None:
            assert tr(label, lang) in text
    assert invoice.number in text


def test_vat_display_matches_categories(built):
    invoice, _, text, xml = built
    lang = invoice.language
    flat = " ".join(text.split())
    groups = xml.findall(".//ram:ApplicableHeaderTradeSettlement/ram:ApplicableTradeTax", NS)
    assert groups, "XML without VAT breakdown"
    shown = []
    for g in groups:
        category = g.findtext("ram:CategoryCode", namespaces=NS)
        assert g.findtext("ram:TypeCode", namespaces=NS) == "VAT"
        basis = Decimal(g.findtext("ram:BasisAmount", namespaces=NS))
        tax = Decimal(g.findtext("ram:CalculatedAmount", namespaces=NS))
        if category in VAT_SHOWN:
            rate = Decimal(g.findtext("ram:RateApplicablePercent", namespaces=NS))
            label = f"{tr('VAT', lang)} {fmt_rate(rate, lang)}"
            line = tr("{label} on {amount}", lang, label=label,
                      amount=fmt_money(basis, lang=lang)) + f" {fmt_money(tax, lang=lang)}"
            assert line in text, line
            shown.append(category)
        else:
            reason = g.findtext("ram:ExemptionReason", namespaces=NS)
            assert reason and reason in flat, reason
    title = tr("Tax type: {label}", lang, label=tr("Value added tax (VAT)", lang))
    if shown:
        assert title in text
    else:
        assert not VAT_LINE.search(text) and tr("Tax type", lang) not in text


def test_lines_and_parties_visible(built):
    invoice, _, text, xml = built
    flat = " ".join(text.split())
    lines = xml.findall(".//ram:IncludedSupplyChainTradeLineItem", NS)
    assert len(lines) == len(invoice.items)
    for li in lines:
        name = li.findtext(".//ram:SpecifiedTradeProduct/ram:Name", namespaces=NS)
        assert " ".join(name.split()[:2]) in flat, name
    assert invoice.seller.name in text and invoice.buyer.name in text


def test_company_details_visible(built):
    """BT-33 (managing directors, register court) is printed exactly as the XML states it.
    Wrapped lines are compared without line breaks and spaces."""
    _, _, text, xml = built
    legal = xml.findtext(".//ram:SellerTradeParty/ram:Description", namespaces=NS)
    flat = "".join(text.split())
    for statement in (legal or "").split(" · "):
        assert "".join(statement.split()) in flat, statement


def test_structured_discount_syntax(built):
    """BT-20 uses the XRechnung #SKONTO# syntax, each structured line ends with a line feed."""
    invoice, _, _, xml = built
    if not invoice.cash_discount_percent:
        return
    terms = xml.findtext(".//ram:SpecifiedTradePaymentTerms/ram:Description", namespaces=NS)
    structured = [line for line in terms.split("\n") if line.startswith("#")]
    assert structured and terms.endswith("\n")
    assert all(re.fullmatch(r"#SKONTO#TAGE=\d+#PROZENT=\d+\.\d{2}#", line) for line in structured)
