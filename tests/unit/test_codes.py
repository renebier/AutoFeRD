"""Konsistenz der Codelisten."""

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
        assert meta["default_reason"], f"{code} braucht einen Standard-Befreiungsgrund"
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
    assert set(codes.INVOICE_TYPES) == {"380", "326", "384", "381"}
    assert codes.PAYMENT_MEANS_NEED_IBAN <= set(codes.PAYMENT_MEANS)


def test_common_rates_known_countries():
    assert codes.COMMON_VAT_RATES["DE"][0] == "19"
    assert codes.COMMON_VAT_RATES["AT"][0] == "20"
