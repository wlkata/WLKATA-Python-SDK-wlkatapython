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
        When True, motion commands wait until the robot reports Idle.
    debug : bool
        Enable transport DEBUG I/O logs.
    """

    _gcode_key = "mt4"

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
        self.send_msg(self._cmd_home(mode))
        self.wait_ok_and_idle(idle_timeout_ms=idle_timeout_ms)

    def zero(self):
        """Move to the joint-space zero pose.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        self.send_msg(self.gc["zero"])
        self.wait_ok_and_idle()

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
        self.send_msg(self.cmd)
        self.wait_ok_and_idle()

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
        self.send_msg(self.cmd)
        self.wait_ok_and_idle()

    def get_angle(self, num):
        """Get one joint angle.

        Parameters
        ----------
        num : int
            Axis index 1–4 or 7 (expand).

        Returns
        -------
        float or str
            Joint angle in degrees, or error text if invalid.
        """
        self.num = num
        self.get_status()
        if num == 1:
            return self.state_all["angle_X"]
        elif num == 2:
            return self.state_all["angle_Y"]
        elif num == 3:
            return self.state_all["angle_Z"]
        elif num == 4:
            return self.state_all["angle_A"]
        elif num == 7:
            return self.state_all["angle_D"]
        else:
            return "parameter error/参数错误"

    def get_coordinate(self, num):
        """Get one Cartesian coordinate component.

        Parameters
        ----------
        num : int
            1–3 XYZ, 4 RX.

        Returns
        -------
        float or str
            Coordinate value, or error text if invalid.
        """
        self.num = num
        self.get_status()
        if num == 1:
            return self.state_all["coordinate_X"]
        elif num == 2:
            return self.state_all["coordinate_Y"]
        elif num == 3:
            return self.state_all["coordinate_Z"]
        elif num == 4:
            return self.state_all["coordinate_RX"]
        else:
            return "parameter error/参数错误"

    def version(self):
        """Read firmware version (UART only; not for RS485).

        Parameters
        ----------
        None

        Returns
        -------
        tuple or str
            Two version lines, or a failure message.
        """
        return self._query_version_lines("EXbox", "E4", fail_message="查询失败")


class E4(MT4):
    """
    E4 robot API — same behavior as MT4.
    """

    _gcode_key = "e4"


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
