"""Workaround for the PySide6 reference-count bug of ``Signal.emit()``."""

import ast
import sys
from pathlib import Path

import pytest

from autoferd.gui.compat import emit

GUI_DIR = Path(__file__).resolve().parents[2] / "autoferd" / "gui"


@pytest.mark.skipif(sys.version_info >= (3, 12), reason="True/False are immortal on 3.12+")
def test_emit_keeps_bool_refcount_balanced(qapp):
    from PySide6.QtCore import QObject, Signal

    class Sender(QObject):
        changed = Signal()

    sender = Sender()
    before = sys.getrefcount(True)
    for _ in range(200):
        emit(sender.changed)
    assert sys.getrefcount(True) >= before


@pytest.mark.skipif(sys.version_info >= (3, 12), reason="True/False are immortal on 3.12+")
def test_items_widget_does_not_leak_bool_references(qapp):
    from autoferd.gui.items import ItemsWidget
    from autoferd.samples import sample_direct_debit

    widget = ItemsWidget()
    invoice = sample_direct_debit()
    before = sys.getrefcount(True)
    for _ in range(20):
        widget.set_items(invoice.items)
        widget.set_allowances_charges(invoice.allowances_charges)
        widget.set_rate_options("AT")
        widget.apply_default_rate()
    assert sys.getrefcount(True) >= before


def test_no_direct_emit_calls_in_gui_code():
    """All signals must be emitted through ``compat.emit`` (see AGENTS.md)."""
    offenders = []
    for path in GUI_DIR.glob("*.py"):
        if path.name == "compat.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "emit"):
                offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []
