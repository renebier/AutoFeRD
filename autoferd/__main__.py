"""Einstiegspunkt: ``python -m autoferd`` startet die GUI, Unterbefehle bedienen die CLI.

Beispiele::

    python -m autoferd                          # GUI
    python -m autoferd build rechnung.json -o rechnung.pdf
    python -m autoferd validate rechnung.pdf    # oder rechnung.json
    python -m autoferd sample 0 -o beispiel.json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in ("build", "validate", "sample", "-h", "--help", "--version"):
        from .gui import run

        return run([sys.argv[0], *argv])

    from . import __version__

    parser = argparse.ArgumentParser(prog="autoferd",
                                     description="ZUGFeRD-Rechnungen erstellen und prüfen")
    parser.add_argument("--version", action="version", version=f"AutoFERD {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_build = sub.add_parser("build", help="Rechnung (JSON) in ZUGFeRD-PDF umwandeln")
    p_build.add_argument("input", type=Path)
    p_build.add_argument("-o", "--output", type=Path)
    p_build.add_argument("--xml", type=Path, help="XML zusätzlich separat speichern")
    p_build.add_argument("--no-schematron", action="store_true")

    p_val = sub.add_parser("validate", help="JSON-Rechnung oder ZUGFeRD-PDF prüfen")
    p_val.add_argument("input", type=Path)

    p_sample = sub.add_parser("sample", help="Beispielrechnung als JSON ausgeben")
    p_sample.add_argument("index", type=int, nargs="?")
    p_sample.add_argument("-o", "--output", type=Path)

    args = parser.parse_args(argv)

    from .builder import InvoiceInvalidError, build_to_file
    from .model import Invoice
    from .samples import SAMPLES
    from .validate import validate_invoice, validate_pdf

    if args.cmd == "sample":
        names = list(SAMPLES)
        if args.index is None:
            for i, name in enumerate(names):
                print(f"{i}: {name}")
            return 0
        inv = SAMPLES[names[args.index]]()
        if args.output:
            inv.save(args.output)
        else:
            print(inv.to_json())
        return 0

    if args.cmd == "build":
        inv = Invoice.load(args.input)
        out = args.output or args.input.with_suffix(".pdf")
        try:
            result = build_to_file(inv, out, schematron=not args.no_schematron)
        except InvoiceInvalidError as exc:
            print(exc, file=sys.stderr)
            return 2
        if args.xml:
            args.xml.write_bytes(result.xml)
        for f in result.report.warnings:
            print(f, file=sys.stderr)
        print(f"ZUGFeRD-PDF erstellt: {out} ({result.xml_filename})")
        return 0

    if args.cmd == "validate":
        if args.input.suffix.lower() == ".pdf":
            report = validate_pdf(args.input)
        else:
            report = validate_invoice(Invoice.load(args.input))
        print(report.as_text())
        return 1 if report.has_errors else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
