from __future__ import annotations

from datetime import datetime
import math

from dataclasses import InitVar, dataclass, field

from scribbler.classes import Drawing

from scribbler.config.config import PrinterConfig
from scribbler.classes import VectorOptions
from scribbler.classes.Paper import Paper
from importlib.metadata import version

from scribbler.geometry.models.Path import Path

__version__ = version("scribbler")

@dataclass
class DrawingInfo:
    # Input arguments
    drawing: InitVar[Drawing]
    printer: PrinterConfig
    options: VectorOptions
    paper: Paper
    source: str
    preview_line_width_mm: float
    preview_color: str
    preview_show_travel: bool
    draw_border: bool
    border_gap_mm: float

    # Calculated fields
    paths: int = field(init=False)
    points: int = field(init=False)
    draw_mm: float = field(init=False)
    travel_mm: float = field(init=False)
    est_minutes: float = field(init=False)
    drawing_size_mm: str = field(init=False)
    datetime: str = field(init=False)

    def __post_init__(self, drawing: Drawing):
        min_x, min_y, max_x, max_y = drawing.bbox()
        drawing_width_mm, drawing_height_mm = max_x - min_x, max_y - min_y
        self.drawing_size_mm = f"{drawing_width_mm:.1f} x {drawing_height_mm:.1f}"

        self.datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
        self.paths = len(drawing)
        self.points = sum(len(p) for p in drawing.paths)
        self.draw_mm = sum(path_length(p) for p in drawing.paths)
        
        travel, pos = 0.0, (self.printer.area.min_x, self.printer.area.min_y)
        for p in drawing.paths:
            travel += math.dist(pos, p[0])
            pos = p[-1]
        self.travel_mm = travel

        lift_seconds = 0.3
        seconds = (self.draw_mm / self.printer.feed.draw_feed * 60 + travel / self.printer.feed.travel_feed * 60 + len(drawing) * 2 * lift_seconds)
        self.est_minutes = seconds / 60

    def __str__(self) -> str:
        return (
            f"Source: {self.source} | "
            f"Date: {self.datetime} | "
            f"Version: {__version__} \n"

            f"Paper Size: {str(self.paper)} | "
            f"Drawing Size: {self.drawing_size_mm} mm | "
            f"Draw Border: {self.draw_border}{f' | Border Margin: {self.border_gap_mm} mm' if self.draw_border else ''}\n"

            f"{str(self.options)} \n"

            f"Paths: {self.paths} | "
            f"Points: {self.points} | "
            f"Draw: {self.draw_mm:.0f} mm | "
            f"Travel: {self.travel_mm:.0f} mm \n"

            f"Preview Line Width: {self.preview_line_width_mm} mm | "
            f"Preview Color: {self.preview_color} | "
            f"Show Travel: {self.preview_show_travel} \n"

            f"Est. Draw Time: {self.est_minutes:.1f} min"
        )

def path_length(path: Path) -> float:
    return sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))