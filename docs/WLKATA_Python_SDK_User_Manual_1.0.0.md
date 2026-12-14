# Python SDK User Manual

> Technical development document  ·  Document version **V1.0.0**  ·  Release date **2026/11/26**  ·  Software **wlkatapython 1.0.0**

---

## Table of Contents

- **Must read**
  - 1.1. Python SDK overview
  - 1.2. PIP installation
  - 1.3. Communication
- **1. Python SDK overview**
  - 2.1. Import
  - 2.2. Create transport
  - 2.3. Create device (Mirobot)
  - 2.4. Connect
  - 2.5. Close connection
  - 2.6. Restart
  - 2.7. Homing
  - 2.8. Move to nominal zero
  - 2.9. Run offline file
  - 2.10. Cancel motion
  - 2.11. Air pump (Mirobot)
  - 2.12. Gripper (Mirobot)
  - 2.13. PWM (Mirobot)
  - 2.14. Raw command
  - 2.15. Firmware version
  - 2.16. Full status
  - 2.17. Motion state
  - 2.18. Joint angles
  - 2.19. Coordinates
  - 2.20. Pump / mode (Mirobot)
  - 2.21. Cartesian (Mirobot)
  - 2.22. Joint motion (Mirobot)
  - 2.23. Speed
  - 2.24. Expansion axis
  - 2.25. Delay
  - 2.26. GPIO (multi-function controller, Mirobot)
  - 2.27. Create device (E4 / MT4)
  - 2.28. Cartesian (E4 / MT4)
  - 2.29. Joint motion (E4 / MT4)
  - 2.30. Create device (MiroMax)
  - 2.31. Cartesian (MiroMax / Harobot)
  - 2.32. Joint motion (MiroMax / Harobot)
  - 2.33. MiroMax pneumatic end effector
  - 2.34. MiroMax electric gripper
  - 2.35. MiroMax auto tool changer
  - 2.36. Harobot end effector
  - 2.37. Create MS4220
  - 2.38. MS4220 connect
  - 2.39. MS4220 restart / homing
  - 2.40. MS4220 position move
  - 2.41. MS4220 speed move
  - 2.42. MS4220 status
  - 2.43. Debug GUI
  - 2.44. Device scan
  - 2.45. Exception types
- **2. Python SDK control functions**
- **3. Legacy API mapping (excerpt)**
- **4. Contact**

---

# Must read

This manual applies to wlkatapython version 1.0.0.

Change only the transport to switch links; device control APIs stay the same. UART direct use address -1; RS485 bus uses addresses 0–255. WiFi / Bluetooth (BLE) examples focus on MiroMax.

Motion wait (wait_idle=True): Mirobot / MT4 / E4 do not wait for ok after motion commands; they poll status until Idle. MiroMax / Harobot / MS4220 still wait for ok, then Idle. With wait_idle=False, motion APIs return immediately after send (except paths that always wait_ok, e.g. restart / GPIO).

Some features need the multi-function controller; if the arm is connected directly to the host PC, a few interfaces (e.g. some GPIO, offline files) may be unavailable.

Downloads and resources: https://www.wlkata.com/pages/download-center    
PyPI: https://pypi.org/project/wlkatapython/


## 1.1. Python SDK overview

This package provides Python control for WLKATA products, including:

- Mirobot / E4 / MT4 / Harobot / MiroMax arms
- MS4220 stepper motor controller
- Unified debug GUI (launch_gui)

Transport layers:

- Uart: USB/UART, default baud rate 115200, address fixed at -1
- Rs485: RS485 bus, default baud rate 38400, address 0–255
- Wifi: TCP, default port 7676 (examples target MiroMax)
- Bluetooth / BLE: Bluetooth LE (examples target MiroMax)

Depends on pyserial; optional BLE via bleak (pip install "wlkatapython[ble]").

Python 3.8 or newer is recommended.

Versions covered by this manual:

wlkatapython 1.0.0    
pyserial >= 3.5    
bleak >= 0.22.0(optional)

Classes:

- Mirobot: six-axis Mirobot and expansion axis
- E4 / MT4: four-axis arms (inherit Mirobot APIs; four Cartesian/joint axes)
- Harobot: Haro series (Cartesian G07/G01, joints G09, end effector M67)
- MiroMax: pneumatic triplet, electric gripper, auto tool changer, special cancel flow
- MS4220: single-axis stepper controller (default Rs485)


## 1.2. PIP installation

- Install the SDK

On Windows, press Win+R, type cmd, press Enter, then run:

pip install wlkatapython

- With Bluetooth LE support:

pip install "wlkatapython[ble]"

- Install from source (development):

pip install -e .    
pip install -e ".[ble]"


## 1.3. Communication

- UART: robot.connect("COM3"); address fixed -1; default baud rate 115200
- RS485: robot.connect("COM3", 1); address required; default baud rate 38400
- WiFi: robot.connect("172.16.30.54") or connect(host, 7676, address)
- BLE: robot.connect("ExBox-57F0") or a MAC address

Auto scan:

Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan()    
Or use list_devices("uart" | "rs485" | "wifi" | "ble")


# 1. Python SDK overview


## 2.1. Import

| Item | Description |
| :--- | :--- |
| **Function** | ``import wlkatapython`` |
| **Description** | Import the WLKATA Python SDK. |
| **Parameters** | None |
| **Returns** | None |


## 2.2. Create transport

| Item | Description |
| :--- | :--- |
| **Function** | ``Uart() / Rs485() / Wifi(timeout=…) / Bluetooth() / BLE()`` |
| **Description** | Create a transport instance and pass it to the arm or stepper constructor. |
| **Parameters** | - Wifi accepts timeout (seconds)<br>- Others use defaults. |
| **Returns** | Transport instance |
| **Notes** | Bluetooth and BLE are aliases. |


## 2.3. Create device (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``Mirobot(transport=None, wait_idle=False, debug=False, ok_timeout_ms=None, idle_timeout_ms=None)`` |
| **Description** | Create a Mirobot arm instance. |
| **Parameters** | - - transport: transport instance, default Uart()<br>- wait_idle: if True, motion commands poll until Idle (no ok wait)<br>- if False, return after send<br>- debug: log TX/RX when True<br>- ok_timeout_ms / idle_timeout_ms: timeouts in ms<br>- motion mainly uses idle_timeout_ms. |
| **Returns** | Mirobot instance |
| **Notes** | MT4 / E4 share the same wait policy. Legacy Mirobot_UART(block_flag, message_flag) maps to wait_idle and debug. |


## 2.4. Connect

| Item | Description |
| :--- | :--- |
| **Function** | ``connect(...)`` |
| **Description** | Connect using the current transport. |
| **Parameters** | - Uart: connect(port, address=-1, baudrate=None, timeout=None, device=None)<br>- Rs485: connect(port, address, baudrate=38400, timeout=None, device=None)<br>- Wifi: connect(host, port=7676, address=-1)<br>- Bluetooth/BLE: connect(name_or_mac, address=-1) |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```


## 2.5. Close connection

| Item | Description |
| :--- | :--- |
| **Function** | ``close()`` |
| **Description** | Release serial / TCP / BLE. On RS485 shared ports, the port closes only when the last object calls close(). |
| **Parameters** | None |
| **Returns** | None |


## 2.6. Restart

| Item | Description |
| :--- | :--- |
| **Function** | ``restart(ok_timeout_ms=None)`` |
| **Description** | Restart the controller. |
| **Parameters** | ok_timeout_ms: optional override for ok wait timeout (ms). |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.restart()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.restart()
robot.close()
```


## 2.7. Homing

| Item | Description |
| :--- | :--- |
| **Function** | ``homing(mode=8, idle_timeout_ms=None)`` |
| **Description** | Home the arm. |
| **Parameters** | - mode: homing mode, default 8<br>- idle_timeout_ms: optional Idle timeout override. |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```


## 2.8. Move to nominal zero

| Item | Description |
| :--- | :--- |
| **Function** | ``zero()`` |
| **Description** | Move joints to nominal zero. |
| **Parameters** | None |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.zero()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.zero()
robot.close()
```


## 2.9. Run offline file

| Item | Description |
| :--- | :--- |
| **Function** | ``run_file(file_name, num=False, idle_timeout_ms=None)`` |
| **Description** | Run an offline file on the controller. |
| **Parameters** | - file_name: file name<br>- num: False once, True loop<br>- idle_timeout_ms: optional timeout. |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.run_file("test", False)
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.run_file("test", False)
robot.close()
```


## 2.10. Cancel motion

| Item | Description |
| :--- | :--- |
| **Function** | ``cancel()`` |
| **Description** | Stop motion and clear buffered moves. Mirobot/Harobot/MT4/E4 send o117; MiroMax uses ! → wait Hold:0 → %. |
| **Parameters** | MiroMax also accepts idle_timeout_ms. |
| **Returns** | MiroMax returns bool; others usually return nothing |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485
import time

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.run_file("test", True)
time.sleep(5)
robot.cancel()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart
import time

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.run_file("test", True)
time.sleep(5)
robot.cancel()
robot.close()
```


## 2.11. Air pump (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``pump(num, pin=0)`` |
| **Description** | Control pump suction, blow, and off (M3 S mapping). |
| **Parameters** | - num: 0 off, 1 suction, 2 blow. pin: ignored on Mirobot (compat). |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485
import time

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.pump(1)
time.sleep(3)
robot.pump(2)
time.sleep(3)
robot.pump(0)
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart
import time

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.pump(1)
time.sleep(3)
robot.pump(2)
time.sleep(3)
robot.pump(0)
robot.close()
```


## 2.12. Gripper (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``gripper(num, pin=0)`` |
| **Description** | Control the servo gripper. |
| **Parameters** | - num: 0 off, 1 open, 2 close. pin: ignored on Mirobot. |
| **Returns** | None |


## 2.13. PWM (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``pwm_write(num, pin=0)`` |
| **Description** | Drive end-effector PWM (M3 S{num}). |
| **Parameters** | num: PWM 0–1000. pin: ignored on Mirobot. |
| **Returns** | None |


## 2.14. Raw command

| Item | Description |
| :--- | :--- |
| **Function** | ``send_msg(string)`` |
| **Description** | Send a raw command (@address added on RS485). |
| **Parameters** | string: G-code or protocol string (no newline). |
| **Returns** | None |


## 2.15. Firmware version

| Item | Description |
| :--- | :--- |
| **Function** | ``version()`` |
| **Description** | Query firmware version (mainly UART; RS485 may not work). |
| **Parameters** | None |
| **Returns** | Version string |

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
print(robot.version())
robot.close()
```


## 2.16. Full status

| Item | Description |
| :--- | :--- |
| **Function** | ``get_status()`` |
| **Description** | Query full arm status. Returns a dict on success; raises TimeoutError / StatusError / TransportError, etc. |
| **Parameters** | None |
| **Returns** | dict with state, joints, Cartesian pose, end effector, etc. |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
print(robot.get_status())
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
print(robot.get_status())
robot.close()
```


## 2.17. Motion state

| Item | Description |
| :--- | :--- |
| **Function** | ``get_state()`` |
| **Description** | Query motion state string (e.g. Idle / Run / Alarm / Hold:0). |
| **Parameters** | None |
| **Returns** | State string |


## 2.18. Joint angles

| Item | Description |
| :--- | :--- |
| **Function** | ``get_angle(num)`` |
| **Description** | Read one joint angle. |
| **Parameters** | - num: 1–6 joints<br>- 7 expansion axis (model dependent). |
| **Returns** | Angle in degrees |


## 2.19. Coordinates

| Item | Description |
| :--- | :--- |
| **Function** | ``get_coordinate(num)`` |
| **Description** | Read one Cartesian component. |
| **Parameters** | num: axis index per model status dict. |
| **Returns** | Coordinate value |


## 2.20. Pump / mode (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``get_pump() / get_mode()`` |
| **Description** | Read pump PWM-related state or current motion mode. |
| **Parameters** | None |
| **Returns** | Status value |


## 2.21. Cartesian (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)`` |
| **Description** | Cartesian motion. |
| **Parameters** | - motion: 0 rapid (G00), 1 linear (G01), 2 gate (G05)<br>- position: 0 absolute (G90), 1 relative (G91)<br>- x,y,z,a,b,c: optional pose. |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
if robot.get_state() == "Alarm":
    robot.homing()
robot.write_coordinate(0, 0, 198.6, 0, 150, 0, 0, 0)
robot.zero()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
if robot.get_state() == "Alarm":
    robot.homing()
robot.write_coordinate(0, 0, 198.6, 0, 150, 0, 0, 0)
robot.zero()
robot.close()
```


## 2.22. Joint motion (Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None, joint5=None, joint6=None)`` |
| **Description** | Joint-angle motion. |
| **Parameters** | - position: 0 absolute, 1 relative<br>- joint1…joint6: optional angles. |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.write_angle(1, 10, 0, 0, 0, 0, 0)
robot.zero()
robot.close()
```

#### Example (UART)

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_angle(1, 10, 0, 0, 0, 0, 0)
robot.zero()
robot.close()
```


## 2.23. Speed

| Item | Description |
| :--- | :--- |
| **Function** | ``speed(num)`` |
| **Description** | Set motion speed (sends F{num}). |
| **Parameters** | - - num: speed value (F command<br>- often 0–100 per firmware). |
| **Returns** | None |


## 2.24. Expansion axis

| Item | Description |
| :--- | :--- |
| **Function** | ``write_expand(motion, position, d)`` |
| **Description** | Move expansion axis (D). |
| **Parameters** | - motion: 0 rapid, 1 linear<br>- position: 0 absolute, 1 relative<br>- d: target. |
| **Returns** | None |


## 2.25. Delay

| Item | Description |
| :--- | :--- |
| **Function** | ``write_delay(num)`` |
| **Description** | Controller-side delay. |
| **Parameters** | - num: seconds (Mirobot/Harobot)<br>- MiroMax uses G04 P in milliseconds. |
| **Returns** | None |


## 2.26. GPIO (multi-function controller, Mirobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``gpio_init() / gpio_mode_write / gpio_mode_read / gpio_output_write / gpio_input_read / gpio_enable_write / gpio_enable_read / gpio_threshold_write / gpio_threshold_read / gpio_enable_file_write / gpio_enable_file_read`` |
| **Description** | GPIO read/write on multi-function controller (o130–o134). |
| **Parameters** | - name typically A0 / A1 / D0 / D1<br>- num: value to write. |
| **Returns** | Reads return fields; writes return nothing. |
| **Notes** | Requires multi-function controller; may be unavailable on direct arm link. |


## 2.27. Create device (E4 / MT4)

| Item | Description |
| :--- | :--- |
| **Function** | ``E4(...) / MT4(...)`` |
| **Description** | Create E4 or MT4; constructor matches Mirobot. |
| **Parameters** | Same as Mirobot. |
| **Returns** | E4 or MT4 instance |
| **Notes** | Same APIs as Mirobot except four axes (X Y Z A). |


## 2.28. Cartesian (E4 / MT4)

| Item | Description |
| :--- | :--- |
| **Function** | ``write_coordinate(motion, position, x=None, y=None, z=None, a=None)`` |
| **Description** | Four-axis Cartesian motion. |
| **Parameters** | - motion: 0 rapid, 1 linear, 2 gate<br>- position: 0 absolute, 1 relative<br>- x,y,z,a: optional. |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import MT4, Rs485

robot = MT4(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.write_coordinate(0, 1, 20, 20, 20, 0)
robot.close()
```

#### Example (UART)

```python
from wlkatapython import E4, Uart

robot = E4(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_coordinate(0, 1, 20, 20, 20, 0)
robot.close()
```


## 2.29. Joint motion (E4 / MT4)

| Item | Description |
| :--- | :--- |
| **Function** | ``write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None)`` |
| **Description** | Four-axis joint motion. |
| **Parameters** | - position: 0 absolute, 1 relative<br>- joint1…joint4: optional. |
| **Returns** | None |


## 2.30. Create device (MiroMax)

| Item | Description |
| :--- | :--- |
| **Function** | ``MiroMax(transport=None, wait_idle=False, debug=False, ...)`` |
| **Description** | Create MiroMax; supports Uart / Rs485 / Wifi / BLE. |
| **Parameters** | - transport / debug / timeouts like Mirobot<br>- wait_idle True: wait ok then poll until Idle (unlike Mirobot/MT4/E4). |
| **Returns** | MiroMax instance |


## 2.31. Cartesian (MiroMax / Harobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)`` |
| **Description** | Cartesian motion: motion 0 PTP (G07), 1 linear (G01). No M20 prefix. |
| **Parameters** | - - position: 0 absolute, 1 relative<br>- other coords optional. |
| **Returns** | None |

#### Example (UART)

```python
from wlkatapython import MiroMax, Uart

robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing(8)
robot.write_coordinate(0, 0, 200, 0, 150, 0, 0, 0)
robot.close()
```

#### Example (WiFi)

```python
from wlkatapython import MiroMax, Wifi

hosts = Wifi.scan()
robot = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)
robot.connect(hosts[0] if hosts else "172.16.30.54")
robot.homing(8)
robot.close()
```


## 2.32. Joint motion (MiroMax / Harobot)

| Item | Description |
| :--- | :--- |
| **Function** | ``write_angle(position, joint1=None, …, joint7=None)`` |
| **Description** | Joint motion (G09); joint7 maps to D. |
| **Parameters** | - position: 0 absolute, 1 relative. |
| **Returns** | None |


## 2.33. MiroMax pneumatic end effector

| Item | Description |
| :--- | :--- |
| **Function** | ``pump_suction(num=0, pin=10) / pump_gripper(num=0, pin=10) / pump_soft_gripper(num=0, pin=10)`` |
| **Description** | Vacuum cup / air gripper / soft gripper (M67 E{pin} Q{v}). |
| **Parameters** | pump_suction: 1 on, 0 off. pump_gripper / pump_soft_gripper: 1 open, 2 close, 0 off. pin: channel, often 10 or 11. |
| **Returns** | None |


## 2.34. MiroMax electric gripper

| Item | Description |
| :--- | :--- |
| **Function** | ``gripper(num=0, pin=20, speed=5)`` |
| **Description** | Electric gripper on channels 20–23. |
| **Parameters** | - num: 1 open, 2 close, 0 off<br>- pin: 20–23<br>- speed: 1–5. |
| **Returns** | None |


## 2.35. MiroMax auto tool changer

| Item | Description |
| :--- | :--- |
| **Function** | ``auto_swap_end_effector(num=0)`` |
| **Description** | Auto tool changer (IO24). |
| **Parameters** | - num: 0 open (Q0), 1 close (Q100). |
| **Returns** | None |


## 2.36. Harobot end effector

| Item | Description |
| :--- | :--- |
| **Function** | ``gripper(num, pin=0) / pump(num, pin=0) / pwm_write(num, pin=0)`` |
| **Description** | Harobot end effector via M67; channels 0/1. |
| **Parameters** | - gripper: 0 off, 1 open, 2 mid<br>- pump: 0 off, 1 suction, 2 blow<br>- pwm_write: 0–100. |
| **Returns** | None |

#### Example (UART)

```python
from wlkatapython import Harobot, Uart

robot = Harobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.gripper(1, pin=0)
robot.pump(1, pin=0)
robot.close()
```


## 2.37. Create MS4220

| Item | Description |
| :--- | :--- |
| **Function** | ``MS4220(transport=None, wait_idle=False, debug=False, ...)`` |
| **Description** | Create stepper controller; default transport Rs485(). |
| **Parameters** | wait_idle True: wait ok then Idle (unlike Mirobot/MT4/E4). |
| **Returns** | MS4220 instance |


## 2.38. MS4220 connect

| Item | Description |
| :--- | :--- |
| **Function** | ``connect(...)`` |
| **Description** | RS485 needs bus address; WiFi gateway: connect(host, tcp_port=7676, address=-1). |
| **Parameters** | - Rs485: connect(port, address, baudrate=38400, ...)<br>- Wifi: connect(host, tcp_port, address) |
| **Returns** | None |

#### Example (RS485)

```python
from wlkatapython import MS4220, Rs485

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)
motor.connect("COM5", 10)
motor.homing()
motor.close()
```


## 2.39. MS4220 restart / homing

| Item | Description |
| :--- | :--- |
| **Function** | ``restart() / homing()`` |
| **Description** | Restart controller; run homing. |
| **Parameters** | Optional timeouts: see source. |
| **Returns** | None |


## 2.40. MS4220 position move

| Item | Description |
| :--- | :--- |
| **Function** | ``move_position(position, num, speed=50)`` |
| **Description** | Position mode (G90/G91 G01 E{num} F{speed}). |
| **Parameters** | - position: 0 absolute, 1 relative<br>- num: target E position<br>- speed: 0–100 |
| **Returns** | None |


## 2.41. MS4220 speed move

| Item | Description |
| :--- | :--- |
| **Function** | ``move_speed(num)`` |
| **Description** | Continuous jog (G6 F{num}). |
| **Parameters** | num: -100 to 100. |
| **Returns** | None |


## 2.42. MS4220 status

| Item | Description |
| :--- | :--- |
| **Function** | ``get_status() / get_state() / get_position() / get_sensor(name)`` |
| **Description** | Query status dict, motion state, position, or sensor. |
| **Parameters** | get_sensor name depends on device status fields. |
| **Returns** | See each function |


## 2.43. Debug GUI

| Item | Description |
| :--- | :--- |
| **Function** | ``launch_gui(model_name="Mirobot") or RobotGui(model_name).run()`` |
| **Description** | Launch unified debug GUI (Serial / WiFi / Bluetooth). |
| **Parameters** | model_name: Mirobot / MiroMax / MT4 / E4 / Harobot, etc. |
| **Returns** | None |

#### Example (general)

```python
from wlkatapython import launch_gui

launch_gui("Mirobot")
```


## 2.44. Device scan

| Item | Description |
| :--- | :--- |
| **Function** | ``Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan() / list_devices(link)`` |
| **Description** | Scan ports, hosts, or BLE advertisement names. |
| **Parameters** | list_devices link: uart / rs485 / wifi / ble. |
| **Returns** | list[str] |

#### Example (general)

```python
from wlkatapython import Uart, Rs485, Wifi, BLE, list_devices

print(Uart.scan())
print(Rs485.scan())
print(Wifi.scan())
print(BLE.scan())
print(list_devices("uart"))
```


## 2.45. Exception types

| Item | Description |
| :--- | :--- |
| **Function** | ``Types: TimeoutError, StatusError, TransportError, ParameterError, ProtocolError, WlkataError`` |
| **Description** | get_status and similar raise typed exceptions (wlkatapython.exceptions). |
| **Parameters** | None |
| **Returns** | Failures raise exceptions; legacy numeric error codes are not the primary return. |


# 2. Python SDK control functions


# 3. Legacy API mapping (excerpt)

Common mappings from legacy manual 0.1.1 to 1.0.0:

| Legacy (0.1.1) | New (1.0.0) |
| :--- | :--- |
| `Mirobot_UART` | `Mirobot` |
| `E4_UART / MT4_UART` | `E4 / MT4` |
| `Harobot_UART` | `Harobot` |
| `init(serial, adr)` | `connect(...) + transport` |
| `block_flag` | `wait_idle` |
| `message_flag` | `debug` |
| `cancellation()` | `cancel()` |
| `sendMsg` | `send_msg` |
| `getStatus / getState` | `get_status / get_state` |
| `writecoordinate / writeangle` | `write_coordinate / write_angle` |
| `runFile` | `run_file` |
| `pwmWrite` | `pwm_write` |
| `Mirobot_Serial_GUI` | `launch_gui / RobotGui` |
| `wait ok + Idle after motion` | `Mirobot/MT4/E4: poll status only; MiroMax/Harobot/MS4220: ok then Idle` |


# 4. Contact

For wiring and communication details, contact WLKATA support or visit:

https://www.wlkata.com/pages/download-center
