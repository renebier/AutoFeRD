"""Einstiegspunkt: ``python -m autoferd`` startet die GUI, Unterbefehle bedienen die CLI.

Beispiele::

    python -m autoferd                          # GUI
    python -m autoferd build rechnung.json -o rechnung.pdf
    python -m autoferd validate rechnung.pdf    # oder rechnung.json
    python -m autoferd sample 0 -o beispiel.json
    python -m autoferd --selftest test.pdf      # Funktionstest inkl. GUI
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

CLI_COMMANDS = ("build", "validate", "sample", "-h", "--help", "--version")


def main(argv: list[str] | None = None, *, gui: bool = True) -> int:
    """Startet GUI oder CLI. Mit ``gui=False`` (Konsolen-EXE) immer CLI."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if gui and argv[:1] == ["--selftest"]:
        from .gui import selftest

        return selftest(argv[1] if len(argv) > 1 else "autoferd-selftest.pdf", shutdown_app=True)
    if gui and (not argv or argv[0] not in CLI_COMMANDS):
        from .gui import run

        return run([sys.argv[0], *argv])
    return cli(argv)


def build_parser() -> argparse.ArgumentParser:
    from . import __version__

    parser = argparse.ArgumentParser(prog="autoferd",
                                     description="ZUGFeRD-Rechnungen erstellen und prüfen")
    parser.add_argument("--version", action="version", version=f"AutoFERD {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    p_build = sub.add_parser("build", help="Rechnung (JSON) in ZUGFeRD-PDF umwandeln")
    p_build.add_argument("input", type=Path)
    p_build.add_argument("-o", "--output", type=Path)
    p_build.add_argument("--xml", type=Path, help="XML zusätzlich separat speichern")
    p_build.add_argument("--no-schematron", action="store_true")
    p_build.add_argument("--logo", type=Path, help="Logo-Datei (PNG, JPEG, …) für den Briefkopf")
    p_build.add_argument("--logo-position", choices=["left", "right"],
                         help="Position des Logos (Standard: aus JSON bzw. rechts)")
    p_build.add_argument("--logo-breite", type=int, metavar="MM",
                         help="Breite des Logos in mm (15–80)")

    p_val = sub.add_parser("validate", help="JSON-Rechnung oder ZUGFeRD-PDF prüfen")
    p_val.add_argument("input", type=Path)

    p_sample = sub.add_parser("sample", help="Beispielrechnung als JSON ausgeben")
    p_sample.add_argument("index", type=int, nargs="?")
    p_sample.add_argument("-o", "--output", type=Path)
    return parser


def cli(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd is None:
        parser.print_help()
        return 0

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
        if not 0 <= args.index < len(names):
            print(f"Unbekanntes Beispiel {args.index} (0–{len(names) - 1}).", file=sys.stderr)
            return 2
        inv = SAMPLES[names[args.index]]()
        if args.output:
            inv.save(args.output)
            print(f"Beispiel gespeichert: {args.output}")
        else:
            print(inv.to_json())
        return 0

    if not args.input.is_file():
        print(f"Datei nicht gefunden: {args.input}", file=sys.stderr)
        return 2
    try:
        inv = Invoice.load(args.input) if args.input.suffix.lower() != ".pdf" else None
    except (OSError, ValueError, TypeError) as exc:
        print(f"Datei konnte nicht gelesen werden: {exc}", file=sys.stderr)
        return 2

    if args.cmd == "build":
        if inv is None:
            print("build erwartet eine JSON-Rechnung.", file=sys.stderr)
            return 2
        out = args.output or args.input.with_suffix(".pdf")
        if args.logo:
            from .logo import LogoError, logo_from_file

            try:
                new_logo = logo_from_file(args.logo)
            except LogoError as exc:
                print(f"Logo: {exc}", file=sys.stderr)
                return 2
            new_logo.position, new_logo.width_mm = inv.logo.position, inv.logo.width_mm
            inv.logo = new_logo
        if args.logo_position:
            inv.logo.position = args.logo_position
        if args.logo_breite:
            from decimal import Decimal

            from .logo import clamp_width

            inv.logo.width_mm = clamp_width(Decimal(args.logo_breite))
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

    # validate
    report = validate_pdf(args.input) if inv is None else validate_invoice(inv)
    print(report.as_text())
    return 1 if report.has_errors else 0


def console() -> int:
    """Einstieg der Konsolen-EXE (ohne GUI-Abhängigkeiten)."""
    return main(gui=False)


if __name__ == "__main__":
    sys.exit(main())
