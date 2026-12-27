from __future__ import annotations

import argparse
import sys

from pathlib import Path
from typing import Dict, Optional, Sequence

from PIL import ImageColor
from scribbler.classes.VectorOptions import VectorOptions
from scribbler.classes.Drawing import Drawing
from scribbler.classes.DrawingInfo import DrawingInfo
from scribbler.geometry.border import add_border
from scribbler.util.paths import ensure_parent, expand_output_path, path_tokens
from scribbler.classes.Size import Size, size_arg
from scribbler.classes.Paper import Paper, paper_arg
from scribbler.classes.Canny import canny_arg
from scribbler.util.pick import pick
from scribbler.validation.bounds_validation import BoundsSafetyError, validate_bounds
from scribbler.validation.gcode_validation import GCodeSafetyError, validate_gcode
from scribbler.config.config import ScribblerConfig, load_settings
from scribbler.geometry.optimize import optimize_order
from scribbler.geometry.simplify import simplify
from scribbler.geometry.transform import fit_to_area
from scribbler.loaders.raster import load_gray
from scribbler.output.gcode import to_gcode
from scribbler.output.preview import render_preview
from importlib.metadata import version
from scribbler.vectorize import edges, hatch

__version__ = version("scribbler")

MODES = {
    "edges": edges.vectorize,
    "hatch": hatch.vectorize
}

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="scribbler", description="Convert an image into g-code")
    p.add_argument("input", help="image file")
    p.add_argument("--config", help="scribbler settings TOML (default: config/scribbler.toml)")
    p.add_argument("--profile", help="printer profile TOML (default: [machine] profile in the config)")
    p.add_argument("--mode", choices=sorted(MODES), default=None, help="edges = photos, hatch = shading (default from config)")
    p.add_argument("--paper", type=paper_arg, metavar="WxH", help="limit drawing size in mm, e.g. 150x150")
    p.add_argument("--size", type=size_arg, metavar="WxH", help="drawing size in mm: 140x140 fits inside that box, 140x fixes the width, x100 fixes the height (aspect ratio is kept)")
    p.add_argument("--invert", action=argparse.BooleanOptionalAction, default=None, help="treat light pixels as ink (--no-invert turns off a config default)")
    p.add_argument("--blur", type=float, default=None, help="blur sigma in px (default 1.0)")
    p.add_argument("--canny", type=canny_arg, default=None, help="edge thresholds, e.g. 60,160")
    p.add_argument("--hatch-spacing", type=float, default=None, help="hatch line spacing in px")
    p.add_argument("--max-dim", type=int, default=None, help="downscale input to this many px")
    p.add_argument("--tolerance", type=float, help="simplify tolerance in mm (overrides profile)")
    p.add_argument("--preview-line-width", type=float, metavar="MM", help="pen line width in mm for the preview (default from config)")
    p.add_argument("--preview-color", type=str, choices=sorted(ImageColor.colormap), help="color to use for preview paths (default from config)")
    p.add_argument("--preview-show-travel", action=argparse.BooleanOptionalAction, help="draw travel moves in the preview (or set preview_show_travel)")
    p.add_argument("--remove-background", action=argparse.BooleanOptionalAction, help="remove background from input image before vectorizing (default from config)")
    p.add_argument("--border", action=argparse.BooleanOptionalAction, default=None, help="draw a rectangle border around the drawing (--no-border turns off a config default)")
    p.add_argument("--border-gap", type=float, metavar="MM", help="distance from the drawing to the border in mm (default from config)")
    p.add_argument("--version", action="version", version=f"scribbler {__version__}")
    return p

def _create_drawing(vector_options: VectorOptions, args: argparse.Namespace, profile: ScribblerConfig, paper: Paper, draw_border: bool, border_gap: float) -> Drawing | None:
    gray = load_gray(args.input, vector_options)
    drawing = MODES[vector_options.mode](gray, vector_options)
    if len(drawing) == 0:
        print("No paths found. Try --invert or another --mode.", file=sys.stderr)
        return None
    
    size: Size = pick(args.size, profile.defaults.size)
    drawing = fit_to_area(drawing, profile.printer.area, paper, size, border_gap)
    drawing = simplify(drawing, profile.simplify.tolerance_mm, profile.simplify.min_segment_mm, profile.simplify.min_path_mm)
    drawing = optimize_order(drawing, profile.optimize.merge_tolerance_mm, start=(profile.printer.area.min_x, profile.printer.area.min_y))
    if len(drawing) == 0:
        print("Everything was filtered out as noise; lower the simplify limits.", file=sys.stderr)
        return None

    if draw_border:
        drawing = add_border(drawing, border_gap)

    validate_bounds(drawing, profile.printer.area)
    return drawing

def _write_outputs(drawing: Drawing, profile: ScribblerConfig, drawing_info: DrawingInfo, path_tokens: Dict[str, str]) -> None:
    thumb_image = None

    def _write_preview() -> None:
        nonlocal thumb_image
        preview_out_path = expand_output_path(profile.output.preview_path, path_tokens)
        ensure_parent(preview_out_path)
        thumb_image = render_preview(drawing, profile.printer.area, preview_out_path, drawing_info)
        print(f"Preview written to {preview_out_path}")

    def _write_gcode() -> None:
        gcode = to_gcode(drawing, profile.printer, drawing_info.est_minutes, thumb_image)
        validate_gcode(gcode, profile.printer)
        gcode_out_path = expand_output_path(profile.output.gcode_path, path_tokens)
        ensure_parent(gcode_out_path)
        Path(gcode_out_path).write_text(gcode)
        print(f"G-code written to {gcode_out_path}")

    _write_preview()
    _write_gcode()

CLI_LINE_STR = "-----------------------------------------------------------------------------------"

def run(args: argparse.Namespace) -> int:
    print(CLI_LINE_STR)
    profile = load_settings(args.config, args.profile)
    for source in profile.sources:
        print(f"Using {source}")
    print(CLI_LINE_STR)

    if args.tolerance is not None:
        profile.simplify.tolerance_mm = args.tolerance

    vector_options = VectorOptions(args, profile.defaults)
    if vector_options.mode not in MODES:
        raise ValueError(f"Unknown mode {vector_options.mode!r}; choose from {', '.join(sorted(MODES))}")

    paper: Paper = pick(args.paper, profile.defaults.paper)
    border: bool = pick(args.border, profile.border.enabled)
    border_gap: float = pick(args.border_gap, profile.border.gap_mm) if border else 0.0
    drawing = _create_drawing(vector_options, args, profile, paper, border, border_gap)
    if drawing is None:
        return 1

    preview_line_width: float = pick(args.preview_line_width, profile.preview.preview_line_width_mm)
    preview_color: str = pick(args.preview_color, profile.preview.preview_color)
    preview_show_travel: bool = pick(args.preview_show_travel, profile.preview.preview_show_travel)
    source_image_name = Path(args.input).name
    drawing_info = DrawingInfo(drawing, profile.printer, vector_options, paper, source_image_name, preview_line_width, preview_color, preview_show_travel, border, border_gap)
    print(drawing_info)
    print(CLI_LINE_STR)

    tokens = path_tokens(args.input, vector_options.mode)
    _write_outputs(drawing, profile, drawing_info, tokens)

    print(CLI_LINE_STR)
    
    return 0

def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except (BoundsSafetyError, GCodeSafetyError, ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
