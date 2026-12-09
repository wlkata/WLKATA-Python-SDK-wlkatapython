"""WiFi TCP transport.

Same host:port is shared across robots (refcount), for RS485-over-WiFi gateways.

    robot = Mirobot(transport=Wifi(), wait_idle=True, debug=True)
    robot.connect("192.168.4.1")           # port 7676, address -1
    robot.connect("192.168.4.1", 7676)     # TCP port then bus address
    robot.connect("192.168.4.1", 7676, 1)  # TCP 7676, @1
"""

import socket
import threading

from wlkatapython.log import _WIFI_LOGGER_NAME
from wlkatapython.transport.base import SocketLineStream, TransportBase

DEFAULT_PORT = 7676
DEFAULT_TIMEOUT = 5.0

# "host:port" -> {"stream", "sock", "refs"}
_shared_tcp = {}
_shared_tcp_guard = threading.Lock()


class Wifi(TransportBase):
    """
    TCP transport. Same line protocol as UART (``\\r\\n``, optional ``@addr``).

    Same ``host:port`` is shared (like ``Rs485`` port sharing).

    Parameters
    ----------
    timeout : float
        TCP connect timeout in seconds
    """

    _logger_name = _WIFI_LOGGER_NAME

    def __init__(self, timeout=DEFAULT_TIMEOUT):
        super().__init__()
        self.timeout = timeout
        self.port = DEFAULT_PORT
        self._sock = None
        self._shared_key = None
        self._owned_share = False

    @staticmethod
    def scan(port=None, timeout=None, workers=None, subnets=None):
        """Scan LAN for hosts with open WiFi TCP port (default 7676).

        Returns reachable IP strings, e.g. ``[\"172.16.30.54\"]``.
        """
        from wlkatapython.discovery import (
            DEFAULT_WIFI_PROBE_TIMEOUT,
            DEFAULT_WIFI_WORKERS,
            WIFI_TCP_PORT,
            list_wifi_hosts,
        )

        return list_wifi_hosts(
            port=WIFI_TCP_PORT if port is None else port,
            timeout=(
                DEFAULT_WIFI_PROBE_TIMEOUT if timeout is None else timeout
            ),
            workers=DEFAULT_WIFI_WORKERS if workers is None else workers,
            subnets=subnets,
        )

    def _parse_conn(self, conn, default_port):
        if isinstance(conn, tuple) and len(conn) == 2:
            return str(conn[0]), int(conn[1])
        if isinstance(conn, str):
            if ":" in conn:
                host, port = conn.rsplit(":", 1)
                return host, int(port)
            return conn, int(default_port)
        raise TypeError(
            "WiFi conn must be (host, port), 'host:port', or 'host'"
        )

    def connect(self, conn, port=DEFAULT_PORT, address=-1, device=None, timeout=None):
        """Open or join a shared TCP connection; set bus ``@address``.

        Parameters
        ----------
        conn : tuple | str
            ``(host, port)``, ``"host:port"``, or ``"host"`` (uses ``port``).
        port : int, optional
            TCP port when ``conn`` is host-only (default 7676).
        address : int, optional
            Bus address (-1 = no ``@`` prefix).
        device : str, optional
            Label for log context.
        timeout : float, optional
            Override connect timeout (seconds).

        Returns
        -------
        None
        """
        host, resolved_port = self._parse_conn(conn, default_port=port)
        self.port = resolved_port
        key = f"{host}:{resolved_port}"
        self.close()
        to = self.timeout if timeout is None else timeout
        with _shared_tcp_guard:
            entry = _shared_tcp.get(key)
            if entry is not None and entry["sock"] is not None:
                entry["refs"] += 1
                self.stream = entry["stream"]
                self._sock = entry["sock"]
            else:
                sock = socket.create_connection((host, resolved_port), timeout=to)
                stream = SocketLineStream(sock)
                _shared_tcp[key] = {"stream": stream, "sock": sock, "refs": 1}
                self.stream = stream
                self._sock = sock
            self._shared_key = key
            self._owned_share = True
        self._bind_context(f"tcp://{key}", address, device=device)

    def close(self):
        """Release this instance's share of the TCP link.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        if self._owned_share and self._shared_key:
            key = self._shared_key
            with _shared_tcp_guard:
                entry = _shared_tcp.get(key)
                if entry is not None:
                    entry["refs"] -= 1
                    if entry["refs"] <= 0:
                        try:
                            entry["stream"].close()
                        except Exception:
                            pass
                        try:
                            entry["sock"].close()
                        except Exception:
                            pass
                        _shared_tcp.pop(key, None)
            self.stream = None
            self._sock = None
            self._shared_key = None
            self._owned_share = False
            return
        if self.stream is not None:
            try:
                self.stream.close()
            except Exception:
                pass
        self.stream = None
        self._sock = None
        self._shared_key = None
        self._owned_share = False
