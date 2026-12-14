"""WLKATA arm Python SDK

Swap transport only; robot control logic stays the same.

    from wlkatapython import (
        Mirobot, MiroMax, Uart, Rs485, Wifi, Bluetooth,
    )

    # USB / UART (115200 baud, no bus address)
    robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
    robot.connect("COM5")

    # RS485 multi-drop; baudrate in connect (default 38400)
    arm = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
    arm2 = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
    arm.connect("COM5", 1)
    arm2.connect("COM5", 2)

    # WiFi / BLE: documented for MiroMax (not Mirobot / MT4 / E4)
    robot = MiroMax(transport=Wifi(), wait_idle=True, debug=True)
    robot.connect("192.168.4.1")
    # robot.connect("192.168.4.1", 7676, 1)

    robot = MiroMax(transport=Bluetooth(), wait_idle=True, debug=True)
    robot.connect("AA:BB:CC:DD:EE:FF")
"""

from wlkatapython.exceptions import (
    ParameterError,
    ProtocolError,
    StatusError,
    TimeoutError,
    TransportError,
    WaitTimeoutError,
    WlkataError,
)
from wlkatapython.robots.harobot import Harobot
from wlkatapython.robots.mirobot import Mirobot
from wlkatapython.robots.miromax import MiroMax
from wlkatapython.robots.ms4220 import MS4220
from wlkatapython.robots.mt4 import E4, MT4
from wlkatapython.discovery import (
    list_ble_devices,
    list_devices,
    list_rs485_ports,
    list_uart_ports,
    list_wifi_hosts,
    list_wifi_ports,
)
from wlkatapython.transport.bluetooth import BLE, Bluetooth
from wlkatapython.transport.rs485 import Rs485
from wlkatapython.transport.uart import Uart
from wlkatapython.transport.wifi import Wifi

__all__ = [
    "Uart",
    "Rs485",
    "Wifi",
    "Bluetooth",
    "BLE",
    "list_devices",
    "list_uart_ports",
    "list_rs485_ports",
    "list_wifi_hosts",
    "list_wifi_ports",
    "list_ble_devices",
    "Mirobot",
    "MiroMax",
    "MT4",
    "E4",
    "Harobot",
    "MS4220",
    "WlkataError",
    "WaitTimeoutError",
    "TimeoutError",
    "ProtocolError",
    "TransportError",
    "ParameterError",
    "StatusError",
    "launch_gui",
    "RobotGui",
]

__version__ = "1.0.0"


def __getattr__(name):
    """Lazy-load GUI so importing wlkatapython does not pull in tkinter.
    """
    if name in ("launch_gui", "RobotGui"):
        from wlkatapython.robots.gui import RobotGui, launch_gui

        return {"launch_gui": launch_gui, "RobotGui": RobotGui}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
