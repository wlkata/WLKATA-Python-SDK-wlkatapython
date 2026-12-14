"""Robot APIs against FakeTransport (no hardware)."""

import pytest

from tests.conftest import FakeTransport
from tests.samples import MIROBOT_IDLE, MIROMAX_IDLE, MS4220_IDLE
from wlkatapython import Harobot, MiroMax, Mirobot, MS4220, MT4


def test_mirobot_homing_and_status_wait_idle():
    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = Mirobot(transport=t, wait_idle=True)
    robot.connect("mock")
    robot.homing()
    assert any("$h8" in w for w in t.stream.written)
    assert any("o103" in w for w in t.stream.written)
    status = robot.get_status()
    assert status["state"] == "Idle"
    assert status["coordinate_X"] == 10.0
    assert any("?" in w for w in t.stream.written)
    assert robot.get_state() == "Idle"
    assert any("o103" in w for w in t.stream.written)


def test_mirobot_motion_skips_ok():
    """Mirobot family: motion temporarily skips wait_ok (auto_ok off still OK)."""
    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = Mirobot(transport=t, wait_idle=True)
    robot.connect("mock")
    t.stream.auto_ok = False
    robot.homing()
    assert any("$h8" in w for w in t.stream.written)
    robot.write_coordinate(0, 0, x=100)
    assert any("M20" in w and "X100" in w for w in t.stream.written)


def test_mirobot_write_coordinate_command_shape():
    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = Mirobot(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.write_coordinate(0, 0, x=220, y=0, z=100)
    last = t.stream.written[-1]
    assert "M20" in last
    assert "G90" in last
    assert "G00" in last
    assert "X220" in last
    assert "Z100" in last


def test_hold_terminal_rules():
    from wlkatapython import Mirobot, MiroMax, Harobot, MS4220

    assert Mirobot()._is_terminal_hold("Hold") is True
    assert Mirobot()._is_terminal_hold("Hold:0") is False
    assert Harobot()._is_terminal_hold("Hold") is True
    assert MS4220()._is_terminal_hold("Hold") is True
    assert MiroMax()._is_terminal_hold("Hold:0") is True
    assert MiroMax()._is_terminal_hold("Hold:1") is False
    assert MiroMax()._is_terminal_hold("Hold") is False


def test_miromax_write_delay_uses_seconds():
    t = FakeTransport(status_line=MIROMAX_IDLE)
    robot = MiroMax(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.write_delay(2)
    assert any("G04 P2" in w for w in t.stream.written)


def test_mt4_version_prefix_and_param_error(monkeypatch):
    from wlkatapython import E4, ParameterError, StatusError
    from wlkatapython.robots import base as robot_base

    assert MT4._version_prefix_b == "MT4"
    assert E4._version_prefix_b == "E4"

    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = MT4(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.get_status()
    try:
        robot.get_angle(99)
        assert False, "expected ParameterError"
    except ParameterError:
        pass

    monkeypatch.setattr(robot_base, "VERSION_QUERY_RETRIES", 1)
    monkeypatch.setattr(robot_base, "VERSION_POLL_S", 0)

    def _write_bad_version(data: bytes):
        text = data.decode("utf-8", errors="replace")
        t.stream.written.append(text)
        t.stream.feed("EXbox x")
        t.stream.feed("NotMT4")
        return len(data)

    t.stream.write = _write_bad_version
    try:
        robot.version()
        assert False, "expected StatusError"
    except StatusError:
        pass


def test_mirobot_run_file_once_and_loop():
    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = Mirobot(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.run_file("test", num=False)
    assert any("o111test" in w for w in t.stream.written)
    robot.run_file("test", num=True)
    assert any("o112test" in w for w in t.stream.written)


def test_mt4_inherits_reject_and_home_cmd():
    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = MT4(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.homing(mode=8)
    assert any("$h8" in w for w in t.stream.written)


def test_miromax_wait_ok_then_idle():
    t = FakeTransport(status_line=MIROMAX_IDLE)
    robot = MiroMax(transport=t, wait_idle=True)
    robot.connect("mock")
    robot.homing(mode=8)
    # MiroMax mode=8 -> $h; wait_ok consumes ok, then Idle via ?
    assert any(w.strip() in ("$h\r\n", "$h") or w.startswith("$h") for w in t.stream.written)
    assert robot.get_status()["state"] == "Idle"


def test_miromax_pump_suction_uses_m67():
    t = FakeTransport(status_line=MIROMAX_IDLE)
    robot = MiroMax(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.pump_suction(1, pin=10)
    assert any("M67" in w and "E10" in w for w in t.stream.written)


def test_harobot_cancel_o117():
    t = FakeTransport(status_line=MIROMAX_IDLE)
    robot = Harobot(transport=t, wait_idle=False)
    robot.connect("mock")
    robot.cancel()
    assert any("o117" in w for w in t.stream.written)


def test_mirobot_cancel_hold_then_idle(monkeypatch):
    """cancel(): Hold then Idle within grace succeeds."""
    from tests.samples import MIROBOT_IDLE
    from wlkatapython import Mirobot

    monkeypatch.setattr("wlkatapython.transport.base.POST_CMD_SETTLE_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.HOLD_GRACE_S", 2.0)

    hold_line = MIROBOT_IDLE.replace("<Idle,", "<Hold,")
    t = FakeTransport(status_line=hold_line)
    robot = Mirobot(transport=t, wait_idle=True)
    robot.connect("mock")

    calls = {"n": 0}
    orig_get_state = robot.get_state

    def _get_state():
        calls["n"] += 1
        if calls["n"] >= 3:
            t.stream.status_line = MIROBOT_IDLE
        return orig_get_state()

    robot.get_state = _get_state
    robot.cancel()  # should reach Idle without StatusError


def test_mirobot_cancel_hold_grace_timeout(monkeypatch):
    """cancel(): Hold past HOLD_GRACE_S raises StatusError."""
    from wlkatapython import Mirobot, StatusError

    monkeypatch.setattr("wlkatapython.transport.base.POST_CMD_SETTLE_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)
    # 0s grace: second Hold sample fails
    monkeypatch.setattr("wlkatapython.robots.base.HOLD_GRACE_S", 0)

    hold_line = MIROBOT_IDLE.replace("<Idle,", "<Hold,")
    t = FakeTransport(status_line=hold_line)
    robot = Mirobot(transport=t, wait_idle=True)
    robot.connect("mock")
    with pytest.raises(StatusError):
        robot.cancel()


def test_ms4220_move_and_status(monkeypatch):
    monkeypatch.setattr("wlkatapython.robots.ms4220.STATUS_POST_DELAY_S", 0)
    t = FakeTransport(status_line=MS4220_IDLE, address=10)
    motor = MS4220(transport=t, wait_idle=False)
    motor.connect("mock", 10, 38400)
    assert t.address == 10
    motor.move_speed(50)
    assert any("@10" in w and "G6" in w for w in t.stream.written)
    data = motor.get_status()
    assert data["state"] == "Idle"
    assert data["S1"] == 1
    assert motor.get_sensor("S1") == 1


def test_context_manager_closes():
    t = FakeTransport(status_line=MIROBOT_IDLE)
    with Mirobot(transport=t, wait_idle=False) as robot:
        robot.connect("mock")
        assert t.stream is not None
    assert t.stream is None
