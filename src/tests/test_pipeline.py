import pytest

from scribbler.cli import main

@pytest.mark.parametrize("mode", ["edges", "hatch"])
def test_end_to_end(shapes_png, config, tmp_path, mode, capsys):
    out = tmp_path / f"{mode}.gcode"
    rc = main([shapes_png, "--config", config, "--mode", mode])
    assert rc == 0, capsys.readouterr().err

    text = out.read_text()
    moves = [l for l in text.splitlines() if l.startswith(("G0", "G1"))]
    assert "PLOT_START" in text
    assert "PEN_DOWN" in text
    assert moves
    assert not any(" E" in l for l in moves)
