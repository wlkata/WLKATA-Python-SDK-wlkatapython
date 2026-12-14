# Examples

按**设备**分子目录，目录内再按**通讯方式**分文件。改各文件顶部的 `PORT` / `HOST` / `ADDRESS` 后整文件运行。

默认：UART `115200`，RS485 `38400`，WiFi TCP `7676`。

## 目录

| 设备 | 通讯 | 文件 |
|------|------|------|
| **Mirobot** | UART | [`mirobot/uart.py`](mirobot/uart.py) |
| | RS485 | [`mirobot/rs485.py`](mirobot/rs485.py) |
| **MT4 / E4** | UART | [`mt4_e4/uart.py`](mt4_e4/uart.py) |
| | RS485 | [`mt4_e4/rs485.py`](mt4_e4/rs485.py) |
| **MiroMax** | UART | [`miromax/uart.py`](miromax/uart.py) |
| | RS485 | [`miromax/rs485.py`](miromax/rs485.py) |
| | WiFi | [`miromax/wifi.py`](miromax/wifi.py) |
| | BLE | [`miromax/ble.py`](miromax/ble.py) |
| **Harobot** | UART | [`harobot/uart.py`](harobot/uart.py) |
| | RS485 | [`harobot/rs485.py`](harobot/rs485.py) |
| **MS4220** | RS485 | [`ms4220/rs485.py`](ms4220/rs485.py) |
| | WiFi 网关（与臂共 TCP） | [`ms4220/wifi_gateway.py`](ms4220/wifi_gateway.py) |
| **GUI** | — | [`gui_launch.py`](gui_launch.py) |

## 说明

- Mirobot / MT4 / E4 / Harobot：对用户仅 **UART / RS485**（无 WiFi / BLE 示例）。
- MiroMax：UART / RS485 / WiFi / BLE 均可。
- 无对应硬件的段（GPIO、离线文件、快换、第 7 轴等）可先注释。
- 绝对坐标按现场工作空间修改后再跑。
- 需要时取消文件内 `.scan()` 注释自动找口 / 主机。
