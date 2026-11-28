"""Eigene Prüfregeln (Pflichtangaben DE/AT/XRechnung) – tabellengesteuert."""

from datetime import date
from decimal import Decimal as D

import pytest

from autoferd.model import LineItem
from autoferd.samples import (
    sample_at,
    sample_de,
    sample_reverse_charge,
    sample_small_business,
    sample_xrechnung,
)
from autoferd.validate import ERROR, WARNING, Finding, ValidationReport, check_fields, iban_valid


def codes(findings, level=ERROR):
    return {f.code for f in findings if f.level == level}


def test_samples_have_no_field_errors(any_sample):
    assert codes(check_fields(any_sample)) == set()


# (Beschreibung, Fabrik, Änderung, erwarteter Code, Stufe, Feld)
RULES = [
    ("Nummer fehlt", sample_de, lambda i: setattr(i, "number", " "), "BT-1", ERROR, "number"),
    ("Rechnungsart", sample_de, lambda i: setattr(i, "type_code", "999"), "BT-3", ERROR, "type_code"),
    ("Profil", sample_de, lambda i: setattr(i, "profile", "FOO"), "AF-01", ERROR, "profile"),
    ("Währung", sample_de, lambda i: setattr(i, "currency", "USD"), "BT-5", WARNING, "currency"),
    ("Name Verkäufer", sample_de, lambda i: setattr(i.seller, "name", ""), "BT-27", ERROR,
     "seller.name"),
    ("Name Käufer", sample_de, lambda i: setattr(i.buyer, "name", ""), "BT-44", ERROR,
     "buyer.name"),
    ("Straße", sample_de, lambda i: setattr(i.buyer.address, "line1", ""), "AF-10", ERROR,
     "buyer.address.line1"),
    ("PLZ Verkäufer", sample_de, lambda i: setattr(i.seller.address, "postcode", ""), "BR-DE-4",
     ERROR, "seller.address.postcode"),
    ("Ort Käufer", sample_de, lambda i: setattr(i.buyer.address, "city", ""), "BR-DE-8", ERROR,
     "buyer.address.city"),
    ("Land", sample_de, lambda i: setattr(i.seller.address, "country", ""), "BT-40", ERROR,
     "seller.address.country"),
    ("E-Mail", sample_de, lambda i: setattr(i.buyer, "email", "kein-at"), "AF-11", WARNING,
     "buyer.email"),
    ("Kennung BR-CO-26", sample_small_business, lambda i: setattr(i.seller, "party_id", ""),
     "BR-CO-26", ERROR, "seller.vat_id"),
    ("Steuernr./USt-Id", sample_de,
     lambda i: (setattr(i.seller, "vat_id", ""), setattr(i.seller, "tax_number", "")),
     "BR-S-02", ERROR, "seller.vat_id"),
    ("USt-IdNr. Format", sample_de, lambda i: setattr(i.buyer, "vat_id", "123"), "BR-CO-09",
     ERROR, "buyer.vat_id"),
    ("USt-IdNr. DE-Muster", sample_de, lambda i: setattr(i.buyer, "vat_id", "DE12"), "AF-20",
     WARNING, "buyer.vat_id"),
    ("UID AT-Muster", sample_at, lambda i: setattr(i.buyer, "vat_id", "AT12345678"), "AF-20",
     WARNING, "buyer.vat_id"),
    ("Keine Positionen", sample_de, lambda i: setattr(i, "items", []), "BG-25", ERROR, "items"),
    ("Bezeichnung", sample_de, lambda i: setattr(i.items[1], "name", ""), "BT-153", ERROR,
     "items.1"),
    ("Einheit", sample_de, lambda i: setattr(i.items[0], "unit", "XYZ"), "BT-130", WARNING,
     "items.0"),
    ("Negativer Preis", sample_de, lambda i: setattr(i.items[0], "unit_price", D("-1")),
     "BR-27", ERROR, "items.0"),
    ("Menge 0", sample_de, lambda i: setattr(i.items[0], "quantity", D("0")), "BT-129", WARNING,
     "items.0"),
    ("Kategorie", sample_de, lambda i: setattr(i.items[0], "vat_category", "XX"), "BT-151",
     ERROR, "items.0"),
    ("Satz S", sample_de, lambda i: setattr(i.items[0], "vat_rate", D("0")), "BR-S-05", ERROR,
     "items.0"),
    ("RC ohne UID Käufer", sample_reverse_charge, lambda i: setattr(i.buyer, "vat_id", ""),
     "BR-AE-02", ERROR, "buyer.vat_id"),
    ("RC im Inland", sample_reverse_charge, lambda i: setattr(i.buyer.address, "country", "DE"),
     "AF-30", WARNING, "items"),
    ("igL ohne UID", sample_de,
     lambda i: (setattr(i.items[0], "vat_category", "K"), setattr(i.buyer, "vat_id", "")),
     "BR-IC-02", ERROR, "buyer.vat_id"),
    ("igL ohne Datum", sample_de,
     lambda i: (setattr(i.items[0], "vat_category", "K"), setattr(i, "delivery_date", None)),
     "BR-IC-11", ERROR, "delivery_date"),
    ("igL Inland", sample_de, lambda i: setattr(i.items[0], "vat_category", "K"), "AF-31",
     WARNING, "buyer.address.country"),
    ("Ausfuhr ohne UID", sample_de,
     lambda i: (setattr(i.items[0], "vat_category", "G"), setattr(i.seller, "vat_id", "")),
     "BR-G-02", ERROR, "seller.vat_id"),
    ("O gemischt", sample_de, lambda i: setattr(i.items[0], "vat_category", "O"), "BR-O-11",
     ERROR, "items"),
    ("O mit UID", sample_de, lambda i: [setattr(x, "vat_category", "O") for x in i.items],
     "BR-O-02", WARNING, "items"),
    ("Zeitraum unvollständig", sample_de, lambda i: setattr(i, "period_start", date(2026, 1, 1)),
     "BG-14", ERROR, "period_start"),
    ("Zeitraum verdreht", sample_de,
     lambda i: (setattr(i, "period_start", date(2026, 2, 1)),
                setattr(i, "period_end", date(2026, 1, 1))),
     "BR-29", ERROR, "period_start"),
    ("Kein Leistungsdatum", sample_de, lambda i: setattr(i, "delivery_date", None), "BT-72",
     WARNING, "delivery_date"),
    ("Keine Fälligkeit", sample_de,
     lambda i: (setattr(i, "due_date", None), setattr(i, "payment_terms", "")),
     "BR-CO-25", ERROR, "due_date"),
    ("Fällig vor Datum", sample_de, lambda i: setattr(i, "due_date", date(2026, 1, 1)), "AF-40",
     WARNING, "due_date"),
    ("Zahlungsart", sample_de, lambda i: setattr(i, "payment_means", "99"), "BT-81", ERROR,
     "payment_means"),
    ("IBAN fehlt", sample_de, lambda i: setattr(i.bank, "iban", ""), "BR-50", ERROR, "bank.iban"),
    ("IBAN falsch", sample_de, lambda i: setattr(i.bank, "iban", "DE00120300000000202051"),
     "BT-84", ERROR, "bank.iban"),
    ("Anzahlung zu hoch", sample_de, lambda i: setattr(i, "prepaid_amount", D("99999")), "AF-41",
     WARNING, "prepaid_amount"),
    ("Gutschrift ohne Bezug", sample_de, lambda i: setattr(i, "type_code", "381"), "BT-25",
     WARNING, "preceding_invoice"),
    ("AT UID Steller", sample_at, lambda i: setattr(i.seller, "vat_id", ""), "AT-11-i", ERROR,
     "seller.vat_id"),
    ("AT UID Empfänger", sample_at, lambda i: setattr(i.buyer, "vat_id", ""), "AT-11-j", ERROR,
     "buyer.vat_id"),
    ("Logo ungültig", sample_de, lambda i: setattr(i.logo, "data", "kaputt!!"), "AF-50",
     WARNING, "logo"),
    ("Logo-Position", sample_de, lambda i: setattr(i.logo, "position", "mitte"), "AF-51",
     WARNING, "logo"),
    ("XR Leitweg-ID", sample_xrechnung, lambda i: setattr(i, "buyer_reference", ""), "BR-DE-15",
     ERROR, "buyer_reference"),
    ("XR Kontakt", sample_xrechnung, lambda i: setattr(i.seller, "contact_name", ""), "BR-DE-5",
     ERROR, "seller.contact_name"),
    ("XR Telefon", sample_xrechnung, lambda i: setattr(i.seller, "phone", ""), "BR-DE-6", ERROR,
     "seller.phone"),
    ("XR E-Mail Steller", sample_xrechnung, lambda i: setattr(i.seller, "email", ""), "BR-DE-7",
     ERROR, "seller.email"),
    ("XR E-Mail Empfänger", sample_xrechnung, lambda i: setattr(i.buyer, "email", ""), "BT-49",
     ERROR, "buyer.email"),
]


@pytest.mark.parametrize("desc,factory,mutate,code,level,field", RULES,
                         ids=[r[0] for r in RULES])
def test_rule(desc, factory, mutate, code, level, field):
    inv = factory()
    mutate(inv)
    findings = check_fields(inv)
    hits = [f for f in findings if f.code == code and f.level == level]
    assert hits, f"{code} ({level}) erwartet, gefunden: {[str(f) for f in findings]}"
    assert any(f.field == field for f in hits), [f.field for f in hits]
    assert all(f.message and f.source == "Pflichtangaben" for f in hits)


def test_at_thresholds_not_applied_to_germany():
    inv = sample_de()
    inv.buyer.vat_id = ""
    inv.items = [LineItem("Groß", quantity=D("1"), unit_price=D("20000"), vat_rate=D("19"))]
    assert "AT-11-j" not in codes(check_fields(inv))


def test_at_small_invoice_needs_no_buyer_uid():
    inv = sample_at()
    inv.buyer.vat_id = ""
    inv.items = [LineItem("Klein", quantity=D("1"), unit_price=D("100"), vat_rate=D("20"))]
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


class TestReport:
    def test_properties_and_text(self):
        report = ValidationReport([Finding(ERROR, "A", "Fehler a"),
                                   Finding(WARNING, "B", "Hinweis b")])
        assert report.has_errors and len(report.errors) == 1 and len(report.warnings) == 1
        assert report.as_text() == "[Fehler] A: Fehler a\n[Warnung] B: Hinweis b"
        assert report.as_text(errors_only=True) == "[Fehler] A: Fehler a"

    def test_empty(self):
        report = ValidationReport()
        assert not report.has_errors and report.as_text() == "Keine Befunde."
