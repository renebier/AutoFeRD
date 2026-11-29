"""Regenerate the screenshots in ``docs/img`` (English) and ``docs/img/de`` (German).

Usage::

    QT_QPA_PLATFORM=offscreen python tools/screenshots.py          # both languages
    QT_QPA_PLATFORM=offscreen python tools/screenshots.py --lang de

The script uses isolated settings and a temporary template directory, so it never touches
your own configuration.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def render_pdf_page(pdf: Path, target: Path, width: int = 1240) -> None:
    from PySide6.QtCore import QSize
    from PySide6.QtPdf import QPdfDocument

    doc = QPdfDocument()
    doc.load(str(pdf))
    size = doc.pagePointSize(0)
    image = doc.render(0, QSize(width, int(width * size.height() / size.width())))
    image.save(str(target))


def shoot(lang: str, out: Path) -> None:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from autoferd.builder import build_to_file
    from autoferd.gui.main_window import (
        TAB_CHECK,
        TAB_DESIGN,
        TAB_INVOICE,
        TAB_ITEMS,
        TAB_SELLER,
        MainWindow,
    )
    from autoferd.gui.style import apply_style
    from autoferd.gui.templates_dialog import TemplateManagerDialog
    from autoferd.i18n import set_language
    from autoferd.model import LineAllowanceCharge
    from autoferd.samples import (
        sample_de,
        sample_direct_debit,
        sample_en,
        sample_final_invoice,
    )
    from autoferd.templates import TemplateStore, create_template

    set_language(lang)
    app = QApplication.instance() or QApplication([sys.argv[0]])
    apply_style(app)
    out.mkdir(parents=True, exist_ok=True)
    invoice = sample_en() if lang == "en" else sample_de()

    with tempfile.TemporaryDirectory() as tmp:
        settings = QSettings(str(Path(tmp) / "s.ini"), QSettings.Format.IniFormat)
        store = TemplateStore(Path(tmp) / "templates")
        window = MainWindow(settings=settings, template_store=store)
        window._saved_json = None
        window.resize(1320, 860)
        window.show()
        window.populate(invoice)

        def grab(tab: int, name: str) -> None:
            window.tabs.setCurrentIndex(tab)
            app.processEvents()
            window.grab().save(str(out / name))

        grab(TAB_SELLER, "gui-seller.png")
        grab(TAB_ITEMS, "gui-lines.png")
        with_discount = sample_direct_debit()
        with_discount.items[0].allowances_charges = [
            LineAllowanceCharge(False, Decimal("10"),
                                reason="Mengenrabatt" if lang == "de" else "Volume discount")]
        window.populate(with_discount)
        grab(TAB_ITEMS, "gui-allowances.png")
        final = sample_final_invoice()
        if lang == "en":
            final.language = "en"
        window.populate(final)
        grab(TAB_INVOICE, "gui-final-invoice.png")
        pdf = Path(tmp) / "final.pdf"
        build_to_file(final, pdf)
        render_pdf_page(pdf, out / "sample-final-invoice.png")
        window.populate(invoice)
        grab(TAB_DESIGN, "gui-design.png")
        window.run_check()
        grab(TAB_CHECK, "gui-check.png")

        store.save(create_template(invoice, "Standard" if lang == "de" else "Company default",
                                   ["seller", "payment", "design"]))
        store.save(create_template(invoice, "Wartung Beispiel Handel" if lang == "de"
                                   else "Monthly maintenance", ["seller", "buyer", "items",
                                                                "payment"]))
        store.set_default(store.names()[0])
        dialog = TemplateManagerDialog(window, store)
        dialog.show()
        app.processEvents()
        dialog.grab().save(str(out / "gui-templates.png"))
        dialog.close()

        pdf = Path(tmp) / "sample.pdf"
        build_to_file(invoice, pdf)
        render_pdf_page(pdf, out / "sample-invoice.png")
        window._saved_json = None
        window.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lang", choices=["en", "de"], action="append")
    args = parser.parse_args()
    for lang in args.lang or ["en", "de"]:
        shoot(lang, ROOT / "docs" / "img" / ("" if lang == "en" else lang))
        print(f"screenshots written for {lang}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
