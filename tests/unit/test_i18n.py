"""Translation layer and completeness of the German catalogue."""

import string
import sys
from pathlib import Path

import pytest

from autoferd import i18n
from autoferd.locale_de import GERMAN

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import i18n_keys


def fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


class TestCatalogue:
    def test_every_string_has_a_german_translation(self):
        missing = sorted(i18n_keys.all_keys() - set(GERMAN))
        assert missing == [], "add these strings to autoferd/locale_de.py"

    def test_no_unused_translations(self):
        assert sorted(set(GERMAN) - i18n_keys.all_keys()) == []

    @pytest.mark.parametrize("key", sorted(GERMAN))
    def test_placeholders_kept(self, key):
        assert fields(GERMAN[key]) == fields(key), key

    def test_translations_not_empty(self):
        assert all(value.strip() for value in GERMAN.values())

    def test_qt_mnemonics_kept(self):
        for key, value in GERMAN.items():
            assert key.count("&&") == value.count("&&"), key
            if key.startswith("&"):
                assert value.startswith("&"), key


class TestTr:
    def test_english_is_identity(self):
        assert i18n.tr("Invoice", "en") == "Invoice"

    def test_german(self):
        assert i18n.tr("Invoice", "de") == "Rechnung"

    def test_values_filled(self):
        assert i18n.tr("Page {n}", "de", n=2) == "Seite 2"
        assert i18n.tr("Page {n}", "en", n=2) == "Page 2"

    def test_unknown_string_falls_back_to_english(self):
        assert i18n.tr("Not in the catalogue", "de") == "Not in the catalogue"

    def test_uses_ui_language_by_default(self, german_ui):
        assert i18n.tr("Invoice") == "Rechnung"

    def test_braces_without_values_untouched(self):
        assert i18n.tr("{customer}", "en") == "{customer}"


class TestLanguage:
    @pytest.mark.parametrize("value,expected", [
        ("de", "de"), ("de_AT.UTF-8", "de"), ("DE-de", "de"), ("en_GB", "en"), ("fr_FR", "en"),
        ("", "en"), (None, "en"), ("German_Germany", "de"), ("German_Austria.1252", "de"),
        ("de:en", "de"), ("English_United States", "en"),
    ])
    def test_normalize(self, value, expected):
        assert i18n.normalize(value) == expected

    def test_detect_from_autoferd_lang(self, monkeypatch):
        monkeypatch.setenv("AUTOFERD_LANG", "de")
        assert i18n.detect_language() == "de"

    def test_detect_from_locale_variables(self, monkeypatch):
        monkeypatch.delenv("AUTOFERD_LANG", raising=False)
        monkeypatch.delenv("LANGUAGE", raising=False)
        monkeypatch.setenv("LC_ALL", "C")
        monkeypatch.setenv("LC_MESSAGES", "")
        monkeypatch.setenv("LANG", "de_DE.UTF-8")
        assert i18n.detect_language() == "de"

    def test_detect_falls_back_to_system_locale(self, monkeypatch):
        for var in ("AUTOFERD_LANG", "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("de_AT", "UTF-8"))
        assert i18n.detect_language() == "de"
        monkeypatch.setattr(i18n.locale, "getlocale", lambda: (_ for _ in ()).throw(ValueError))
        assert i18n.detect_language() == "en"

    def test_set_language(self, monkeypatch):
        assert i18n.set_language("de") == "de" and i18n.get_language() == "de"
        monkeypatch.setenv("AUTOFERD_LANG", "en")
        assert i18n.set_language(None) == "en"

    def test_get_language_detects_lazily(self, monkeypatch):
        monkeypatch.setattr(i18n, "_current", None)
        monkeypatch.setenv("AUTOFERD_LANG", "de")
        assert i18n.get_language() == "de"
