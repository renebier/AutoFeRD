"""PyInstaller entry point of the GUI application (AutoFERD.exe, without console window)."""

import sys

from autoferd.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
