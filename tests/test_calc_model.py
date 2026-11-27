from datetime import date
from decimal import Decimal as D

import pytest

from autoferd.calc import compute, q2
from autoferd.model import Invoice, LineItem, to_decimal
from autoferd.samples import SAMPLES, sample_at, sample_de


def test_totals_germany():
    t = compute(sample_de())
    assert t.line_total == D("1407.30")
    assert [(b.rate, b.basis, b.tax) for b in t.breakdown] == [
        (D("19"), D("1327.50"), D("252.23")),
        (D("7"), D("79.80"), D("5.59")),
    ]
    assert t.tax_total == D("257.82")
    assert t.grand_total == D("1665.12")
    assert t.due_payable == D("1665.12")


def test_totals_austria():
    t = compute(sample_at())
    assert t.line_total == D("11650.00")
    assert t.tax_total == D("2285.00")  # 20 % auf 11.200 + 10 % auf 450
    assert t.grand_total == D("13935.00")


def test_rounding_half_up():
    assert q2(D("1.005")) == D("1.01")
    inv = Invoice(items=[LineItem("x", quantity=D("3"), unit_price=D("0.335"), vat_rate=D("19"))])
    assert compute(inv).line_total == D("1.01")


def test_prepaid_and_category_o():
    inv = Invoice(prepaid_amount=D("50"),
                  items=[LineItem("x", quantity=D("1"), unit_price=D("100"), vat_category="O")])
    t = compute(inv)
    assert t.breakdown[0].rate is None and t.breakdown[0].tax == D("0.00")
    assert t.breakdown[0].exemption_code == "VATEX-EU-O"
    assert t.due_payable == D("50.00")


@pytest.mark.parametrize("name", list(SAMPLES))
def test_json_roundtrip(name, tmp_path):
    inv = SAMPLES[name]()
    path = tmp_path / "r.json"
    inv.save(path)
    assert Invoice.load(path) == inv


@pytest.mark.parametrize("text,expected", [
    ("1.234,56", D("1234.56")), ("12,5", D("12.5")), ("12.5", D("12.5")), (" 7 ", D("7")),
    ("", D("0")), ("1 000,00 €", D("1000.00")),
])
def test_to_decimal(text, expected):
    assert to_decimal(text) == expected


def test_to_decimal_invalid():
    with pytest.raises(ValueError):
        to_decimal("zwölf")


def test_dates_are_dates():
    inv = Invoice.from_dict(sample_de().to_dict())
    assert isinstance(inv.issue_date, date) and inv.issue_date == date(2026, 11, 27)
