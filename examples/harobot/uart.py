"""Harobot + UART 公开 API 走查（仅 UART/RS485，无 WiFi/BLE）。

改 ``PORT`` 后整文件运行。默认波特率 115200。
气动用 ``pump`` / ``gripper``（与 MiroMax 的 pump_* 不同）。
"""

from wlkatapython import Harobot, Uart

PORT = "COM5"

arm = Harobot(transport=Uart(), wait_idle=True, debug=True)

try:
    arm.connect(PORT)

    # Harobot.homing 会先 restart 再回零
    arm.homing(mode=8)
    arm.zero()
    arm.speed(50)
    arm.write_coordinate(0, 0, x=249, y=0, z=200, a=0, b=0, c=0)
    arm.write_coordinate(1, 1, z=-20)
    arm.write_angle(
        0, joint1=0, joint2=0, joint3=0, joint4=0, joint5=0, joint6=0, joint7=0
    )
    arm.write_expand(0, 0, d=0)
    arm.write_delay(1)
    # arm.cancel()

    arm.gripper(1)
    arm.gripper(0)
    arm.pump(1)
    arm.pump(0)
    arm.pwm_write(50)

    # arm.run_file("demo", num=False)

    print("state:", arm.get_state())
    print("status:", arm.get_status())
    print("angle1:", arm.get_angle(1))
    print("coord Z:", arm.get_coordinate(3))

    arm.set_wait_idle(True)
    arm.set_debug(True)
    arm.send_msg("?")
    arm.wait_until_idle()
    arm.settle(0.5)
finally:
    arm.close()
