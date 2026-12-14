# -*- coding: utf-8 -*-
"""Generate wlkatapython 1.0.0 user manual (Markdown + DOCX)."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

out_dir = Path(__file__).resolve().parent


def fn_block(name, desc, params="无", ret="无", note=None, examples=None):
    lines = [
        f"函数 {name}",
        f"函数说明 {desc}",
        f"参数说明 {params}",
        f"返回值 {ret}",
    ]
    if note:
        lines.append(f"备注 {note}")
    if examples:
        for label, code in examples:
            lines.append(f"示例（{label}）")
            lines.append(code)
    return lines


sections = []

sections.append(
    (
        1,
        "必读",
        [
            "本手册对应 wlkatapython 版本为 1.0.0。\n\n"
            "换通信层只更换 transport，机型控制 API 保持一致。"
            "UART 直连地址为 -1；RS485 总线需设置 0~255 地址。"
            "WiFi / Bluetooth(BLE) 文档示例以 MiroMax 为主。\n\n"
            "运动等待（wait_idle=True）："
            "Mirobot / MT4 / E4 发完指令后不等 ok，直接查询状态直至 Idle；"
            "MiroMax / Harobot / MS4220 仍为先等 ok，再等 Idle。"
            "wait_idle=False 时运动 API 发完即返回（restart / GPIO 等直接 wait_ok 的路径除外）。\n\n"
            "部分功能需配合多功能控制器；若机械臂直连上位机，个别接口（如部分 GPIO、离线文件）可能不可用。\n\n"
            "下载与资料：https://www.wlkata.com/pages/download-center\n"
            "PyPI：https://pypi.org/project/wlkatapython/"
        ],
    )
)

sections.append((1, "1. Python SDK 简介", []))
sections.append(
    (
        2,
        "1.1. Python SDK 概述",
        [
            "本模块提供对 WLKATA 系列产品的 Python 控制能力，包括：\n\n"
            "· Mirobot / E4 / MT4 / Harobot / MiroMax 机械臂\n"
            "· MS4220 步进电机控制器\n"
            "· 统一调试 GUI（launch_gui）\n\n"
            "通信层（transport）支持：\n\n"
            "· Uart：USB/UART，默认波特率 115200，地址固定 -1\n"
            "· Rs485：RS485 总线，默认波特率 38400，地址 0~255\n"
            "· Wifi：TCP，默认端口 7676（文档示例面向 MiroMax）\n"
            "· Bluetooth / BLE：蓝牙 LE（文档示例面向 MiroMax）\n\n"
            "本模块基于 pyserial；蓝牙可选依赖 bleak（pip install \"wlkatapython[ble]\"）。\n\n"
            "推荐 Python 3.8 及以上。\n\n"
            "本手册对应模块版本：\n\n"
            "wlkatapython 1.0.0\n"
            "pyserial >= 3.5\n"
            "bleak >= 0.22.0（可选）\n\n"
            "类说明：\n\n"
            "· Mirobot：六轴 Mirobot 及拓展轴\n"
            "· E4 / MT4：四轴机械臂（继承 Mirobot 通用能力，坐标/角度轴数为 4）\n"
            "· Harobot：Haro 系列机械臂（笛卡尔 G07/G01，关节 G09，末端 M67）\n"
            "· MiroMax：MiroMax 机械臂（含气动三函数、电动夹爪、自动快换、cancel 特殊流程）\n"
            "· MS4220：单轴步进电机控制器（默认 Rs485）"
        ],
    )
)

sections.append(
    (
        2,
        "1.2. PIP 安装",
        [
            "· 安装 SDK\n\n"
            "在 Windows 下使用 Win+R 打开运行窗口，输入 cmd 后回车，执行：\n\n"
            "pip install wlkatapython\n\n"
            "· 含蓝牙 LE 支持：\n\n"
            "pip install \"wlkatapython[ble]\"\n\n"
            "· 从源码开发安装：\n\n"
            "pip install -e .\n"
            "pip install -e \".[ble]\""
        ],
    )
)

sections.append(
    (
        2,
        "1.3. 通信方式说明",
        [
            "· UART：robot.connect(\"COM3\")，地址固定 -1，波特率默认 115200\n"
            "· RS485：robot.connect(\"COM3\", 1)，地址必填，波特率默认 38400\n"
            "· WiFi：robot.connect(\"172.16.30.54\") 或 connect(host, 7676, address)\n"
            "· BLE：robot.connect(\"ExBox-57F0\") 或 MAC 地址\n\n"
            "自动扫描：\n\n"
            "Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan()\n"
            "或统一入口 list_devices(\"uart\" | \"rs485\" | \"wifi\" | \"ble\")"
        ],
    )
)

sections.append((1, "2. Python SDK 控制函数介绍", []))

sections.append(
    (
        2,
        "2.1. 调用库",
        fn_block("import wlkatapython", "导入 WLKATA Python SDK。"),
    )
)

sections.append(
    (
        2,
        "2.2. 创建传输对象",
        fn_block(
            "Uart() / Rs485() / Wifi(timeout=…) / Bluetooth() / BLE()",
            "创建通信层实例，注入到机械臂或步进对象的 transport 参数。",
            "Wifi 可设置 timeout（秒）；其余一般使用默认即可。",
            "传输对象实例",
            "Bluetooth 与 BLE 为同一类别名。",
        ),
    )
)

sections.append(
    (
        2,
        "2.3. 创建设备对象(Mirobot)",
        fn_block(
            "Mirobot(transport=None, wait_idle=False, debug=False, ok_timeout_ms=None, idle_timeout_ms=None)",
            "创建 Mirobot 机械臂对象。",
            "transport：传输实例，默认 Uart()；"
            "wait_idle：True 时运动类指令直接查询状态直至 Idle（不等 ok）；False 时发完即返回；"
            "debug：True 时输出收发 DEBUG 日志；"
            "ok_timeout_ms / idle_timeout_ms：等待超时（毫秒；本机型运动路径主要使用 idle_timeout_ms）。",
            "Mirobot 对象",
            "MT4 / E4 继承同一等待策略。旧版 Mirobot_UART(block_flag, message_flag) 对应 wait_idle 与 debug。",
        ),
    )
)

sections.append(
    (
        2,
        "2.4. 连接设备",
        fn_block(
            "connect(...)",
            "通过当前 transport 连接设备。",
            "Uart：connect(port, address=-1, baudrate=None, timeout=None, device=None)；"
            "Rs485：connect(port, address, baudrate=38400, timeout=None, device=None)；"
            "Wifi：connect(host, port=7676, address=-1)；"
            "Bluetooth/BLE：connect(name_or_mac, address=-1)",
            "无",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.homing()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.homing()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.5. 关闭连接",
        fn_block(
            "close()",
            "释放串口 / TCP / BLE 连接。RS485 共享端口时，最后一个对象 close 才真正关闭端口。",
        ),
    )
)

sections.append(
    (
        2,
        "2.6. 重启",
        fn_block(
            "restart(ok_timeout_ms=None)",
            "重启控制器。",
            "ok_timeout_ms：可选，覆盖等待 ok 的超时（毫秒）。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.restart()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.restart()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.7. 回零",
        fn_block(
            "homing(mode=8, idle_timeout_ms=None)",
            "机械臂回零。",
            "mode：回零模式，默认 8；idle_timeout_ms：可选，覆盖等待 Idle 超时。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.homing()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.homing()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.8. 回到初始位置（名义零位）",
        fn_block(
            "zero()",
            "控制机械臂运动到关节名义零位。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.zero()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.zero()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.9. 执行离线文件",
        fn_block(
            "run_file(file_name, num=False, idle_timeout_ms=None)",
            "执行控制器中的离线文件。",
            "file_name：文件名；num：False 执行一次，True 循环执行；idle_timeout_ms：可选超时。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.run_file(\"test\", False)\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.run_file(\"test\", False)\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.10. 停止当前运动",
        fn_block(
            "cancel()",
            "停止当前运动并清理缓存动作。Mirobot/Harobot/MT4/E4 发送 o117；"
            "MiroMax 为 ! → 等待 Hold:0 → %。",
            "MiroMax 另支持 idle_timeout_ms。",
            "MiroMax 返回 bool；其余一般无返回值",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n"
                    "import time\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.run_file(\"test\", True)\n"
                    "time.sleep(5)\n"
                    "robot.cancel()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n"
                    "import time\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.run_file(\"test\", True)\n"
                    "time.sleep(5)\n"
                    "robot.cancel()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.11. 气泵控制(Mirobot)",
        fn_block(
            "pump(num, pin=0)",
            "控制气泵吸气、吹气、关闭（M3 S 映射）。",
            "num：0 关闭；1 吸气；2 吹气。pin：Mirobot 忽略（保留参数兼容）。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n"
                    "import time\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.pump(1)\n"
                    "time.sleep(3)\n"
                    "robot.pump(2)\n"
                    "time.sleep(3)\n"
                    "robot.pump(0)\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n"
                    "import time\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.pump(1)\n"
                    "time.sleep(3)\n"
                    "robot.pump(2)\n"
                    "time.sleep(3)\n"
                    "robot.pump(0)\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.12. 夹爪控制(Mirobot)",
        fn_block(
            "gripper(num, pin=0)",
            "控制舵机夹爪。",
            "num：0 断电；1 打开；2 闭合。pin：Mirobot 忽略。",
        ),
    )
)

sections.append(
    (
        2,
        "2.13. PWM 控制(Mirobot)",
        fn_block(
            "pwm_write(num, pin=0)",
            "向末端 PWM 口输出信号（M3 S{num}）。",
            "num：PWM 值，范围 0~1000。pin：Mirobot 忽略。",
        ),
    )
)

sections.append(
    (
        2,
        "2.14. 透传指令",
        fn_block(
            "send_msg(string)",
            "向设备发送原始指令（RS485 自动加 @地址）。",
            "string：G 代码或协议字符串（不含换行）。",
        ),
    )
)

sections.append(
    (
        2,
        "2.15. 固件版本查询",
        fn_block(
            "version()",
            "查询固件版本（主要支持 UART；RS485 可能不可用）。",
            ret="版本信息",
            examples=[
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "print(robot.version())\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.16. 获取全部状态",
        fn_block(
            "get_status()",
            "查询机械臂完整状态。成功返回字典；失败抛出 TimeoutError / StatusError / TransportError 等。",
            ret="dict：状态、关节角、笛卡尔坐标、末端等",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "print(robot.get_status())\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "print(robot.get_status())\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.17. 获取运动状态",
        fn_block(
            "get_state()",
            "查询机械臂运动状态字符串（如 Idle / Run / Alarm / Hold:0）。",
            ret="状态字符串",
        ),
    )
)

sections.append(
    (
        2,
        "2.18. 获取各轴角度",
        fn_block(
            "get_angle(num)",
            "获取指定轴角度。",
            "num：1~6 为关节轴；7 为拓展轴（视机型）。",
            "角度值（度）",
        ),
    )
)

sections.append(
    (
        2,
        "2.19. 获取坐标",
        fn_block(
            "get_coordinate(num)",
            "获取笛卡尔坐标分量。",
            "num：对应坐标轴索引（实现依机型状态字典）。",
            "坐标值",
        ),
    )
)

sections.append(
    (
        2,
        "2.20. 获取气泵/模式(Mirobot)",
        [
            "函数 get_pump() / get_mode()",
            "函数说明 读取末端气泵 PWM 相关状态，或当前运动模式。",
            "参数说明 无",
            "返回值 对应状态值",
        ],
    )
)

sections.append(
    (
        2,
        "2.21. 笛卡尔坐标控制(Mirobot)",
        fn_block(
            "write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)",
            "笛卡尔坐标运动。",
            "motion：0 快速(G00)；1 直线(G01)；2 门型(G05)。"
            "position：0 绝对(G90)；1 相对(G91)。x,y,z,a,b,c：末端位姿，可选。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "if robot.get_state() == \"Alarm\":\n"
                    "    robot.homing()\n"
                    "robot.write_coordinate(0, 0, 198.6, 0, 150, 0, 0, 0)\n"
                    "robot.zero()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "if robot.get_state() == \"Alarm\":\n"
                    "    robot.homing()\n"
                    "robot.write_coordinate(0, 0, 198.6, 0, 150, 0, 0, 0)\n"
                    "robot.zero()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.22. 角度控制(Mirobot)",
        fn_block(
            "write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None, joint5=None, joint6=None)",
            "关节角度运动。",
            "position：0 绝对；1 相对。joint1…joint6：各轴角度，可选。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import Mirobot, Rs485\n\n"
                    "robot = Mirobot(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.homing()\n"
                    "robot.write_angle(1, 10, 0, 0, 0, 0, 0)\n"
                    "robot.zero()\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import Mirobot, Uart\n\n"
                    "robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.homing()\n"
                    "robot.write_angle(1, 10, 0, 0, 0, 0, 0)\n"
                    "robot.zero()\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.23. 速度设置",
        fn_block(
            "speed(num)",
            "设置运动速度（发送 F{num}）。",
            "num：速度参数（SDK 按 F 指令下发；常用 0~100 或固件约定范围）。",
        ),
    )
)

sections.append(
    (
        2,
        "2.24. 拓展轴控制",
        fn_block(
            "write_expand(motion, position, d)",
            "控制拓展轴（D 轴）运动。",
            "motion：0 快速；1 直线。position：0 绝对；1 相对。d：目标值。",
        ),
    )
)

sections.append(
    (
        2,
        "2.25. 延时",
        fn_block(
            "write_delay(num)",
            "控制器侧延时。",
            "num：延时秒数（Mirobot/Harobot）；MiroMax 实现按毫秒换算为 G04 P。",
        ),
    )
)

sections.append(
    (
        2,
        "2.26. GPIO（多功能控制器，Mirobot）",
        [
            "函数 gpio_init() / gpio_mode_write / gpio_mode_read / gpio_output_write / "
            "gpio_input_read / gpio_enable_write / gpio_enable_read / "
            "gpio_threshold_write / gpio_threshold_read / "
            "gpio_enable_file_write / gpio_enable_file_read",
            "函数说明 多功能控制器 GPIO 相关读写（对应 o130~o134）。",
            "参数说明 name 一般为 A0 / A1 / D0 / D1；num 为写入值。",
            "返回值 读接口返回对应字段；写接口无。",
            "备注 需多功能控制器支持；直连机械臂本体时可能不可用。",
        ],
    )
)

sections.append(
    (
        2,
        "2.27. 创建设备对象(E4 / MT4)",
        fn_block(
            "E4(...) / MT4(...)",
            "创建 E4 或 MT4 对象。构造参数同 Mirobot。",
            "同 Mirobot。",
            "E4 或 MT4 对象",
            "除坐标/角度轴数为 4（X Y Z A）外，通用接口与 Mirobot 一致。",
        ),
    )
)

sections.append(
    (
        2,
        "2.28. 笛卡尔坐标控制(E4 / MT4)",
        fn_block(
            "write_coordinate(motion, position, x=None, y=None, z=None, a=None)",
            "四轴笛卡尔运动。",
            "motion：0 快速；1 直线；2 门型。position：0 绝对；1 相对。x,y,z,a：可选。",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import MT4, Rs485\n\n"
                    "robot = MT4(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\", 1)\n"
                    "robot.homing()\n"
                    "robot.write_coordinate(0, 1, 20, 20, 20, 0)\n"
                    "robot.close()",
                ),
                (
                    "UART",
                    "from wlkatapython import E4, Uart\n\n"
                    "robot = E4(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.homing()\n"
                    "robot.write_coordinate(0, 1, 20, 20, 20, 0)\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.29. 角度控制(E4 / MT4)",
        fn_block(
            "write_angle(position, joint1=None, joint2=None, joint3=None, joint4=None)",
            "四轴关节运动。",
            "position：0 绝对；1 相对。joint1…joint4：可选。",
        ),
    )
)

sections.append(
    (
        2,
        "2.30. 创建设备对象(MiroMax)",
        fn_block(
            "MiroMax(transport=None, wait_idle=False, debug=False, ...)",
            "创建 MiroMax 对象。支持 Uart / Rs485 / Wifi / BLE。",
            "transport / debug / 超时参数含义同 Mirobot；"
            "wait_idle：True 时运动类指令先等 ok，再查询状态直至 Idle（与 Mirobot/MT4/E4 不同）。",
            "MiroMax 对象",
        ),
    )
)

sections.append(
    (
        2,
        "2.31. 笛卡尔坐标控制(MiroMax / Harobot)",
        fn_block(
            "write_coordinate(motion, position, x=None, y=None, z=None, a=None, b=None, c=None)",
            "笛卡尔运动。motion：0 为 PTP(G07)；1 为直线(G01)。无 M20 前缀。",
            "position：0 绝对；1 相对。其余为坐标可选参数。",
            examples=[
                (
                    "UART",
                    "from wlkatapython import MiroMax, Uart\n\n"
                    "robot = MiroMax(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.homing(8)\n"
                    "robot.write_coordinate(0, 0, 200, 0, 150, 0, 0, 0)\n"
                    "robot.close()",
                ),
                (
                    "WiFi",
                    "from wlkatapython import MiroMax, Wifi\n\n"
                    "hosts = Wifi.scan()\n"
                    "robot = MiroMax(transport=Wifi(timeout=10), wait_idle=True, debug=True)\n"
                    "robot.connect(hosts[0] if hosts else \"172.16.30.54\")\n"
                    "robot.homing(8)\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.32. 角度控制(MiroMax / Harobot)",
        fn_block(
            "write_angle(position, joint1=None, …, joint7=None)",
            "关节运动（G09）。可含 joint7→D。",
            "position：0 绝对；1 相对。",
        ),
    )
)

sections.append(
    (
        2,
        "2.33. MiroMax 气动末端",
        fn_block(
            "pump_suction(num=0, pin=10) / pump_gripper(num=0, pin=10) / pump_soft_gripper(num=0, pin=10)",
            "气动吸盘 / 气爪 / 柔爪（M67 E{pin} Q{v}）。",
            "pump_suction：1 吸，0 关。"
            "pump_gripper / pump_soft_gripper：1 开，2 闭，0 关。"
            "pin：通道，常用 10 或 11。",
        ),
    )
)

sections.append(
    (
        2,
        "2.34. MiroMax 电动夹爪",
        fn_block(
            "gripper(num=0, pin=20, speed=5)",
            "电动夹爪，通道 20~23。",
            "num：1 开，2 闭，0 关；pin：20~23；speed：1~5。",
        ),
    )
)

sections.append(
    (
        2,
        "2.35. MiroMax 自动快换",
        fn_block(
            "auto_swap_end_effector(num=0)",
            "自动快换（IO24）。",
            "num：0 打开(Q0)；1 关闭(Q100)。",
        ),
    )
)

sections.append(
    (
        2,
        "2.36. Harobot 末端",
        fn_block(
            "gripper(num, pin=0) / pump(num, pin=0) / pwm_write(num, pin=0)",
            "Harobot 末端，使用 M67，通道常用 0/1。",
            "gripper：0 关，1 开，2 中位；pump：0 关，1 吸，2 吹；pwm_write：0~100。",
            examples=[
                (
                    "UART",
                    "from wlkatapython import Harobot, Uart\n\n"
                    "robot = Harobot(transport=Uart(), wait_idle=True, debug=True)\n"
                    "robot.connect(\"COM3\")\n"
                    "robot.homing()\n"
                    "robot.gripper(1, pin=0)\n"
                    "robot.pump(1, pin=0)\n"
                    "robot.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.37. 创建 MS4220 对象",
        fn_block(
            "MS4220(transport=None, wait_idle=False, debug=False, ...)",
            "创建步进电机控制器对象。默认 transport 为 Rs485()。",
            "wait_idle：True 时运动类指令先等 ok，再查询状态直至 Idle（与 Mirobot/MT4/E4 不同）。",
            "MS4220 对象",
        ),
    )
)

sections.append(
    (
        2,
        "2.38. MS4220 连接",
        fn_block(
            "connect(...)",
            "Rs485 必须提供总线地址；Wifi 网关时 connect(host, tcp_port=7676, address=-1)。",
            "Rs485：connect(port, address, baudrate=38400, ...)；"
            "Wifi：connect(host, tcp_port, address)",
            examples=[
                (
                    "RS485",
                    "from wlkatapython import MS4220, Rs485\n\n"
                    "motor = MS4220(transport=Rs485(), wait_idle=True, debug=True)\n"
                    "motor.connect(\"COM5\", 10)\n"
                    "motor.homing()\n"
                    "motor.close()",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.39. MS4220 重启 / 回零",
        fn_block("restart() / homing()", "重启控制器；执行回零。", "可选超时参数见源码。"),
    )
)

sections.append(
    (
        2,
        "2.40. MS4220 位置移动",
        fn_block(
            "move_position(position, num, speed=50)",
            "位置模式运动（G90/G91 G01 E{num} F{speed}）。",
            "position：0 绝对；1 相对。num：目标 E 位置。speed：0~100。",
        ),
    )
)

sections.append(
    (
        2,
        "2.41. MS4220 速度移动",
        fn_block(
            "move_speed(num)",
            "连续速度点动（G6 F{num}）。",
            "num：-100~100。",
        ),
    )
)

sections.append(
    (
        2,
        "2.42. MS4220 状态",
        fn_block(
            "get_status() / get_state() / get_position() / get_sensor(name)",
            "查询状态字典、运动状态、位置或传感器。",
            "get_sensor 的 name 依设备状态字段。",
            "见各函数返回值",
        ),
    )
)

sections.append(
    (
        2,
        "2.43. 调试 GUI",
        fn_block(
            'launch_gui(model_name="Mirobot") 或 RobotGui(model_name).run()',
            "启动统一图形调试界面，支持 Serial / WiFi / Bluetooth。",
            "model_name：Mirobot / MiroMax / MT4 / E4 / Harobot 等。",
            examples=[
                (
                    "通用",
                    "from wlkatapython import launch_gui\n\nlaunch_gui(\"Mirobot\")",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.44. 设备扫描",
        fn_block(
            "Uart.scan() / Rs485.scan() / Wifi.scan() / BLE.scan() / list_devices(link)",
            "扫描可用端口、主机或蓝牙广播名。",
            'list_devices 的 link：uart / rs485 / wifi / ble。',
            "list[str]",
            examples=[
                (
                    "通用",
                    "from wlkatapython import Uart, Rs485, Wifi, BLE, list_devices\n\n"
                    "print(Uart.scan())\n"
                    "print(Rs485.scan())\n"
                    "print(Wifi.scan())\n"
                    "print(BLE.scan())\n"
                    "print(list_devices(\"uart\"))",
                ),
            ],
        ),
    )
)

sections.append(
    (
        2,
        "2.45. 异常类型",
        [
            "函数 / 类型 TimeoutError, StatusError, TransportError, ParameterError, ProtocolError, WlkataError",
            "函数说明 get_status 等接口失败时抛出类型化异常（见 wlkatapython.exceptions）。",
            "参数说明 无",
            "返回值 以异常形式抛出，不再用旧版数字错误码作为主返回。",
        ],
    )
)

sections.append(
    (
        1,
        "3. 旧版 API 对照（摘录）",
        [
            "旧版（0.1.1 手册）对应到新版（1.0.0）的常用名称如下。",
            # special marker: comparison table rows
            (
                "API_TABLE",
                [
                    ("旧版（0.1.1）", "新版（1.0.0）"),
                    ("Mirobot_UART", "Mirobot"),
                    ("E4_UART / MT4_UART", "E4 / MT4"),
                    ("Harobot_UART", "Harobot"),
                    ("init(serial, adr)", "connect(...) + transport"),
                    ("block_flag", "wait_idle"),
                    ("message_flag", "debug"),
                    ("cancellation()", "cancel()"),
                    ("sendMsg", "send_msg"),
                    ("getStatus / getState", "get_status / get_state"),
                    ("writecoordinate / writeangle", "write_coordinate / write_angle"),
                    ("runFile", "run_file"),
                    ("pwmWrite", "pwm_write"),
                    ("Mirobot_Serial_GUI", "launch_gui / RobotGui"),
                    (
                        "运动后等 ok + Idle",
                        "Mirobot/MT4/E4：仅查状态；MiroMax/Harobot/MS4220：先 ok 再 Idle",
                    ),
                ],
            ),
        ],
    )
)

sections.append(
    (
        1,
        "4. 联系方式",
        [
            "更多通信与接线说明请联系 WLKATA 技术支持，或访问：\n\n"
            "https://www.wlkata.com/pages/download-center"
        ],
    )
)


FIELD_PREFIXES = (
    ("函数说明", "函数说明"),
    ("参数说明", "参数说明"),
    ("返回值", "返回值"),
    ("备注", "备注"),
    ("函数 /", "函数"),
    ("函数 ", "函数"),
)


def _parse_field(line):
    for prefix, label in FIELD_PREFIXES:
        if line.startswith(prefix):
            return label, line[len(prefix) :].lstrip()
    return None, line


def _is_field_line(line):
    return _parse_field(line)[0] is not None


def _format_prose_md(text):
    out = []
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        lines = block.split("\n")
        if all(x.startswith("·") or x.startswith("- ") for x in lines if x.strip()):
            for x in lines:
                x = x.strip()
                if x.startswith("·"):
                    out.append(f"- {x[1:].lstrip()}")
                else:
                    out.append(x)
            out.append("")
        else:
            out.append(block.replace("\n", "  \n"))
            out.append("")
    return out


def write_markdown():
    md = [
        "# Python SDK 用户手册",
        "",
        "> 技术开发文档  ·  文档版本 **V1.0.0**  ·  发布日期 **2026/11/26**  ·  对应软件 **wlkatapython 1.0.0**",
        "",
        "---",
        "",
        "## 目录",
        "",
    ]
    for lvl, title, _ in sections:
        if lvl == 1:
            md.append(f"- [{title}](#{title.replace(' ', '-').replace('.', '').lower()})" if False else f"- **{title}**")
        elif lvl == 2:
            md.append(f"  - {title}")
    md.append("")
    md.append("---")

    for lvl, title, body in sections:
        md.append("")
        md.append(f"{'#' * lvl} {title}")
        md.append("")
        if not body:
            continue
        i = 0
        while i < len(body):
            line = body[i]
            if isinstance(line, tuple) and line and line[0] == "API_TABLE":
                rows = line[1]
                header, data = rows[0], rows[1:]
                md.append(f"| {header[0]} | {header[1]} |")
                md.append("| :--- | :--- |")
                for old, new in data:
                    md.append(f"| `{old}` | `{new}` |")
                md.append("")
                i += 1
                continue
            if isinstance(line, str) and line.startswith("示例（"):
                md.append(f"#### {line}")
                md.append("")
                md.append("```python")
                md.append(body[i + 1])
                md.append("```")
                md.append("")
                i += 2
                continue
            if isinstance(line, str) and _is_field_line(line):
                rows = []
                while i < len(body) and isinstance(body[i], str) and _is_field_line(body[i]):
                    label, val = _parse_field(body[i])
                    if label == "函数":
                        val = f"`{val}`"
                    elif label == "参数说明":
                        parts = [p.strip() for p in val.replace("；", ";").split(";") if p.strip()]
                        if len(parts) > 1:
                            val = "<br>".join(f"- {p}" for p in parts)
                    rows.append((label, val))
                    i += 1
                md.append("| 项目 | 内容 |")
                md.append("| :--- | :--- |")
                for label, val in rows:
                    val = val.replace("|", "\\|").replace("\n", "<br>")
                    md.append(f"| **{label}** | {val} |")
                md.append("")
                continue
            if isinstance(line, str):
                md.extend(_format_prose_md(line))
            i += 1

    path = out_dir / "WLKATA_Python_SDK用户手册_1.0.0.md"
    path.write_text("\n".join(md), encoding="utf-8")
    return path


# 论文常用字号：小四=12pt，五号=10.5pt，四号=14pt，三号=16pt，小二=18pt，二号=22pt
FONT_SONG = "宋体"
FONT_HEI = "黑体"
FONT_EN = "Times New Roman"
FONT_CODE = "Consolas"
SIZE_BODY = 12          # 小四 正文
SIZE_H1 = 16            # 三号 一级标题
SIZE_H2 = 14            # 四号 二级标题
SIZE_H3 = 12            # 小四 三级/示例标题
SIZE_TABLE = 10.5       # 五号 表格
SIZE_CODE = 9
SIZE_HEADER = 9
SIZE_COVER_TITLE = 22   # 二号
SIZE_COVER_META = 12    # 小四


def _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY, bold=False, color=None, ascii_font=FONT_EN):
    """中文用 east_asia，西文/数字用 Times New Roman（代码可传 Consolas）。"""
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = ascii_font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)
    rFonts.set(qn("w:cs"), ascii_font)
    if color is not None:
        run.font.color.rgb = color


def _configure_style(style, east_asia, size, bold=False, ascii_font=FONT_EN, space_before=0, space_after=6):
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.name = ascii_font
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)
    pf = style.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.5


def _shade_cell(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def _set_cell_text(cell, text, bold=False, size=SIZE_TABLE, east_asia=FONT_SONG, ascii_font=FONT_EN):
    cell.text = ""
    lines = str(text).split("\n")
    for idx, line in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.25
        run = p.add_run(line)
        _set_run_font(run, east_asia=east_asia, size=size, bold=bold, ascii_font=ascii_font)


def _add_field_table(doc, rows):
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.autofit = True
    for i, (label, val) in enumerate(rows):
        left, right = table.rows[i].cells
        _set_cell_text(left, label, bold=True, size=SIZE_TABLE, east_asia=FONT_HEI)
        _shade_cell(left, "D9E2F3")
        _set_cell_text(right, val, bold=False, size=SIZE_TABLE, east_asia=FONT_SONG)
        left.width = Cm(2.8)
        right.width = Cm(13.5)
    doc.add_paragraph("")


def _add_code_block(doc, title, code):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(title)
    _set_run_font(run, east_asia=FONT_HEI, size=SIZE_H3, bold=True)

    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    _shade_cell(cell, "F2F2F2")
    cell.text = ""
    for idx, line in enumerate(code.splitlines() or [""]):
        para = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.15
        run = para.add_run(line)
        _set_run_font(run, east_asia=FONT_SONG, size=SIZE_CODE, ascii_font=FONT_CODE)
    doc.add_paragraph("")


def _add_prose(doc, text):
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        lines = [x for x in block.split("\n") if x.strip()]
        if lines and all(x.strip().startswith("·") for x in lines):
            for x in lines:
                p = doc.add_paragraph(x.strip()[1:].lstrip(), style="List Bullet")
                p.paragraph_format.line_spacing = 1.5
                for run in p.runs:
                    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)
        elif len(lines) > 1:
            # keep intentional line breaks (do not squeeze into one paragraph)
            for x in lines:
                p = doc.add_paragraph(x.strip())
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.5
                p.paragraph_format.space_after = Pt(3)
                for run in p.runs:
                    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)
        else:
            p = doc.add_paragraph(block)
            p.paragraph_format.first_line_indent = Cm(0.74)  # 约两字符
            p.paragraph_format.line_spacing = 1.5
            for run in p.runs:
                _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)


def _add_api_table(doc, rows):
    header, data = rows[0], rows[1:]
    table = doc.add_table(rows=1 + len(data), cols=2)
    table.style = "Table Grid"
    table.autofit = True
    h0, h1 = table.rows[0].cells
    _set_cell_text(h0, header[0], bold=True, size=SIZE_TABLE, east_asia=FONT_HEI)
    _set_cell_text(h1, header[1], bold=True, size=SIZE_TABLE, east_asia=FONT_HEI)
    _shade_cell(h0, "D9E2F3")
    _shade_cell(h1, "D9E2F3")
    for i, (old, new) in enumerate(data, start=1):
        c0, c1 = table.rows[i].cells
        _set_cell_text(c0, old, size=SIZE_TABLE, ascii_font=FONT_CODE)
        _set_cell_text(c1, new, size=SIZE_TABLE, ascii_font=FONT_CODE)
        c0.width = Cm(8.0)
        c1.width = Cm(8.0)
    doc.add_paragraph("")


def _add_page_number(paragraph):
    """页脚页码域：- N -"""
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("- ")
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_HEADER, ascii_font=FONT_EN)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run2 = paragraph.add_run()
    run2._r.append(fld_begin)
    run2._r.append(instr)
    run2._r.append(fld_sep)
    run2._r.append(fld_end)
    _set_run_font(run2, east_asia=FONT_SONG, size=SIZE_HEADER, ascii_font=FONT_EN)

    run3 = paragraph.add_run(" -")
    _set_run_font(run3, east_asia=FONT_SONG, size=SIZE_HEADER, ascii_font=FONT_EN)


def _add_toc(paragraph):
    """自动目录域（含页码、点线引导符）。用 Word 打开后会提示更新域。"""
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    # \o "1-2" 大纲级别；\h 超链接；\z 隐藏页码在 web；\u 使用应用的段落大纲级别
    instr.text = r'TOC \o "1-2" \h \z \u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    # placeholder shown before Word updates fields
    text = OxmlElement("w:t")
    text.text = "（请在 Word 中右键目录 → 更新域，以生成带页码的目录）"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_BODY)


def _enable_update_fields_on_open(doc):
    """打开文档时提示/更新域（目录、页码）。"""
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def write_docx():
    doc = Document()
    _enable_update_fields_on_open(doc)

    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)   # 常见论文左边距略大
    section.right_margin = Cm(2.54)
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)

    # 样式：正文宋体小四 + Times New Roman；标题黑体
    _configure_style(doc.styles["Normal"], FONT_SONG, SIZE_BODY, bold=False, space_after=6)
    _configure_style(doc.styles["Heading 1"], FONT_HEI, SIZE_H1, bold=True, space_before=18, space_after=10)
    _configure_style(doc.styles["Heading 2"], FONT_HEI, SIZE_H2, bold=True, space_before=12, space_after=8)
    _configure_style(doc.styles["Heading 3"], FONT_HEI, SIZE_H3, bold=True, space_before=8, space_after=6)
    if "List Bullet" in doc.styles:
        _configure_style(doc.styles["List Bullet"], FONT_SONG, SIZE_BODY, space_after=3)

    # 页眉
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("Python SDK 用户手册 | 技术开发文档 V1.0.0")
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_HEADER, color=RGBColor(0x66, 0x66, 0x66))

    # 页脚页码
    footer = section.footer.paragraphs[0]
    footer.text = ""
    _add_page_number(footer)

    # ----- 封面 -----
    for _ in range(5):
        doc.add_paragraph("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Python SDK")
    _set_run_font(r, east_asia=FONT_HEI, size=SIZE_COVER_TITLE, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("用户手册")
    _set_run_font(r, east_asia=FONT_HEI, size=SIZE_COVER_TITLE, bold=True)

    for t in [
        "（技术开发文档）",
        "",
        "文档版本：V1.0.0",
        "发布日期：2026/11/26",
        "对应软件：wlkatapython 1.0.0",
    ]:
        p = doc.add_paragraph(t)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.5
        for run in p.runs:
            _set_run_font(run, east_asia=FONT_SONG, size=SIZE_COVER_META)

    # ----- 目录（自动域 + 页码）-----
    doc.add_page_break()
    h = doc.add_heading("目录", level=1)
    for run in h.runs:
        _set_run_font(run, east_asia=FONT_HEI, size=SIZE_H1, bold=True)
    toc_p = doc.add_paragraph()
    _add_toc(toc_p)
    tip = doc.add_paragraph()
    tip.paragraph_format.space_before = Pt(12)
    run = tip.add_run(
        "说明：若目录尚未显示条目与页码，请在 Microsoft Word 中打开本文档，"
        "右键目录选择「更新域」→「更新整个目录」。"
    )
    _set_run_font(run, east_asia=FONT_SONG, size=SIZE_TABLE, color=RGBColor(0x66, 0x66, 0x66))

    # ----- 正文 -----
    for lvl, title, body in sections:
        level = 1 if lvl == 1 else 2
        h = doc.add_heading(title, level=level)
        for run in h.runs:
            _set_run_font(
                run,
                east_asia=FONT_HEI,
                size=SIZE_H1 if level == 1 else SIZE_H2,
                bold=True,
            )
        if not body:
            continue
        i = 0
        while i < len(body):
            line = body[i]
            if isinstance(line, tuple) and line and line[0] == "API_TABLE":
                _add_api_table(doc, line[1])
                i += 1
                continue
            if isinstance(line, str) and line.startswith("示例（"):
                _add_code_block(doc, line, body[i + 1])
                i += 2
                continue
            if isinstance(line, str) and _is_field_line(line):
                rows = []
                while i < len(body) and isinstance(body[i], str) and _is_field_line(body[i]):
                    label, val = _parse_field(body[i])
                    if label == "参数说明":
                        parts = [p.strip() for p in val.replace("；", ";").split(";") if p.strip()]
                        if len(parts) > 1:
                            val = "\n".join(f"· {p}" for p in parts)
                    rows.append((label, val))
                    i += 1
                _add_field_table(doc, rows)
                continue
            if isinstance(line, str):
                _add_prose(doc, line)
            i += 1

    path = out_dir / "WLKATA_Python_SDK用户手册_1.0.0.docx"
    try:
        doc.save(str(path))
    except PermissionError:
        path = out_dir / "WLKATA_Python_SDK用户手册_1.0.0_排版.docx"
        doc.save(str(path))
    return path


def _try_update_toc_with_word(path: Path):
    """Use local Word to refresh TOC page numbers if available."""
    try:
        import win32com.client  # type: ignore
    except Exception as exc:
        return f"skip COM import: {exc}"
    word = None
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(path.resolve()))
        doc.Fields.Update()
        for toc in doc.TablesOfContents:
            toc.Update()
        doc.Save()
        doc.Close(False)
        return "TOC updated"
    except Exception as exc:
        return f"skip COM update: {type(exc).__name__}: {exc}"
    finally:
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass


if __name__ == "__main__":
    md_path = write_markdown()
    docx_path = write_docx()
    print("MD", md_path)
    print("DOCX", docx_path, docx_path.stat().st_size)
    print(_try_update_toc_with_word(docx_path))
