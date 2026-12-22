"""Templates and design in the user interface (German UI)."""

import json

import pytest

from autoferd.model import Design
from autoferd.samples import sample_at, sample_de
from autoferd.templates import PARTS, create_template


@pytest.fixture
def store(window):
    return window.template_store


# ------------------------------------------------------------------ design
def test_design_form_roundtrip(qapp):
    from autoferd.gui.widgets import DesignForm

    form = DesignForm()
    design = Design("#00707A", "Hallo {customer}", "Gruß\n{contact}", "Fußzeile")
    form.set_value(design)
    assert form.value() == design
    design.legal_info_top = True
    form.set_value(design)
    assert form.legal_top.isChecked() and form.value() == design


def test_design_form_color_validation_and_presets(qapp):
    from autoferd.gui.widgets import COLOR_PRESETS, DesignForm

    form = DesignForm()
    form.color_edit.setText("#12")
    assert "d00" in form.color_edit.styleSheet()
    form.color_edit.setText("#abcdef")
    assert form.value().accent_color == "#ABCDEF" and form.color_edit.styleSheet() == ""
    form.set_value(Design())
    assert form.value() == Design()
    assert all(v.startswith("#") and len(v) == 7 for v in COLOR_PRESETS.values())


def test_design_form_color_dialog(qapp, monkeypatch):
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QColorDialog

    from autoferd.gui.widgets import DesignForm

    form = DesignForm()
    monkeypatch.setattr(QColorDialog, "getColor", lambda *a, **k: QColor("#5B3A8C"))
    form.choose_color()
    assert form.value().accent_color == "#5B3A8C"


def test_window_design_tab(window):
    from autoferd.gui.main_window import TAB_DESIGN

    inv = sample_de()
    inv.design = Design("#1B7A2F", "Einleitung", "Schluss", "Fuß")
    window.populate(inv)
    assert window.collect().design == inv.design
    window.design_form.color_edit.setText("wrong")
    report = window.run_check()
    item = next(window.findings.topLevelItem(i)
                for i in range(window.findings.topLevelItemCount())
                if window.findings.topLevelItem(i).text(1) == "AF-60")
    window._goto_finding(item)
    assert window.tabs.currentIndex() == TAB_DESIGN
    assert not report.has_errors  # warning only


# ------------------------------------------------------------------ templates
def test_legacy_template_migrated(qapp, tmp_path):
    from PySide6.QtCore import QSettings

    from autoferd.gui.main_window import MainWindow
    from autoferd.templates import TemplateStore

    inv = sample_at().to_dict()
    settings = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    settings.setValue("template", json.dumps({"seller": inv["seller"], "bank": inv["bank"]}))
    store = TemplateStore(tmp_path / "t")
    win = MainWindow(settings=settings, template_store=store)
    win._saved_json = None
    assert store.default_name() == "Standard-Absender" and not settings.contains("template")
    assert win.seller_form.value() == sample_at().seller  # new invoice already pre-filled


def test_new_invoice_uses_default_template(window, store):
    inv = sample_at()
    inv.design.accent_color = "#C8641E"
    store.save(create_template(inv, "AT", ["seller", "payment", "design"]))
    store.set_default("AT")
    window.new_invoice(confirm=False)
    got = window.collect(strict=False)
    assert got.seller == inv.seller and got.design.accent_color == "#C8641E"
    assert got.payment_terms == inv.payment_terms
    assert (got.due_date - got.issue_date).days == 30


def test_new_from_template(window, store):
    from autoferd.gui.main_window import TAB_ITEMS

    window.settings.setValue("last_number", "RE-2027-0009")
    store.save(create_template(sample_at(), "Projekt", list(PARTS)))
    assert window.new_from_template("Projekt")
    got = window.collect()
    assert got.number == "RE-2027-0010" and got.items == sample_at().items
    assert got.buyer == sample_at().buyer and window.tabs.currentIndex() == TAB_ITEMS


def test_new_from_missing_template_warns(window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    seen = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: seen.append(a[2]))
    assert not window.new_from_template("does not exist")
    assert "nicht gefunden" in seen[0]


def test_apply_template_to_current(window, store):
    inv = sample_at()
    inv.design = Design("#5B3A8C", "Hallo", "", "")
    store.save(create_template(inv, "Design", ["design"]))
    window.populate(sample_de())
    assert window.apply_template_to_current("Design")
    got = window.collect()
    assert got.design == inv.design and got.number == sample_de().number
    assert got.seller == sample_de().seller


def test_save_dialog(window, store, monkeypatch):
    from autoferd.gui.templates_dialog import SaveTemplateDialog

    dlg = SaveTemplateDialog(window, store, sample_de(), parts=("seller", "design"))
    assert dlg.selected_parts() == ["seller", "design"]
    assert dlg.make_default.isChecked()  # the first template becomes the default
    dlg.name.setCurrentText("Muster")
    dlg.description.setText("Description")
    dlg.part_checks["payment"].setChecked(True)
    dlg.accept()
    assert dlg.saved is not None and store.load("Muster").parts == ["seller", "payment",
                                                                     "design"]
    assert store.default_name() == "Muster"


def test_save_dialog_validation_and_overwrite(window, store, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from autoferd.gui.templates_dialog import SaveTemplateDialog

    warnings, answers = [], [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: answers.pop(0))
    dlg = SaveTemplateDialog(window, store, sample_de())
    dlg.accept()  # without a name
    assert warnings and dlg.saved is None
    store.save(create_template(sample_de(), "Doppelt", ["seller"]))
    dlg.name.setCurrentText("Doppelt")
    dlg.accept()  # "No" when asked to overwrite
    assert dlg.saved is None
    dlg.accept()  # "Yes"
    assert dlg.saved is not None and store.load("Doppelt").parts == list(
        p for p in PARTS if p in ("seller", "payment", "design"))


def test_save_as_template_from_window(window, store, monkeypatch):
    from autoferd.gui import main_window

    def fake_exec(self):
        self.name.setCurrentText("Aus Fenster")
        self.accept()

    monkeypatch.setattr(main_window.SaveTemplateDialog, "exec", fake_exec)
    window.populate(sample_at())
    tpl = window.save_as_template(("seller",))
    assert tpl is not None and store.load("Aus Fenster").data["seller"]["name"] == \
        "Alpen Consulting GmbH"


def test_manager_dialog_actions(window, store, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

    from autoferd.gui.templates_dialog import TemplateManagerDialog

    store.save(create_template(sample_de(), "B-Vorlage", ["seller"]))
    store.save(create_template(sample_at(), "A-Vorlage", ["seller", "items"],
                               "Beschreibung A"))
    dlg = TemplateManagerDialog(window, store)
    assert dlg.tree.topLevelItemCount() == 2 and dlg.selected_name() == "A-Vorlage"
    assert "Beschreibung A" in dlg.details.text()

    dlg.toggle_default()
    assert store.default_name() == "A-Vorlage" and dlg.tree.topLevelItem(0).text(0) == "★ A-Vorlage"
    assert dlg.buttons["default"].text() == "Standard aufheben"

    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Neu-Vorlage", True))
    dlg.rename()
    assert "Neu-Vorlage" in store.names() and store.default_name() == "Neu-Vorlage"

    target = tmp_path / "export.template.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    dlg.export_file()
    assert target.exists()

    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    dlg.delete()
    assert "Neu-Vorlage" not in store.names()

    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(target), ""))
    dlg.import_file()
    assert "Neu-Vorlage" in store.names()
    dlg.import_file()  # already exists → answering "Yes" replaces it
    assert store.names().count("Neu-Vorlage") == 1

    dlg.select("B-Vorlage")
    dlg.choose("apply")
    assert dlg.result_action == ("apply", "B-Vorlage")


def test_manager_import_invalid(window, store, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from autoferd.gui.templates_dialog import TemplateManagerDialog

    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    warnings = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    dlg = TemplateManagerDialog(window, store)
    assert not dlg.empty_hint.isHidden()  # empty list with a hint
    dlg.import_file()
    assert warnings and "keine AutoFERD-Vorlage" in warnings[0]


def test_manage_templates_flow(window, store, monkeypatch):
    from autoferd.gui import main_window

    store.save(create_template(sample_at(), "Projekt", ["seller", "buyer"]))

    def fake_exec(self):
        self.select("Projekt")
        self.choose("new")

    monkeypatch.setattr(main_window.TemplateManagerDialog, "exec", fake_exec)
    window.manage_templates()
    assert window.collect(strict=False).buyer == sample_at().buyer


def test_save_dialog_accepts_legacy_part_names(window, store):
    from autoferd.gui.templates_dialog import SaveTemplateDialog

    dlg = SaveTemplateDialog(window, store, sample_de(), parts=("absender", "gestaltung"))
    assert dlg.selected_parts() == ["seller", "design"]


def test_manager_details_escape_html(window, store):
    from autoferd.gui.templates_dialog import TemplateManagerDialog

    store.save(create_template(sample_de(), "<b>X</b>", ["seller"], "<img src=x>"))
    dlg = TemplateManagerDialog(window, store)
    html = dlg.details.text()
    assert "&lt;img src=x&gt;" in html and "<img" not in html
    assert "&lt;b&gt;X&lt;/b&gt;" in html
