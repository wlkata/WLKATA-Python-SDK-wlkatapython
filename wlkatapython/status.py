"""Robot status line parsers for Mirobot / MiroMax / Harobot / MS4220 formats.

Supported status string examples
- Mirobot family ``o103``::
    ``State,Idle,1`` / ``State,Run,4`` / ``State,Hold,0``
- Mirobot classic ``?`` (legacy)::
    ``<Idle,Angle(ABCDXYZ):...,Cartesian coordinate(XYZ RxRyRz):...,Pump PWM:...,Valve PWM:...,Motion_MODE:...>``
- MiroMax (``|`` separated)::
    ``<Idle|Cartesian:...,|Angle:...>``
- Harobot (comma separated)::
    ``<Idle,Cartesian:...,Angle:...>``
- MS4220 stepper::
    ``<Idle,WPos:123.4,S0:0,S1:0,S2:0>``
"""

from __future__ import annotations

import re

_NUM = r"([-+]?\d+(?:\.\d+)?)"
_NUM_FIND = re.compile(r"[-+]?\d+(?:\.\d+)?")


def _as_float(value):
    """Parse a numeric token to float; leave non-numeric as-is."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return value

# Mirobot classic format
_MIROBOT_RE = re.compile(
    r"<(\w+),Angle\(ABCDXYZ\):"
    + ",".join([_NUM] * 7)
    + r",Cartesian coordinate\(XYZ RxRyRz\):"
    + ",".join([_NUM] * 6)
    + r",Pump PWM:"
    + _NUM
    + r",Valve PWM:"
    + _NUM
    + r",Motion_MODE:"
    + _NUM
    + r">"
)

# MiroMax: <State|Cartesian:...> ; State may be Idle / Run / Hold:0 / Hold:1
_HA_PIPE_RE = re.compile(
    r"^<([A-Za-z]+(?::\d+)?)\|Cartesian:([^|]+)\|Angle:([^|>]+)(?:\|.*)?>$"
)

# Harobot: <State,Cartesian:n,...,Angle:n,...>
_HA_COMMA_RE = re.compile(
    r"^<(\w+),Cartesian:"
    + ",".join([_NUM] * 7)
    + r",Angle:"
    + ",".join([_NUM] * 7)
    + r"(?:\|.*)?>$"
)

# MS4220: <State,WPos:n,S0:n,S1:n,S2:n>
_MS4220_RE = re.compile(
    r"^<(\w+),WPos:" + _NUM + r",S0:" + _NUM + r",S1:" + _NUM + r",S2:" + _NUM + r">$"
)


def empty_state(include_io=False):
    """Create a default status dict with placeholder -1 values.

    When include_io is True, add pump/valve/mode (Mirobot).
    """
    data = {
        "state": "-1",
        "angle_A": -1,
        "angle_B": -1,
        "angle_C": -1,
        "angle_D": -1,
        "angle_X": -1,
        "angle_Y": -1,
        "angle_Z": -1,
        "coordinate_X": -1,
        "coordinate_Y": -1,
        "coordinate_Z": -1,
        "coordinate_RX": -1,
        "coordinate_RY": -1,
        "coordinate_RZ": -1,
    }
    if include_io:
        data["pump"] = -1
        data["valve"] = -1
        data["mode"] = -1
    return data


# Mirobot family o103: State,Idle,1
_O103_RE = re.compile(
    r"^State,([A-Za-z]+(?::\d+)?),([-+]?\d+)\s*$",
    re.IGNORECASE,
)


def extract_state_name(line):
    """Extract state token from ``State,Idle,1`` or ``<Idle...>``.

    Returns None when the line is empty or invalid.
    """
    if not line:
        return None
    text = str(line).strip()
    match = _O103_RE.match(text)
    if match:
        return match.group(1)
    match = re.match(r"<([A-Za-z]+(?::\d+)?)", text)
    return match.group(1) if match else None


def parse_o103_status(line, include_io=False):
    """Parse Mirobot-family ``o103`` reply ``State,Idle,1``.

    The third field is stored as ``mode`` (legacy Motion_MODE slot).
    Angle / coordinate fields remain placeholders (-1).
    """
    match = _O103_RE.match(str(line).strip())
    if not match:
        return None
    data = empty_state(include_io=include_io)
    data["state"] = match.group(1)
    data["mode"] = float(int(match.group(2)))
    return data


def _fill_ha_fields(data, cart, angles):
    """Map Cartesian/Angle number lists into status dict.
    """
    # cart: X Y Z RX RY RZ [D]
    keys_c = (
        "coordinate_X",
        "coordinate_Y",
        "coordinate_Z",
        "coordinate_RX",
        "coordinate_RY",
        "coordinate_RZ",
    )
    for i, key in enumerate(keys_c):
        if i < len(cart):
            data[key] = _as_float(cart[i])
    # angles: X Y Z A B C [D] (same order as get_angle)
    keys_a = (
        "angle_X",
        "angle_Y",
        "angle_Z",
        "angle_A",
        "angle_B",
        "angle_C",
        "angle_D",
    )
    for i, key in enumerate(keys_a):
        if i < len(angles):
            data[key] = _as_float(angles[i])
    return data


def _parse_mirobot(line, include_io=False):
    match = _MIROBOT_RE.match(line)
    if not match:
        return None
    data = empty_state(include_io=True)
    data["state"] = match.group(1)
    data["angle_A"] = _as_float(match.group(2))
    data["angle_B"] = _as_float(match.group(3))
    data["angle_C"] = _as_float(match.group(4))
    data["angle_D"] = _as_float(match.group(5))
    data["angle_X"] = _as_float(match.group(6))
    data["angle_Y"] = _as_float(match.group(7))
    data["angle_Z"] = _as_float(match.group(8))
    data["coordinate_X"] = _as_float(match.group(9))
    data["coordinate_Y"] = _as_float(match.group(10))
    data["coordinate_Z"] = _as_float(match.group(11))
    data["coordinate_RX"] = _as_float(match.group(12))
    data["coordinate_RY"] = _as_float(match.group(13))
    data["coordinate_RZ"] = _as_float(match.group(14))
    data["pump"] = _as_float(match.group(15))
    data["valve"] = _as_float(match.group(16))
    data["mode"] = _as_float(match.group(17))
    if not include_io:
        data.pop("pump", None)
        data.pop("valve", None)
        data.pop("mode", None)
    return data


def _parse_ha_pipe(line, include_io=False):
    match = _HA_PIPE_RE.match(line)
    if not match:
        return None
    cart = _NUM_FIND.findall(match.group(2))
    angles = _NUM_FIND.findall(match.group(3))
    if len(cart) < 6 or len(angles) < 6:
        return None
    data = empty_state(include_io=include_io)
    data["state"] = match.group(1)
    return _fill_ha_fields(data, cart, angles)


def _parse_ha_comma(line, include_io=False):
    match = _HA_COMMA_RE.match(line)
    if not match:
        return None
    data = empty_state(include_io=include_io)
    data["state"] = match.group(1)
    cart = [match.group(i) for i in range(2, 9)]
    angles = [match.group(i) for i in range(9, 16)]
    return _fill_ha_fields(data, cart, angles)  # values coerced to float


def empty_ms4220_state():
    """Default MS4220 status dict."""
    return {"state": "-1", "WPos": 0, "S0": 0, "S1": 0, "S2": 0}


def parse_ms4220_status(line):
    """Parse MS4220 stepper status line."""
    match = _MS4220_RE.match(str(line).strip())
    if not match:
        return None
    return {
        "state": match.group(1),
        "WPos": _as_float(match.group(2)),
        "S0": int(float(match.group(3))),
        "S1": int(float(match.group(4))),
        "S2": int(float(match.group(5))),
    }


def parse_status(line, include_io=False):
    """Parse a status line; try o103, classic Mirobot, then HA formats.

    Returns None when no parser matches.
    """
    text = str(line).strip()
    for parser in (
        parse_o103_status,
        _parse_mirobot,
        _parse_ha_pipe,
        _parse_ha_comma,
    ):
        data = parser(text, include_io=include_io)
        if data is not None:
            return data
    return None
