"""Output path templates from the machine profile."""
from __future__ import annotations

import os
from pathlib import Path
import time
from typing import Dict

TOKENS = ("name", "mode", "time")

def path_tokens(input_path: str, mode: str) -> Dict[str, str]:
    p = Path(input_path)
    return {
        "name": p.stem, 
        "mode": mode, 
        "time": int(time.time())
    }

def expand_output_path(template: str, tokens: Dict[str, str]) -> str:
    """Fill {placeholders} and expand ~ in an output path template."""
    try:
        filled = template.format(**tokens)
    except (KeyError, IndexError, ValueError) as exc:
        raise ValueError(f"Bad placeholder {exc} in output path {template!r}. Available: {', '.join('{' + t + '}' for t in TOKENS)}") from exc
    return os.path.expanduser(filled)

def ensure_parent(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
