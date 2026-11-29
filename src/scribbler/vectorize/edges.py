"""Edge mode: Canny edges, thinned and traced. Good for photographs."""
from __future__ import annotations

import cv2
import numpy as np
from skimage.morphology import skeletonize

from scribbler.classes.Drawing import Drawing

from ..loaders.raster import blur
from ..classes.VectorOptions import VectorOptions

_OFFSETS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

def _trace_skeleton(skel: np.ndarray, min_points: int) -> Drawing:
    ys, xs = np.nonzero(skel)
    pts = set(zip(ys.tolist(), xs.tolist()))
    nb = {p: [(p[0] + dy, p[1] + dx) for dy, dx in _OFFSETS if (p[0] + dy, p[1] + dx) in pts]
          for p in pts}
    nodes = {p for p, n in nb.items() if len(n) != 2}  # endpoints and junctions
    seen = set()
    raw = []

    def walk(start, next):
        path = [start, next]
        seen.add(frozenset((start, next)))
        prev, current = start, next
        while current not in nodes:
            cands = [n for n in nb[current] if n != prev and frozenset((current, n)) not in seen]
            if not cands:
                break
            n = cands[0]
            seen.add(frozenset((current, n)))
            path.append(n)
            prev, current = current, n
        return path

    for s in nodes:
        for n in nb[s]:
            if frozenset((s, n)) not in seen:
                raw.append(walk(s, n))
    for p in pts:  # pure loops with no endpoints or junctions
        for n in nb[p]:
            if frozenset((p, n)) not in seen:
                raw.append(walk(p, n))

    paths = [[(float(x), float(y)) for y, x in path] for path in raw if len(path) >= min_points]
    return Drawing(paths, "px")

def vectorize(gray: np.ndarray, options: VectorOptions) -> Drawing:
    smooth = blur(gray, max(options.blur, 1.0))
    edges = cv2.Canny(smooth, options.canny[0], options.canny[1])
    skeleton = skeletonize(edges > 0)
    return _trace_skeleton(skeleton, 6)
