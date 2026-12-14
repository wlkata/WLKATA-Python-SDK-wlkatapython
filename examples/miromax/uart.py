"""MiroMax + UART public API walkthrough.

Edit ``PORT`` then run the whole file. Default baud 115200.
"""

from wlkatapython import MiroMax, Uart

PORT = "COM22"

arm = MiroMax(transport=Uart(), wait_idle=True, debug=True)

try:
    arm.connect(PORT)

    arm.homing(mode=8)
    arm.zero()
    # arm.speed(50)
    arm.write_coordinate(0, 0, x=249, y=0, z=200, a=0, b=0, c=0)
    arm.write_coordinate(1, 1, z=-20)
    arm.write_angle(
        0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0, joint7=0
    )
    arm.write_expand(0, 0, d=0)
    arm.write_delay(1)
    # arm.cancel()

    arm.pump_suction(1, pin=10)
    arm.pump_suction(0, pin=10)
    arm.pump_gripper(1, pin=10)
    arm.pump_gripper(2, pin=10)
    arm.pump_soft_gripper(1, pin=10)
    arm.pump_soft_gripper(2, pin=10)
    arm.pwm_write(50, pin=10)

    arm.gripper(1, pin=20, speed=5)
    arm.gripper(2, pin=20, speed=5)
    arm.gripper(0, pin=20)
    arm.auto_swap_end_effector(0)
    arm.auto_swap_end_effector(1)

    # arm.run_file("demo", num=False)

    print("state:", arm.get_state())
    print("status:", arm.get_status())
    print("angle1:", arm.get_angle(1))
    print("coord Z:", arm.get_coordinate(3))

    arm.set_wait_idle(True)
    arm.set_debug(True)
    arm.send_msg("?")
    arm.wait_until_idle()
    arm.settle(0.5)
    arm.run_file("test", num=False)
    # arm.restart()
finally:
    arm.close()
