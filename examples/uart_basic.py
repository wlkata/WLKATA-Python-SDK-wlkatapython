"""Uart transport: connect / context manager / debug / close.

Default baud 115200. Optional ``Uart.scan()`` finds VID 303A / PID 1001.
"""

from wlkatapython import MiroMax, Uart

ports = Uart.scan()
PORT = ports[0] if ports else "COM10"

# --- construct
robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.set_debug(True)          # enable I/O log later
robot.set_wait_idle(True)      # wait Idle after motion

# --- connect: port, address=-1, baudrate, timeout, device
robot.connect(PORT)            # address fixed -1 for Uart
# robot.connect(PORT, -1, 115200, 1.0)

robot.homing()
robot.zero()

print("state:", robot.get_state())
print("status:", robot.get_status())

robot.close()

# --- with auto-close
with MiroMax(transport=Uart(), wait_idle=True, debug=True) as arm:
    arm.connect(PORT)
    arm.send_msg("?")          # raw G-code
