"""Path cleanup in millimeters: Douglas-Peucker, short-segment and short-path filters."""
from __future__ import annotations

import math
from typing import List

import numpy as np

from scribbler.classes.Drawing import Drawing, Path
from scribbler.classes.DrawingInfo import path_length

def rdp(points: Path, tolerance: float) -> Path:
    """Iterative Douglas-Peucker (no recursion limit problems on long paths)."""
    n = len(points)
    if n < 3 or tolerance <= 0:
        return list(points)
    arr = np.asarray(points, dtype=float)
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i0, i1 = stack.pop()
        if i1 <= i0 + 1:
            continue
        a, b = arr[i0], arr[i1]
        seg = arr[i0 + 1:i1]
        ab = b - a
        norm = math.hypot(ab[0], ab[1])
        if norm < 1e-12:
            d = np.hypot(seg[:, 0] - a[0], seg[:, 1] - a[1])
        else:
            d = np.abs(ab[0] * (seg[:, 1] - a[1]) - ab[1] * (seg[:, 0] - a[0])) / norm
        k = int(np.argmax(d))
        if d[k] > tolerance:
            mid = i0 + 1 + k
            keep[mid] = True
            stack.append((i0, mid))
            stack.append((mid, i1))
    return [tuple(p) for p in arr[keep]]

def drop_close_points(points: Path, min_segment: float) -> Path:
    if len(points) < 2 or min_segment <= 0:
        return list(points)
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(out[-1], p) >= min_segment:
            out.append(p)
    out.append(points[-1])
    return out

def simplify(drawing: Drawing, tolerance: float, min_segment: float, min_path: float) -> Drawing:
    result: List[Path] = []
    for path in drawing.paths:
        p = rdp(path, tolerance)
        p = drop_close_points(p, min_segment)
        if len(p) >= 2 and path_length(p) >= min_path:
            result.append(p)
    return drawing.with_paths(result)
