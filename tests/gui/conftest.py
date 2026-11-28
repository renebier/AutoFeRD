import pytest

from tests.conftest import delete_top_level_widgets


@pytest.fixture(autouse=True)
def _free_widgets_after_test(qapp):
    """Nach jedem GUI-Test alle Fenster/Widgets freigeben (stabiles Prozessende)."""
    yield
    delete_top_level_widgets()
