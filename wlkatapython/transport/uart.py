"""USB / UART transport (single device, no ``@`` address prefix).
USB

For RS485 multi-drop use ``Rs485``.
"""

import serial

from wlkatapython.exceptions import TransportError
from wlkatapython.log import _UART_LOGGER_NAME
from wlkatapython.transport.base import TransportBase

# USB/UART defaults
DEFAULT_BAUDRATE = 115200
DEFAULT_TIMEOUT = 1.0


def configure_serial_lines(ser):
    """Set RTS low and DTR high after open (USB-UART / RS485 adapters).
    """
    if ser is None:
        return
    try:
        ser.dtr = True
        ser.rts = False
    except Exception:
        pass


class Uart(TransportBase):
    """
    USB / UART transport for a single WLKATA device.

    Parameters
    ----------
    timeout : float
        Default read timeout in seconds (default 1.0).
    """

    _logger_name = _UART_LOGGER_NAME

    def __init__(self, timeout=DEFAULT_TIMEOUT):
        super().__init__()
        self.baudrate = DEFAULT_BAUDRATE  # fixed 115200
        self.timeout = timeout
        self._owned_serial = False

    @staticmethod
    def scan():
        """List UART USB ports (VID ``303A``, PID ``1001``)."""
        from wlkatapython.discovery import list_uart_ports

        return list_uart_ports()

    def connect(
        self,
        conn,
        address=-1,
        baudrate=None,
        timeout=None,
        *,
        device=None,
    ):
        """Open USB/UART port. Address is always -1 (no ``@`` prefix).

        Parameter order: port, address, baudrate, timeout; ``device`` is keyword-only.

        Parameters
        ----------
        conn : str | int | serial.Serial
            Port name ``"COM5"`` or an open ``serial.Serial``.
        address : int, optional
            Must be -1. For bus address use ``Rs485``.
        baudrate : int, optional
            Baud when opening by port name (default 115200).
        timeout : float, optional
            Override default read timeout (seconds).
        device : str, optional
            Label for log context.

        Returns
        -------
        None
        """
        if address != -1:
            from wlkatapython.exceptions import ParameterError

            raise ParameterError(
                "Uart does not use bus address; use Rs485 "
                "for RS485 multi-drop (e.g. connect('COM5', 1))"
            )
        if baudrate is not None:
            self.baudrate = int(baudrate)
        self.close()
        try:
            if isinstance(conn, serial.Serial):
                self.stream = conn
                self._owned_serial = False
                br = getattr(conn, "baudrate", None)
                if br is not None:
                    self.baudrate = int(br)
            elif isinstance(conn, (str, int)):
                to = self.timeout if timeout is None else timeout
                self.stream = serial.Serial(
                    str(conn), self.baudrate, timeout=to
                )
                self._owned_serial = True
            else:
                raise TypeError(
                    "UART conn must be port name (str/int) or serial.Serial"
                )
        except (serial.SerialException, OSError, ValueError) as exc:
            raise TransportError(f"UART connect failed: {exc}") from exc
        configure_serial_lines(self.stream)
        port = getattr(self.stream, "port", str(conn))
        self._bind_context(port, -1, device=device)

    def close(self):
        """Close the serial port if this instance opened it.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        if self.stream is not None and self._owned_serial:
            closer = getattr(self.stream, "close", None)
            if callable(closer):
                try:
                    closer()
                except Exception:
                    pass
        self.stream = None
        self._owned_serial = False
