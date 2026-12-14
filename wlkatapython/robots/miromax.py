"""MiroMax robot API module.
"""

import re
import time

import serial

from wlkatapython.exceptions import TimeoutError
from wlkatapython.gcode import get_gcode
from wlkatapython.robots.base import RobotBase
from wlkatapython.transport.base import IDLE_POLL_S

class MiroMax(RobotBase):
    """
    MiroMax robot API. Uses an injected transport (default: Uart).

    Parameters
    ----------
    transport : optional
        Transport instance with send_msg / read_message / wait_ok, etc.
    wait_idle : bool
        When True, motion commands wait for ``ok`` then poll until Idle.
    debug : bool
        Enable transport DEBUG I/O logs.
    """

    _state_attr = "state_all"
    _status_include_io = False
    _cart_motion_first = True
    _joint_motion_first = True
    _use_ptp = True
    _version_prefix_b = "MiroMax"

    def _is_terminal_hold(self, status):
        """MiroMax: only Hold:0 ends the wait; Hold:1 means still decelerating."""
        return status == "Hold:0"

    def __init__(self, transport=None, wait_idle=False, debug=False,
                 ok_timeout_ms=None, idle_timeout_ms=None):
        super().__init__(
            transport=transport,
            wait_idle=wait_idle,
            debug=debug,
            ok_timeout_ms=ok_timeout_ms,
            idle_timeout_ms=idle_timeout_ms,
        )
        self.gc = get_gcode("miromax")
        self.state_all = {"state": "-1",
                                  "angle_A": -1, "angle_B": -1, "angle_C": -1, "angle_D": -1, "angle_X": -1,
                                  "angle_Y": -1,
                                  "angle_Z": -1,
                                  "coordinate_X": -1, "coordinate_Y": -1, "coordinate_Z": -1, "coordinate_RX": -1,
                                  "coordinate_RY": -1, "coordinate_RZ": -1}
        self.gpio_state = [0, 0, 0, 0,0,0,0,0,0]

    def homing(self, mode=8, idle_timeout_ms=None):
        """Home the robot arm.

        Parameters
        ----------
        mode : int, optional
            Homing mode, default 8.
        idle_timeout_ms : int, optional
            Override Idle wait (ms); homing is slow, raise it if needed.

        Returns
        -------
        None
        """
        self.mode = mode
        self._send_motion(self._cmd_home(mode), idle_timeout_ms=idle_timeout_ms)

    def _wait_hold_settled(self, timeout_ms=None):
        """After Pause (!), wait until Hold settles to Hold:0.

        Hold:1 means still decelerating; Hold:0 means pause finished.
        Also accepts Idle if the arm was already stopped.
        """
        if timeout_ms is None:
            timeout_ms = self._idle_timeout_ms
        deadline = time.time() + timeout_ms / 1000.0
        time.sleep(0.05)
        while time.time() < deadline:
            state = self.get_state()
            if state == "Hold:0" or state == "Idle":
                return True
            time.sleep(IDLE_POLL_S)
        raise TimeoutError("Timeout waiting for Hold:0 after Pause")

    def cancel(self, idle_timeout_ms=None):
        """Stop the current robot motion (MiroMax: ! → Hold:0 → %).

        Sends Pause, waits until status reaches Hold:0 (from Hold:1), then Stop.

        Parameters
        ----------
        idle_timeout_ms : int, optional
            Override wait timeout (ms) for Hold settle and final Idle.

        Returns
        -------
        bool
            True when Idle after stop.
        """
        with self.transport.transaction():
            self.send_msg(self.gc["Pause"])
        self._wait_hold_settled(timeout_ms=idle_timeout_ms)
        with self.transport.transaction():
            self.send_msg(self.gc["Stop"])
            self._after_send_wire()
        prev = self._wait_idle
        self._wait_idle = True
        try:
            # Hold→Idle grace applies; past grace raises StatusError
            return self.wait_until_idle(idle_timeout_ms, alarm_raises=True)
        finally:
            self._wait_idle = prev

    # --- pneumatic end effectors
    # Analog channel output (0–100)

    def _pneumatic(self, value_map, num, pin):
        """Send one pneumatic analog output (shared by the 3 methods).

        Unknown ``num`` falls back to 0 (power-off)
        """
        channel = 10 if pin not in (10, 11,20,21,22,23,24,25) else pin
        self._send_motion(self._cmd_analog(channel, value_map.get(num, 0)))

    def pump_suction(self, num=0, pin=10):
        """Vacuum suction cup on the selected analog channel.

        Parameters
        ----------
        num : int
            1 suck (100), 0 power-off (0).
        pin : int, optional
            End-effector channel 10 or 11, default 10.

        Returns
        -------
        None
        """
        self._pneumatic({1: 100}, num, pin)

    def pump_gripper(self, num=0, pin=10):
        """Pneumatic gripper on the selected analog channel.

        Parameters
        ----------
        num : int
            1 open (75), 2 close (25), 0 power-off (0).
        pin : int, optional
            End-effector channel 10 or 11, default 10.

        Returns
        -------
        None
        """
        self._pneumatic({1: 75, 2: 25}, num, pin)

    def pump_soft_gripper(self, num=0, pin=10):
        """Pneumatic soft gripper; same output as ``pump_gripper``.

        Parameters
        ----------
        num : int
            1 open (75), 2 close (25), 0 power-off (0).
        pin : int, optional
            End-effector channel 10 or 11, default 10.

        Returns
        -------
        None
        """
        self._pneumatic({1: 75, 2: 25}, num, pin)

    # Electric gripper: IO 20–23; open/close/off with speed 1–5
    # open = 92.5 - speed (87.5..91.5), close = 92.5 + speed (93.5..97.5), off = 92.5
    _GRIPPER_PINS = (20, 21, 22, 23)

    def gripper(self, num=0, pin=20, speed=5):
        """Control the electric gripper on IO 20–23.

        Parameters
        ----------
        num : int
            1 open, 2 close, 0 power-off (92.5).
        pin : int, optional
            Analog IO channel 20–23 (default 20).
        speed : int, optional
            Speed level 1–5 (default 5). Open uses 92.5-speed, close uses 92.5+speed.

        Returns
        -------
        None
        """
        channel = pin if pin in self._GRIPPER_PINS else 20
        level = int(speed)
        if level < 1:
            level = 1
        elif level > 5:
            level = 5
        if num == 1:
            value = 92.5 - level
        elif num == 2:
            value = 92.5 + level
        else:
            value = 92.5
        self._send_motion(self._cmd_analog(channel, value))

    # Auto tool-changer: open M67 E24 Q0, close M67 E24 Q100
    def auto_swap_end_effector(self, num=0):
        """Open or close the auto tool-changer (IO 24).

        Parameters
        ----------
        num : int
            0 open (Q0), 1 close (Q100).

        Returns
        -------
        None
        """
        value = 100 if num == 1 else 0
        self._send_motion(self._cmd_analog(24, value))

    def pwm_write(self, num, pin=10):
        """Write PWM on the selected analog channel.

        Parameters
        ----------
        num : int
            PWM value, range 0–100.
        pin : int, optional
            End-effector channel 0 or 1, default 0.

        Returns
        -------
        None
        """
        channel = 10 if pin not in (10, 11,20,21,22,23,24,25) else pin
        self._send_motion(self._cmd_analog(channel, num))

# Backward-compatible alias
if __name__ == "__main__":
    robot = MiroMax(wait_idle=True, debug=True)
    ser = serial.Serial('COM23', 115200,timeout=1)
    robot.connect(ser, -1)

    for i in range(20):
        print(robot.get_status())

    ser.close()

