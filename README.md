# wlkatapython

[Chinese](README_CN.md)

---

Python SDK for WLKATA robotic arms and peripherals. Swap `transport` only; robot APIs stay the same.

- **Python**: 3.8+
- **License**: MIT
- **G-code & drivers**: [WLkata Download Center](https://www.wlkata.com/pages/download-center)

## IMPORTANT

This package uses G-code to control WLKATA products. **Mirobot / MT4 / E4** expose **UART / RS485** only to users (no WiFi / BLE); **WiFi / Bluetooth (BLE)** are for **MiroMax**. Some features require a **multi-function controller**; when the arm is connected directly to a PC, certain APIs may not work.

## Supported Devices

| Class | Product | Default baud / port | Communication |
|---|---|---|---|
| `Mirobot` | Mirobot 6-axis | UART 115200 / RS485 38400 | UART / RS485 |
| `E4` | E4 4-axis | UART 115200 / RS485 38400 | UART / RS485 |
| `MT4` | MT4 | UART 115200 / RS485 38400 | UART / RS485 |
| `Harobot` | Harobot | UART 115200 / RS485 38400 | UART / RS485 |
| `MiroMax` | MiroMax | UART 115200 / RS485 38400 | UART / RS485 / WiFi / BLE |
| `MS4220` | MS4220 stepper | 38400 (bus only) | RS485 |

**Connect**

| transport | Argument order |
|---|---|
| `Uart` | `connect(port, address=-1, baudrate=None, timeout=None, device=None)` |
| `Rs485` | `connect(port, address, baudrate=38400, timeout=None, device=None)` |
| `Wifi` | `connect(host, port=7676, address=-1)` — **TCP port then bus address** |
| `Bluetooth` / `BLE` | `connect(name_or_mac, address=-1)` |

## Installation

```bash
pip install wlkatapython
pip install "wlkatapython[ble]"
# or from source:
pip install -e .
pip install -e ".[ble]"
```

## Quick Start

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```

### Constructor Flags

| Flag | Description |
|---|---|
| `transport` | Transport instance; default `Uart()` |
| `wait_idle=True` | Block until `Idle` after motion (see flow below) |
| `debug=True` | Log I/O at DEBUG; or `set_debug(True)` |
| `ok_timeout_ms` / `idle_timeout_ms` | Default ok / **Idle stall** timeouts (ms; resets while angles/pose still change) |

### Device Scan

```python
from wlkatapython import Uart, Rs485, Wifi, BLE

Uart.scan()   # VID 303A / PID 1001
Rs485.scan()  # VID 1A86 / PID 7523
Wifi.scan()   # LAN hosts with TCP 7676 open
BLE.scan()    # advertised names ExBox-*
```

Or: `list_devices("uart" | "rs485" | "wifi" | "ble")`.

### Logging

Loggers: `wlkatapython.uart` / `rs485` / `wifi` / `bluetooth`. With `debug=True` and no logging config, a console handler is added automatically.

### get_status & Errors

`get_status()` returns a dict on success. On failure it raises typed exceptions (`TimeoutError`, `StatusError`, `TransportError`, ...).

- **`get_status` / `get_angle` / `get_coordinate` / `get_pump`**: always send `?` (full `<...>` pose)
- **Mirobot / MT4 / E4 `get_state` / `wait_until_idle`**: send `o103`, reply `State,Idle,1` then `ok`

Motion wait flow when `wait_idle=True`:

| Models | Internal flow |
|---|---|
| **Mirobot / MT4 / E4** | `send_msg` → `wait_until_idle()` (**temporarily skips `ok`**; state via `o103`) |
| **MiroMax / Harobot / MS4220** | `send_msg` → `wait_ok()` → `wait_until_idle()` |

When `wait_idle=False`, motion APIs return right after `send_msg` (except paths that call `wait_ok()` directly, e.g. `restart` / GPIO).

### RobotBase API

| Method | Description |
|---|---|
| `connect(conn, *args, **kwargs)` | Connect via injected transport |
| `close()` | Close transport |
| `send_msg(string)` | Send G-code (RS485 adds @address) |
| `wait_ok` / `wait_until_idle` / `wait_ok_and_idle` | Protocol waits (Mirobot/MT4/E4 motion temporarily skips `ok`) |
| `set_debug` / `set_wait_idle` / `set_address` | Runtime options |
| `get_status` / `get_state` | Status query |

## Mirobot Wiring Diagram (RS485)

<div style="text-align: center;">
  <img src="./img/img1.png" style="width: 50%;">
</div>

## Mirobot Example Usage (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)       # address 1, baud default 38400
robot.homing()
robot.close()
```

## Mirobot Wiring Diagram (UART)

<div style="text-align: center;">
  <img src="./img/img2.png" style="width: 30%;">
  <img src="./img/img3.png" style="width: 50%;">
</div>

## Mirobot Example Usage (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_coordinate(0, 0, x=200, y=0, z=150, a=0, b=0, c=0)
robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0)
robot.gripper(1)
robot.pump(1)
robot.close()
```

## WiFi / Bluetooth Examples

```python
from wlkatapython import MiroMax, Wifi, BLE

robot = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)
robot.connect("172.16.30.54")   # TCP port default 7676
robot.close()

robot = MiroMax(transport=BLE(), wait_idle=True, debug=True)
robot.connect("ExBox-57F0")
robot.close()
```

## Simple Upper Computer

<div style="text-align: center;">
  <img src="./img/img4.png" style="width: 50%;">
</div>

```python
from wlkatapython import launch_gui
launch_gui("Mirobot")  # MiroMax / MT4 / E4 / Harobot
```

## MT4 Wiring Diagram (RS485)

<div style="text-align: center;">
  <img src="./img/MT4_RS485.png" style="width: 50%;">
</div>

## MT4 Example Usage (RS485)

```python
from wlkatapython import MT4, Rs485

robot = MT4(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.close()
```

## MT4 Wiring Diagram (UART)

<div style="text-align: center;">
  <img src="./img/MT4_UART.png" style="width: 50%;">
</div>

## MT4 Example Usage (UART)

```python
from wlkatapython import MT4, Uart

robot = MT4(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```

`E4` shares the same API as `MT4`.

## Harobot Usage

```python
from wlkatapython import Harobot, Uart

robot = Harobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.pump(1)
robot.gripper(1)
robot.write_angle(0, joint1=70)
robot.write_coordinate(0, 0, x=220)
robot.close()
```

### Harobot API

| Method | Description | Example |
|---|---|---|
| `connect(...)` | Connect via transport | `robot.connect("COM3")` |
| `homing(mode=8)` | Homing | `robot.homing()` |
| `run_file(name, num)` | Run offline file | `robot.run_file("test", False)` |
| `gripper` / `pump` / `pwm_write` | End effector | `robot.gripper(1)` |
| `write_coordinate` / `write_angle` | Cartesian / joint | `robot.write_coordinate(0, 0, x=220)` |
| `get_status` / `get_state` / `get_angle` / `get_coordinate` | Status | `robot.get_status()` |

## MiroMax Usage

```python
from wlkatapython import MiroMax, Uart

robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM8")
robot.homing()
robot.pump_suction(1, pin=10)
robot.pump_gripper(1, pin=10)
robot.gripper(1, pin=20, speed=5)
robot.auto_swap_end_effector(0)
robot.close()
```

### MiroMax API

| Method | Description | Example |
|---|---|---|
| `pump_suction` / `pump_gripper` / `pump_soft_gripper` | Pneumatic EE | `robot.pump_suction(1)` |
| `gripper(num, pin, speed)` | Electric gripper IO 20–23 | `robot.gripper(1, 20, 5)` |
| `auto_swap_end_effector(num)` | Tool-changer IO 24 | `robot.auto_swap_end_effector(0)` |
| `cancel()` | Pause then stop | `robot.cancel()` |
| `write_coordinate` / `write_angle` | Cartesian / joint | `robot.write_coordinate(0, 0, x=220)` |

**Serial**: UART 115200 / addr `-1`; RS485 38400 / addr `>=0`; WiFi TCP default `7676`.

## MS4220 Wiring Diagram (RS485)

<div style="text-align: center;">
  <img src="./img/MS4220.png" style="width: 50%;">
</div>

## MS4220 Example Usage (RS485)

```python
from wlkatapython import MS4220, Rs485
import time

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)
motor.connect("COM3", 10)
motor.move_speed(100)
time.sleep(5)
motor.move_speed(0)
motor.close()
```

See `examples/` and `examples/README.md` for full samples.

## Changelog (1.0.0)

- Stable major release over **0.1.3**, including protocol/wait and transport bug fixes
- Transport injection: `Uart` / `Rs485` / `Wifi` / `Bluetooth` (alias `BLE`)
- Shared-bus transaction locks; WiFi/BLE/RS485 hardening (half-line, dead socket, etc.)
- Defaults: RS485 baud `38400`, WiFi TCP `7676`, BLE GATT FFE1
- Device scan: `Uart.scan` / `Rs485.scan` / `Wifi.scan` / `BLE.scan`
- MiroMax pneumatic trio, electric gripper, auto tool-changer, Hold:0 cancel flow
- Typed exceptions: `WaitTimeoutError` (alias `TimeoutError`), `StatusError`, …
- Unified `launch_gui`
- Mirobot / MT4 / E4: motion temporarily **skips `wait_ok`**, polls Idle via `o103` (restart/GPIO still use `wait_ok`)
- Mirobot / MT4 / E4 / Harobot: UART/RS485 only for users; status numerics parsed as float
- Examples reorganized by device + transport; pytest suite and CI

## Contact

For wiring and protocol details, contact WLKATA support or visit the [WLkata Download Center](https://www.wlkata.com/pages/download-center).
