from __future__ import annotations
from typing import Tuple
from PIL import Image, ImageColor, ImageDraw, ImageFont

from scribbler.classes.Drawing import Drawing
from scribbler.classes.DrawingInfo import DrawingInfo
from scribbler.geometry.models.Point import Point
from ..config.config import PrinterDrawableArea

OUTER_PAD_PX: float = 20
TEXT_PAD: float = 16
PX_PER_MM: float = 8.0

WHITE_RGB: tuple[int, int, int] = (248, 248, 248)
GRAY_RGB: tuple[int, int, int] = (160, 160, 160)
BLACK_RGB: tuple[int, int, int] = (0, 0, 0)
RED_RGB: tuple[int, int, int] = (230, 120, 120)

def _wrap_text_by_pixels(drawing_info: DrawingInfo, max_width: int, font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> str:
    wrapped_lines = []
    text = str(drawing_info)
    for paragraph in text.splitlines():
        if not paragraph:
            wrapped_lines.append("")
            continue

        words = paragraph.split(" ")
        current_line = words[0]

        for word in words[1:]:
            test_line = f"{current_line} {word}"
            if font.getlength(test_line) <= max_width:
                current_line = test_line
            else:
                wrapped_lines.append(current_line)
                current_line = word

        wrapped_lines.append(current_line)

    return "\n".join(wrapped_lines)

def _prepare_header(drawing_info: DrawingInfo, inner_width: int, font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> Tuple[str, int]:
    usable_w = max(1, inner_width - 2 * TEXT_PAD)
    wrapped_text = _wrap_text_by_pixels(drawing_info, usable_w, font)

    # Measure exact pixel height of the wrapped text block
    dummy_draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    bbox = dummy_draw.multiline_textbbox((0, 0), wrapped_text, font=font)
    text_h = bbox[3] - bbox[1]

    text_header_height = text_h + 2 * TEXT_PAD
    return wrapped_text, text_header_height

def _draw_info(draw: ImageDraw.ImageDraw, w: int, h: int, header_h: int, wrapped_text: str, font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> None:
    if header_h > 0:
        header_bottom = OUTER_PAD_PX + header_h
        draw.rectangle([OUTER_PAD_PX, OUTER_PAD_PX, w - OUTER_PAD_PX, header_bottom], outline=GRAY_RGB, fill=WHITE_RGB)
        draw.multiline_text((OUTER_PAD_PX + TEXT_PAD, OUTER_PAD_PX + TEXT_PAD), wrapped_text, fill=BLACK_RGB, font=font)
        drawing_top = header_bottom + OUTER_PAD_PX
    else:
        drawing_top = OUTER_PAD_PX

    # Main drawing area outline
    draw.rectangle([OUTER_PAD_PX, drawing_top, w - OUTER_PAD_PX, h - OUTER_PAD_PX], outline=GRAY_RGB)

def _draw_paths(draw: ImageDraw.ImageDraw, drawing: Drawing, area: PrinterDrawableArea, header_offset: float, drawing_info: DrawingInfo) -> None:
    def px(p: Point) -> Point:
        return (OUTER_PAD_PX + (p[0] - area.min_x) * PX_PER_MM, OUTER_PAD_PX + header_offset + (area.max_y - p[1]) * PX_PER_MM)

    color = ImageColor.getrgb(drawing_info.preview_color)
    line_width_px = max(1, round(drawing_info.preview_line_width_mm * PX_PER_MM))
    pos: Point = (area.min_x, area.min_y)
    for path in drawing.paths:
        if drawing_info.preview_show_travel:
            draw.line([px(pos), px(path[0])], fill=RED_RGB, width=1)
        draw.line([px(p) for p in path], joint="curve", fill=color, width=line_width_px)
        pos = path[-1]

def render_preview(drawing: Drawing, area: PrinterDrawableArea, out_path: str, drawing_info: DrawingInfo) -> Image.Image:
    font = ImageFont.load_default(size=24)
    drawing_width = int(area.width * PX_PER_MM)
    drawing_height = int(area.height * PX_PER_MM)
    width = drawing_width + 2 * OUTER_PAD_PX

    # Calculate wrapped text and dynamic header height before creating the canvas
    wrapped_text, header_height = _prepare_header(drawing_info, drawing_width, font)
    header_offset = (header_height + OUTER_PAD_PX) if header_height > 0 else 0

    height = drawing_height + 2 * OUTER_PAD_PX + header_offset
    image = Image.new("RGB", (width, height), WHITE_RGB)
    draw = ImageDraw.Draw(image)

    _draw_info(draw, width, height, header_height, wrapped_text, font)
    _draw_paths(draw, drawing, area, header_offset, drawing_info)
    
    image.save(out_path)

    # Preview image is returned for use in gcode thumbnail
    return image
