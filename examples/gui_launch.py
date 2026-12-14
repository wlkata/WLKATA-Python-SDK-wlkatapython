"""简易上位机：不便装 WlkataStudio 时点动调试（跨机型）。

顶栏 Link：Serial（UART/RS485）/ WiFi / Bluetooth。
Mirobot / MT4 / E4 / Harobot 用 Serial；WiFi / BLE 面向 MiroMax。
"""

from wlkatapython import RobotGui, launch_gui

launch_gui("Mirobot")
# launch_gui("MiroMax")
# launch_gui("MT4")
# launch_gui("E4")
# launch_gui("Harobot")

# 等价：
# RobotGui(model_name="Mirobot").run()
