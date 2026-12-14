"""MT4 / E4 robot API module (extends Mirobot).
MT4
"""

import serial
import time

from wlkatapython.gcode import get_gcode
from wlkatapython.robots.mirobot import Mirobot


class MT4(Mirobot):
    """
    MT4 robot API. Inherits Mirobot and reuses its transport injection.

    Parameters
    ----------
    transport : optional
        Transport instance with send_msg / read_message / wait_ok, etc.
    wait_idle : bool
        Same as Mirobot: poll Idle without waiting for ``ok`` (temporary).
    debug : bool
        Enable transport DEBUG I/O logs.
    """

    _gcode_key = "mt4"
    _version_prefix_b = "MT4"
    _ANGLE_KEYS = {
        1: "angle_X",
        2: "angle_Y",
        3: "angle_Z",
        4: "angle_A",
        7: "angle_D",
    }
    _COORD_KEYS = {
        1: "coordinate_X",
        2: "coordinate_Y",
        3: "coordinate_Z",
        4: "coordinate_RX",
    }

    def __init__(self, transport=None, wait_idle=False, debug=False,
                 ok_timeout_ms=None, idle_timeout_ms=None):
        super().__init__(
            transport=transport,
            wait_idle=wait_idle,
            debug=debug,
            ok_timeout_ms=ok_timeout_ms,
            idle_timeout_ms=idle_timeout_ms,
        )
        self.gc = get_gcode(self._gcode_key)

    def write_coordinate(self, motion, position, x=None, y=None, z=None, a=None):
        """Cartesian motion control (4-axis MT4/E4).

        Parameters
        ----------
        motion : int
            0 fast, 1 linear, 2 gantry.
        position : int
            0 absolute, 1 incremental.
        x, y, z, a : optional
            End-effector coordinates.

        Returns
        -------
        None
        """
        self.motion = motion
        self.position = position

        if self.motion == 0:
            self.motion = self.gc["Fast"]
        elif self.motion == 1:
            self.motion = self.gc["Linear"]
        elif self.motion == 2:
            self.motion = self.gc["DoorTrack"]
        else:
            self.motion = self.gc["Fast"]

        if self.position == 0:
            self.position = self.gc["abs"]
        elif self.position == 1:
            self.position = self.gc["rel"]
        else:
            self.position = self.gc["abs"]

        self.coordinate = ""
        if x is not None:
            self.coordinate += f"X{x}"
        if y is not None:
            self.coordinate += f"Y{y}"
        if z is not None:
            self.coordinate += f"Z{z}"
        if a is not None:
            self.coordinate += f"A{a}"

        self.cmd = f"{self.gc['CoordMode']}{self.position}{self.motion}{self.coordinate}"
        self._send_motion(self.cmd)

    def write_angle(self, position, joint1=None, joint2=None, joint3=None, joint4=None):
        """Joint angle motion control (4 axes).

        Parameters
        ----------
        position : int
            0 absolute, 1 incremental.
        joint1 … joint4 : optional
            Angles for axes 1–4.

        Returns
        -------
        None
        """
        self.position = position

        if self.position == 0:
            self.position = self.gc["abs"]
        elif self.position == 1:
            self.position = self.gc["rel"]
        else:
            self.position = self.gc["abs"]

        self.angle = ""
        if joint1 is not None:
            self.angle += f"X{joint1}"
        if joint2 is not None:
            self.angle += f"Y{joint2}"
        if joint3 is not None:
            self.angle += f"Z{joint3}"
        if joint4 is not None:
            self.angle += f"A{joint4}"

        # Assemble full command
        self.cmd = f"{self.gc['AngleMode']}{self.position}{self.gc['AngleMotion']}{self.angle}"
        self._send_motion(self.cmd)

class E4(MT4):
    """
    E4 robot API — same behavior as MT4.
    """

    _gcode_key = "e4"
    _version_prefix_b = "E4"


if __name__ == "__main__":
    robot = MT4(wait_idle=True, debug=True)
    robot.connect(serial.Serial("COM4", 115200, timeout=1), -1)
    # robot.restart()
    # robot.homing()
    # robot.pump(1)
    # time.sleep(1)
    # robot.pump(2)
    # time.sleep(1)
    # robot.pump(0)
    # time.sleep(1)
    # robot.write_angle(0,joint1=90,joint2=0,joint3=0,joint4=0)
    # robot.write_coordinate(0,0,x=198,y=0,z=210,a=0)

    robot.write_angle(0, joint1=70)
    robot.write_coordinate(0, 0, z=150)
    robot.zero()
