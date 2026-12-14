"""SDK logging helpers for transports and GUI.
"""

import logging

# ---------------------------------------------------------------------------
# Logging configuration for transport / GUI console output
# ---------------------------------------------------------------------------
_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
_LOG_DATEFMT = "%Y-%m-%d %H:%M:%S"
_UART_LOGGER_NAME = "wlkatapython.uart"
_RS485_LOGGER_NAME = "wlkatapython.rs485"
_WIFI_LOGGER_NAME = "wlkatapython.wifi"
_BLUETOOTH_LOGGER_NAME = "wlkatapython.bluetooth"


class _DeviceLoggerAdapter(logging.LoggerAdapter):
    """Attach device context [ClassName COMx addr=N] to every log message.
    """

    def process(self, msg, kwargs):
        device = self.extra.get("device", "Unknown")
        port = self.extra.get("port", "-")
        address = self.extra.get("address", "-")
        return f"[{device} {port} addr={address}] {msg}", kwargs


def get_logger(name):
    """Return a named logger (used by GUI modules).
    """
    return logging.getLogger(name)


def _resolve_logger(logger):
    """Get the underlying logger from a LoggerAdapter.
    """
    if isinstance(logger, logging.LoggerAdapter):
        return logger.logger
    return logger


def ensure_handler(logger, level=logging.DEBUG):
    """Add a default StreamHandler when the user has not configured logging.
    """
    base_logger = _resolve_logger(logger)
    root = logging.getLogger()
    if not base_logger.handlers and not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_LOG_DATEFMT))
        base_logger.addHandler(handler)
        base_logger.setLevel(level)
        base_logger.propagate = False
