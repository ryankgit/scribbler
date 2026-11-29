from __future__ import annotations

import argparse
from typing import NamedTuple

class Paper(NamedTuple):
    width: float
    height: float

    @classmethod
    def parse(cls, value: str) -> "Paper":
        try:
            w, h = value.lower().split("x")
            width, height = float(w), float(h)
        except ValueError:
            raise ValueError(f"paper must look like 180x180, got {value!r}") from None
        if width <= 0 or height <= 0:
            raise ValueError(f"paper size must be positive, got {value!r}")
        return cls(width, height)

    def __str__(self) -> str:
        return f"{self.width:g} x {self.height:g} mm"

def paper_arg(value: str) -> Paper:
    """For argparse's type=."""
    try:
        return Paper.parse(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None