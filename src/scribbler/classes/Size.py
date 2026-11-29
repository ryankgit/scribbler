from __future__ import annotations

import argparse
from typing import NamedTuple, Optional

class Size(NamedTuple):
    width: Optional[float]
    height: Optional[float]

    @classmethod
    def parse(cls, value: str) -> "Size":
        """Parse '140x140', '140x' (width only) or 'x100' (height only), in mm."""
        msg = f"size must look like 140x140, 140x or x100, got {value!r}"
        try:
            w, h = value.lower().split("x")
            width = float(w) if w.strip() else None
            height = float(h) if h.strip() else None
        except ValueError:
            raise ValueError(msg) from None
        if width is None and height is None:
            raise ValueError(msg)
        if (width is not None and width <= 0) or (height is not None and height <= 0):
            raise ValueError(f"size must be positive, got {value!r}")
        return cls(width, height)

def size_arg(value: str) -> Size:
    """For argparse's type=."""
    try:
        return Size.parse(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None