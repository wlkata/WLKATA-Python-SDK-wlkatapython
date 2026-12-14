"""MS4220 stepper motor API (RS485 bus; serial or WiFi gateway).
"""

import time

from wlkatapython.exceptions import ParameterError
from wlkatapython.gcode import get_gcode
from wlkatapython.robots.base import RobotBase
from wlkatapython.status import empty_ms4220_state, parse_ms4220_status
from wlkatapython.transport.base import STATUS_POST_DELAY_S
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
        When True, motion commands wait for ``ok`` then poll until Idle.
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
            connect(port, address, baudrate=38400, timeout=None, *, device=None)

        **Wifi gateway** — TCP port first; address optional (use ``set_address`` later)
            connect(host, tcp_port=7676, address=-1, *, device=None)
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
        # Pass device only via kwargs so RobotBase can inject class name when
        # omitted; never pass a positional None (conflicts with that inject).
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
        if device is not None:
            kwargs["device"] = device
        super().connect(
            conn,
            int(address),
            int(baudrate),
            timeout,
            **kwargs,
        )

    def restart(self, ok_timeout_ms=None):
        """Restart the MS4220 controller.

        Parameters
        ----------
        ok_timeout_ms : int, optional
            Override ok wait (ms) for the restart ack.
        """
        with self.transport.transaction():
            self.send_msg(self.gc["Restart"])
            time.sleep(0.5)
            self.wait_ok(ok_timeout_ms)

    def homing(self, idle_timeout_ms=None):
        """Home the stepper.

        Parameters
        ----------
        idle_timeout_ms : int, optional
            Override Idle stall wait (ms).
        """
        with self.transport.transaction():
            self.send_msg(self.gc["HomeFallback"])
            time.sleep(0.5)
            self._after_send_wire()
        self.wait_until_idle(idle_timeout_ms)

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
        self._send_motion(f"{mode} {self.gc['Linear']} E{num} F{speed}")

    def move_speed(self, num):
        """Continuous jog speed (-100…100).

        Only waits for ``ok`` (not Idle): continuous motion does not become
        Idle until a later stop/home/position command.

        Parameters
        ----------
        num : float
            Signed speed.

        Returns
        -------
        None
        """
        num = max(-100, min(100, num))
        self._send_wait_ok(f"{self.gc['continue']} F{num}")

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
        key = str(name).upper()
        self.get_status()
        if key in ("S0", "S1", "S2"):
            return self.state_all[key]
        raise ParameterError(f"get_sensor: unknown sensor {name!r}; use S0/S1/S2")


if __name__ == "__main__":
    motor = MS4220(wait_idle=True, debug=True)
    motor.connect("COM5", 10)
    print(motor.get_status())
