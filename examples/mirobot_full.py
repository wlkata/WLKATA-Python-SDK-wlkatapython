"""Mirobot: all public APIs

Uses Uart by default; swap transport as needed.
"""

from wlkatapython import Mirobot, Uart

PORT = "COM5"

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect(PORT)

# --- motion
robot.homing(mode=8)
robot.zero()
robot.speed(2000)
robot.write_coordinate(0, 0, x=200, y=0, z=150, a=0, b=0, c=0)  # motion, position, axes
robot.write_coordinate(1, 1, z=-10)  # linear + relative
robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0)
robot.write_expand(0, 0, d=0)   # 7th axis
robot.write_delay(1)           # seconds-ish dwell
robot.cancel()

# --- end-effector
robot.gripper(1)   # 0 close, 1 open, 2 mid
robot.gripper(0)
robot.pump(1)      # 0 off, 1 suck, 2 blow
robot.pump(0)
robot.pwm_write(500)

# --- offline file
# robot.run_file("demo", num=False)  # once
# robot.run_file("demo", num=True)   # loop

# --- status
print("state:", robot.get_state())
print("status:", robot.get_status())
print("angle1:", robot.get_angle(1))          # 1–7
print("coord X:", robot.get_coordinate(1))  # 1–3 XYZ, 4–6 RXYZ
print("pump:", robot.get_pump())
print("mode:", robot.get_mode())
print("version:", robot.version())

# --- helpers
robot.set_wait_idle(False)
robot.set_wait_idle(True)
robot.set_debug(True)
robot.send_msg("?")
robot.wait_ok()
robot.wait_until_idle()
robot.settle(0.5)

# --- GPIO (multi-function controller)
robot.gpio_init()
robot.gpio_mode_write("D1", 1)
print("gpio mode:", robot.gpio_mode_read("D1"))
robot.gpio_output_write("D1", 1)
print("gpio in:", robot.gpio_input_read("D1"))
robot.gpio_enable_write("D1", 1)
print("gpio en:", robot.gpio_enable_read("D1"))
robot.gpio_threshold_write("D1", 100)
print("gpio th:", robot.gpio_threshold_read("D1"))
robot.gpio_enable_file_write("D1", 1)
print("gpio file:", robot.gpio_enable_file_read("D1"))

# robot.restart()  # reboot controller
robot.close()
