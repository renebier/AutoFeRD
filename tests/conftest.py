"""Shared fixtures of the AutoFERD test suite.

Layout:
    tests/unit/         fast tests of single modules (no GUI)
    tests/gui/          user interface, headless via QT_QPA_PLATFORM=offscreen
    tests/integration/  end-to-end tests and the external Mustang validator

The UI language is fixed to English for every test (see ``_english_ui``); tests that
check German texts switch the language explicitly or use German invoices
(``Invoice.language == "de"``, the default of the samples).
"""

from __future__ import annotations

import gc
import os
import shutil
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from autoferd.i18n import set_language
from autoferd.model import Address, BankAccount, Invoice, LineItem, Party
from autoferd.samples import SAMPLES, sample_de
from autoferd.validate import schematron_available

TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(config, items):
    """Add markers automatically based on the directory."""
    for item in items:
        parts = Path(str(item.fspath)).relative_to(TESTS_DIR).parts
        if parts[0] == "gui":
            item.add_marker(pytest.mark.gui)


# ------------------------------------------------------------------ isolation

@pytest.fixture(autouse=True)
def _isolated_template_dir(tmp_path, monkeypatch):
    """Tests must never read or write the user's real templates."""
    monkeypatch.setenv("AUTOFERD_TEMPLATES", str(tmp_path / "templates"))
    monkeypatch.delenv("AUTOFERD_VORLAGEN", raising=False)


@pytest.fixture(autouse=True)
def _english_ui():
    """Deterministic UI language regardless of the machine's locale."""
    set_language("en")
    yield
    set_language("en")


@pytest.fixture
def german_ui():
    """Switch the UI language to German for one test."""
    set_language("de")
    yield
    set_language("en")


# ------------------------------------------------------------------ invoices

@pytest.fixture
def invoice() -> Invoice:
    """Valid German standard invoice (fresh copy per test)."""
    return sample_de()


@pytest.fixture
def minimal_invoice() -> Invoice:
    """Smallest valid invoice, built independently of the sample data."""
    return Invoice(
        number="T-1",
        issue_date=date(2026, 1, 15),
        delivery_date=date(2026, 1, 14),
        due_date=date(2026, 1, 29),
        seller=Party(name="Verkäufer GmbH", vat_id="DE111111111",
                     address=Address("Weg 1", "", "12345", "Stadt", "DE")),
        buyer=Party(name="Käufer AG", address=Address("Platz 2", "", "54321", "Dorf", "DE")),
        bank=BankAccount(iban="DE02120300000000202051"),
        items=[LineItem("Ware", quantity=D("2"), unit_price=D("10.00"), vat_rate=D("19"))],
    )


SAMPLE_IDS = ["de", "at", "reverse-charge", "small-business", "xrechnung", "english",
              "direct-debit", "final-invoice"]
assert len(SAMPLE_IDS) == len(SAMPLES)


@pytest.fixture(params=list(SAMPLES), ids=SAMPLE_IDS)
def any_sample(request) -> Invoice:
    """Parametrised over all sample invoices."""
    return SAMPLES[request.param]()


# ------------------------------------------------------------------ environment

needs_schematron = pytest.mark.skipif(not schematron_available(),
                                      reason="saxonche is not installed")


@pytest.fixture(scope="session")
def mustang_jar() -> Path:
    """Path to the Mustang CLI JAR (environment variable MUSTANG_JAR), otherwise skip."""
    jar = os.environ.get("MUSTANG_JAR")
    if not jar or not Path(jar).is_file():
        pytest.skip("MUSTANG_JAR not set – external validator not available")
    if shutil.which("java") is None:
        pytest.skip("Java is not installed")
    return Path(jar)


# ------------------------------------------------------------------ GUI

def delete_top_level_widgets() -> None:
    """Release all parentless Qt widgets immediately.

    Otherwise Python frees such widgets (often kept alive by reference cycles from
    signal lambdas) only when the interpreter exits – after the QApplication. That
    sporadically causes a segmentation fault when the test process ends.
    """
    import shiboken6
    from PySide6.QtWidgets import QApplication

    for widget in QApplication.topLevelWidgets():
        if shiboken6.isValid(widget) and widget.parent() is None:
            shiboken6.delete(widget)
    QApplication.processEvents()
    gc.collect()


@pytest.fixture(scope="session")
def qapp():
    qtwidgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from autoferd.gui.style import apply_style

    app = qtwidgets.QApplication.instance() or qtwidgets.QApplication(["autoferd-tests"])
    apply_style(app)  # tests run with the real look
    yield app
    delete_top_level_widgets()
    app.shutdown()  # destroy the QApplication in a controlled way before interpreter exit


@pytest.fixture
def window(qapp, tmp_path):
    """Main window with isolated settings (no questions when closing)."""
    from PySide6.QtCore import QSettings

    from autoferd.gui.main_window import MainWindow
    from autoferd.templates import TemplateStore

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    win = MainWindow(settings=settings, template_store=TemplateStore(tmp_path / "templates"))
    win._saved_json = None
    yield win
    win._saved_json = None
    win.close()
    qapp.processEvents()
