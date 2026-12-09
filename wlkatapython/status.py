"""Robot status line parsers for Mirobot / MiroMax / Harobot / MS4220 formats.

Supported status string examples
- Mirobot::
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


def extract_state_name(line):
    """Extract leading state token from ``<Idle...>``.

    Returns None when the line is empty or invalid.
    """
    if not line:
        return None
    match = re.match(r"<([A-Za-z]+(?::\d+)?)", str(line).strip())
    return match.group(1) if match else None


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
            data[key] = cart[i]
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
            data[key] = angles[i]
    return data


def _parse_mirobot(line, include_io=False):
    match = _MIROBOT_RE.match(line)
    if not match:
        return None
    data = empty_state(include_io=True)
    data["state"] = match.group(1)
    data["angle_A"] = match.group(2)
    data["angle_B"] = match.group(3)
    data["angle_C"] = match.group(4)
    data["angle_D"] = match.group(5)
    data["angle_X"] = match.group(6)
    data["angle_Y"] = match.group(7)
    data["angle_Z"] = match.group(8)
    data["coordinate_X"] = match.group(9)
    data["coordinate_Y"] = match.group(10)
    data["coordinate_Z"] = match.group(11)
    data["coordinate_RX"] = match.group(12)
    data["coordinate_RY"] = match.group(13)
    data["coordinate_RZ"] = match.group(14)
    data["pump"] = match.group(15)
    data["valve"] = match.group(16)
    data["mode"] = match.group(17)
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
    return _fill_ha_fields(data, cart, angles)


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
        "WPos": match.group(2),
        "S0": int(float(match.group(3))),
        "S1": int(float(match.group(4))),
        "S2": int(float(match.group(5))),
    }


def parse_status(line, include_io=False):
    """Parse a status line; try Mirobot then HA pipe/comma formats.

    Returns None when no parser matches.
    """
    text = str(line).strip()
    for parser in (_parse_mirobot, _parse_ha_pipe, _parse_ha_comma):
        data = parser(text, include_io=include_io)
        if data is not None:
            return data
    return None
