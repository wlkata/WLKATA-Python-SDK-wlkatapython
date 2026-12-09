"""SDK exception hierarchy.
"""


class WlkataError(Exception):
    """Base error for wlkatapython.
    """


class TimeoutError(WlkataError):
    """Timed out waiting for ok / Idle / a reply line.
    """


class ProtocolError(WlkataError):
    """Device reported a protocol or firmware error code.
    """


class TransportError(WlkataError):
    """Transport not ready, connect failed, or I/O failed.
    """


class ParameterError(WlkataError):
    """Invalid argument passed to an API.
    """


class StatusError(WlkataError):
    """Status query failed or robot entered a fatal state.
    """
