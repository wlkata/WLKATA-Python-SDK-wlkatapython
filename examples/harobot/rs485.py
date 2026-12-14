"""Harobot + RS485 public API walkthrough (UART/RS485 only; no WiFi/BLE).

Edit ``PORT`` / ``ADDRESS`` then run the whole file. Default baud 38400.
"""

from wlkatapython import Harobot, Rs485

PORT = "COM5"
ADDRESS = 1

arm = Harobot(transport=Rs485(), wait_idle=True, debug=True)

try:
    arm.connect(PORT, ADDRESS)

    arm.homing(mode=8)
    arm.zero()
    arm.speed(50)
    arm.write_coordinate(0, 0, x=249, y=0, z=200, a=0, b=0, c=0)
    arm.write_coordinate(1, 1, z=-20)
    arm.write_angle(
        0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0, joint7=0
    )
    arm.write_delay(1)
    # arm.cancel()

    arm.gripper(1)
    arm.gripper(0)
    arm.pump(1)
    arm.pump(0)
    arm.pwm_write(50)

    print("state:", arm.get_state())
    print("status:", arm.get_status())
    print("angle1:", arm.get_angle(1))
    print("coord Z:", arm.get_coordinate(3))

    arm.set_wait_idle(True)
    arm.set_debug(True)
    arm.set_address(ADDRESS)
    arm.send_msg("?")
    arm.wait_until_idle()
    arm.settle(0.5)
finally:
    arm.close()
