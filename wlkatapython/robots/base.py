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
    HOLD_GRACE_S,
    IDLE_POLL_RUN_S,
    IDLE_POLL_S,
    IDLE_READ_RETRIES,
    IDLE_TIMEOUT_MS,
    OK_TIMEOUT_MS,
    PROGRESS_EPS,
    RESTART_SETTLE_S,
    STATUS_POST_DELAY_S,
    STATUS_QUERY_RETRIES,
    STATUS_RETRY_DELAY_S,
    VERSION_POLL_S,
    VERSION_QUERY_RETRIES,
)
from wlkatapython.transport.bluetooth import Bluetooth
from wlkatapython.transport.uart import Uart
from wlkatapython.transport.wifi import Wifi

# Safe transport methods exposed via RobotBase.__getattr__
_TRANSPORT_DELEGATE = frozenset(
    {
        "send_msg",
        "wait_ok",
        "poll_for_error",
        "read_message",
        "drain_rx",
        "drain_pending",
        "set_debug",
        "set_address",
        "set_send_delay",
        "transaction",
        "_read_line",
        "_read_status_line",
        "_raise_get_status_error",
        "_log_status",
        "_logger",
    }
)


def reject_wifi_ble(transport, label="This model"):
    """Serial-only models: reject Wifi / Bluetooth for user-facing APIs."""
    if isinstance(transport, (Wifi, Bluetooth)):
        raise ParameterError(
            f"{label} do not support WiFi or Bluetooth; use Uart or Rs485"
        )


class RobotBase:
    """Common robot helpers shared by Mirobot / MiroMax / Harobot / MT4.

    Subclasses set ``_state_attr`` (status dict attribute) and implement model-specific APIs.
    """

    # Status dict attribute name; subclasses may keep legacy aliases
    _state_attr = "state_all"
    # Whether get_status parses pump/valve/mode
    _status_include_io = False
    # True: get_state / wait_until_idle use o103; get_status still uses "?"
    _status_via_o103 = False
    # Cartesian: False → CoordMode+abs/rel+motion+axes (Mirobot); True → motion then abs/rel (HA)
    _cart_motion_first = False
    # Joint: False → AngleMode+abs/rel+AngleMotion+axes; True → AngleMotion+abs/rel+axes
    _joint_motion_first = False
    # Cartesian motion 0 uses PTP (MiroMax/Harobot) instead of Fast
    _use_ptp = False
    _version_prefix_a = "EXbox"
    _version_prefix_b = ""
    _ANGLE_KEYS = {
        1: "angle_X",
        2: "angle_Y",
        3: "angle_Z",
        4: "angle_A",
        5: "angle_B",
        6: "angle_C",
        7: "angle_D",
    }
    _COORD_KEYS = {
        1: "coordinate_X",
        2: "coordinate_Y",
        3: "coordinate_Z",
        4: "coordinate_RX",
        5: "coordinate_RY",
        6: "coordinate_RZ",
    }
    # Status fields used to detect motion progress (stall-timeout reset)
    _PROGRESS_KEYS = (
        "angle_X",
        "angle_Y",
        "angle_Z",
        "angle_A",
        "angle_B",
        "angle_C",
        "angle_D",
        "coordinate_X",
        "coordinate_Y",
        "coordinate_Z",
        "coordinate_RX",
        "coordinate_RY",
        "coordinate_RZ",
        "WPos",
    )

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
            Stall timeout while waiting for Idle (ms). Resets whenever
            angles/pose still change; ``None`` uses protocol constant.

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
        """Delegate a whitelist of transport helpers (send_msg, wait_ok, ...)."""
        if name.startswith("_") and name not in _TRANSPORT_DELEGATE:
            raise AttributeError(
                f"{type(self).__name__!r} object has no attribute {name!r}"
            )
        if name not in _TRANSPORT_DELEGATE:
            raise AttributeError(
                f"{type(self).__name__!r} object has no attribute {name!r}"
            )
        try:
            transport = object.__getattribute__(self, "transport")
        except AttributeError as exc:
            raise AttributeError(
                f"{type(self).__name__!r} object has no attribute {name!r}"
            ) from exc
        return getattr(transport, name)

    def connect(self, conn, *args, **kwargs):
        """Connect via the injected transport.

        Argument order depends on transport:

        - ``Uart``: ``connect(port, address=-1, baudrate=None, timeout=None, *, device=None)``
        - ``Rs485``: ``connect(port, address, baudrate=38400, timeout=None, *, device=None)``
        - ``Wifi``: ``connect(host, port=7676, address=-1, timeout=None, *, device=None)`` — **TCP port first, then bus address**
        - ``Bluetooth``: ``connect(name_or_mac, address=-1, *, device=None)``

        ``device`` is keyword-only on every transport (log label). When omitted,
        this method injects ``self.__class__.__name__`` so logs show the robot
        class rather than the transport class.

        Parameters
        ----------
        conn : any
            Connection target (port name, Serial, host, BLE name).
        *args, **kwargs
            Forwarded to ``transport.connect`` (e.g. address / baudrate / timeout / device=).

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

    def _after_send_wire(self, ok_timeout_ms=None):
        """Wire handshake after ``send_msg`` (MiroMax/Harobot/MS4220: wait ok)."""
        ok = self._ok_timeout_ms if ok_timeout_ms is None else int(ok_timeout_ms)
        self.wait_ok(ok)

    def _send_motion(
        self, cmd, ok_timeout_ms=None, idle_timeout_ms=None, alarm_raises=True
    ):
        """Send a command and complete handshake under one I/O transaction.

        Holds the shared bus lock from write through ``ok`` / error poll, then
        polls Idle outside the lock (each ``?`` is its own short transaction).
        """
        with self.transport.transaction():
            self.send_msg(cmd)
            self._after_send_wire(ok_timeout_ms)
        return self.wait_until_idle(idle_timeout_ms, alarm_raises=alarm_raises)

    def _send_wait_ok(self, cmd, ok_timeout_ms=None):
        """Send + wait_ok under one I/O transaction (GPIO / restart paths)."""
        with self.transport.transaction():
            self.send_msg(cmd)
            self.wait_ok(ok_timeout_ms)

    def wait_ok_and_idle(self, ok_timeout_ms=None, idle_timeout_ms=None, alarm_raises=True):
        """Wait for ok, then wait for Idle when wait_idle is enabled.

        Default for all models: ``wait_ok`` then optional Idle poll.
        Mirobot-family ``homing`` is the exception (send then Idle only).

        Prefer ``_send_motion`` so send + handshake share one bus lock.
        Call this only when ``send_msg`` was already issued (legacy path).

        Parameters
        ----------
        ok_timeout_ms : int, optional
            Timeout waiting for ok (ms); ``None`` uses the robot default.
        idle_timeout_ms : int, optional
            Stall timeout waiting for Idle (ms); ``None`` uses the robot default.
        alarm_raises : bool
            True (default): raise on Alarm or Hold past grace. False: return False.

        Returns
        -------
        bool
            True if Idle (or wait_idle disabled).
        """
        self._after_send_wire(ok_timeout_ms)
        return self.wait_until_idle(idle_timeout_ms, alarm_raises=alarm_raises)

    def _progress_snapshot(self, data):
        """Numeric pose/angle snapshot used for stall-timeout reset."""
        if not data:
            return None
        vals = []
        for key in self._PROGRESS_KEYS:
            value = data.get(key)
            if isinstance(value, (int, float)) and value != -1:
                vals.append(float(value))
        return tuple(vals) if vals else None

    def _progress_moved(self, prev, curr, eps=None):
        """True when pose/angles changed enough to count as motion progress."""
        if prev is None or curr is None:
            return False
        if len(prev) != len(curr):
            return True
        threshold = PROGRESS_EPS if eps is None else float(eps)
        return any(abs(a - b) >= threshold for a, b in zip(prev, curr))

    def wait_until_idle(self, timeout_ms=None, alarm_raises=True):
        """Poll status until Idle. Honors wait_idle.

        ``timeout_ms`` is a **stall** window: each time angles/pose still change
        beyond ``PROGRESS_EPS``, the deadline resets. Long motions can finish
        with a shorter stall timeout; a stuck arm fails faster.

        - ``ProtocolError`` / ``TransportError``: never retried.
        - Status parse / no-response: retried up to ``IDLE_READ_RETRIES``.
        - Terminal ``Hold`` (see ``_is_terminal_hold``): grace ``HOLD_GRACE_S``;
          if still Hold after grace → ``StatusError`` (or False if
          ``alarm_raises=False``). ``Alarm`` / ``Offline`` fail immediately.

        Parameters
        ----------
        timeout_ms : int, optional
            Stall timeout (ms); ``None`` uses the robot default.
        alarm_raises : bool
            True (default): raise on Alarm / Hold past grace.

        Returns
        -------
        bool
            True if Idle (or skip when not blocking); False on Alarm/Hold when
            ``alarm_raises`` is False.
        """
        if not self._wait_idle:
            return True
        if timeout_ms is None:
            timeout_ms = self._idle_timeout_ms
        stall_s = timeout_ms / 1000.0
        deadline = time.time() + stall_s
        time.sleep(0.1)
        failures = 0
        hold_since = None
        last_progress = None
        while time.time() < deadline:
            try:
                if self._status_via_o103:
                    # Mirobot family: fast state poll via o103 (no pose)
                    status = self.get_state()
                    progress = None
                else:
                    data = self.get_status()
                    status = data.get("state")
                    progress = self._progress_snapshot(data)
                    if self._progress_moved(last_progress, progress):
                        deadline = time.time() + stall_s
                    if progress is not None:
                        last_progress = progress
                failures = 0
            except Exception as exc:
                if isinstance(exc, (ProtocolError, TransportError)):
                    raise
                if not isinstance(exc, (StatusError, TimeoutError)):
                    raise
                failures += 1
                if failures >= IDLE_READ_RETRIES:
                    raise
                time.sleep(IDLE_POLL_S)
                continue
            if status == "Idle":
                return True
            if status in ("Run", "Home"):
                hold_since = None
                time.sleep(IDLE_POLL_RUN_S)
                continue
            if status == "Offline":
                self._log_status(status)
                raise StatusError(f"Robot arm status: {status}")
            if status == "Alarm":
                self._log_status(status)
                if alarm_raises:
                    raise StatusError(f"Robot arm status: {status}")
                return False
            if self._is_terminal_hold(status):
                # Hold→Idle expected (e.g. after cancel); grace then fail
                if hold_since is None:
                    hold_since = time.time()
                elif time.time() - hold_since >= HOLD_GRACE_S:
                    self._log_status(status)
                    if alarm_raises:
                        raise StatusError(
                            f"Robot arm status: {status} "
                            f"(no Idle within {HOLD_GRACE_S:.0f}s)"
                        )
                    return False
                time.sleep(IDLE_POLL_S)
                continue
            # e.g. MiroMax Hold:1 still decelerating — keep polling
            hold_since = None
            time.sleep(IDLE_POLL_S)
        raise TimeoutError(
            "Timeout waiting for Idle "
            f"(no pose/angle progress for {timeout_ms} ms)"
        )

    def _is_terminal_hold(self, status):
        """Whether Hold means wait-until-idle should stop.

        Default (Mirobot / MT4 / E4 / Harobot / MS4220): plain ``Hold``.
        MiroMax overrides: only ``Hold:0`` (``Hold:1`` is still settling).
        """
        return status == "Hold"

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
        """Send ``?`` and return one ``<...>`` status line (full pose).

        Used by ``get_status`` / ``get_angle`` / ``get_coordinate`` / ``get_pump``.
        Mirobot-family motion-state polling uses ``_fetch_o103_status_line`` instead.

        ``send_msg`` drains buffered lines before each query (errors raise;
        stale ``ok`` / status discarded).

        Retries up to ``STATUS_QUERY_RETRIES`` times on no/invalid response.
        Raises ``TimeoutError`` when no valid status line is obtained; parse
        failures still raise ``StatusError``.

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
            with self.transport.transaction():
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

    def _fetch_o103_status_line(self, retries=None, timeout_ms=None):
        """Send ``o103``; return ``State,...`` and consume the following ``ok``.

        Used by Mirobot-family ``get_state`` / ``wait_until_idle`` only.
        """
        from wlkatapython.status import parse_o103_status
        from wlkatapython.transport.base import OK_RETRY_INTERVAL_S, POLL_INTERVAL_S

        cmd = self.gc.get("query_state", "o103")
        tries = STATUS_QUERY_RETRIES if retries is None else max(1, int(retries))
        if timeout_ms is None:
            timeout_ms = self.transport.read_line_timeout_ms
        last_line = None
        for attempt in range(1, tries + 1):
            state_line = None
            with self.transport.transaction():
                self.send_msg(cmd)
                deadline = time.time() + timeout_ms / 1000.0
                while time.time() < deadline:
                    msg = self.read_message()
                    if msg is None:
                        time.sleep(POLL_INTERVAL_S)
                        continue
                    if msg == "ok":
                        if state_line is not None:
                            return state_line
                        time.sleep(OK_RETRY_INTERVAL_S)
                        continue
                    text = str(msg).strip()
                    if parse_o103_status(text) is not None:
                        state_line = text
                        continue
                    time.sleep(OK_RETRY_INTERVAL_S)
            last_line = state_line
            if attempt < tries:
                ensure_handler(self._logger, logging.WARNING)
                self._logger.warning(
                    "o103 status attempt %s/%s invalid or no response: %r",
                    attempt,
                    tries,
                    state_line,
                )
                time.sleep(STATUS_RETRY_DELAY_S)
        if last_line is None:
            ensure_handler(self._logger, logging.ERROR)
            self._logger.error("get_state: o103 timeout after %s attempts", tries)
            raise TimeoutError(
                f"Timeout waiting for o103 status (after {tries} attempts)"
            )
        # State line arrived but ok was missing; still usable
        return last_line

    def get_status(self):
        """Query full robot status via ``?``; returns a dict on success.

        Includes state, angles, coordinates (and pump/valve/mode on Mirobot).
        For motion-state-only polling on Mirobot family, use ``get_state()``
        (``o103``).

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

        Mirobot / MT4 / E4: send ``o103``, parse ``State,Idle,1`` (+ ``ok``).
        Other models: call ``get_status()`` (``?``) and return ``state``.

        Parameters
        ----------
        None

        Returns
        -------
        str
            Motion state name.
        """
        if self._status_via_o103:
            from wlkatapython.status import parse_o103_status

            line = self._fetch_o103_status_line()
            data = parse_o103_status(line, include_io=self._status_include_io)
            if data is None:
                self._raise_get_status_error("o103 parse failed", line)
            # Keep prior pose fields if any; refresh state (/mode)
            prev = getattr(self, self._state_attr, None)
            if isinstance(prev, dict):
                prev = dict(prev)
                prev["state"] = data["state"]
                if "mode" in data:
                    prev["mode"] = data["mode"]
                data = prev
            setattr(self, self._state_attr, data)
            self.data = data
            time.sleep(STATUS_POST_DELAY_S)
            return data["state"]
        self.get_status()
        return getattr(self, self._state_attr)["state"]

    def _query_version_lines(self, prefix_a, prefix_b, fail_message="Query failed"):
        """Shared version() reader: send Version, match two reply prefixes.

        Reads via ``read_message`` under an I/O transaction (shared-bus safe).
        Skips ``ok`` / empty lines. Raises ``StatusError`` when unmatched.
        """
        with self.transport.transaction():
            self.send_msg(self.gc["Version"])
            for _ in range(VERSION_QUERY_RETRIES):
                lines = []
                deadline = time.time() + 1.0
                while len(lines) < 2 and time.time() < deadline:
                    msg = self.read_message()
                    if msg is None:
                        time.sleep(0.01)
                        continue
                    text = str(msg).strip()
                    if not text or text == "ok":
                        continue
                    lines.append(text)
                if (
                    len(lines) >= 2
                    and lines[0].startswith(prefix_a)
                    and lines[1].startswith(prefix_b)
                ):
                    return lines[0], lines[1]
                time.sleep(VERSION_POLL_S)
        raise StatusError(fail_message)

    def version(self):
        """Read firmware version (UART only; not for RS485).

        Returns
        -------
        tuple
            Two version lines.

        Raises
        ------
        StatusError
            When version lines cannot be matched.
        """
        prefix_b = self._version_prefix_b or self.__class__.__name__
        return self._query_version_lines(
            self._version_prefix_a,
            prefix_b,
            fail_message=f"{self.__class__.__name__} version query failed",
        )

    # ------------------------------------------------------------------
    # shared motion / file / delay APIs
    # ------------------------------------------------------------------

    def run_file(self, file_name, num=False, idle_timeout_ms=None):
        """Run an offline program file on the controller."""
        key = "RunFileLoop" if num else "RunFile"
        self._send_motion(
            self.gc[key] + str(file_name), idle_timeout_ms=idle_timeout_ms
        )

    def zero(self):
        """Move to the joint-space zero pose."""
        self._send_motion(self.gc["zero"])

    def speed(self, num):
        """Set motion speed (0–100)."""
        self._send_motion(self.gc["Speed"] + str(num))

    def write_delay(self, num):
        """Delay on the controller for the given seconds."""
        self._send_motion(self.gc["delay"] + " P" + str(num))

    def restart(self, ok_timeout_ms=None):
        """Restart the robot controller."""
        with self.transport.transaction():
            self.send_msg(self.gc["Restart"])
            self.settle()
            self.wait_ok(ok_timeout_ms)

    def write_expand(self, motion, position, d):
        """7th-axis (expand) motion."""
        motion_code = self._resolve_fast_linear(motion)
        pos_code = self._abs_rel(position)
        self._send_motion(f"{pos_code}{motion_code}D{d}")

    def write_coordinate(
        self, motion, position, x=None, y=None, z=None, a=None, b=None, c=None
    ):
        """Cartesian motion (subclass may override axis set / signatures)."""
        motion_code = self._resolve_cart_motion(motion)
        pos_code = self._abs_rel(position)
        axes = self._format_xyzabc(x, y, z, a, b, c)
        prefix = self.gc["CoordMode"]
        if self._cart_motion_first:
            cmd = f"{prefix}{motion_code}{pos_code}{axes}"
        else:
            cmd = f"{prefix}{pos_code}{motion_code}{axes}"
        self._send_motion(cmd)

    def write_angle(
        self,
        position,
        joint1=None,
        joint2=None,
        joint3=None,
        joint4=None,
        joint5=None,
        joint6=None,
        joint7=None,
    ):
        """Joint angle motion (subclass may override axis count)."""
        pos_code = self._abs_rel(position)
        angle = self._format_joints(
            joint1, joint2, joint3, joint4, joint5, joint6, joint7
        )
        if self._joint_motion_first:
            cmd = f"{self.gc['AngleMotion']}{pos_code}{angle}"
        else:
            cmd = (
                f"{self.gc['AngleMode']}{pos_code}"
                f"{self.gc['AngleMotion']}{angle}"
            )
        self._send_motion(cmd)

    def get_angle(self, num):
        """Get one joint angle by index (see ``_ANGLE_KEYS``)."""
        self.get_status()
        key = self._ANGLE_KEYS.get(num)
        if key is None:
            raise ParameterError(f"{self.get_angle.__name__}: parameter error")
        return getattr(self, self._state_attr)[key]

    def get_coordinate(self, num):
        """Get one Cartesian component by index (see ``_COORD_KEYS``)."""
        self.get_status()
        key = self._COORD_KEYS.get(num)
        if key is None:
            raise ParameterError(
                f"{self.get_coordinate.__name__}: parameter error"
            )
        return getattr(self, self._state_attr)[key]

    def _abs_rel(self, position):
        if position == 1:
            return self.gc["rel"]
        return self.gc["abs"]

    def _resolve_fast_linear(self, motion):
        if motion == 1:
            return self.gc["Linear"]
        return self.gc["Fast"]

    def _resolve_cart_motion(self, motion):
        if self._use_ptp:
            if motion == 1:
                return self.gc["Linear"]
            return self.gc["PTP"]
        if motion == 1:
            return self.gc["Linear"]
        if motion == 2:
            return self.gc["DoorTrack"]
        return self.gc["Fast"]

    @staticmethod
    def _format_xyzabc(x=None, y=None, z=None, a=None, b=None, c=None):
        parts = []
        if x is not None:
            parts.append(f"X{x}")
        if y is not None:
            parts.append(f"Y{y}")
        if z is not None:
            parts.append(f"Z{z}")
        if a is not None:
            parts.append(f"A{a}")
        if b is not None:
            parts.append(f"B{b}")
        if c is not None:
            parts.append(f"C{c}")
        return "".join(parts)

    @staticmethod
    def _format_joints(
        joint1=None,
        joint2=None,
        joint3=None,
        joint4=None,
        joint5=None,
        joint6=None,
        joint7=None,
    ):
        parts = []
        for letter, val in (
            ("X", joint1),
            ("Y", joint2),
            ("Z", joint3),
            ("A", joint4),
            ("B", joint5),
            ("C", joint6),
            ("D", joint7),
        ):
            if val is not None:
                parts.append(f"{letter}{val}")
        return "".join(parts)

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
