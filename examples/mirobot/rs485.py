"""Mirobot + RS485 public API walkthrough (single device).

Edit ``PORT`` / ``ADDRESS`` then run the whole file. Default baud 38400.
``Rs485.scan()`` looks for VID ``1A86`` / PID ``7523``.
See the commented block at the end for a second device on the same port.
"""

from wlkatapython import Mirobot, Rs485

# ports = Rs485.scan()
# PORT = ports[0] if ports else "COM5"
PORT = "COM4"
ADDRESS = 1

arm = Mirobot(transport=Rs485(), wait_idle=True, debug=True)

try:
    # connect(port, address, baudrate=38400, timeout=None, device=None)
    arm.connect(PORT, ADDRESS)

    # --- system / homing
    # arm.restart()
    arm.homing(mode=8)
    arm.zero()
    arm.speed(50)

    # --- motion (adjust coordinates for your cell)
    arm.write_coordinate(0, 0, x=200, y=0, z=150, a=0, b=0, c=0)
    arm.write_coordinate(1, 1, z=-10)
    arm.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0)
    arm.write_expand(0, 0, d=0)
    arm.write_delay(1)
    # arm.cancel()

    # --- end effector
    arm.gripper(1)
    arm.gripper(0)
    arm.pump(1)
    arm.pump(0)
    arm.pwm_write(500)

    # --- offline files
    # arm.run_file("test12", num=False)

    # --- status
    print("state:", arm.get_state())  # o103
    print("status:", arm.get_status())  # ?
    print("angle1:", arm.get_angle(1))
    print("coord X:", arm.get_coordinate(1))
    print("pump:", arm.get_pump())
    print("mode:", arm.get_mode())
    # print("version:", arm.version())

    # --- helpers
    arm.set_wait_idle(True)
    arm.set_debug(True)
    arm.send_msg("?")
    arm.wait_until_idle()
    arm.settle(0.5)
    # arm.set_address(3)

    # --- GPIO (multi-function controller)
    # arm.gpio_init()
    # arm.gpio_mode_write("D1", 1)
finally:
    arm.close()

# --- second device on same port (optional)
# arm2 = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
# try:
#     arm.connect(PORT, 1)
#     arm2.connect(PORT, 2)
#     print(arm.get_state(), arm2.get_state())
# finally:
#     arm.close()
#     arm2.close()
