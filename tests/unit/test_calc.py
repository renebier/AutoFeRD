"""Totals calculation according to EN 16931."""

from decimal import Decimal as D

import pytest

from autoferd.calc import (
    cash_discount_amount,
    compute,
    default_rate,
    effective_rate,
    exemption_reason_for,
    line_ac_amount,
    line_net,
    q2,
)
from autoferd.model import (
    Address,
    AllowanceCharge,
    Invoice,
    LineAllowanceCharge,
    LineItem,
    Party,
)
from autoferd.samples import sample_at, sample_direct_debit, sample_small_business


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
        # 3 × 0.335 = 1.005 → 1.01 per line; total 2.02 (not 2.01)
        item = LineItem(quantity=D("3"), unit_price=D("0.335"), vat_rate=D("19"))
        t = compute(_inv(item, item))
        assert t.line_total == D("2.02")

    def test_tax_rounded_per_group(self):
        items = [LineItem(quantity=D("1"), unit_price=D("0.05"), vat_rate=D("19"))] * 3
        t = compute(_inv(*items))
        # basis 0.15 × 19 % = 0.0285 → 0.03 (not 3 × 0.01)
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
        assert t.breakdown[0].exemption_code is None  # E has no fixed VATEX code

    def test_custom_reason_overrides_default(self):
        inv = _inv(LineItem(quantity=D("1"), unit_price=D("1"), vat_category="E"),
                   exemption_reasons={"E": "  Steuerfrei nach § 4 Nr. 21 UStG  "})
        assert exemption_reason_for(inv, "E") == "Steuerfrei nach § 4 Nr. 21 UStG"
        assert compute(inv).breakdown[0].exemption_reason == "Steuerfrei nach § 4 Nr. 21 UStG"

    def test_standard_rate_has_no_reason(self):
        t = compute(_inv(LineItem(quantity=D("1"), unit_price=D("1")),
                         exemption_reasons={"S": "ignored"}))
        assert t.breakdown[0].exemption_reason == ""

    def test_unknown_category_reason_empty(self):
        assert exemption_reason_for(Invoice(), "XX") == ""

    def test_default_reason_in_invoice_language(self):
        inv = sample_small_business()
        inv.language = "en"
        assert compute(inv).breakdown[0].exemption_reason == (
            "VAT exempt small business pursuant to section 19 UStG – no VAT is charged")

    def test_default_reason_depends_on_seller_country(self):
        inv = _inv(LineItem(quantity=D("1"), unit_price=D("1"), vat_category="E"),
                   seller=Party(address=Address(country="AT")))
        assert "§ 6 Abs. 1 Z 27" in exemption_reason_for(inv, "E")
        inv.language = "en"
        assert "section 6(1)(27) UStG 1994" in exemption_reason_for(inv, "E")


class TestAllowancesCharges:
    """Document-level allowances (BG-20) and charges (BG-21), rules BR-CO-11 … BR-CO-15."""

    def _base(self, *acs: AllowanceCharge) -> Invoice:
        return _inv(LineItem(quantity=D("1"), unit_price=D("100"), vat_rate=D("19")),
                    LineItem(quantity=D("1"), unit_price=D("50"), vat_rate=D("7")),
                    allowances_charges=list(acs))

    def test_totals(self):
        t = compute(self._base(AllowanceCharge(False, D("10"), "Rabatt", "S", D("19")),
                               AllowanceCharge(True, D("5"), "Versand", "S", D("19"))))
        assert t.line_total == D("150.00")
        assert t.allowance_total == D("10.00") and t.charge_total == D("5.00")
        assert t.tax_basis_total == D("145.00")             # BT-109 = BT-106 − BT-107 + BT-108
        s19, s7 = t.breakdown
        assert s19.basis == D("95.00") and s19.tax == D("18.05")
        assert s7.basis == D("50.00") and s7.tax == D("3.50")
        assert t.tax_total == D("21.55") and t.grand_total == D("166.55")

    def test_allowance_in_other_rate_group(self):
        t = compute(self._base(AllowanceCharge(False, D("20"), "Rabatt", "S", D("7"))))
        assert [(b.rate, b.basis) for b in t.breakdown] == [(D("19"), D("100.00")),
                                                            (D("7"), D("30.00"))]

    def test_amounts_rounded(self):
        t = compute(self._base(AllowanceCharge(False, D("0.005"), "x")))
        assert t.allowance_total == D("0.01")

    def test_charge_in_new_category_creates_group(self):
        t = compute(self._base(AllowanceCharge(True, D("10"), "Pfand", "Z", D("19"))))
        z = next(b for b in t.breakdown if b.category == "Z")
        assert z.rate == D("0") and z.basis == D("10.00") and z.tax == D("0.00")

    def test_sample(self):
        t = compute(sample_direct_debit())
        assert t.allowance_total == D("50.00") and t.charge_total == D("12.50")
        assert t.tax_basis_total == t.line_total - D("37.50")


class TestCashDiscount:
    def test_amount(self):
        inv = _inv(LineItem(quantity=D("1"), unit_price=D("100"), vat_rate=D("19")),
                   cash_discount_percent=D("2"), cash_discount_days=10)
        assert cash_discount_amount(inv, compute(inv)) == D("2.38")

    @pytest.mark.parametrize("percent,days", [("0", 10), ("2", 0)])
    def test_none_without_percent_and_days(self, percent, days):
        inv = _inv(LineItem(quantity=D("1"), unit_price=D("100")),
                   cash_discount_percent=D(percent), cash_discount_days=days)
        assert cash_discount_amount(inv, compute(inv)) == D("0.00")


class TestLineAllowancesCharges:
    """Line-level allowances (BG-27) and charges (BG-28): BT-131 = qty × price − A + C."""

    @staticmethod
    def item(*acs, qty="5", price="199"):
        return LineItem(quantity=D(qty), unit_price=D(price), vat_rate=D("19"),
                        allowances_charges=list(acs))

    def test_percentage_allowance(self):
        from autoferd.calc import line_base

        item = self.item(LineAllowanceCharge(False, D("10"), reason="Rabatt"))
        assert line_base(item) == D("995.00") and line_net(item) == D("895.50")

    def test_fixed_amount_and_charge(self):
        item = self.item(LineAllowanceCharge(False, amount=D("20"), reason="x"),
                         LineAllowanceCharge(True, amount=D("12.5"), reason="y"))
        assert line_net(item) == D("987.50")

    def test_percentage_wins_over_amount(self):
        ac = LineAllowanceCharge(False, D("10"), D("999"), "x")
        assert line_ac_amount(ac, D("100.00")) == D("10.00")

    def test_rounding_per_allowance(self):
        item = self.item(LineAllowanceCharge(False, D("3"), reason="x"), qty="1", price="0.55")
        assert line_net(item) == D("0.53")        # 0.0165 → 0.02

    def test_totals_use_discounted_lines(self):
        t = compute(_inv(self.item(LineAllowanceCharge(False, D("10"), reason="Rabatt"))))
        assert t.line_total == D("895.50") and t.allowance_total == D("0.00")
        assert t.breakdown[0].basis == D("895.50") and t.tax_total == D("170.15")


class TestDefaultRate:
    def test_country_standard(self):
        assert default_rate(Invoice()) == D("19")
        assert default_rate(Invoice(seller=Party(address=Address(country="AT")))) == D("20")
        assert default_rate(Invoice(seller=Party(address=Address(country="FR")))) == D("19")

    def test_explicit_default(self):
        assert default_rate(Invoice(default_vat_rate=D("7"))) == D("7")
        assert default_rate(Invoice(default_vat_rate=D("0"))) == D("0")


class TestFinalInvoice:
    """Final invoice with base quantity and prepayments (screenshot of a real use case)."""

    @pytest.mark.parametrize("category", ["Z", "E", "AE", "K", "G", "O"])
    def test_prepayment_without_rate_has_no_tax(self, category):
        from autoferd.calc import prepayment_amounts
        from autoferd.model import Prepayment

        amounts = prepayment_amounts(Prepayment("A-1", net_amount=D("100"),
                                                vat_category=category, vat_rate=D("19")))
        assert amounts.tax == 0 and amounts.gross == D("100.00")

    def test_amounts(self):
        from autoferd.samples import sample_final_invoice

        t = compute(sample_final_invoice())
        assert t.line_total == D("990000.00")                 # 25 × 3,960,000 / 100
        assert t.tax_total == D("69300.00") and t.grand_total == D("1059300.00")
        assert t.prepayment_net == D("137500.00") and t.prepayment_tax == D("9625.00")
        assert t.prepayment_gross == t.prepaid == D("147125.00")
        assert t.due_payable == D("912175.00")
        assert [p.tax for p in t.prepayments] == [D("1633.33"), D("816.67"), D("2362.50"),
                                                  D("2362.50"), D("2450.00")]

    def test_manual_prepaid_amount_is_added(self):
        from autoferd.samples import sample_final_invoice

        inv = sample_final_invoice()
        inv.prepaid_amount = D("100")
        assert compute(inv).prepaid == D("147225.00")

    def test_prepayment_without_vat(self):
        from autoferd.calc import prepayment_amounts
        from autoferd.model import Prepayment

        p = prepayment_amounts(Prepayment("X", net_amount=D("100"), vat_category="E"))
        assert (p.tax, p.gross) == (D("0.00"), D("100.00"))

    @pytest.mark.parametrize("base,expected", [("100", "990000.00"), ("1", "99000000.00"),
                                               ("0", "99000000.00")])
    def test_base_quantity(self, base, expected):
        from autoferd.calc import line_base

        item = LineItem(quantity=D("25"), unit="P1", unit_price=D("3960000"),
                        base_quantity=D(base))
        assert line_base(item) == D(expected)
