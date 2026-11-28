"""Erzeugung des ZUGFeRD-/Factur-X-XML (UN/CEFACT Cross Industry Invoice D16B).

Unterstützte Profile: EN 16931 und XRECHNUNG (XRechnung 3.0, CII-Syntax).
Die Elementreihenfolge folgt dem XSD von Factur-X 1.09.2 / ZUGFeRD 2.5.2.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from lxml import etree

from .calc import Totals, compute, effective_rate, line_net
from .codes import BUSINESS_PROCESS_PEPPOL, PROFILES
from .model import Invoice, Party

NS = {
    "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
    "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
    "qdt": "urn:un:unece:uncefact:data:standard:QualifiedDataType:100",
    "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
}


def _q(prefix: str, tag: str) -> str:
    return f"{{{NS[prefix]}}}{tag}"


def _sub(parent: etree._Element, tag: str, text: str | None = None, **attrib) -> etree._Element:
    prefix, local = tag.split(":")
    el = etree.SubElement(parent, _q(prefix, local), {k: v for k, v in attrib.items() if v})
    if text is not None:
        el.text = text
    return el


def _amount(value: Decimal) -> str:
    return format(value.quantize(Decimal("0.01")), "f")


def _number(value: Decimal) -> str:
    """Mengen/Preise/Sätze ohne unnötige Nachkommastellen (z. B. 19 statt 19.00)."""
    text = format(value.normalize(), "f")
    return text if text not in ("-0",) else "0"


def _date(parent: etree._Element, tag: str, value: date, qualified: bool = False) -> None:
    el = _sub(parent, tag)
    prefix = "qdt" if qualified else "udt"
    _sub(el, f"{prefix}:DateTimeString", value.strftime("%Y%m%d"), format="102")


def _has_text(*values: str) -> bool:
    return any(v and v.strip() for v in values)


def build_xml(invoice: Invoice, totals: Totals | None = None) -> bytes:
    """Gibt das XML als UTF-8-Bytes (mit XML-Deklaration) zurück."""
    totals = totals or compute(invoice)
    profile = PROFILES[invoice.profile]
    cur = invoice.currency
    has_category_o = any(i.vat_category == "O" for i in invoice.items)

    root = etree.Element(_q("rsm", "CrossIndustryInvoice"), nsmap=NS)

    # --- Kontext (BT-23, BT-24) ---------------------------------------------
    ctx = _sub(root, "rsm:ExchangedDocumentContext")
    if invoice.profile == "XRECHNUNG":
        bp = _sub(ctx, "ram:BusinessProcessSpecifiedDocumentContextParameter")
        _sub(bp, "ram:ID", BUSINESS_PROCESS_PEPPOL)
    gl = _sub(ctx, "ram:GuidelineSpecifiedDocumentContextParameter")
    _sub(gl, "ram:ID", profile["guideline"])

    # --- Dokumentkopf (BT-1, BT-3, BT-2, BT-22) ------------------------------
    doc = _sub(root, "rsm:ExchangedDocument")
    _sub(doc, "ram:ID", invoice.number.strip())
    _sub(doc, "ram:TypeCode", invoice.type_code)
    _date(doc, "ram:IssueDateTime", invoice.issue_date)
    if invoice.note.strip():
        note = _sub(doc, "ram:IncludedNote")
        _sub(note, "ram:Content", invoice.note.strip())

    tx = _sub(root, "rsm:SupplyChainTradeTransaction")

    # --- Positionen (BG-25) ----------------------------------------------------
    for idx, item in enumerate(invoice.items, start=1):
        li = _sub(tx, "ram:IncludedSupplyChainTradeLineItem")
        ldoc = _sub(li, "ram:AssociatedDocumentLineDocument")
        _sub(ldoc, "ram:LineID", str(idx))
        prod = _sub(li, "ram:SpecifiedTradeProduct")
        if item.item_id.strip():
            _sub(prod, "ram:SellerAssignedID", item.item_id.strip())
        _sub(prod, "ram:Name", item.name.strip())
        if item.description.strip():
            _sub(prod, "ram:Description", item.description.strip())
        agr = _sub(li, "ram:SpecifiedLineTradeAgreement")
        price = _sub(agr, "ram:NetPriceProductTradePrice")
        _sub(price, "ram:ChargeAmount", _number(item.unit_price))
        dlv = _sub(li, "ram:SpecifiedLineTradeDelivery")
        _sub(dlv, "ram:BilledQuantity", _number(item.quantity), unitCode=item.unit)
        stl = _sub(li, "ram:SpecifiedLineTradeSettlement")
        tax = _sub(stl, "ram:ApplicableTradeTax")
        _sub(tax, "ram:TypeCode", "VAT")
        _sub(tax, "ram:CategoryCode", item.vat_category)
        rate = effective_rate(item)
        if rate is not None:
            _sub(tax, "ram:RateApplicablePercent", _number(rate))
        summ = _sub(stl, "ram:SpecifiedTradeSettlementLineMonetarySummation")
        _sub(summ, "ram:LineTotalAmount", _amount(line_net(item)))

    # --- Vereinbarungen: Käuferreferenz, Parteien, Referenzen ----------------
    agr = _sub(tx, "ram:ApplicableHeaderTradeAgreement")
    if invoice.buyer_reference.strip():
        _sub(agr, "ram:BuyerReference", invoice.buyer_reference.strip())
    _party(agr, "ram:SellerTradeParty", invoice.seller, seller=True,
           with_contact=invoice.profile == "XRECHNUNG" or _has_text(
               invoice.seller.contact_name, invoice.seller.phone),
           omit_vat_id=has_category_o)
    _party(agr, "ram:BuyerTradeParty", invoice.buyer, seller=False,
           with_contact=_has_text(invoice.buyer.contact_name),
           omit_vat_id=has_category_o)
    if invoice.order_reference.strip():
        ref = _sub(agr, "ram:BuyerOrderReferencedDocument")
        _sub(ref, "ram:IssuerAssignedID", invoice.order_reference.strip())
    if invoice.contract_reference.strip():
        ref = _sub(agr, "ram:ContractReferencedDocument")
        _sub(ref, "ram:IssuerAssignedID", invoice.contract_reference.strip())

    # --- Lieferung (BT-72, BT-80) ---------------------------------------------
    dlv = _sub(tx, "ram:ApplicableHeaderTradeDelivery")
    # Lieferanschrift (BG-13/BG-15) = Empfängeranschrift, wenn
    #  * innergemeinschaftliche Lieferung (BR-IC-12: Lieferland erforderlich) oder
    #  * kein Lieferdatum (z. B. Leistungszeitraum) – sonst bliebe das Pflichtelement leer
    #    (Warnung PEPPOL-EN16931-R008 „Document MUST not contain empty elements“).
    if any(i.vat_category == "K" for i in invoice.items) or not invoice.delivery_date:
        ship = _sub(dlv, "ram:ShipToTradeParty")
        _sub(ship, "ram:Name", invoice.buyer.name.strip())
        _address(ship, invoice.buyer)
    if invoice.delivery_date:
        ev = _sub(dlv, "ram:ActualDeliverySupplyChainEvent")
        _date(ev, "ram:OccurrenceDateTime", invoice.delivery_date)

    # --- Abrechnung ---------------------------------------------------------
    stl = _sub(tx, "ram:ApplicableHeaderTradeSettlement")
    if invoice.payment_reference.strip():
        _sub(stl, "ram:PaymentReference", invoice.payment_reference.strip())
    _sub(stl, "ram:InvoiceCurrencyCode", cur)

    if invoice.payment_means:
        pm = _sub(stl, "ram:SpecifiedTradeSettlementPaymentMeans")
        _sub(pm, "ram:TypeCode", invoice.payment_means)
        if invoice.bank.iban.strip() and invoice.payment_means in ("58", "30"):
            acc = _sub(pm, "ram:PayeePartyCreditorFinancialAccount")
            _sub(acc, "ram:IBANID", invoice.bank.iban.replace(" ", "").upper())
            if invoice.bank.account_name.strip():
                _sub(acc, "ram:AccountName", invoice.bank.account_name.strip())
            if invoice.bank.bic.strip():
                inst = _sub(pm, "ram:PayeeSpecifiedCreditorFinancialInstitution")
                _sub(inst, "ram:BICID", invoice.bank.bic.replace(" ", "").upper())

    for b in totals.breakdown:
        tax = _sub(stl, "ram:ApplicableTradeTax")
        _sub(tax, "ram:CalculatedAmount", _amount(b.tax))
        _sub(tax, "ram:TypeCode", "VAT")
        if b.exemption_reason:
            _sub(tax, "ram:ExemptionReason", b.exemption_reason)
        _sub(tax, "ram:BasisAmount", _amount(b.basis))
        _sub(tax, "ram:CategoryCode", b.category)
        if b.exemption_code:
            _sub(tax, "ram:ExemptionReasonCode", b.exemption_code)
        if b.rate is not None:
            _sub(tax, "ram:RateApplicablePercent", _number(b.rate))

    if invoice.period_start and invoice.period_end:
        per = _sub(stl, "ram:BillingSpecifiedPeriod")
        _date(per, "ram:StartDateTime", invoice.period_start)
        _date(per, "ram:EndDateTime", invoice.period_end)

    if invoice.payment_terms.strip() or invoice.due_date:
        terms = _sub(stl, "ram:SpecifiedTradePaymentTerms")
        if invoice.payment_terms.strip():
            _sub(terms, "ram:Description", invoice.payment_terms.strip())
        if invoice.due_date:
            _date(terms, "ram:DueDateDateTime", invoice.due_date)

    summ = _sub(stl, "ram:SpecifiedTradeSettlementHeaderMonetarySummation")
    _sub(summ, "ram:LineTotalAmount", _amount(totals.line_total))
    _sub(summ, "ram:TaxBasisTotalAmount", _amount(totals.tax_basis_total))
    _sub(summ, "ram:TaxTotalAmount", _amount(totals.tax_total), currencyID=cur)
    _sub(summ, "ram:GrandTotalAmount", _amount(totals.grand_total))
    if totals.prepaid:
        _sub(summ, "ram:TotalPrepaidAmount", _amount(totals.prepaid))
    _sub(summ, "ram:DuePayableAmount", _amount(totals.due_payable))

    if invoice.preceding_invoice.strip():
        ref = _sub(stl, "ram:InvoiceReferencedDocument")
        _sub(ref, "ram:IssuerAssignedID", invoice.preceding_invoice.strip())
        if invoice.preceding_invoice_date:
            _date(ref, "ram:FormattedIssueDateTime", invoice.preceding_invoice_date,
                  qualified=True)

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def _party(parent, tag: str, party: Party, *, seller: bool, with_contact: bool,
           omit_vat_id: bool) -> None:
    el = _sub(parent, tag)
    if party.party_id.strip():
        _sub(el, "ram:ID", party.party_id.strip())
    _sub(el, "ram:Name", party.name.strip())
    if party.legal_id.strip():
        org = _sub(el, "ram:SpecifiedLegalOrganization")
        _sub(org, "ram:ID", party.legal_id.strip())
    if with_contact:
        contact = _sub(el, "ram:DefinedTradeContact")
        if party.contact_name.strip():
            _sub(contact, "ram:PersonName", party.contact_name.strip())
        if party.phone.strip():
            tel = _sub(contact, "ram:TelephoneUniversalCommunication")
            _sub(tel, "ram:CompleteNumber", party.phone.strip())
        if party.email.strip():
            mail = _sub(contact, "ram:EmailURIUniversalCommunication")
            _sub(mail, "ram:URIID", party.email.strip())
    _address(el, party)
    if party.email.strip():
        uri = _sub(el, "ram:URIUniversalCommunication")
        _sub(uri, "ram:URIID", party.email.strip(), schemeID="EM")
    if party.vat_id.strip() and not omit_vat_id:
        reg = _sub(el, "ram:SpecifiedTaxRegistration")
        _sub(reg, "ram:ID", party.vat_id.replace(" ", "").upper(), schemeID="VA")
    if seller and party.tax_number.strip():
        reg = _sub(el, "ram:SpecifiedTaxRegistration")
        _sub(reg, "ram:ID", party.tax_number.strip(), schemeID="FC")


def _address(parent, party: Party) -> None:
    a = party.address
    addr = _sub(parent, "ram:PostalTradeAddress")
    if a.postcode.strip():
        _sub(addr, "ram:PostcodeCode", a.postcode.strip())
    if a.line1.strip():
        _sub(addr, "ram:LineOne", a.line1.strip())
    if a.line2.strip():
        _sub(addr, "ram:LineTwo", a.line2.strip())
    if a.city.strip():
        _sub(addr, "ram:CityName", a.city.strip())
    _sub(addr, "ram:CountryID", (a.country or "DE").upper())
