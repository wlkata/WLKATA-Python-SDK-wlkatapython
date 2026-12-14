"""RS485 transport (multi-drop, ``@address`` prefix).

Same port name is shared across robots (refcount).
Use robots sequentially on one bus; do not drive two arms in parallel threads.
"""

import threading

import serial

from wlkatapython.exceptions import ParameterError, TransportError
from wlkatapython.log import _RS485_LOGGER_NAME
from wlkatapython.transport.base import TransportBase
from wlkatapython.transport.uart import (
    DEFAULT_TIMEOUT,
    configure_serial_lines,
)

DEFAULT_BAUDRATE = 38400

# port_name -> {"serial", "refs"}
_shared_ports = {}
_shared_ports_guard = threading.Lock()


class Rs485(TransportBase):
    """
    RS485 multi-drop transport. Requires bus address ``address`` >= 0.

    Parameters
    ----------
    timeout : float
        Default read timeout in seconds (default 1.0).
    """

    _logger_name = _RS485_LOGGER_NAME

    def __init__(self, timeout=DEFAULT_TIMEOUT):
        super().__init__()
        self.baudrate = DEFAULT_BAUDRATE
        self.timeout = timeout
        self._owned_serial = False
        self._shared_port_key = None

    @staticmethod
    def scan():
        """List RS485 USB ports (VID ``1A86``, PID ``7523``)."""
        from wlkatapython.discovery import list_rs485_ports

        return list_rs485_ports()

    def connect(
        self,
        conn,
        address,
        baudrate=DEFAULT_BAUDRATE,
        timeout=None,
        *,
        device=None,
    ):
        """Bind RS485 port and bus address (required).

        Parameter order: port, address, baudrate, timeout; ``device`` is keyword-only.

        Parameters
        ----------
        conn : str | int | serial.Serial
            Port name ``"COM5"`` or an open ``serial.Serial``. Same name is shared.
        address : int
            Bus address 0–255 (required). Commands get ``@address`` prefix.
        baudrate : int, optional
            Baud rate when opening the port (default 38400).
            Ignored if the port is already open (shared).
        timeout : float, optional
            Override default read timeout (seconds).
        device : str, optional
            Label for log context.

        Returns
        -------
        None
        """
        if address is None or int(address) < 0:
            raise ParameterError(
                "Rs485 requires bus address >= 0 "
                "(e.g. connect('COM5', 1))"
            )
        address = int(address)
        self.baudrate = int(baudrate)
        self.close()
        try:
            if isinstance(conn, serial.Serial):
                self.stream = conn
                self._owned_serial = False
                self._shared_port_key = None
                br = getattr(conn, "baudrate", None)
                if br is not None:
                    self.baudrate = int(br)
            elif isinstance(conn, (str, int)):
                key = str(conn)
                to = self.timeout if timeout is None else timeout
                with _shared_ports_guard:
                    entry = _shared_ports.get(key)
                    if entry is not None and entry["serial"].is_open:
                        entry["refs"] += 1
                        self.stream = entry["serial"]
                        self.baudrate = int(entry["serial"].baudrate)
                        self._io_lock = entry["io_lock"]
                    else:
                        ser = serial.Serial(key, self.baudrate, timeout=to)
                        io_lock = threading.RLock()
                        _shared_ports[key] = {
                            "serial": ser,
                            "refs": 1,
                            "io_lock": io_lock,
                        }
                        self.stream = ser
                        self._io_lock = io_lock
                    self._owned_serial = True
                    self._shared_port_key = key
            else:
                raise TypeError(
                    "RS485 conn must be port name (str/int) or serial.Serial"
                )
        except (serial.SerialException, OSError, ValueError) as exc:
            raise TransportError(f"RS485 connect failed: {exc}") from exc
        # Only poke DTR/RTS when this instance opens the port (avoid bus glitch
        # when a second robot joins a shared COM).
        if self._owned_serial and (
            self._shared_port_key is None
            or _shared_ports.get(self._shared_port_key, {}).get("refs") == 1
        ):
            configure_serial_lines(self.stream)
        elif not self._owned_serial:
            configure_serial_lines(self.stream)
        port = getattr(self.stream, "port", str(conn))
        self._bind_context(port, address, device=device)

    def close(self):
        """Release this instance's share of the serial port.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        if self.stream is not None and self._owned_serial and self._shared_port_key:
            key = self._shared_port_key
            with _shared_ports_guard:
                entry = _shared_ports.get(key)
                if entry is not None:
                    entry["refs"] -= 1
                    if entry["refs"] <= 0:
                        try:
                            entry["serial"].close()
                        except Exception:
                            pass
                        _shared_ports.pop(key, None)
            self.stream = None
            self._owned_serial = False
            self._shared_port_key = None
            return
        self.stream = None
        self._owned_serial = False
        self._shared_port_key = None
