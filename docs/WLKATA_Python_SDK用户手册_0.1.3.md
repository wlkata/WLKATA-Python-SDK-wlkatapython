# Python SDK 用户手册

> 技术开发文档  ·  文档版本 **V1.0.0**  ·  发布日期 **2026/11/26**  ·  对应软件 **wlkatapython 1.0.0**

---

## 目录

- **必读**
- **1. Python SDK 简介**
  - 1.1. Python SDK 概述
  - 1.2. PIP 安装
  - 1.3. 通信方式说明
- **2. Python SDK 控制函数介绍**
  - 2.1. 调用库
  - 2.2. 创建传输对象
  - 2.3. 创建设备对象(Mirobot)
  - 2.4. 连接设备
  - 2.5. 关闭连接
  - 2.6. 重启
  - 2.7. 回零
  - 2.8. 回到初始位置（名义零位）
  - 2.9. 执行离线文件
  - 2.10. 停止当前运动
  - 2.11. 气泵控制(Mirobot)
  - 2.12. 夹爪控制(Mirobot)
  - 2.13. PWM 控制(Mirobot)
  - 2.14. 透传指令
  - 2.15. 固件版本查询
  - 2.16. 获取全部状态
  - 2.17. 获取运动状态
  - 2.18. 获取各轴角度
  - 2.19. 获取坐标
  - 2.20. 获取气泵/模式(Mirobot)
  - 2.21. 笛卡尔坐标控制(Mirobot)
  - 2.22. 角度控制(Mirobot)
  - 2.23. 速度设置
  - 2.24. 拓展轴控制
  - 2.25. 延时
  - 2.26. GPIO（多功能控制器，Mirobot）
  - 2.27. 创建设备对象(E4 / MT4)
  - 2.28. 笛卡尔坐标控制(E4 / MT4)
  - 2.29. 角度控制(E4 / MT4)
  - 2.30. 创建设备对象(MiroMax)
  - 2.31. 笛卡尔坐标控制(MiroMax / Harobot)
  - 2.32. 角度控制(MiroMax / Harobot)
  - 2.33. MiroMax 气动末端
  - 2.34. MiroMax 电动夹爪
  - 2.35. MiroMax 自动快换
  - 2.36. Harobot 末端
  - 2.37. 创建 MS4220 对象
  - 2.38. MS4220 连接
  - 2.39. MS4220 重启 / 回零
  - 2.40. MS4220 位置移动
  - 2.41. MS4220 速度移动
  - 2.42. MS4220 状态
  - 2.43. 调试 GUI
  - 2.44. 设备扫描
  - 2.45. 异常类型
- **3. 旧版 API 对照（摘录）**
- **4. 联系方式**

---

# 必读

本手册对应 wlkatapython 版本为 1.0.0。

换通信层只更换 transport，机型控制 API 保持一致。UART 直连地址为 -1；RS485 总线需设置 0~255 地址。WiFi / Bluetooth(BLE) 文档示例以 MiroMax 为主。

运动等待（wait_idle=True）：Mirobot / MT4 / E4 发完指令后不等 ok，直接查询状态直至 Idle；MiroMax / Harobot / MS4220 仍为先等 ok，再等 Idle。wait_idle=False 时运动 API 发完即返回（restart / GPIO 等直接 wait_ok 的路径除外）。

部分功能需配合多功能控制器；若机械臂直连上位机，个别接口（如部分 GPIO、离线文件）可能不可用。

下载与资料：https://www.wlkata.com/pages/download-center  
PyPI：https://pypi.org/project/wlkatapython/


# 1. Python SDK 简介


## 1.1. Python SDK 概述

本模块提供对 WLKATA 系列产品的 Python 控制能力，包括：

- Mirobot / E4 / MT4 / Harobot / MiroMax 机械臂
- MS4220 步进电机控制器
- 统一调试 GUI（launch_gui）

通信层（transport）支持：

- Uart：USB/UART，默认波特率 115200，地址固定 -1
- Rs485：RS485 总线，默认波特率 38400，地址 0~255
- Wifi：TCP，默认端口 7676（文档示例面向 MiroMax）
- Bluetooth / BLE：蓝牙 LE（文档示例面向 MiroMax）

本模块基于 pyserial；蓝牙可选依赖 bleak（pip install "wlkatapython[ble]"）。

推荐 Python 3.8 及以上。

本手册对应模块版本：

wlkatapython 1.0.0  
pyserial >= 3.5  
bleak >= 0.22.0（可选）

类说明：

- Mirobot：六轴 Mirobot 及拓展轴
- E4 / MT4：四轴机械臂（继承 Mirobot 通用能力，坐标/角度轴数为 4）
- Harobot：Haro 系列机械臂（笛卡尔 G07/G01，关节 G09，末端 M67）
- MiroMax：MiroMax 机械臂（含气动三函数、电动夹爪、自动快换、cancel 特殊流程）
- MS4220：单轴步进电机控制器（默认 Rs485）


## 1.2. PIP 安装

- 安装 SDK

在 Windows 下使用 Win+R 打开运行窗口，输入 cmd 后回车，执行：

pip install wlkatapython

- 含蓝牙 LE 支持：

pip install "wlkatapython[ble]"

- 从源码开发安装：

pip install -e .  
pip install -e ".[ble]"


## 1.3. 通信方式说明

- UART：robot.connect("COM3")，地址固定 -1，波特率默认 115200
- RS485：robot.connect("COM3", 1)，地址必填，波特率默认 38400
- WiFi：robot.connect("172.16.30.54") 或 connect(host, 7676, address)
- BLE：robot.connect("ExBox-57F0") 或 MAC 地址

自动扫描：

Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan()  
或统一入口 list_devices("uart" | "rs485" | "wifi" | "ble")


# 2. Python SDK 控制函数介绍


## 2.1. 调用库

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `import wlkatapython` |
| **函数说明** | 导入 WLKATA Python SDK。 |
| **参数说明** | 无 |
| **返回值** | 无 |


## 2.2. 创建传输对象

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `Uart() / Rs485() / Wifi(timeout=…) / Bluetooth() / BLE()` |
| **函数说明** | 创建通信层实例，注入到机械臂或步进对象的 transport 参数。 |
| **参数说明** | - Wifi 可设置 timeout（秒）<br>- 其余一般使用默认即可。 |
| **返回值** | 传输对象实例 |
| **备注** | Bluetooth 与 BLE 为同一类别名。 |


## 2.3. 创建设备对象(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `Mirobot(transport=None, wait_idle=False, debug=False, ok_timeout_ms=None, idle_timeout_ms=None)` |
| **函数说明** | 创建 Mirobot 机械臂对象。 |
| **参数说明** | - transport：传输实例，默认 Uart()<br>- wait_idle：True 时运动类指令直接查询状态直至 Idle（不等 ok）<br>- False 时发完即返回<br>- debug：True 时输出收发 DEBUG 日志<br>- ok_timeout_ms / idle_timeout_ms：等待超时（毫秒<br>- 本机型运动路径主要使用 idle_timeout_ms）。 |
| **返回值** | Mirobot 对象 |
| **备注** | MT4 / E4 继承同一等待策略。旧版 Mirobot_UART(block_flag, message_flag) 对应 wait_idle 与 debug。 |


## 2.4. 连接设备

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `connect(...)` |
| **函数说明** | 通过当前 transport 连接设备。 |
| **参数说明** | - Uart：connect(port, address=-1, baudrate=None, timeout=None, device=None)<br>- Rs485：connect(port, address, baudrate=38400, timeout=None, device=None)<br>- Wifi：connect(host, port=7676, address=-1)<br>- Bluetooth/BLE：connect(name_or_mac, address=-1) |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```


## 2.5. 关闭连接

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `close()` |
| **函数说明** | 释放串口 / TCP / BLE 连接。RS485 共享端口时，最后一个对象 close 才真正关闭端口。 |
| **参数说明** | 无 |
| **返回值** | 无 |


## 2.6. 重启

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `restart(ok_timeout_ms=None)` |
| **函数说明** | 重启控制器。 |
| **参数说明** | ok_timeout_ms：可选，覆盖等待 ok 的超时（毫秒）。 |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.restart()
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.restart()
robot.close()
```


## 2.7. 回零

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `homing(mode=8, idle_timeout_ms=None)` |
| **函数说明** | 机械臂回零。 |
| **参数说明** | - mode：回零模式，默认 8<br>- idle_timeout_ms：可选，覆盖等待 Idle 超时。 |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.close()
```


## 2.8. 回到初始位置（名义零位）

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `zero()` |
| **函数说明** | 控制机械臂运动到关节名义零位。 |
| **参数说明** | 无 |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.zero()
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.zero()
robot.close()
```


## 2.9. 执行离线文件

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `run_file(file_name, num=False, idle_timeout_ms=None)` |
| **函数说明** | 执行控制器中的离线文件。 |
| **参数说明** | - file_name：文件名<br>- num：False 执行一次，True 循环执行<br>- idle_timeout_ms：可选超时。 |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.run_file("test", False)
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.run_file("test", False)
robot.close()
```


## 2.10. 停止当前运动

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `cancel()` |
| **函数说明** | 停止当前运动并清理缓存动作。Mirobot/Harobot/MT4/E4 发送 o117；MiroMax 为 ! → 等待 Hold:0 → %。 |
| **参数说明** | MiroMax 另支持 idle_timeout_ms。 |
| **返回值** | MiroMax 返回 bool；其余一般无返回值 |

#### 示例（RS485）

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

#### 示例（UART）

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


## 2.11. 气泵控制(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `pump(num, pin=0)` |
| **函数说明** | 控制气泵吸气、吹气、关闭（M3 S 映射）。 |
| **参数说明** | - num：0 关闭<br>- 1 吸气<br>- 2 吹气。pin：Mirobot 忽略（保留参数兼容）。 |
| **返回值** | 无 |

#### 示例（RS485）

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

#### 示例（UART）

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


## 2.12. 夹爪控制(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `gripper(num, pin=0)` |
| **函数说明** | 控制舵机夹爪。 |
| **参数说明** | - num：0 断电<br>- 1 打开<br>- 2 闭合。pin：Mirobot 忽略。 |
| **返回值** | 无 |


## 2.13. PWM 控制(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `pwm_write(num, pin=0)` |
| **函数说明** | 向末端 PWM 口输出信号（M3 S{num}）。 |
| **参数说明** | num：PWM 值，范围 0~1000。pin：Mirobot 忽略。 |
| **返回值** | 无 |


## 2.14. 透传指令

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `send_msg(string)` |
| **函数说明** | 向设备发送原始指令（RS485 自动加 @地址）。 |
| **参数说明** | string：G 代码或协议字符串（不含换行）。 |
| **返回值** | 无 |


## 2.15. 固件版本查询

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `version()` |
| **函数说明** | 查询固件版本（主要支持 UART；RS485 可能不可用）。 |
| **参数说明** | 无 |
| **返回值** | 版本信息 |

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
print(robot.version())
robot.close()
```


## 2.16. 获取全部状态

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `get_status()` |
| **函数说明** | 查询机械臂完整状态。成功返回字典；失败抛出 TimeoutError / StatusError / TransportError 等。 |
| **参数说明** | 无 |
| **返回值** | dict：状态、关节角、笛卡尔坐标、末端等 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
print(robot.get_status())
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
print(robot.get_status())
robot.close()
```


## 2.17. 获取运动状态

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `get_state()` |
| **函数说明** | 查询机械臂运动状态字符串（如 Idle / Run / Alarm / Hold:0）。 |
| **参数说明** | 无 |
| **返回值** | 状态字符串 |


## 2.18. 获取各轴角度

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `get_angle(num)` |
| **函数说明** | 获取指定轴角度。 |
| **参数说明** | - num：1~6 为关节轴<br>- 7 为拓展轴（视机型）。 |
| **返回值** | 角度值（度） |


## 2.19. 获取坐标

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `get_coordinate(num)` |
| **函数说明** | 获取笛卡尔坐标分量。 |
| **参数说明** | num：对应坐标轴索引（实现依机型状态字典）。 |
| **返回值** | 坐标值 |


## 2.20. 获取气泵/模式(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `get_pump() / get_mode()` |
| **函数说明** | 读取末端气泵 PWM 相关状态，或当前运动模式。 |
| **参数说明** | 无 |
| **返回值** | 对应状态值 |


## 2.21. 笛卡尔坐标控制(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)` |
| **函数说明** | 笛卡尔坐标运动。 |
| **参数说明** | - motion：0 快速(G00)<br>- 1 直线(G01)<br>- 2 门型(G05)。position：0 绝对(G90)<br>- 1 相对(G91)。x,y,z,a,b,c：末端位姿，可选。 |
| **返回值** | 无 |

#### 示例（RS485）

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

#### 示例（UART）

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


## 2.22. 角度控制(Mirobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None, joint5=None, joint6=None)` |
| **函数说明** | 关节角度运动。 |
| **参数说明** | - position：0 绝对<br>- 1 相对。joint1…joint6：各轴角度，可选。 |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.write_angle(1, 10, 0, 0, 0, 0, 0)
robot.zero()
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_angle(1, 10, 0, 0, 0, 0, 0)
robot.zero()
robot.close()
```


## 2.23. 速度设置

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `speed(num)` |
| **函数说明** | 设置运动速度（发送 F{num}）。 |
| **参数说明** | - num：速度参数（SDK 按 F 指令下发<br>- 常用 0~100 或固件约定范围）。 |
| **返回值** | 无 |


## 2.24. 拓展轴控制

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_expand(motion, position, d)` |
| **函数说明** | 控制拓展轴（D 轴）运动。 |
| **参数说明** | - motion：0 快速<br>- 1 直线。position：0 绝对<br>- 1 相对。d：目标值。 |
| **返回值** | 无 |


## 2.25. 延时

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_delay(num)` |
| **函数说明** | 控制器侧延时。 |
| **参数说明** | - num：延时秒数（Mirobot/Harobot）<br>- MiroMax 实现按毫秒换算为 G04 P。 |
| **返回值** | 无 |


## 2.26. GPIO（多功能控制器，Mirobot）

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `gpio_init() / gpio_mode_write / gpio_mode_read / gpio_output_write / gpio_input_read / gpio_enable_write / gpio_enable_read / gpio_threshold_write / gpio_threshold_read / gpio_enable_file_write / gpio_enable_file_read` |
| **函数说明** | 多功能控制器 GPIO 相关读写（对应 o130~o134）。 |
| **参数说明** | - name 一般为 A0 / A1 / D0 / D1<br>- num 为写入值。 |
| **返回值** | 读接口返回对应字段；写接口无。 |
| **备注** | 需多功能控制器支持；直连机械臂本体时可能不可用。 |


## 2.27. 创建设备对象(E4 / MT4)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `E4(...) / MT4(...)` |
| **函数说明** | 创建 E4 或 MT4 对象。构造参数同 Mirobot。 |
| **参数说明** | 同 Mirobot。 |
| **返回值** | E4 或 MT4 对象 |
| **备注** | 除坐标/角度轴数为 4（X Y Z A）外，通用接口与 Mirobot 一致。 |


## 2.28. 笛卡尔坐标控制(E4 / MT4)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_coordinate(motion, position, x=None, y=None, z=None, a=None)` |
| **函数说明** | 四轴笛卡尔运动。 |
| **参数说明** | - motion：0 快速<br>- 1 直线<br>- 2 门型。position：0 绝对<br>- 1 相对。x,y,z,a：可选。 |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import MT4, Rs485

robot = MT4(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.write_coordinate(0, 1, 20, 20, 20, 0)
robot.close()
```

#### 示例（UART）

```python
from wlkatapython import E4, Uart

robot = E4(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_coordinate(0, 1, 20, 20, 20, 0)
robot.close()
```


## 2.29. 角度控制(E4 / MT4)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None)` |
| **函数说明** | 四轴关节运动。 |
| **参数说明** | - position：0 绝对<br>- 1 相对。joint1…joint4：可选。 |
| **返回值** | 无 |


## 2.30. 创建设备对象(MiroMax)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `MiroMax(transport=None, wait_idle=False, debug=False, ...)` |
| **函数说明** | 创建 MiroMax 对象。支持 Uart / Rs485 / Wifi / BLE。 |
| **参数说明** | - transport / debug / 超时参数含义同 Mirobot<br>- wait_idle：True 时运动类指令先等 ok，再查询状态直至 Idle（与 Mirobot/MT4/E4 不同）。 |
| **返回值** | MiroMax 对象 |


## 2.31. 笛卡尔坐标控制(MiroMax / Harobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)` |
| **函数说明** | 笛卡尔运动。motion：0 为 PTP(G07)；1 为直线(G01)。无 M20 前缀。 |
| **参数说明** | - position：0 绝对<br>- 1 相对。其余为坐标可选参数。 |
| **返回值** | 无 |

#### 示例（UART）

```python
from wlkatapython import MiroMax, Uart

robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing(8)
robot.write_coordinate(0, 0, 200, 0, 150, 0, 0, 0)
robot.close()
```

#### 示例（WiFi）

```python
from wlkatapython import MiroMax, Wifi

hosts = Wifi.scan()
robot = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)
robot.connect(hosts[0] if hosts else "172.16.30.54")
robot.homing(8)
robot.close()
```


## 2.32. 角度控制(MiroMax / Harobot)

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `write_angle(position, joint1=None, …, joint7=None)` |
| **函数说明** | 关节运动（G09）。可含 joint7→D。 |
| **参数说明** | - position：0 绝对<br>- 1 相对。 |
| **返回值** | 无 |


## 2.33. MiroMax 气动末端

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `pump_suction(num=0, pin=10) / pump_gripper(num=0, pin=10) / pump_soft_gripper(num=0, pin=10)` |
| **函数说明** | 气动吸盘 / 气爪 / 柔爪（M67 E{pin} Q{v}）。 |
| **参数说明** | pump_suction：1 吸，0 关。pump_gripper / pump_soft_gripper：1 开，2 闭，0 关。pin：通道，常用 10 或 11。 |
| **返回值** | 无 |


## 2.34. MiroMax 电动夹爪

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `gripper(num=0, pin=20, speed=5)` |
| **函数说明** | 电动夹爪，通道 20~23。 |
| **参数说明** | - num：1 开，2 闭，0 关<br>- pin：20~23<br>- speed：1~5。 |
| **返回值** | 无 |


## 2.35. MiroMax 自动快换

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `auto_swap_end_effector(num=0)` |
| **函数说明** | 自动快换（IO24）。 |
| **参数说明** | - num：0 打开(Q0)<br>- 1 关闭(Q100)。 |
| **返回值** | 无 |


## 2.36. Harobot 末端

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `gripper(num, pin=0) / pump(num, pin=0) / pwm_write(num, pin=0)` |
| **函数说明** | Harobot 末端，使用 M67，通道常用 0/1。 |
| **参数说明** | - gripper：0 关，1 开，2 中位<br>- pump：0 关，1 吸，2 吹<br>- pwm_write：0~100。 |
| **返回值** | 无 |

#### 示例（UART）

```python
from wlkatapython import Harobot, Uart

robot = Harobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.gripper(1, pin=0)
robot.pump(1, pin=0)
robot.close()
```


## 2.37. 创建 MS4220 对象

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `MS4220(transport=None, wait_idle=False, debug=False, ...)` |
| **函数说明** | 创建步进电机控制器对象。默认 transport 为 Rs485()。 |
| **参数说明** | wait_idle：True 时运动类指令先等 ok，再查询状态直至 Idle（与 Mirobot/MT4/E4 不同）。 |
| **返回值** | MS4220 对象 |


## 2.38. MS4220 连接

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `connect(...)` |
| **函数说明** | Rs485 必须提供总线地址；Wifi 网关时 connect(host, tcp_port=7676, address=-1)。 |
| **参数说明** | - Rs485：connect(port, address, baudrate=38400, ...)<br>- Wifi：connect(host, tcp_port, address) |
| **返回值** | 无 |

#### 示例（RS485）

```python
from wlkatapython import MS4220, Rs485

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)
motor.connect("COM5", 10)
motor.homing()
motor.close()
```


## 2.39. MS4220 重启 / 回零

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `restart() / homing()` |
| **函数说明** | 重启控制器；执行回零。 |
| **参数说明** | 可选超时参数见源码。 |
| **返回值** | 无 |


## 2.40. MS4220 位置移动

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `move_position(position, num, speed=50)` |
| **函数说明** | 位置模式运动（G90/G91 G01 E{num} F{speed}）。 |
| **参数说明** | - position：0 绝对<br>- 1 相对。num：目标 E 位置。speed：0~100。 |
| **返回值** | 无 |


## 2.41. MS4220 速度移动

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `move_speed(num)` |
| **函数说明** | 连续速度点动（G6 F{num}）。 |
| **参数说明** | num：-100~100。 |
| **返回值** | 无 |


## 2.42. MS4220 状态

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `get_status() / get_state() / get_position() / get_sensor(name)` |
| **函数说明** | 查询状态字典、运动状态、位置或传感器。 |
| **参数说明** | get_sensor 的 name 依设备状态字段。 |
| **返回值** | 见各函数返回值 |


## 2.43. 调试 GUI

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `launch_gui(model_name="Mirobot") 或 RobotGui(model_name).run()` |
| **函数说明** | 启动统一图形调试界面，支持 Serial / WiFi / Bluetooth。 |
| **参数说明** | model_name：Mirobot / MiroMax / MT4 / E4 / Harobot 等。 |
| **返回值** | 无 |

#### 示例（通用）

```python
from wlkatapython import launch_gui

launch_gui("Mirobot")
```


## 2.44. 设备扫描

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan() / list_devices(link)` |
| **函数说明** | 扫描可用端口、主机或蓝牙广播名。 |
| **参数说明** | list_devices 的 link：uart / rs485 / wifi / ble。 |
| **返回值** | list[str] |

#### 示例（通用）

```python
from wlkatapython import Uart, Rs485, Wifi, BLE, list_devices

print(Uart.scan())
print(Rs485.scan())
print(Wifi.scan())
print(BLE.scan())
print(list_devices("uart"))
```


## 2.45. 异常类型

| 项目 | 内容 |
| :--- | :--- |
| **函数** | `类型 TimeoutError, StatusError, TransportError, ParameterError, ProtocolError, WlkataError` |
| **函数说明** | get_status 等接口失败时抛出类型化异常（见 wlkatapython.exceptions）。 |
| **参数说明** | 无 |
| **返回值** | 以异常形式抛出，不再用旧版数字错误码作为主返回。 |


# 3. 旧版 API 对照（摘录）

旧版（0.1.1 手册）对应到新版（1.0.0）的常用名称如下。

| 旧版（0.1.1） | 新版（1.0.0） |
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
| `运动后等 ok + Idle` | `Mirobot/MT4/E4：仅查状态；MiroMax/Harobot/MS4220：先 ok 再 Idle` |


# 4. 联系方式

更多通信与接线说明请联系 WLKATA 技术支持，或访问：

https://www.wlkata.com/pages/download-center
