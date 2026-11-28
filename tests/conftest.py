"""Gemeinsame Fixtures der AutoFERD-Testsuite.

Aufbau:
    tests/unit/         schnelle Tests einzelner Module (ohne GUI)
    tests/gui/          Oberfläche, headless über QT_QPA_PLATFORM=offscreen
    tests/integration/  Ende-zu-Ende und externer Mustang-Validator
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

from autoferd.model import Address, BankAccount, Invoice, LineItem, Party
from autoferd.samples import SAMPLES, sample_de
from autoferd.validate import schematron_available

TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(config, items):
    """Marker automatisch anhand des Verzeichnisses vergeben."""
    for item in items:
        parts = Path(str(item.fspath)).relative_to(TESTS_DIR).parts
        if parts[0] == "gui":
            item.add_marker(pytest.mark.gui)


# ------------------------------------------------------------------ Isolation

@pytest.fixture(autouse=True)
def _isolated_template_dir(tmp_path, monkeypatch):
    """Tests dürfen nie echte Benutzervorlagen lesen oder schreiben."""
    monkeypatch.setenv("AUTOFERD_VORLAGEN", str(tmp_path / "vorlagen"))


# ------------------------------------------------------------------ Rechnungen

@pytest.fixture
def invoice() -> Invoice:
    """Gültige deutsche Standardrechnung (frische Kopie je Test)."""
    return sample_de()


@pytest.fixture
def minimal_invoice() -> Invoice:
    """Kleinste gültige Rechnung, unabhängig von den Beispieldaten aufgebaut."""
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


SAMPLE_IDS = ["de", "at", "reverse-charge", "kleinunternehmer", "xrechnung"]
assert len(SAMPLE_IDS) == len(SAMPLES)


@pytest.fixture(params=list(SAMPLES), ids=SAMPLE_IDS)
def any_sample(request) -> Invoice:
    """Parametrisiert über alle Beispielrechnungen."""
    return SAMPLES[request.param]()


# ------------------------------------------------------------------ Umgebung

needs_schematron = pytest.mark.skipif(not schematron_available(),
                                      reason="saxonche nicht installiert")


@pytest.fixture(scope="session")
def mustang_jar() -> Path:
    """Pfad zum Mustang-CLI-JAR (Umgebungsvariable MUSTANG_JAR), sonst Test überspringen."""
    jar = os.environ.get("MUSTANG_JAR")
    if not jar or not Path(jar).is_file():
        pytest.skip("MUSTANG_JAR nicht gesetzt – externer Validator nicht verfügbar")
    if shutil.which("java") is None:
        pytest.skip("Java nicht installiert")
    return Path(jar)


# ------------------------------------------------------------------ GUI

def delete_top_level_widgets() -> None:
    """Alle elternlosen Qt-Widgets sofort freigeben.

    Ohne das gibt Python solche Widgets (oft über Referenzzyklen aus Signal-Lambdas)
    erst beim Interpreter-Ende frei – nach der QApplication. Das führt sporadisch
    zu einem Segmentation Fault beim Beenden des Testprozesses.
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
    apply_style(app)  # Tests laufen mit dem echten Erscheinungsbild
    yield app
    delete_top_level_widgets()
    app.shutdown()  # QApplication kontrolliert vor dem Interpreter-Ende zerstören


@pytest.fixture
def window(qapp, tmp_path):
    """Hauptfenster mit isolierten Einstellungen (keine Rückfragen beim Schließen)."""
    from PySide6.QtCore import QSettings

    from autoferd.gui.main_window import MainWindow
    from autoferd.templates import TemplateStore

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    win = MainWindow(settings=settings, template_store=TemplateStore(tmp_path / "vorlagen"))
    win._saved_json = None
    yield win
    win._saved_json = None
    win.close()
    qapp.processEvents()
