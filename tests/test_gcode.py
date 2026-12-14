"""G-code table smoke tests (device families)."""

import pytest

from wlkatapython.gcode import get_gcode


def test_unknown_model_raises():
    with pytest.raises(KeyError):
        get_gcode("unknown-arm")


def test_mirobot_family_modes():
    mirobot = get_gcode("mirobot")
    mt4 = get_gcode("mt4")
    e4 = get_gcode("e4")
    assert mirobot["CoordMode"] == "M20"
    assert mirobot["AngleMode"] == "M21"
    assert mirobot["EndEffector"] == "M3"
    assert mt4 is e4 or mt4["zero"] == e4["zero"]
    assert mt4["HomeFallback"] == "$h"
    assert 8 in mt4["HomeModes"]


def test_miromax_harobot_family():
    miromax = get_gcode("miromax")
    harobot = get_gcode("harobot")
    assert miromax["CoordMode"] == ""
    assert miromax["AngleMode"] == ""
    assert miromax["AngleMotion"] == "G09"
    assert miromax["EndEffector"] == "M67"
    assert miromax["Home8"] == "$h"
    assert "Home8" not in harobot
    assert harobot["EndEffector"] == "M67"


def test_ms4220_stepper_codes():
    gc = get_gcode("ms4220")
    assert gc["HomeFallback"] == "$h"
    assert gc["continue"] == "G6"


def test_common_query_and_run_file():
    for model in ("miromax", "harobot", "ms4220", "mirobot", "mt4", "e4"):
        gc = get_gcode(model)
        assert gc["query"] == "?"
        assert gc["RunFile"] == "o111"
        assert gc["RunFileLoop"] == "o112"
    for model in ("mirobot", "mt4", "e4"):
        assert get_gcode(model)["query_state"] == "o103"
