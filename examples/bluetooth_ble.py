"""Bluetooth LE transport (requires bleak).

``Bluetooth`` and ``BLE`` are the same class. ``BLE.scan()`` lists ``ExBox-*``.
"""

from wlkatapython import BLE, Mirobot

names = BLE.scan()
NAME_OR_MAC = names[0] if names else "ExBox-57F0"
# NAME_OR_MAC = "AA:BB:CC:DD:EE:FF"

with Mirobot(transport=BLE(), wait_idle=True, debug=True) as robot:
    robot.connect(NAME_OR_MAC)
    # robot.connect(NAME_OR_MAC, address=-1)
    robot.homing()
    print(robot.get_status())
