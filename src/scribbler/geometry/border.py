from scribbler.classes.Drawing import Drawing

def add_border(drawing: Drawing, gap_mm: float) -> Drawing:
    """Prepend a rectangle around the drawing, gap_mm outside its bounding box."""
    box = drawing.bbox()
    if box is None:
        return drawing
    min_x, min_y, max_x, max_y = box
    x0, y0, x1, y1 = min_x - gap_mm, min_y - gap_mm, max_x + gap_mm, max_y + gap_mm
    frame = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return Drawing([frame] + list(drawing.paths), "mm")
