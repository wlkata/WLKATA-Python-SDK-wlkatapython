"""SDK exception hierarchy.
"""


class WlkataError(Exception):
    """Base error for wlkatapython.
    """


class WaitTimeoutError(WlkataError):
    """Timed out waiting for ok / Idle / a reply line.
    """


# Backward-compatible alias. Prefer ``WaitTimeoutError`` in new code so
# ``except TimeoutError`` is not confused with the builtin after
# ``from wlkatapython import TimeoutError``.
TimeoutError = WaitTimeoutError


class ProtocolError(WlkataError):
    """Device replied with a protocol/firmware fault (e.g. line ``error`` / error codes).

    Raised when the controller rejects a command or reports a protocol-level failure.
    Not retried during Idle polling.
    """


class TransportError(WlkataError):
    """Link-layer failure: not connected, connect failed, or stream I/O failed.

    Distinct from ``ProtocolError`` (device understood the link but rejected the
    command). Not retried during Idle polling.
    """


class ParameterError(WlkataError):
    """Invalid argument passed to an API.
    """


class StatusError(WlkataError):
    """Status query failed or robot entered a fatal state.
    """
