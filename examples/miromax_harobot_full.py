"""MiroMax / Harobot: all public APIs

Default sample uses MiroMax + Wifi.

Pneumatic end effectors differ
  MiroMax → ``pump_suction`` / ``pump_gripper`` / ``pump_soft_gripper``
  Harobot → ``pump``
"""

from wlkatapython import Harobot, MiroMax, Rs485, Uart, Wifi

HOST = "192.168.4.1"
PORT = "COM5"

# --- pick one transport
arm = MiroMax(transport=Wifi(timeout=10.0), wait_idle=True, debug=True)
arm.connect(HOST)
# arm = MiroMax(transport=Uart(), wait_idle=True, debug=True); arm.connect(PORT)
# arm = MiroMax(transport=Rs485(), wait_idle=True, debug=True); arm.connect(PORT, 1)
# arm = Harobot(transport=Uart(), wait_idle=True, debug=True); arm.connect(PORT)

# --- motion
arm.homing(mode=8)
arm.zero()
arm.speed(50)
arm.write_coordinate(0, 0, x=249, y=0, z=200, a=0, b=0, c=0)
arm.write_coordinate(1, 1, z=-20)
arm.write_angle(
    0,
    joint1=0,
    joint2=0,
    joint3=0,
    joint4=0,
    joint5=0,
    joint6=0,
    joint7=0,
)
arm.write_expand(0, 0, d=0)
arm.write_delay(1)
arm.cancel()

# --- pneumatic end effectors (pin 10/11)
arm.pump_suction(1, pin=10)      # 1 suck 100
arm.pump_suction(0, pin=10)
arm.pump_gripper(1, pin=10)      # 1 open 75 / 2 close 25 / 0 power-off 0
arm.pump_gripper(2, pin=10)
arm.pump_soft_gripper(1, pin=10) # same as pump_gripper
arm.pump_soft_gripper(2, pin=10)
arm.pwm_write(50, pin=10)

# --- electric gripper (IO 20–23) / auto tool-changer (IO 24)
# arm.gripper(1, pin=20, speed=5)   # 1 open / 2 close / 0 off
# arm.gripper(2, pin=20, speed=5)
# arm.gripper(0, pin=20)
# arm.auto_swap_end_effector(0)     # 0 open Q0 / 1 close Q100
# arm.auto_swap_end_effector(1)

# --- offline file
# arm.run_file("demo", num=False)
# arm.run_file("demo", num=True)

# --- status
print("state:", arm.get_state())
print("status:", arm.get_status())
print("angle1:", arm.get_angle(1))
print("coord Z:", arm.get_coordinate(3))

# --- helpers
arm.set_wait_idle(True)
arm.set_debug(True)
arm.set_address(-1)  # or bus address when needed
arm.send_msg("?")
arm.wait_ok()
arm.wait_until_idle()
arm.settle(0.5)
# arm.restart()

arm.close()
