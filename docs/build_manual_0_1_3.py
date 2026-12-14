# -*- coding: utf-8 -*-
"""Generate WLKATA Python SDK user manual 1.0.0 (md + docx) in legacy handbook style."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT_DIR = Path(__file__).resolve().parent
VERSION = "1.0.0"
DOC_VER = "V1.0.0"
DATE = "2026/11/26"

# ---------------------------------------------------------------------------
# Content blocks: each API section uses the old handbook fields
# ---------------------------------------------------------------------------

def ex_rs485(body: str) -> str:
    return f'''from wlkatapython import Mirobot, Rs485

robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)  # 端口, 总线地址; 默认波特率 38400
{body}
robot.close()'''


def ex_uart(body: str) -> str:
    return f'''from wlkatapython import Mirobot, Uart

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")  # UART 地址固定 -1; 默认波特率 115200
{body}
robot.close()'''


SECTIONS = []


def add_chapter(title):
    SECTIONS.append({"type": "chapter", "title": title})


def add_h2(title):
    SECTIONS.append({"type": "h2", "title": title})


def add_para(*lines):
    SECTIONS.append({"type": "para", "lines": list(lines)})


def add_bullets(items):
    SECTIONS.append({"type": "bullets", "items": items})


def add_api(title, func, desc, params=None, returns=None, note=None,
            ex_rs485_code=None, ex_uart_code=None, ex_extra=None):
    SECTIONS.append({
        "type": "api",
        "title": title,
        "func": func,
        "desc": desc,
        "params": params,
        "returns": returns,
        "note": note,
        "ex_rs485": ex_rs485_code,
        "ex_uart": ex_uart_code,
        "ex_extra": ex_extra or [],
    })


# ===== Cover / must-read =====
add_chapter("必读")
add_para(
    f"如实现本手册所示的各种功能，本手册描述的 wlkatapython 版本为 {VERSION}。",
    "部分功能需配合多功能控制器；若机械臂直连上位机，个别接口可能不可用。",
    "运动等待（wait_idle=True）：Mirobot / MT4 / E4 发完指令后不等 ok，直接查询状态直至 Idle；"
    "MiroMax / Harobot / MS4220 仍为先等 ok，再等 Idle。"
    "wait_idle=False 时运动 API 发完即返回（restart / GPIO 等直接 wait_ok 的路径除外）。",
    "建议将相关产品固件升级至官网发布的对应版本，可下载 Wlkata Studio / Wlkata Lab 进行升级。",
    "更多信息与驱动下载：https://www.wlkata.com/pages/download-center",
    "PyPI：https://pypi.org/project/wlkatapython/",
)

# ===== 1 =====
add_chapter("1. Python SDK 简介")
add_h2("1.1. Python SDK 概述")
add_para(
    "本 SDK 通过 G-code 协议控制 WLKATA 系列产品（机械臂、滑轨、传送带、步进控制器等）。",
    "换通信层只换 transport，机型控制 API 保持一致。",
    "通信方式：UART / RS485；WiFi / Bluetooth(BLE) 暂仅在文档中面向 MiroMax。",
    f"本手册对应模块版本：wlkatapython {VERSION}；依赖 pyserial>=3.5；蓝牙可选 bleak（pip install \"wlkatapython[ble]\"）。",
    "推荐 Python 3.8 及以上。",
)
add_bullets([
    "Mirobot：六轴机械臂及其拓展轴（UART / RS485）",
    "E4 / MT4：四轴机械臂及其拓展轴（UART / RS485）；API 继承 Mirobot，坐标/角度轴数为 4",
    "Harobot：Haro 系列机械臂（UART / RS485）",
    "MiroMax：MiroMax 机械臂（UART / RS485 / WiFi / BLE）",
    "MS4220：单轴步进电机控制器（RS485；亦可经 WiFi 串口服务器）",
])
add_para(
    "连接约定：",
    "• UART 直连：地址固定 -1，指令不加 @ 前缀；默认波特率 115200。",
    "• RS485 总线：地址 0~255，指令自动加 @地址；默认波特率 38400。",
    "• WiFi：connect(host, port=7676, address=-1)，先 TCP 端口再总线地址。",
    "• Bluetooth/BLE：connect(广播名或 MAC, address=-1)。",
)

add_h2("1.2. PIP 安装")
add_para(
    "在 Windows 下使用 Win+R 打开运行窗口，输入 cmd 后回车。",
    "在命令提示符中输入：",
)
add_para("pip install wlkatapython")
add_para("若需要蓝牙 LE 支持：")
add_para('pip install "wlkatapython[ble]"')
add_para("联网后回车即可自动安装。")

# ===== 2 common / transport =====
add_chapter("2. Python SDK 控制函数介绍")

add_h2("2.1. 调用库")
add_api(
    "2.1. 调用库",
    "from wlkatapython import Mirobot, Uart, Rs485, ...",
    "导入 WLKATA Python SDK。",
    params="按需导入机型类与 transport 类。",
    returns="无",
    note="常用导出：Mirobot / MiroMax / MT4 / E4 / Harobot / MS4220；Uart / Rs485 / Wifi / Bluetooth / BLE；list_devices 等。",
)

add_h2("2.2. 传输层与连接")
add_api(
    "2.2.1. 创建传输对象",
    "Uart() / Rs485() / Wifi(timeout=...) / Bluetooth() 或 BLE()",
    "创建通信传输实例，注入到机型类的 transport 参数。",
    params="Wifi 可设置 timeout（秒）；其余一般无必填构造参数。",
    returns="transport 实例",
)

add_api(
    "2.2.2. 连接设备",
    "connect(...)",
    "按当前 transport 建立连接。",
    params=(
        "Uart：connect(port, address=-1, baudrate=None, timeout=None, device=None)\n"
        "Rs485：connect(port, address, baudrate=38400, timeout=None, device=None)\n"
        "Wifi：connect(host, port=7676, address=-1)\n"
        "Bluetooth/BLE：connect(name_or_mac, address=-1)"
    ),
    returns="无",
    note="device 仅用于日志标识；RS485 必须提供总线地址。",
    ex_rs485_code=ex_rs485("robot.homing()"),
    ex_uart_code=ex_uart("robot.homing()"),
    ex_extra=[
        ("示例（WiFi，MiroMax）", '''from wlkatapython import MiroMax, Wifi

robot = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)
robot.connect("172.16.30.54")       # 默认 TCP 7676
# robot.connect("172.16.30.54", 7676, 1)
robot.homing()
robot.close()'''),
        ("示例（BLE，MiroMax）", '''from wlkatapython import MiroMax, BLE

robot = MiroMax(transport=BLE(), wait_idle=True, debug=True)
robot.connect("ExBox-57F0")  # 或 MAC 地址
robot.homing()
robot.close()'''),
    ],
)

add_api(
    "2.2.3. 关闭连接",
    "close()",
    "关闭当前连接并释放资源。",
    params="无",
    returns="无",
)

add_api(
    "2.2.4. 自动扫描设备",
    'Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan()\nlist_devices("uart"|"rs485"|"wifi"|"ble")',
    "扫描本机可用端口、局域网 WiFi 主机或 BLE 广播名。",
    params='list_devices(link)：link 为 "uart" / "rs485" / "wifi" / "ble"。',
    returns="list[str]，如 COM 口、IP 或 ExBox-* 名称。",
    note="Uart 默认匹配 VID 303A/PID 1001；Rs485 匹配 VID 1A86/PID 7523；Wifi 探测 TCP 7676；BLE 匹配 ExBox-*。",
    ex_uart_code='''from wlkatapython import Uart, Rs485, Wifi, BLE, list_devices

print(Uart.scan())
print(Rs485.scan())
print(Wifi.scan())
print(BLE.scan())
print(list_devices("uart"))''',
)

# ===== Mirobot =====
add_h2("2.3. Mirobot")

add_api(
    "2.3.1. 创建机械臂对象(Mirobot)",
    "Mirobot(transport=None, wait_idle=False, debug=False, ok_timeout_ms=None, idle_timeout_ms=None)",
    "创建 Mirobot 机械臂对象。",
    params=(
        "transport：传输实例；为 None 时默认 Uart()。\n"
        "wait_idle：True 时运动类指令直接查询状态直至 Idle（不等 ok）；False 时发完即返回。\n"
        "debug：True 时输出收发 DEBUG 日志；运行中可用 set_debug(True/False)。\n"
        "ok_timeout_ms / idle_timeout_ms：等待超时（毫秒；本机型运动路径主要使用 idle_timeout_ms）。\n"
        "备注：MT4 / E4 继承同一策略；MiroMax / Harobot / MS4220 仍为先等 ok 再等 Idle。"
    ),
    returns="Mirobot 实例",
    note="旧版 Mirobot_UART(block_flag, message_flag) + init(serial, adr) 已改为 transport + connect。",
)

add_api(
    "2.3.2. 重启",
    "restart(ok_timeout_ms=None)",
    "重启控制器。",
    params="ok_timeout_ms：可选，覆盖等待 ok 的超时。",
    returns="无",
    ex_rs485_code=ex_rs485("robot.restart()"),
    ex_uart_code=ex_uart("robot.restart()"),
)

add_api(
    "2.3.3. 回零",
    "homing(mode=8, idle_timeout_ms=None)",
    "机械臂回零。",
    params="mode：回零模式，默认 8。\nidle_timeout_ms：可选，覆盖等待 Idle 超时。",
    returns="无",
    ex_rs485_code=ex_rs485("robot.homing()"),
    ex_uart_code=ex_uart("robot.homing()"),
)

add_api(
    "2.3.4. 回到初始位置",
    "zero()",
    "控制机械臂回到关节名义零位。",
    params="无",
    returns="无",
    ex_rs485_code=ex_rs485("robot.zero()"),
    ex_uart_code=ex_uart("robot.zero()"),
)

add_api(
    "2.3.5. 执行离线文件",
    "run_file(file_name, num=False, idle_timeout_ms=None)",
    "执行多功能控制器中的离线文件。",
    params="file_name：离线文件名。\nnum：False 执行一次，True 循环执行。\nidle_timeout_ms：可选。",
    returns="无",
    ex_rs485_code=ex_rs485('robot.run_file("test", False)'),
    ex_uart_code=ex_uart('robot.run_file("test", False)'),
)

add_api(
    "2.3.6. 机械臂停止",
    "cancel()",
    "停止当前运动并清理缓存动作（发送取消指令）。",
    params="无",
    returns="无",
    note="旧版函数名 cancellation() 已更名为 cancel()。",
    ex_rs485_code=ex_rs485('''robot.run_file("test", True)
import time
time.sleep(5)
robot.cancel()'''),
    ex_uart_code=ex_uart('''robot.run_file("test", True)
import time
time.sleep(5)
robot.cancel()'''),
)

add_api(
    "2.3.7. 气泵控制",
    "pump(num, pin=0)",
    "控制气泵吸气、吹气、关闭。",
    params="num：0 关闭；1 吸气；2 吹气。\npin：Mirobot 上忽略（保留与其它机型 API 一致）。",
    returns="无",
    ex_rs485_code=ex_rs485('''import time
for _ in range(3):
    robot.pump(1)
    time.sleep(3)
    robot.pump(2)
    time.sleep(3)
    robot.pump(0)'''),
    ex_uart_code=ex_uart('''import time
for _ in range(3):
    robot.pump(1)
    time.sleep(3)
    robot.pump(2)
    time.sleep(3)
    robot.pump(0)'''),
)

add_api(
    "2.3.8. 夹爪控制",
    "gripper(num, pin=0)",
    "控制夹爪张开 / 闭合 / 断电。",
    params="num：0 断电；1 打开；2 闭合。\npin：Mirobot 上忽略。",
    returns="无",
    ex_rs485_code=ex_rs485('''import time
for _ in range(3):
    robot.gripper(0)
    time.sleep(1)
    robot.gripper(1)
    time.sleep(1)
    robot.gripper(2)
    time.sleep(1)'''),
    ex_uart_code=ex_uart('''import time
for _ in range(3):
    robot.gripper(0)
    time.sleep(1)
    robot.gripper(1)
    time.sleep(1)
    robot.gripper(2)
    time.sleep(1)'''),
)

add_api(
    "2.3.9. PWM 控制",
    "pwm_write(num, pin=0)",
    "向末端 PWM 口输出信号。",
    params="num：PWM 值，范围 0~1000。\npin：Mirobot 上忽略。",
    returns="无",
)

add_api(
    "2.3.10. 透传指令",
    "send_msg(string)",
    "向设备发送原始指令（RS485 时自动加 @地址）。",
    params="string：指令内容（无需手写换行）。",
    returns="无",
)

add_api(
    "2.3.11. 固件版本查询",
    "version()",
    "查询固件版本（当前主要支持 UART；RS485 可能不可用）。",
    params="无",
    returns="版本信息（元组或字符串，视固件应答而定）。",
    ex_uart_code=ex_uart("print(robot.version())"),
)

add_api(
    "2.3.12. 获取机械臂全部状态",
    "get_status()",
    "查询机械臂完整状态。",
    params="无",
    returns="成功返回 dict（状态、关节角、笛卡尔坐标等）；失败抛出类型化异常。",
    note="异常类型见 wlkatapython.exceptions：TimeoutError / StatusError / TransportError 等。",
    ex_rs485_code=ex_rs485("print(robot.get_status())"),
    ex_uart_code=ex_uart("print(robot.get_status())"),
)

add_api(
    "2.3.13. 获取机械臂运动状态",
    "get_state()",
    "查询机械臂运动状态字符串。",
    params="无",
    returns='如 "Idle" / "Run" / "Alarm" 等。',
    ex_rs485_code=ex_rs485("print(robot.get_state())"),
    ex_uart_code=ex_uart("print(robot.get_state())"),
)

add_api(
    "2.3.14. 获取机械臂各轴角度",
    "get_angle(num)",
    "获取指定轴角度。",
    params="num：1~6 为各关节；7 为拓展轴/传送带。",
    returns="角度值（度），或错误提示字符串。",
    ex_rs485_code=ex_rs485('''for i in range(1, 8):
    print(robot.get_angle(i))'''),
    ex_uart_code=ex_uart('''for i in range(1, 8):
    print(robot.get_angle(i))'''),
)

add_api(
    "2.3.15. 获取机械臂坐标",
    "get_coordinate(num)",
    "获取笛卡尔坐标分量。",
    params="num：1~6 分别对应 X / Y / Z / Rx / Ry / Rz。",
    returns="坐标值。",
    ex_rs485_code=ex_rs485('''for i in range(1, 7):
    print(robot.get_coordinate(i))'''),
    ex_uart_code=ex_uart('''for i in range(1, 7):
    print(robot.get_coordinate(i))'''),
)

add_api(
    "2.3.16. 获取机械臂运动模式",
    "get_mode()",
    "获取当前运动模式。",
    params="无",
    returns="0 角度模式；1 坐标模式。",
    note="旧版 getmooe() 已更名为 get_mode()。",
    ex_rs485_code=ex_rs485("print(robot.get_mode())"),
    ex_uart_code=ex_uart("print(robot.get_mode())"),
)

add_api(
    "2.3.17. 笛卡尔坐标控制(Mirobot)",
    "write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)",
    "笛卡尔坐标控制机械臂。",
    params=(
        "motion：0 快速；1 直线；2 门型。\n"
        "position：0 绝对；1 增量。\n"
        "x,y,z,a,b,c：目标位姿；未传的轴不写入指令。"
    ),
    returns="无",
    ex_rs485_code=ex_rs485('''if robot.get_state() == "Alarm":
    robot.homing()
robot.write_coordinate(0, 0, 198.6, 0, 150, 0, 0, 0)
robot.zero()'''),
    ex_uart_code=ex_uart('''if robot.get_state() == "Alarm":
    robot.homing()
robot.write_coordinate(0, 0, 198.6, 0, 150, 0, 0, 0)
robot.zero()'''),
)

add_api(
    "2.3.18. 角度控制(Mirobot)",
    "write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None, joint5=None, joint6=None)",
    "关节角度控制机械臂。",
    params=(
        "position：0 绝对；1 增量。\n"
        "joint1~joint6：各轴角度；未传的轴不写入指令。"
    ),
    returns="无",
    ex_rs485_code=ex_rs485('''robot.write_angle(1, 10, 0, 0, 0, 0, 0)
robot.write_angle(1, -10, 0, 0, 0, 0, 0)
robot.zero()'''),
    ex_uart_code=ex_uart('''robot.write_angle(1, 10, 0, 0, 0, 0, 0)
robot.write_angle(1, -10, 0, 0, 0, 0, 0)
robot.zero()'''),
)

add_api(
    "2.3.19. 机械臂速度",
    "speed(num)",
    "设置运动速度。",
    params="num：速度值（SDK 以 F{num} 下发；常用 0~100 量级，视固件解释为准）。",
    returns="无",
)

add_api(
    "2.3.20. 拓展轴控制",
    "write_expand(motion, position, d)",
    "控制拓展轴（第 7 轴）运动。",
    params="motion：0 快速；1 直线。\nposition：0 绝对；1 增量。\nd：目标值。",
    returns="无",
)

add_api(
    "2.3.21. 延时",
    "write_delay(num)",
    "控制器侧延时。",
    params="num：秒。",
    returns="无",
)

# ===== E4 / MT4 =====
add_h2("2.4. E4 / MT4")
add_para(
    "E4 与 MT4 继承 Mirobot 的通用接口（回零、气泵、夹爪、状态查询、离线文件、cancel 等）。",
    "差异主要在创建类名与坐标/角度轴数（四轴：X Y Z A）。",
)

add_api(
    "2.4.1. 创建对象",
    "E4(...) / MT4(...)",
    "创建 E4 或 MT4 对象；构造参数同 Mirobot。",
    params="同 Mirobot。",
    returns="E4 或 MT4 实例",
)

add_api(
    "2.4.2. 笛卡尔坐标控制(E4/MT4)",
    "write_coordinate(motion, position, x=None, y=None, z=None, a=None)",
    "四轴笛卡尔运动。",
    params="motion：0 快速；1 直线；2 门型。\nposition：0 绝对；1 增量。\nx,y,z,a：目标。",
    returns="无",
    ex_rs485_code='''from wlkatapython import E4, Rs485
import time

robot = E4(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.restart()
time.sleep(3)
robot.homing()
robot.write_coordinate(0, 1, 20, 20, 20, 0)
robot.write_coordinate(0, 1, -20, -20, -20, 0)
robot.close()''',
    ex_uart_code='''from wlkatapython import MT4, Uart
import time

robot = MT4(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.restart()
time.sleep(3)
robot.homing()
robot.write_coordinate(0, 1, 20, 20, 20, 0)
robot.write_coordinate(0, 1, -20, -20, -20, 0)
robot.close()''',
)

add_api(
    "2.4.3. 角度控制(E4/MT4)",
    "write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None)",
    "四轴关节运动。",
    params="position：0 绝对；1 增量。\njoint1~joint4：各轴角度。",
    returns="无",
    ex_rs485_code='''from wlkatapython import E4, Rs485
import time

robot = E4(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.restart()
time.sleep(3)
robot.homing()
robot.write_angle(1, 20, 20, 20, 0)
robot.write_angle(1, -20, -20, -20, 0)
robot.close()''',
    ex_uart_code='''from wlkatapython import MT4, Uart
import time

robot = MT4(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.restart()
time.sleep(3)
robot.homing()
robot.write_angle(1, 20, 20, 20, 0)
robot.write_angle(1, -20, -20, -20, 0)
robot.close()''',
)

# ===== MS4220 =====
add_h2("2.5. MS4220")

add_api(
    "2.5.1. 创建对象",
    "MS4220(transport=None, wait_idle=False, debug=False, ...)",
    "创建步进电机控制器对象；默认 transport 为 Rs485()。",
    params="同机型通用构造参数；RS485 连接时地址必填。",
    returns="MS4220 实例",
)

add_api(
    "2.5.2. 连接",
    "connect(...)",
    "连接 MS4220。",
    params="Rs485：connect(port, address, baudrate=38400, ...)\nWifi 网关：connect(host, tcp_port=7676, address=-1)",
    returns="无",
    note="串口 RS485 必须提供 address >= 0。",
)

add_api(
    "2.5.3. 重启 / 回零",
    "restart() / homing()",
    "重启控制器；执行回零。",
    params="可选超时参数同其它机型。",
    returns="无",
)

add_api(
    "2.5.4. 位置移动",
    "move_position(position, num, speed=50)",
    "按绝对/相对位置运动。",
    params="position：0 绝对(G90)；1 相对(G91)。\nnum：E 轴目标。\nspeed：0~100，默认 50。",
    returns="无",
)

add_api(
    "2.5.5. 速度移动",
    "move_speed(num)",
    "连续速度（点动）模式。",
    params="num：-100~100。",
    returns="无",
)

add_api(
    "2.5.6. 状态查询",
    "get_status() / get_state() / get_position()",
    "查询状态字典、运动状态、当前位置。",
    params="无",
    returns="dict / 状态字符串 / 位置值",
    ex_rs485_code='''from wlkatapython import MS4220, Rs485

motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)
motor.connect("COM3", 10)
motor.homing()
motor.move_position(0, 100, 50)
print(motor.get_status())
motor.close()''',
)

# ===== Harobot =====
add_h2("2.6. Harobot")
add_para(
    "Harobot（Haro380 等）使用与 Mirobot 类似的高层 API，但运动码与末端指令不同（笛卡尔 G07/G01，关节 G09，末端 M67）。",
)

add_api(
    "2.6.1. 创建对象与通用控制",
    "Harobot(...)",
    "创建 Harobot；支持 homing / zero / run_file / cancel / write_coordinate / write_angle / speed / write_expand 等。",
    params="构造参数同 Mirobot。\nwrite_coordinate：motion 0=PTP(G07)，1=直线(G01)。\nwrite_angle 可含 joint7。",
    returns="Harobot 实例",
    ex_uart_code='''from wlkatapython import Harobot, Uart

robot = Harobot(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.write_coordinate(0, 0, 200, 0, 150, 0, 0, 0)
robot.gripper(1)   # 开
robot.gripper(2)   # 闭
robot.pump(1)      # 吸
robot.pump(0)      # 关
robot.close()''',
    ex_rs485_code='''from wlkatapython import Harobot, Rs485

robot = Harobot(transport=Rs485(), wait_idle=True, debug=True)
robot.connect("COM3", 1)
robot.homing()
robot.write_angle(0, 0, 0, 0, 0, 0, 0)
robot.close()''',
)

add_api(
    "2.6.2. 末端(Harobot)",
    "gripper(num, pin=0) / pump(num, pin=0) / pwm_write(num, pin=0)",
    "通过 M67 模拟量通道控制末端。",
    params="pin：通道 0 或 1。\ngripper：0 关，1 开，2 中位。\npump：0 关，1 吸，2 吹。\npwm_write：0~100。",
    returns="无",
)

# ===== MiroMax =====
add_h2("2.7. MiroMax")
add_para(
    "MiroMax 运动接口与 Harobot 同族（G07/G01/G09）。",
    "末端为气动三函数 + 电动夹爪 + 自动快换；cancel 为 ! → Hold:0 → % 流程。",
    "文档中 WiFi / BLE 示例面向 MiroMax。",
)

add_api(
    "2.7.1. 创建与运动",
    "MiroMax(...)",
    "创建 MiroMax；homing(8) 发送 $h；write_coordinate / write_angle / zero 等同 Haro 族。",
    params="同通用构造；cancel(idle_timeout_ms=None) 为暂停-停止流程。",
    returns="MiroMax 实例",
)

add_api(
    "2.7.2. 气动末端",
    "pump_suction(num=0, pin=10)\npump_gripper(num=0, pin=10)\npump_soft_gripper(num=0, pin=10)",
    "气动吸盘 / 气爪 / 柔爪。",
    params=(
        "pin：通道 10 或 11（默认 10）。\n"
        "pump_suction：1 吸，0 断电。\n"
        "pump_gripper / pump_soft_gripper：1 开，2 闭，0 断电。"
    ),
    returns="无",
)

add_api(
    "2.7.3. 电动夹爪与快换",
    "gripper(num=0, pin=20, speed=5)\nauto_swap_end_effector(num=0)",
    "电动夹爪（IO20~23）与自动快换（IO24）。",
    params=(
        "gripper：1 开，2 闭，0 断电；pin=20~23；speed=1~5。\n"
        "auto_swap_end_effector：0 打开快换，1 关闭快换。"
    ),
    returns="无",
    ex_uart_code='''from wlkatapython import MiroMax, Uart

robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)
robot.connect("COM3")
robot.homing()
robot.pump_suction(1, pin=10)
robot.pump_suction(0, pin=10)
robot.gripper(1, pin=20, speed=5)
robot.gripper(2, pin=20, speed=5)
robot.auto_swap_end_effector(0)
robot.auto_swap_end_effector(1)
robot.close()''',
)

# ===== GUI =====
add_h2("2.8. GUI")
add_api(
    "2.8.1. 启动调试界面",
    'launch_gui("Mirobot")\nRobotGui("Mirobot").run()',
    "启动统一调试 GUI（串口 / WiFi / 蓝牙）。",
    params='model 可选："Mirobot" / "MiroMax" / "MT4" / "E4" / "Harobot"。',
    returns="无",
    note="首次导入 GUI 时才会加载 tkinter。",
    ex_uart_code='''from wlkatapython import launch_gui

launch_gui("Mirobot")''',
)

# ===== 3 changelog style note =====
add_chapter("3. 相对旧版 API 的主要变更（0.1.1 → 1.0.0）")
add_bullets([
    "类名：Mirobot_UART / E4_UART / MT4_UART / Harobot_UART → Mirobot / E4 / MT4 / Harobot；新增 MiroMax",
    "连接：serial + init(port_obj, addr) → transport 注入 + connect(...)",
    "阻塞/打印：block_flag / message_flag → wait_idle / debug",
    "命名：writecoordinate→write_coordinate，cancellation→cancel，sendMsg→send_msg，getStatus→get_status，getmooe→get_mode 等",
    "新增：Wifi / BLE、设备扫描、类型化异常、统一 launch_gui",
    "Mirobot / MT4 / E4：运动类指令不等 ok；wait_idle=True 时直接查询状态直至 Idle（MiroMax / Harobot / MS4220 仍先等 ok）",
])

add_chapter("4. 联系方式")
add_para(
    "更多通信与接线说明请联系 WLKATA 技术支持。",
    "下载中心：https://www.wlkata.com/pages/download-center",
)


# ---------------------------------------------------------------------------
# Render Markdown
# ---------------------------------------------------------------------------

def render_md() -> str:
    lines = [
        f"# Python SDK 用户手册",
        f"（技术开发文档）",
        "",
        f"文档版本：{DOC_VER}",
        f"发布日期：{DATE}",
        f"对应软件：wlkatapython {VERSION}",
        "",
        "---",
        "",
        "## 目录",
        "",
    ]
    for s in SECTIONS:
        if s["type"] in ("chapter", "h2", "api"):
            title = s["title"]
            if s["type"] == "chapter":
                lines.append(f"- **{title}**")
            else:
                lines.append(f"  - {title}")
    lines.append("")

    for s in SECTIONS:
        t = s["type"]
        if t == "chapter":
            lines += ["", f"# {s['title']}", ""]
        elif t == "h2":
            lines += ["", f"## {s['title']}", ""]
        elif t == "para":
            for ln in s["lines"]:
                lines.append(ln)
                lines.append("")
        elif t == "bullets":
            for it in s["items"]:
                lines.append(f"- {it}")
            lines.append("")
        elif t == "api":
            lines += ["", f"## {s['title']}", ""]
            lines.append(f"**函数** `{s['func'].replace(chr(10), ' / ')}`")
            lines.append("")
            lines.append(f"**函数说明** {s['desc']}")
            lines.append("")
            if s.get("params"):
                lines.append("**参数说明**")
                lines.append("")
                for p in str(s["params"]).split("\n"):
                    lines.append(f"- {p}")
                lines.append("")
            if s.get("returns"):
                lines.append(f"**返回值** {s['returns']}")
                lines.append("")
            if s.get("note"):
                lines.append(f"**备注** {s['note']}")
                lines.append("")
            if s.get("ex_rs485"):
                lines.append("**示例（RS485）**")
                lines.append("")
                lines.append("```python")
                lines.append(s["ex_rs485"])
                lines.append("```")
                lines.append("")
            if s.get("ex_uart"):
                lines.append("**示例（UART）**")
                lines.append("")
                lines.append("```python")
                lines.append(s["ex_uart"])
                lines.append("```")
                lines.append("")
            for title, code in s.get("ex_extra") or []:
                lines.append(f"**{title}**")
                lines.append("")
                lines.append("```python")
                lines.append(code)
                lines.append("```")
                lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Render DOCX
# ---------------------------------------------------------------------------

def set_run_font(run, size=11, bold=False, name="宋体"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = name
    r = run._element
    r.rPr.rFonts.set(qn("w:eastAsia"), name)


def add_labeled(doc, label, text, label_bold=True):
    p = doc.add_paragraph()
    r1 = p.add_run(label)
    set_run_font(r1, 11, bold=label_bold)
    r2 = p.add_run(text)
    set_run_font(r2, 11, bold=False)
    return p


def add_code(doc, code: str):
    for line in code.splitlines():
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line if line else " ")
        set_run_font(r, 9, name="Consolas")
        r.font.name = "Consolas"


def render_docx(path: Path):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    style.font.size = Pt(11)

    # cover
    for text, size in [
        ("Python SDK", 28),
        ("用户手册", 26),
        ("（技术开发文档）", 16),
        (f"文档版本：{DOC_VER}", 12),
        (f"发布日期：{DATE}", 12),
        (f"对应软件：wlkatapython {VERSION}", 12),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        set_run_font(r, size, bold=True)

    doc.add_page_break()

    for s in SECTIONS:
        t = s["type"]
        if t == "chapter":
            doc.add_heading(s["title"], level=1)
        elif t == "h2":
            doc.add_heading(s["title"], level=2)
        elif t == "para":
            for ln in s["lines"]:
                p = doc.add_paragraph()
                r = p.add_run(ln)
                set_run_font(r, 11)
        elif t == "bullets":
            for it in s["items"]:
                p = doc.add_paragraph(style="List Bullet")
                r = p.add_run(it)
                set_run_font(r, 11)
        elif t == "api":
            doc.add_heading(s["title"], level=2)
            add_labeled(doc, "函数 ", s["func"])
            add_labeled(doc, "函数说明 ", s["desc"])
            if s.get("params"):
                add_labeled(doc, "参数说明 ", "")
                for ptxt in str(s["params"]).split("\n"):
                    p = doc.add_paragraph()
                    r = p.add_run(ptxt)
                    set_run_font(r, 11)
            if s.get("returns"):
                add_labeled(doc, "返回值 ", s["returns"])
            if s.get("note"):
                add_labeled(doc, "备注 ", s["note"])
            if s.get("ex_rs485"):
                add_labeled(doc, "示例（RS485）", "")
                add_code(doc, s["ex_rs485"])
            if s.get("ex_uart"):
                add_labeled(doc, "示例（UART）", "")
                add_code(doc, s["ex_uart"])
            for title, code in s.get("ex_extra") or []:
                add_labeled(doc, title, "")
                add_code(doc, code)

    doc.save(str(path))


def main():
    md_path = OUT_DIR / f"WLKATA_Python_SDK用户手册_{VERSION}.md"
    docx_path = OUT_DIR / f"WLKATA_Python_SDK用户手册_{VERSION}.docx"
    md_path.write_text(render_md(), encoding="utf-8")
    render_docx(docx_path)
    print("wrote", md_path)
    print("wrote", docx_path)


if __name__ == "__main__":
    main()
