"""MS4220 + MiroMax over the same WiFi serial server (different @addresses).

Edit ``HOST`` / addresses then run the whole file. For MS4220 on RS485 direct, see ``rs485.py``.
"""

from wlkatapython import MS4220, MiroMax, Wifi

# hosts = Wifi.scan()
# HOST = hosts[0] if hosts else "172.16.30.54"
HOST = "172.16.30.54"
TCP_PORT = 7676

# two Wifi() instances still share the same host:port (refcount)
arm = MiroMax(transport=Wifi(timeout=10.0), wait_idle=True, debug=True)
motor = MS4220(transport=Wifi(timeout=10.0), wait_idle=True, debug=True)

try:
    arm.connect(HOST, TCP_PORT)
    motor.connect(HOST, TCP_PORT)
    arm.set_address(1)
    motor.set_address(2)

    print("arm:", arm.get_status())
    print("motor state:", motor.get_state())
    print("motor WPos:", motor.get_position())

    motor.homing()
    arm.homing()
    arm.write_coordinate(0, 0, x=249, y=0, z=200, a=0, b=0, c=0)
    motor.move_position(0, 1000, speed=50)
    motor.move_position(1, -100, speed=50)
finally:
    arm.close()
    motor.close()  # TCP drops only on the last close
