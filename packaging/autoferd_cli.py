"""PyInstaller-Einstieg der Kommandozeile (autoferd-cli.exe, ohne Qt)."""

import sys

from autoferd.__main__ import console

if __name__ == "__main__":
    sys.exit(console())
