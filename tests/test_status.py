"""Status line parsers."""

from tests.samples import (
    HAROBOT_IDLE,
    MIROBOT_IDLE,
    MIROBOT_STATE_IDLE,
    MIROBOT_STATE_RUN,
    MIROMAX_IDLE,
    MS4220_IDLE,
)
from wlkatapython.status import (
    extract_state_name,
    parse_ms4220_status,
    parse_o103_status,
    parse_status,
)


def test_parse_mirobot_o103():
    data = parse_o103_status(MIROBOT_STATE_IDLE, include_io=True)
    assert data is not None
    assert data["state"] == "Idle"
    assert data["mode"] == 1.0
    run = parse_status(MIROBOT_STATE_RUN, include_io=True)
    assert run["state"] == "Run"
    assert run["mode"] == 4.0


def test_parse_mirobot_full_pose():
    data = parse_status(MIROBOT_IDLE, include_io=True)
    assert data is not None
    assert data["state"] == "Idle"
    assert data["coordinate_X"] == 10.0
    assert data["angle_A"] == 1.0
    assert data["pump"] == 0.0


def test_parse_miromax_pipe():
    data = parse_status(MIROMAX_IDLE)
    assert data is not None
    assert data["state"] == "Idle"
    assert data["coordinate_Y"] == 20.0
    assert data["angle_Z"] == 3.0


def test_parse_harobot_comma():
    data = parse_status(HAROBOT_IDLE)
    assert data is not None
    assert data["state"] == "Idle"
    assert data["coordinate_Z"] == 30.0


def test_parse_ms4220():
    data = parse_ms4220_status(MS4220_IDLE)
    assert data == {
        "state": "Idle",
        "WPos": 12.5,
        "S0": 0,
        "S1": 1,
        "S2": 0,
    }


def test_parse_invalid_returns_none():
    assert parse_status("<Idle>") is None
    assert parse_ms4220_status("<Idle>") is None


def test_extract_state_name():
    assert extract_state_name(MIROBOT_IDLE) == "Idle"
    assert extract_state_name(MIROBOT_STATE_IDLE) == "Idle"
    assert (
        extract_state_name("<Hold:0|Cartesian:1,2,3,4,5,6|Angle:1,2,3,4,5,6>")
        == "Hold:0"
    )
    assert extract_state_name("") is None
