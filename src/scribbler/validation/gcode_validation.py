from __future__ import annotations

import re

from scribbler.config.config import PrinterConfig

class GCodeSafetyError(Exception):
    pass

def validate_gcode(text: str, printer: PrinterConfig) -> None:
    allowed = { "G0", "G1", "G90", "G21", "M73", printer.macros.start, printer.macros.end, printer.macros.pen_up, printer.macros.pen_down }
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        cmd = line.split()[0].upper()
        if cmd not in {a.upper() for a in allowed}:
            raise GCodeSafetyError(f"Line {i}: command '{cmd}' is not allowed ({raw!r})")
        if cmd in ("G0", "G1") and re.search(r"\bE-?\d", line, re.IGNORECASE):
            raise GCodeSafetyError(f"Line {i}: extrusion word found ({raw!r})")
        