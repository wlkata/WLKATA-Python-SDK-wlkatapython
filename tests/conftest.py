"""Shared fixtures: fake stream/transport and fast protocol timings."""

from __future__ import annotations

import pytest

from tests.samples import MIROBOT_IDLE
from wlkatapython.transport.base import TransportBase


class FakeStream:
    """Minimal pyserial-like stream for TransportBase."""

    def __init__(self, status_line=MIROBOT_IDLE, auto_ok=True):
        self.status_line = status_line
        self.auto_ok = auto_ok
        self.written = []
        self._rx = []

    @property
    def in_waiting(self):
        return sum(len(x) for x in self._rx)

    def feed(self, text):
        if isinstance(text, bytes):
            raw = text if text.endswith(b"\n") else text + b"\n"
        else:
            raw = (text if text.endswith("\n") else text + "\n").encode("utf-8")
        self._rx.append(raw)

    def write(self, data: bytes):
        text = data.decode("utf-8", errors="replace")
        self.written.append(text)
        body = text.strip()
        if body.startswith("@"):
            i = 1
            while i < len(body) and body[i].isdigit():
                i += 1
            body = body[i:]
        # Mirobot-family status: o103 → State,... then ok
        if body == "o103" or body.endswith("o103"):
            line = self.status_line
            if line.startswith("<") and "," in line:
                # Allow legacy "<Idle,..." fixtures in older tests
                name = line[1:].split(",", 1)[0]
                line = f"State,{name},1"
            self.feed(line)
            if self.auto_ok:
                self.feed("ok")
        elif body == "?" or body.endswith("?"):
            self.feed(self.status_line)
        elif self.auto_ok:
            self.feed("ok")
        return len(data)

    def readline(self):
        if not self._rx:
            return b""
        return self._rx.pop(0)

    def flushInput(self):
        self._rx.clear()

    def flushOutput(self):
        pass

    def close(self):
        self._rx.clear()


class FakeTransport(TransportBase):
    """In-memory transport for unit / smoke tests (no hardware)."""

    def __init__(self, status_line=MIROBOT_IDLE, address=-1):
        super().__init__()
        self._status_line = status_line
        self._default_address = address
        self.send_post_delay = 0
        self.set_send_delay(0)

    def connect(self, conn, address=None, *args, device=None, **kwargs):
        """Accept UART/RS485/Wifi-style extra args; only address is used."""
        if address is None:
            address = self._default_address
        self.stream = FakeStream(status_line=self._status_line)
        self._bind_context(str(conn), int(address), device=device)


@pytest.fixture(autouse=True)
def _fast_protocol(monkeypatch):
    """Zero out sleeps so mock motion waits stay fast."""
    monkeypatch.setattr("wlkatapython.transport.base.SEND_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.transport.base.STATUS_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.transport.base.POLL_INTERVAL_S", 0)
    monkeypatch.setattr("wlkatapython.transport.base.OK_RETRY_INTERVAL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_POST_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.IDLE_POLL_RUN_S", 0)
    monkeypatch.setattr("wlkatapython.robots.base.STATUS_RETRY_DELAY_S", 0)
    monkeypatch.setattr("wlkatapython.robots.ms4220.STATUS_POST_DELAY_S", 0)


@pytest.fixture
def fake_transport():
    return FakeTransport()
