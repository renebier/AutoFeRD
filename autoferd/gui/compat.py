"""Workarounds for bugs in the Qt bindings.

``SignalInstance.emit()`` of PySide6 6.12 returns ``True`` without taking a new
reference. On Python 3.12+ ``True`` and ``False`` are immortal, so nothing happens; on
Python 3.10 and 3.11 every discarded return value lowers their reference count by one
until the interpreter aborts ("bool_dealloc: deallocating True or False").
:func:`emit` adds the missing reference. It must be permanent: references held in a
container would be released again at interpreter shutdown and cause the same crash.
"""

from __future__ import annotations

import ctypes
import sys

_NEEDS_WORKAROUND = sys.version_info < (3, 12) and sys.implementation.name == "cpython"


def emit(signal, *args) -> None:
    """Emit a signal without corrupting the reference count of ``True``/``False``."""
    result = signal.emit(*args)
    if _NEEDS_WORKAROUND and isinstance(result, bool):
        ctypes.pythonapi.Py_IncRef(ctypes.py_object(result))
