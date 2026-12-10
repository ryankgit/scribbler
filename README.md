# scribbler

Convert images into pen-plotter g-code instructions for 3d-printers using Klipper firmware.

scribbler loads a raster image, turns it into pen strokes, scales it to your paper, orders the strokes to cut down on pen travel, and writes G-code. Every file is checked before it is written; all points must be inside the printer's drawing area, and only a small set of safe commands are allowed (no heating, extrusion, or bed mesh commands).

```
load image -> preprocess -> vectorize -> fit to paper / resize -> 
simplify paths -> optimize path order -> safety check -> write g-code
```

It was built for an Ender 3 V2 converted to a Klipper pen plotter, but the machine parameters are defined by a profile file, so other pen plotters work if they provide the same macros.

| Input | Preview | Drawing |
|---|---|---|
| <img src="./docs/input/example.jpg" alt="Example input jpg" width="250"> | <img src="./docs/preview/example_hatch_1795980019_preview.png" alt="Hatch mode preview" width="250"> | <img src="./docs/drawing/example_hatch_drawing.jpg" alt="Example hatch drawing" width="250"> |
| <img src="./docs/input/example.jpg" alt="Example input jpg" width="250"> | <img src="./docs/preview/example_edges_1796231829_preview.png" alt="Edges mode preview" width="250"> | <img src="./docs/drawing/example_edges_drawing.jpg" alt="Example edges drawing" width="250"> |

## Features

- Two vectorizing modes: `edges` (canny edge detection, then skeletonized) or `hatch` (shading)
- Exact sizing (`--size 140x`) or fit-to-paper (`--paper 150x150`)
- Path ordering with nearest neighbor, stroke reversal, and merging of touching ends
- Preview PNG with source, estimated time, pen-down, and travel distances
- Settings in two TOML files: one for the machine, one for your preferences
- Safety validation of the generated g-code

## Quick start

```powershell
# Outlines of a drawing, using the default settings in scribbler.toml
scribbler drawing.png

# A photo as shading, exactly 140 mm wide (height follows the image)
scribbler photo.jpg --mode hatch --size 140x

# Line art on a 150 x 150 mm sheet, with the input image's background removed, with travel moves shown in the preview
scribbler logo.png --mode edges --paper 150x150 --remove-background --preview-show-travel
```

Each run prints which config files it used, a summary of the drawing, and where the G-code and preview were written.

## Installation

Tested on Python 3.12. New Python versions may fail because scikit-image has no prebuilt package for them yet. If `pip` tries to compile something and errors about a missing compiler, install Python 3.12.

Windows (PowerShell), from the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Dependencies
(Automatically installed with `pip install -e .`)

- `numpy`
- `Pillow`
- `opencv-python-headless`
- `scikit-image`
- `rembg[cpu]`

## Configuration

Settings live in two files. If a required key is missing, scribbler stops and says which file to fix.

| File | Path | Holds | Changes when |
|---|---|---|---|
| Printer profile (e.g. `ender3v2_nebula.toml`) | `\scribbler\config\printers\...` | `[area]`, `[feed]`, `[macros]` | You change printers or recalibrate |
| `scribbler.toml` | `\scribbler\config\scribbler.toml` | `[machine]`, `[defaults]`, `[simplify]`, `[optimize]`, `[output]`, `[preview]`, `[border]` | You change your preferences |

## Command-line Reference

```powershell
scribbler INPUT [options]
```

| Option | Config key | Description |
|---|---|---|
| `INPUT` | | Image file (png, jpg, bmp, ...) |
| `--config FILE` | `./scribbler.toml` | Settings file |
| `--profile FILE` | `[machine] profile` | Printer profile. Default: the profile named in the config |
| `--mode MODE` | `defaults.mode` | `edges` or `hatch` |
| `--remove-background` | `defaults.remove_background` | Remove background from input image before vectorizing |
| `--paper WxH` | `defaults.paper` | Limit the drawing to this size in mm, e.g. `150x150` |
| `--size WxH` | `defaults.size` | Drawing size in mm: `140x140`, `140x` or `x100` |
| `--invert` / `--no-invert` | `defaults.invert` | Treat light pixels as ink. `--no-invert` overrides a config default |
| `--blur SIGMA` | `defaults.blur` | Blur sigma in pixels (default 1.0) |
| `--canny LO,HI` | `defaults.canny` | Edge thresholds for `edges` mode, e.g. `60,160` |
| `--hatch-spacing PX` | `defaults.hatch_spacing` | Hatch line spacing in pixels |
| `--max-dim PX` | `defaults.max_dim` | Downscale the input to this many pixels before processing |
| `--tolerance MM` | `simplify.tolerance_mm` | Path simplification tolerance in mm |
| `--preview-color NAME` | `output.preview_color` | Color of the pen paths in the preview (any Pillow color name) |
| `--preview-show-travel` | `output.preview_show_travel` | Draw travel moves in the preview |
| `--border` | `border.enabled` | Draw a rectangle border around the drawing. `--no-border` turns off a config default |
| `--border-gap` | `border.gap_mm` | Distance from the drawing to the border in mm |
| `--version` | | Print the version |

Command-line options override `scribbler.toml` configuration.

## Output

**G-code** written to `[output] gcode_path` defined in `scribbler.toml`. Starts with comment lines (source, number of paths and points, pen-down distance, travel distance, estimated time). Then it:

1. calls the `start` macro (home and lift the pen),
2. for each stroke, travels to the start at `travel_feed`, calls `pen_down`, draws at `draw_feed`, then calls `pen_up`,
3. calls the `end` macro.

**Preview** written to `[output] preview_path` defined in `scribbler.toml`. Generates a PNG of the drawing with a caption showing the source file, estimated time, distances, path and point counts, and mode. The time estimate uses your feed rates plus a small allowance for each pen lift.

## Printer setup

The G-code expects these macros on the printer: `PLOT_START`, `PLOT_END`, `PEN_UP` and `PEN_DOWN` (their names are set in the profile's `[macros]`). `PEN_DOWN` moves Z to 0, so Z=0 must be the pen touching the paper.

## Development

Run unit tests with `pytest`
