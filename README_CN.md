# wlkatapython

[English](README.md)

---

WLKATA 机械臂及外设的 Python SDK。换通信层只换 `transport`，机型 API 不变。

- **Python 版本**：3.8+
- **许可证**：MIT
- **G-code 与驱动下载**：[WLkata 下载中心](https://www.wlkata.com/pages/download-center)

## 重要说明

本包通过 G-code 协议控制 WLKATA 系列产品（机械臂、滑轨、传送带等），通信支持 **UART / RS485**；**WiFi / Bluetooth(BLE)** 暂仅在文档中面向 **MiroMax**。部分功能需配合**多功能控制器**；若机械臂直连上位机，个别接口可能不可用。

## 支持设备

| 类名 | 产品 | 默认波特率 / 端口 | 通信方式 |
|---|---|---|---|
| `Mirobot` | Mirobot 六轴机械臂 | UART 115200 / RS485 38400 | UART / RS485 |
| `E4` | E4 四轴机械臂 | UART 115200 / RS485 38400 | UART / RS485 |
| `MT4` | MT4 机械臂 | UART 115200 / RS485 38400 | UART / RS485 |
| `Harobot` | Harobot 机械臂 | UART 115200 / RS485 38400 | UART / RS485 |
| `MiroMax` | MiroMax 机械臂 | UART 115200 / RS485 38400 | UART / RS485 / WiFi / BLE |
| `MS4220` | MS4220 步进电机控制器 | 38400（仅总线） | RS485 |

**连接说明**

| transport | `connect` 参数顺序 |
|---|---|
| `Uart` | `connect(port, address=-1, baudrate=None, timeout=None, device=None)` |
| `Rs485` | `connect(port, address, baudrate=38400, timeout=None, device=None)` |
| `Wifi` | `connect(host, port=7676, address=-1)` — **先 TCP 端口，再总线地址** |
| `Bluetooth` / `BLE` | `connect(name_or_mac, address=-1)` |

- **UART 直连**：地址固定 `-1`（无 `@` 前缀）
- **RS485 总线**：地址 `0~255`，指令自动加 `@地址` 前缀

## 安装

```bash
pip install wlkatapython
# 含蓝牙 LE：
pip install "wlkatapython[ble]"
# 或从源码：
pip install -e .
pip install -e ".[ble]"
```

依赖：`pyserial`；蓝牙可选 `bleak`。

## 快速开始

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")          # UART：地址固定 -1，波特率默认 115200
robot.homing()
robot.close()
```

### 构造参数

| 参数 | 说明 |
|---|---|
| `transport` | 传输实例；`None` 时默认 `Uart()` |
| `wait_idle=True` | 运动类指令在收到 `ok` 后继续等待 `Idle`（阻塞） |
| `debug=True` | 输出收发 DEBUG 日志；也可运行时 `set_debug(True)` |
| `ok_timeout_ms` / `idle_timeout_ms` | 默认等 ok / Idle 超时（毫秒） |

```python
robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.set_debug(False)  # 关闭 I/O 日志
```

### 自动扫描设备

```python
from wlkatapython import Uart, Rs485, Wifi, BLE

print(Uart.scan())   # VID 303A / PID 1001 → ['COM22']
print(Rs485.scan())  # VID 1A86 / PID 7523 → ['COM4']
print(Wifi.scan())   # 局域网 TCP 7676 可连 → ['172.16.30.54']
print(BLE.scan())    # 广播名 ExBox-* → ['ExBox-57F0']
```

也可用统一入口：`list_devices("uart" | "rs485" | "wifi" | "ble")`。

### 日志

SDK 使用标准库 `logging`。传输层日志名：`wlkatapython.uart` / `rs485` / `wifi` / `bluetooth`。

`debug=True` 且未配置 logging 时，会自动添加控制台 Handler：

```
2026-07-02 10:00:00 [DEBUG] wlkatapython.uart - [Mirobot COM3 addr=-1] IO write: $h\r\n
```

```python
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
```

### 状态查询与错误处理

`get_status()` **成功时返回字典**（状态、关节角、笛卡尔坐标等）。

失败抛出类型化异常：`TimeoutError` / `StatusError` / `TransportError` 等（见 `wlkatapython.exceptions`）。

```python
from wlkatapython import TimeoutError, StatusError

try:
    status = robot.get_status()
    print(status["state"], status["coordinate_X"])
except (TimeoutError, StatusError) as e:
    print("查询失败:", e)
```

指令流程（内部）：`send_msg` → `wait_ok()` → `wait_until_idle()`（`wait_idle=True` 时）。

### 通用基类方法 RobotBase

| 方法 Method | 中文说明 | English Description |
|---|---|---|
| `connect(conn, *args, **kwargs)` | 按 transport 建立连接 | Connect via injected transport |
| `close()` | 释放连接 | Close transport |
| `send_msg(string)` | 发送 G-code（RS485 自动加 @地址） | Send G-code command |
| `wait_ok(timeout_ms)` | 轮询等待 `ok` | Poll until `ok` |
| `wait_until_idle(timeout_ms)` | 阻塞等待 Idle | Wait until Idle |
| `wait_ok_and_idle(...)` | 先等 ok 再等 Idle | Wait ok then Idle |
| `set_debug(flag)` | 开关收发日志 | Toggle I/O logging |
| `set_wait_idle(flag)` | 设置是否阻塞等待运动完成 | Set blocking motion flag |
| `set_address(addr)` | 不重连，仅改总线地址 | Change bus address |
| `get_status()` / `get_state()` | 状态查询 | Status query |

## Mirobot 接线图（RS485）

<div style="text-align: center;">
  <img src="./img/img1.png" style="width: 50%;">
</div>

## Mirobot 使用示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)       # 地址 1，波特率默认 38400
robot.homing()
robot.close()
```

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.run_file("ceshi", num=False)  # False=单次，True=循环
robot.close()
```

```python
import time
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.run_file("ceshi", num=True)
time.sleep(5)
robot.cancel()
robot.close()
```

## Mirobot 接线图（UART）

<div style="text-align: center;">
  <img src="./img/img2.png" style="width: 30%;">
  <img src="./img/img3.png" style="width: 50%;">
</div>

## Mirobot 使用示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_coordinate(0, 0, x=200, y=0, z=150, a=0, b=0, c=0)
robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0)
robot.gripper(1)   # 0 关 / 1 开 / 2 半开
robot.pump(1)      # 0 关 / 1 吸 / 2 吹
robot.close()
```

## WiFi / Bluetooth 示例

```python
from wlkatapython import MiroMax, Wifi, BLE

# WiFi（默认 TCP 7676）
hosts = Wifi.scan()
robot = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)
robot.connect(hosts[0] if hosts else "172.16.30.54")
robot.homing()
robot.close()

# BLE（Bluetooth 与 BLE 为同一类）
names = BLE.scan()
robot = MiroMax(transport=BLE(), wait_idle=True, debug=True)
robot.connect(names[0] if names else "ExBox-57F0")
robot.close()
```

## 简易上位机

<div style="text-align: center;">
  <img src="./img/img4.png" style="width: 50%;">
</div>

用于在不方便安装 WlkataStudio 的设备上调试笛卡尔定位。

```python
from wlkatapython import launch_gui

launch_gui("Mirobot")   # MiroMax / MT4 / E4 / Harobot
```

## MT4 接线图（RS485）

<div style="text-align: center;">
  <img src="./img/MT4_RS485.png" style="width: 50%;">
</div>

## MT4 使用示例（RS485）

```python
from wlkatapython import MT4, Rs485

robot = MT4(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.write_coordinate(0, 0, x=198, y=0, z=210, a=0)
robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0)
robot.close()
```

## MT4 接线图（UART）

<div style="text-align: center;">
  <img src="./img/MT4_UART.png" style="width: 50%;">
</div>

## MT4 使用示例（UART）

```python
from wlkatapython import MT4, Uart

robot = MT4(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```

`E4` 与 `MT4` API 相同，替换类名即可。

## Harobot 使用说明

`Harobot` 支持回零、运动、气泵/夹爪、状态查询等。

```python
from wlkatapython import Harobot, Uart

robot = Harobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.restart()
robot.homing()
robot.pump(1)       # 打开气泵
robot.gripper(1)    # 打开夹爪
robot.write_angle(0, joint1=70)
robot.write_coordinate(0, 0, x=220)
status = robot.get_status()
robot.close()
```

### Harobot 方法说明 / Harobot API

| 方法 Method | 中文说明 | English Description | 示例 Example |
|---|---|---|---|
| `connect(...)` | 按 transport 连接 | Connect via transport | `robot.connect("COM3")` |
| `restart()` | 重启机械臂 | Restart the arm | `robot.restart()` |
| `homing(mode=8)` | 回零 | Homing | `robot.homing()` |
| `run_file(name, num)` | 执行离线文件；num=True 循环 | Run offline file | `robot.run_file("ceshi", False)` |
| `cancel()` | 停止当前运动 | Cancel motion | `robot.cancel()` |
| `gripper(num, pin=0)` | 夹爪：0关 1开 2半开 | Gripper | `robot.gripper(1)` |
| `pump(num, pin=0)` | 气泵：0关 1开 2半功率 | Pump | `robot.pump(1)` |
| `pwm_write(num, pin=0)` | PWM 输出 0~100 | PWM output | `robot.pwm_write(50)` |
| `zero()` | 角度模式回零点 | Move to zero | `robot.zero()` |
| `write_coordinate(motion, position, x,y,z,a,b,c)` | 笛卡尔；motion 0快/1直线；position 0绝对/1增量 | Cartesian motion | `robot.write_coordinate(0, 0, x=220)` |
| `speed(num)` | 速度 0~100 | Set speed | `robot.speed(50)` |
| `write_angle(position, joint1~7)` | 关节运动 | Joint motion | `robot.write_angle(0, joint1=70)` |
| `write_expand(motion, position, d)` | 第 7 轴扩展 | 7th-axis move | `robot.write_expand(0, 0, 10)` |
| `write_delay(num)` | 延时（秒） | Dwell | `robot.write_delay(2)` |
| `get_status()` | 完整状态 dict | Full status dict | `robot.get_status()` |
| `get_state()` | 状态字符串 | State string | `robot.get_state()` |
| `get_angle(num)` | 指定轴角度 | Joint angle | `robot.get_angle(1)` |
| `get_coordinate(num)` | 末端坐标分量 | Cartesian component | `robot.get_coordinate(1)` |
| `set_debug(flag)` | 开关 I/O 日志 | Toggle I/O log | `robot.set_debug(True)` |

## MiroMax 使用说明

`MiroMax` 的 `homing(mode=8)` 发送 `$h`。气动末端为三个函数；另支持电动夹爪与自动快换。

```python
from wlkatapython import MiroMax, Uart

robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM8")
robot.homing()
robot.pump_suction(1, pin=10)     # 吸盘：1 吸 / 0 断电
robot.pump_gripper(1, pin=10)     # 气动夹爪：1 开 / 2 关 / 0 断电
robot.gripper(1, pin=20, speed=5) # 电动夹爪 IO20–23
robot.auto_swap_end_effector(0)   # 快换：0 开 / 1 关
status = robot.get_status()
print(status["state"], status["coordinate_X"])
robot.close()
```

### MiroMax 方法说明 / MiroMax API

| 方法 Method | 中文说明 | English Description | 示例 Example |
|---|---|---|---|
| `connect(...)` | 按 transport 连接 | Connect via transport | `robot.connect("COM8")` |
| `homing(mode=8)` | 回零；mode=8 发 `$h` | Homing; mode=8 sends `$h` | `robot.homing()` |
| `run_file(name, num)` | 执行离线文件 | Run offline file | `robot.run_file("ceshi", False)` |
| `cancel()` | 暂停后停止（`!`→Hold:0→`%`） | Pause then stop | `robot.cancel()` |
| `pump_suction(num, pin=10)` | 气动吸盘：1 吸 100 / 0 断电 | Vacuum cup | `robot.pump_suction(1)` |
| `pump_gripper(num, pin=10)` | 气动夹爪：1 开 75 / 2 关 25 / 0 断电 | Pneumatic gripper | `robot.pump_gripper(1)` |
| `pump_soft_gripper(num, pin=10)` | 柔爪（同气动夹爪） | Soft gripper | `robot.pump_soft_gripper(1)` |
| `gripper(num, pin=20, speed=5)` | 电动夹爪 IO20–23；速度 1–5 | Electric gripper | `robot.gripper(1, 20, 5)` |
| `auto_swap_end_effector(num)` | 快换 IO24：0 开 / 1 关 | Auto tool-changer | `robot.auto_swap_end_effector(0)` |
| `pwm_write(num, pin=10)` | PWM；pin 10/11 等 | PWM output | `robot.pwm_write(50)` |
| `zero()` | 角度模式回零点 | Move to zero | `robot.zero()` |
| `write_coordinate(...)` | 笛卡尔运动 | Cartesian motion | `robot.write_coordinate(0, 0, x=220)` |
| `speed(num)` | 速度 0~100 | Set speed | `robot.speed(50)` |
| `write_angle(...)` | 关节运动 | Joint motion | `robot.write_angle(0, joint1=70)` |
| `write_expand(...)` | 第 7 轴扩展 | 7th-axis move | `robot.write_expand(0, 0, 10)` |
| `write_delay(num)` | 延时（秒） | Dwell | `robot.write_delay(2)` |
| `get_status()` / `get_state()` | 状态查询 | Status query | `robot.get_status()` |
| `get_angle(num)` / `get_coordinate(num)` | 轴角 / 坐标 | Angle / pose | `robot.get_angle(1)` |

**串口参数**：UART 115200 / 地址 `-1`；RS485 38400 / 地址 `>=0`；WiFi 默认端口 `7676`。

## MS4220 接线图（RS485）

<div style="text-align: center;">
  <img src="./img/MS4220.png" style="width: 50%;">
</div>

## MS4220 使用示例（RS485）

```python
from wlkatapython import MS4220, Rs485
import time

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)
motor.connect("COM3", 10)      # 地址必填，波特率默认 38400
motor.move_speed(100)
time.sleep(5)
motor.move_speed(-100)
time.sleep(5)
motor.move_speed(0)
motor.close()
```

完整示例见 `examples/`（索引 `examples/README.md`）。

## 版本更新（0.1.3）

- transport 注入：`Uart` / `Rs485` / `Wifi` / `Bluetooth`（别名 `BLE`）
- 默认：RS485 波特率 `38400`，WiFi TCP `7676`，BLE 特征默认 FFE1
- `Uart.scan` / `Rs485.scan` / `Wifi.scan` / `BLE.scan` 自动发现设备
- MiroMax：气动三函数、电动夹爪、自动快换、`cancel`（Hold:0 流程）
- 类型化异常：`TimeoutError` / `StatusError` / `TransportError` 等
- 统一 GUI：`launch_gui("Mirobot")`

## 联系方式

更多通信与接线说明请联系 WLKATA 技术支持，或访问 [WLkata 下载中心](https://www.wlkata.com/pages/download-center)。
