# wlkatapython

[English](README.md)

---

WLKATA 机械臂及外设的 Python SDK。换通信层只换 `transport`，机型 API 不变。

- **Python 版本**：3.8+
- **许可证**：MIT
- **G-code 与驱动下载**：[WLkata 下载中心](https://www.wlkata.com/pages/download-center)

## 重要说明

本包通过 G-code 协议控制 WLKATA 系列产品（机械臂、滑轨、传送带等）。**Mirobot / MT4 / E4** 对用户仅提供 **UART / RS485**（不提供 WiFi / BLE）；**WiFi / Bluetooth(BLE)** 面向 **MiroMax**。部分功能需配合**多功能控制器**；若机械臂直连上位机，个别接口可能不可用。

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
| `wait_idle=True` | 运动类指令阻塞等待 `Idle`（各机型流程见下） |
| `debug=True` | 输出收发 DEBUG 日志；也可运行时 `set_debug(True)` |
| `ok_timeout_ms` / `idle_timeout_ms` | 默认等 ok / **Idle 停滞超时**（毫秒；轴角/位姿仍在变化时会重置） |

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

`get_status()` **成功时返回字典**。失败抛出类型化异常：`TimeoutError` / `StatusError` / `TransportError` 等。

- **`get_status()` / `get_angle` / `get_coordinate` / `get_pump`**：一律发 `?`，解析完整 `<...>`
- **Mirobot / MT4 / E4 的 `get_state()` / `wait_until_idle`**：发 `o103`，回文 `State,Idle,1` + `ok`（只取运动状态）

```python
from wlkatapython import TimeoutError, StatusError

try:
    status = robot.get_status()  # ?
    print(status["state"], status["coordinate_X"])
    print(robot.get_state())     # Mirobot 族: o103
except (TimeoutError, StatusError) as e:
    print("查询失败:", e)
```

`wait_idle=True` 时运动类指令的内部等待流程：

| 机型 | 内部流程 |
|---|---|
| **Mirobot / MT4 / E4** | `send_msg` → `wait_until_idle()`（**暂不等 `ok`**，直接用 `o103` 查状态） |
| **MiroMax / Harobot / MS4220** | `send_msg` → `wait_ok()` → `wait_until_idle()` |

`wait_idle=False` 时，运动 API 在 `send_msg` 后立即返回（`restart` / GPIO 等仍直接调用 `wait_ok()` 的路径除外）。

### 通用基类方法 RobotBase

| 方法 | 说明 |
|---|---|
| `connect(conn, *args, **kwargs)` | 按 transport 建立连接 |
| `close()` | 释放连接 |
| `send_msg(string)` | 发送 G-code（RS485 自动加 @地址） |
| `wait_ok(timeout_ms)` | 轮询等待 `ok` |
| `wait_until_idle(timeout_ms)` | 阻塞等待 Idle |
| `wait_ok_and_idle(...)` | 先等 ok 再等 Idle（Mirobot 族 `homing` 单独跳过 ok） |
| `set_debug(flag)` | 开关收发日志 |
| `set_wait_idle(flag)` | 设置是否阻塞等待运动完成 |
| `set_address(addr)` | 不重连，仅改总线地址 |
| `get_status()` / `get_state()` | 状态查询 |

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
robot.run_file("test", num=False)  # False=单次，True=循环
robot.close()
```

```python
import time
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.run_file("test", num=True)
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

### Harobot 方法说明

| 方法 | 说明 | 示例 |
|---|---|---|
| `connect(...)` | 按 transport 连接 | `robot.connect("COM3")` |
| `restart()` | 重启机械臂 | `robot.restart()` |
| `homing(mode=8)` | 回零 | `robot.homing()` |
| `run_file(name, num)` | 执行离线文件；num=True 循环 | `robot.run_file("test", False)` |
| `cancel()` | 停止当前运动 | `robot.cancel()` |
| `gripper(num, pin=0)` | 夹爪：0关 1开 2半开 | `robot.gripper(1)` |
| `pump(num, pin=0)` | 气泵：0关 1开 2半功率 | `robot.pump(1)` |
| `pwm_write(num, pin=0)` | PWM 输出 0~100 | `robot.pwm_write(50)` |
| `zero()` | 角度模式回零点 | `robot.zero()` |
| `write_coordinate(motion, position, x,y,z,a,b,c)` | 笛卡尔；motion 0快/1直线；position 0绝对/1增量 | `robot.write_coordinate(0, 0, x=220)` |
| `speed(num)` | 速度 0~100 | `robot.speed(50)` |
| `write_angle(position, joint1~7)` | 关节运动 | `robot.write_angle(0, joint1=70)` |
| `write_expand(motion, position, d)` | 第 7 轴扩展 | `robot.write_expand(0, 0, 10)` |
| `write_delay(num)` | 延时（秒） | `robot.write_delay(2)` |
| `get_status()` | 完整状态 dict | `robot.get_status()` |
| `get_state()` | 状态字符串 | `robot.get_state()` |
| `get_angle(num)` | 指定轴角度 | `robot.get_angle(1)` |
| `get_coordinate(num)` | 末端坐标分量 | `robot.get_coordinate(1)` |
| `set_debug(flag)` | 开关 I/O 日志 | `robot.set_debug(True)` |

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

### MiroMax 方法说明

| 方法 | 说明 | 示例 |
|---|---|---|
| `connect(...)` | 按 transport 连接 | `robot.connect("COM8")` |
| `homing(mode=8)` | 回零；mode=8 发 `$h` | `robot.homing()` |
| `run_file(name, num)` | 执行离线文件 | `robot.run_file("test", False)` |
| `cancel()` | 暂停后停止（`!`→Hold:0→`%`） | `robot.cancel()` |
| `pump_suction(num, pin=10)` | 气动吸盘：1 吸 100 / 0 断电 | `robot.pump_suction(1)` |
| `pump_gripper(num, pin=10)` | 气动夹爪：1 开 75 / 2 关 25 / 0 断电 | `robot.pump_gripper(1)` |
| `pump_soft_gripper(num, pin=10)` | 柔爪（同气动夹爪） | `robot.pump_soft_gripper(1)` |
| `gripper(num, pin=20, speed=5)` | 电动夹爪 IO20–23；速度 1–5 | `robot.gripper(1, 20, 5)` |
| `auto_swap_end_effector(num)` | 快换 IO24：0 开 / 1 关 | `robot.auto_swap_end_effector(0)` |
| `pwm_write(num, pin=10)` | PWM；pin 10/11 等 | `robot.pwm_write(50)` |
| `zero()` | 角度模式回零点 | `robot.zero()` |
| `write_coordinate(...)` | 笛卡尔运动 | `robot.write_coordinate(0, 0, x=220)` |
| `speed(num)` | 速度 0~100 | `robot.speed(50)` |
| `write_angle(...)` | 关节运动 | `robot.write_angle(0, joint1=70)` |
| `write_expand(...)` | 第 7 轴扩展 | `robot.write_expand(0, 0, 10)` |
| `write_delay(num)` | 延时（秒） | `robot.write_delay(2)` |
| `get_status()` / `get_state()` | 状态查询 | `robot.get_status()` |
| `get_angle(num)` / `get_coordinate(num)` | 轴角 / 坐标 | `robot.get_angle(1)` |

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

## 版本更新（1.0.0）

- 相对 **0.1.3** 的稳定主版本，含协议等待与传输层等 bug 修复
- transport 注入：`Uart` / `Rs485` / `Wifi` / `Bluetooth`（别名 `BLE`）
- 共享总线事务锁；WiFi/BLE/RS485 加固（半行缓冲、死连接等）
- 默认：RS485 波特率 `38400`，WiFi TCP `7676`，BLE 特征默认 FFE1
- `Uart.scan` / `Rs485.scan` / `Wifi.scan` / `BLE.scan` 自动发现设备
- MiroMax：气动三函数、电动夹爪、自动快换、`cancel`（Hold:0 流程）
- 类型化异常：`WaitTimeoutError`（别名 `TimeoutError`）/ `StatusError` / `TransportError` 等
- 统一 GUI：`launch_gui("Mirobot")`
- Mirobot / MT4 / E4：运动类指令**暂不等 `ok`**，用 `o103` 查 Idle（`restart` / GPIO 仍 `wait_ok`）
- Mirobot / MT4 / E4 / Harobot：对用户仅 UART/RS485；状态数值解析为 float
- 示例按设备+通讯重组；增加 pytest 与 CI

## 联系方式

更多通信与接线说明请联系 WLKATA 技术支持，或访问 [WLkata 下载中心](https://www.wlkata.com/pages/download-center)。
