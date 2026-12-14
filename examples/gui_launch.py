"""Simple GUI jog/debug host when WlkataStudio is inconvenient (cross-model).

Top bar Link: Serial (UART/RS485) / WiFi / Bluetooth.
Mirobot / MT4 / E4 / Harobot use Serial; WiFi / BLE target MiroMax.
"""

from wlkatapython import RobotGui, launch_gui

launch_gui("Mirobot")
# launch_gui("MiroMax")
# launch_gui("MT4")
# launch_gui("E4")
# launch_gui("Harobot")

# equivalent:
# RobotGui(model_name="Mirobot").run()
