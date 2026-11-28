"""Dialogs to save, choose and manage invoice templates."""

from __future__ import annotations

from collections.abc import Iterable
from html import escape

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

from ..i18n import tr
from ..model import Invoice
from ..templates import (
    DEFAULT_PARTS,
    PARTS,
    SUFFIX,
    InvoiceTemplate,
    TemplateError,
    TemplateExistsError,
    TemplateStore,
    create_template,
    normalize_part,
    part_label,
    slugify,
)


def file_filter() -> str:
    return tr("AutoFERD template (*.template.json *.vorlage.json *.json)")


class SaveTemplateDialog(QDialog):
    """Save the current invoice (selected parts) as a template."""

    def __init__(self, parent, store: TemplateStore, invoice: Invoice, *,
                 parts: Iterable[str] = DEFAULT_PARTS, name: str = ""):
        super().__init__(parent)
        self.setWindowTitle(tr("Save as template"))
        self.store = store
        self.invoice = invoice
        self.saved: InvoiceTemplate | None = None
        lay = QVBoxLayout(self)

        form = QFormLayout()
        self.name = QComboBox()
        self.name.setEditable(True)
        self.name.addItems(store.names())
        self.name.setCurrentText(name)
        self.name.lineEdit().setPlaceholderText(tr("e.g. maintenance contract Beispiel Handel"))
        form.addRow(tr("Name *"), self.name)
        self.description = QLineEdit()
        self.description.setPlaceholderText(tr("optional, e.g. monthly billing"))
        form.addRow(tr("Description"), self.description)
        lay.addLayout(form)

        box = QGroupBox(tr("What should the template contain?"))
        bl = QVBoxLayout(box)
        self.part_checks: dict[str, QCheckBox] = {}
        selected = {normalize_part(p) for p in parts}
        for key in PARTS:
            check = QCheckBox(part_label(key))
            check.setChecked(key in selected)
            self.part_checks[key] = check
            bl.addWidget(check)
        hint = QLabel(tr("Invoice number and dates are never copied. The payment period is "
                         "stored in days and recalculated for every new invoice."))
        hint.setWordWrap(True)
        hint.setObjectName("Hint")
        bl.addWidget(hint)
        lay.addWidget(box)

        self.make_default = QCheckBox(tr("Use as default for new invoices"))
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
            QMessageBox.warning(self, tr("Template"), str(exc))
            return
        overwrite = False
        if self.store.exists(template.name):
            answer = QMessageBox.question(
                self, tr("Template"),
                tr("The template \u201c{name}\u201d already exists. Replace it?",
                   name=template.name))
            if answer != QMessageBox.StandardButton.Yes:
                return
            overwrite = True
        try:
            self.store.save(template, overwrite=overwrite)
            if self.make_default.isChecked():
                self.store.set_default(template.name)
        except (TemplateError, OSError) as exc:
            QMessageBox.critical(self, tr("Template"),
                                 tr("The template could not be saved:") + f"\n{exc}")
            return
        self.saved = template
        super().accept()


class TemplateManagerDialog(QDialog):
    """List, apply, rename, delete, import and export templates.

    After ``exec()`` the chosen action is in ``result_action``:
    ``("new", name)`` = new invoice from the template, ``("apply", name)`` = apply to the
    current invoice.
    """

    def __init__(self, parent, store: TemplateStore):
        super().__init__(parent)
        self.setWindowTitle(tr("Templates"))
        self.store = store
        self.result_action: tuple[str, str] | None = None
        self.resize(820, 440)
        lay = QHBoxLayout(self)

        left = QVBoxLayout()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("Name"), tr("Content"), tr("Payment period"),
                                   tr("Modified")])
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
            tr("No templates yet. Fill in an invoice and create one with "
               "<b>Templates → Save current invoice as template…</b>"))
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

        button("new", tr("New invoice from it"), lambda: self.choose("new"))
        self.buttons["new"].setDefault(True)
        button("apply", tr("Apply to current invoice"), lambda: self.choose("apply"))
        right.addSpacing(12)
        button("default", tr("Set as default"), self.toggle_default)
        button("rename", tr("Rename…"), self.rename)
        button("delete", tr("Delete…"), self.delete)
        right.addSpacing(12)
        button("import", tr("Import…"), self.import_file, needs_selection=False)
        button("export", tr("Export…"), self.export_file)
        button("folder", tr("Open folder"), self.open_folder, needs_selection=False)
        right.addStretch(1)
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.reject)
        right.addWidget(close)
        lay.addLayout(right)
        self.refresh()

    # ------------------------------------------------------------ list
    def refresh(self, select: str | None = None) -> None:
        current = select or self.selected_name()
        default = self.store.default_name()
        self.tree.clear()
        bold = QFont()
        bold.setBold(True)
        for tpl in self.store.list():
            label = f"★ {tpl.name}" if tpl.name == default else tpl.name
            due = tr("{n} days", n=tpl.due_days) if tpl.due_days is not None else "–"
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
            self.details.setText(f"<span style='color:#b00020'>{escape(str(exc))}</span>")
            return
        is_default = self.store.default_name() == tpl.name
        self.buttons["default"].setText(tr("Remove default") if is_default
                                        else tr("Set as default"))
        # names and descriptions come from (possibly imported) files: escape them
        desc = f"{escape(tpl.description)}<br>" if tpl.description else ""
        marker = " " + escape(tr("(default for new invoices)")) if is_default else ""
        contains = escape(tr("Contains: {parts}", parts=tpl.summary()))
        self.details.setText(f"<b>{escape(tpl.name)}</b>{marker}<br>{desc}"
                             f"<span style='color:gray'>{contains}</span>")

    # ------------------------------------------------------------ actions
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
        new, ok = QInputDialog.getText(self, tr("Rename template"), tr("New name:"), text=name)
        if not ok or not new.strip() or new.strip() == name:
            return
        try:
            tpl = self.store.rename(name, new)
        except TemplateError as exc:
            QMessageBox.warning(self, tr("Template"), str(exc))
            return
        self.refresh(select=tpl.name)

    def delete(self) -> None:
        name = self.selected_name()
        if name is None:
            return
        answer = QMessageBox.question(self, tr("Delete template"),
                                      tr("Really delete the template \u201c{name}\u201d?",
                                         name=name))
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.store.delete(name)
        except TemplateError as exc:
            QMessageBox.warning(self, tr("Template"), str(exc))
        self.refresh()

    def import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("Import template"), "", file_filter())
        if not path:
            return
        try:
            try:
                tpl = self.store.import_file(path)
            except TemplateExistsError as exc:
                answer = QMessageBox.question(self, tr("Import template"),
                                              f"{exc} " + tr("Replace the existing template?"))
                if answer != QMessageBox.StandardButton.Yes:
                    return
                tpl = self.store.import_file(path, overwrite=True)
        except TemplateError as exc:
            QMessageBox.warning(self, tr("Import template"), str(exc))
            return
        self.refresh(select=tpl.name)

    def export_file(self) -> None:
        name = self.selected_name()
        if name is None:
            return
        target, _ = QFileDialog.getSaveFileName(self, tr("Export template"),
                                                f"{slugify(name)}{SUFFIX}", file_filter())
        if not target:
            return
        try:
            self.store.export(name, target)
        except (TemplateError, OSError) as exc:
            QMessageBox.warning(self, tr("Export template"), str(exc))

    def open_folder(self) -> None:
        self.store.directory.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.directory)))
