"""Minimal translation layer.

All user-facing strings are written in English in the source code and wrapped in
:func:`tr`. Each further language has a catalogue module ``autoferd.locale_<code>``
with a ``CATALOG`` dictionary (German: :mod:`autoferd.locale_de`).

Two languages matter in AutoFERD:

* the **UI language** (GUI, CLI and validation messages) – detected from the
  ``AUTOFERD_LANG`` environment variable or the system locale, changeable at runtime;
* the **invoice language** (visual PDF and free-text XML values such as exemption
  reasons) – stored per invoice in :attr:`autoferd.model.Invoice.language`.
"""

from __future__ import annotations

import functools
import importlib
import locale
import os

SUPPORTED_LANGUAGES: dict[str, str] = {"en": "English", "de": "Deutsch"}
DEFAULT_LANGUAGE = "en"

_current: str | None = None


# Windows reports locale names instead of ISO codes (e.g. "German_Germany")
_LANGUAGE_NAMES = {"german": "de", "deutsch": "de", "english": "en"}


def normalize(lang: str | None) -> str:
    """Map values such as ``de_AT.UTF-8``, ``de:en``, ``German_Austria`` or ``EN`` to a
    supported language code."""
    code = (lang or "").strip().lower().split(":")[0].replace("-", "_").split("_")[0]
    code = code.split(".")[0]
    code = _LANGUAGE_NAMES.get(code, code)
    return code if code in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def detect_language() -> str:
    """UI language from ``AUTOFERD_LANG``, ``LANGUAGE``/``LC_ALL``/``LANG`` or the system
    locale."""
    for var in ("AUTOFERD_LANG", "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if value and value not in ("C", "POSIX", "C.UTF-8"):
            return normalize(value)
    try:
        system = locale.getlocale()[0]
    except ValueError:
        system = None
    return normalize(system)


def get_language() -> str:
    global _current
    if _current is None:
        _current = detect_language()
    return _current


def set_language(lang: str | None) -> str:
    """Set the UI language (``None`` = detect again). Returns the active code."""
    global _current
    _current = normalize(lang) if lang else detect_language()
    return _current


def tr(text: str, lang: str | None = None, /, **values) -> str:
    """Translate an English source string; ``values`` fill ``{placeholders}``.

    ``text`` and ``lang`` are positional-only, so placeholders may use any name.
    """
    code = normalize(lang) if lang else get_language()
    if code != DEFAULT_LANGUAGE:
        text = catalog(code).get(text, text)
    return text.format(**values) if values else text


@functools.cache
def catalog(code: str) -> dict[str, str]:
    """Translation catalogue ``CATALOG`` of the module ``autoferd.locale_<code>``."""
    module = importlib.import_module(f"{__package__}.locale_{code}")
    return module.CATALOG
