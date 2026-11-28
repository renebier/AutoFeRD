"""Minimal translation layer.

All user-facing strings are written in English in the source code and wrapped in
:func:`tr`. The German catalogue lives in :mod:`autoferd.locale_de`.

Two languages matter in AutoFERD:

* the **UI language** (GUI, CLI and validation messages) – detected from the
  ``AUTOFERD_LANG`` environment variable or the system locale, changeable at runtime;
* the **invoice language** (visual PDF and free-text XML values such as exemption
  reasons) – stored per invoice in :attr:`autoferd.model.Invoice.language`.
"""

from __future__ import annotations

import locale
import os

SUPPORTED_LANGUAGES: dict[str, str] = {"en": "English", "de": "Deutsch"}
DEFAULT_LANGUAGE = "en"

_current: str | None = None


def normalize(lang: str | None) -> str:
    """Map values such as ``de_AT.UTF-8`` or ``EN`` to a supported language code."""
    code = (lang or "").strip().lower().replace("-", "_").split("_")[0].split(".")[0]
    return code if code in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def detect_language() -> str:
    """UI language from ``AUTOFERD_LANG``, ``LC_ALL``/``LANG`` or the system locale."""
    for var in ("AUTOFERD_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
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
    if code == "de":
        from .locale_de import GERMAN

        text = GERMAN.get(text, text)
    return text.format(**values) if values else text
