"""Shared transport base for UART / RS485 / WiFi / Bluetooth.
UART / RS485 / WiFi

Shared: line protocol, @address (RS485), ok wait, error parse, logging.
Subclasses provide a pyserial-like stream (write / readline / in_waiting / flush*).
"""

import logging
import re
import select
import socket
import threading
import time
from contextlib import contextmanager, nullcontext

from wlkatapython.exceptions import ProtocolError, TimeoutError, TransportError
from wlkatapython.log import (
    _UART_LOGGER_NAME,
    _DeviceLoggerAdapter,
    ensure_handler,
)

# ---------------------------------------------------------------------------
# Protocol timing constants
# ---------------------------------------------------------------------------
OK_TIMEOUT_MS = 30000              # wait for device "ok" (ms)
READ_LINE_TIMEOUT_MS = 1000        # single-line read timeout (ms)
# Stall window while waiting for Idle: resets when angles/pose still change
IDLE_TIMEOUT_MS = 30000
LINE_BUFFER_READ_TIMEOUT_S = 2.0   # WiFi/BLE readline block (s) / WiFi
POLL_INTERVAL_S = 0.01             # short poll when idle (s)
OK_RETRY_INTERVAL_S = 0.1          # retry after non-ok line (s)
SEND_POST_DELAY_S = 0.1            # post-send delay UART (s)
BLE_SEND_POST_DELAY_S = 0.02       # post-send delay BLE (s)
BAUD_BITS_PER_BYTE = 10            # serial frame bits per byte (8N1)
IDLE_POLL_RUN_S = 0.3              # poll interval when Run/Home (s) / Run
IDLE_POLL_S = 0.1                  # poll interval for other non-Idle states (s)
RESTART_SETTLE_S = 3.0             # settle delay after restart command (s)
STATUS_POST_DELAY_S = 0.1          # brief delay after successful get_status (s)
VERSION_QUERY_RETRIES = 5          # max version() read attempts
VERSION_POLL_S = 0.1               # delay between version() reads (s)
IDLE_READ_RETRIES = 3              # transient status/timeout retries while polling Idle
STATUS_QUERY_RETRIES = 3           # max status ("?") query attempts
STATUS_RETRY_DELAY_S = 0.1         # delay between status query retries (s)
# Mirobot-family: short settle after send before Idle poll (no ok wait)
POST_CMD_SETTLE_S = 0.3
# Hold→Idle grace after cancel / terminal Hold (seconds)
HOLD_GRACE_S = 5.0
# Axis/pose change threshold to treat motion as still progressing
PROGRESS_EPS = 0.05
# Backward-compatible alias
POST_CMD_ERROR_POLL_MS = int(POST_CMD_SETTLE_S * 1000)


class LineBufferStream:
    """Duck-typed stream compatible with pyserial used by robot APIs.

    Used by WiFi / Bluetooth so robot code can call ``flushInput()`` / ``readline()`` unchanged.
    """

    def __init__(self):
        self._buf = bytearray()
        self._lock = threading.Lock()
        self._dead = False

    def feed(self, data: bytes):
        if not data:
            return
        with self._lock:
            self._buf.extend(data)

    @property
    def in_waiting(self):
        with self._lock:
            return len(self._buf)

    @property
    def alive(self):
        """False after the reader marks the link dead or ``close()``."""
        return not self._dead

    def mark_dead(self):
        """Mark the stream unusable (reader exit / disconnect)."""
        self._dead = True

    def readline(self):
        """Block briefly until a full line (``\\n``) is available.

        On timeout, return ``b""`` and **keep** any partial bytes in the buffer
        so a later call can complete the line. Incomplete lines are only
        discarded when the stream is already marked dead.
        """
        deadline = time.time() + LINE_BUFFER_READ_TIMEOUT_S
        while time.time() < deadline:
            if self._dead:
                break
            with self._lock:
                idx = self._buf.find(b"\n")
                if idx >= 0:
                    line = bytes(self._buf[: idx + 1])
                    del self._buf[: idx + 1]
                    return line
            time.sleep(POLL_INTERVAL_S)
        if self._dead:
            with self._lock:
                if self._buf:
                    line = bytes(self._buf)
                    self._buf.clear()
                    return line
        return b""

    def write(self, data: bytes):
        raise NotImplementedError

    def flushInput(self):
        with self._lock:
            self._buf.clear()

    def flushOutput(self):
        pass

    def close(self):
        self._dead = True


class SocketLineStream(LineBufferStream):
    """TCP socket backed line stream"""

    def __init__(self, sock: socket.socket):
        super().__init__()
        self._sock = sock
        self._sock.setblocking(False)
        self._closed = False
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self):
        while not self._closed:
            try:
                ready, _, _ = select.select([self._sock], [], [], 0.1)
                if not ready:
                    continue
                data = self._sock.recv(4096)
                if not data:
                    break
                self.feed(data)
            except (OSError, ValueError):
                break
        self.mark_dead()

    def write(self, data: bytes):
        if self._dead or self._closed:
            raise TransportError("WiFi link is closed")
        view = memoryview(data)
        total = 0
        deadline = time.time() + 5.0
        while total < len(data):
            if time.time() >= deadline:
                self.mark_dead()
                raise TransportError("WiFi write timed out")
            try:
                sent = self._sock.send(view[total:])
                if sent == 0:
                    self.mark_dead()
                    raise TransportError("WiFi write failed: connection closed")
                total += sent
            except BlockingIOError:
                time.sleep(POLL_INTERVAL_S)
            except OSError as exc:
                self.mark_dead()
                raise TransportError(f"WiFi write failed: {exc}") from exc

    def close(self):
        self._closed = True
        self.mark_dead()
        try:
            self._sock.close()
        except OSError:
            pass


class TransportBase:
    """Protocol-level transport shared by UART / RS485 / WiFi / Bluetooth.
    UART / RS485 / WiFi
    """

    # Subclasses override for transport name in logs (uart/rs485/wifi/bluetooth)
    _logger_name = _UART_LOGGER_NAME

    def __init__(self):
        """Create transport protocol helper.

        I/O debug is enabled from the robot via ``debug=True`` / ``set_debug``.
        """
        self._debug = False
        self.address = -1
        self.stream = None
        self.send_post_delay = SEND_POST_DELAY_S
        # Explicit post-send delay override (None = auto)
        self._send_delay = None
        # Serializes drain/write/read; shared RS485/WiFi replace with a shared lock
        self._io_lock = threading.RLock()
        # Overridable protocol timeouts
        self.ok_timeout_ms = OK_TIMEOUT_MS
        self.read_line_timeout_ms = READ_LINE_TIMEOUT_MS
        self._log_context = {
            "device": self.__class__.__name__,
            "port": "-",
            "address": "-",
        }
        self._logger = _DeviceLoggerAdapter(
            logging.getLogger(self._logger_name),
            self._log_context,
        )

    def _raise_protocol_fault(self, payload):
        """Log and raise ``ProtocolError`` (prefer raising outside I/O locks)."""
        text = "" if payload is None else str(payload)
        ensure_handler(self._logger, logging.ERROR)
        self._logger.error("Protocol error: %s", text)
        raise ProtocolError(text)

    def _io_guard(self):
        """Lock for wire I/O (no-op if lock missing)."""
        lock = getattr(self, "_io_lock", None)
        return lock if lock is not None else nullcontext()

    @contextmanager
    def transaction(self):
        """Hold the shared I/O lock for one command/response exchange.

        Use around ``send_msg`` + ``wait_ok`` / ``poll_for_error`` / status
        read so another robot on the same RS485/WiFi link cannot interleave.
        Nested use is safe (``RLock``).
        """
        with self._io_guard():
            yield self

    def _ensure_stream(self):
        """Raise ``TransportError`` when the link is missing or marked dead."""
        if self.stream is None:
            raise TransportError("Transport not initialized")
        alive = getattr(self.stream, "alive", None)
        if alive is False:
            raise TransportError("Transport link is closed")

    def connect(self, conn, address=-1, *, device=None):
        """Bind connection target and bus address.

        Subclasses open the physical link. ``address == -1`` omits ``@`` prefix;
        ``address >= 0`` prefixes commands with ``@address`` (RS485 style).

        Parameters
        ----------
        conn : any
            Connection target (port, socket, BLE name, ...).
        address : int, optional
            Bus address, default -1.
        device : str, optional
            Label for log context (keyword-only).

        Returns
        -------
        None
        """
        raise NotImplementedError

    def close(self):
        """Release the underlying stream (serial / TCP / BLE).

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        if self.stream is not None:
            closer = getattr(self.stream, "close", None)
            if callable(closer):
                try:
                    closer()
                except Exception:
                    pass
        self.stream = None

    def set_send_delay(self, seconds):
        """Override the post-send delay (seconds); ``None`` restores auto.

        Auto mode derives a baudrate-aware floor for serial links so slow baud
        rates are not under-waited, while batch commands can set a small value
        (use ``0`` to disable the sleep entirely).

        Parameters
        ----------
        seconds : float or None
            New delay in seconds; ``None`` for auto.

        Returns
        -------
        None
        """
        self._send_delay = None if seconds is None else max(0.0, float(seconds))

    def _post_send_delay(self, data_len):
        """Resolve post-send delay for a payload of ``data_len`` bytes.

        Explicit override wins; else ``max(base, wire time)`` when a baudrate is
        known; else the transport base delay.
        """
        if self._send_delay is not None:
            return self._send_delay
        baud = getattr(self, "baudrate", None)
        if baud:
            wire_s = data_len * BAUD_BITS_PER_BYTE / float(baud)
            return max(self.send_post_delay, wire_s)
        return self.send_post_delay

    def set_debug(self, flag):
        """Enable or disable DEBUG I/O logging.

        Parameters
        ----------
        flag : bool
            True to log read/write at DEBUG.

        Returns
        -------
        None
        """
        self._debug = flag
        if flag:
            self._enable_debug_log()

    def _enable_debug_log(self):
        ensure_handler(self._logger, logging.DEBUG)

    def _log_io(self, direction, data):
        if self._debug:
            # Strip wire terminators so "\r\n" does not insert a blank console line
            text = "" if data is None else str(data).rstrip("\r\n")
            self._logger.debug("IO %s: %s", direction, text)

    def _log_status(self, status):
        ensure_handler(self._logger, logging.WARNING)
        self._logger.warning("Robot status: %s", status)

    def _bind_context(self, port, address, device=None):
        self.address = address
        self._log_context["device"] = device or self.__class__.__name__
        self._log_context["port"] = port
        self._log_context["address"] = address
        self._logger.info(
            "Connected on %s (addr=%s)",
            self._log_context["port"],
            address,
        )

    def set_address(self, address):
        """Change bus address without reconnecting.

        Parameters
        ----------
        address : int
            -1 for no ``@`` prefix; >=0 for ``@address`` prefix.

        Returns
        -------
        None
        """
        self.address = address
        self._log_context["address"] = address

    def wait_ok(self, timeout_ms=None):
        """Wait until a line classified as ok is received.

        Empty data keeps polling; other non-ok lines (e.g. Info,...) are ignored.
        Firmware ``error`` lines raise ``ProtocolError`` via ``read_message``.

        Parameters
        ----------
        timeout_ms : int, optional
            Timeout in milliseconds; default ``self.ok_timeout_ms``.

        Returns
        -------
        bool
            True when ``ok`` is received.
        """
        if timeout_ms is None:
            timeout_ms = self.ok_timeout_ms
        deadline = time.time() + timeout_ms / 1000.0
        while time.time() < deadline:
            mess2 = self.read_message()
            if mess2 == "ok":
                return True
            elif mess2 is None:
                time.sleep(POLL_INTERVAL_S)
            else:
                # Other lines (status/Info): ignore, keep waiting for ok
                time.sleep(OK_RETRY_INTERVAL_S)
        raise TimeoutError("Timeout waiting for ok")

    def _drain_rx_buffer(self, max_lines=64):
        """Drain RX cache: ``error`` raises; ``ok`` / status / other discarded.

        Call before a new write (or before ``?``) so stale replies are not
        attributed to the next command.
        """
        if self.stream is None:
            return
        for _ in range(max(1, int(max_lines))):
            kind = None
            payload = None
            with self._io_guard():
                try:
                    waiting = self.stream.in_waiting
                except Exception:
                    return
                if not waiting:
                    return
                raw = self.stream.readline()
                if isinstance(raw, bytes):
                    line = raw.decode("utf-8", errors="replace").strip()
                else:
                    line = str(raw).strip()
                self._log_io("read", line)
                kind, payload = self._classify_message(line)
            if kind == "error":
                self._raise_protocol_fault(payload)
            # ok / empty / other: discard and continue

    def drain_rx(self, max_lines=64):
        """Public alias for ``_drain_rx_buffer`` (clear cache; raise on ``error``)."""
        self._drain_rx_buffer(max_lines=max_lines)

    def poll_for_error(self, timeout_s=None):
        """Poll RX for up to ``timeout_s``; raise immediately on firmware ``error``.

        Used by Mirobot-family after ``send_msg`` (no ok wait): keeps reading
        until the window ends. ``ok`` / status / other lines are discarded.
        Timeout without ``error`` is success (caller may then poll Idle).

        Parameters
        ----------
        timeout_s : float, optional
            Poll window in seconds; default ``POST_CMD_SETTLE_S``.

        Returns
        -------
        None
        """
        if timeout_s is None:
            timeout_s = POST_CMD_SETTLE_S
        deadline = time.time() + max(0.0, float(timeout_s))
        while time.time() < deadline:
            mess = self.read_message()
            if mess is None:
                time.sleep(POLL_INTERVAL_S)
                continue
            # ok / other: discard; error already raised inside read_message
        # Window ended with no error — OK for Mirobot path

    def _read_line(self, timeout_ms=None):
        if timeout_ms is None:
            timeout_ms = self.read_line_timeout_ms
        deadline = time.time() + timeout_ms / 1000.0
        while time.time() < deadline:
            line = self.read_message()
            if line is not None:
                return line
            time.sleep(POLL_INTERVAL_S)
        return None

    def _read_status_line(self, timeout_ms=None):
        if timeout_ms is None:
            timeout_ms = self.read_line_timeout_ms
        deadline = time.time() + timeout_ms / 1000.0
        while time.time() < deadline:
            line = self.read_message()
            if line is None:
                time.sleep(POLL_INTERVAL_S)
            elif line.startswith("<") and line.endswith(">"):
                return line
            else:
                # Non-status lines (ok/Info): ignore
                time.sleep(OK_RETRY_INTERVAL_S)
        return None

    def _raise_get_status_error(self, message, line=None):
        from wlkatapython.exceptions import StatusError

        ensure_handler(self._logger, logging.ERROR)
        if line is None:
            self._logger.error("get_status: %s", message)
            raise StatusError(f"get_status: {message}")
        self._logger.error("get_status: %s: %r", message, line)
        raise StatusError(f"get_status: {message}: {line}")

    def _classify_message(self, mess):
        """Classify a received line for protocol handling.

        Returns (kind, payload)
        - ``("ok", "ok")``：success (``ok`` / ``okok`` etc.)
        - ``("error", text)``：error code or contains error
        - ``("empty", "")``：empty line
        - ``("other", text)``：status etc., ignore
        """
        text = "" if mess is None else str(mess).strip()
        if not text:
            return "empty", ""

        codes = (
            "E100", "E101", "E102", "E103", "E104", "E105", "E106", "E107",
            "E108", "E109", "E110", "E111", "E112", "E113", "E114", "E115",
            "E116", "E117", "E118",
            "A100", "A101", "A102", "A103", "A104", "A105", "A106",
        )
        upper = text.upper()
        for code in codes:
            if code in upper:
                return "error", text
        # Whole-word "error" only (avoid SyntaxError etc.)
        if re.search(r"\berror\b", text, flags=re.IGNORECASE):
            return "error", text

        # Lines of only "ok" tokens (ok/OK/okok) count as success
        compact = "".join(text.lower().split())
        if compact == "ok" or (
            "ok" in compact and compact.replace("ok", "") == ""
        ):
            return "ok", "ok"

        return "other", text

    def read_message(self):
        """Read one line; raise on protocol errors. Return None if no data.

        Parameters
        ----------
        None

        Returns
        -------
        str or None
            ``ok``, status/other text, or None when no data.
        """
        self._ensure_stream()
        # Classify under the lock; raise ProtocolError only AFTER releasing it so a
        # context-manager __exit__ cannot suppress the fault.
        kind = None
        payload = None
        with self._io_guard():
            self.line = " "
            if self.stream.in_waiting > 0:
                raw = self.stream.readline()
                if isinstance(raw, bytes):
                    self.line = raw.decode("utf-8", errors="replace").strip()
                else:
                    self.line = str(raw).strip()
                self._log_io("read", self.line)
                kind, payload = self._classify_message(self.line)
            else:
                alive = getattr(self.stream, "alive", True)
                if alive is False:
                    raise TransportError("Transport link is closed")
                return None
        if kind == "ok":
            return "ok"
        if kind == "error":
            self._raise_protocol_fault(payload)
        if kind == "empty":
            ensure_handler(self._logger, logging.WARNING)
            self._logger.warning("Empty message received")
            return None
        return payload

    def drain_pending(self, max_lines=64):
        """Alias for ``_drain_rx_buffer`` (discard stale lines; raise on ``error``)."""
        self._drain_rx_buffer(max_lines=max_lines)

    def send_msg(self, string):
        """Send command. If address != -1, prefix RS485 ``@address``.

        State machine: drain RX (error raises, else discard) → write
        (I/O failure → ``TransportError``) → post-send delay.

        Prefer wrapping ``send_msg`` + ``wait_ok`` / ``poll_for_error`` in
        ``transaction()`` on shared buses so replies cannot be stolen.

        Parameters
        ----------
        string : str
            G-code or protocol line (without ``\\r\\n``).

        Returns
        -------
        None
        """
        self._ensure_stream()

        fault = None
        write_exc = None
        data = None
        with self._io_guard():
            for _ in range(64):
                try:
                    waiting = self.stream.in_waiting
                except Exception:
                    break
                if not waiting:
                    break
                raw = self.stream.readline()
                if isinstance(raw, bytes):
                    line = raw.decode("utf-8", errors="replace").strip()
                else:
                    line = str(raw).strip()
                self._log_io("read", line)
                kind, payload = self._classify_message(line)
                if kind == "error":
                    fault = payload
                    break
            if fault is None:
                if self.address != -1:
                    self.string = "@" + str(self.address) + string + "\r\n"
                else:
                    self.string = string + "\r\n"
                data = self.string.encode("utf-8")
                try:
                    self.stream.write(data)
                    self._log_io("write", self.string)
                except TransportError:
                    raise
                except Exception as exc:
                    write_exc = exc

        if fault is not None:
            self._raise_protocol_fault(fault)
        if write_exc is not None:
            raise TransportError(f"Write failed: {write_exc}") from write_exc
        delay = self._post_send_delay(len(data))
        if delay > 0:
            time.sleep(delay)
