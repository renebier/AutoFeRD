"""PySide6 user interface of AutoFERD."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path


def run(argv: list[str] | None = None) -> int:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from .. import APP_NAME
    from ..i18n import set_language
    from .main_window import UI_LANGUAGE_KEY, MainWindow
    from .style import apply_style

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    # UI language: saved choice (Settings menu), otherwise AUTOFERD_LANG / system locale
    saved = QSettings(APP_NAME, APP_NAME).value(UI_LANGUAGE_KEY, "", str)
    set_language(saved or None)
    if not saved and not os.environ.get("AUTOFERD_LANG"):
        # Qt knows the OS user interface language reliably, also on Windows and macOS
        from PySide6.QtCore import QLocale

        set_language(QLocale.system().name())
    _install_qt_translations(app)
    apply_style(app)
    window = MainWindow()
    window.show()
    return app.exec()


def _install_qt_translations(app) -> None:
    """Translate Qt's own dialogs and buttons (e.g. "Cancel") into the UI language."""
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator

    from ..i18n import get_language

    if get_language() == "en":
        return
    translator = QTranslator(app)
    path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(QLocale(get_language()), "qtbase", "_", path):
        app.installTranslator(translator)


def _free(widget) -> None:
    """Release a Qt object immediately (not only when the interpreter exits)."""
    import shiboken6
    from PySide6.QtWidgets import QApplication

    if shiboken6.isValid(widget):
        shiboken6.delete(widget)
    QApplication.processEvents()


def selftest(output: str | Path, *, shutdown_app: bool = False) -> int:
    """Automatic functional test of the complete application (also of the built EXE).

    Opens the main window invisibly, loads a sample invoice through the user
    interface, validates it (incl. Schematron), creates the ZUGFeRD PDF and
    validates that again. The log is written to ``<output>.log`` because the GUI
    EXE has no console on Windows.

    With ``shutdown_app`` the QApplication is shut down in a controlled way at the
    end (when running as a separate process, so that it exits with the result code).

    Returns: 0 = OK, 1 = validation errors, 2 = Schematron unavailable, 3 = exception.
    """
    output = Path(output)
    log_lines: list[str] = []

    def log(msg: str) -> None:
        log_lines.append(msg)

    code = 3
    try:
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        from .. import __version__
        from ..builder import build_to_file
        from ..samples import sample_de
        from ..validate import validate_invoice, validate_pdf
        from .main_window import MainWindow

        app = QApplication.instance() or QApplication([sys.argv[0]])
        with tempfile.TemporaryDirectory() as tmp:
            settings = QSettings(str(Path(tmp) / "selftest.ini"), QSettings.Format.IniFormat)
            from ..templates import TemplateStore

            window = MainWindow(settings=settings,
                                template_store=TemplateStore(Path(tmp) / "templates"))
            window._saved_json = None
            window.populate(sample_de())
            invoice = window.collect()
            log(f"AutoFERD {__version__} self-test – invoice {invoice.number}")
            report = validate_invoice(invoice)
            log(f"Form validation: {len(report.errors)} error(s), "
                f"Schematron={'yes' if report.schematron_checked else 'no'}")
            if report.has_errors:
                log(report.as_text())
                code = 1
            else:
                build_to_file(invoice, output)
                pdf_report = validate_pdf(output)
                log(f"PDF created: {output} ({output.stat().st_size} bytes)")
                log(f"PDF validation: {len(pdf_report.errors)} error(s)")
                if pdf_report.has_errors:
                    log(pdf_report.as_text())
                    code = 1
                elif not (report.schematron_checked and pdf_report.schematron_checked):
                    code = 2
                else:
                    code = 0
            window._saved_json = None
            window.close()
            _free(window)
    except Exception as exc:  # noqa: BLE001 – the self-test logs every exception
        import traceback

        log(f"Exception: {exc!r}")
        log(traceback.format_exc())
        code = 3
    if shutdown_app:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            app.shutdown()
    log(f"Result: {'OK' if code == 0 else f'FAILED (code {code})'}")
    Path(str(output) + ".log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return code
