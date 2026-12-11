"""Generation of the ZUGFeRD / Factur-X XML (UN/CEFACT Cross Industry Invoice D16B).

Supported profiles: EN 16931 and XRECHNUNG (XRechnung 3.0, CII syntax).
The element order follows the XSD of Factur-X 1.09.2 / ZUGFeRD 2.5.2.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from lxml import etree

from .calc import Totals, compute, effective_rate, line_ac_amount, line_base, line_net, q2
from .codes import BUSINESS_PROCESS_PEPPOL, PAYMENT_MEANS_DIRECT_DEBIT, PROFILES, TAX_TYPE_CODE
from .legal import legal_info_text
from .model import AllowanceCharge, Invoice, LineAllowanceCharge, Party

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
    """Amount with two decimals, rounded half up like ``calc.q2``."""
    return format(q2(value), "f")


def _number(value: Decimal) -> str:
    """Quantities/prices/rates without needless decimals (e.g. 19 instead of 19.00)."""
    text = format(value.normalize(), "f")
    return text if text not in ("-0",) else "0"


def _date(parent: etree._Element, tag: str, value: date, qualified: bool = False) -> None:
    el = _sub(parent, tag)
    prefix = "qdt" if qualified else "udt"
    _sub(el, f"{prefix}:DateTimeString", value.strftime("%Y%m%d"), format="102")


def _has_text(*values: str) -> bool:
    return any(v and v.strip() for v in values)


def _clean_iban(value: str) -> str:
    return value.replace(" ", "").upper()


def cash_discount_line(invoice: Invoice) -> str:
    """Early payment discount in the structured XRechnung syntax (``#SKONTO#…#``).

    The syntax is defined by the XRechnung specification (BT-20) and is also
    understood by many German ZUGFeRD receivers. Empty if no discount is agreed.
    """
    if invoice.cash_discount_percent <= 0 or invoice.cash_discount_days <= 0:
        return ""
    percent = invoice.cash_discount_percent.quantize(Decimal("0.01"))
    return f"#SKONTO#TAGE={invoice.cash_discount_days}#PROZENT={percent}#"


def payment_terms_text(invoice: Invoice) -> str:
    """Content of BT-20: free text followed by the structured discount line."""
    parts = [invoice.payment_terms.strip()] if invoice.payment_terms.strip() else []
    discount = cash_discount_line(invoice)
    if discount:
        # XRechnung (BR-DE-18) requires each structured line to end with a line feed
        parts.append(discount)
        return "\n".join(parts) + "\n"
    return "\n".join(parts)


def build_xml(invoice: Invoice, totals: Totals | None = None) -> bytes:
    """Return the XML as UTF-8 bytes (with XML declaration)."""
    totals = totals or compute(invoice)
    profile = PROFILES[invoice.profile]
    cur = invoice.currency
    has_category_o = any(i.vat_category == "O" for i in invoice.items)
    direct_debit = invoice.payment_means in PAYMENT_MEANS_DIRECT_DEBIT

    root = etree.Element(_q("rsm", "CrossIndustryInvoice"), nsmap=NS)

    # --- Context (BT-23, BT-24) ------------------------------------------------
    ctx = _sub(root, "rsm:ExchangedDocumentContext")
    if invoice.profile == "XRECHNUNG":
        bp = _sub(ctx, "ram:BusinessProcessSpecifiedDocumentContextParameter")
        _sub(bp, "ram:ID", BUSINESS_PROCESS_PEPPOL)
    gl = _sub(ctx, "ram:GuidelineSpecifiedDocumentContextParameter")
    _sub(gl, "ram:ID", profile["guideline"])

    # --- Document header (BT-1, BT-3, BT-2, BT-22) -------------------------------
    doc = _sub(root, "rsm:ExchangedDocument")
    _sub(doc, "ram:ID", invoice.number.strip())
    _sub(doc, "ram:TypeCode", invoice.type_code)
    _date(doc, "ram:IssueDateTime", invoice.issue_date)
    if invoice.note.strip():
        note = _sub(doc, "ram:IncludedNote")
        _sub(note, "ram:Content", invoice.note.strip())
    if invoice.prepayments:
        # The deducted prepayments with their VAT must be part of the invoice
        # (section 14(5) UStG); EN 16931 has no structured group for them, so they are
        # stated as an invoice note (BT-22) in addition to the references (BG-3).
        from .pdf_render import prepayment_note

        note = _sub(doc, "ram:IncludedNote")
        _sub(note, "ram:Content", prepayment_note(invoice, totals))

    tx = _sub(root, "rsm:SupplyChainTradeTransaction")

    # --- Invoice lines (BG-25) ---------------------------------------------------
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
        if item.base_quantity != 1:
            _sub(price, "ram:BasisQuantity", _number(item.base_quantity),     # BT-149
                 unitCode=item.unit)                                          # BT-150
        dlv = _sub(li, "ram:SpecifiedLineTradeDelivery")
        _sub(dlv, "ram:BilledQuantity", _number(item.quantity), unitCode=item.unit)
        stl = _sub(li, "ram:SpecifiedLineTradeSettlement")
        _trade_tax(stl, "ram:ApplicableTradeTax", item.vat_category, effective_rate(item))
        base = line_base(item)
        for ac in item.allowances_charges:   # BG-27 / BG-28
            _line_allowance_charge(stl, ac, base)
        summ = _sub(stl, "ram:SpecifiedTradeSettlementLineMonetarySummation")
        _sub(summ, "ram:LineTotalAmount", _amount(line_net(item)))

    # --- Agreement: buyer reference, parties, references -------------------------
    agr = _sub(tx, "ram:ApplicableHeaderTradeAgreement")
    if invoice.buyer_reference.strip():
        _sub(agr, "ram:BuyerReference", invoice.buyer_reference.strip())
    _party(agr, "ram:SellerTradeParty", invoice.seller, seller=True,
           with_contact=invoice.profile == "XRECHNUNG" or _has_text(
               invoice.seller.contact_name, invoice.seller.phone),
           omit_vat_id=has_category_o,
           legal_text=legal_info_text(invoice.seller, invoice.language))
    _party(agr, "ram:BuyerTradeParty", invoice.buyer, seller=False,
           with_contact=_has_text(invoice.buyer.contact_name),
           omit_vat_id=has_category_o)
    if invoice.order_reference.strip():
        ref = _sub(agr, "ram:BuyerOrderReferencedDocument")
        _sub(ref, "ram:IssuerAssignedID", invoice.order_reference.strip())
    if invoice.contract_reference.strip():
        ref = _sub(agr, "ram:ContractReferencedDocument")
        _sub(ref, "ram:IssuerAssignedID", invoice.contract_reference.strip())

    # --- Delivery (BG-13, BT-72) --------------------------------------------------
    dlv = _sub(tx, "ram:ApplicableHeaderTradeDelivery")
    ship_to = invoice.ship_to if not invoice.ship_to.is_empty else None
    # Without an explicit deliver-to party, the buyer's address is used when
    #  * the invoice contains an intra-community supply (BR-IC-12 requires the
    #    deliver-to country), or
    #  * there is no delivery date (e.g. a billing period) – otherwise the mandatory
    #    element would stay empty (PEPPOL-EN16931-R008 "Document MUST not contain
    #    empty elements").
    if ship_to is None and (any(i.vat_category == "K" for i in invoice.items)
                            or not invoice.delivery_date):
        ship_to = invoice.buyer
    if ship_to is not None:
        ship = _sub(dlv, "ram:ShipToTradeParty")
        _sub(ship, "ram:Name", ship_to.name.strip() or invoice.buyer.name.strip())
        _address(ship, ship_to)
    if invoice.delivery_date:
        ev = _sub(dlv, "ram:ActualDeliverySupplyChainEvent")
        _date(ev, "ram:OccurrenceDateTime", invoice.delivery_date)

    # --- Settlement ----------------------------------------------------------------
    stl = _sub(tx, "ram:ApplicableHeaderTradeSettlement")
    if direct_debit and invoice.creditor_id.strip():
        _sub(stl, "ram:CreditorReferenceID", invoice.creditor_id.strip())   # BT-90
    if invoice.payment_reference.strip():
        _sub(stl, "ram:PaymentReference", invoice.payment_reference.strip())
    _sub(stl, "ram:InvoiceCurrencyCode", cur)

    if invoice.payment_means:
        pm = _sub(stl, "ram:SpecifiedTradeSettlementPaymentMeans")
        _sub(pm, "ram:TypeCode", invoice.payment_means)
        if direct_debit and invoice.debtor_iban.strip():
            debtor = _sub(pm, "ram:PayerPartyDebtorFinancialAccount")         # BT-91
            _sub(debtor, "ram:IBANID", _clean_iban(invoice.debtor_iban))
        if invoice.bank.iban.strip() and invoice.payment_means in ("58", "30"):
            acc = _sub(pm, "ram:PayeePartyCreditorFinancialAccount")
            _sub(acc, "ram:IBANID", _clean_iban(invoice.bank.iban))
            if invoice.bank.account_name.strip():
                _sub(acc, "ram:AccountName", invoice.bank.account_name.strip())
            if invoice.bank.bic.strip():
                inst = _sub(pm, "ram:PayeeSpecifiedCreditorFinancialInstitution")
                _sub(inst, "ram:BICID", invoice.bank.bic.replace(" ", "").upper())

    for b in totals.breakdown:
        tax = _sub(stl, "ram:ApplicableTradeTax")
        _sub(tax, "ram:CalculatedAmount", _amount(b.tax))
        _sub(tax, "ram:TypeCode", TAX_TYPE_CODE)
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

    for ac in invoice.allowances_charges:   # BG-20 / BG-21
        _allowance_charge(stl, ac)

    terms_text = payment_terms_text(invoice)
    mandate = invoice.mandate_reference.strip() if direct_debit else ""
    if terms_text or invoice.due_date or mandate:
        terms = _sub(stl, "ram:SpecifiedTradePaymentTerms")
        if terms_text:
            _sub(terms, "ram:Description", terms_text)
        if invoice.due_date:
            _date(terms, "ram:DueDateDateTime", invoice.due_date)
        if mandate:
            _sub(terms, "ram:DirectDebitMandateID", mandate)                  # BT-89

    summ = _sub(stl, "ram:SpecifiedTradeSettlementHeaderMonetarySummation")
    _sub(summ, "ram:LineTotalAmount", _amount(totals.line_total))
    if any(ac.is_charge for ac in invoice.allowances_charges):
        _sub(summ, "ram:ChargeTotalAmount", _amount(totals.charge_total))
    if any(not ac.is_charge for ac in invoice.allowances_charges):
        _sub(summ, "ram:AllowanceTotalAmount", _amount(totals.allowance_total))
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
    for prepayment in invoice.prepayments:   # BG-3: prepayment invoices of a final invoice
        if not prepayment.number.strip():
            continue
        ref = _sub(stl, "ram:InvoiceReferencedDocument")
        _sub(ref, "ram:IssuerAssignedID", prepayment.number.strip())
        if prepayment.issue_date:
            _date(ref, "ram:FormattedIssueDateTime", prepayment.issue_date, qualified=True)

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def _trade_tax(parent, tag: str, category: str, rate: Decimal | None) -> None:
    tax = _sub(parent, tag)
    _sub(tax, "ram:TypeCode", TAX_TYPE_CODE)
    _sub(tax, "ram:CategoryCode", category)
    if rate is not None:
        _sub(tax, "ram:RateApplicablePercent", _number(rate))


def _allowance_charge(parent, ac: AllowanceCharge) -> None:
    el = _sub(parent, "ram:SpecifiedTradeAllowanceCharge")
    indicator = _sub(el, "ram:ChargeIndicator")
    _sub(indicator, "udt:Indicator", "true" if ac.is_charge else "false")
    _sub(el, "ram:ActualAmount", _amount(ac.amount))
    if ac.reason.strip():
        _sub(el, "ram:Reason", ac.reason.strip())
    _trade_tax(el, "ram:CategoryTradeTax", ac.vat_category, effective_rate(ac))


def _line_allowance_charge(parent, ac: LineAllowanceCharge, base: Decimal) -> None:
    el = _sub(parent, "ram:SpecifiedTradeAllowanceCharge")
    indicator = _sub(el, "ram:ChargeIndicator")
    _sub(indicator, "udt:Indicator", "true" if ac.is_charge else "false")
    if ac.percent:
        _sub(el, "ram:CalculationPercent", _number(ac.percent))     # BT-138 / BT-143
        _sub(el, "ram:BasisAmount", _amount(base))                  # BT-137 / BT-142
    _sub(el, "ram:ActualAmount", _amount(line_ac_amount(ac, base)))
    if ac.reason.strip():
        _sub(el, "ram:Reason", ac.reason.strip())


def _party(parent, tag: str, party: Party, *, seller: bool, with_contact: bool,
           omit_vat_id: bool, legal_text: str = "") -> None:
    el = _sub(parent, tag)
    if party.party_id.strip():
        _sub(el, "ram:ID", party.party_id.strip())
    _sub(el, "ram:Name", party.name.strip())
    if seller and legal_text:
        _sub(el, "ram:Description", legal_text)                     # BT-33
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
