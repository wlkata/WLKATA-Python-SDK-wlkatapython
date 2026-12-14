"""Scan USB-serial, LAN WiFi TCP, and BLE devices for WLKATA links.

USB VID/PID filters
-------------------
- UART  : VID ``303A``, PID ``1001``
- RS485 : VID ``1A86``, PID ``7523``

WiFi
----
- Probe local /24 subnets for TCP port ``7676`` (connectable hosts)

BLE
---
- Advertised name matching ``ExBox-*``
"""

import asyncio
import re
import socket
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

# USB filters (hex)
UART_VID = 0x303A
UART_PID = 0x1001
RS485_VID = 0x1A86
RS485_PID = 0x7523

# WiFi TCP probe
WIFI_TCP_PORT = 7676
DEFAULT_WIFI_PROBE_TIMEOUT = 0.35
DEFAULT_WIFI_WORKERS = 128

BLE_NAME_RE = re.compile(r"^ExBox-", re.IGNORECASE)
DEFAULT_BLE_SCAN_TIMEOUT = 5.0


def _norm_hex_id(value):
    # type: (object) -> Optional[int]
    if value is None:
        return None
    if isinstance(value, int):
        return value & 0xFFFF
    text = str(value).strip().lower().replace("0x", "")
    try:
        return int(text, 16) & 0xFFFF
    except ValueError:
        return None


def _port_vid_pid(port):
    """Return (vid, pid) ints from a pyserial ListPortInfo."""
    vid = getattr(port, "vid", None)
    pid = getattr(port, "pid", None)
    if vid is not None and pid is not None:
        return int(vid) & 0xFFFF, int(pid) & 0xFFFF
    # Fallback: parse USB\\VID_xxxx&PID_yyyy from hwid / pnpid
    hwid = getattr(port, "hwid", "") or ""
    m = re.search(r"VID_([0-9A-Fa-f]{4}).*PID_([0-9A-Fa-f]{4})", hwid, re.I)
    if m:
        return int(m.group(1), 16), int(m.group(2), 16)
    return None, None


def list_serial_ports(vid=None, pid=None, any_id=None):
    """List COM ports matching USB VID/PID filters.

    Parameters
    ----------
    vid, pid : int | str, optional
        Require both when given.
    any_id : int | str, optional
        Match if either VID or PID equals this value.

    Returns
    -------
    list[str]
        Port device names, e.g. ``["COM3", "COM4"]``.
    """
    from serial.tools import list_ports

    want_vid = _norm_hex_id(vid)
    want_pid = _norm_hex_id(pid)
    want_any = _norm_hex_id(any_id)
    found = []
    for port in list_ports.comports():
        p_vid, p_pid = _port_vid_pid(port)
        if p_vid is None and p_pid is None:
            continue
        if want_any is not None:
            if p_vid == want_any or p_pid == want_any:
                found.append(port.device)
            continue
        if want_vid is not None and p_vid != want_vid:
            continue
        if want_pid is not None and p_pid != want_pid:
            continue
        if want_vid is None and want_pid is None:
            continue
        found.append(port.device)
    return found


def list_uart_ports():
    """USB-UART adapters: VID ``303A``, PID ``1001``."""
    return list_serial_ports(vid=UART_VID, pid=UART_PID)


def list_rs485_ports():
    """USB-RS485 adapters: VID ``1A86``, PID ``7523``."""
    return list_serial_ports(vid=RS485_VID, pid=RS485_PID)


def _local_subnet_prefixes(include_adjacent=True):
    """Guess /24 prefixes from this machine's IPv4 addresses.

    When ``include_adjacent`` is True, also include third-octet ±1 subnets
    (e.g. PC on 172.16.31.x also probes 172.16.30.x / 172.16.32.x).
    """
    prefixes = set()

    def _add(ip):
        if not ip or ip.startswith("127."):
            return
        parts = ip.split(".")
        if len(parts) != 4:
            return
        a, b, c = parts[0], parts[1], int(parts[2])
        prefixes.add(f"{a}.{b}.{c}.")
        if include_adjacent:
            for delta in (-1, 1):
                n = c + delta
                if 0 <= n <= 255:
                    prefixes.add(f"{a}.{b}.{n}.")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            _add(sock.getsockname()[0])
        finally:
            sock.close()
    except OSError:
        pass

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            _add(info[4][0])
    except OSError:
        pass

    return sorted(prefixes)


def _tcp_open(host, port, timeout):
    """Return host if TCP connect succeeds, else None."""
    try:
        with socket.create_connection((host, int(port)), timeout=float(timeout)):
            return host
    except OSError:
        return None


def list_wifi_hosts(
    port=WIFI_TCP_PORT,
    timeout=DEFAULT_WIFI_PROBE_TIMEOUT,
    workers=DEFAULT_WIFI_WORKERS,
    subnets=None,
):
    """Scan LAN for hosts with an open WiFi/TCP service port.

    Probes each address in local /24 subnet(s) (or ``subnets``) for TCP
    ``port`` (default 7676). Returns IPs that accept a connection.

    Parameters
    ----------
    port : int
        TCP port to probe (default 7676).
    timeout : float
        Per-host connect timeout in seconds.
    workers : int
        Concurrent probe threads.
    subnets : list[str], optional
        Prefixes like ``\"172.16.30.\"`` or CIDR ``\"172.16.30.0/24\"``.
        Default: auto-detect from local interfaces.

    Returns
    -------
    list[str]
        Reachable host IPs, e.g. ``[\"172.16.30.54\"]``.
    """
    if subnets is None:
        prefixes = _local_subnet_prefixes()
    else:
        prefixes = []
        for item in subnets:
            text = str(item).strip()
            if "/" in text:
                text = text.split("/", 1)[0]
            parts = text.split(".")
            if len(parts) >= 3:
                prefixes.append(".".join(parts[:3]) + ".")
        prefixes = sorted(set(prefixes))

    if not prefixes:
        return []

    hosts = []
    for prefix in prefixes:
        for last in range(1, 255):
            hosts.append(prefix + str(last))

    found = []
    worker_count = max(1, min(int(workers), len(hosts)))
    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        futures = [
            pool.submit(_tcp_open, host, port, timeout) for host in hosts
        ]
        for fut in as_completed(futures):
            host = fut.result()
            if host:
                found.append(host)
    return sorted(found, key=lambda ip: tuple(int(x) for x in ip.split(".")))


# Backward-compatible alias
list_wifi_ports = list_wifi_hosts


def list_ble_devices(timeout=DEFAULT_BLE_SCAN_TIMEOUT, name_re=None):
    """Scan BLE advertisements for ExBox-* (or custom) names.

    Parameters
    ----------
    timeout : float
        Scan duration in seconds.
    name_re : str | re.Pattern, optional
        Name filter; default ``^ExBox-``.

    Returns
    -------
    list[str]
        Matching advertised names (deduplicated, sorted).
    """
    try:
        from bleak import BleakScanner
    except ImportError as exc:
        raise ImportError(
            'BLE scan requires bleak. Install with: pip install "wlkatapython[ble]"'
        ) from exc

    pattern = name_re if name_re is not None else BLE_NAME_RE
    if isinstance(pattern, str):
        pattern = re.compile(pattern, re.IGNORECASE)

    async def _scan():
        devices = await BleakScanner.discover(timeout=float(timeout))
        names = []
        for d in devices:
            name = getattr(d, "name", None)
            if name and pattern.search(name):
                names.append(name)
        return sorted(set(names))

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_scan())

    # Already inside an event loop: run scan on a worker thread
    result = []
    error = []

    def _runner():
        try:
            result.append(asyncio.run(_scan()))
        except Exception as exc:  # noqa: BLE001
            error.append(exc)

    t = threading.Thread(target=_runner, daemon=True)
    t.start()
    t.join()
    if error:
        raise error[0]
    return result[0] if result else []


def list_devices(
    link="uart",
    ble_timeout=DEFAULT_BLE_SCAN_TIMEOUT,
    wifi_port=WIFI_TCP_PORT,
    wifi_timeout=DEFAULT_WIFI_PROBE_TIMEOUT,
):
    """Scan devices for a link type and return a name/port/IP list.

    Parameters
    ----------
    link : str
        ``uart`` / ``rs485`` / ``wifi`` / ``ble`` (or ``bluetooth``).
    ble_timeout : float
        BLE scan timeout (seconds).
    wifi_port : int
        TCP port probed for WiFi scan (default 7676).
    wifi_timeout : float
        Per-host TCP connect timeout for WiFi scan.

    Returns
    -------
    list[str]
        Matching COM ports, host IPs, or BLE advertised names.
    """
    key = str(link).strip().lower()
    if key in ("uart", "serial", "usb"):
        return list_uart_ports()
    if key in ("rs485", "485"):
        return list_rs485_ports()
    if key in ("wifi", "tcp"):
        return list_wifi_hosts(port=wifi_port, timeout=wifi_timeout)
    if key in ("ble", "bluetooth", "bt"):
        return list_ble_devices(timeout=ble_timeout)
    raise ValueError(
        f"Unknown link {link!r}; use uart / rs485 / wifi / ble"
    )

# metadata: English-first last-touch refresh for GitHub UI
