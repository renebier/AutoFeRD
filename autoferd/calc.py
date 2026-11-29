"""Totals calculation according to EN 16931 (incl. document-level allowances/charges)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from .codes import COMMON_VAT_RATES, VAT_CATEGORIES, VAT_SHOWN, default_exemption_reason
from .i18n import tr
from .model import AllowanceCharge, Invoice, LineAllowanceCharge, LineItem, Prepayment

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def q2(value: Decimal) -> Decimal:
    """Round half up to two decimal places (commercial rounding)."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def effective_rate(item: LineItem | AllowanceCharge) -> Decimal | None:
    """VAT rate of a line or allowance/charge; ``None`` for category O (no rate allowed)."""
    if item.vat_category == "O":
        return None
    fixed = VAT_CATEGORIES.get(item.vat_category, {}).get("rate_fixed")
    return fixed if fixed is not None else item.vat_rate


def line_base(item: LineItem) -> Decimal:
    """Quantity × unit price / base quantity (BT-149), rounded – the basis for line
    allowances and charges."""
    base_quantity = item.base_quantity if item.base_quantity > 0 else Decimal("1")
    return q2(item.quantity * item.unit_price / base_quantity)


@dataclass
class PrepaymentAmounts:
    prepayment: Prepayment
    net: Decimal
    tax: Decimal
    gross: Decimal


def prepayment_amounts(prepayment: Prepayment) -> PrepaymentAmounts:
    """Net, VAT and gross amount of a prepayment invoice (VAT only for S and Z)."""
    net = q2(prepayment.net_amount)
    rate = Decimal("0")
    if prepayment.vat_category in VAT_SHOWN:
        fixed = VAT_CATEGORIES.get(prepayment.vat_category, {}).get("rate_fixed")
        rate = fixed if fixed is not None else prepayment.vat_rate
    tax = q2(net * rate / Decimal("100"))
    return PrepaymentAmounts(prepayment, net, tax, net + tax)


def line_ac_amount(ac: LineAllowanceCharge, base: Decimal) -> Decimal:
    """Amount of a line allowance/charge (BT-136 / BT-141): percentage of the base or fixed."""
    if ac.percent:
        return q2(base * ac.percent / Decimal("100"))
    return q2(ac.amount)


def line_net(item: LineItem) -> Decimal:
    """Line net amount (BT-131) = quantity × unit price − line allowances + line charges."""
    base = line_base(item)
    net = base
    for ac in item.allowances_charges:
        amount = line_ac_amount(ac, base)
        net += amount if ac.is_charge else -amount
    return net


def default_rate(invoice: Invoice) -> Decimal:
    """Default VAT rate for new lines: the invoice setting or the seller country's rate."""
    if invoice.default_vat_rate is not None:
        return invoice.default_vat_rate
    return Decimal(COMMON_VAT_RATES.get(invoice.seller.address.country, ["19"])[0])


@dataclass
class TaxBreakdown:
    category: str
    rate: Decimal | None
    basis: Decimal               # BT-116
    tax: Decimal                 # BT-117
    exemption_reason: str        # BT-120
    exemption_code: str | None   # BT-121


@dataclass
class Totals:
    line_nets: list[Decimal] = field(default_factory=list)
    line_total: Decimal = ZERO          # BT-106
    allowance_total: Decimal = ZERO     # BT-107
    charge_total: Decimal = ZERO        # BT-108
    tax_basis_total: Decimal = ZERO     # BT-109
    tax_total: Decimal = ZERO           # BT-110
    grand_total: Decimal = ZERO         # BT-112
    prepaid: Decimal = ZERO             # BT-113 (manual amount + prepayment invoices)
    prepayments: list[PrepaymentAmounts] = field(default_factory=list)
    prepayment_net: Decimal = ZERO
    prepayment_tax: Decimal = ZERO
    prepayment_gross: Decimal = ZERO
    due_payable: Decimal = ZERO         # BT-115
    breakdown: list[TaxBreakdown] = field(default_factory=list)


def exemption_reason_for(invoice: Invoice, category: str) -> str:
    """Exemption reason (BT-120): the user's own text or the default in the invoice language."""
    custom = (invoice.exemption_reasons or {}).get(category, "").strip()
    if custom:
        return custom
    default = default_exemption_reason(category, invoice.seller.address.country)
    return tr(default, invoice.language) if default else ""


def compute(invoice: Invoice) -> Totals:
    totals = Totals()
    groups: dict[tuple[str, Decimal | None], Decimal] = {}

    def add(category: str, rate: Decimal | None, amount: Decimal) -> None:
        key = (category, rate)
        groups[key] = groups.get(key, Decimal("0")) + amount

    for item in invoice.items:
        net = line_net(item)
        totals.line_nets.append(net)
        add(item.vat_category, effective_rate(item), net)

    allowances = Decimal("0")
    charges = Decimal("0")
    for ac in invoice.allowances_charges:
        amount = q2(ac.amount)
        if ac.is_charge:
            charges += amount
            add(ac.vat_category, effective_rate(ac), amount)
        else:
            allowances += amount
            add(ac.vat_category, effective_rate(ac), -amount)

    totals.line_total = q2(sum(totals.line_nets, Decimal("0")))
    totals.allowance_total = q2(allowances)
    totals.charge_total = q2(charges)
    totals.tax_basis_total = totals.line_total - totals.allowance_total + totals.charge_total

    for (category, rate), basis in sorted(groups.items(), key=_group_sort_key):
        tax = q2(basis * rate / Decimal("100")) if rate is not None else ZERO
        meta = VAT_CATEGORIES.get(category, {})
        reason = exemption_reason_for(invoice, category) if meta.get("needs_reason") else ""
        totals.breakdown.append(
            TaxBreakdown(category, rate, q2(basis), tax, reason, meta.get("vatex"))
        )

    totals.tax_total = q2(sum((b.tax for b in totals.breakdown), Decimal("0")))
    totals.grand_total = totals.tax_basis_total + totals.tax_total
    totals.prepayments = [prepayment_amounts(p) for p in invoice.prepayments]
    totals.prepayment_net = sum((p.net for p in totals.prepayments), ZERO)
    totals.prepayment_tax = sum((p.tax for p in totals.prepayments), ZERO)
    totals.prepayment_gross = sum((p.gross for p in totals.prepayments), ZERO)
    totals.prepaid = q2(invoice.prepaid_amount or Decimal("0")) + totals.prepayment_gross
    totals.due_payable = totals.grand_total - totals.prepaid
    return totals


def cash_discount_amount(invoice: Invoice, totals: Totals) -> Decimal:
    """Early payment discount (Skonto) on the amount due, 0 if none is agreed."""
    if invoice.cash_discount_percent <= 0 or invoice.cash_discount_days <= 0:
        return ZERO
    return q2(totals.due_payable * invoice.cash_discount_percent / Decimal("100"))


def _group_sort_key(entry):
    (category, rate), _ = entry
    order = list(VAT_CATEGORIES).index(category) if category in VAT_CATEGORIES else 99
    return (order, -(rate or Decimal("0")))
