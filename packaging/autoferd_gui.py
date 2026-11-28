"""PyInstaller-Einstieg der GUI-Anwendung (AutoFERD.exe, ohne Konsolenfenster)."""

import sys

from autoferd.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
