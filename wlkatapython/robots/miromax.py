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
        When True, motion commands wait until the robot reports Idle.
    debug : bool
        Enable transport DEBUG I/O logs.
    """

    _state_attr = "state_all"
    _status_include_io = False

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
        self.send_msg(self._cmd_home(mode))
        self.wait_ok_and_idle(idle_timeout_ms=idle_timeout_ms)

    def run_file(self, file_name, num=False, idle_timeout_ms=None):
        """Run an offline program file on the controller.

        Parameters
        ----------
        file_name : str
            File name on the device.
        num : bool, optional
            True to loop the file.
        idle_timeout_ms : int, optional
            Override Idle wait (ms) for long files.

        Returns
        -------
        None
        """
        self.num = num
        if self.num == True:
            self.file_name = self.gc["RunFileLoop"] + str(file_name)
            self.send_msg(self.file_name)
        elif self.num == False:
            self.file_name = self.gc["RunFile"] + str(file_name)
            self.send_msg(self.file_name)
        else:
            self.file_name = self.gc["RunFile"] + str(file_name)
            self.send_msg(self.file_name)

        self.wait_ok_and_idle(idle_timeout_ms=idle_timeout_ms)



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
        self.send_msg(self.gc["Pause"])
        self._wait_hold_settled(timeout_ms=idle_timeout_ms)
        self.send_msg(self.gc["Stop"])
        prev = self._wait_idle
        self._wait_idle = True
        try:
            return self.wait_until_idle(idle_timeout_ms, alarm_raises=False)
        finally:
            self._wait_idle = prev

    # --- pneumatic end effectors
    # Analog channel output (0–100)

    def _pneumatic(self, value_map, num, pin):
        """Send one pneumatic analog output (shared by the 3 methods).

        Unknown ``num`` falls back to 0 (power-off)
        """
        channel = 10 if pin not in (10, 11,20,21,22,23,24,25) else pin
        self.send_msg(self._cmd_analog(channel, value_map.get(num, 0)))
        self.wait_ok_and_idle()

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
        self.send_msg(self._cmd_analog(channel, value))
        self.wait_ok_and_idle()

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
        self.send_msg(self._cmd_analog(24, value))
        self.wait_ok_and_idle()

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
        self.send_msg(self._cmd_analog(channel, num))
        self.wait_ok_and_idle()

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

    def write_coordinate(self, motion, position, x=None, y=None, z=None, a=None, b=None, c=None):
        """Cartesian motion control.

        Parameters
        ----------
        motion : int
            0 PTP (fast), 1 linear.
        position : int
            0 absolute, 1 incremental.
        x, y, z, a, b, c : optional
            End-effector coordinates.

        Returns
        -------
        None
        """
        self.motion = motion
        self.position = position
        
        if self.motion == 0:
            self.motion = self.gc["PTP"]
        elif self.motion == 1:
            self.motion = self.gc["Linear"]
        else:
            self.motion = self.gc["PTP"]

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
        if b is not None:
            self.coordinate += f"B{b}"
        if c is not None:
            self.coordinate += f"C{c}"

        prefix = self.gc["CoordMode"]
        self.cmd = f"{prefix}{self.motion}{self.position}{self.coordinate}"
        self.send_msg(self.cmd)
        self.wait_ok_and_idle()

    def speed(self, num):
        """Set motion speed.

        Parameters
        ----------
        num : int
            Speed 0–100.

        Returns
        -------
        None
        """
        self.num = self.gc["Speed"] + str(num)
        self.send_msg(self.num)
        self.wait_ok_and_idle()

    def write_angle(self, position, joint1=None, joint2=None, joint3=None, joint4=None, joint5=None, joint6=None, joint7=None):
        """Joint angle motion control.

        Parameters
        ----------
        position : int
            0 absolute, 1 incremental.
        joint1 … joint7 : optional
            Angles for axes 1–7.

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
        if joint5 is not None:
            self.angle += f"B{joint5}"
        if joint6 is not None:
            self.angle += f"C{joint6}"
        if joint7 is not None:
            self.angle += f"D{joint7}"

        # Assemble full command
        self.cmd = f"{self.gc['AngleMotion']}{self.position}{self.angle}"
        self.send_msg(self.cmd)
        self.wait_ok_and_idle()

    def write_expand(self, motion, position, d):
        """7th-axis (expand) motion.

        Parameters
        ----------
        motion : int
            0 fast, 1 linear.
        position : int
            0 absolute, 1 incremental.
        d : number
            Expand axis value.

        Returns
        -------
        None
        """
        self.motion = motion
        self.position = position
        self.coordinate = "D" + str(d)
        if self.motion == 0:
            self.motion = self.gc["Fast"]
        elif self.motion == 1:
            self.motion = self.gc["Linear"]
        else:
            self.motion = self.gc["Fast"]

        if self.position == 0:
            self.position = self.gc["abs"]
        elif self.position == 1:
            self.position = self.gc["rel"]
        else:
            self.position = self.gc["abs"]
        self.coordinate = str(self.position) + str(self.motion) + self.coordinate
        self.send_msg(self.coordinate)

        self.wait_ok_and_idle()

    def write_delay(self, num):
        """Delay on the controller for the given seconds.

        Parameters
        ----------
        num : number
            Delay in seconds.

        Returns
        -------
        None
        """
        self.num = self.gc["delay"] + " P" + str(num/1000)
        self.send_msg(self.num)
        self.wait_ok_and_idle(ok_timeout_ms=(num+1000))

    def restart(self, ok_timeout_ms=None):
        """Restart the robot controller.

        Parameters
        ----------
        ok_timeout_ms : int, optional
            Override ok wait (ms) for the restart ack.

        Returns
        -------
        None
        """
        self.send_msg(self.gc["Restart"])
        self.settle()
        self.wait_ok(ok_timeout_ms)

    # Error handling (internal)


    def get_angle(self, num):
        """Get one joint angle.

        Parameters
        ----------
        num : int
            Axis index 1–7.

        Returns
        -------
        float
            Joint angle in degrees.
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
        elif num == 5:
            return self.state_all["angle_B"]
        elif num == 6:
            return self.state_all["angle_C"]
        elif num == 7:
            return self.state_all["angle_D"]
        else:
            self._raise_param_error(self.get_angle, 2)

    def get_coordinate(self, num):
        """Get one Cartesian coordinate component.

        Parameters
        ----------
        num : int
            1–3 XYZ, 4–6 RX/RY/RZ.

        Returns
        -------
        float
            Coordinate value.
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
        elif num == 5:
            return self.state_all["coordinate_RY"]
        elif num == 6:
            return self.state_all["coordinate_RZ"]
        else:
            self._raise_param_error(self.get_coordinate, 2)

   

# Backward-compatible alias
if __name__ == "__main__":
    robot = MiroMax(wait_idle=True, debug=True)
    ser = serial.Serial('COM23', 115200,timeout=1)
    robot.connect(ser, -1)

    for i in range(20):
        print(robot.get_status())

    ser.close()

