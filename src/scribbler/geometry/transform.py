"""Fit a pixel-space drawing into the plotter area (millimeters, Y up)."""
from __future__ import annotations

from typing import Optional, Tuple

from scribbler.classes.Drawing import Drawing
from scribbler.classes.Paper import Paper
from scribbler.classes.Size import Size
from ..config.config import PrinterDrawableArea

def _inner_size(size: Size, border_reserve_mm: float) -> Size:
    """Size of the artwork alone, when the requested size includes a border."""
    grow = 2 * border_reserve_mm
    width = None if size.width is None else size.width - grow
    height = None if size.height is None else size.height - grow
    if (width is not None and width <= 0) or (height is not None and height <= 0):
        raise ValueError(f"size is too small to fit a border (gap {border_reserve_mm:g} mm on each side)")
    return Size(width, height)

def _choose_scale(drawing_box_width: float, drawing_box_height: float, avail_width: float, avail_height: float, size: Tuple[Optional[float], Optional[float]] | None):
    if size is None:
        return min(avail_width / drawing_box_width, avail_height / drawing_box_height)
    size_width, size_height = size
    candidates = []
    if size_width is not None and drawing_box_width > 0:
        candidates.append(size_width / drawing_box_width)
    if size_height is not None and drawing_box_height > 0:
        candidates.append(size_height / drawing_box_height)
    if not candidates:
        raise ValueError("size cannot be applied: the drawing has no extent in that direction")
    scale = min(candidates)
    if drawing_box_width * scale > avail_width + 1e-9 or drawing_box_height * scale > avail_height + 1e-9:
        raise ValueError(f"size does not fit: drawing would be {drawing_box_width * scale:.1f} x {drawing_box_height * scale:.1f} mm but only {avail_width:.1f} x {avail_height:.1f} mm is drawable")
    return scale

def fit_to_area(drawing: Drawing, area: PrinterDrawableArea, paper: Optional[Paper] = None, size: Tuple[Optional[float], Optional[float]] = None, border_reserve_mm: float = 0.0) -> Drawing:
    """Scale uniformly to fit, center in the area, and flip Y (images count down)."""
    box = drawing.bbox()
    if box is None:
        return Drawing([], "mm")
    minx, miny, maxx, maxy = box
    drawing_box_width, drawing_box_height = max(maxx - minx, 1e-9), max(maxy - miny, 1e-9)

    avail_width, avail_height = area.width, area.height
    if paper is not None:
        avail_width, avail_height = min(avail_width, paper.width), min(avail_height, paper.height)
    inset = area.margin + border_reserve_mm
    avail_width -= 2 * inset
    avail_height -= 2 * inset
    
    if avail_width <= 0 or avail_height <= 0:
        raise ValueError("Margin and border are larger than the drawable area" if border_reserve_mm else "Margin is larger than the drawable area")

    if avail_width <= 0 or avail_height <= 0:
        raise ValueError("Margin is larger than the drawable area")

    if size is not None and border_reserve_mm:
        size = _inner_size(size, border_reserve_mm)

    scale = _choose_scale(drawing_box_width, drawing_box_height, avail_width, avail_height, size)
    cx = (area.min_x + area.max_x) / 2.0
    cy = (area.min_y + area.max_y) / 2.0
    ox = cx - drawing_box_width * scale / 2.0
    oy = cy - drawing_box_height * scale / 2.0

    def tx(p):
        x = ox + (p[0] - minx) * scale
        y = oy + (maxy - p[1]) * scale
        return (x, y)

    return Drawing([[tx(p) for p in path] for path in drawing.paths], "mm")
