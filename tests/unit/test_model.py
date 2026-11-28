"""Datenmodell, JSON-Serialisierung und Zahlenumwandlung."""

import json
from datetime import date
from decimal import Decimal as D

import pytest

from autoferd.model import Address, Invoice, LineItem, Party, to_decimal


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
    ])
    def test_valid(self, text, expected):
        assert to_decimal(text) == expected

    @pytest.mark.parametrize("empty", ["", "   ", None])
    def test_empty_gives_default(self, empty):
        assert to_decimal(empty) == D("0")
        assert to_decimal(empty, default=D("5")) == D("5")

    @pytest.mark.parametrize("bad", ["zwölf", "1,2,3", "abc", "1.2.3,x"])
    def test_invalid(self, bad):
        with pytest.raises(ValueError, match="Keine gültige Zahl"):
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
        inv = Invoice.from_dict({"number": "X-1", "unbekannt": 1,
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
