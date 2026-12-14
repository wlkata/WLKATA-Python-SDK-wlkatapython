"""Package smoke: imports, public API, device-family transport rules."""

import wlkatapython as sdk
from wlkatapython import (
    BLE,
    Bluetooth,
    E4,
    Harobot,
    MiroMax,
    Mirobot,
    MS4220,
    MT4,
    ParameterError,
    Rs485,
    Uart,
    Wifi,
    list_devices,
)


def test_version_and_exports():
    assert sdk.__version__ == "1.0.0"
    for name in (
        "Uart",
        "Rs485",
        "Wifi",
        "Bluetooth",
        "BLE",
        "Mirobot",
        "MiroMax",
        "MT4",
        "E4",
        "Harobot",
        "MS4220",
        "ParameterError",
        "TimeoutError",
        "list_devices",
    ):
        assert name in sdk.__all__
        assert hasattr(sdk, name)


def test_bluetooth_alias():
    assert BLE is Bluetooth


def test_list_devices_unknown_link():
    try:
        list_devices("usb-c")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "uart" in str(exc).lower() or "Unknown" in str(exc)


def test_serial_only_models_reject_wifi_and_ble():
    for cls in (Mirobot, MT4, E4, Harobot):
        try:
            cls(transport=Wifi())
            assert False, f"{cls.__name__} accepted Wifi"
        except ParameterError:
            pass
        try:
            cls(transport=Bluetooth())
            assert False, f"{cls.__name__} accepted Bluetooth"
        except ParameterError:
            pass


def test_wait_timeout_alias():
    from wlkatapython import WaitTimeoutError, TimeoutError as SdkTimeout

    assert SdkTimeout is WaitTimeoutError
    assert issubclass(WaitTimeoutError, Exception)


def test_mirobot_family_accepts_uart_rs485():
    assert isinstance(Mirobot(transport=Uart()).transport, Uart)
    assert isinstance(MT4(transport=Rs485()).transport, Rs485)
    assert isinstance(E4(transport=Uart()).transport, Uart)


def test_miromax_accepts_wifi_ble_construct():
    # Construct only — no connect / no hardware
    assert isinstance(MiroMax(transport=Wifi()).transport, Wifi)
    assert isinstance(MiroMax(transport=Bluetooth()).transport, Bluetooth)


def test_default_transports():
    assert isinstance(Mirobot().transport, Uart)
    assert isinstance(MS4220().transport, Rs485)
    assert isinstance(Harobot().transport, Uart)
