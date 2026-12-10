"""Machine profile loading. DefaultConfig match profiles/ender3v2_nebula.toml."""
from __future__ import annotations

from dataclasses import MISSING, fields
import os
from pathlib import Path
from typing import Any, Dict, Optional

import tomllib

from scribbler.config.classes.PrinterConfig import PrinterConfig, PrinterDrawableArea, PrinterFeed, PrinterMacros
from scribbler.config.classes.ScribblerConfig import BorderConfig, DefaultConfig, OptimizeConfig, OutputConfig, PreviewConfig, ScribblerConfig, SimplifyConfig
from scribbler.classes.Size import Size
from scribbler.classes.Paper import Paper
from scribbler.classes.Canny import Canny

CONFIG_NAME = "config/scribbler.toml"

PRINTER_SECTIONS = {"area", "feed", "macros"}
SETTINGS_SECTIONS = {"machine", "defaults", "simplify", "optimize", "output", "preview", "border"}

SECTION_TYPES = {
    "area": PrinterDrawableArea,
    "feed": PrinterFeed,
    "macros": PrinterMacros,
    "simplify": SimplifyConfig,
    "optimize": OptimizeConfig,
    "output": OutputConfig,
    "preview": PreviewConfig,
    "defaults": DefaultConfig,
    "border": BorderConfig
}

def _read(path: Path) -> Dict[str, Any]:
    try:
        with open(path, "rb") as fh:
            return tomllib.load(fh)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path}: invalid TOML ({exc})") from exc

def _check_keys(cls, data: Dict[str, Any], section: str, where) -> None:
    names = {f.name for f in fields(cls)}
    for key in data:
        if key not in names:
            raise ValueError(f"{where}: unknown key '{key}' in [{section}] (valid: {', '.join(sorted(names))})")

_EXAMPLES = {"canny": "60,160", "paper": "180x180", "size": "140x"}

def _build(cls, data: Dict[str, Any], section: str, where):
    _check_keys(cls, data, section, where)
    required = [f.name for f in fields(cls)
                if f.default is MISSING and f.default_factory is MISSING]
    missing = [n for n in required if n not in data]
    if missing:
        raise ValueError(f"{where}: [{section}] is missing: {', '.join(missing)}")
    data = dict(data)
    if cls is DefaultConfig:
        for key, parser in (("canny", Canny.parse), ("paper", Paper.parse), ("size", Size.parse)):
            raw = data.get(key)
            if raw is None:
                continue
            if not isinstance(raw, str):
                raise ValueError(f'{where}: [defaults] {key} must be text like "{_EXAMPLES[key]}", got {raw!r}')
            try:
                data[key] = parser(raw)
            except ValueError as exc:
                raise ValueError(f"{where}: [defaults] {key}: {exc}") from None
    if cls is PreviewConfig:
        w = data["preview_line_width_mm"]
        if isinstance(w, bool) or not isinstance(w, (int, float)) or w <= 0:
            raise ValueError(f"{where}: [preview] preview_line_width_mm must be a positive number, got {w!r}")
    if cls is BorderConfig:
        if not isinstance(data["enabled"], bool):
            raise ValueError(f"{where}: [border] enabled must be true or false, got {data['enabled']!r}")
        g = data["gap_mm"]
        if isinstance(g, bool) or not isinstance(g, (int, float)) or g <= 0:
            raise ValueError(f"{where}: [border] gap_mm must be a positive number, got {g!r}")
    return cls(**data)

def _misplaced(section: str, where) -> str:
    if section in PRINTER_SECTIONS:
        return (f"{where}: [{section}] describes the printer, so it belongs in the printer profile, not in the scribbler config")
    if section in SETTINGS_SECTIONS:
        return (f"{where}: [{section}] is a scribbler setting, so it belongs in the scribbler config ({CONFIG_NAME}), not in the printer profile")
    return f"{where}: unknown section [{section}]"

def _discover() -> Optional[Path]:
    candidates = [Path.cwd() / CONFIG_NAME]
    if os.environ.get("APPDATA"):
        candidates.append(Path(os.environ["APPDATA"]) / "scribbler" / CONFIG_NAME)
    base = Path(os.environ["XDG_CONFIG_HOME"]) if os.environ.get("XDG_CONFIG_HOME") \
        else Path.home() / ".config"
    candidates.append(base / "scribbler" / CONFIG_NAME)
    for c in candidates:
        if c.is_file():
            return c
    return None

def load_settings(config_path: Optional[str] = None, profile_path: Optional[str] = None, discover: bool = True) -> ScribblerConfig:
    """Load scribbler.toml and the printer profile it points to into one ScribblerConfig."""
    cfg_file: Optional[Path] = None
    if config_path:
        cfg_file = Path(config_path).expanduser()
        if not cfg_file.is_file():
            raise FileNotFoundError(f"Config file not found: {cfg_file}")
    elif discover:
        cfg_file = _discover()
    if cfg_file is None:
        raise FileNotFoundError(f"No {CONFIG_NAME} found in the current folder or the user config folder. Copy the example {CONFIG_NAME} from the project and edit it, or pass --config PATH.")
    config = _read(cfg_file)

    for section in config:
        if section not in SETTINGS_SECTIONS:
            raise ValueError(_misplaced(section, cfg_file))
    for section in sorted(SETTINGS_SECTIONS - {"machine"} - set(config)):
        raise ValueError(f"{cfg_file}: missing section [{section}]")
    machine = config.get("machine", {})
    if set(machine) - {"profile"}:
        raise ValueError(f"{cfg_file}: unknown key '{sorted(set(machine) - {'profile'})[0]}' in [machine] (valid: profile)")

    # printer config
    machine_file: Optional[Path] = None
    if profile_path:
        machine_file = Path(profile_path).expanduser()
    elif machine.get("profile"):
        machine_file = cfg_file.parent / Path(machine["profile"]).expanduser()  # relative to config
    if machine_file is None:
        raise ValueError(
            f"No printer profile set. Add\n    [machine]\n    profile = \"profiles/<printer>.toml\"\n to {cfg_file}, or pass --profile PATH.")
    if not machine_file.is_file():
        raise FileNotFoundError(f"Printer profile not found: {machine_file}")
    printer = _read(machine_file)
    for section in printer:
        if section not in PRINTER_SECTIONS:
            raise ValueError(_misplaced(section, machine_file))
    for section in sorted(PRINTER_SECTIONS - set(printer)):
        raise ValueError(f"{machine_file}: missing section [{section}]")

    printer_parts = {s: _build(SECTION_TYPES[s], printer[s], s, machine_file) for s in PRINTER_SECTIONS}
    built: Dict[str, Any] = {"printer": PrinterConfig(**printer_parts)}
    for section in SETTINGS_SECTIONS - {"machine"}:
        built[section] = _build(SECTION_TYPES[section], config[section], section, cfg_file)

    return ScribblerConfig(sources=[f"config: {cfg_file}", f"printer profile: {machine_file}"], **built)
