import pytest

from scribbler.classes.Drawing import Drawing
from scribbler.output.gcode import to_gcode
from scribbler.validation.bounds_validation import BoundsSafetyError, validate_bounds
from scribbler.validation.gcode_validation import GCodeSafetyError, validate_gcode

def test_gcode_uses_macros_and_no_extrusion(profile):
    text = to_gcode(Drawing([[(30, 30), (40, 40)]], "mm"), profile.printer)
    assert text.count("PEN_DOWN") == 1
    assert text.count("PEN_UP") == 1
    assert "PLOT_START" in text
    assert "PLOT_END" in text
    validate_gcode(text, profile.printer)

def test_safety_rejects_heating_and_extrusion(profile):
    with pytest.raises(GCodeSafetyError):
        validate_gcode("M104 S200\n", profile.printer)
    with pytest.raises(GCodeSafetyError):
        validate_gcode("G1 X10 Y10 E1.5\n", profile.printer)

def test_bounds_check(profile):
    with pytest.raises(BoundsSafetyError):
        validate_bounds(Drawing([[(0, 0), (500, 500)]], "mm"), profile.printer.area)
