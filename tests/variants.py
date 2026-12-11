"""Compliance catalogue: invoice variants that must pass all ZUGFeRD / EN 16931 rules.

Every variant covers a typical business case (VAT categories, invoice types, payment
means, profiles, languages, special cases). The variants are checked internally in
``tests/integration/test_compliance.py`` (XSD, Schematron, PDF/XML consistency) and
externally with Mustang/veraPDF in ``tests/integration/test_mustang.py``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal as D

from autoferd.model import (
    Address,
    AllowanceCharge,
    Design,
    Invoice,
    LineAllowanceCharge,
    LineItem,
    Party,
)
from autoferd.samples import (
    demo_logo,
    sample_at,
    sample_de,
    sample_direct_debit,
    sample_en,
    sample_final_invoice,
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
    inv.design = Design("#00707A", "Sehr geehrte Damen und Herren der {customer},",
                        "Mit freundlichen Grüßen\n{contact}",
                        "Geschäftsführung: Erika Mustermann · HRB 123456 B")
    return inv


def buyer_with_contact_and_ids() -> Invoice:
    inv = sample_de()
    inv.buyer.party_id = "K-10042"
    inv.buyer.legal_id = "HRB 98765"
    inv.contract_reference = "V-2026-17"
    inv.buyer_reference = "Abteilung Einkauf"
    return inv


def allowances_mixed_rates() -> Invoice:
    inv = sample_de()
    inv.allowances_charges = [
        AllowanceCharge(False, D("100"), "Projektrabatt", "S", D("19")),
        AllowanceCharge(False, D("5.55"), "Rabatt Fachbuch", "S", D("7")),
        AllowanceCharge(True, D("6.90"), "Verpackung", "S", D("19")),
    ]
    return inv


def xrechnung_discount_and_charge() -> Invoice:
    inv = sample_xrechnung()
    inv.cash_discount_percent, inv.cash_discount_days = D("3"), 7
    inv.allowances_charges = [AllowanceCharge(True, D("15"), "Versandkosten", "S", D("19"))]
    return inv


def xrechnung_direct_debit() -> Invoice:
    inv = sample_xrechnung()
    inv.payment_means = "59"
    inv.mandate_reference = "MANDAT-BUND-7"
    inv.creditor_id = "DE98ZZZ09999999999"
    inv.debtor_iban = "DE75512108001245126199"
    return inv


def english_standard_rated() -> Invoice:
    inv = sample_de()
    inv.language = "en"
    inv.number = "INV-2026-0200"
    inv.payment_terms = "Payable within 14 days without deduction."
    inv.cash_discount_percent, inv.cash_discount_days = D("2"), 7
    return inv


def english_small_business_austria() -> Invoice:
    inv = sample_small_business()
    inv.language = "en"
    inv.seller.address = Address("Hauptplatz 3", "", "8010", "Graz", "AT")
    inv.bank.iban = "AT611904300234573201"
    return inv


def line_allowances_and_charges() -> Invoice:
    inv = sample_de()
    inv.items[0].allowances_charges = [
        LineAllowanceCharge(False, D("10"), reason="Mengenrabatt"),
        LineAllowanceCharge(True, amount=D("12.50"), reason="Expresszuschlag")]
    inv.items[2].allowances_charges = [LineAllowanceCharge(False, amount=D("5"),
                                                           reason="Treuerabatt")]
    return inv


def xrechnung_line_discount() -> Invoice:
    inv = sample_xrechnung()
    inv.items[1].allowances_charges = [LineAllowanceCharge(False, D("15"),
                                                           reason="Rahmenvertragsrabatt")]
    return inv


def english_reduced_rate_line_discount() -> Invoice:
    inv = sample_de()
    inv.language = "en"
    inv.number = "INV-2026-0300"
    inv.default_vat_rate = D("7")
    inv.items = [LineItem("Specialist book E-invoicing", "", D("20"), "C62", D("39.90"), "S",
                          D("7"), "BK-01",
                          [LineAllowanceCharge(False, D("5"), reason="Bulk discount")])]
    return inv


def small_business_line_discount() -> Invoice:
    inv = sample_small_business()
    inv.items[0].allowances_charges = [LineAllowanceCharge(False, amount=D("50"),
                                                           reason="Neukundenrabatt")]
    return inv


def xrechnung_final_invoice() -> Invoice:
    inv = sample_final_invoice()
    inv.profile = "XRECHNUNG"
    inv.buyer_reference = "04011000-12345-34"
    return inv


def english_final_invoice() -> Invoice:
    inv = sample_final_invoice()
    inv.language = "en"
    return inv


def prepayment_invoice() -> Invoice:
    inv = sample_final_invoice()
    inv.type_code = "386"
    inv.number = "AZ-19/26"
    inv.prepayments = []
    inv.items = [LineItem("Abschlag 2 – Drehbuchfassung", "", D("1"), "LS", D("35000"), "S",
                          D("7"))]
    return inv


def xrechnung_prepayment_invoice() -> Invoice:
    """XRechnung does not allow type 386 (BR-DE-17): prepayments are partial invoices."""
    inv = prepayment_invoice()
    inv.type_code = "326"
    inv.profile = "XRECHNUNG"
    inv.buyer_reference = "04011000-12345-34"
    return inv


def company_details_top_ag_board() -> Invoice:
    """AG with board, supervisory board chair and register court as a block at the top
    (section 80 AktG); long texts wrap instead of being cut off."""
    inv = sample_de()
    inv.seller.name = "Muster Software Holding AG"
    inv.seller.managing_directors = ("Dr. Erika Mustermann (Vorsitzende), Max Beispiel, "
                                     "Lena Beispiel")
    inv.seller.supervisory_board_chair = "Prof. Dr. Hans Aufsicht"
    inv.seller.legal_id = "HRB 987654 B"
    inv.design.legal_info_top = True
    inv.design.footer_note = ("Es gelten unsere Allgemeinen Geschäftsbedingungen in der zum "
                              "Zeitpunkt des Vertragsschlusses gültigen Fassung, abrufbar "
                              "unter muster.example/agb.")
    return inv


def xrechnung_company_details_english() -> Invoice:
    """Company details (BT-33) in an English XRechnung."""
    inv = sample_xrechnung()
    inv.language = "en"
    inv.seller.managing_directors = "Erika Mustermann"
    inv.seller.register_court = "Amtsgericht Berlin-Charlottenburg"
    inv.seller.legal_id = inv.seller.legal_id or "HRB 123456 B"
    return inv


VARIANTS: dict[str, Callable[[], Invoice]] = {
    "de-standard": sample_de,
    "at-standard": sample_at,
    "reverse-charge": sample_reverse_charge,
    "small-business": sample_small_business,
    "xrechnung": sample_xrechnung,
    "mixed-s-ae": mixed_s_and_reverse_charge,
    "zero-rated-z": zero_rated,
    "intra-community-k": intra_community_supply,
    "export-g": export_third_country,
    "not-subject-o": not_subject_to_vat,
    "credit-note-381": credit_note,
    "corrected-384": corrected_invoice,
    "partial-326-prepaid": partial_invoice_with_prepayment,
    "period-mixed-rates": service_period_mixed_rates,
    "rounding": rounding_edge_cases,
    "negative-line": negative_line_in_invoice,
    "multi-page": many_lines_multi_page,
    "cash": cash_payment,
    "card": card_payment_no_bank,
    "xrechnung-period": xrechnung_service_period,
    "xrechnung-credit-note": xrechnung_credit_note,
    "at-three-rates": austria_reduced_rates,
    "design-left-logo": design_and_left_logo,
    "buyer-identifiers": buyer_with_contact_and_ids,
    "direct-debit-discount-ship-to": sample_direct_debit,
    "allowances-mixed-rates": allowances_mixed_rates,
    "xrechnung-discount-charge": xrechnung_discount_and_charge,
    "xrechnung-direct-debit": xrechnung_direct_debit,
    "english-reverse-charge": sample_en,
    "english-standard-discount": english_standard_rated,
    "english-small-business-at": english_small_business_austria,
    "line-allowances-charges": line_allowances_and_charges,
    "xrechnung-line-discount": xrechnung_line_discount,
    "english-reduced-rate-line-discount": english_reduced_rate_line_discount,
    "small-business-line-discount": small_business_line_discount,
    "final-invoice-prepayments": sample_final_invoice,
    "xrechnung-final-invoice": xrechnung_final_invoice,
    "english-final-invoice": english_final_invoice,
    "prepayment-invoice-386": prepayment_invoice,
    "xrechnung-prepayment-invoice-326": xrechnung_prepayment_invoice,
    "company-details-top-ag": company_details_top_ag_board,
    "xrechnung-company-details-en": xrechnung_company_details_english,
}
