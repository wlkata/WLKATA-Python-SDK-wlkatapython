"""Bluetooth LE transport (cross-platform via bleak).

Notes
----
- bleak supports **BLE** only, not classic Bluetooth SPP/RFCOMM.
- By default pass the advertised name: scan → connect → use FFE1 for both write/notify.
- Scan/connect retries on failure (default 5), then raises.
- Override with ``rx_uuid`` / ``tx_uuid``, or set ``auto_discover=True`` to auto-pick.

Usage
----
    # Documented for MiroMax. Mirobot / MT4 / E4: UART / RS485 only.
    robot = MiroMax(transport=Bluetooth(), wait_idle=True, debug=True)
    robot.connect("wlkata_blt_ECF396")  # default address=-1
"""
import asyncio
import logging
import re
import threading
import time

from wlkatapython.exceptions import TransportError
from wlkatapython.log import _BLUETOOTH_LOGGER_NAME, ensure_handler
from wlkatapython.transport.base import (
    BLE_SEND_POST_DELAY_S,
    LineBufferStream,
    TransportBase,
)
# Default ExBox-style UART: one duplex characteristic
DEFAULT_SERVICE_UUID = "0000FFE0-0000-1000-8000-00805F9B34FB"
DEFAULT_RX_UUID = "0000FFE1-0000-1000-8000-00805F9B34FB"  # write to device
DEFAULT_TX_UUID = "0000FFE1-0000-1000-8000-00805F9B34FB"  # notify from device
# Nordic UART Service: preferred when auto_discover=True
NUS_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
# Scan / connect retries
DEFAULT_CONNECT_RETRIES = 5       # max scan+connect attempts
DEFAULT_RETRY_DELAY_S = 1.0       # delay between attempts (s)
# Skip standard GAP/GATT services to avoid wrong pick
_SKIP_SERVICE_UUIDS = {
    "00001800-0000-1000-8000-00805f9b34fb",  # Generic Access
    "00001801-0000-1000-8000-00805f9b34fb",  # Generic Attribute
    "0000180a-0000-1000-8000-00805f9b34fb",  # Device Information
    "0000180f-0000-1000-8000-00805f9b34fb",  # Battery
}
_MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
_UUID_RE = re.compile(
    r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$"
)
def _norm_uuid(value: str) -> str:
    return str(value).lower()
def _is_writable(props) -> bool:
    return "write" in props or "write-without-response" in props
def _is_notifiable(props) -> bool:
    return "notify" in props or "indicate" in props
class _BleakLineStream(LineBufferStream):
    """Sync stream over bleak notify + write.
    """
    def __init__(self, runner, client, rx_uuid, write_with_response=False):
        super().__init__()
        self._runner = runner
        self._client = client
        self._rx_uuid = rx_uuid
        self._write_with_response = write_with_response
    def write(self, data: bytes):
        self._runner.run(
            self._client.write_gatt_char(
                self._rx_uuid,
                data,
                response=self._write_with_response,
            )
        )
    def close(self):
        try:
            self._runner.run(self._client.disconnect())
        except Exception:
            pass
        self._runner.stop()
class _AsyncRunner:
    """Background asyncio loop for sync bleak calls.
    """
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
    def run(self, coro, timeout=30.0):
        fut = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return fut.result(timeout=timeout)
    def stop(self):
        self.loop.call_soon_threadsafe(self.loop.stop)
def _looks_like_ble_address(value: str) -> bool:
    return bool(_MAC_RE.match(value) or _UUID_RE.match(value))
def _pick_uart_characteristics(services, prefer_service_uuid=None):
    """From GATT services, pick (service_uuid, rx_uuid, tx_uuid, write_with_response).

    Prefer explicit/NUS/default FFE0 service; else first writable + notify service.
    """
    service_list = list(services)
    prefer = _norm_uuid(prefer_service_uuid) if prefer_service_uuid else None
    nus = _norm_uuid(NUS_SERVICE_UUID)
    default_svc = _norm_uuid(DEFAULT_SERVICE_UUID)
    def rank(service):
        su = _norm_uuid(service.uuid)
        if prefer and su == prefer:
            return 0
        elif su == nus:
            return 1
        elif su == default_svc:
            return 2
        elif su in _SKIP_SERVICE_UUIDS:
            return 99
        return 3
    candidates = []
    for service in sorted(service_list, key=rank):
        su = _norm_uuid(service.uuid)
        if su in _SKIP_SERVICE_UUIDS and su != prefer:
            continue
        writers = [
            c for c in service.characteristics if _is_writable(c.properties)
        ]
        notifiers = [
            c for c in service.characteristics if _is_notifiable(c.properties)
        ]
        if not writers or not notifiers:
            continue
        rx = writers[0]
        tx = notifiers[0]
        if _norm_uuid(rx.uuid) == _norm_uuid(tx.uuid):
            if len(writers) > 1:
                rx = writers[1]
            elif len(notifiers) > 1:
                tx = notifiers[1]
        write_with_response = (
            "write-without-response" not in rx.properties
            and "write" in rx.properties
        )
        candidates.append(
            (rank(service), service.uuid, rx.uuid, tx.uuid, write_with_response)
        )
    if not candidates:
        detail = []
        for service in service_list:
            chars = [
                f"{c.uuid}{list(c.properties)}" for c in service.characteristics
            ]
            detail.append(f"{service.uuid}: {chars}")
        raise TransportError(
            "No BLE UART-like characteristics found "
            "(need one writable + one notify/indicate). "
            f"Services: {detail or '[]'}"
        )
    candidates.sort(key=lambda item: item[0])
    _, service_uuid, rx_uuid, tx_uuid, write_with_response = candidates[0]
    return service_uuid, rx_uuid, tx_uuid, write_with_response
class Bluetooth(TransportBase):
    """
    BLE transport using bleak (cross-platform).

    Parameters
    ----------
    auto_discover : bool
        False (default): use ``rx_uuid`` / ``tx_uuid`` (default both FFE1).
        True: auto-find writable/notify characteristics after connect.
    service_uuid / rx_uuid / tx_uuid : str
        Used when ``auto_discover=False``; pass custom values to override defaults.
        When ``auto_discover=True``, ``service_uuid`` is only a preferred match hint.
    scan_timeout : float
        Single scan timeout in seconds
    connect_retries : int
        Max scan+connect attempts (default 5)
    retry_delay : float
        Seconds between attempts (default 1.0)
    """

    _logger_name = _BLUETOOTH_LOGGER_NAME

    def __init__(
        self,
        auto_discover=False,
        service_uuid=DEFAULT_SERVICE_UUID,
        rx_uuid=DEFAULT_RX_UUID,
        tx_uuid=DEFAULT_TX_UUID,
        scan_timeout=10.0,
        connect_retries=DEFAULT_CONNECT_RETRIES,
        retry_delay=DEFAULT_RETRY_DELAY_S,
    ):
        super().__init__()
        self.auto_discover = auto_discover
        self.service_uuid = service_uuid
        self.rx_uuid = rx_uuid
        self.tx_uuid = tx_uuid
        self.scan_timeout = scan_timeout
        self.connect_retries = max(1, int(connect_retries))
        self.retry_delay = max(0.0, float(retry_delay))
        self.send_post_delay = BLE_SEND_POST_DELAY_S
        self._write_with_response = False
        self._runner = None
        self._client = None

    @staticmethod
    def scan(timeout=None):
        """List BLE devices whose name matches ``ExBox-*``."""
        from wlkatapython.discovery import (
            DEFAULT_BLE_SCAN_TIMEOUT,
            list_ble_devices,
        )

        return list_ble_devices(
            timeout=DEFAULT_BLE_SCAN_TIMEOUT if timeout is None else timeout
        )

    async def _scan_once(self, conn: str):
        """Single scan attempt. Returns (target_or_None, visible_names).
        """
        from bleak import BleakScanner
        devices = await BleakScanner.discover(timeout=self.scan_timeout)
        names = sorted({d.name for d in devices if d.name})
        if _looks_like_ble_address(conn):
            for d in devices:
                if d.address and d.address.upper() == conn.upper():
                    return d, names
            # MAC not in scan list: still return address for connect retry
            return conn, names
        exact = [d for d in devices if d.name == conn]
        if exact:
            return exact[0], names
        partial = [d for d in devices if d.name and conn in d.name]
        if partial:
            return partial[0], names
        return None, names

    def connect(self, conn, address=-1, *, device=None):
        """Connect by advertised name or MAC; retry scan/connect on failure.

        Parameters
        ----------
        conn : str
            Advertised name ``"wlkata_blt_ECF396"`` or MAC ``"AA:BB:..."``.
        address : int
            Default -1 (no ``@`` prefix); >=0 for RS485-style ``@address``.
        device : str, optional
            Label for log context (keyword-only).

        Returns
        -------
        None
        """
        try:
            from bleak import BleakClient
        except ImportError as exc:
            raise ImportError(
                'Bluetooth transport requires bleak. Install with: pip install "wlkatapython[ble]"'
            ) from exc
        self.close()
        self._runner = _AsyncRunner()
        conn = str(conn)
        bus_address = address
        last_error = None
        last_names = []
        for attempt in range(1, self.connect_retries + 1):
            try:
                target, names = self._runner.run(self._scan_once(conn))
                last_names = names
                if target is None:
                    raise TransportError(
                        f"BLE device not found: {conn!r}. "
                        f"Visible names: {names or '[]'}"
                    )
                if hasattr(target, "address"):
                    ble_mac = target.address
                    label = getattr(target, "name", None) or conn
                else:
                    ble_mac = str(target)
                    label = conn
                self._logger.info(
                    "BLE attempt %s/%s: connecting %s (%s)",
                    attempt,
                    self.connect_retries,
                    label,
                    ble_mac,
                )
                client = BleakClient(target)
                self._runner.run(client.connect())
                self._client = client
                if self.auto_discover:
                    prefer = self.service_uuid
                    service_uuid, rx_uuid, tx_uuid, write_resp = (
                        _pick_uart_characteristics(
                            client.services,
                            prefer_service_uuid=prefer,
                        )
                    )
                    self.service_uuid = service_uuid
                    self.rx_uuid = rx_uuid
                    self.tx_uuid = tx_uuid
                    self._write_with_response = write_resp
                    self._logger.info(
                        "Auto GATT: service=%s rx(write)=%s tx(notify)=%s "
                        "write_response=%s",
                        service_uuid,
                        rx_uuid,
                        tx_uuid,
                        write_resp,
                    )
                else:
                    self._write_with_response = False
                    self._logger.info(
                        "Manual GATT: rx=%s tx=%s", self.rx_uuid, self.tx_uuid
                    )
                stream = _BleakLineStream(
                    self._runner,
                    client,
                    self.rx_uuid,
                    write_with_response=self._write_with_response,
                )
                def _on_notify(_sender, data: bytearray):
                    stream.feed(bytes(data))
                self._runner.run(client.start_notify(self.tx_uuid, _on_notify))
                self.stream = stream
                self._bind_context(
                    f"ble://{label}({ble_mac})", bus_address, device=device
                )
                return
            except Exception as exc:
                last_error = exc
                # Tear down partial connection before retry
                try:
                    if self._client is not None:
                        self._runner.run(self._client.disconnect())
                except Exception:
                    pass
                self._client = None
                self.stream = None
                ensure_handler(self._logger, logging.WARNING)
                self._logger.warning(
                    "BLE attempt %s/%s failed: %s",
                    attempt,
                    self.connect_retries,
                    exc,
                )
                if attempt < self.connect_retries:
                    time.sleep(self.retry_delay)
        # All retries failed: stop the background loop to avoid thread leaks
        if self._runner is not None:
            try:
                self._runner.stop()
            except Exception:
                pass
            self._runner = None
        raise TransportError(
            f"BLE connect failed after {self.connect_retries} attempts "
            f"for {conn!r}. Last error: {last_error}. "
            f"Visible names: {last_names or '[]'}"
        )

    def close(self):
        """Disconnect BLE and stop the background event loop.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        if self.stream is not None:
            try:
                self.stream.close()
            except Exception:
                pass
        elif self._runner is not None:
            try:
                self._runner.stop()
            except Exception:
                pass
        self.stream = None
        self._client = None
        self._runner = None


# Alias for BLE-oriented imports
BLE = Bluetooth
