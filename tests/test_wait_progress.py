"""Stall-timeout reset on pose progress; Mirobot o103 idle wait; move_speed."""

import pytest

from tests.conftest import FakeTransport
from tests.samples import MIROBOT_IDLE, MIROMAX_IDLE, MS4220_IDLE
from wlkatapython import Mirobot, MiroMax, MS4220, TimeoutError


def test_mirobot_o103_wait_until_idle(monkeypatch):
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_RUN_S", 0)

    run_line = MIROBOT_IDLE.replace("<Idle,", "<Run,")
    t = FakeTransport(status_line=run_line)
    robot = Mirobot(transport=t, wait_idle=True, idle_timeout_ms=500)
    robot.connect("mock")

    calls = {"n": 0}
    orig = robot.get_state

    def _state():
        calls["n"] += 1
        if calls["n"] >= 3:
            t.stream.status_line = MIROBOT_IDLE
        return orig()

    robot.get_state = _state
    assert robot.wait_until_idle(timeout_ms=500) is True
    assert any("o103" in w for w in t.stream.written)


def test_miromax_wait_until_idle_resets_on_angle_progress(monkeypatch):
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_RUN_S", 0)

    def _line(state, angle_x):
        return f"<{state}|Cartesian:10,20,30,0,0,0,0|Angle:{angle_x},2,3,4,5,6,7>"

    t = FakeTransport(status_line=_line("Run", 5.0))
    robot = MiroMax(transport=t, wait_idle=True, idle_timeout_ms=200)
    robot.connect("mock")

    angles = [5.0, 5.5, 6.0, 6.5]
    calls = {"i": 0}
    orig = robot.get_status

    def _status():
        i = min(calls["i"], len(angles) - 1)
        t.stream.status_line = _line("Run", angles[i])
        calls["i"] += 1
        if calls["i"] >= 4:
            t.stream.status_line = MIROMAX_IDLE
        return orig()

    robot.get_status = _status
    assert robot.wait_until_idle(timeout_ms=200) is True


def test_wait_until_idle_stall_timeout(monkeypatch):
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_RUN_S", 0)

    run_line = MIROBOT_IDLE.replace("<Idle,", "<Run,")
    t = FakeTransport(status_line=run_line)
    robot = Mirobot(transport=t, wait_idle=True)
    robot.connect("mock")
    with pytest.raises(TimeoutError):
        robot.wait_until_idle(timeout_ms=50)


def test_ms4220_move_speed_does_not_require_idle(monkeypatch):
    monkeypatch.setattr("wlkatapython.robots.ms4220.STATUS_POST_DELAY_S", 0)
    run_line = MS4220_IDLE.replace("<Idle,", "<Run,")
    t = FakeTransport(status_line=run_line, address=10)
    motor = MS4220(transport=t, wait_idle=True)
    motor.connect("mock", 10)
    motor.move_speed(40)
    assert any("G6" in w for w in t.stream.written)
