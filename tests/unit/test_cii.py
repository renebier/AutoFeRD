"""XML generation (UN/CEFACT CII D16B)."""

from datetime import date
from decimal import Decimal as D

import pytest
from lxml import etree

from autoferd.cii import NS, _number, build_xml, cash_discount_line, payment_terms_text
from autoferd.codes import BUSINESS_PROCESS_PEPPOL, PROFILES
from autoferd.model import Address, AllowanceCharge, LineAllowanceCharge, LineItem, Party
from autoferd.samples import (
    sample_direct_debit,
    sample_en,
    sample_reverse_charge,
    sample_xrechnung,
)
from autoferd.validate import check_xsd


def parse(inv) -> etree._Element:
    return etree.fromstring(build_xml(inv))


def text(root, path):
    return root.findtext(path, namespaces=NS)


def find_all(root, path):
    return root.findall(path, NS)


SETTLEMENT = ".//ram:ApplicableHeaderTradeSettlement"
SUMMATION = f"{SETTLEMENT}/ram:SpecifiedTradeSettlementHeaderMonetarySummation"


class TestFormatting:
    @pytest.mark.parametrize("value,expected", [
        ("19", "19"), ("19.00", "19"), ("3.50", "3.5"), ("0", "0"), ("0.000", "0"),
        ("1000", "1000"), ("199.90", "199.9"), ("0.0001", "0.0001"),
    ])
    def test_number(self, value, expected):
        assert _number(D(value)) == expected

    def test_xml_declaration_and_encoding(self, invoice):
        xml = build_xml(invoice)
        assert xml.startswith(b"<?xml version='1.0' encoding='UTF-8'?>")
        assert "Beispielstraße".encode() in xml

    def test_namespaces(self, invoice):
        root = parse(invoice)
        assert root.tag == f"{{{NS['rsm']}}}CrossIndustryInvoice"
        assert root.nsmap == NS


class TestHeader:
    def test_document(self, invoice):
        root = parse(invoice)
        assert text(root, "rsm:ExchangedDocument/ram:ID") == "RE-2026-0001"
        assert text(root, "rsm:ExchangedDocument/ram:TypeCode") == "380"
        dt = root.find("rsm:ExchangedDocument/ram:IssueDateTime/udt:DateTimeString", NS)
        assert dt.text == "20261127" and dt.get("format") == "102"
        assert text(root, "rsm:ExchangedDocument/ram:IncludedNote/ram:Content") == \
            "Vielen Dank für Ihren Auftrag."

    def test_no_note_element_when_empty(self, invoice):
        invoice.note = "   "
        assert find_all(parse(invoice), "rsm:ExchangedDocument/ram:IncludedNote") == []

    @pytest.mark.parametrize("profile", list(PROFILES))
    def test_guideline(self, invoice, profile):
        invoice.profile = profile
        root = parse(invoice)
        ctx = "rsm:ExchangedDocumentContext"
        assert text(root, f"{ctx}/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID") == \
            PROFILES[profile]["guideline"]
        bp = text(root, f"{ctx}/ram:BusinessProcessSpecifiedDocumentContextParameter/ram:ID")
        assert bp == (BUSINESS_PROCESS_PEPPOL if profile == "XRECHNUNG" else None)

    @pytest.mark.parametrize("type_code", ["380", "381", "384", "326"])
    def test_type_codes(self, invoice, type_code):
        invoice.type_code = type_code
        assert text(parse(invoice), "rsm:ExchangedDocument/ram:TypeCode") == type_code


class TestLines:
    def test_line_items(self, invoice):
        root = parse(invoice)
        lines = find_all(root, ".//ram:IncludedSupplyChainTradeLineItem")
        assert len(lines) == 3
        assert [text(li, "ram:AssociatedDocumentLineDocument/ram:LineID") for li in lines] == \
            ["1", "2", "3"]
        first = lines[0]
        assert text(first, "ram:SpecifiedTradeProduct/ram:SellerAssignedID") == "LIC-PRO"
        assert text(first, "ram:SpecifiedTradeProduct/ram:Name") == "Softwarelizenz AutoFERD Pro"
        assert text(first, ".//ram:NetPriceProductTradePrice/ram:ChargeAmount") == "199"
        qty = first.find(".//ram:BilledQuantity", NS)
        assert qty.text == "5" and qty.get("unitCode") == "C62"
        assert text(first, ".//ram:ApplicableTradeTax/ram:CategoryCode") == "S"
        assert text(first, ".//ram:ApplicableTradeTax/ram:RateApplicablePercent") == "19"
        assert text(first, ".//ram:LineTotalAmount") == "995.00"
        second = lines[1]
        assert second.find(".//ram:SellerAssignedID", NS) is None  # no item number
        assert second.find(".//ram:SpecifiedTradeProduct/ram:Description", NS) is None
        assert text(second, ".//ram:BilledQuantity") == "3.5"

    def test_category_o_line_without_rate(self, invoice):
        invoice.items = [LineItem("x", quantity=D("1"), unit_price=D("5"), vat_category="O")]
        root = parse(invoice)
        assert root.find(".//ram:IncludedSupplyChainTradeLineItem//ram:RateApplicablePercent",
                         NS) is None


class TestParties:
    def test_seller(self, invoice):
        root = parse(invoice)
        s = root.find(".//ram:SellerTradeParty", NS)
        assert text(s, "ram:Name") == "Muster Software GmbH"
        assert text(s, "ram:SpecifiedLegalOrganization/ram:ID") == "HRB 123456 B"
        assert text(s, "ram:PostalTradeAddress/ram:PostcodeCode") == "10115"
        assert text(s, "ram:PostalTradeAddress/ram:CountryID") == "DE"
        uri = s.find("ram:URIUniversalCommunication/ram:URIID", NS)
        assert uri.text == "rechnung@muster-software.example" and uri.get("schemeID") == "EM"
        regs = {r.get("schemeID"): r.text for r in find_all(s, "ram:SpecifiedTaxRegistration/ram:ID")}
        assert regs == {"VA": "DE123456789", "FC": "30/123/45678"}
        assert text(s, "ram:DefinedTradeContact/ram:PersonName") == "Erika Mustermann"

    def test_buyer(self, invoice):
        b = parse(invoice).find(".//ram:BuyerTradeParty", NS)
        assert text(b, "ram:Name") == "Beispiel Handel AG"
        assert text(b, "ram:PostalTradeAddress/ram:LineTwo") == "Gebäude B"
        assert text(b, "ram:SpecifiedTaxRegistration/ram:ID") == "DE987654321"
        # the tax number (FC) exists for the seller only
        assert b.find("ram:SpecifiedTaxRegistration/ram:ID[@schemeID='FC']", NS) is None

    def test_vat_id_normalised(self, invoice):
        invoice.seller.vat_id = "de 123 456 789"
        regs = find_all(parse(invoice), ".//ram:SellerTradeParty/ram:SpecifiedTaxRegistration/"
                        "ram:ID[@schemeID='VA']")
        assert regs[0].text == "DE123456789"

    def test_party_id(self, invoice):
        invoice.seller.party_id = "70012"
        assert text(parse(invoice), ".//ram:SellerTradeParty/ram:ID") == "70012"

    def test_contact_only_when_needed(self, invoice):
        invoice.seller.contact_name = invoice.seller.phone = ""
        assert parse(invoice).find(".//ram:SellerTradeParty/ram:DefinedTradeContact", NS) is None

    def test_country_defaults_to_de(self, invoice):
        invoice.buyer.address.country = ""
        assert text(parse(invoice), ".//ram:BuyerTradeParty//ram:CountryID") == "DE"


class TestAgreementDelivery:
    def test_references(self, invoice):
        invoice.buyer_reference = "04011000-12345-34"
        invoice.contract_reference = "V-2026-1"
        root = parse(invoice)
        agr = ".//ram:ApplicableHeaderTradeAgreement"
        assert text(root, f"{agr}/ram:BuyerReference") == "04011000-12345-34"
        assert text(root, f"{agr}/ram:BuyerOrderReferencedDocument/ram:IssuerAssignedID") == \
            "PO-4711"
        assert text(root, f"{agr}/ram:ContractReferencedDocument/ram:IssuerAssignedID") == \
            "V-2026-1"

    def test_delivery_date(self, invoice):
        root = parse(invoice)
        assert text(root, ".//ram:ActualDeliverySupplyChainEvent/ram:OccurrenceDateTime/"
                    "udt:DateTimeString") == "20261124"

    def test_period_instead_of_delivery_date(self):
        root = parse(sample_reverse_charge())
        assert root.find(".//ram:ActualDeliverySupplyChainEvent", NS) is None
        per = f"{SETTLEMENT}/ram:BillingSpecifiedPeriod"
        assert text(root, f"{per}/ram:StartDateTime/udt:DateTimeString") == "20261101"
        assert text(root, f"{per}/ram:EndDateTime/udt:DateTimeString") == "20261127"

    def test_incomplete_period_omitted(self, invoice):
        invoice.period_start = date(2026, 11, 1)
        assert parse(invoice).find(f"{SETTLEMENT}/ram:BillingSpecifiedPeriod", NS) is None

    def test_ship_to_for_intra_community_supply(self, invoice):
        invoice.buyer.address.country = "AT"
        invoice.items[0].vat_category = "K"
        ship = parse(invoice).find(".//ram:ShipToTradeParty", NS)
        assert ship is not None and text(ship, ".//ram:CountryID") == "AT"


class TestSettlement:
    def test_payment_means_sepa(self, invoice):
        invoice.bank.iban = "de02 1203 0000 0000 2020 51"
        root = parse(invoice)
        pm = f"{SETTLEMENT}/ram:SpecifiedTradeSettlementPaymentMeans"
        assert text(root, f"{pm}/ram:TypeCode") == "58"
        assert text(root, f"{pm}/ram:PayeePartyCreditorFinancialAccount/ram:IBANID") == \
            "DE02120300000000202051"
        assert text(root, f"{pm}/ram:PayeeSpecifiedCreditorFinancialInstitution/ram:BICID") == \
            "BYLADEM1001"

    def test_cash_without_account(self, invoice):
        invoice.payment_means = "10"
        pm = parse(invoice).find(f"{SETTLEMENT}/ram:SpecifiedTradeSettlementPaymentMeans", NS)
        assert text(pm, "ram:TypeCode") == "10"
        assert pm.find("ram:PayeePartyCreditorFinancialAccount", NS) is None

    def test_tax_breakdown(self, invoice):
        taxes = find_all(parse(invoice), f"{SETTLEMENT}/ram:ApplicableTradeTax")
        got = [(text(t, "ram:CategoryCode"), text(t, "ram:RateApplicablePercent"),
                text(t, "ram:BasisAmount"), text(t, "ram:CalculatedAmount")) for t in taxes]
        assert got == [("S", "19", "1327.50", "252.23"), ("S", "7", "79.80", "5.59")]

    def test_exemption_in_breakdown(self):
        tax = parse(sample_reverse_charge()).find(f"{SETTLEMENT}/ram:ApplicableTradeTax", NS)
        assert text(tax, "ram:CategoryCode") == "AE"
        assert text(tax, "ram:ExemptionReasonCode") == "VATEX-EU-AE"
        assert text(tax, "ram:ExemptionReason") == "Steuerschuldnerschaft des Leistungsempfängers"
        assert text(tax, "ram:RateApplicablePercent") == "0"

    def test_monetary_summation(self, invoice):
        invoice.prepaid_amount = D("100")
        root = parse(invoice)
        assert text(root, f"{SUMMATION}/ram:LineTotalAmount") == "1407.30"
        assert text(root, f"{SUMMATION}/ram:TaxBasisTotalAmount") == "1407.30"
        tax = root.find(f"{SUMMATION}/ram:TaxTotalAmount", NS)
        assert tax.text == "257.82" and tax.get("currencyID") == "EUR"
        assert text(root, f"{SUMMATION}/ram:GrandTotalAmount") == "1665.12"
        assert text(root, f"{SUMMATION}/ram:TotalPrepaidAmount") == "100.00"
        assert text(root, f"{SUMMATION}/ram:DuePayableAmount") == "1565.12"

    def test_no_prepaid_element_when_zero(self, invoice):
        assert parse(invoice).find(f"{SUMMATION}/ram:TotalPrepaidAmount", NS) is None

    def test_payment_terms_and_due_date(self, invoice):
        root = parse(invoice)
        terms = f"{SETTLEMENT}/ram:SpecifiedTradePaymentTerms"
        assert text(root, f"{terms}/ram:Description") == \
            "Zahlbar innerhalb von 14 Tagen ohne Abzug."
        assert text(root, f"{terms}/ram:DueDateDateTime/udt:DateTimeString") == "20261211"

    def test_preceding_invoice_reference(self, invoice):
        invoice.type_code = "381"
        invoice.preceding_invoice = "RE-2026-0000"
        invoice.preceding_invoice_date = date(2026, 10, 1)
        root = parse(invoice)
        ref = f"{SETTLEMENT}/ram:InvoiceReferencedDocument"
        assert text(root, f"{ref}/ram:IssuerAssignedID") == "RE-2026-0000"
        assert text(root, f"{ref}/ram:FormattedIssueDateTime/qdt:DateTimeString") == "20261001"


class TestSchemaVariants:
    """Many combinations of optional fields must stay XSD-valid (element order)."""

    @pytest.mark.parametrize("mutate", [
        lambda i: None,
        lambda i: setattr(i, "note", ""),
        lambda i: setattr(i, "payment_reference", "VZ-1"),
        lambda i: (setattr(i, "type_code", "381"), setattr(i, "preceding_invoice", "R-1"),
                   setattr(i, "preceding_invoice_date", date(2026, 1, 1))),
        lambda i: setattr(i, "prepaid_amount", D("10")),
        lambda i: (setattr(i, "delivery_date", None), setattr(i, "period_start", date(2026, 1, 1)),
                   setattr(i, "period_end", date(2026, 1, 31))),
        lambda i: setattr(i, "due_date", None),
        lambda i: setattr(i, "payment_terms", ""),
        lambda i: setattr(i, "payment_means", "10"),
        lambda i: setattr(i.bank, "bic", ""),
        lambda i: setattr(i.bank, "account_name", ""),
        lambda i: setattr(i.seller, "legal_id", ""),
        lambda i: setattr(i.seller, "party_id", "L-1"),
        lambda i: setattr(i.buyer, "party_id", "K-1"),
        lambda i: setattr(i.buyer, "contact_name", "Frau X"),
        lambda i: setattr(i.buyer, "email", ""),
        lambda i: setattr(i, "contract_reference", "V-1"),
        lambda i: setattr(i, "buyer_reference", "BR-1"),
        lambda i: setattr(i.items[0], "vat_category", "K"),
        lambda i: setattr(i.items[0], "vat_category", "E"),
        lambda i: [setattr(x, "vat_category", "O") for x in i.items],
        lambda i: setattr(i, "profile", "XRECHNUNG"),
        lambda i: setattr(i, "allowances_charges", [AllowanceCharge(False, D("5"), "Rabatt")]),
        lambda i: setattr(i, "allowances_charges", [AllowanceCharge(True, D("5"), "Versand")]),
        lambda i: (setattr(i, "cash_discount_percent", D("2")),
                   setattr(i, "cash_discount_days", 7)),
        lambda i: (setattr(i, "payment_means", "59"), setattr(i, "mandate_reference", "M1"),
                   setattr(i, "creditor_id", "DE98ZZZ09999999999"),
                   setattr(i, "debtor_iban", "DE75512108001245126199")),
        lambda i: setattr(i, "ship_to", Party(name="Lager",
                                              address=Address("Weg 1", "", "1", "X", "DE"))),
        lambda i: setattr(i, "language", "en"),
    ], ids=lambda f: "")
    def test_xsd_valid(self, invoice, mutate):
        mutate(invoice)
        assert check_xsd(build_xml(invoice)) == []

    def test_all_samples_xsd_valid(self, any_sample):
        assert check_xsd(build_xml(any_sample)) == []

    def test_xrechnung_sample(self):
        root = parse(sample_xrechnung())
        assert text(root, ".//ram:BuyerReference") == "04011000-12345-34"



class TestAllowancesCharges:
    def test_elements(self):
        root = parse(sample_direct_debit())
        acs = find_all(root, f"{SETTLEMENT}/ram:SpecifiedTradeAllowanceCharge")
        got = [(text(a, "ram:ChargeIndicator/udt:Indicator"), text(a, "ram:ActualAmount"),
                text(a, "ram:Reason"), text(a, "ram:CategoryTradeTax/ram:CategoryCode"),
                text(a, "ram:CategoryTradeTax/ram:RateApplicablePercent")) for a in acs]
        assert got == [("false", "50.00", "Treuerabatt", "S", "19"),
                       ("true", "12.50", "Versandkosten", "S", "19")]

    def test_summation(self):
        root = parse(sample_direct_debit())
        assert text(root, f"{SUMMATION}/ram:AllowanceTotalAmount") == "50.00"
        assert text(root, f"{SUMMATION}/ram:ChargeTotalAmount") == "12.50"
        line_total = D(text(root, f"{SUMMATION}/ram:LineTotalAmount"))
        assert D(text(root, f"{SUMMATION}/ram:TaxBasisTotalAmount")) == line_total - D("37.50")

    def test_no_totals_without_allowances(self, invoice):
        root = parse(invoice)
        assert root.find(f"{SUMMATION}/ram:AllowanceTotalAmount", NS) is None
        assert root.find(f"{SUMMATION}/ram:ChargeTotalAmount", NS) is None

    def test_amount_rounded_half_up_like_totals(self, invoice):
        invoice.allowances_charges = [AllowanceCharge(False, D("10.125"), "Rabatt")]
        root = parse(invoice)
        ac = find_all(root, f"{SETTLEMENT}/ram:SpecifiedTradeAllowanceCharge")[0]
        assert text(ac, "ram:ActualAmount") == "10.13"
        assert text(root, f"{SUMMATION}/ram:AllowanceTotalAmount") == "10.13"
        assert not check_xsd(build_xml(invoice))

    def test_only_charge(self, invoice):
        invoice.allowances_charges = [AllowanceCharge(True, D("4.90"), "Versand")]
        root = parse(invoice)
        assert text(root, f"{SUMMATION}/ram:ChargeTotalAmount") == "4.90"
        assert root.find(f"{SUMMATION}/ram:AllowanceTotalAmount", NS) is None

    def test_category_o_without_rate(self, invoice):
        invoice.items = [LineItem("x", quantity=D("1"), unit_price=D("50"), vat_category="O")]
        invoice.allowances_charges = [AllowanceCharge(False, D("5"), "Rabatt", "O")]
        ac = parse(invoice).find(f"{SETTLEMENT}/ram:SpecifiedTradeAllowanceCharge", NS)
        assert ac.find("ram:CategoryTradeTax/ram:RateApplicablePercent", NS) is None


class TestDirectDebit:
    def test_elements(self):
        root = parse(sample_direct_debit())
        stl = root.find(SETTLEMENT, NS)
        assert text(stl, "ram:CreditorReferenceID") == "DE98ZZZ09999999999"
        assert stl[0].tag.endswith("CreditorReferenceID")      # first child (XSD order)
        pm = stl.find("ram:SpecifiedTradeSettlementPaymentMeans", NS)
        assert text(pm, "ram:TypeCode") == "59"
        assert text(pm, "ram:PayerPartyDebtorFinancialAccount/ram:IBANID") == \
            "DE75512108001245126199"
        assert pm.find("ram:PayeePartyCreditorFinancialAccount", NS) is None
        assert text(stl, "ram:SpecifiedTradePaymentTerms/ram:DirectDebitMandateID") == \
            "MANDAT-2026-117"

    def test_direct_debit_fields_ignored_for_credit_transfer(self, invoice):
        invoice.mandate_reference, invoice.creditor_id = "M-1", "DE98ZZZ09999999999"
        invoice.debtor_iban = "DE75512108001245126199"
        root = parse(invoice)
        assert root.find(f"{SETTLEMENT}/ram:CreditorReferenceID", NS) is None
        assert root.find(".//ram:PayerPartyDebtorFinancialAccount", NS) is None
        assert root.find(".//ram:DirectDebitMandateID", NS) is None


class TestCashDiscount:
    def test_line_syntax(self, invoice):
        invoice.cash_discount_percent, invoice.cash_discount_days = D("2"), 14
        assert cash_discount_line(invoice) == "#SKONTO#TAGE=14#PROZENT=2.00#"

    def test_no_line_without_discount(self, invoice):
        assert cash_discount_line(invoice) == ""
        assert payment_terms_text(invoice) == "Zahlbar innerhalb von 14 Tagen ohne Abzug."

    def test_terms_text_ends_with_line_feed(self, invoice):
        invoice.cash_discount_percent, invoice.cash_discount_days = D("3"), 7
        assert payment_terms_text(invoice) == (
            "Zahlbar innerhalb von 14 Tagen ohne Abzug.\n#SKONTO#TAGE=7#PROZENT=3.00#\n")

    def test_discount_only(self, invoice):
        invoice.payment_terms = ""
        invoice.cash_discount_percent, invoice.cash_discount_days = D("2"), 10
        terms = parse(invoice).find(f"{SETTLEMENT}/ram:SpecifiedTradePaymentTerms", NS)
        assert text(terms, "ram:Description") == "#SKONTO#TAGE=10#PROZENT=2.00#\n"


class TestShipTo:
    def test_explicit_delivery_address(self):
        ship = parse(sample_direct_debit()).find(".//ram:ShipToTradeParty", NS)
        assert text(ship, "ram:Name") == "Beispiel Handel AG – Lager Nord"
        assert text(ship, "ram:PostalTradeAddress/ram:CityName") == "Hamburg"

    def test_no_ship_to_with_delivery_date_and_without_address(self, invoice):
        assert parse(invoice).find(".//ram:ShipToTradeParty", NS) is None

    def test_name_falls_back_to_buyer(self, invoice):
        invoice.ship_to = Party(address=Address("Hafen 1", "", "20457", "Hamburg", "DE"))
        ship = parse(invoice).find(".//ram:ShipToTradeParty", NS)
        assert text(ship, "ram:Name") == "Beispiel Handel AG"


class TestLanguage:
    def test_exemption_reason_in_english(self):
        tax = parse(sample_en()).find(f"{SETTLEMENT}/ram:ApplicableTradeTax", NS)
        assert text(tax, "ram:ExemptionReason") == (
            "Reverse charge: the recipient of the service is liable for VAT")


class TestLineAllowancesCharges:
    def test_elements_and_line_total(self, invoice):
        invoice.items[0].allowances_charges = [
            LineAllowanceCharge(False, D("10"), reason="Mengenrabatt"),
            LineAllowanceCharge(True, amount=D("12.5"), reason="Express")]
        line = parse(invoice).findall(".//ram:IncludedSupplyChainTradeLineItem", NS)[0]
        acs = line.findall(".//ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeAllowanceCharge",
                           NS)
        got = [(text(a, "ram:ChargeIndicator/udt:Indicator"), text(a, "ram:CalculationPercent"),
                text(a, "ram:BasisAmount"), text(a, "ram:ActualAmount"), text(a, "ram:Reason"))
               for a in acs]
        assert got == [("false", "10", "995.00", "99.50", "Mengenrabatt"),
                       ("true", None, None, "12.50", "Express")]
        assert text(line, ".//ram:LineTotalAmount") == "908.00"
        # line allowances are not document-level allowances
        assert parse(invoice).find(f"{SUMMATION}/ram:AllowanceTotalAmount", NS) is None

    def test_xsd_valid(self, invoice):
        invoice.items[1].allowances_charges = [LineAllowanceCharge(False, D("5"), reason="x")]
        assert check_xsd(build_xml(invoice)) == []


class TestFinalInvoice:
    def test_xml(self):
        from autoferd.samples import sample_final_invoice

        root = parse(sample_final_invoice())
        price = root.find(".//ram:NetPriceProductTradePrice", NS)
        basis = price.find("ram:BasisQuantity", NS)
        assert basis.text == "100" and basis.get("unitCode") == "P1"
        refs = find_all(root, f"{SETTLEMENT}/ram:InvoiceReferencedDocument")
        assert [text(r, "ram:IssuerAssignedID") for r in refs][:2] == ["AZ-01/26", "AZ-02/26"]
        assert text(refs[0], "ram:FormattedIssueDateTime/qdt:DateTimeString") == "20260202"
        assert text(root, f"{SUMMATION}/ram:TotalPrepaidAmount") == "147125.00"
        assert text(root, f"{SUMMATION}/ram:DuePayableAmount") == "912175.00"
        notes = [n.findtext("ram:Content", namespaces=NS)
                 for n in find_all(root, "rsm:ExchangedDocument/ram:IncludedNote")]
        assert notes[-1].startswith("Geleistete Anzahlungen (abgezogen):")
        assert "AZ-01/26 vom 02.02.2026: netto 23.333,33 €, USt 7 % 1.633,33 €" in notes[-1]
        assert notes[-1].endswith("Summe: netto 137.500,00 €, USt 9.625,00 €, brutto 147.125,00 €")

    def test_xsd_valid_and_no_basis_quantity_by_default(self, invoice):
        from autoferd.samples import sample_final_invoice

        assert check_xsd(build_xml(sample_final_invoice())) == []
        assert parse(invoice).find(".//ram:BasisQuantity", NS) is None
