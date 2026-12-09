"""MS4220 stepper motor API (RS485 bus; serial or WiFi gateway).
"""

import time

from wlkatapython.exceptions import (
    ParameterError,
    ProtocolError,
    StatusError,
    TimeoutError,
    TransportError,
)
from wlkatapython.gcode import get_gcode
from wlkatapython.robots.base import RobotBase
from wlkatapython.status import empty_ms4220_state, parse_ms4220_status
from wlkatapython.transport.base import (
    IDLE_POLL_S,
    IDLE_READ_RETRIES,
    STATUS_POST_DELAY_S,
)
from wlkatapython.transport.rs485 import Rs485
from wlkatapython.transport.wifi import DEFAULT_PORT as WIFI_DEFAULT_PORT
from wlkatapython.transport.wifi import Wifi

# Default baud for serial RS485
DEFAULT_BAUDRATE = 38400


class MS4220(RobotBase):
    """
    MS4220 stepper on an RS485 bus (``@address`` required for commands).

    Two common setups

    1. Serial RS485 (default)
           motor = MS4220(wait_idle=True, debug=True)
           motor.connect("COM5", 10)                 # address required
           motor.connect("COM5", 10, 38400)

    2. RS485-to-WiFi gateway (share TCP with other devices)
           arm = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)
           motor = MS4220(transport=Wifi(timeout=10), wait_idle=True, debug=True)
           arm.connect("172.16.31.126", 8899)      # same host:port shares one TCP
           motor.connect("172.16.31.126", 8899)
           arm.set_address(1)
           motor.set_address(2)
           # or
           # arm.connect("172.16.31.126", 8899, 1)
           # motor.connect("172.16.31.126", 8899, 2)

    Parameters
    ----------
    transport : optional
        ``Rs485`` (default) or ``Wifi`` for a serial-server gateway.
    wait_idle : bool
        Wait until Idle after motion when True.
    debug : bool
        Enable transport DEBUG I/O logs.
    """

    _state_attr = "state_all"

    def __init__(self, transport=None, wait_idle=False, debug=False,
                 ok_timeout_ms=None, idle_timeout_ms=None):
        if transport is None:
            transport = Rs485()
        super().__init__(
            transport=transport,
            wait_idle=wait_idle,
            debug=debug,
            ok_timeout_ms=ok_timeout_ms,
            idle_timeout_ms=idle_timeout_ms,
        )
        self.gc = get_gcode("ms4220")
        self.state_all = empty_ms4220_state()

    def connect(self, conn, *args, **kwargs):
        """Connect via current transport.

        **Rs485 (default)** — bus address required at connect
            connect(port, address, baudrate=38400, timeout=None, device=None)

        **Wifi gateway** — TCP port first; address optional (use ``set_address`` later)
            connect(host, tcp_port=7676, address=-1)
            connect(host, tcp_port, address)

        Parameters
        ----------
        conn : any
            Serial port name or WiFi host.
        *args, **kwargs
            See above.

        Returns
        -------
        None
        """
        if isinstance(self.transport, Wifi):
            tcp_port = kwargs.pop("port", WIFI_DEFAULT_PORT)
            address = kwargs.pop("address", -1)
            if args:
                tcp_port = args[0]
            if len(args) >= 2:
                address = args[1]
            kwargs.pop("baudrate", None)  # not used by Wifi
            super().connect(conn, int(tcp_port), int(address), **kwargs)
            return

        # Rs485: port, address, baudrate, timeout, device
        address = kwargs.pop("address", None)
        baudrate = kwargs.pop("baudrate", DEFAULT_BAUDRATE)
        timeout = kwargs.pop("timeout", None)
        device = kwargs.pop("device", None)
        if args:
            address = args[0]
        if len(args) >= 2:
            baudrate = args[1]
        if len(args) >= 3:
            timeout = args[2]
        if len(args) >= 4:
            device = args[3]
        if address is None or int(address) < 0:
            raise ParameterError(
                "MS4220 on Rs485 requires bus address >= 0 "
                "(e.g. connect('COM5', 10))"
            )
        super().connect(
            conn,
            int(address),
            int(baudrate),
            timeout,
            device,
            **kwargs,
        )

    def restart(self, ok_timeout_ms=None):
        """Restart the MS4220 controller.

        Parameters
        ----------
        ok_timeout_ms : int, optional
            Override ok wait (ms) for the restart ack.
        """
        self.send_msg(self.gc["Restart"])
        time.sleep(0.5)
        self.wait_ok(ok_timeout_ms)

    def homing(self, idle_timeout_ms=None):
        """Home the stepper.

        Parameters
        ----------
        idle_timeout_ms : int, optional
            Override Idle wait (ms).
        """
        self.send_msg(self.gc["HomeFallback"])
        time.sleep(0.5)
        self.wait_ok_and_idle(idle_timeout_ms=idle_timeout_ms)

    def move_position(self, position, num, speed=50):
        """Move to absolute or relative position.

        Parameters
        ----------
        position : int
            0 absolute (G90), 1 relative (G91).
        num : float
            Target E-axis value.
        speed : float, optional
            Feed 0–100, default 50.

        Returns
        -------
        None
        """
        speed = max(0, min(100, speed))
        mode = self.gc["abs"] if position == 0 else self.gc["rel"]
        self.send_msg(f"{mode} {self.gc['Linear']} E{num} F{speed}")
        self.wait_ok_and_idle()

    def move_speed(self, num):
        """Continuous jog speed (-100…100).

        Parameters
        ----------
        num : float
            Signed speed.

        Returns
        -------
        None
        """
        num = max(-100, min(100, num))
        self.send_msg(f"{self.gc['continue']} F{num}")
        self.wait_ok_and_idle()

    def get_status(self):
        """Query MS4220 status via ``?``.

        Returns
        -------
        dict
            ``state``, ``WPos``, ``S0``, ``S1``, ``S2``.
        """
        line = self._fetch_status_line()
        data = parse_ms4220_status(line)
        if data is None:
            self._raise_get_status_error("parse failed", line)
        self.state_all = data
        self.data = data
        time.sleep(STATUS_POST_DELAY_S)
        return data

    def get_state(self):
        """Return motion state string."""
        self.get_status()
        return self.state_all["state"]

    def get_position(self):
        """Return absolute WPos."""
        self.get_status()
        return self.state_all["WPos"]

    def get_sensor(self, name):
        """Return sensor S0 / S1 / S2.

        Parameters
        ----------
        name : str
            ``S0`` / ``S1`` / ``S2`` (case-insensitive).

        Returns
        -------
        int
            Sensor value; unknown name falls back to S0.
        """
        key = str(name).capitalize()
        self.get_status()
        if key in ("S0", "S1", "S2"):
            return self.state_all[key]
        return self.state_all["S0"]

    def wait_until_idle(self, timeout_ms=None, alarm_raises=False):
        """Wait until three consecutive Idle readings (MS4220).

        Transient read errors are tolerated up to ``IDLE_READ_RETRIES`` consecutive
        times so one bad line on a shared RS485 bus does not abort the wait.

        Parameters
        ----------
        timeout_ms : int, optional
            Idle wait timeout (ms); ``None`` uses the robot default.
        alarm_raises : bool
            True: raise ``StatusError`` on Alarm/Hold. False (default): return False. / True：Alarm

        Returns
        -------
        bool
            True when three consecutive Idle.
        """
        if not self._wait_idle:
            return True
        if timeout_ms is None:
            timeout_ms = self._idle_timeout_ms
        deadline = time.time() + timeout_ms / 1000.0
        failures = 0
        while time.time() < deadline:
            try:
                s1 = self.get_state()
                time.sleep(0.1)
                s2 = self.get_state()
                time.sleep(0.1)
                s3 = self.get_state()
                failures = 0
            except (StatusError, ProtocolError, TimeoutError, TransportError):
                failures += 1
                if failures >= IDLE_READ_RETRIES:
                    raise
                time.sleep(IDLE_POLL_S)
                continue
            time.sleep(0.1)
            if s1 == s2 == s3 == "Idle":
                return True
            for s in (s1, s2, s3):
                if s == "Offline":
                    self._log_status(s)
                    raise StatusError(f"MS4220 status: {s}")
                if s in ("Alarm", "Hold"):
                    self._log_status(s)
                    if alarm_raises:
                        raise StatusError(f"MS4220 status: {s}")
                    return False
        raise TimeoutError("Timeout waiting for Idle")


if __name__ == "__main__":
    motor = MS4220(wait_idle=True, debug=True)
    motor.connect("COM5", 10)
    print(motor.get_status())
