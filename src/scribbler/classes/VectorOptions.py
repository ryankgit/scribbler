from __future__ import annotations

import argparse
from dataclasses import InitVar, dataclass, field

from scribbler.classes.Canny import Canny
from scribbler.config.config import DefaultConfig
from scribbler.util.pick import pick

@dataclass
class VectorOptions:
    # Input arguments
    cli_args: InitVar[argparse.Namespace]
    defaults: InitVar[DefaultConfig]

    # Calculated fields
    mode: str = field(init=False)
    invert: bool = field(init=False)
    blur: float = field(init=False)
    max_dim: int = field(init=False)
    canny: Canny = field(init=False)
    hatch_spacing: float = field(init=False)
    remove_background: float = field(init=False)

    def __post_init__(self, cli_args: argparse.Namespace, default: DefaultConfig):
        self.mode: str = pick(cli_args.mode, default.mode)
        self.invert: bool = pick(cli_args.invert, default.invert)
        self.blur: float = pick(cli_args.blur, default.blur)
        self.max_dim: int = pick(cli_args.max_dim, default.max_dim)
        self.canny: Canny = pick(cli_args.canny, default.canny)
        self.hatch_spacing: float = pick(cli_args.hatch_spacing, default.hatch_spacing)
        self.remove_background: bool = pick(cli_args.remove_background, default.remove_background)

    def __str__(self) -> str:
        s = [
            f"Mode: {self.mode}",
            f"Invert: {self.invert}",
            f"Blur: {self.blur}",
            f"Max Dim: {self.max_dim}",
            f"Remove Background: {self.remove_background}"
        ]

        if self.mode == "edges":
            s.append(f"Canny: {self.canny}")
        elif self.mode == "hatch":
            s.append(f"Hatch Spacing: {self.hatch_spacing}")

        return " | ".join(s)