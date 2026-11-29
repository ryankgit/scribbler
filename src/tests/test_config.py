from pathlib import Path

from scribbler.cli import build_parser, main
from scribbler.config.config import load_settings
from tests.conftest import config_text, printer_text

def _write(path: Path, text: str) -> str:
    path.write_text(text)
    return str(path)

def test_two_files_machine_path_is_relative_to_config(shapes_png, tmp_path, capsys):
    _write(tmp_path / "printer.toml", printer_text(min_x=0, max_x=100, min_y=0, max_y=100, margin=2))
    cfg = _write(tmp_path / "scribbler.toml", config_text(
        machine="printer.toml", defaults={"mode": "hatch"},
        output={"gcode_path": f"{tmp_path}/out/{{name}}_{{mode}}.gcode"}))

    rc = main([shapes_png, "--config", cfg])
    assert rc == 0, capsys.readouterr().err

    text = (tmp_path / "out" / "shapes_hatch.gcode").read_text()
    xs = [float(t[1:]) for line in text.splitlines() if line.startswith("G1")
        for t in line.split() if t.startswith("X")]
    assert max(xs) <= 100       # area came from the printer profile
    assert min(xs) >= 0         # area came from the printer profile

def test_cli_overrides_config_values(shapes_png, printer, tmp_path):
    cfg = _write(tmp_path / "s.toml", config_text(
        machine=printer, defaults={"mode": "hatch"},
        output={"gcode_path": f"{tmp_path}/out/{{name}}_{{mode}}.gcode"}))
    assert main([shapes_png, "--config", cfg, "--mode", "edges"]) == 0
    assert (tmp_path / "out" / "shapes_edges.gcode").exists()
    assert not (tmp_path / "out" / "shapes_hatch.gcode").exists()

def test_profile_flag_beats_machine_section(tmp_path):
    _write(tmp_path / "a.toml", printer_text(max_x=111))
    _write(tmp_path / "b.toml", printer_text(max_x=222))
    cfg = _write(tmp_path / "s.toml", config_text(machine="a.toml"))
    assert load_settings(cfg).printer.area.max_x == 111
    assert load_settings(cfg, str(tmp_path / "b.toml")).printer.area.max_x == 222

def test_invert_flag_is_tristate():
    p = build_parser()
    assert p.parse_args(["x.png"]).invert is None
    assert p.parse_args(["x.png", "--invert"]).invert is True
    assert p.parse_args(["x.png", "--no-invert"]).invert is False

def test_no_config_is_a_clear_error(shapes_png, capsys):
    assert main([shapes_png]) == 2
    assert "No config/scribbler.toml found" in capsys.readouterr().err

def test_config_must_be_complete(shapes_png, printer, tmp_path, capsys):
    full = config_text(machine=printer)
    no_key = _write(tmp_path / "a.toml", full.replace("min_segment_mm = 0.2\n", ""))
    assert main([shapes_png, "--config", no_key]) == 2
    assert "[simplify] is missing: min_segment_mm" in capsys.readouterr().err

    no_section = _write(tmp_path / "b.toml", full.replace("[optimize]\nmerge_tolerance_mm = 0.3\n", ""))
    assert main([shapes_png, "--config", no_section]) == 2
    assert "missing section [optimize]" in capsys.readouterr().err

def test_no_printer_profile_is_a_clear_error(shapes_png, tmp_path, capsys):
    cfg = _write(tmp_path / "s.toml", config_text())          # no [machine]
    assert main([shapes_png, "--config", cfg]) == 2
    assert "No printer profile set" in capsys.readouterr().err

def test_printer_profile_must_be_complete(shapes_png, config, tmp_path, capsys):
    rest = printer_text().split("[feed]")[1]            # complete [feed] and [macros]
    bad = _write(tmp_path / "p.toml", "[area]\nmin_x = 0\nmax_x = 10\n\n[feed]" + rest)
    assert main([shapes_png, "--config", config, "--profile", bad]) == 2
    err = capsys.readouterr().err
    assert "[area] is missing" in err 
    assert "min_y" in err 
    assert "margin" in err

    no_feed = _write(tmp_path / "q.toml", printer_text().split("[feed]")[0] + "[macros]\nstart='a'\nend='b'\npen_up='c'\npen_down='d'\n")
    assert main([shapes_png, "--config", config, "--profile", no_feed]) == 2
    assert "missing section [feed]" in capsys.readouterr().err

def test_settings_in_printer_profile_are_rejected(shapes_png, config, tmp_path, capsys):
    bad = _write(tmp_path / "printer2.toml", printer_text() + "\n[output]\ngcode_path = 'x'\n")
    assert main([shapes_png, "--config", config, "--profile", bad]) == 2
    assert "belongs in the scribbler config" in capsys.readouterr().err

def test_printer_values_in_config_are_rejected(shapes_png, printer, tmp_path, capsys):
    bad = _write(tmp_path / "s.toml", config_text(machine=printer) + "\n[area]\nmax_x = 50\n")
    assert main([shapes_png, "--config", bad]) == 2
    assert "belongs in the printer profile" in capsys.readouterr().err

def test_unknown_key_and_missing_files_are_clear_errors(shapes_png, printer, tmp_path, capsys):
    bad = _write(tmp_path / "s.toml", config_text(machine=printer, defaults={"modee": "hatch"}))
    assert main([shapes_png, "--config", bad]) == 2
    assert "unknown key 'modee'" in capsys.readouterr().err
    assert main([shapes_png, "--config", str(tmp_path / "nope.toml")]) == 2
    assert "not found" in capsys.readouterr().err

def test_shipped_example_files_load():
    root = Path(__file__).resolve().parents[2]
    s = load_settings(str(root / "config/scribbler.toml"))
    assert s.printer.macros.start == "PLOT_START" 
    assert s.printer.area.max_x == 220
    assert s.defaults.mode == "hatch" 
    assert s.defaults.canny == (60, 160)
    assert s.output.gcode_path == "output/gcode/{name}_{mode}_{time}.gcode"
