"""Harobot robot API module.
"""

import re
import time

import serial

from wlkatapython.gcode import get_gcode
from wlkatapython.robots.base import RobotBase, reject_wifi_ble


class Harobot(RobotBase):
    """
    Harobot robot API. Uses an injected transport (default: Uart).

    Supported transports for users: ``Uart`` / ``Rs485`` only (no WiFi / BLE).

    Parameters
    ----------
    transport : optional
        Transport instance with send_msg / read_message / wait_ok, etc.
        Must not be ``Wifi`` or ``Bluetooth``.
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
    _version_prefix_b = "Harobot"

    def __init__(self, transport=None, wait_idle=False, debug=False,
                 ok_timeout_ms=None, idle_timeout_ms=None):
        reject_wifi_ble(transport, "Harobot")
        super().__init__(
            transport=transport,
            wait_idle=wait_idle,
            debug=debug,
            ok_timeout_ms=ok_timeout_ms,
            idle_timeout_ms=idle_timeout_ms,
        )
        self.gc = get_gcode("harobot")
        self.state_all = {"state": "-1",
                                  "angle_A": -1, "angle_B": -1, "angle_C": -1, "angle_D": -1, "angle_X": -1,
                                  "angle_Y": -1,
                                  "angle_Z": -1,
                                  "coordinate_X": -1, "coordinate_Y": -1, "coordinate_Z": -1, "coordinate_RX": -1,
                                  "coordinate_RY": -1, "coordinate_RZ": -1}
        self.gpio_state = [0, 0, 0, 0]

    def homing(self, mode=8, idle_timeout_ms=None):
        """Home the robot arm (restarts controller first).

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
        self.restart()
        self.mode = mode
        self._send_motion(self._cmd_home(mode), idle_timeout_ms=idle_timeout_ms)

    def cancel(self):
        """Stop the current robot motion.

        Hold→Idle after cancel is expected; if still Hold after grace
        (``HOLD_GRACE_S``), raises ``StatusError``.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        self._send_motion(self.gc["Cancel"])

    def gripper(self, num, pin=0):
        """Control the gripper on the selected analog channel.

        Parameters
        ----------
        num : int
            0 close, 1 open, 2 mid.
        pin : int, optional
            End-effector channel 0 or 1, default 0.

        Returns
        -------
        None
        """
        channel = 0 if pin not in (0, 1) else pin
        if num == 1:
            value = 4
        elif num == 2:
            value = 7.5
        else:
            value = 0
        self._send_motion(self._cmd_analog(channel, value))

    def pump(self, num, pin=0):
        """Control the vacuum pump on the selected analog channel.

        Parameters
        ----------
        num : int
            0 off, 1 on, 2 blow.
        pin : int, optional
            End-effector channel 0 or 1, default 0.

        Returns
        -------
        None
        """
        channel = 0 if pin not in (0, 1) else pin
        if num == 1:
            value = 100
        elif num == 2:
            value = 50
        else:
            value = 0
        self._send_motion(self._cmd_analog(channel, value))

    def pwm_write(self, num, pin=0):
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
        channel = 0 if pin not in (0, 1) else pin
        self._send_motion(self._cmd_analog(channel, num))

# Backward-compatible alias
if __name__ == "__main__":
    robot = Harobot(wait_idle=True, debug=True)
    robot.connect(serial.Serial('COM4', 115200,timeout=1), -1)
    robot.restart()
    robot.homing()
    robot.pump(1)
    time.sleep(1)
    robot.pump(2)
    time.sleep(1)
    robot.pump(0)
    time.sleep(1)
    robot.write_angle(0,joint1=70)
    robot.write_coordinate(0,0,220)
    robot.zero()

