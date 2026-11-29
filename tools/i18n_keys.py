"""List all translatable source strings of AutoFERD.

Used by the test suite (``tests/unit/test_i18n.py``) to make sure that the German
catalogue in ``autoferd/locale_de.py`` is complete, and by contributors::

    python tools/i18n_keys.py --missing     # strings without a German translation
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "autoferd"


def tr_literals() -> set[str]:
    """String literals passed to ``tr(...)`` (or a local ``t(...)`` wrapper) in the package."""
    keys: set[str] = set()
    for path in PACKAGE.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in ("tr", "t") and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                keys.add(node.args[0].value)
    return keys


def data_strings() -> set[str]:
    """Strings from code lists and tables that are translated at runtime."""
    sys.path.insert(0, str(ROOT))
    from autoferd import codes, design, logo, samples, templates, validate

    keys: set[str] = set()
    keys |= {p["label"] for p in codes.PROFILES.values()}
    keys |= set(codes.INVOICE_TYPES.values()) | set(codes.UNITS.values())
    keys |= set(codes.PAYMENT_MEANS.values()) | set(codes.COUNTRIES.values())
    keys |= set(codes.VAT_ABBREVIATIONS.values()) | {codes.TAX_TYPE_LABEL}
    for meta in codes.VAT_CATEGORIES.values():
        keys |= {meta["short"], meta["label"],
                 meta["label"].split(" – ", 1)[1].split(" (")[0]}
        reason = meta["default_reason"]
        keys |= set(reason.values()) if isinstance(reason, dict) else {reason} - {""}
    keys |= set(design.PLACEHOLDERS.values())
    keys |= set(logo.POSITIONS.values())
    keys |= set(samples.SAMPLES)
    keys |= {label for label, _ in templates.PARTS.values()} | {templates.LEGACY_NAME}
    keys |= set(validate.LEVEL_LABELS.values()) | set(validate.SOURCE_LABELS.values())
    try:
        from autoferd.gui import items, line_allowances, prepayments, widgets
    except ImportError:  # PySide6 not installed
        pass
    else:
        keys |= set(items.COL_LABELS) | set(items.AC_LABELS) | set(widgets.COLOR_PRESETS)
        keys |= set(line_allowances.LABELS) | set(prepayments.LABELS)
    return keys


def all_keys() -> set[str]:
    return tr_literals() | data_strings()


def main() -> int:
    from autoferd.locale_de import GERMAN

    keys = all_keys()
    if "--missing" in sys.argv:
        missing = sorted(keys - set(GERMAN))
        for key in missing:
            print(repr(key))
        return 1 if missing else 0
    if "--unused" in sys.argv:
        for key in sorted(set(GERMAN) - keys):
            print(repr(key))
        return 0
    for key in sorted(keys):
        print(repr(key))
    return 0


if __name__ == "__main__":
    sys.exit(main())
