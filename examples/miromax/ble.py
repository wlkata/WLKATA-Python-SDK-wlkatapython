"""MiroMax + Bluetooth LE public API walkthrough (requires ``pip install bleak``).

``Bluetooth`` and ``BLE`` are the same class. Edit ``NAME_OR_MAC`` then run the whole file.
``BLE.scan()`` lists advertised names ``ExBox-*``.
"""

from wlkatapython import BLE, MiroMax

# names = BLE.scan()
# NAME_OR_MAC = names[0] if names else "ExBox-57F0"
NAME_OR_MAC = "ExBox-57F0"
# NAME_OR_MAC = "AA:BB:CC:DD:EE:FF"

robot = MiroMax(transport=BLE(), wait_idle=True, debug=True)

try:
    robot.connect(NAME_OR_MAC)

    robot.homing(mode=8)
    robot.zero()
    robot.speed(4000)
    robot.write_coordinate(0, 0, x=249, y=0, z=200, a=0, b=0, c=0)
    robot.write_coordinate(1, 1, z=-20)
    robot.write_angle(
        0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0, joint7=0
    )
    robot.write_expand(0, 0, d=0)
    robot.write_delay(1)
    # robot.cancel()

    robot.pump_suction(1, pin=10)
    robot.pump_suction(0, pin=10)
    robot.pump_gripper(1, pin=10)
    robot.pump_gripper(2, pin=10)
    robot.pump_soft_gripper(1, pin=10)
    robot.pump_soft_gripper(2, pin=10)
    robot.pwm_write(50, pin=10)

    robot.gripper(1, pin=20, speed=5)
    robot.gripper(2, pin=20, speed=5)
    robot.gripper(0, pin=20)
    robot.auto_swap_end_effector(0)
    robot.auto_swap_end_effector(1)

    print("state:", robot.get_state())
    print("status:", robot.get_status())
    print("angle1:", robot.get_angle(1))
    print("coord Z:", robot.get_coordinate(3))

    robot.set_wait_idle(True)
    robot.set_debug(True)
    robot.set_address(-1)
    robot.send_msg("?")
    robot.wait_until_idle()
    robot.settle(0.5)
    robot.run_file("test", num=False)
    # robot.restart()
finally:
    robot.close()
