import json

import pytest
from PIL import Image, ImageDraw

from scribbler.config.config import load_settings

PRINTER_TOML = """
[area]
min_x = {min_x}
max_x = {max_x}
min_y = {min_y}
max_y = {max_y}
margin = {margin}

[feed]
draw_feed = 3000
travel_feed = 6000

[macros]
start = "PLOT_START"
end = "PLOT_END"
pen_up = "PEN_UP"
pen_down = "PEN_DOWN"
"""

BASE_CONFIG = {
    "defaults": {"mode": "hatch", "invert": False, "blur": 1.0, "canny": "60, 160", "hatch_spacing": 6.0, "max_dim": 1600, "paper": "100 x 100", "size": "90 x 90", "remove_background": False},
    "simplify": {"tolerance_mm": 0.1, "min_segment_mm": 0.2, "min_path_mm": 0.5},
    "optimize": {"merge_tolerance_mm": 0.3},
    "output": {"gcode_path": "{name}.gcode", "preview_path": "{name}.png"},
    "preview": {"preview_line_width_mm": 0.5, "preview_show_travel": False, "preview_color": "black"},
    "border": {"enabled": False, "gap_mm": 5.0}
}

def printer_text(min_x=20, max_x=200, min_y=20, max_y=200, margin=5):
    return PRINTER_TOML.format(min_x=min_x, max_x=max_x, min_y=min_y, max_y=max_y, margin=margin)

def _val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_val(x) for x in v) + "]"
    return repr(v)

def config_text(machine=None, **overrides):
    """Full scribbler.toml text; pass e.g. defaults={"mode": "hatch"} to change keys."""
    sections = {k: dict(v) for k, v in BASE_CONFIG.items()}
    for section, values in overrides.items():
        sections[section].update(values)
    lines = []
    if machine:
        lines += ["[machine]", f"profile = {_val(str(machine))}", ""]
    for section, values in sections.items():
        lines.append(f"[{section}]")
        lines += [f"{k} = {_val(v)}" for k, v in values.items()]
        lines.append("")
    return "\n".join(lines)

@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    """Run every test in an empty folder so no real scribbler.toml is discovered."""
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    for var in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(var, str(tmp_path / "home"))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)

@pytest.fixture
def printer(tmp_path):
    """Path to a valid printer profile (area 20-200 mm, standard macros)."""
    p = tmp_path / "printer.toml"
    p.write_text(printer_text())
    return str(p)

@pytest.fixture
def config(tmp_path, printer):
    """Path to a complete scribbler.toml that points at the printer fixture."""
    p = tmp_path / "scribbler.toml"
    p.write_text(config_text(
        machine=printer,
        output={"gcode_path": f"{tmp_path}/{{mode}}.gcode",
                "preview_path": f"{tmp_path}/{{mode}}.png"}))
    return str(p)

@pytest.fixture
def profile(config):
    return load_settings(config)

@pytest.fixture
def shapes_png(tmp_path):
    """Black circle outline, filled square and a diagonal line on white."""
    img = Image.new("L", (400, 400), 255)
    d = ImageDraw.Draw(img)
    d.ellipse([40, 40, 200, 200], outline=0, width=6)
    d.rectangle([240, 60, 360, 180], fill=0)
    d.line([60, 300, 340, 360], fill=0, width=5)
    path = tmp_path / "shapes.png"
    img.save(path)
    return str(path)
