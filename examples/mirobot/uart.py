"""Mirobot + UART public API walkthrough.

Edit ``PORT`` then run the whole file. Default baud 115200; address fixed at -1.
``Uart.scan()`` looks for VID ``303A`` / PID ``1001``.
Adjust coordinates / filenames for your setup; comment out GPIO if you have no multi-function controller.
"""

from wlkatapython import Mirobot, Uart

# ports = Uart.scan()
# PORT = ports[0] if ports else "COM4"
PORT = "COM4"

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)

try:
    # connect(port, address=-1, baudrate=None, timeout=None, device=None)
    robot.connect(PORT)
    # robot.connect(PORT, -1, 115200, 1.0)

    # --- motion
    # robot.restart()  # o100; enable if needed
    robot.homing(mode=8)
    robot.zero()
    robot.speed(50)
    robot.write_coordinate(0, 0, x=200, y=0, z=150, a=0, b=0, c=0)
    robot.write_coordinate(1, 1, z=-10)
    robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0)
    robot.write_expand(0, 0, d=0)
    robot.write_delay(1)
    # robot.cancel()

    # --- end effector
    robot.gripper(1)
    robot.gripper(0)
    robot.pump(1)
    robot.pump(0)
    robot.pwm_write(500)

    # --- offline files
    # robot.run_file("test12", num=False)
    # robot.run_file("demo", num=True)

    # --- state: get_state=o103; full pose get_status=?
    print("state:", robot.get_state())
    print("status:", robot.get_status())
    print("angle1:", robot.get_angle(1))
    print("coord X:", robot.get_coordinate(1))
    print("pump:", robot.get_pump())
    print("mode:", robot.get_mode())
    print("version:", robot.version())

    # --- helpers
    robot.set_wait_idle(True)
    robot.set_debug(True)
    robot.send_msg("?")
    robot.wait_until_idle()
    robot.settle(0.5)

    # --- GPIO (multi-function controller)
    # robot.gpio_init()
    # robot.gpio_mode_write("D1", 1)
    # print("gpio mode:", robot.gpio_mode_read("D1"))
finally:
    robot.close()

# context manager: auto-close on leaving with
# with Mirobot(transport=Uart(), wait_idle=True, debug=True) as arm:
#     arm.connect(PORT)
#     print(arm.get_state())
