"""Wifi transport: connect(host, tcp_port=7676, address).

``Wifi.scan()`` probes the LAN for hosts with TCP 7676 open.
"""

from wlkatapython import MiroMax, Wifi

hosts = Wifi.scan()
HOST = hosts[0] if hosts else "172.16.30.54"

with MiroMax(transport=Wifi(timeout=10.0), wait_idle=True, debug=True) as arm:
    # connect(host, port=7676, address=-1) — TCP port then bus address
    arm.connect(HOST)
    # arm.connect(HOST, 7676, 1)
    # arm.connect(HOST, port=7676, address=1)
    # arm.connect((HOST, 7676), address=1)
    # arm.connect(f"{HOST}:7676", address=1)

    arm.homing()
    arm.pump_suction(1)
    arm.pump_suction(0)
    print(arm.get_state())
