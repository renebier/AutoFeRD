"""PySide6-Oberfläche von AutoFERD."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path


def run(argv: list[str] | None = None) -> int:
    from PySide6.QtWidgets import QApplication

    from .. import APP_NAME
    from .main_window import MainWindow

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()


def selftest(output: str | Path) -> int:
    """Automatischer Funktionstest der kompletten Anwendung (auch der gebauten EXE).

    Öffnet das Hauptfenster unsichtbar, lädt eine Beispielrechnung über die
    Oberfläche, prüft sie (inkl. Schematron), erzeugt die ZUGFeRD-PDF und prüft
    diese erneut. Das Protokoll wird nach ``<output>.log`` geschrieben, weil die
    GUI-EXE unter Windows keine Konsole besitzt.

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
            window = MainWindow(settings=settings)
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
            app.processEvents()
    except Exception as exc:  # noqa: BLE001 – Selbsttest soll jede Ausnahme protokollieren
        import traceback

        log(f"Ausnahme: {exc!r}")
        log(traceback.format_exc())
        code = 3
    log(f"Ergebnis: {'OK' if code == 0 else f'FEHLER (Code {code})'}")
    Path(str(output) + ".log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return code
