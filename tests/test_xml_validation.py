from decimal import Decimal as D

import pytest
from lxml import etree

from autoferd.cii import NS, build_xml
from autoferd.codes import PROFILES
from autoferd.model import LineItem
from autoferd.samples import (SAMPLES, sample_at, sample_de, sample_reverse_charge,
                              sample_small_business, sample_xrechnung)
from autoferd.validate import (ERROR, check_schematron, check_xsd, iban_valid,
                               schematron_available, validate_invoice)

needs_saxon = pytest.mark.skipif(not schematron_available(), reason="saxonche fehlt")


def _codes(report):
    return {f.code for f in report.errors}


@pytest.mark.parametrize("name", list(SAMPLES))
def test_samples_xsd_valid(name):
    assert check_xsd(build_xml(SAMPLES[name]())) == []


@needs_saxon
@pytest.mark.parametrize("name", list(SAMPLES))
def test_samples_schematron_clean(name):
    inv = SAMPLES[name]()
    findings = check_schematron(build_xml(inv), inv.profile)
    assert [f for f in findings if f.level == ERROR] == []


@pytest.mark.parametrize("name", list(SAMPLES))
def test_samples_without_errors(name):
    report = validate_invoice(SAMPLES[name]())
    assert not report.has_errors, report.as_text()


def test_guideline_ids():
    for fn in (sample_de, sample_xrechnung):
        inv = fn()
        root = etree.fromstring(build_xml(inv))
        gid = root.findtext(".//ram:GuidelineSpecifiedDocumentContextParameter/ram:ID",
                            namespaces=NS)
        assert gid == PROFILES[inv.profile]["guideline"]


def test_reverse_charge_xml():
    root = etree.fromstring(build_xml(sample_reverse_charge()))
    tax = root.find(".//ram:ApplicableHeaderTradeSettlement/ram:ApplicableTradeTax", NS)
    assert tax.findtext("ram:CategoryCode", namespaces=NS) == "AE"
    assert tax.findtext("ram:ExemptionReasonCode", namespaces=NS) == "VATEX-EU-AE"
    assert tax.findtext("ram:ExemptionReason", namespaces=NS) == \
        "Steuerschuldnerschaft des Leistungsempfängers"
    buyer_vat = root.findtext(".//ram:BuyerTradeParty/ram:SpecifiedTaxRegistration/ram:ID",
                              namespaces=NS)
    assert buyer_vat == "ATU12345678"


def test_category_o_omits_vat_ids():
    inv = sample_de()
    inv.items = [LineItem("Leistung im Drittland", quantity=D("1"), unit_price=D("100"),
                          vat_category="O")]
    root = etree.fromstring(build_xml(inv))
    ids = root.findall(".//ram:SpecifiedTaxRegistration/ram:ID[@schemeID='VA']", NS)
    assert ids == []
    assert check_xsd(build_xml(inv)) == []


def test_missing_number():
    inv = sample_de()
    inv.number = ""
    assert "BT-1" in _codes(validate_invoice(inv, schematron=False))


def test_austria_uid_over_10000():
    inv = sample_at()
    inv.buyer.vat_id = ""
    assert "AT-11-j" in _codes(validate_invoice(inv, schematron=False))


def test_xrechnung_requires_leitweg_id():
    inv = sample_xrechnung()
    inv.buyer_reference = ""
    inv.seller.phone = ""
    codes = _codes(validate_invoice(inv, schematron=False))
    assert {"BR-DE-15", "BR-DE-6"} <= codes


def test_small_business_needs_identifier():
    inv = sample_small_business()
    inv.seller.party_id = ""
    assert "BR-CO-26" in _codes(validate_invoice(inv, schematron=False))


def test_invalid_iban():
    inv = sample_de()
    inv.bank.iban = "DE02120300000000202052"
    assert "BT-84" in _codes(validate_invoice(inv, schematron=False))


def test_iban_check():
    assert iban_valid("DE02 1203 0000 0000 2020 51")
    assert iban_valid("AT611904300234573201")
    assert not iban_valid("DE02120300000000202052")


def test_category_s_needs_rate():
    inv = sample_de()
    inv.items[0].vat_rate = D("0")
    assert "BR-S-05" in _codes(validate_invoice(inv, schematron=False))
