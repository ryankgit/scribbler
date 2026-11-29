from __future__ import annotations

import argparse
from typing import NamedTuple

class Canny(NamedTuple):
    low: int
    high: int

    @classmethod
    def parse(cls, value: str) -> "Canny":
        """Parse '60,160'. Used for both the command line and scribbler.toml."""
        try:
            lo, hi = value.split(",")
            low, high = int(lo), int(hi)
        except ValueError:
            raise ValueError(f"canny must look like 60,160, got {value!r}") from None
        if low < 0 or high < 0:
            raise ValueError(f"canny thresholds must not be negative, got {value!r}")
        if low > high:
            raise ValueError(f"canny low threshold must not exceed the high one, got {value!r}")
        return cls(low, high)

    def __str__(self) -> str:
        return f"{self.low}, {self.high}"

def canny_arg(value: str) -> Canny:
    """For argparse's type=."""
    try:
        return Canny.parse(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None