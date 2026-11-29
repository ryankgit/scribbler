from __future__ import annotations
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Tuple
from scribbler.geometry.models.Path import Path
from scribbler.geometry.models.Point import Point

@dataclass
class Drawing:
    paths: List[Path] = field(default_factory=list)
    unit: str = "px"  # "px" before fitting, "mm" after

    def __len__(self) -> int:
        return len(self.paths)

    def points(self) -> Iterable[Point]:
        for p in self.paths:
            yield from p

    def bbox(self) -> Optional[Tuple[float, float, float, float]]:
        pts = list(self.points())
        if not pts:
            return None
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def with_paths(self, paths: List[Path], unit: Optional[str] = None) -> "Drawing":
        return Drawing(paths=paths, unit=unit or self.unit)
