"""Prüfkatalog: Rechnungsvarianten, die alle ZUGFeRD-/EN-16931-Regeln bestehen müssen.

Jede Variante deckt einen typischen Geschäftsfall ab (Steuerkategorien, Rechnungsarten,
Zahlungsarten, Profile, Sonderfälle). Die Varianten werden in
``tests/integration/test_compliance.py`` intern (XSD, Schematron, PDF/XML-Konsistenz)
und in ``tests/integration/test_mustang.py`` extern mit Mustang/veraPDF geprüft.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal as D

from autoferd.model import Address, Design, Invoice, LineItem, Party
from autoferd.samples import (
    demo_logo,
    sample_at,
    sample_de,
    sample_reverse_charge,
    sample_small_business,
    sample_xrechnung,
)

AT_BUYER = Party(name="Alpen Consulting GmbH", vat_id="ATU12345678",
                 address=Address("Ringstraße 5", "", "1010", "Wien", "AT"),
                 email="office@alpen-consulting.example")
CH_BUYER = Party(name="Helvetia Handels AG", address=Address("Bahnhofstrasse 1", "", "8001",
                 "Zürich", "CH"), email="einkauf@helvetia.example")


def _items(*specs) -> list[LineItem]:
    return [LineItem(name, quantity=D(q), unit=u, unit_price=D(p), vat_category=c,
                     vat_rate=D(r)) for name, q, u, p, c, r in specs]


def mixed_s_and_reverse_charge() -> Invoice:
    inv = sample_de()
    inv.buyer = AT_BUYER
    inv.items = _items(("Softwarelizenz (Inland)", "1", "C62", "500", "S", "19"),
                       ("Beratung (Reverse Charge)", "4", "HUR", "120", "AE", "0"))
    return inv


def zero_rated() -> Invoice:
    inv = sample_de()
    inv.items = _items(("Photovoltaikanlage 9,8 kWp inkl. Montage", "1", "SET", "14850", "Z",
                        "0"))
    return inv


def intra_community_supply() -> Invoice:
    inv = sample_de()
    inv.buyer = AT_BUYER
    inv.items = _items(("Industriedrucker Modell X", "2", "C62", "2390", "K", "0"))
    return inv


def export_third_country() -> Invoice:
    inv = sample_de()
    inv.buyer = CH_BUYER
    inv.order_reference = ""
    inv.items = _items(("Ersatzteilpaket", "10", "XPK", "89.5", "G", "0"))
    return inv


def not_subject_to_vat() -> Invoice:
    inv = sample_de()
    inv.buyer = CH_BUYER
    inv.items = _items(("Online-Schulung für Kunden im Drittland", "1", "LS", "1200", "O", "0"))
    return inv


def credit_note() -> Invoice:
    inv = sample_de()
    inv.type_code = "381"
    inv.number = "GS-2026-0001"
    inv.preceding_invoice = "RE-2026-0001"
    inv.preceding_invoice_date = date(2026, 11, 27)
    inv.items = _items(("Gutschrift Lizenz (Rückgabe 1 Arbeitsplatz)", "1", "C62", "199", "S",
                        "19"))
    return inv


def corrected_invoice() -> Invoice:
    inv = sample_de()
    inv.type_code = "384"
    inv.number = "RE-2026-0001-K"
    inv.preceding_invoice = "RE-2026-0001"
    inv.preceding_invoice_date = date(2026, 11, 27)
    return inv


def partial_invoice_with_prepayment() -> Invoice:
    inv = sample_de()
    inv.type_code = "326"
    inv.prepaid_amount = D("500")
    inv.payment_terms = "Restbetrag zahlbar innerhalb von 14 Tagen."
    return inv


def service_period_mixed_rates() -> Invoice:
    inv = sample_de()
    inv.delivery_date = None
    inv.period_start, inv.period_end = date(2026, 11, 1), date(2026, 11, 30)
    inv.items = _items(("Hosting November", "1", "MON", "79", "S", "19"),
                       ("Datenvolumen", "12.75", "KWH", "0.3125", "S", "19"),
                       ("Fachzeitschrift Abo", "1", "MON", "12.9", "S", "7"))
    return inv


def rounding_edge_cases() -> Invoice:
    inv = sample_de()
    inv.items = _items(("Schrauben", "3", "C62", "0.335", "S", "19"),
                       ("Muttern", "7", "C62", "0.0499", "S", "19"),
                       ("Unterlegscheiben", "1.5", "KGM", "2.125", "S", "7"))
    return inv


def negative_line_in_invoice() -> Invoice:
    inv = sample_de()
    inv.items = _items(("Wartungspauschale", "1", "LS", "300", "S", "19"),
                       ("Gutschrift Vormonat", "-1", "LS", "50", "S", "19"))
    return inv


def many_lines_multi_page() -> Invoice:
    inv = sample_de()
    inv.items = [LineItem(f"Artikel {i:03d}", f"Beschreibung {i}", D(str(i % 5 + 1)), "C62",
                          D("9.99"), "S", D("19" if i % 3 else "7"), f"A-{i:04d}")
                 for i in range(1, 46)]
    return inv


def cash_payment() -> Invoice:
    inv = sample_de()
    inv.payment_means = "10"
    inv.payment_terms = "Betrag dankend bar erhalten."
    return inv


def card_payment_no_bank() -> Invoice:
    inv = sample_de()
    inv.payment_means = "48"
    inv.bank.iban = inv.bank.bic = ""
    return inv


def xrechnung_service_period() -> Invoice:
    inv = sample_xrechnung()
    inv.delivery_date = None
    inv.period_start, inv.period_end = date(2026, 10, 1), date(2026, 10, 31)
    return inv


def xrechnung_credit_note() -> Invoice:
    inv = sample_xrechnung()
    inv.type_code = "381"
    inv.number = "GS-2026-0002"
    inv.preceding_invoice = "RE-2026-0003"
    inv.preceding_invoice_date = date(2026, 11, 20)
    return inv


def austria_reduced_rates() -> Invoice:
    inv = sample_at()
    inv.items = _items(("Projektberatung", "10", "HUR", "140", "S", "20"),
                       ("Fachbuch", "2", "C62", "45", "S", "10"),
                       ("Beherbergung Workshop", "2", "DAY", "110", "S", "13"))
    return inv


def design_and_left_logo() -> Invoice:
    inv = sample_de()
    inv.logo = demo_logo("MS", "Muster Software", (0, 112, 122), position="left",
                         width_mm=D("60"))
    inv.design = Design("#00707A", "Sehr geehrte Damen und Herren der {kunde},",
                        "Mit freundlichen Grüßen\n{ansprechpartner}",
                        "Geschäftsführung: Erika Mustermann · HRB 123456 B")
    return inv


def buyer_with_contact_and_ids() -> Invoice:
    inv = sample_de()
    inv.buyer.party_id = "K-10042"
    inv.buyer.legal_id = "HRB 98765"
    inv.contract_reference = "V-2026-17"
    inv.buyer_reference = "Abteilung Einkauf"
    return inv


VARIANTS: dict[str, Callable[[], Invoice]] = {
    "de-standard": sample_de,
    "at-standard": sample_at,
    "reverse-charge": sample_reverse_charge,
    "kleinunternehmer": sample_small_business,
    "xrechnung": sample_xrechnung,
    "mixed-s-ae": mixed_s_and_reverse_charge,
    "nullsatz-z": zero_rated,
    "innergemeinschaftlich-k": intra_community_supply,
    "ausfuhr-g": export_third_country,
    "nicht-steuerbar-o": not_subject_to_vat,
    "gutschrift-381": credit_note,
    "korrektur-384": corrected_invoice,
    "teilrechnung-326-anzahlung": partial_invoice_with_prepayment,
    "zeitraum-mischsaetze": service_period_mixed_rates,
    "rundung": rounding_edge_cases,
    "negative-position": negative_line_in_invoice,
    "mehrseitig": many_lines_multi_page,
    "barzahlung": cash_payment,
    "kartenzahlung": card_payment_no_bank,
    "xrechnung-zeitraum": xrechnung_service_period,
    "xrechnung-gutschrift": xrechnung_credit_note,
    "at-drei-saetze": austria_reduced_rates,
    "gestaltung-logo-links": design_and_left_logo,
    "kaeufer-kennungen": buyer_with_contact_and_ids,
}
