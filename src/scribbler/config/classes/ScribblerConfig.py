from dataclasses import dataclass, field
from typing import List, Optional

from scribbler.config.classes.PrinterConfig import PrinterConfig
from scribbler.classes.Size import Size
from scribbler.classes.Paper import Paper
from scribbler.classes.Canny import Canny


@dataclass
class SimplifyConfig:
    tolerance_mm: float
    min_segment_mm: float
    min_path_mm: float

@dataclass
class OptimizeConfig:
    merge_tolerance_mm: float

@dataclass
class OutputConfig:
    gcode_path: str
    preview_path: str

@dataclass
class PreviewConfig:
    preview_line_width_mm: float
    preview_show_travel: bool
    preview_color: str

@dataclass
class DefaultConfig:
    mode: str
    invert: bool
    blur: float
    canny: Canny
    hatch_spacing: float
    max_dim: int
    paper: Paper
    size: Size
    remove_background: bool

@dataclass
class BorderConfig:
    enabled: bool
    gap_mm: float

@dataclass
class ScribblerConfig:
    printer: PrinterConfig
    simplify: SimplifyConfig
    optimize: OptimizeConfig
    output: OutputConfig
    preview: PreviewConfig
    defaults: DefaultConfig
    border: BorderConfig
    sources: List[str] = field(default_factory=list)