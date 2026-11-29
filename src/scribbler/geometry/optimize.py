"""Reorder paths to cut pen travel, and join paths whose ends touch."""
from __future__ import annotations

from typing import Tuple

import numpy as np

from scribbler.classes.Drawing import Drawing, Path

def optimize_order(drawing: Drawing, merge_tol: float = 0.3, start: Tuple[float, float] = (0.0, 0.0)) -> Drawing:
    """Greedy nearest-neighbor ordering, reversing paths when their end is closer.

    A path whose nearer end is within merge_tol of the pen is appended to the
    current stroke instead of lifting the pen.
    """
    paths = [p for p in drawing.paths if len(p) >= 2]
    n = len(paths)
    if n == 0:
        return drawing.with_paths([])
    starts = np.array([p[0] for p in paths], dtype=float)
    ends = np.array([p[-1] for p in paths], dtype=float)
    alive = np.ones(n, dtype=bool)
    pos = np.array(start, dtype=float)
    result = []
    current: Path = []

    while alive.any():
        idx = np.nonzero(alive)[0]
        ds = np.hypot(starts[idx, 0] - pos[0], starts[idx, 1] - pos[1])
        de = np.hypot(ends[idx, 0] - pos[0], ends[idx, 1] - pos[1])
        i_s, i_e = int(np.argmin(ds)), int(np.argmin(de))
        if ds[i_s] <= de[i_e]:
            k, pts, dist = int(idx[i_s]), paths[int(idx[i_s])], float(ds[i_s])
        else:
            k, dist = int(idx[i_e]), float(de[i_e])
            pts = paths[k][::-1]
        alive[k] = False
        if current and dist <= merge_tol:
            current.extend(pts[1:] if dist < 1e-9 else pts)
        else:
            if current:
                result.append(current)
            current = list(pts)
        pos = np.array(current[-1], dtype=float)

    if current:
        result.append(current)
    return drawing.with_paths(result)
