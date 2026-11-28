"""Dialoge zum Speichern, Auswählen und Verwalten von Rechnungsvorlagen."""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from ..model import Invoice
from ..templates import (
    DEFAULT_PARTS,
    PARTS,
    InvoiceTemplate,
    TemplateError,
    TemplateExistsError,
    TemplateStore,
    create_template,
)

FILE_FILTER = "AutoFERD-Vorlage (*.vorlage.json *.json)"


class SaveTemplateDialog(QDialog):
    """Aktuelle Rechnung (ausgewählte Bausteine) als Vorlage speichern."""

    def __init__(self, parent, store: TemplateStore, invoice: Invoice, *,
                 parts: Iterable[str] = DEFAULT_PARTS, name: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Als Vorlage speichern")
        self.store = store
        self.invoice = invoice
        self.saved: InvoiceTemplate | None = None
        lay = QVBoxLayout(self)

        form = QFormLayout()
        self.name = QComboBox()
        self.name.setEditable(True)
        self.name.addItems(store.names())
        self.name.setCurrentText(name)
        self.name.lineEdit().setPlaceholderText("z. B. Wartungsvertrag Beispiel Handel")
        form.addRow("Name *", self.name)
        self.description = QLineEdit()
        self.description.setPlaceholderText("optional, z. B. monatliche Abrechnung")
        form.addRow("Beschreibung", self.description)
        lay.addLayout(form)

        box = QGroupBox("Was soll die Vorlage enthalten?")
        bl = QVBoxLayout(box)
        self.part_checks: dict[str, QCheckBox] = {}
        selected = set(parts)
        for key, (label, _fields) in PARTS.items():
            check = QCheckBox(label)
            check.setChecked(key in selected)
            self.part_checks[key] = check
            bl.addWidget(check)
        hint = QLabel("Rechnungsnummer und Datum werden nie übernommen. Das Zahlungsziel wird "
                      "in Tagen gespeichert und bei jeder neuen Rechnung neu berechnet.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray")
        bl.addWidget(hint)
        lay.addWidget(box)

        self.make_default = QCheckBox("Für neue Rechnungen als Standard verwenden")
        self.make_default.setChecked(not store.default_name())
        lay.addWidget(self.make_default)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.resize(480, 0)

    def selected_parts(self) -> list[str]:
        return [k for k, c in self.part_checks.items() if c.isChecked()]

    def accept(self) -> None:
        try:
            template = create_template(self.invoice, self.name.currentText(),
                                       self.selected_parts(), self.description.text())
        except TemplateError as exc:
            QMessageBox.warning(self, "Vorlage", str(exc))
            return
        overwrite = False
        if self.store.exists(template.name):
            answer = QMessageBox.question(
                self, "Vorlage", f"Die Vorlage „{template.name}“ gibt es bereits. Ersetzen?")
            if answer != QMessageBox.StandardButton.Yes:
                return
            overwrite = True
        try:
            self.store.save(template, overwrite=overwrite)
            if self.make_default.isChecked():
                self.store.set_default(template.name)
        except (TemplateError, OSError) as exc:
            QMessageBox.critical(self, "Vorlage",
                                 f"Vorlage konnte nicht gespeichert werden:\n{exc}")
            return
        self.saved = template
        super().accept()


class TemplateManagerDialog(QDialog):
    """Vorlagen auflisten, anwenden, umbenennen, löschen, importieren und exportieren.

    Nach ``exec()`` steht die gewählte Aktion in ``result_action``:
    ``("new", name)`` = neue Rechnung aus Vorlage, ``("apply", name)`` = auf aktuelle anwenden.
    """

    def __init__(self, parent, store: TemplateStore):
        super().__init__(parent)
        self.setWindowTitle("Vorlagen")
        self.store = store
        self.result_action: tuple[str, str] | None = None
        self.resize(820, 440)
        lay = QHBoxLayout(self)

        left = QVBoxLayout()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name", "Inhalt", "Zahlungsziel", "Geändert"])
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(0, 220)
        self.tree.setColumnWidth(1, 300)
        self.tree.currentItemChanged.connect(self._update_details)
        self.tree.itemDoubleClicked.connect(lambda *_: self.choose("new"))
        left.addWidget(self.tree, 1)
        self.details = QLabel()
        self.details.setWordWrap(True)
        self.details.setTextFormat(Qt.TextFormat.RichText)
        left.addWidget(self.details)
        self.empty_hint = QLabel(
            "Noch keine Vorlagen vorhanden. Eine Rechnung ausfüllen und über "
            "<b>Vorlagen → Aktuelle Rechnung als Vorlage speichern…</b> anlegen.")
        self.empty_hint.setWordWrap(True)
        left.addWidget(self.empty_hint)
        lay.addLayout(left, 1)

        right = QVBoxLayout()
        self.buttons: dict[str, QPushButton] = {}

        def button(key: str, text: str, slot, needs_selection: bool = True) -> None:
            b = QPushButton(text)
            b.clicked.connect(slot)
            b.setProperty("needs_selection", needs_selection)
            self.buttons[key] = b
            right.addWidget(b)

        button("new", "Neue Rechnung daraus", lambda: self.choose("new"))
        self.buttons["new"].setDefault(True)
        button("apply", "Auf aktuelle Rechnung anwenden", lambda: self.choose("apply"))
        right.addSpacing(12)
        button("default", "Als Standard festlegen", self.toggle_default)
        button("rename", "Umbenennen…", self.rename)
        button("delete", "Löschen…", self.delete)
        right.addSpacing(12)
        button("import", "Importieren…", self.import_file, needs_selection=False)
        button("export", "Exportieren…", self.export_file)
        button("folder", "Ordner öffnen", self.open_folder, needs_selection=False)
        right.addStretch(1)
        close = QPushButton("Schließen")
        close.clicked.connect(self.reject)
        right.addWidget(close)
        lay.addLayout(right)
        self.refresh()

    # ------------------------------------------------------------ Liste
    def refresh(self, select: str | None = None) -> None:
        current = select or self.selected_name()
        default = self.store.default_name()
        self.tree.clear()
        bold = QFont()
        bold.setBold(True)
        for tpl in self.store.list():
            label = f"★ {tpl.name}" if tpl.name == default else tpl.name
            due = f"{tpl.due_days} Tage" if tpl.due_days is not None else "–"
            item = QTreeWidgetItem([label, tpl.summary(), due, tpl.modified.replace("T", " ")])
            item.setData(0, Qt.ItemDataRole.UserRole, tpl.name)
            item.setToolTip(1, tpl.summary())
            if tpl.name == default:
                item.setFont(0, bold)
            self.tree.addTopLevelItem(item)
            if tpl.name == current:
                self.tree.setCurrentItem(item)
        if self.tree.currentItem() is None and self.tree.topLevelItemCount():
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self.empty_hint.setVisible(self.tree.topLevelItemCount() == 0)
        self._update_details()

    def selected_name(self) -> str | None:
        item = self.tree.currentItem() if hasattr(self, "tree") else None
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def select(self, name: str) -> None:
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.data(0, Qt.ItemDataRole.UserRole) == name:
                self.tree.setCurrentItem(item)

    def _update_details(self, *_args) -> None:
        name = self.selected_name()
        for b in self.buttons.values():
            if b.property("needs_selection"):
                b.setEnabled(name is not None)
        if name is None:
            self.details.setText("")
            return
        try:
            tpl = self.store.load(name)
        except TemplateError as exc:
            self.details.setText(f"<span style='color:#b00020'>{exc}</span>")
            return
        is_default = self.store.default_name() == tpl.name
        self.buttons["default"].setText("Standard aufheben" if is_default
                                        else "Als Standard festlegen")
        desc = f"{tpl.description}<br>" if tpl.description else ""
        marker = " (Standard für neue Rechnungen)" if is_default else ""
        self.details.setText(f"<b>{tpl.name}</b>{marker}<br>{desc}"
                             f"<span style='color:gray'>Enthält: {tpl.summary()}</span>")

    # ------------------------------------------------------------ Aktionen
    def choose(self, mode: str) -> None:
        name = self.selected_name()
        if name is None:
            return
        self.result_action = (mode, name)
        self.accept()

    def toggle_default(self) -> None:
        name = self.selected_name()
        if name is None:
            return
        self.store.set_default(None if self.store.default_name() == name else name)
        self.refresh(select=name)

    def rename(self) -> None:
        name = self.selected_name()
        if name is None:
            return
        new, ok = QInputDialog.getText(self, "Vorlage umbenennen", "Neuer Name:", text=name)
        if not ok or not new.strip() or new.strip() == name:
            return
        try:
            tpl = self.store.rename(name, new)
        except TemplateError as exc:
            QMessageBox.warning(self, "Vorlage", str(exc))
            return
        self.refresh(select=tpl.name)

    def delete(self) -> None:
        name = self.selected_name()
        if name is None:
            return
        answer = QMessageBox.question(self, "Vorlage löschen",
                                      f"Vorlage „{name}“ wirklich löschen?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.store.delete(name)
        except TemplateError as exc:
            QMessageBox.warning(self, "Vorlage", str(exc))
        self.refresh()

    def import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Vorlage importieren", "", FILE_FILTER)
        if not path:
            return
        try:
            try:
                tpl = self.store.import_file(path)
            except TemplateExistsError as exc:
                answer = QMessageBox.question(self, "Vorlage importieren",
                                              f"{exc} Vorhandene Vorlage ersetzen?")
                if answer != QMessageBox.StandardButton.Yes:
                    return
                tpl = self.store.import_file(path, overwrite=True)
        except TemplateError as exc:
            QMessageBox.warning(self, "Vorlage importieren", str(exc))
            return
        self.refresh(select=tpl.name)

    def export_file(self) -> None:
        name = self.selected_name()
        if name is None:
            return
        from ..templates import SUFFIX, slugify

        target, _ = QFileDialog.getSaveFileName(self, "Vorlage exportieren",
                                                f"{slugify(name)}{SUFFIX}", FILE_FILTER)
        if not target:
            return
        try:
            self.store.export(name, target)
        except (TemplateError, OSError) as exc:
            QMessageBox.warning(self, "Vorlage exportieren", str(exc))

    def open_folder(self) -> None:
        self.store.directory.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.directory)))
