# Examples

Edit `PORT` / `HOST` / `ADDRESS` at the top of each file (or use `.scan()`), then run.

Defaults: UART baud `115200`, RS485 baud `38400`, WiFi TCP `7676`.

| File | Content |
|------|---------|
| `uart_basic.py` | `Uart` + `Uart.scan()` (VID `303A` / PID `1001`) |
| `rs485_multi.py` | `Rs485` + `Rs485.scan()` (VID `1A86` / PID `7523`), multi-drop |
| `wifi_tcp.py` | `Wifi` + `Wifi.scan()` (LAN TCP `7676`) |
| `bluetooth_ble.py` | `BLE` / `Bluetooth` + `BLE.scan()` (`ExBox-*`) |
| `mirobot_full.py` | **Mirobot** full API (including GPIO) |
| `miromax_harobot_full.py` | **MiroMax** / **Harobot** full API |
| `mt4_e4_full.py` | **MT4** / **E4** full API |
| `ms4220_rs485.py` | **MS4220** serial RS485 direct |
| `wifi_rs485_gateway.py` | RS485-over-WiFi: arm + MS4220 share TCP |
| `gui_launch.py` | `launch_gui` / `RobotGui` (Serial / WiFi / Bluetooth) |
