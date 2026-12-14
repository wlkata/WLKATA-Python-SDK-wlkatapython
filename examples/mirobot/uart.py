"""Mirobot + UART 公开 API 走查。

改 ``PORT`` 后整文件运行。默认波特率 115200，地址固定 -1。
``Uart.scan()`` 按 VID ``303A`` / PID ``1001`` 找口。
坐标 / 文件名按现场改；无多功能控制器时可注释 GPIO。
"""

from wlkatapython import Mirobot, Uart

# ports = Uart.scan()
# PORT = ports[0] if ports else "COM4"
PORT = "COM4"

robot = Mirobot(transport=Uart(), wait_idle=True, debug=True)

try:
    # connect(port, address=-1, baudrate=None, timeout=None, device=None)
    robot.connect(PORT)
    # robot.connect(PORT, -1, 115200, 1.0)

    # --- 运动
    # robot.restart()  # o100；按需打开
    robot.homing(mode=8)
    robot.zero()
    robot.speed(50)
    robot.write_coordinate(0, 0, x=200, y=0, z=150, a=0, b=0, c=0)
    robot.write_coordinate(1, 1, z=-10)
    robot.write_angle(0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0)
    robot.write_expand(0, 0, d=0)
    robot.write_delay(1)
    # robot.cancel()

    # --- 末端
    robot.gripper(1)
    robot.gripper(0)
    robot.pump(1)
    robot.pump(0)
    robot.pwm_write(500)

    # --- 离线文件
    # robot.run_file("test12", num=False)
    # robot.run_file("demo", num=True)

    # --- 状态：get_state=o103；完整位姿 get_status=? 
    print("state:", robot.get_state())
    print("status:", robot.get_status())
    print("angle1:", robot.get_angle(1))
    print("coord X:", robot.get_coordinate(1))
    print("pump:", robot.get_pump())
    print("mode:", robot.get_mode())
    print("version:", robot.version())

    # --- 辅助
    robot.set_wait_idle(True)
    robot.set_debug(True)
    robot.send_msg("?")
    robot.wait_until_idle()
    robot.settle(0.5)

    # --- GPIO（多功能控制器）
    # robot.gpio_init()
    # robot.gpio_mode_write("D1", 1)
    # print("gpio mode:", robot.gpio_mode_read("D1"))
finally:
    robot.close()

# 上下文管理器：退出 with 时自动 close
# with Mirobot(transport=Uart(), wait_idle=True, debug=True) as arm:
#     arm.connect(PORT)
#     print(arm.get_state())
