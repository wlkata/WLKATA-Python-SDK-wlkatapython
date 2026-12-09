"""RS485 bus via WiFi serial-server (arm + MS4220 share one TCP).

Default TCP port 7676. Also see standalone MS4220 serial: ``ms4220_rs485.py``.
"""

from wlkatapython import MS4220, MiroMax, Wifi

hosts = Wifi.scan()
HOST = hosts[0] if hosts else "172.16.30.54"
TCP_PORT = 7676

# Separate Wifi() instances still share the same host:port TCP (refcount).
arm = MiroMax(transport=Wifi(timeout=10.0), wait_idle=True, debug=True)
motor = MS4220(transport=Wifi(timeout=10.0), wait_idle=True, debug=True)

try:
    arm.connect(HOST, TCP_PORT)
    motor.connect(HOST, TCP_PORT)
    arm.set_address(1)
    motor.set_address(2)

    motor.homing()
    arm.homing()
    arm.write_coordinate(0, 0, 249, 0, 200, 0, 0, 0)
    motor.move_position(0, 1000, speed=50)
finally:
    arm.close()
    motor.close()  # last close drops the TCP
