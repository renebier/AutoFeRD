"""Consistency of the code lists."""

import re

import pytest

from autoferd import codes


def test_profiles_complete():
    for key, meta in codes.PROFILES.items():
        assert set(meta) == {"guideline", "xmp_level", "filename", "label"}, key
        assert meta["guideline"].startswith("urn:cen.eu:en16931:2017")
        assert meta["filename"].endswith(".xml")
    assert codes.DEFAULT_PROFILE in codes.PROFILES
    assert codes.PROFILES["EN16931"]["filename"] == "factur-x.xml"
    assert codes.PROFILES["XRECHNUNG"]["filename"] == "xrechnung.xml"
    assert codes.PROFILES["XRECHNUNG"]["guideline"].endswith("xrechnung_3.0")


@pytest.mark.parametrize("code,meta", list(codes.VAT_CATEGORIES.items()))
def test_vat_categories(code, meta):
    assert code in {"S", "Z", "E", "AE", "K", "G", "O", "L", "M"}
    if meta["needs_reason"]:
        assert codes.default_exemption_reason(code), f"{code} needs a default exemption reason"
    if meta["vatex"]:
        assert meta["vatex"].startswith("VATEX-EU-")
    if code == "S":
        assert meta["rate_fixed"] is None and not meta["needs_reason"]


def test_units_are_un_ece_codes():
    assert "C62" in codes.UNITS and "HUR" in codes.UNITS
    for code in codes.UNITS:
        assert re.fullmatch(r"[A-Z0-9]{1,3}", code), code


def test_countries_and_eu():
    for code in codes.COUNTRIES:
        assert re.fullmatch(r"[A-Z]{2}", code)
    assert codes.EU_COUNTRIES <= set(codes.COUNTRIES)
    assert len(codes.EU_COUNTRIES) == 27
    assert codes.VAT_ID_PREFIX["GR"] == "EL" and codes.VAT_ID_PREFIX["AT"] == "AT"


def test_invoice_types_and_payment_means():
    assert set(codes.INVOICE_TYPES) == {"380", "326", "384", "381", "386"}
    assert codes.UNITS["P1"] == "percent"
    assert codes.PAYMENT_MEANS_NEED_IBAN <= set(codes.PAYMENT_MEANS)


def test_common_rates_known_countries():
    assert codes.COMMON_VAT_RATES["DE"][0] == "19"
    assert codes.COMMON_VAT_RATES["AT"][0] == "20"


def test_default_exemption_reason_by_country():
    assert "section 19 UStG" in codes.default_exemption_reason("E", "DE")
    assert "UStG 1994" in codes.default_exemption_reason("E", "AT")
    assert codes.default_exemption_reason("E", "at") == codes.default_exemption_reason("E", "AT")
    assert codes.default_exemption_reason("E", "") == codes.default_exemption_reason("E", "FR")
    assert codes.default_exemption_reason("S") == ""
    assert codes.default_exemption_reason("XX") == ""


def test_direct_debit_means():
    assert codes.PAYMENT_MEANS_DIRECT_DEBIT <= set(codes.PAYMENT_MEANS)
    assert not codes.PAYMENT_MEANS_DIRECT_DEBIT & codes.PAYMENT_MEANS_NEED_IBAN


def test_vat_shown_only_for_s_and_z():
    assert codes.VAT_SHOWN == {"S", "Z"}
    assert set(codes.VAT_ABBREVIATIONS) == set(codes.VAT_CATEGORIES) - codes.VAT_SHOWN
