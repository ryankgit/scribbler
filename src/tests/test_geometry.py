import pytest

from scribbler.classes.Size import Size
from scribbler.config.config import PrinterDrawableArea
from scribbler.geometry.border import add_border
from scribbler.geometry.optimize import optimize_order
from scribbler.geometry.simplify import rdp, simplify
from scribbler.geometry.transform import fit_to_area
from scribbler.classes.Drawing import Drawing
from scribbler.classes.Paper import Paper
from scribbler.validation.bounds_validation import validate_bounds

def test_fit_stays_inside_area_and_flips_y():
    d = Drawing([[(0, 0), (100, 0), (100, 50)]], "px")
    area = PrinterDrawableArea(20, 200, 20, 200, margin=5)
    out = fit_to_area(d, area)
    for x, y in out.points():
        assert 25 - 1e-6 <= x <= 195 + 1e-6
        assert 25 - 1e-6 <= y <= 195 + 1e-6
    # image y=50 (bottom of the picture) must end up LOWER on the machine than y=0
    assert out.paths[0][2][1] < out.paths[0][0][1]

def test_fit_respects_paper_limit():
    d = Drawing([[(0, 0), (10, 10)]], "px")
    out = fit_to_area(d, PrinterDrawableArea(20, 200, 20, 200, margin=0), paper=Paper(50, 50))
    x0, y0, x1, y1 = out.bbox()
    assert max(x1 - x0, y1 - y0) <= 50 + 1e-6

def test_rdp_removes_collinear_points():
    pts = [(0, 0), (1, 0.001), (2, 0), (3, 0)]
    assert rdp(pts, 0.1) == [(0.0, 0.0), (3.0, 0.0)]

def test_simplify_drops_tiny_paths():
    d = Drawing([[(0, 0), (0.1, 0)], [(0, 0), (10, 0)]], "mm")
    assert len(simplify(d, 0.1, 0.0, 0.5)) == 1

def test_optimize_merges_touching_paths():
    d = Drawing([[(0, 0), (5, 0)], [(10, 0), (5.05, 0)]], "mm")
    out = optimize_order(d, merge_tol=0.3, start=(0, 0))
    assert len(out) == 1  # second path reversed and joined without pen lift

def test_add_border_surrounds_drawing():
    d = Drawing([[(30, 30), (60, 50)]], "mm")
    out = add_border(d, 5)
    assert out.paths[0] == [(25, 25), (65, 25), (65, 55), (25, 55), (25, 25)]
    assert out.paths[1:] == d.paths

def test_border_stays_inside_the_drawable_box(profile):
    d = Drawing([[(0, 0), (100, 50)]], "mm")
    scaled = fit_to_area(d, profile.printer.area, size=None, border_reserve_mm=5.0)
    framed = add_border(scaled, 5.0)
    validate_bounds(framed, profile.printer.area)

def test_size_includes_border(profile):
    d = Drawing([[(0, 0), (200, 100)]], "mm")    # 2:1
    out = fit_to_area(d, profile.printer.area, size=Size(140, None), border_reserve_mm=5.0)
    minx, miny, maxx, maxy = add_border(out, 5.0).bbox()
    assert maxx - minx == pytest.approx(140)
    assert maxy - miny == pytest.approx(75)      # artwork 130 x 65, plus 10

def test_size_too_small_for_border(profile):
    d = Drawing([[(0, 0), (200, 100)]], "mm")
    with pytest.raises(ValueError, match="border"):
        fit_to_area(d, profile.printer.area, size=Size(8, None), border_reserve_mm=5.0)

def test_size_too_big_reports_framed_size(profile):
    d = Drawing([[(0, 0), (200, 100)]], "mm")
    with pytest.raises(ValueError, match="does not fit"):
        fit_to_area(d, profile.printer.area, size=Size(200, None), border_reserve_mm=5.0)
