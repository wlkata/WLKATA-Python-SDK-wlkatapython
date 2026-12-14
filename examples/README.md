# Examples

Examples are grouped **by device**, then **by transport**. Edit `PORT` / `HOST` / `ADDRESS` at the top of each file and run the whole script.

Defaults: UART `115200`, RS485 `38400`, WiFi TCP `7676`.

## Layout

| Device | Transport | File |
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
| | WiFi gateway (shared TCP with arm) | [`ms4220/wifi_gateway.py`](ms4220/wifi_gateway.py) |
| **GUI** | — | [`gui_launch.py`](gui_launch.py) |

## Notes

- Mirobot / MT4 / E4 / Harobot: **UART / RS485 only** for end users (no WiFi / BLE examples).
- MiroMax: UART / RS485 / WiFi / BLE are all supported.
- Comment out sections that need hardware you do not have (GPIO, offline files, tool changer, 7th axis, etc.).
- Adjust absolute coordinates to your workspace before running.
- Uncomment `.scan()` in a file when you want auto port / host discovery.
