"""Rechnungsvorlagen: wiederverwendbare Teile einer Rechnung als benannte Vorlage.

Eine Vorlage enthält nur die ausgewählten **Bausteine** einer Rechnung (z. B. Absender
mit Logo, Stammkunde, wiederkehrende Positionen, Zahlungsbedingungen, Gestaltung).
Beim Anwenden werden genau diese Felder in eine neue oder bestehende Rechnung
übernommen; Rechnungsnummer und Daten bleiben unberührt. Das Zahlungsziel wird
als Anzahl Tage gespeichert und auf das aktuelle Rechnungsdatum gerechnet.

Vorlagen liegen als einzelne JSON-Dateien (``*.vorlage.json``) im Benutzerordner
und lassen sich exportieren/importieren, z. B. um sie im Team weiterzugeben.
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

from .model import Invoice

FORMAT = "autoferd-vorlage"
VERSION = 1
SUFFIX = ".vorlage.json"
DEFAULT_FILE = "standard.txt"
MAX_NAME = 80

# Baustein → (Beschreibung, Felder der Rechnung)
PARTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "absender": ("Absender, Bankverbindung und Logo", ("seller", "bank", "logo")),
    "empfaenger": ("Empfänger und Referenzen",
                   ("buyer", "buyer_reference", "order_reference", "contract_reference")),
    "positionen": ("Positionen und Befreiungsgründe", ("items", "exemption_reasons")),
    "zahlung": ("Zahlungsbedingungen, Zahlungsart und Zahlungsziel",
                ("payment_terms", "payment_means")),
    "gestaltung": ("Gestaltung (Farbe, Einleitung, Schlusstext, Fußzeile)", ("design",)),
    "einstellungen": ("ZUGFeRD-Profil, Rechnungsart und Bemerkung",
                      ("profile", "type_code", "note")),
}
DEFAULT_PARTS = ("absender", "zahlung", "gestaltung")


class TemplateError(ValueError):
    """Vorlage ungültig, nicht gefunden oder nicht speicherbar."""


class TemplateExistsError(TemplateError):
    """Eine Vorlage mit diesem Namen existiert bereits."""


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def check_name(name: str) -> str:
    name = " ".join((name or "").split())
    if not name:
        raise TemplateError("Bitte einen Namen für die Vorlage angeben.")
    if len(name) > MAX_NAME:
        raise TemplateError(f"Der Name ist zu lang (höchstens {MAX_NAME} Zeichen).")
    return name


def slugify(name: str) -> str:
    """Dateiname zu einem Vorlagennamen (ohne Endung)."""
    text = check_name(name).lower()
    for src, dst in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(src, dst)
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "vorlage"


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
        return ", ".join(PARTS[p][0] for p in self.parts if p in PARTS)

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": FORMAT, "version": VERSION, "name": self.name,
            "description": self.description, "parts": list(self.parts),
            "due_days": self.due_days, "created": self.created, "modified": self.modified,
            "data": self.data,
        }

    @classmethod
    def from_dict(cls, raw: Any) -> InvoiceTemplate:
        if not isinstance(raw, dict) or raw.get("format") != FORMAT:
            raise TemplateError("Die Datei ist keine AutoFERD-Vorlage.")
        if int(raw.get("version", 0)) > VERSION:
            raise TemplateError("Die Vorlage stammt aus einer neueren AutoFERD-Version.")
        parts = [p for p in raw.get("parts", []) if p in PARTS]
        if not parts:
            raise TemplateError("Die Vorlage enthält keine bekannten Bausteine.")
        data = raw.get("data") or {}
        allowed = {key for p in parts for key in PARTS[p][1]}
        data = {k: v for k, v in data.items() if k in allowed}
        due = raw.get("due_days")
        template = cls(name=check_name(raw.get("name", "")), parts=parts, data=data,
                       description=str(raw.get("description") or ""),
                       due_days=int(due) if due is not None else None,
                       created=str(raw.get("created") or ""),
                       modified=str(raw.get("modified") or ""))
        template.preview()  # prüft, ob die Daten zu einer Rechnung passen
        return template

    def preview(self) -> Invoice:
        """Die Vorlage angewendet auf eine leere Rechnung (prüft zugleich die Daten)."""
        try:
            return apply_template(self, Invoice(issue_date=date(2000, 1, 1)))
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            raise TemplateError(f"Die Vorlage „{self.name}“ enthält ungültige Daten: {exc}") \
                from exc


def blank_invoice(today: date | None = None) -> Invoice:
    """Neue, leere Rechnung mit sinnvollen Standardwerten."""
    today = today or date.today()
    return Invoice(issue_date=today, delivery_date=today, due_date=today + timedelta(days=14),
                   payment_terms="Zahlbar innerhalb von 14 Tagen ohne Abzug.")


def create_template(invoice: Invoice, name: str, parts: list[str] | tuple[str, ...],
                    description: str = "") -> InvoiceTemplate:
    """Erstellt eine Vorlage aus den gewählten Bausteinen einer Rechnung."""
    name = check_name(name)
    unknown = [p for p in parts if p not in PARTS]
    if unknown:
        raise TemplateError(f"Unbekannte Bausteine: {', '.join(unknown)}")
    if not parts:
        raise TemplateError("Bitte mindestens einen Baustein für die Vorlage auswählen.")
    ordered = [p for p in PARTS if p in parts]
    full = invoice.to_dict()
    data = {key: deepcopy(full[key]) for p in ordered for key in PARTS[p][1]}
    due_days = None
    if "zahlung" in ordered and invoice.due_date and invoice.issue_date:
        due_days = max((invoice.due_date - invoice.issue_date).days, 0)
    stamp = _now()
    return InvoiceTemplate(name=name, parts=ordered, data=data, description=description.strip(),
                           due_days=due_days, created=stamp, modified=stamp)


def apply_template(template: InvoiceTemplate, invoice: Invoice | None = None, *,
                   today: date | None = None) -> Invoice:
    """Überträgt die Bausteine der Vorlage auf eine Rechnung (Standard: neue Rechnung)."""
    base = invoice if invoice is not None else blank_invoice(today)
    merged = base.to_dict()
    merged.update(deepcopy(template.data))
    result = Invoice.from_dict(merged)
    if template.due_days is not None and result.issue_date:
        result.due_date = result.issue_date + timedelta(days=template.due_days)
    return result


# ====================================================================== Ablage

def default_template_dir() -> Path:
    """Benutzerordner für Vorlagen (überschreibbar mit AUTOFERD_VORLAGEN)."""
    env = os.environ.get("AUTOFERD_VORLAGEN")
    if env:
        return Path(env)
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "AutoFERD"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "AutoFERD"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autoferd"
    return base / "Vorlagen"


class TemplateStore:
    """Vorlagen als einzelne JSON-Dateien in einem Ordner."""

    def __init__(self, directory: str | Path | None = None):
        self.directory = Path(directory) if directory else default_template_dir()

    # ------------------------------------------------------------ Lesen
    def _path(self, name: str) -> Path:
        return self.directory / f"{slugify(name)}{SUFFIX}"

    def _read(self, path: Path) -> InvoiceTemplate:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise TemplateError(f"Vorlage „{path.name}“ kann nicht gelesen werden: {exc}") \
                from exc
        return InvoiceTemplate.from_dict(raw)

    def list(self) -> list[InvoiceTemplate]:
        """Alle lesbaren Vorlagen, nach Namen sortiert (defekte Dateien werden übersprungen)."""
        if not self.directory.is_dir():
            return []
        out = []
        for path in sorted(self.directory.glob(f"*{SUFFIX}")):
            try:
                out.append(self._read(path))
            except TemplateError:
                continue
        return sorted(out, key=lambda t: t.name.casefold())

    def names(self) -> list[str]:
        return [t.name for t in self.list()]

    def exists(self, name: str) -> bool:
        try:
            return self._path(name).is_file()
        except TemplateError:
            return False

    def load(self, name: str) -> InvoiceTemplate:
        path = self._path(name)
        if not path.is_file():
            raise TemplateError(f"Vorlage „{name}“ nicht gefunden.")
        return self._read(path)

    # ------------------------------------------------------------ Schreiben
    def save(self, template: InvoiceTemplate, *, overwrite: bool = False) -> Path:
        path = self._path(template.name)
        if path.exists():
            if not overwrite:
                raise TemplateExistsError(f"Eine Vorlage „{template.name}“ gibt es bereits.")
            try:
                template.created = self._read(path).created or template.created
            except TemplateError:
                pass
        template.modified = _now()
        template.created = template.created or template.modified
        self.directory.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(template.to_dict(), ensure_ascii=False, indent=2),
                       encoding="utf-8")
        tmp.replace(path)
        return path

    def delete(self, name: str) -> None:
        path = self._path(name)
        if not path.is_file():
            raise TemplateError(f"Vorlage „{name}“ nicht gefunden.")
        was_default = self.default_name() == self.load(name).name
        path.unlink()
        if was_default:
            self.set_default(None)

    def rename(self, old: str, new: str) -> InvoiceTemplate:
        template = self.load(old)
        new = check_name(new)
        if self._path(new) != self._path(old) and self.exists(new):
            raise TemplateExistsError(f"Eine Vorlage „{new}“ gibt es bereits.")
        was_default = self.default_name() == template.name
        self._path(old).unlink()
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

    # ------------------------------------------------------------ Standardvorlage
    def default_name(self) -> str | None:
        """Name der Vorlage, die für neue Rechnungen verwendet wird (falls vorhanden)."""
        marker = self.directory / DEFAULT_FILE
        try:
            name = marker.read_text(encoding="utf-8").strip()
        except OSError:
            return None
        return name if name and self.exists(name) else None

    def set_default(self, name: str | None) -> None:
        marker = self.directory / DEFAULT_FILE
        if name is None:
            marker.unlink(missing_ok=True)
            return
        name = self.load(name).name
        self.directory.mkdir(parents=True, exist_ok=True)
        marker.write_text(name, encoding="utf-8")

    def default_template(self) -> InvoiceTemplate | None:
        name = self.default_name()
        if name is None:
            return None
        try:
            return self.load(name)
        except TemplateError:
            return None


LEGACY_NAME = "Standard-Absender"


def migrate_legacy(payload: str, store: TemplateStore) -> InvoiceTemplate | None:
    """Übernimmt die frühere Absender-Vorlage (AutoFERD 0.1) als Standardvorlage."""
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
    template = create_template(inv, LEGACY_NAME, ["absender", "zahlung"],
                               "Aus der bisherigen Absender-Vorlage übernommen.")
    template.due_days = None
    store.save(template, overwrite=True)
    store.set_default(template.name)
    return template
