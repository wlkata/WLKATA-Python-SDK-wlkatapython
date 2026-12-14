"""Shared-bus transaction, half-line buffer, dead WiFi stream, API guards."""

import threading

import pytest

from tests.conftest import FakeTransport
from tests.samples import MIROBOT_IDLE
from wlkatapython import Mirobot, ParameterError
from wlkatapython.gcode import get_gcode
from wlkatapython.transport.base import LineBufferStream, SocketLineStream


def test_line_buffer_keeps_partial_line_on_timeout(monkeypatch):
    monkeypatch.setattr(
        "wlkatapython.transport.base.LINE_BUFFER_READ_TIMEOUT_S", 0.05
    )
    monkeypatch.setattr("wlkatapython.transport.base.POLL_INTERVAL_S", 0)
    stream = LineBufferStream()
    stream.feed(b"<Idle,partial")
    assert stream.readline() == b""
    assert stream.in_waiting > 0
    stream.feed(b">\n")
    assert stream.readline() == b"<Idle,partial>\n"


def test_transaction_serializes_shared_lock():
    t1 = FakeTransport(status_line=MIROBOT_IDLE, address=1)
    t2 = FakeTransport(status_line=MIROBOT_IDLE, address=2)
    t1.connect("mock-a", 1)
    t2.connect("mock-b", 2)
    lock = threading.RLock()
    t1._io_lock = lock
    t2._io_lock = lock
    order = []

    def _worker(transport, label):
        with transport.transaction():
            order.append(f"{label}-enter")
            transport.send_msg("?")
            order.append(f"{label}-exit")

    threads = [
        threading.Thread(target=_worker, args=(t1, "a")),
        threading.Thread(target=_worker, args=(t2, "b")),
    ]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    # Nested critical sections must not interleave enter/exit pairs
    assert order in (
        ["a-enter", "a-exit", "b-enter", "b-exit"],
        ["b-enter", "b-exit", "a-enter", "a-exit"],
    )


def test_robot_getattr_blocks_flush_input():
    robot = Mirobot(transport=FakeTransport(), wait_idle=False)
    robot.connect("mock")
    with pytest.raises(AttributeError):
        _ = robot.flushInput


def test_get_gcode_returns_isolated_copy():
    a = get_gcode("mt4")
    b = get_gcode("e4")
    a["Fast"] = "G99"
    assert b["Fast"] != "G99"
    assert get_gcode("mt4")["Fast"] == "G00"


def test_socket_stream_marks_dead_on_close():
    import socket

    s1, s2 = socket.socketpair()
    try:
        stream = SocketLineStream(s1)
        assert stream.alive is True
        stream.close()
        assert stream.alive is False
        with pytest.raises(Exception):
            stream.write(b"x\n")
    finally:
        s2.close()
