"""Fixtures for the GUI tests.

The GUI tests run with the **German** user interface by default: this exercises the
translation catalogue end to end (labels, number formats, messages). Tests of the
English interface use the ``english_window`` fixture.
"""

import pytest

from autoferd.i18n import set_language
from tests.conftest import delete_top_level_widgets


@pytest.fixture(autouse=True)
def _german_ui_for_gui_tests(_english_ui):
    set_language("de")
    yield
    set_language("en")


@pytest.fixture(autouse=True)
def _free_widgets_after_test(qapp):
    """Release all windows/widgets after each GUI test (stable process exit)."""
    yield
    delete_top_level_widgets()


@pytest.fixture
def english_window(qapp, tmp_path):
    """Main window with the English user interface."""
    from PySide6.QtCore import QSettings

    from autoferd.gui.main_window import MainWindow
    from autoferd.templates import TemplateStore

    set_language("en")
    settings = QSettings(str(tmp_path / "settings-en.ini"), QSettings.Format.IniFormat)
    win = MainWindow(settings=settings, template_store=TemplateStore(tmp_path / "templates-en"))
    win._saved_json = None
    yield win
    win._saved_json = None
    win.close()
    qapp.processEvents()
