"""PySide6-Oberfläche von AutoFERD."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path


def run(argv: list[str] | None = None) -> int:
    from PySide6.QtWidgets import QApplication

    from .. import APP_NAME
    from .main_window import MainWindow
    from .style import apply_style

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    apply_style(app)
    window = MainWindow()
    window.show()
    return app.exec()


def _free(widget) -> None:
    """Qt-Objekt sofort freigeben (nicht erst beim Interpreter-Ende)."""
    import shiboken6
    from PySide6.QtWidgets import QApplication

    if shiboken6.isValid(widget):
        shiboken6.delete(widget)
    QApplication.processEvents()


def selftest(output: str | Path, *, shutdown_app: bool = False) -> int:
    """Automatischer Funktionstest der kompletten Anwendung (auch der gebauten EXE).

    Öffnet das Hauptfenster unsichtbar, lädt eine Beispielrechnung über die
    Oberfläche, prüft sie (inkl. Schematron), erzeugt die ZUGFeRD-PDF und prüft
    diese erneut. Das Protokoll wird nach ``<output>.log`` geschrieben, weil die
    GUI-EXE unter Windows keine Konsole besitzt.

    Mit ``shutdown_app`` wird die QApplication am Ende kontrolliert beendet (für den
    Aufruf als eigener Prozess, damit das Programm sauber mit dem Ergebniscode endet).

    Rückgabe: 0 = OK, 1 = Prüffehler, 2 = Schematron nicht verfügbar, 3 = Ausnahme.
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
                                template_store=TemplateStore(Path(tmp) / "vorlagen"))
            window._saved_json = None
            window.populate(sample_de())
            invoice = window.collect()
            log(f"AutoFERD {__version__} Selbsttest – Rechnung {invoice.number}")
            report = validate_invoice(invoice)
            log(f"Prüfung Formular: {len(report.errors)} Fehler, "
                f"Schematron={'ja' if report.schematron_checked else 'nein'}")
            if report.has_errors:
                log(report.as_text())
                code = 1
            else:
                build_to_file(invoice, output)
                pdf_report = validate_pdf(output)
                log(f"PDF erzeugt: {output} ({output.stat().st_size} Bytes)")
                log(f"Prüfung PDF: {len(pdf_report.errors)} Fehler")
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
    except Exception as exc:  # noqa: BLE001 – Selbsttest soll jede Ausnahme protokollieren
        import traceback

        log(f"Ausnahme: {exc!r}")
        log(traceback.format_exc())
        code = 3
    if shutdown_app:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            app.shutdown()
    log(f"Ergebnis: {'OK' if code == 0 else f'FEHLER (Code {code})'}")
    Path(str(output) + ".log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return code
