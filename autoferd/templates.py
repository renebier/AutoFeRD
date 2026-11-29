"""Invoice templates: reusable parts of an invoice stored as named templates.

A template contains only the selected **parts** of an invoice (e.g. seller with logo,
regular customer, recurring lines, payment terms, design). Applying a template copies
exactly these fields into a new or existing invoice; invoice number and dates are left
untouched. The payment period is stored as a number of days and added to the current
invoice date.

Templates are stored as individual JSON files (``*.template.json``) in the user's
configuration directory and can be exported/imported, e.g. to share them in a team.
Templates of the AutoFERD pre-release (German part names, ``*.vorlage.json``) are still read.
"""

from __future__ import annotations

import json
import os
import re
import sys
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .i18n import get_language, tr
from .model import Invoice

FORMAT = "autoferd-template"
LEGACY_FORMATS = ("autoferd-vorlage",)
VERSION = 1
SUFFIX = ".template.json"
LEGACY_SUFFIXES = (".vorlage.json",)
DEFAULT_FILE = "default.txt"
LEGACY_DEFAULT_FILES = ("standard.txt",)
DIR_NAME = "templates"
LEGACY_DIR_NAMES = ("Vorlagen",)
ENV_DIR = "AUTOFERD_TEMPLATES"
LEGACY_ENV_DIRS = ("AUTOFERD_VORLAGEN",)
MAX_NAME = 80

# part → (description, invoice fields)
PARTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "seller": ("Seller, bank account and logo",
               ("seller", "bank", "logo", "creditor_id", "default_vat_rate")),
    "buyer": ("Buyer, references and delivery address",
              ("buyer", "buyer_reference", "order_reference", "contract_reference", "ship_to",
               "mandate_reference", "debtor_iban")),
    "items": ("Lines, allowances/charges and exemption reasons",
              ("items", "allowances_charges", "exemption_reasons")),
    "payment": ("Payment terms, payment means, discount and payment period",
                ("payment_terms", "payment_means", "cash_discount_percent",
                 "cash_discount_days")),
    "design": ("Design (colour, introduction, closing text, footer)", ("design",)),
    "settings": ("ZUGFeRD profile, invoice type, language and note",
                 ("profile", "type_code", "language", "note")),
}
DEFAULT_PARTS = ("seller", "payment", "design")
# German part names of the AutoFERD pre-release
LEGACY_PARTS = {"absender": "seller", "empfaenger": "buyer", "positionen": "items",
                "zahlung": "payment", "gestaltung": "design", "einstellungen": "settings"}


def normalize_part(part: str) -> str:
    """Map a (possibly German legacy) part name to the current name."""
    return LEGACY_PARTS.get(part, part)


def part_label(part: str) -> str:
    """Translated description of a part."""
    return tr(PARTS[part][0]) if part in PARTS else part


class TemplateError(ValueError):
    """Template invalid, not found or cannot be saved."""


class TemplateExistsError(TemplateError):
    """A template with this name already exists."""


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def check_name(name: str) -> str:
    name = " ".join((name or "").split())
    if not name:
        raise TemplateError(tr("Please enter a name for the template."))
    if len(name) > MAX_NAME:
        raise TemplateError(tr("The name is too long (at most {max} characters).", max=MAX_NAME))
    return name


def slugify(name: str) -> str:
    """File name for a template name (without suffix)."""
    text = check_name(name).lower()
    for src, dst in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(src, dst)
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "template"


@dataclass
class InvoiceTemplate:
    name: str
    parts: list[str]
    data: dict[str, Any] = field(default_factory=dict)
    description: str = ""
    due_days: int | None = None
    created: str = ""
    modified: str = ""

    def summary(self) -> str:
        return ", ".join(part_label(p) for p in self.parts if p in PARTS)

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": FORMAT, "version": VERSION, "name": self.name,
            "description": self.description, "parts": list(self.parts),
            "due_days": self.due_days, "created": self.created, "modified": self.modified,
            "data": self.data,
        }

    @classmethod
    def from_dict(cls, raw: Any) -> InvoiceTemplate:
        if not isinstance(raw, dict) or raw.get("format") not in (FORMAT, *LEGACY_FORMATS):
            raise TemplateError(tr("The file is not an AutoFERD template."))
        try:
            version = int(raw.get("version", 0))
        except (TypeError, ValueError) as exc:
            raise TemplateError(tr("The file is not an AutoFERD template.")) from exc
        if version > VERSION:
            raise TemplateError(tr("The template was created by a newer AutoFERD version."))
        raw_parts = raw.get("parts") if isinstance(raw.get("parts"), list) else []
        parts = [p for p in PARTS if p in {normalize_part(str(x)) for x in raw_parts}]
        if not parts:
            raise TemplateError(tr("The template contains no known parts."))
        data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
        allowed = {key for p in parts for key in PARTS[p][1]}
        data = {k: v for k, v in data.items() if k in allowed}
        due = raw.get("due_days")
        try:
            due_days = int(due) if due is not None else None
        except (TypeError, ValueError) as exc:
            raise TemplateError(tr("The template contains invalid data: {error}",
                                   error=exc)) from exc
        template = cls(name=check_name(str(raw.get("name") or "")), parts=parts, data=data,
                       description=str(raw.get("description") or ""),
                       due_days=due_days,
                       created=str(raw.get("created") or ""),
                       modified=str(raw.get("modified") or ""))
        template.preview()  # checks that the data fits an invoice
        return template

    def preview(self) -> Invoice:
        """The template applied to an empty invoice (also validates the data)."""
        try:
            return apply_template(self, Invoice(issue_date=date(2000, 1, 1)))
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            raise TemplateError(tr("The template “{name}” contains invalid data: "
                                   "{error}", name=self.name, error=exc)) from exc


def blank_invoice(today: date | None = None, language: str | None = None) -> Invoice:
    """New, empty invoice with sensible defaults (invoice language = UI language)."""
    today = today or date.today()
    lang = language or get_language()
    return Invoice(language=lang, issue_date=today, delivery_date=today,
                   due_date=today + timedelta(days=14),
                   payment_terms=tr("Payable within 14 days without deduction.", lang))


def create_template(invoice: Invoice, name: str, parts: list[str] | tuple[str, ...],
                    description: str = "") -> InvoiceTemplate:
    """Create a template from the selected parts of an invoice."""
    name = check_name(name)
    parts = [normalize_part(p) for p in parts]
    unknown = [p for p in parts if p not in PARTS]
    if unknown:
        raise TemplateError(tr("Unknown parts: {parts}", parts=", ".join(unknown)))
    if not parts:
        raise TemplateError(tr("Please select at least one part for the template."))
    ordered = [p for p in PARTS if p in parts]
    full = invoice.to_dict()
    data = {key: deepcopy(full[key]) for p in ordered for key in PARTS[p][1]}
    due_days = None
    if "payment" in ordered and invoice.due_date and invoice.issue_date:
        due_days = max((invoice.due_date - invoice.issue_date).days, 0)
    stamp = _now()
    return InvoiceTemplate(name=name, parts=ordered, data=data, description=description.strip(),
                           due_days=due_days, created=stamp, modified=stamp)


def apply_template(template: InvoiceTemplate, invoice: Invoice | None = None, *,
                   today: date | None = None) -> Invoice:
    """Copy the template's parts into an invoice (default: a new invoice)."""
    base = invoice if invoice is not None else blank_invoice(today)
    merged = base.to_dict()
    merged.update(deepcopy(template.data))
    result = Invoice.from_dict(merged)
    if template.due_days is not None and result.issue_date:
        result.due_date = result.issue_date + timedelta(days=template.due_days)
    return result


# ====================================================================== storage

def _config_base() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "AutoFERD"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "AutoFERD"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autoferd"


def default_template_dir() -> Path:
    """User directory for templates (override with ``AUTOFERD_TEMPLATES``).

    If only the directory of the AutoFERD pre-release (``Vorlagen``) exists, it keeps being used.
    """
    for var in (ENV_DIR, *LEGACY_ENV_DIRS):
        if os.environ.get(var):
            return Path(os.environ[var])
    base = _config_base()
    current = base / DIR_NAME
    if not current.exists():
        for legacy in LEGACY_DIR_NAMES:
            if (base / legacy).is_dir():
                return base / legacy
    return current


class TemplateStore:
    """Templates as individual JSON files in a directory."""

    def __init__(self, directory: str | Path | None = None):
        self.directory = Path(directory) if directory else default_template_dir()

    # ------------------------------------------------------------ reading
    def _path(self, name: str) -> Path:
        return self.directory / f"{slugify(name)}{SUFFIX}"

    def _legacy_paths(self, name: str) -> list[Path]:
        return [self.directory / f"{slugify(name)}{suffix}" for suffix in LEGACY_SUFFIXES]

    def _existing_path(self, name: str) -> Path | None:
        """Path of the stored file of a template (current or legacy suffix)."""
        for path in (self._path(name), *self._legacy_paths(name)):
            if path.is_file():
                return path
        return None

    def _read(self, path: Path) -> InvoiceTemplate:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise TemplateError(tr("The template “{name}” cannot be read: {error}",
                                   name=path.name, error=exc)) from exc
        return InvoiceTemplate.from_dict(raw)

    def _files(self) -> list[Path]:
        files: dict[str, Path] = {}
        for suffix in (*LEGACY_SUFFIXES, SUFFIX):   # current files win over legacy ones
            for path in sorted(self.directory.glob(f"*{suffix}")):
                files[path.name[:-len(suffix)]] = path
        return list(files.values())

    def list(self) -> list[InvoiceTemplate]:
        """All readable templates sorted by name (broken files are skipped)."""
        if not self.directory.is_dir():
            return []
        out = []
        for path in self._files():
            try:
                out.append(self._read(path))
            except TemplateError:
                continue
        return sorted(out, key=lambda t: t.name.casefold())

    def names(self) -> list[str]:
        return [t.name for t in self.list()]

    def exists(self, name: str) -> bool:
        try:
            return self._existing_path(name) is not None
        except TemplateError:
            return False

    def load(self, name: str) -> InvoiceTemplate:
        path = self._existing_path(name)
        if path is None:
            raise TemplateError(tr("Template “{name}” not found.", name=name))
        return self._read(path)

    # ------------------------------------------------------------ writing
    def save(self, template: InvoiceTemplate, *, overwrite: bool = False) -> Path:
        existing = self._existing_path(template.name)
        if existing is not None:
            if not overwrite:
                raise TemplateExistsError(tr("A template “{name}” already exists.",
                                             name=template.name))
            try:
                template.created = self._read(existing).created or template.created
            except TemplateError:
                pass
        template.modified = _now()
        template.created = template.created or template.modified
        path = self._path(template.name)
        self.directory.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(template.to_dict(), ensure_ascii=False, indent=2),
                       encoding="utf-8")
        tmp.replace(path)
        for legacy in self._legacy_paths(template.name):   # migrated to the new suffix
            legacy.unlink(missing_ok=True)
        return path

    def _unlink(self, name: str) -> None:
        for path in (self._path(name), *self._legacy_paths(name)):
            path.unlink(missing_ok=True)

    def delete(self, name: str) -> None:
        template = self.load(name)
        was_default = self.default_name() == template.name
        self._unlink(name)
        if was_default:
            self.set_default(None)

    def rename(self, old: str, new: str) -> InvoiceTemplate:
        template = self.load(old)
        new = check_name(new)
        if self._path(new) != self._path(old) and self.exists(new):
            raise TemplateExistsError(tr("A template “{name}” already exists.",
                                         name=new))
        was_default = self.default_name() == template.name
        self._unlink(old)
        template.name = new
        self.save(template, overwrite=True)
        if was_default:
            self.set_default(new)
        return template

    def export(self, name: str, target: str | Path) -> Path:
        target = Path(target)
        target.write_text(json.dumps(self.load(name).to_dict(), ensure_ascii=False, indent=2),
                          encoding="utf-8")
        return target

    def import_file(self, source: str | Path, *, overwrite: bool = False) -> InvoiceTemplate:
        template = self._read(Path(source))
        self.save(template, overwrite=overwrite)
        return template

    # ------------------------------------------------------------ default template
    def _marker(self) -> Path:
        return self.directory / DEFAULT_FILE

    def default_name(self) -> str | None:
        """Name of the template used for new invoices (if any)."""
        for marker in (self._marker(), *(self.directory / f for f in LEGACY_DEFAULT_FILES)):
            try:
                name = marker.read_text(encoding="utf-8").strip()
            except OSError:
                continue
            return name if name and self.exists(name) else None
        return None

    def set_default(self, name: str | None) -> None:
        for legacy in LEGACY_DEFAULT_FILES:
            (self.directory / legacy).unlink(missing_ok=True)
        if name is None:
            self._marker().unlink(missing_ok=True)
            return
        name = self.load(name).name
        self.directory.mkdir(parents=True, exist_ok=True)
        self._marker().write_text(name, encoding="utf-8")

    def default_template(self) -> InvoiceTemplate | None:
        name = self.default_name()
        if name is None:
            return None
        try:
            return self.load(name)
        except TemplateError:
            return None


LEGACY_NAME = "Default seller"


def migrate_legacy(payload: str, store: TemplateStore) -> InvoiceTemplate | None:
    """Turn the seller template of the pre-release settings into the default template."""
    if not payload or store.list():
        return None
    try:
        raw = json.loads(payload)
        inv = Invoice.from_dict({
            "seller": raw["seller"], "bank": raw["bank"], "logo": raw.get("logo") or {},
            "payment_terms": raw.get("payment_terms", ""),
            "payment_means": raw.get("payment_means") or "58",
        })
    except (ValueError, KeyError, TypeError):
        return None
    template = create_template(inv, tr(LEGACY_NAME), ["seller", "payment"],
                               tr("Taken over from the previous seller template."))
    template.due_days = None
    store.save(template, overwrite=True)
    store.set_default(template.name)
    return template
