"""Summenberechnung nach EN 16931 (ohne Nachlässe/Zuschläge auf Belegebene)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from .codes import VAT_CATEGORIES
from .model import Invoice, LineItem

CENT = Decimal("0.01")


def q2(value: Decimal) -> Decimal:
    """Kaufmännisch auf 2 Nachkommastellen runden."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def effective_rate(item: LineItem) -> Decimal | None:
    """Steuersatz einer Position; None für Kategorie O (kein Satz zulässig)."""
    if item.vat_category == "O":
        return None
    fixed = VAT_CATEGORIES.get(item.vat_category, {}).get("rate_fixed")
    return fixed if fixed is not None else item.vat_rate


def line_net(item: LineItem) -> Decimal:
    """Nettobetrag der Position (BT-131) = Menge × Einzelpreis, gerundet."""
    return q2(item.quantity * item.unit_price)


@dataclass
class TaxBreakdown:
    category: str
    rate: Decimal | None
    basis: Decimal           # BT-116
    tax: Decimal             # BT-117
    exemption_reason: str    # BT-120
    exemption_code: str | None  # BT-121


@dataclass
class Totals:
    line_nets: list[Decimal] = field(default_factory=list)
    line_total: Decimal = Decimal("0.00")        # BT-106
    tax_basis_total: Decimal = Decimal("0.00")   # BT-109
    tax_total: Decimal = Decimal("0.00")         # BT-110
    grand_total: Decimal = Decimal("0.00")       # BT-112
    prepaid: Decimal = Decimal("0.00")           # BT-113
    due_payable: Decimal = Decimal("0.00")       # BT-115
    breakdown: list[TaxBreakdown] = field(default_factory=list)


def exemption_reason_for(invoice: Invoice, category: str) -> str:
    custom = (invoice.exemption_reasons or {}).get(category, "").strip()
    if custom:
        return custom
    return VAT_CATEGORIES.get(category, {}).get("default_reason", "")


def compute(invoice: Invoice) -> Totals:
    totals = Totals()
    groups: dict[tuple[str, Decimal | None], Decimal] = {}
    for item in invoice.items:
        net = line_net(item)
        totals.line_nets.append(net)
        key = (item.vat_category, effective_rate(item))
        groups[key] = groups.get(key, Decimal("0")) + net

    totals.line_total = q2(sum(totals.line_nets, Decimal("0")))
    totals.tax_basis_total = totals.line_total  # keine Belegnachlässe/-zuschläge im MVP

    for (category, rate), basis in sorted(groups.items(), key=_group_sort_key):
        tax = q2(basis * rate / Decimal("100")) if rate is not None else Decimal("0.00")
        meta = VAT_CATEGORIES.get(category, {})
        reason = exemption_reason_for(invoice, category) if meta.get("needs_reason") else ""
        totals.breakdown.append(
            TaxBreakdown(category, rate, q2(basis), tax, reason, meta.get("vatex"))
        )

    totals.tax_total = q2(sum((b.tax for b in totals.breakdown), Decimal("0")))
    totals.grand_total = totals.tax_basis_total + totals.tax_total
    totals.prepaid = q2(invoice.prepaid_amount or Decimal("0"))
    totals.due_payable = totals.grand_total - totals.prepaid
    return totals


def _group_sort_key(entry):
    (category, rate), _ = entry
    order = list(VAT_CATEGORIES).index(category) if category in VAT_CATEGORIES else 99
    return (order, -(rate or Decimal("0")))
