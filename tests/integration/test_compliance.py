"""Prüfkatalog: Jede Variante muss alle ZUGFeRD-/EN-16931-Regeln bestehen und der
Sichtteil (PDF) muss exakt zum eingebetteten XML passen."""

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
from autoferd.pdf_render import fmt_money, fmt_rate
from autoferd.validate import validate_pdf
from tests.conftest import needs_schematron
from tests.variants import VARIANTS

ALLOWED_WARNINGS = {"BR-O-02"}  # dokumentierter Hinweis bei nicht steuerbaren Umsätzen
VAT_LINE = re.compile(r"USt \d+(,\d+)? % auf")


@pytest.fixture(scope="module", params=list(VARIANTS), ids=list(VARIANTS))
def built(request):
    invoice = VARIANTS[request.param]()
    result = build(invoice)  # strict: bricht bei Fehlern ab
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
    summ = ".//ram:SpecifiedTradeSettlementHeaderMonetarySummation"
    grand = _amount(xml, f"{summ}/ram:GrandTotalAmount")
    due = _amount(xml, f"{summ}/ram:DuePayableAmount")
    assert f"Gesamtbetrag {fmt_money(grand)}" in text
    if _amount(xml, f"{summ}/ram:TotalPrepaidAmount"):
        assert f"Zahlbetrag {fmt_money(due)}" in text
    assert invoice.number in text


def test_vat_display_matches_categories(built):
    _, _, text, xml = built
    groups = xml.findall(".//ram:ApplicableHeaderTradeSettlement/ram:ApplicableTradeTax", NS)
    assert groups, "XML ohne USt-Aufschlüsselung"
    shown = []
    for g in groups:
        category = g.findtext("ram:CategoryCode", namespaces=NS)
        assert g.findtext("ram:TypeCode", namespaces=NS) == "VAT"
        basis = Decimal(g.findtext("ram:BasisAmount", namespaces=NS))
        tax = Decimal(g.findtext("ram:CalculatedAmount", namespaces=NS))
        if category in VAT_SHOWN:
            rate = Decimal(g.findtext("ram:RateApplicablePercent", namespaces=NS))
            line = f"USt {fmt_rate(rate)} auf {fmt_money(basis)} {fmt_money(tax)}"
            assert line in text, line
            shown.append(category)
        else:
            reason = g.findtext("ram:ExemptionReason", namespaces=NS)
            assert reason and reason in text, reason
    if shown:
        assert "Steuerart: Umsatzsteuer (USt)" in text
    else:
        assert not VAT_LINE.search(text) and "Steuerart" not in text


def test_lines_and_parties_visible(built):
    invoice, _, text, xml = built
    flat = " ".join(text.split())
    lines = xml.findall(".//ram:IncludedSupplyChainTradeLineItem", NS)
    assert len(lines) == len(invoice.items)
    for li in lines:
        name = li.findtext(".//ram:SpecifiedTradeProduct/ram:Name", namespaces=NS)
        assert " ".join(name.split()[:2]) in flat, name
    assert invoice.seller.name in text and invoice.buyer.name in text
