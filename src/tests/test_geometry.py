from scribbler.config.config import PrinterDrawableArea
from scribbler.geometry.optimize import optimize_order
from scribbler.geometry.simplify import rdp, simplify
from scribbler.geometry.transform import fit_to_area
from scribbler.classes.Drawing import Drawing
from scribbler.classes.Paper import Paper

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
