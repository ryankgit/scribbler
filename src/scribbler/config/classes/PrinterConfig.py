from dataclasses import dataclass


@dataclass
class PrinterDrawableArea:
    min_x: float
    max_x: float
    min_y: float
    max_y: float
    margin: float

    @property
    def width(self) -> float:
        return self.max_x - self.min_x

    @property
    def height(self) -> float:
        return self.max_y - self.min_y

@dataclass
class PrinterFeed:
    draw_feed: float
    travel_feed: float

@dataclass
class PrinterMacros:
    start: str
    end: str
    pen_up: str
    pen_down: str

@dataclass
class PrinterConfig:
    macros: PrinterMacros
    feed: PrinterFeed
    area: PrinterDrawableArea