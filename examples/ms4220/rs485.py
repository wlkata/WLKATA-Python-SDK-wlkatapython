"""MS4220 + RS485 public API walkthrough (stepper driver direct).

Edit ``PORT`` / ``ADDRESS`` then run the whole file. Default baud 38400.
For a shared WiFi serial gateway with an arm, see ``wifi_gateway.py``.
"""

import time

from wlkatapython import MS4220, Rs485

PORT = "COM4"
ADDRESS = 10

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)

try:
    motor.connect(PORT, ADDRESS)

    # motor.homing()
    motor.move_position(0, 5000, speed=100)  # 0 absolute G90
    motor.move_position(1, -100, speed=50)  # 1 relative G91

    motor.move_speed(50)  # continuous jog waits ok only, not Idle
    time.sleep(2)
    motor.move_speed(-50)
    time.sleep(2)
    motor.move_speed(0)

    print("state:", motor.get_state())
    print("status:", motor.get_status())
    print("WPos:", motor.get_position())
    print("S0:", motor.get_sensor("S0"))
    print("S1:", motor.get_sensor("S1"))
    print("S2:", motor.get_sensor("S2"))

    motor.set_wait_idle(True)
    motor.set_debug(True)
    motor.set_address(ADDRESS)
    motor.send_msg("?")
    motor.wait_until_idle()
    motor.settle(0.5)
    # motor.restart()
finally:
    motor.move_speed(0)
    motor.close()
