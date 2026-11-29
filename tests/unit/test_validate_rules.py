"""AutoFERD's own validation rules (mandatory fields DE/AT/XRechnung) – table driven."""

from datetime import date
from decimal import Decimal as D

import pytest

from autoferd.model import Address, AllowanceCharge, LineAllowanceCharge, LineItem, Party
from autoferd.samples import (
    sample_at,
    sample_de,
    sample_direct_debit,
    sample_reverse_charge,
    sample_small_business,
    sample_xrechnung,
)
from autoferd.validate import (
    ERROR,
    FIELDS,
    INFO,
    WARNING,
    Finding,
    ValidationReport,
    check_fields,
    creditor_id_valid,
    iban_valid,
)


def codes(findings, level=ERROR):
    return {f.code for f in findings if f.level == level}


def test_samples_have_no_field_errors(any_sample):
    assert codes(check_fields(any_sample)) == set()


# (description, factory, change, expected code, level, field)
RULES = [
    ("number missing", sample_de, lambda i: setattr(i, "number", " "), "BT-1", ERROR, "number"),
    ("invoice type", sample_de, lambda i: setattr(i, "type_code", "999"), "BT-3", ERROR, "type_code"),
    ("profile", sample_de, lambda i: setattr(i, "profile", "FOO"), "AF-01", ERROR, "profile"),
    ("currency", sample_de, lambda i: setattr(i, "currency", "USD"), "BT-5", WARNING, "currency"),
    ("seller name", sample_de, lambda i: setattr(i.seller, "name", ""), "BT-27", ERROR,
     "seller.name"),
    ("buyer name", sample_de, lambda i: setattr(i.buyer, "name", ""), "BT-44", ERROR,
     "buyer.name"),
    ("street", sample_de, lambda i: setattr(i.buyer.address, "line1", ""), "AF-10", ERROR,
     "buyer.address.line1"),
    ("seller postcode", sample_de, lambda i: setattr(i.seller.address, "postcode", ""), "BR-DE-4",
     ERROR, "seller.address.postcode"),
    ("buyer city", sample_de, lambda i: setattr(i.buyer.address, "city", ""), "BR-DE-8", ERROR,
     "buyer.address.city"),
    ("country", sample_de, lambda i: setattr(i.seller.address, "country", ""), "BT-40", ERROR,
     "seller.address.country"),
    ("e-mail", sample_de, lambda i: setattr(i.buyer, "email", "no-at"), "AF-11", WARNING,
     "buyer.email"),
    ("identifier BR-CO-26", sample_small_business, lambda i: setattr(i.seller, "party_id", ""),
     "BR-CO-26", ERROR, "seller.vat_id"),
    ("tax number or VAT ID", sample_de,
     lambda i: (setattr(i.seller, "vat_id", ""), setattr(i.seller, "tax_number", "")),
     "BR-S-02", ERROR, "seller.vat_id"),
    ("VAT ID format", sample_de, lambda i: setattr(i.buyer, "vat_id", "123"), "BR-CO-09",
     ERROR, "buyer.vat_id"),
    ("VAT ID DE pattern", sample_de, lambda i: setattr(i.buyer, "vat_id", "DE12"), "AF-20",
     WARNING, "buyer.vat_id"),
    ("UID AT pattern", sample_at, lambda i: setattr(i.buyer, "vat_id", "AT12345678"), "AF-20",
     WARNING, "buyer.vat_id"),
    ("no lines", sample_de, lambda i: setattr(i, "items", []), "BG-25", ERROR, "items"),
    ("line name", sample_de, lambda i: setattr(i.items[1], "name", ""), "BT-153", ERROR,
     "items.1"),
    ("unit", sample_de, lambda i: setattr(i.items[0], "unit", "XYZ"), "BT-130", WARNING,
     "items.0"),
    ("negative price", sample_de, lambda i: setattr(i.items[0], "unit_price", D("-1")),
     "BR-27", ERROR, "items.0"),
    ("quantity 0", sample_de, lambda i: setattr(i.items[0], "quantity", D("0")), "BT-129", WARNING,
     "items.0"),
    ("category", sample_de, lambda i: setattr(i.items[0], "vat_category", "XX"), "BT-151",
     ERROR, "items.0"),
    ("rate S", sample_de, lambda i: setattr(i.items[0], "vat_rate", D("0")), "BR-S-05", ERROR,
     "items.0"),
    ("RC without buyer VAT ID", sample_reverse_charge, lambda i: setattr(i.buyer, "vat_id", ""),
     "BR-AE-02", ERROR, "buyer.vat_id"),
    ("domestic RC", sample_reverse_charge, lambda i: setattr(i.buyer.address, "country", "DE"),
     "AF-30", WARNING, "items"),
    ("ICS without VAT ID", sample_de,
     lambda i: (setattr(i.items[0], "vat_category", "K"), setattr(i.buyer, "vat_id", "")),
     "BR-IC-02", ERROR, "buyer.vat_id"),
    ("ICS without date", sample_de,
     lambda i: (setattr(i.items[0], "vat_category", "K"), setattr(i, "delivery_date", None)),
     "BR-IC-11", ERROR, "delivery_date"),
    ("domestic ICS", sample_de, lambda i: setattr(i.items[0], "vat_category", "K"), "AF-31",
     WARNING, "buyer.address.country"),
    ("export without VAT ID", sample_de,
     lambda i: (setattr(i.items[0], "vat_category", "G"), setattr(i.seller, "vat_id", "")),
     "BR-G-02", ERROR, "seller.vat_id"),
    ("O mixed", sample_de, lambda i: setattr(i.items[0], "vat_category", "O"), "BR-O-11",
     ERROR, "items"),
    ("O with VAT ID", sample_de, lambda i: [setattr(x, "vat_category", "O") for x in i.items],
     "BR-O-02", WARNING, "items"),
    ("period incomplete", sample_de, lambda i: setattr(i, "period_start", date(2026, 1, 1)),
     "BG-14", ERROR, "period_start"),
    ("period reversed", sample_de,
     lambda i: (setattr(i, "period_start", date(2026, 2, 1)),
                setattr(i, "period_end", date(2026, 1, 1))),
     "BR-29", ERROR, "period_start"),
    ("no delivery date", sample_de, lambda i: setattr(i, "delivery_date", None), "BT-72",
     WARNING, "delivery_date"),
    ("no due date", sample_de,
     lambda i: (setattr(i, "due_date", None), setattr(i, "payment_terms", "")),
     "BR-CO-25", ERROR, "due_date"),
    ("due before issue", sample_de, lambda i: setattr(i, "due_date", date(2026, 1, 1)), "AF-40",
     WARNING, "due_date"),
    ("payment means", sample_de, lambda i: setattr(i, "payment_means", "99"), "BT-81", ERROR,
     "payment_means"),
    ("IBAN missing", sample_de, lambda i: setattr(i.bank, "iban", ""), "BR-50", ERROR, "bank.iban"),
    ("IBAN wrong", sample_de, lambda i: setattr(i.bank, "iban", "DE00120300000000202051"),
     "BT-84", ERROR, "bank.iban"),
    ("prepaid too high", sample_de, lambda i: setattr(i, "prepaid_amount", D("99999")), "AF-41",
     WARNING, "prepaid_amount"),
    ("credit note without reference", sample_de, lambda i: setattr(i, "type_code", "381"), "BT-25",
     WARNING, "preceding_invoice"),
    ("AT seller UID", sample_at, lambda i: setattr(i.seller, "vat_id", ""), "AT-11-i", ERROR,
     "seller.vat_id"),
    ("AT buyer UID", sample_at, lambda i: setattr(i.buyer, "vat_id", ""), "AT-11-j", ERROR,
     "buyer.vat_id"),
    ("invalid logo", sample_de, lambda i: setattr(i.logo, "data", "broken!!"), "AF-50",
     WARNING, "logo"),
    ("logo position", sample_de, lambda i: setattr(i.logo, "position", "middle"), "AF-51",
     WARNING, "logo"),
    ("XR Leitweg-ID", sample_xrechnung, lambda i: setattr(i, "buyer_reference", ""), "BR-DE-15",
     ERROR, "buyer_reference"),
    ("XR contact", sample_xrechnung, lambda i: setattr(i.seller, "contact_name", ""), "BR-DE-5",
     ERROR, "seller.contact_name"),
    ("XR phone", sample_xrechnung, lambda i: setattr(i.seller, "phone", ""), "BR-DE-6", ERROR,
     "seller.phone"),
    ("XR seller e-mail", sample_xrechnung, lambda i: setattr(i.seller, "email", ""), "BR-DE-7",
     ERROR, "seller.email"),
    ("XR buyer e-mail", sample_xrechnung, lambda i: setattr(i.buyer, "email", ""), "BT-49",
     ERROR, "buyer.email"),
    ("language", sample_de, lambda i: setattr(i, "language", "fr"), "AF-02", WARNING,
     "language"),
    ("allowance amount", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(False, D("0"), "x")]), "BR-31",
     ERROR, "allowances_charges.0"),
    ("charge amount", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(True, D("-1"), "x")]), "BR-36",
     ERROR, "allowances_charges.0"),
    ("allowance reason", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(False, D("5"), " ")]), "BR-33",
     ERROR, "allowances_charges.0"),
    ("charge reason", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(True, D("5"), "")]), "BR-38",
     ERROR, "allowances_charges.0"),
    ("allowance category", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(False, D("5"), "x", "XX")]),
     "BR-32", ERROR, "allowances_charges.0"),
    ("allowance rate S", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(False, D("5"), "x", "S", D("0"))]),
     "BR-S-06", ERROR, "allowances_charges.0"),
    ("charge rate S", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(True, D("5"), "x", "S", D("0"))]),
     "BR-S-07", ERROR, "allowances_charges.0"),
    ("allowance unused category", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(True, D("5"), "x", "Z")]),
     "AF-70", WARNING, "allowances_charges.0"),
    ("negative net total", sample_de,
     lambda i: setattr(i, "allowances_charges", [AllowanceCharge(False, D("99999"), "x")]),
     "AF-71", WARNING, "allowances_charges"),
    ("ship-to country", sample_de,
     lambda i: setattr(i, "ship_to", Party(name="L", address=Address("W 1", "", "1", "X", ""))),
     "BR-57", ERROR, "ship_to.address.country"),
    ("ship-to city", sample_de,
     lambda i: setattr(i, "ship_to", Party(name="Lager", address=Address("Weg 1", "", "", ""))),
     "AF-80", WARNING, "ship_to.address.city"),
    ("DD mandate", sample_direct_debit, lambda i: setattr(i, "mandate_reference", ""), "BT-89",
     ERROR, "mandate_reference"),
    ("DD creditor ID", sample_direct_debit, lambda i: setattr(i, "creditor_id", ""), "BT-90",
     ERROR, "creditor_id"),
    ("DD creditor ID check", sample_direct_debit,
     lambda i: setattr(i, "creditor_id", "DE99ZZZ09999999999"), "BT-90", WARNING, "creditor_id"),
    ("DD debtor IBAN", sample_direct_debit, lambda i: setattr(i, "debtor_iban", ""), "BT-91",
     ERROR, "debtor_iban"),
    ("DD debtor IBAN check", sample_direct_debit,
     lambda i: setattr(i, "debtor_iban", "DE75512108001245126198"), "BT-91", ERROR, "debtor_iban"),
    ("discount percent", sample_de,
     lambda i: (setattr(i, "cash_discount_percent", D("100")), setattr(i, "cash_discount_days", 7)),
     "AF-42", ERROR, "cash_discount_percent"),
    ("line allowance value", sample_de,
     lambda i: setattr(i.items[0], "allowances_charges", [LineAllowanceCharge(False, reason="x")]),
     "BR-41", ERROR, "items.0"),
    ("line allowance percent > 100", sample_de,
     lambda i: setattr(i.items[1], "allowances_charges",
                       [LineAllowanceCharge(False, D("120"), reason="x")]),
     "BR-41", ERROR, "items.1"),
    ("line allowance reason", sample_de,
     lambda i: setattr(i.items[0], "allowances_charges", [LineAllowanceCharge(False, D("5"))]),
     "BR-42", ERROR, "items.0"),
    ("line charge value", sample_de,
     lambda i: setattr(i.items[0], "allowances_charges",
                       [LineAllowanceCharge(True, amount=D("-1"), reason="x")]),
     "BR-43", ERROR, "items.0"),
    ("line charge reason", sample_de,
     lambda i: setattr(i.items[0], "allowances_charges", [LineAllowanceCharge(True, D("5"))]),
     "BR-44", ERROR, "items.0"),
    ("line allowance exceeds line", sample_de,
     lambda i: setattr(i.items[0], "allowances_charges",
                       [LineAllowanceCharge(False, amount=D("5000"), reason="x")]),
     "AF-72", WARNING, "items.0"),
    ("discount days", sample_de, lambda i: setattr(i, "cash_discount_percent", D("2")), "AF-43",
     ERROR, "cash_discount_days"),
]


@pytest.mark.parametrize("desc,factory,mutate,code,level,field", RULES,
                         ids=[r[0] for r in RULES])
def test_rule(desc, factory, mutate, code, level, field):
    inv = factory()
    mutate(inv)
    findings = check_fields(inv)
    hits = [f for f in findings if f.code == code and f.level == level]
    assert hits, f"{code} ({level}) expected, found: {[str(f) for f in findings]}"
    assert any(f.field == field for f in hits), [f.field for f in hits]
    assert all(f.message and f.source == FIELDS for f in hits)


def test_at_thresholds_not_applied_to_germany():
    inv = sample_de()
    inv.buyer.vat_id = ""
    inv.items = [LineItem("Big", quantity=D("1"), unit_price=D("20000"), vat_rate=D("19"))]
    assert "AT-11-j" not in codes(check_fields(inv))


def test_at_small_business_without_uid_only_warns():
    inv = sample_small_business()
    inv.seller.address.country = "AT"
    findings = [f for f in check_fields(inv) if f.code == "AT-11-i"]
    assert [f.level for f in findings] == [WARNING]


def test_at_small_invoice_needs_no_buyer_uid():
    inv = sample_at()
    inv.buyer.vat_id = ""
    inv.items = [LineItem("Small", quantity=D("1"), unit_price=D("100"), vat_rate=D("20"))]
    assert "AT-11-j" not in codes(check_fields(inv))


def test_xrechnung_rules_only_for_xrechnung_profile():
    inv = sample_de()
    inv.buyer_reference = inv.seller.phone = ""
    assert not codes(check_fields(inv)) & {"BR-DE-15", "BR-DE-6"}


@pytest.mark.parametrize("iban,valid", [
    ("DE02120300000000202051", True), ("DE02 1203 0000 0000 2020 51", True),
    ("de02120300000000202051", True), ("AT611904300234573201", True),
    ("DE02120300000000202052", False), ("DE0212030000", False), ("", False),
    ("XX00INVALID", False),
])
def test_iban_valid(iban, valid):
    assert iban_valid(iban) is valid


@pytest.mark.parametrize("value,valid", [
    ("DE98ZZZ09999999999", True), ("de98 zzz0 9999 9999 99", True),
    ("DE99ZZZ09999999999", False), ("DE98ZZZ", False), ("", False),
])
def test_creditor_id_valid(value, valid):
    assert creditor_id_valid(value) is valid


def test_direct_debit_fields_not_required_for_credit_transfer():
    inv = sample_de()
    assert not codes(check_fields(inv)) & {"BT-89", "BT-90", "BT-91"}


def test_messages_in_german(german_ui):
    inv = sample_de()
    inv.number = ""
    inv.seller.name = ""
    msgs = {f.code: f.message for f in check_fields(inv)}
    assert msgs["BT-1"] == "Rechnungsnummer fehlt."
    assert msgs["BT-27"] == "Name des Rechnungsstellers fehlt."


def test_messages_in_english():
    inv = sample_de()
    inv.buyer.address.city = ""
    msgs = {f.code: f.message for f in check_fields(inv)}
    assert msgs["BR-DE-8"] == "City of the buyer is missing."


class TestReport:
    def test_properties_and_text(self):
        report = ValidationReport([Finding(ERROR, "A", "error a"),
                                   Finding(WARNING, "B", "hint b"), Finding(INFO, "C", "ok")])
        assert report.has_errors and len(report.errors) == 1 and len(report.warnings) == 1
        assert report.as_text() == "[Error] A: error a\n[Warning] B: hint b\n[Note] C: ok"
        assert report.as_text(errors_only=True) == "[Error] A: error a"

    def test_labels_translated(self, german_ui):
        finding = Finding(ERROR, "A", "x")
        assert str(finding) == "[Fehler] A: x" and finding.source_label == "Pflichtangaben"

    def test_empty(self):
        report = ValidationReport()
        assert not report.has_errors and report.as_text() == "No findings."


@pytest.mark.parametrize("change,code,level", [
    (lambda i: setattr(i.items[0], "base_quantity", D("0")), "BT-149", ERROR),
    (lambda i: setattr(i.prepayments[0], "number", ""), "BT-25", ERROR),
    (lambda i: setattr(i.prepayments[0], "net_amount", D("0")), "AF-90", ERROR),
    (lambda i: setattr(i.prepayments[0], "vat_category", "XX"), "AF-91", ERROR),
    (lambda i: setattr(i.prepayments[0], "vat_rate", D("0")), "AF-92", ERROR),
    (lambda i: setattr(i.prepayments[0], "issue_date", date(2027, 1, 1)), "AF-93", WARNING),
    (lambda i: setattr(i, "type_code", "386"), "AF-94", WARNING),
    (lambda i: (setattr(i, "type_code", "386"), setattr(i, "profile", "XRECHNUNG")),
     "BR-DE-17", ERROR),
])
def test_final_invoice_rules(change, code, level):
    from autoferd.samples import sample_final_invoice

    inv = sample_final_invoice()
    assert not [f for f in check_fields(inv) if f.level == ERROR]
    change(inv)
    assert code in codes(check_fields(inv), level)
