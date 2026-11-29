"""Data model, JSON serialisation and number parsing."""

import json
from datetime import date
from decimal import Decimal as D

import pytest

from autoferd.model import (
    Address,
    AllowanceCharge,
    Invoice,
    LineAllowanceCharge,
    LineItem,
    Party,
    to_decimal,
)


class TestToDecimal:
    @pytest.mark.parametrize("text,expected", [
        ("1.234,56", D("1234.56")),
        ("12,5", D("12.5")),
        ("12.5", D("12.5")),
        (" 7 ", D("7")),
        ("1 000,00 €", D("1000.00")),
        ("-3,25", D("-3.25")),
        ("0", D("0")),
        (3, D("3")),
        (D("1.10"), D("1.10")),
        ("1,234.56", D("1234.56")),
        ("1.234.567,8", D("1234567.8")),
    ])
    def test_valid(self, text, expected):
        assert to_decimal(text) == expected

    @pytest.mark.parametrize("text,expected", [
        ("1,234", D("1234")),
        ("1,234,567.50", D("1234567.50")),
        ("12,5", D("12.5")),      # not a thousands group → decimal comma
        ("12.5", D("12.5")),
        ("1.234,56", D("1234.56")),
    ])
    def test_english_input(self, text, expected):
        assert to_decimal(text, lang="en") == expected

    def test_german_input_keeps_comma_as_decimal(self):
        assert to_decimal("1,234", lang="de") == D("1.234")

    @pytest.mark.parametrize("text,expected", [
        ("1.500", D("1500")), ("1.234.567", D("1234567")), ("-2.000", D("-2000")),
        ("1.5", D("1.5")), ("0.335", D("0.335")), ("1234.5", D("1234.5")),
    ])
    def test_german_input_thousands_dot(self, text, expected):
        assert to_decimal(text, lang="de") == expected

    @pytest.mark.parametrize("empty", ["", "   ", None])
    def test_empty_gives_default(self, empty):
        assert to_decimal(empty) == D("0")
        assert to_decimal(empty, default=D("5")) == D("5")

    @pytest.mark.parametrize("bad", ["twelve", "1,2,3", "abc", "1.2.3,x", "NaN", "Infinity"])
    def test_invalid(self, bad):
        with pytest.raises(ValueError, match="Not a valid number"):
            to_decimal(bad)


class TestDefaults:
    def test_independent_mutable_defaults(self):
        a, b = Invoice(), Invoice()
        a.items.append(LineItem("x"))
        a.seller.address.city = "Berlin"
        a.exemption_reasons["E"] = "x"
        assert b.items == [] and b.seller.address.city == "" and b.exemption_reasons == {}

    def test_default_values(self):
        inv = Invoice()
        assert inv.profile == "EN16931" and inv.type_code == "380" and inv.currency == "EUR"
        assert inv.payment_means == "58" and inv.issue_date == date.today()
        item = LineItem()
        assert item.unit == "C62" and item.vat_category == "S" and item.vat_rate == D("19")
        assert inv.language == "de" and inv.allowances_charges == [] and inv.ship_to.is_empty
        assert inv.cash_discount_percent == 0 and inv.cash_discount_days == 0


class TestJson:
    def test_roundtrip_all_samples(self, any_sample, tmp_path):
        path = tmp_path / "r.json"
        any_sample.save(path)
        assert Invoice.load(path) == any_sample

    def test_encoding_types(self, invoice):
        data = json.loads(invoice.to_json())
        assert data["issue_date"] == "2026-11-27"
        assert data["items"][0]["unit_price"] == "199.00"
        assert data["delivery_date"] == "2026-11-24"
        assert data["period_start"] is None
        assert data["seller"]["address"]["city"] == "Berlin"

    def test_umlauts_written_unescaped(self, invoice, tmp_path):
        path = tmp_path / "r.json"
        invoice.save(path)
        assert "Beispielstraße" in path.read_text(encoding="utf-8")

    def test_missing_and_unknown_fields(self):
        inv = Invoice.from_dict({"number": "X-1", "unknown": 1,
                                 "seller": {"name": "A", "address": {"city": "Wien"}}})
        assert inv.number == "X-1" and inv.seller.name == "A"
        assert inv.seller.address.city == "Wien" and inv.seller.address.country == "DE"
        assert inv.items == [] and inv.profile == "EN16931"

    def test_nested_types_restored(self, invoice):
        inv = Invoice.from_dict(invoice.to_dict())
        assert isinstance(inv.seller, Party) and isinstance(inv.seller.address, Address)
        assert isinstance(inv.items[0], LineItem)
        assert isinstance(inv.items[0].quantity, D) and isinstance(inv.issue_date, date)

    def test_exemption_reasons_preserved(self, invoice):
        invoice.exemption_reasons = {"E": "Steuerfrei nach § 4 Nr. 14 UStG"}
        assert Invoice.from_dict(invoice.to_dict()).exemption_reasons == invoice.exemption_reasons

    def test_allowances_charges_roundtrip(self, invoice):
        invoice.allowances_charges = [AllowanceCharge(False, D("5.50"), "Rabatt"),
                                      AllowanceCharge(True, D("4.90"), "Versand", "S", D("7"))]
        restored = Invoice.from_dict(json.loads(invoice.to_json()))
        assert restored.allowances_charges == invoice.allowances_charges
        assert isinstance(restored.allowances_charges[1].amount, D)
        assert restored.allowances_charges[1].is_charge is True

    def test_new_fields_roundtrip(self, invoice):
        invoice.language = "en"
        invoice.cash_discount_percent, invoice.cash_discount_days = D("2.5"), 10
        invoice.mandate_reference, invoice.creditor_id = "M-1", "DE98ZZZ09999999999"
        invoice.ship_to = Party(name="Lager", address=Address("Hafen 1", "", "20457", "Hamburg"))
        restored = Invoice.from_dict(json.loads(invoice.to_json()))
        assert restored == invoice and restored.cash_discount_days == 10

    def test_json_of_version_0_1_still_loads(self):
        """Invoices saved by the AutoFERD pre-release lack the new fields; defaults are used."""
        old = {"number": "RE-1", "issue_date": "2026-01-02", "items": [
            {"name": "A", "quantity": "1", "unit_price": "10.00"}]}
        inv = Invoice.from_dict(old)
        assert inv.language == "de" and inv.allowances_charges == []
        assert inv.items[0].unit_price == D("10.00")

    @pytest.mark.parametrize("raw", [None, [], "text"])
    def test_invalid_nested_values_fall_back_to_defaults(self, raw):
        inv = Invoice.from_dict({"seller": raw, "items": raw if raw != "text" else None,
                                 "allowances_charges": raw if raw != "text" else None})
        assert inv.seller == Party() and inv.items == [] and inv.allowances_charges == []

    @pytest.mark.parametrize("raw,expected", [("false", False), ("true", True), (False, False),
                                              (1, True), ("0", False)])
    def test_bool_decoding(self, raw, expected):
        inv = Invoice.from_dict({"allowances_charges": [{"is_charge": raw, "amount": "1"}]})
        assert inv.allowances_charges[0].is_charge is expected

    def test_line_allowances_and_default_rate_roundtrip(self, invoice):
        invoice.items[0].allowances_charges = [LineAllowanceCharge(False, D("10"), reason="R"),
                                               LineAllowanceCharge(True, amount=D("3.5"))]
        invoice.default_vat_rate = D("7")
        restored = Invoice.from_dict(json.loads(invoice.to_json()))
        assert restored == invoice
        assert isinstance(restored.items[0].allowances_charges[0].percent, D)
        assert Invoice.from_dict({}).default_vat_rate is None

    def test_from_dict_requires_object(self):
        with pytest.raises(ValueError, match="JSON object"):
            Invoice.from_dict([1, 2])
