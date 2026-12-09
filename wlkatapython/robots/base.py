"""Shared robot base: transport injection and ok / Idle waiting.
"""

import logging
import re
import time

from wlkatapython.exceptions import (
    ParameterError,
    ProtocolError,
    StatusError,
    TimeoutError,
    TransportError,
)
from wlkatapython.log import ensure_handler
from wlkatapython.status import parse_status
from wlkatapython.transport.base import (
    IDLE_POLL_RUN_S,
    IDLE_POLL_S,
    IDLE_READ_RETRIES,
    IDLE_TIMEOUT_MS,
    OK_TIMEOUT_MS,
    RESTART_SETTLE_S,
    STATUS_POST_DELAY_S,
    STATUS_QUERY_RETRIES,
    STATUS_RETRY_DELAY_S,
    VERSION_POLL_S,
    VERSION_QUERY_RETRIES,
)
from wlkatapython.transport.uart import Uart


class RobotBase:
    """Common robot helpers shared by Mirobot / MiroMax / Harobot / MT4.

    Subclasses set ``_state_attr`` (status dict attribute) and implement model-specific APIs.
    """

    # Status dict attribute name; subclasses may keep legacy aliases
    _state_attr = "state_all"
    # Whether get_status parses pump/valve/mode
    _status_include_io = False

    def __init__(
        self,
        transport=None,
        wait_idle=False,
        debug=False,
        ok_timeout_ms=None,
        idle_timeout_ms=None,
    ):
        """Inject transport; default UART when transport is None.

        Parameters
        ----------
        transport : optional
            Transport instance; ``None`` creates ``Uart``.
        wait_idle : bool
            Wait for Idle after motion when True.
        debug : bool
            Enable transport DEBUG I/O log.
        ok_timeout_ms : int, optional
            Default ``ok`` wait (ms); ``None`` uses protocol constant.
        idle_timeout_ms : int, optional
            Default Idle wait (ms); ``None`` uses protocol constant (raise for homing is common).

        Returns
        -------
        None
        """
        self.transport = Uart() if transport is None else transport
        if debug:
            self.transport.set_debug(True)
        self._ok_timeout_ms = (
            OK_TIMEOUT_MS if ok_timeout_ms is None else int(ok_timeout_ms)
        )
        self._idle_timeout_ms = (
            IDLE_TIMEOUT_MS if idle_timeout_ms is None else int(idle_timeout_ms)
        )
        # Keep the transport in sync so restart()'s bare wait_ok() honors it too.
        self.transport.ok_timeout_ms = self._ok_timeout_ms
        self._wait_idle = wait_idle

    def __getattr__(self, name):
        """Delegate unknown attributes to transport (send_msg, wait_ok, ...).

        Parameters
        ----------
        name : str
            Attribute name.

        Returns
        -------
        any
            Attribute from the transport.
        """
        return getattr(self.transport, name)

    def connect(self, conn, *args, **kwargs):
        """Connect via the injected transport.

        Argument order depends on transport:

        - ``Uart``: ``connect(port, address=-1, baudrate=None, timeout=None, device=None)``
        - ``Rs485``: ``connect(port, address, baudrate=38400, timeout=None, device=None)``
        - ``Wifi``: ``connect(host, port=7676, address=-1)`` — **TCP port first, then bus address**
        - ``Bluetooth``: ``connect(name_or_mac, address=-1)``

        Parameters
        ----------
        conn : any
            Connection target (port name, Serial, host, BLE name).
        *args, **kwargs
            Forwarded to ``transport.connect`` (e.g. address / baudrate / timeout / device).

        Returns
        -------
        None
        """
        if "device" not in kwargs:
            kwargs["device"] = self.__class__.__name__
        self.transport.connect(conn, *args, **kwargs)

    def close(self):
        """Release the transport connection (serial / TCP / BLE).

        RS485: shared port closes only when the last robot on that port calls close.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        self.transport.close()

    def __enter__(self):
        """Context manager entry: return self.
        """
        return self

    def __exit__(self, exc_type, exc, tb):
        """Context manager exit: always close transport.
        """
        self.close()
        return False

    def _raise_param_error(self, f, num):
        """Map legacy numeric error codes to typed exceptions.
        """
        name = f.__name__
        if num == 1:
            raise TimeoutError(f"{name}: No reply - 'ok'")
        if num == 2:
            raise ParameterError(f"{name}: parameter error")
        if num == 3:
            raise ProtocolError(f"{name}: regular expression error")
        if num == 4:
            raise ProtocolError(f"{name}: File run error")

    def set_wait_idle(self, flag):
        """Enable/disable blocking wait for Idle after motion commands.

        Parameters
        ----------
        flag : bool
            True to wait for Idle after motion.

        Returns
        -------
        None
        """
        self._wait_idle = flag

    def set_timeouts(self, ok_timeout_ms=None, idle_timeout_ms=None):
        """Override default ok / Idle wait timeouts.

        Parameters
        ----------
        ok_timeout_ms : int, optional
            New ``ok`` wait (ms); ``None`` keeps current.
        idle_timeout_ms : int, optional
            New Idle wait (ms); ``None`` keeps current.

        Returns
        -------
        None
        """
        if ok_timeout_ms is not None:
            self._ok_timeout_ms = int(ok_timeout_ms)
            self.transport.ok_timeout_ms = self._ok_timeout_ms
        if idle_timeout_ms is not None:
            self._idle_timeout_ms = int(idle_timeout_ms)

    def wait_ok_and_idle(self, ok_timeout_ms=None, idle_timeout_ms=None, alarm_raises=True):
        """Wait for ok, then wait for Idle when wait_idle is enabled.

        Returns the Idle result; raises ``StatusError`` on Alarm/Hold by default so a
        motion that faults is not silently treated as success.

        Parameters
        ----------
        ok_timeout_ms : int, optional
            Timeout waiting for ok (ms); ``None`` uses the robot default.
        idle_timeout_ms : int, optional
            Timeout waiting for Idle (ms); ``None`` uses the robot default.
        alarm_raises : bool
            True (default): raise on Alarm/Hold. False: return False.

        Returns
        -------
        bool
            True if Idle (or wait_idle disabled).
        """
        ok = self._ok_timeout_ms if ok_timeout_ms is None else int(ok_timeout_ms)
        self.wait_ok(ok)
        return self.wait_until_idle(idle_timeout_ms, alarm_raises=alarm_raises)

    def wait_until_idle(self, timeout_ms=None, alarm_raises=False):
        """Poll get_state() until Idle (or Alarm/Hold). Honors wait_idle.
        When wait_idle is False, return immediately.

        Transient read errors (bus noise / another device answering on a shared RS485
        bus) are tolerated up to ``IDLE_READ_RETRIES`` consecutive times, instead of
        aborting the whole wait on the first bad line.

        Parameters
        ----------
        timeout_ms : int, optional
            Idle wait timeout (ms); ``None`` uses the robot default.
        alarm_raises : bool
            True: raise ``StatusError`` on Alarm/Hold. False (default): return False.
            True：Alarm

        Returns
        -------
        bool
            True if Idle (or skip when not blocking); False on Alarm/Hold.
        """
        if not self._wait_idle:
            return True
        if timeout_ms is None:
            timeout_ms = self._idle_timeout_ms
        deadline = time.time() + timeout_ms / 1000.0
        time.sleep(0.1)
        failures = 0
        while time.time() < deadline:
            try:
                status = self.get_state()
                failures = 0
            except (StatusError, ProtocolError, TimeoutError, TransportError):
                failures += 1
                if failures >= IDLE_READ_RETRIES:
                    raise
                time.sleep(IDLE_POLL_S)
                continue
            if status == "Idle":
                return True
            elif status in ("Run", "Home"):
                time.sleep(IDLE_POLL_RUN_S)
            elif status == "Offline":
                self._log_status(status)
                raise StatusError(f"Robot arm status: {status}")
            elif status in ("Alarm", "Hold"):
                self._log_status(status)
                if alarm_raises:
                    raise StatusError(f"Robot arm status: {status}")
                return False
            else:
                time.sleep(IDLE_POLL_S)
        raise TimeoutError("Timeout waiting for Idle")

    def settle(self, seconds=None):
        """Fixed settle delay (e.g. after restart).

        Parameters
        ----------
        seconds : float, optional
            Delay seconds; default is restart settle time.

        Returns
        -------
        None
        """
        time.sleep(RESTART_SETTLE_S if seconds is None else seconds)

    # ------------------------------------------------------------------
    # status query
    # ------------------------------------------------------------------

    def _fetch_status_line(self, retries=None, timeout_ms=None):
        """Flush IO, send ``?``, return one ``<...>`` status line.

        Retries up to ``STATUS_QUERY_RETRIES`` times on no/invalid response.
        Raises ``TimeoutError`` when no valid status line is obtained (so callers
        can ``except TimeoutError``); parse failures still raise ``StatusError``.

        Parameters
        ----------
        retries : int, optional
            Attempt count; ``None`` uses the protocol default.
        timeout_ms : int, optional
            Per-attempt read timeout (ms).

        Returns
        -------
        str
            A ``<...>`` status line.
        """
        tries = STATUS_QUERY_RETRIES if retries is None else max(1, int(retries))
        last_line = None
        for attempt in range(1, tries + 1):
            self.stream.flushInput()
            self.stream.flushOutput()
            self.send_msg(self.gc["query"])
            line = self._read_status_line(timeout_ms)
            if line and line.startswith("<") and line.endswith(">"):
                return line
            last_line = line
            if attempt < tries:
                ensure_handler(self._logger, logging.WARNING)
                self._logger.warning(
                    "Status query attempt %s/%s invalid or no response: %r",
                    attempt,
                    tries,
                    line,
                )
                time.sleep(STATUS_RETRY_DELAY_S)
        if last_line is None:
            ensure_handler(self._logger, logging.ERROR)
            self._logger.error("get_status: timeout after %s attempts", tries)
            raise TimeoutError(
                f"Timeout waiting for status response (after {tries} attempts)"
            )
        self._raise_get_status_error("invalid or no status response", last_line)

    def get_status(self):
        """Query full robot status via ``?``; returns a dict on success.

        Parameters
        ----------
        None

        Returns
        -------
        dict
            Parsed status fields (state, angles, coordinates, ...).
        """
        self.line = self._fetch_status_line()
        data = parse_status(self.line, include_io=self._status_include_io)
        if data is None:
            self._raise_get_status_error("parse failed", self.line)
        setattr(self, self._state_attr, data)
        self.data = data
        time.sleep(STATUS_POST_DELAY_S)
        return data

    def get_state(self):
        """Return motion state string (Idle/Run/Home/...).

        Parameters
        ----------
        None

        Returns
        -------
        str
            Motion state name.
        """
        self.get_status()
        return getattr(self, self._state_attr)["state"]

    def _query_version_lines(self, prefix_a, prefix_b, fail_message="Query failed"):
        """Shared version() reader: send Version, match two reply prefixes.
        """
        self.stream.flushInput()
        self.stream.flushOutput()
        self.send_msg(self.gc["Version"])
        for _ in range(VERSION_QUERY_RETRIES):
            lina = self.stream.readline()
            lina1 = self.stream.readline()
            if isinstance(lina, bytes):
                lina = lina.decode("utf-8", errors="replace").strip()
            else:
                lina = str(lina).strip()
            if isinstance(lina1, bytes):
                lina1 = lina1.decode("utf-8", errors="replace").strip()
            else:
                lina1 = str(lina1).strip()
            if lina.startswith(prefix_a) and lina1.startswith(prefix_b):
                return lina, lina1
            time.sleep(VERSION_POLL_S)
        return fail_message

    # ------------------------------------------------------------------
    # gcode helpers
    # ------------------------------------------------------------------

    def _cmd_home(self, mode):
        """Resolve homing command from gcode table.

        Prefer ``Home{mode}`` override; else ``HomePrefix``+mode when mode is in
        ``HomeModes`` (default 0..10); else ``HomeFallback``.
        """
        key = f"Home{mode}"
        if key in self.gc:
            return self.gc[key]
        allowed = self.gc.get("HomeModes", range(0, 11))
        if mode in allowed:
            return f"{self.gc['HomePrefix']}{mode}"
        return self.gc["HomeFallback"]

    def _cmd_ee_s(self, value):
        """Mirobot-style end effector: ``M3 S{value}``.
        """
        return f"{self.gc['EndEffector']} S{value}"

    def _cmd_analog(self, channel, value):
        """Analog / end-effector: ``M67 E{channel} Q{value}``.
        """
        return f"{self.gc['SetAnalog']} E{channel} Q{value}"

    def _gpio_write(self, key, name, value):
        """Build ``o13x=`` write for pin A0/A1/D0/D1.
        """
        prefix = self.gc[key]
        pin = name.capitalize()
        if pin == "A0":
            return f"{prefix}={value},,,"
        elif pin == "A1":
            return f"{prefix}=,{value},,"
        elif pin == "D0":
            return f"{prefix}=,,{value},"
        elif pin == "D1":
            return f"{prefix}=,,,{value}"
        return None

    def _gpio_query(self, key):
        """Build ``o13x?`` read command.
        """
        return f"{self.gc[key]}?"

    def _gpio_pick_field(self, name, line, pattern=None):
        """Parse ``a,b,c,d`` reply and return field for A0/A1/D0/D1.

        Returns field string on success; ``None`` for invalid pin; ``False`` if regex fails.
        """
        if pattern is None:
            pattern = r"^([\d]*),([\d]*),([\d]*),([\d]*)"
        pin = name.capitalize()
        match = re.match(pattern, line or "")
        if not match:
            return False
        mapping = {"A0": 1, "A1": 2, "D0": 3, "D1": 4}
        idx = mapping.get(pin)
        if idx is None:
            return None
        return match.group(idx)
