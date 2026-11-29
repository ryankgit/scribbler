"""Hatch mode: shade dark areas with layered line hatching at several angles."""
from __future__ import annotations

import math

import numpy as np

from scribbler.classes.Drawing import Drawing

from ..loaders.raster import blur
from ..classes.VectorOptions import VectorOptions

# (angle in degrees, minimum darkness 0..1 for lines to appear there)
LEVELS = [(45, 0.20), (135, 0.45), (0, 0.65), (90, 0.82)]

def _runs(flags: np.ndarray):
    """Yield (start, end) index pairs for each run of consecutive True values."""
    padded = np.concatenate(([False], flags, [False])).astype(np.int8)
    d = np.diff(padded)
    return zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0] - 1)

def vectorize(gray: np.ndarray, options: VectorOptions) -> Drawing:
    dark = 1.0 - blur(gray, max(options.blur, 1.0)).astype(np.float32) / 255.0
    if options.invert:
        dark = 1.0 - dark
    h, w = dark.shape
    diag = math.hypot(w, h)
    cx, cy = w / 2.0, h / 2.0
    t = np.arange(-diag / 2, diag / 2, 1.0)
    paths = []
    for angle, level in LEVELS:
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        for s in np.arange(-diag / 2, diag / 2, options.hatch_spacing):
            xs = cx + s * vx + t * ux
            ys = cy + s * vy + t * uy
            inside = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
            if not inside.any():
                continue
            xi = np.clip(xs.astype(int), 0, w - 1)
            yi = np.clip(ys.astype(int), 0, h - 1)
            flags = inside & (dark[yi, xi] >= level)
            for i0, i1 in _runs(flags):
                if i1 - i0 >= 2:
                    paths.append([(float(xs[i0]), float(ys[i0])), (float(xs[i1]), float(ys[i1]))])
    return Drawing(paths, "px")
