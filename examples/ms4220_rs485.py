"""MS4220 stepper on serial RS485 (standalone).

For arm+MS4220 on one bus via WiFi gateway, see ``wifi_rs485_gateway.py``.
"""

from wlkatapython import MS4220, Rs485

PORT = "COM5"
ADDRESS = 10

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)
# baudrate default 38400 for MS4220.connect
motor.connect(PORT, ADDRESS)
# motor.connect(PORT, ADDRESS, 38400)
# motor.connect(PORT, ADDRESS, 115200, 1.0)

motor.homing()
motor.move_position(0, 5000, speed=100)   # 0 abs G90, 1 rel G91
motor.move_position(1, -100, speed=50)
motor.move_speed(0)                       # continuous jog -100…100, then stop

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
motor.wait_ok()
motor.wait_until_idle()
motor.settle(0.5)
# motor.restart()

motor.close()

# --- with
# with MS4220(wait_idle=True, debug=True) as m:
#     m.connect(PORT, ADDRESS)
#     m.homing()
