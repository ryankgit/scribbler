from __future__ import annotations

from scribbler.config.config import PrinterDrawableArea
from scribbler.classes.Drawing import Drawing

class BoundsSafetyError(Exception):
    pass

def validate_bounds(drawing: Drawing, area: PrinterDrawableArea, tol: float = 1e-6) -> None:
    for path in drawing.paths:
        for x, y in path:
            if not (area.min_x - tol <= x <= area.max_x + tol and area.min_y - tol <= y <= area.max_y + tol):
                raise BoundsSafetyError(f"Point ({x:.2f}, {y:.2f}) is outside the plotter area X {area.min_x}-{area.max_x}, Y {area.min_y}-{area.max_y}")
            