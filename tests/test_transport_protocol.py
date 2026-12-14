"""Transport line protocol without hardware."""

import pytest

from tests.conftest import FakeStream, FakeTransport
from tests.samples import MIROMAX_IDLE
from wlkatapython.exceptions import ProtocolError, TimeoutError, TransportError


def test_send_msg_requires_stream():
    t = FakeTransport()
    with pytest.raises(TransportError):
        t.send_msg("?")


def test_send_msg_uart_no_address_prefix():
    t = FakeTransport(address=-1)
    t.connect("mock")
    t.send_msg("$h8")
    assert t.stream.written[-1] == "$h8\r\n"


def test_send_msg_rs485_address_prefix():
    t = FakeTransport(address=3)
    t.connect("mock", 3)
    t.send_msg("$h8")
    assert t.stream.written[-1] == "@3$h8\r\n"


def test_wait_ok_success():
    t = FakeTransport()
    t.connect("mock")
    t.stream.feed("ok")
    assert t.wait_ok(timeout_ms=200) is True


def test_wait_ok_timeout():
    t = FakeTransport()
    t.connect("mock")
    t.stream.auto_ok = False
    with pytest.raises(TimeoutError):
        t.wait_ok(timeout_ms=50)


def test_protocol_error_on_firmware_code():
    t = FakeTransport()
    t.connect("mock")
    t.stream.feed("E100")
    with pytest.raises(ProtocolError) as exc:
        t.read_message()
    assert "E100" in str(exc.value)


def test_drain_rx_raises_on_error_before_write():
    """Stale error in cache: raise and do not send the new command."""
    t = FakeTransport()
    t.connect("mock")
    t.stream.auto_ok = False
    t.stream.feed("error")
    before = list(t.stream.written)
    with pytest.raises(ProtocolError):
        t.send_msg("$h8")
    assert t.stream.written == before


def test_protocol_error_not_sticky():
    """After ProtocolError, the next send is allowed (no sticky latch)."""
    t = FakeTransport()
    t.connect("mock")
    t.stream.auto_ok = False
    t.stream.feed("error")
    with pytest.raises(ProtocolError):
        t.drain_rx()
    t.send_msg("$h8")
    assert any("$h8" in w for w in t.stream.written)


def test_poll_for_error_raises_immediately(monkeypatch):
    monkeypatch.setattr("wlkatapython.transport.base.POST_CMD_SETTLE_S", 0.2)
    monkeypatch.setattr("wlkatapython.transport.base.POLL_INTERVAL_S", 0)

    t = FakeTransport()
    t.connect("mock")
    t.stream.auto_ok = False
    t.stream.feed("error")
    with pytest.raises(ProtocolError):
        t.poll_for_error()


def test_poll_for_error_timeout_ok(monkeypatch):
    monkeypatch.setattr("wlkatapython.transport.base.POST_CMD_SETTLE_S", 0)
    monkeypatch.setattr("wlkatapython.transport.base.POLL_INTERVAL_S", 0)

    t = FakeTransport()
    t.connect("mock")
    t.stream.auto_ok = False
    t.poll_for_error()  # no error in window → success


def test_mirobot_run_file_error_stops(monkeypatch):
    from tests.samples import MIROBOT_IDLE
    from wlkatapython import Mirobot

    monkeypatch.setattr("wlkatapython.transport.base.POST_CMD_SETTLE_S", 0)
    monkeypatch.setattr("wlkatapython.transport.base.POLL_INTERVAL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)

    t = FakeTransport(status_line=MIROBOT_IDLE)
    robot = Mirobot(transport=t, wait_idle=True)
    robot.connect("mock")

    def _write(data: bytes):
        text = data.decode("utf-8", errors="replace")
        t.stream.written.append(text)
        if "o111" in text:
            t.stream.feed("error")
        return len(data)

    t.stream.write = _write
    with pytest.raises(ProtocolError):
        robot.run_file("missing")
    # non-sticky: next command may proceed
    robot.send_msg("?")


def test_classify_ok_variants():
    t = FakeTransport()
    assert t._classify_message("ok")[0] == "ok"
    assert t._classify_message("OK")[0] == "ok"
    assert t._classify_message("okok")[0] == "ok"
    assert t._classify_message("<Idle>")[0] == "other"


def test_fake_stream_query_returns_status():
    stream = FakeStream(status_line=MIROMAX_IDLE)
    stream.write(b"?\r\n")
    line = stream.readline().decode().strip()
    assert line.startswith("<Idle")

    # Mirobot FakeStream: "?" → full pose; o103 → State,... + ok
    from tests.samples import MIROBOT_IDLE

    stream2 = FakeStream(status_line=MIROBOT_IDLE)
    stream2.write(b"?\r\n")
    assert stream2.readline().decode().strip().startswith("<Idle")
    stream2.write(b"o103\r\n")
    assert stream2.readline().decode().strip() == "State,Idle,1"
    assert stream2.readline().decode().strip() == "ok"
