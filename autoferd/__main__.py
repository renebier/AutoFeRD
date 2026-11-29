"""Entry point: ``python -m autoferd`` starts the GUI, sub-commands run the CLI.

Examples::

    python -m autoferd                          # GUI
    python -m autoferd build invoice.json -o invoice.pdf
    python -m autoferd validate invoice.pdf     # or invoice.json
    python -m autoferd sample 0 -o sample.json
    python -m autoferd template list
    python -m autoferd --selftest test.pdf      # functional test incl. GUI

The UI language of the CLI follows ``--lang``, ``AUTOFERD_LANG`` or the system locale.
German command names of the AutoFERD pre-release (``vorlage liste`` …) are still accepted.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .i18n import SUPPORTED_LANGUAGES, set_language, tr

TEMPLATE_COMMANDS = ("template", "vorlage")
CLI_COMMANDS = ("build", "validate", "sample", *TEMPLATE_COMMANDS, "-h", "--help", "--version",
                "--lang")

# canonical template sub-command → German alias of the AutoFERD pre-release
TEMPLATE_ALIASES = {"list": "liste", "show": "zeigen", "save": "speichern", "apply": "anwenden",
                    "default": "standard", "delete": "loeschen", "export": None,
                    "import": None}


def main(argv: list[str] | None = None, *, gui: bool = True) -> int:
    """Start the GUI or the CLI. With ``gui=False`` (console EXE) always the CLI."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if gui and argv[:1] == ["--selftest"]:
        from .gui import selftest

        return selftest(argv[1] if len(argv) > 1 else "autoferd-selftest.pdf", shutdown_app=True)
    # "--lang=de build …" is a CLI call as well as "--lang de build …"
    if gui and (not argv or argv[0].split("=", 1)[0] not in CLI_COMMANDS):
        from .gui import run

        return run([sys.argv[0], *argv])
    return cli(argv)


def _hidden(parser: argparse.ArgumentParser, *flags: str, **kwargs) -> None:
    """Legacy (German) option kept for backward compatibility, not shown in the help."""
    parser.add_argument(*flags, help=argparse.SUPPRESS, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    from . import __version__

    parser = argparse.ArgumentParser(prog="autoferd",
                                     description=tr("Create and validate ZUGFeRD invoices"))
    parser.add_argument("--version", action="version", version=f"AutoFERD {__version__}")
    parser.add_argument("--lang", choices=list(SUPPORTED_LANGUAGES),
                        help=tr("language of the messages (default: system language)"))
    sub = parser.add_subparsers(dest="cmd")

    p_build = sub.add_parser("build", help=tr("convert an invoice (JSON) into a ZUGFeRD PDF"))
    p_build.add_argument("input", type=Path)
    p_build.add_argument("-o", "--output", type=Path)
    p_build.add_argument("--xml", type=Path, help=tr("also save the XML separately"))
    p_build.add_argument("--no-schematron", action="store_true",
                         help=tr("skip the Schematron validation"))
    p_build.add_argument("--logo", type=Path,
                         help=tr("logo file (PNG, JPEG, …) for the letterhead"))
    p_build.add_argument("--logo-position", choices=["left", "right"],
                         help=tr("position of the logo (default: from the JSON or right)"))
    p_build.add_argument("--logo-width", type=int, metavar="MM",
                         help=tr("width of the logo in mm (15–80)"))
    _hidden(p_build, "--logo-breite", dest="logo_width", type=int)
    p_build.add_argument("--template", metavar="NAME",
                         help=tr("apply the parts of this template before building"))
    _hidden(p_build, "--vorlage", dest="template")
    p_build.add_argument("--language", choices=list(SUPPORTED_LANGUAGES),
                         help=tr("invoice language of the PDF (default: from the JSON)"))

    p_val = sub.add_parser("validate", help=tr("validate a JSON invoice or a ZUGFeRD PDF"))
    p_val.add_argument("input", type=Path)

    p_sample = sub.add_parser("sample", help=tr("print a sample invoice as JSON"))
    p_sample.add_argument("index", type=int, nargs="?")
    p_sample.add_argument("-o", "--output", type=Path)

    _add_template_parser(sub)
    return parser


def _add_template_parser(sub) -> None:
    from .templates import DEFAULT_PARTS, ENV_DIR, PARTS

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dir", type=Path,
                        help=tr("template directory (default: user directory or {env})",
                                env=ENV_DIR))
    _hidden(common, "--ordner", dest="dir", type=Path)
    p = sub.add_parser("template", aliases=["vorlage"], help=tr("manage invoice templates"),
                       parents=[common])
    t = p.add_subparsers(dest="tcmd", required=True)

    def command(name: str, help_text: str) -> argparse.ArgumentParser:
        alias = TEMPLATE_ALIASES.get(name)
        parser = t.add_parser(name, aliases=[alias] if alias else [], help=help_text,
                              parents=[common])
        parser.set_defaults(action=name)
        return parser

    command("list", tr("list all templates"))
    p_show = command("show", tr("show the content of a template"))
    p_show.add_argument("name")
    p_save = command("save", tr("create a template from an invoice (JSON)"))
    p_save.add_argument("invoice", type=Path)
    p_save.add_argument("name")
    p_save.add_argument("--parts", default=",".join(DEFAULT_PARTS),
                        help=tr("parts, comma-separated: {parts} (default: {default})",
                                parts=",".join(PARTS), default=",".join(DEFAULT_PARTS)))
    _hidden(p_save, "--teile", dest="parts")
    p_save.add_argument("--description", default="")
    _hidden(p_save, "--beschreibung", dest="description")
    p_save.add_argument("--default", action="store_true",
                        help=tr("use as default template for new invoices"))
    _hidden(p_save, "--standard", dest="default", action="store_true")
    p_save.add_argument("--replace", action="store_true",
                        help=tr("replace an existing template"))
    _hidden(p_save, "--ersetzen", dest="replace", action="store_true")
    p_apply = command("apply", tr("create a new invoice (JSON) from a template"))
    p_apply.add_argument("name")
    p_apply.add_argument("-o", "--output", type=Path, required=True)
    p_apply.add_argument("--invoice", type=Path,
                         help=tr("existing invoice as basis (otherwise a new invoice)"))
    _hidden(p_apply, "--rechnung", dest="invoice", type=Path)
    p_apply.add_argument("--number", help=tr("invoice number of the new invoice"))
    _hidden(p_apply, "--nummer", dest="number")
    p_default = command("default", tr("show or set the default template"))
    p_default.add_argument("name", nargs="?")
    p_default.add_argument("--off", action="store_true", help=tr("no default template"))
    _hidden(p_default, "--aus", dest="off", action="store_true")
    p_del = command("delete", tr("delete a template"))
    p_del.add_argument("name")
    p_exp = command("export", tr("export a template to a file"))
    p_exp.add_argument("name")
    p_exp.add_argument("-o", "--output", type=Path, required=True)
    p_imp = command("import", tr("import a template file"))
    p_imp.add_argument("file", type=Path)
    p_imp.add_argument("--replace", action="store_true",
                       help=tr("replace an existing template"))
    _hidden(p_imp, "--ersetzen", dest="replace", action="store_true")


def template_cli(args) -> int:
    from .model import Invoice
    from .templates import (
        PARTS,
        TemplateError,
        TemplateStore,
        apply_template,
        create_template,
        normalize_part,
    )

    store = TemplateStore(args.dir)
    action = args.action
    try:
        if action == "list":
            templates = store.list()
            if not templates:
                print(tr("No templates in {dir}", dir=store.directory))
            default = store.default_name()
            for tpl in templates:
                star = "★ " if tpl.name == default else "  "
                print(f"{star}{tpl.name}  –  {tpl.summary()}")
            return 0
        if action == "show":
            tpl = store.load(args.name)
            rows = [(tr("Name"), tpl.name), (tr("Description"), tpl.description or "–"),
                    (tr("Parts"), tpl.summary())]
            if tpl.due_days is not None:
                rows.append((tr("Payment period"), tr("{n} days", n=tpl.due_days)))
            rows += [(tr("Modified"), tpl.modified),
                     (tr("Default"), tr("yes") if store.default_name() == tpl.name else tr("no"))]
            width = max(len(label) for label, _ in rows) + 2
            for label, value in rows:
                print(f"{label + ':':<{width}}{value}")
            return 0
        if action == "save":
            inv = Invoice.load(args.invoice)
            parts = [normalize_part(x.strip()) for x in args.parts.split(",") if x.strip()]
            unknown = [x for x in parts if x not in PARTS]
            if unknown:
                print(tr("Unknown parts: {parts} (allowed: {allowed})",
                         parts=", ".join(unknown), allowed=", ".join(PARTS)), file=sys.stderr)
                return 2
            tpl = create_template(inv, args.name, parts, args.description)
            path = store.save(tpl, overwrite=args.replace)
            if args.default:
                store.set_default(tpl.name)
            print(tr("Template saved: {name} ({path})", name=tpl.name, path=path))
            return 0
        if action == "apply":
            tpl = store.load(args.name)
            base = Invoice.load(args.invoice) if args.invoice else None
            inv = apply_template(tpl, base)
            if args.number:
                inv.number = args.number
            inv.save(args.output)
            print(tr("Invoice from template “{name}” saved: {path}",
                     name=tpl.name, path=args.output))
            return 0
        if action == "default":
            if args.off:
                store.set_default(None)
                print(tr("No default template is set any more."))
            elif args.name:
                store.set_default(args.name)
                print(tr("Default template: {name}", name=store.default_name()))
            else:
                print(store.default_name() or tr("No default template is set."))
            return 0
        if action == "delete":
            store.delete(args.name)
            print(tr("Template deleted: {name}", name=args.name))
            return 0
        if action == "export":
            print(tr("Template exported: {path}", path=store.export(args.name, args.output)))
            return 0
        if action == "import":
            tpl = store.import_file(args.file, overwrite=args.replace)
            print(tr("Template imported: {name}", name=tpl.name))
            return 0
    except (TemplateError, OSError, ValueError, TypeError) as exc:
        print(tr("Template: {error}", error=exc), file=sys.stderr)
        return 2
    return 2


def _language_from_argv(argv: list[str]) -> str | None:
    for i, arg in enumerate(argv):
        if arg == "--lang" and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith("--lang="):
            return arg.split("=", 1)[1]
    return None


def cli(argv: list[str]) -> int:
    # the language must be known before the parser (and its help texts) is built
    lang = _language_from_argv(argv)
    if lang:
        set_language(lang)
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd is None:
        parser.print_help()
        return 0

    if args.cmd in TEMPLATE_COMMANDS:
        return template_cli(args)

    from .builder import InvoiceInvalidError, build_to_file
    from .model import Invoice
    from .samples import SAMPLES
    from .validate import validate_invoice, validate_pdf

    if args.cmd == "sample":
        names = list(SAMPLES)
        if args.index is None:
            for i, name in enumerate(names):
                print(f"{i}: {tr(name)}")
            return 0
        if not 0 <= args.index < len(names):
            print(tr("Unknown sample {index} (0–{last}).", index=args.index,
                     last=len(names) - 1), file=sys.stderr)
            return 2
        inv = SAMPLES[names[args.index]]()
        if args.output:
            inv.save(args.output)
            print(tr("Sample saved: {path}", path=args.output))
        else:
            print(inv.to_json())
        return 0

    if not args.input.is_file():
        print(tr("File not found: {path}", path=args.input), file=sys.stderr)
        return 2
    try:
        inv = Invoice.load(args.input) if args.input.suffix.lower() != ".pdf" else None
    except (OSError, ValueError, TypeError) as exc:
        print(tr("The file could not be read: {error}", error=exc), file=sys.stderr)
        return 2

    if args.cmd == "build":
        if inv is None:
            print(tr("build expects a JSON invoice."), file=sys.stderr)
            return 2
        out = args.output or args.input.with_suffix(".pdf")
        if args.template:
            from .templates import TemplateError, TemplateStore, apply_template

            try:
                inv = apply_template(TemplateStore().load(args.template), inv)
            except TemplateError as exc:
                print(tr("Template: {error}", error=exc), file=sys.stderr)
                return 2
        if args.logo:
            from .logo import LogoError, logo_from_file

            try:
                new_logo = logo_from_file(args.logo)
            except LogoError as exc:
                print(tr("Logo: {error}", error=exc), file=sys.stderr)
                return 2
            new_logo.position, new_logo.width_mm = inv.logo.position, inv.logo.width_mm
            inv.logo = new_logo
        if args.logo_position:
            inv.logo.position = args.logo_position
        if args.logo_width:
            from decimal import Decimal

            from .logo import clamp_width

            inv.logo.width_mm = clamp_width(Decimal(args.logo_width))
        if args.language:
            inv.language = args.language
        try:
            result = build_to_file(inv, out, schematron=not args.no_schematron)
        except InvoiceInvalidError as exc:
            print(exc, file=sys.stderr)
            return 2
        if args.xml:
            args.xml.write_bytes(result.xml)
        for f in result.report.warnings:
            print(f, file=sys.stderr)
        print(tr("ZUGFeRD PDF created: {path} ({xml})", path=out, xml=result.xml_filename))
        return 0

    # validate
    report = validate_pdf(args.input) if inv is None else validate_invoice(inv)
    print(report.as_text())
    return 1 if report.has_errors else 0


def console() -> int:
    """Entry point of the console EXE (without GUI dependencies)."""
    return main(gui=False)


if __name__ == "__main__":
    sys.exit(main())
