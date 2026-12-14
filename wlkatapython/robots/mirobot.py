"""Mirobot robot API module.
"""

import re

import serial

from wlkatapython.gcode import get_gcode
from wlkatapython.robots.base import RobotBase, reject_wifi_ble


class Mirobot(RobotBase):
    """
    Mirobot robot API. Uses an injected transport (default: Uart).

    Supported transports for users: ``Uart`` / ``Rs485`` only (no WiFi / BLE).

    Parameters
    ----------
    transport : optional
        Transport instance with send_msg / read_message / wait_ok, etc.
        Must not be ``Wifi`` or ``Bluetooth``.
    wait_idle : bool
        When True, motion commands poll status until Idle (``o103``).
        Waiting for ``ok`` after motion is temporarily disabled for this family
        (``restart`` / GPIO write paths still use ``wait_ok``).
        When False, motion APIs return after ``send_msg``.
    debug : bool
        Enable transport DEBUG I/O logs.
    """

    _state_attr = "state_all"
    _status_include_io = True
    _status_via_o103 = True
    _version_prefix_b = "Mirobot"
    _cart_motion_first = False
    _joint_motion_first = False
    _use_ptp = False

    def __init__(self, transport=None, wait_idle=False, debug=False,
                 ok_timeout_ms=None, idle_timeout_ms=None):
        reject_wifi_ble(transport, "Mirobot / MT4 / E4")
        super().__init__(
            transport=transport,
            wait_idle=wait_idle,
            debug=debug,
            ok_timeout_ms=ok_timeout_ms,
            idle_timeout_ms=idle_timeout_ms,
        )
        self.gc = get_gcode("mirobot")
        self.state_all = {"state": "-1",
                                  "angle_A": -1, "angle_B": -1, "angle_C": -1, "angle_D": -1, "angle_X": -1,
                                  "angle_Y": -1,
                                  "angle_Z": -1,
                                  "coordinate_X": -1, "coordinate_Y": -1, "coordinate_Z": -1, "coordinate_RX": -1,
                                  "coordinate_RY": -1, "coordinate_RZ": -1,
                                  "pump": -1,
                                  "valve": -1,
                                  "mode": -1}
        self.gpio_state = [0, 0, 0, 0]

    def _after_send_wire(self, ok_timeout_ms=None):
        """Mirobot / MT4 / E4: temporarily skip ``wait_ok`` after motion.

        Was: ``self.wait_ok(ok_timeout_ms)``. Re-enable that line when firmware
        ``ok`` after motion is confirmed stable on the bench.
        """
        # self.wait_ok(ok_timeout_ms)
        return

    def wait_ok_and_idle(self, ok_timeout_ms=None, idle_timeout_ms=None, alarm_raises=True):
        """Skip ``ok``; poll Idle when ``wait_idle`` (legacy after-send path)."""
        # self.wait_ok(...)  # temporarily disabled with _after_send_wire
        return self.wait_until_idle(idle_timeout_ms, alarm_raises=alarm_raises)

    def homing(self, mode=8, idle_timeout_ms=None):
        """Home the robot arm (no ``ok`` wait; poll status until Idle).

        Parameters
        ----------
        mode : int, optional
            Homing mode, default 8.
        idle_timeout_ms : int, optional
            Override Idle stall wait (ms); homing is slow, raise it if needed.

        Returns
        -------
        None
        """
        self.mode = mode
        with self.transport.transaction():
            self.send_msg(self._cmd_home(mode))
        self.wait_until_idle(idle_timeout_ms)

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
        """Control the gripper.

        Parameters
        ----------
        num : int
            0 close, 1 open, 2 mid.
        pin : int, optional
            Ignored on Mirobot (single EE). Kept for API parity with MiroMax.

        Returns
        -------
        None
        """
        self.num = num
        if self.num == 0:
            cmd = self._cmd_ee_s(0)
        elif self.num == 1:
            cmd = self._cmd_ee_s(40)
        elif self.num == 2:
            cmd = self._cmd_ee_s(60)
        else:
            cmd = self._cmd_ee_s(0)
        self._send_motion(cmd)

    def pump(self, num, pin=0):
        """Control the vacuum pump.

        Parameters
        ----------
        num : int
            0 off, 1 on, 2 blow.
        pin : int, optional
            Ignored on Mirobot (single EE). Kept for API parity with MiroMax.

        Returns
        -------
        None
        """
        self.num = num
        if self.num == 0:
            cmd = self._cmd_ee_s(0)
        elif self.num == 1:
            cmd = self._cmd_ee_s(1000)
        elif self.num == 2:
            cmd = self._cmd_ee_s(500)
        else:
            cmd = self._cmd_ee_s(0)
        self._send_motion(cmd)

    def pwm_write(self, num, pin=0):
        """Write PWM to the end effector.

        Parameters
        ----------
        num : int
            PWM value, range 0–1000.
        pin : int, optional
            Ignored on Mirobot (single EE). Kept for API parity with MiroMax.

        Returns
        -------
        None
        """
        self._send_motion(self._cmd_ee_s(num))

    def get_pump(self):
        """Get end-effector (pump) state.

        Parameters
        ----------
        None

        Returns
        -------
        int
            Pump state from status.
        """
        self.get_status()
        return self.state_all["pump"]

    def get_mode(self):
        """Get current motion mode.

        Parameters
        ----------
        None

        Returns
        -------
        int
            Mode value from status.
        """
        self.get_status()
        return self.state_all["mode"]

    def gpio_init(self):
        """Initialize GPIO (disable all channel enables).

        Parameters
        ----------
        None

        Returns
        -------
        int
            Always 1 on success.
        """
        for i in range(0, 4):
            self.gpio_state[i] = 0
        self.var_gpio_state = (
            f"{self.gc['GpioEnable']}="
            f"{self.gpio_state[0]},{self.gpio_state[1]},"
            f"{self.gpio_state[2]},{self.gpio_state[3]}"
        )
        self._send_wait_ok(self.var_gpio_state)
        return 1

    def gpio_mode_write(self, name, num):
        """Write GPIO pin mode.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.
        num : int
            Mode value for the pin.

        Returns
        -------
        int
            Always 1 on success.
        """
        self.var_name = name.capitalize()
        self.var_num = num
        self.var_gpio_state = self._gpio_write("GpioMode", self.var_name, self.var_num)
        if self.var_gpio_state is None:
            self._raise_param_error(self.gpio_mode_write, 2)
        self._send_wait_ok(self.var_gpio_state)
        return 1

    def gpio_mode_read(self, name):
        """Read GPIO pin mode.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.

        Returns
        -------
        str
            Mode field from the controller reply.
        """
        self.var_name = name.capitalize()
        with self.transport.transaction():
            self.send_msg(self._gpio_query("GpioMode"))
            self.var_mode_num = self._read_line()
            self.var_mode_num1 = self._read_line()
        picked = self._gpio_pick_field(self.var_name, self.var_mode_num)
        if picked is False:
            self._raise_param_error(self.gpio_mode_read, 3)
        elif picked is None:
            self._raise_param_error(self.gpio_mode_read, 2)
        return picked

    def gpio_output_write(self, name, num):
        """Write GPIO digital or analog output.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.
        num : int
            Output value for the pin.

        Returns
        -------
        int
            Always 1 on success.
        """
        self.var_name = name.capitalize()
        self.var_num = num
        self.var_gpio_num = self._gpio_write("GpioOutput", self.var_name, self.var_num)
        if self.var_gpio_num is None:
            self._raise_param_error(self.gpio_output_write, 2)

        self._send_wait_ok(self.var_gpio_num)
        return 1

    def gpio_input_read(self, name):
        """Read GPIO input value.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.

        Returns
        -------
        str
            Input field from the controller reply.
        """
        self.var_name = name.capitalize()
        with self.transport.transaction():
            self.send_msg(self._gpio_query("GpioOutput"))
            self.var_mode_num = self._read_line()
            self.var_mode_num1 = self._read_line()
        picked = self._gpio_pick_field(self.var_name, self.var_mode_num, pattern=r'([\d]*),([\d]*),([\d]*),([\d]*)')
        if picked is False:
            self._raise_param_error(self.gpio_input_read, 3)
        elif picked is None:
            self._raise_param_error(self.gpio_input_read, 2)
        return picked

    def gpio_enable_write(self, name, num):
        """Write GPIO channel enable.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.
        num : int
            Enable value for the pin.

        Returns
        -------
        int
            Always 1 on success.
        """
        self.var_name = name.capitalize()
        self.var_num = num
        self.var_gpio_num = self._gpio_write("GpioEnable", self.var_name, self.var_num)
        if self.var_gpio_num is None:
            self._raise_param_error(self.gpio_enable_write, 2)

        self._send_wait_ok(self.var_gpio_num)
        return 1

    def gpio_enable_read(self, name):
        """Read GPIO channel enable.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.

        Returns
        -------
        str
            Enable field from the controller reply.
        """
        self.var_name = name.capitalize()
        with self.transport.transaction():
            self.send_msg(self._gpio_query("GpioEnable"))
            self.var_mode_num = self._read_line()
            self.var_mode_num1 = self._read_line()
        picked = self._gpio_pick_field(self.var_name, self.var_mode_num, pattern=r'^([\d]*),([\d]*),([\d]*),([\d]*)')
        if picked is False:
            self._raise_param_error(self.gpio_enable_read, 3)
        elif picked is None:
            self._raise_param_error(self.gpio_enable_read, 2)
        return picked

    def gpio_threshold_write(self, name, num):
        """Write GPIO trigger threshold.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.
        num : int
            Threshold value for the pin.

        Returns
        -------
        int
            Always 1 on success.
        """
        self.var_name = name.capitalize()
        self.var_num = num
        self.var_gpio_num = self._gpio_write("GpioThreshold", self.var_name, self.var_num)
        if self.var_gpio_num is None:
            self._raise_param_error(self.gpio_threshold_write, 2)
        self._send_wait_ok(self.var_gpio_num)
        return 1

    def gpio_threshold_read(self, name):
        """Read GPIO trigger threshold.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.

        Returns
        -------
        str
            Threshold field from the controller reply.
        """
        self.var_name = name.capitalize()
        with self.transport.transaction():
            self.send_msg(self._gpio_query("GpioThreshold"))
            self.var_mode_num = self._read_line()
            self.var_mode_num1 = self._read_line()
        picked = self._gpio_pick_field(self.var_name, self.var_mode_num, pattern=r'^([\d]*),([\d]*),([\d]*),([\d]*)*')
        if picked is False:
            self._raise_param_error(self.gpio_threshold_read, 3)
        elif picked is None:
            self._raise_param_error(self.gpio_threshold_read, 2)
        return picked

    def gpio_enable_file_write(self, name, num):
        """Write GPIO trigger file assignment.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.
        num : str or int
            File name or index for the trigger.

        Returns
        -------
        int
            Always 1 on success.
        """
        self.var_name = name.capitalize()
        self.var_num = num
        self.var_gpio_num = self._gpio_write("GpioFile", self.var_name, self.var_num)
        if self.var_gpio_num is None:
            self._raise_param_error(self.gpio_enable_file_write, 2)
        self._send_wait_ok(self.var_gpio_num)
        return 1

    def gpio_enable_file_read(self, name):
        """Read GPIO trigger file assignment.

        Parameters
        ----------
        name : str
            Pin name A0, A1, D0, or D1.

        Returns
        -------
        str
            File field from the controller reply.
        """
        self.var_name = name.capitalize()
        with self.transport.transaction():
            self.send_msg(self._gpio_query("GpioFile"))
            self.var_mode_num = self._read_line()
            self.var_mode_num1 = self._read_line()
        picked = self._gpio_pick_field(self.var_name, self.var_mode_num, pattern=r'([^,]*),([^,]*),([^,]*),([^,]*)')
        if picked is False:
            self._raise_param_error(self.gpio_enable_file_read, 3)
        elif picked is None:
            self._raise_param_error(self.gpio_enable_file_read, 2)
        return picked

if __name__ == "__main__":
    robot = Mirobot(wait_idle=True, debug=True)
    robot.connect(serial.Serial("COM5", 38400, timeout=1), 1)
    for i in range(2):
        robot.write_coordinate(0,0,220)
        robot.write_coordinate(0,0,200)