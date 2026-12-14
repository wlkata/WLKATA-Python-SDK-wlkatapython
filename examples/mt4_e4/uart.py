"""MT4 / E4 + UART public API walkthrough (4-axis).

Edit ``PORT``; use ``MT4(...)`` instead if you need MT4. Default baud 115200.
"""

from wlkatapython import E4, MT4, Uart

PORT = "COM4"

robot = E4(transport=Uart(), wait_idle=True, debug=True)
# robot = MT4(transport=Uart(), wait_idle=True, debug=True)

try:
    robot.connect(PORT)

    robot.homing(mode=8)
    robot.zero()
    robot.write_coordinate(0, 0, x=198, y=0, z=210, a=0)
    robot.write_coordinate(1, 1, z=-10)
    robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0)
    print("version:", robot.version())
    print("angle1:", robot.get_angle(1))
    print("coord X:", robot.get_coordinate(1))

    robot.speed(50)
    robot.write_expand(0, 0, d=0)
    robot.write_delay(1)
    robot.gripper(1)
    robot.gripper(0)
    robot.pump(1)
    robot.pump(0)
    robot.pwm_write(500)
    # robot.cancel()
    # robot.run_file("demo", num=False)

    print("state:", robot.get_state())
    print("status:", robot.get_status())
    print("pump:", robot.get_pump())
    print("mode:", robot.get_mode())

    robot.set_wait_idle(True)
    robot.set_debug(True)
    robot.send_msg("?")
    robot.wait_until_idle()
    robot.settle(0.5)
    # robot.restart()
finally:
    robot.close()
