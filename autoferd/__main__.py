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

CLI_COMMANDS = ("build", "validate", "sample", "vorlage", "-h", "--help", "--version")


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
    p_build.add_argument("--vorlage", metavar="NAME",
                         help="Bausteine dieser Vorlage vor dem Erzeugen übernehmen")

    p_val = sub.add_parser("validate", help="JSON-Rechnung oder ZUGFeRD-PDF prüfen")
    p_val.add_argument("input", type=Path)

    p_sample = sub.add_parser("sample", help="Beispielrechnung als JSON ausgeben")
    p_sample.add_argument("index", type=int, nargs="?")
    p_sample.add_argument("-o", "--output", type=Path)

    _add_template_parser(sub)
    return parser


def _add_template_parser(sub) -> None:
    from .templates import PARTS

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--ordner", type=Path,
                        help="Vorlagenordner (Standard: Benutzerordner bzw. AUTOFERD_VORLAGEN)")
    p = sub.add_parser("vorlage", help="Rechnungsvorlagen verwalten", parents=[common])
    t = p.add_subparsers(dest="tcmd", required=True)
    t.add_parser("liste", help="alle Vorlagen anzeigen", parents=[common])
    p_show = t.add_parser("zeigen", help="Inhalt einer Vorlage anzeigen", parents=[common])
    p_show.add_argument("name")
    p_save = t.add_parser("speichern", help="Vorlage aus einer Rechnung (JSON) erstellen",
                          parents=[common])
    p_save.add_argument("rechnung", type=Path)
    p_save.add_argument("name")
    p_save.add_argument("--teile", default="absender,zahlung,gestaltung",
                        help=f"Bausteine, kommagetrennt: {','.join(PARTS)} "
                             "(Standard: absender,zahlung,gestaltung)")
    p_save.add_argument("--beschreibung", default="")
    p_save.add_argument("--standard", action="store_true",
                        help="als Standardvorlage für neue Rechnungen festlegen")
    p_save.add_argument("--ersetzen", action="store_true", help="vorhandene Vorlage ersetzen")
    p_apply = t.add_parser("anwenden", help="neue Rechnung (JSON) aus einer Vorlage erzeugen",
                           parents=[common])
    p_apply.add_argument("name")
    p_apply.add_argument("-o", "--output", type=Path, required=True)
    p_apply.add_argument("--rechnung", type=Path,
                         help="bestehende Rechnung als Grundlage (sonst neue Rechnung)")
    p_apply.add_argument("--nummer", help="Rechnungsnummer der neuen Rechnung")
    p_default = t.add_parser("standard", help="Standardvorlage anzeigen oder festlegen",
                             parents=[common])
    p_default.add_argument("name", nargs="?")
    p_default.add_argument("--aus", action="store_true", help="keine Standardvorlage")
    p_del = t.add_parser("loeschen", help="Vorlage löschen", parents=[common])
    p_del.add_argument("name")
    p_exp = t.add_parser("export", help="Vorlage als Datei exportieren", parents=[common])
    p_exp.add_argument("name")
    p_exp.add_argument("-o", "--output", type=Path, required=True)
    p_imp = t.add_parser("import", help="Vorlagendatei importieren", parents=[common])
    p_imp.add_argument("datei", type=Path)
    p_imp.add_argument("--ersetzen", action="store_true")


def template_cli(args) -> int:
    from .model import Invoice
    from .templates import (
        PARTS,
        TemplateError,
        TemplateStore,
        apply_template,
        create_template,
    )

    store = TemplateStore(args.ordner)
    try:
        if args.tcmd == "liste":
            templates = store.list()
            if not templates:
                print(f"Keine Vorlagen in {store.directory}")
            default = store.default_name()
            for tpl in templates:
                star = "★ " if tpl.name == default else "  "
                print(f"{star}{tpl.name}  –  {tpl.summary()}")
            return 0
        if args.tcmd == "zeigen":
            tpl = store.load(args.name)
            print(f"Name:         {tpl.name}")
            print(f"Beschreibung: {tpl.description or '–'}")
            print(f"Bausteine:    {tpl.summary()}")
            if tpl.due_days is not None:
                print(f"Zahlungsziel: {tpl.due_days} Tage")
            print(f"Geändert:     {tpl.modified}")
            print(f"Standard:     {'ja' if store.default_name() == tpl.name else 'nein'}")
            return 0
        if args.tcmd == "speichern":
            inv = Invoice.load(args.rechnung)
            parts = [x.strip() for x in args.teile.split(",") if x.strip()]
            unknown = [x for x in parts if x not in PARTS]
            if unknown:
                print(f"Unbekannte Bausteine: {', '.join(unknown)} "
                      f"(erlaubt: {', '.join(PARTS)})", file=sys.stderr)
                return 2
            tpl = create_template(inv, args.name, parts, args.beschreibung)
            path = store.save(tpl, overwrite=args.ersetzen)
            if args.standard:
                store.set_default(tpl.name)
            print(f"Vorlage gespeichert: {tpl.name} ({path})")
            return 0
        if args.tcmd == "anwenden":
            tpl = store.load(args.name)
            base = Invoice.load(args.rechnung) if args.rechnung else None
            inv = apply_template(tpl, base)
            if args.nummer:
                inv.number = args.nummer
            inv.save(args.output)
            print(f"Rechnung aus Vorlage „{tpl.name}“ gespeichert: {args.output}")
            return 0
        if args.tcmd == "standard":
            if args.aus:
                store.set_default(None)
                print("Keine Standardvorlage mehr festgelegt.")
            elif args.name:
                store.set_default(args.name)
                print(f"Standardvorlage: {store.default_name()}")
            else:
                print(store.default_name() or "Keine Standardvorlage festgelegt.")
            return 0
        if args.tcmd == "loeschen":
            store.delete(args.name)
            print(f"Vorlage gelöscht: {args.name}")
            return 0
        if args.tcmd == "export":
            print(f"Vorlage exportiert: {store.export(args.name, args.output)}")
            return 0
        if args.tcmd == "import":
            tpl = store.import_file(args.datei, overwrite=args.ersetzen)
            print(f"Vorlage importiert: {tpl.name}")
            return 0
    except (TemplateError, OSError, ValueError, TypeError) as exc:
        print(f"Vorlage: {exc}", file=sys.stderr)
        return 2
    return 2


def cli(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd is None:
        parser.print_help()
        return 0

    if args.cmd == "vorlage":
        return template_cli(args)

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
        if args.vorlage:
            from .templates import TemplateError, TemplateStore, apply_template

            try:
                inv = apply_template(TemplateStore().load(args.vorlage), inv)
            except TemplateError as exc:
                print(f"Vorlage: {exc}", file=sys.stderr)
                return 2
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
