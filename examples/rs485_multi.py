"""Rs485 transport: multi-drop, set_address.

Default baud 38400. Optional ``Rs485.scan()`` finds VID 1A86 / PID 7523.
"""

from wlkatapython import Mirobot, Rs485

ports = Rs485.scan()
PORT = ports[0] if ports else "COM5"

arm = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
arm2 = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
try:
    # connect(port, address, baudrate=38400, timeout=None, device=None)
    arm.connect(PORT, 1)
    arm2.connect(PORT, 2)  # shared port
    # arm.connect(PORT, 1, 115200, 1.0)
    arm.homing()
    arm2.homing()
    arm.set_address(3)     # change @addr without reconnect
    arm.send_msg("?")
    arm.wait_ok()
finally:
    arm.close()
    arm2.close()  # last close really closes serial
