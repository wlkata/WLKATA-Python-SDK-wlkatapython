from wlkatapython import MiroMax, Bluetooth,BLE,Wifi,Rs485,Uart

PORT = Wifi.scan()
print(PORT[0])
if len(PORT) > 0:
# 172.16.30.54:7676
    robot = MiroMax(transport=Wifi(), wait_idle=True, debug=True)
    # robot.set_debug(True)          # enable I/O log later
    # robot.set_wait_idle(True)      # wait Idle after motion

    # --- connect
    robot.connect(PORT[0],7676)            # address fixed -1 for Uart
    # robot.connect(PORT, timeout=1.0)

    # robot.homing()
    # robot.run_file("test")
    for i in range(3):
        robot.write_coordinate(0,0,249,0,230,0,0,0)
        robot.pump_suction(1,10)
        robot.write_coordinate(0,0,249,0, 210,0,0,0)
        robot.pump_suction(0,10)
else:
    print("No port found")
# robot.pwm_write(87.5,20)
