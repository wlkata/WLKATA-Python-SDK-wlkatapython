"""MiroMax + WiFi TCP public API walkthrough.

Edit ``HOST`` then run the whole file. Default TCP ``7676``.
``Wifi.scan()`` probes LAN hosts that accept TCP 7676.
"""

from wlkatapython import MiroMax, Wifi

# hosts = Wifi.scan()
# HOST = hosts[0] if hosts else "172.16.30.54"
HOST = "172.16.30.48"

arm = MiroMax(transport=Wifi(timeout=10.0), wait_idle=True, debug=True)

try:
    # connect(host, port=7676, address=-1) — TCP port first, then bus address
    arm.connect(HOST)
    # arm.connect(HOST, 7676, 1)
    # arm.connect(f"{HOST}:7676", address=1)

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
    # arm.set_address(-1)
    arm.send_msg("?")
    arm.wait_until_idle()
    arm.settle(0.5)
    # arm.restart()
finally:
    arm.close()
