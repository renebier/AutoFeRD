"""Summenberechnung nach EN 16931."""

from decimal import Decimal as D

import pytest

from autoferd.calc import compute, effective_rate, exemption_reason_for, line_net, q2
from autoferd.model import Invoice, LineItem
from autoferd.samples import sample_at, sample_small_business


def _inv(*items, **kw) -> Invoice:
    return Invoice(items=list(items), **kw)


class TestRounding:
    @pytest.mark.parametrize("value,expected", [
        ("1.005", "1.01"), ("1.004", "1.00"), ("2.675", "2.68"), ("-1.005", "-1.01"),
        ("0.125", "0.13"), ("10", "10.00"),
    ])
    def test_q2_half_up(self, value, expected):
        assert q2(D(value)) == D(expected)

    def test_line_net_rounded(self):
        assert line_net(LineItem(quantity=D("3"), unit_price=D("0.335"))) == D("1.01")
        assert line_net(LineItem(quantity=D("3.5"), unit_price=D("95"))) == D("332.50")

    def test_document_sum_of_rounded_lines(self):
        # 3 × 0,335 = 1,005 → 1,01 je Position; Summe 2,02 (nicht 2,01)
        item = LineItem(quantity=D("3"), unit_price=D("0.335"), vat_rate=D("19"))
        t = compute(_inv(item, item))
        assert t.line_total == D("2.02")

    def test_tax_rounded_per_group(self):
        items = [LineItem(quantity=D("1"), unit_price=D("0.05"), vat_rate=D("19"))] * 3
        t = compute(_inv(*items))
        # Basis 0,15 × 19 % = 0,0285 → 0,03 (nicht 3 × 0,01)
        assert t.breakdown[0].tax == D("0.03")


class TestEffectiveRate:
    @pytest.mark.parametrize("cat,rate,expected", [
        ("S", "19", D("19")), ("S", "7", D("7")), ("Z", "19", D("0")), ("E", "19", D("0")),
        ("AE", "19", D("0")), ("K", "7", D("0")), ("G", "20", D("0")), ("O", "19", None),
    ])
    def test_rate_per_category(self, cat, rate, expected):
        assert effective_rate(LineItem(vat_category=cat, vat_rate=D(rate))) == expected


class TestCompute:
    def test_empty_invoice(self):
        t = compute(Invoice())
        assert t.line_total == t.tax_total == t.grand_total == t.due_payable == D("0")
        assert t.breakdown == [] and t.line_nets == []

    def test_groups_by_category_and_rate(self):
        t = compute(_inv(
            LineItem(quantity=D("1"), unit_price=D("100"), vat_rate=D("19")),
            LineItem(quantity=D("1"), unit_price=D("50"), vat_rate=D("7")),
            LineItem(quantity=D("2"), unit_price=D("25"), vat_rate=D("19")),
        ))
        assert [(b.category, b.rate, b.basis, b.tax) for b in t.breakdown] == [
            ("S", D("19"), D("150.00"), D("28.50")),
            ("S", D("7"), D("50.00"), D("3.50")),
        ]
        assert t.grand_total == D("232.00")

    def test_breakdown_sorted_by_category_then_rate(self):
        t = compute(_inv(
            LineItem(quantity=D("1"), unit_price=D("1"), vat_category="AE"),
            LineItem(quantity=D("1"), unit_price=D("1"), vat_rate=D("7")),
            LineItem(quantity=D("1"), unit_price=D("1"), vat_rate=D("19")),
        ))
        assert [(b.category, b.rate) for b in t.breakdown] == [
            ("S", D("19")), ("S", D("7")), ("AE", D("0"))]

    def test_austria_totals(self):
        t = compute(sample_at())
        assert t.line_total == D("11650.00")
        assert t.tax_total == D("2285.00")
        assert t.grand_total == D("13935.00")

    def test_prepaid_reduces_due(self):
        t = compute(_inv(LineItem(quantity=D("1"), unit_price=D("100"), vat_rate=D("19")),
                         prepaid_amount=D("19.004")))
        assert t.prepaid == D("19.00") and t.due_payable == D("100.00")

    def test_negative_quantity_credit_line(self):
        t = compute(_inv(
            LineItem(quantity=D("2"), unit_price=D("50"), vat_rate=D("19")),
            LineItem(quantity=D("-1"), unit_price=D("50"), vat_rate=D("19")),
        ))
        assert t.line_nets == [D("100.00"), D("-50.00")]
        assert t.grand_total == D("59.50")

    def test_category_o_has_no_rate_and_no_tax(self):
        t = compute(_inv(LineItem(quantity=D("1"), unit_price=D("80"), vat_category="O")))
        b = t.breakdown[0]
        assert b.rate is None and b.tax == D("0.00") and b.exemption_code == "VATEX-EU-O"


class TestExemptionReasons:
    def test_default_reason_small_business(self):
        t = compute(sample_small_business())
        assert "§ 19 UStG" in t.breakdown[0].exemption_reason
        assert t.breakdown[0].exemption_code is None  # E hat keinen festen VATEX-Code

    def test_custom_reason_overrides_default(self):
        inv = _inv(LineItem(quantity=D("1"), unit_price=D("1"), vat_category="E"),
                   exemption_reasons={"E": "  Steuerfrei nach § 4 Nr. 21 UStG  "})
        assert exemption_reason_for(inv, "E") == "Steuerfrei nach § 4 Nr. 21 UStG"
        assert compute(inv).breakdown[0].exemption_reason == "Steuerfrei nach § 4 Nr. 21 UStG"

    def test_standard_rate_has_no_reason(self):
        t = compute(_inv(LineItem(quantity=D("1"), unit_price=D("1")),
                         exemption_reasons={"S": "ignoriert"}))
        assert t.breakdown[0].exemption_reason == ""

    def test_unknown_category_reason_empty(self):
        assert exemption_reason_for(Invoice(), "XX") == ""
