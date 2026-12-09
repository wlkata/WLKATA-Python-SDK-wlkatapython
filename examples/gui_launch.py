"""GUI entry

Top bar Link: Serial (UART/RS485) / WiFi / Bluetooth.
"""

from wlkatapython import RobotGui, launch_gui

# shortcut
launch_gui("Mirobot")
# launch_gui("MiroMax")
# launch_gui("MT4")
# launch_gui("E4")
# launch_gui("Harobot")

# or class
# RobotGui(model_name="Mirobot").run()
