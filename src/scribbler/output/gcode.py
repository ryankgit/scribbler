from __future__ import annotations
import base64
import io
import math

from PIL import Image

from scribbler.classes.Drawing import Drawing
from scribbler.classes.DrawingInfo import DrawingInfo
from ..config.config import PrinterConfig

def _encode_thumbnail_blocks(image: Image.Image) -> list[str]:
    blocks: list[str] = []
    # (width, height, tag) 
    # Moonraker requires "thumbnail"
    # Creality Nebula Pad requires "png"
    thumb_defs = [(32, 32, "thumbnail"), (300, 300, "thumbnail"), (96, 96, "png"), (300, 300, "png")]

    for w, h, tag in thumb_defs:
        thumb = image.copy()
        thumb.thumbnail((w, h), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        thumb.save(buf, format="PNG")
        b64_str = base64.b64encode(buf.getvalue()).decode("ascii")

        # New image block
        blocks.append(f"; {tag} begin {thumb.width}{"*" if tag == "png" else "x"}{thumb.height} {len(b64_str)}")
        for i in range(0, len(b64_str), 78):
            blocks.append(f"; {b64_str[i:i+78]}")
        blocks.append(f"; {tag} end")

    return blocks

def to_gcode(drawing: Drawing, printer: PrinterConfig, drawing_info: DrawingInfo = None, preview_img: Image.Image = None) -> str:
    macros, motion = printer.macros, printer.feed
    lift_seconds = 0.3

    total_sec = drawing_info.est_minutes * 60.0 if drawing_info is not None else 0.0

    # Moonraker needs a recognized slicer signature to parse M73 progress commands
    lines = [";Generated with Cura_SteamEngine 5.8.0", f";TIME:{int(round(total_sec))}"]

    if preview_img is not None:
        thumbnail_blocks = _encode_thumbnail_blocks(preview_img)
        lines.extend(thumbnail_blocks)

    if drawing_info is not None:
        for info in str(drawing_info).splitlines():
            lines.append(f"; {info}")

    # Start
    lines.append(macros.start)
    lines.append(f"M73 P0 R{round(total_sec / 60)}")

    feed = None
    pos = (0.0, 0.0)
    elapsed_sec = 0.0
    last_percent = 0

    def write(cmd: str, duration_sec: float) -> None:
        nonlocal elapsed_sec, last_percent
        lines.append(cmd)
        if total_sec <= 0:
            return
        elapsed_sec += duration_sec
        percent_complete = min(100, int((elapsed_sec / total_sec) * 100))
        if percent_complete != last_percent:
            last_percent = percent_complete
            remaining_min = max(0, round((total_sec - elapsed_sec) / 60))
            lines.append(f"M73 P{percent_complete} R{remaining_min}")

    def move(x: float, y: float, f: float) -> None:
        nonlocal feed, pos
        duration_sec = math.dist(pos, (x, y)) / f * 60
        pos = (x, y)
        move_cmd = f"G1 X{x:.2f} Y{y:.2f}" + (f" F{f:g}" if f != feed else "")
        feed = f
        write(move_cmd, duration_sec)

    for path in drawing.paths:
        x0, y0 = path[0]
        move(x0, y0, motion.travel_feed)
        write(macros.pen_down, lift_seconds)
        for x, y in path[1:]:
            move(x, y, motion.draw_feed)
        write(macros.pen_up, lift_seconds)

    # End
    if total_sec > 0 and last_percent < 100:
        lines.append("M73 P100 R0")
    lines.append(macros.end)

    return "\n".join(lines) + "\n"
