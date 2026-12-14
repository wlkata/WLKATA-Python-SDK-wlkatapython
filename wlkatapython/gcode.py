"""G-code / M-code tables by robot model.

Shared codes go in COMMON; per-model overrides merge on top via get_gcode(model).
"""


def _merge(base, override):
    """Shallow-merge gcode dicts (override wins)."""
    data = dict(base)
    data.update(override)
    return data


# ---------------------------------------------------------------------------
# Common codes shared by most models
# ---------------------------------------------------------------------------
COMMON = {
    # Flow control / status
    "Continue": "~",  # continue
    "Pause": "!",  # pause
    "query": "?",  # query status
    "Stop": "%",  # stop
    "CStop": "#",  # e-stop / cancel stop
    # Interpolation & coordinates
    "Fast": "G00",  # rapid
    "Linear": "G01",  # linear
    "clockwise arc": "G02",  # CW arc
    "counterclockwise arc": "G03",  # CCW arc
    "delay": "G04",  # dwell
    "DoorTrack": "G05",  # door-track
    "continue": "G06",  # continue motion
    "PTP": "G07",  # point-to-point
    "ThreePoint": "G08",  # 3-point arc
    "FourPoint": "G09",  # 4-point arc
    "abs": "G90",  # absolute
    "rel": "G91",  # relative
    "Speed": "F",  # feed rate
    "CoordMode": "M20",  # Cartesian mode (empty on some models)
    "AngleMode": "M21",  # joint mode (empty on some models)
    "AngleMotion": "G00",  # joint motion code
    "ForceUnlock": "M50",  # force unlock
    "MotEn": "M51",  # motor enable
    "MotDis": "M52",  # motor disable
    "WaitIn": "M66",  # wait input
    "SetAnalog": "M67",  # analog out (grip/pump)
    "EndEffector": "M3",  # EE PWM (Mirobot: M3 Sxxx)
    "zero": "",  # per-model zero pose
    # System / device
    "HomePrefix": "$h",  # home prefix + mode digit
    "HomeFallback": "$h8",  # fallback when mode invalid
    "Cancel": "o117",  # cancel motion
    "Restart": "o100",  # restart controller
    "Version": "$V",  # firmware version
    "RunFile": "o111",  # run offline file once
    "RunFileLoop": "o112",  # loop offline file
    # Multi-function controller GPIO
    "GpioMode": "o130",  # GPIO mode R/W
    "GpioOutput": "o131",  # GPIO digital/analog I/O
    "GpioEnable": "o132",  # GPIO enable
    "GpioThreshold": "o133",  # GPIO trigger threshold
    "GpioFile": "o134",  # GPIO trigger file
}

# Mirobot: Cartesian M20 + G00/G01/G05; joint M21 + G00
# query "?" = full pose for get_status / get_angle / ...
# query_state "o103" = motion state only for get_state / wait_until_idle
mirobot_gcode = _merge(
    COMMON,
    {
        "zero": "M21 G90 G00 X0 Y0 Z0 A0 B0 C0",
        "query_state": "o103",
    },
)

# MT4/E4: based on Mirobot; unsupported home mode uses $h / MT4
mt4_gcode = _merge(
    mirobot_gcode,
    {
        "zero": "M21 G90 G00 X0 Y0 Z0 A0 ",
        "HomeModes": (0, 1, 2, 3, 4, 7, 8, 9, 10),  # supported o105 modes
        "HomeFallback": "$h",  # other modes use $h
    },
)
e4_gcode = dict(mt4_gcode)

# MiroMax/Harobot: Cartesian G07/G01 (no M20); joint G09 / MiroMax
# Fast stays G00 for write_expand; Cartesian rapid uses PTP
_ha_family = {
    "CoordMode": "",
    "AngleMode": "",
    "AngleMotion": "G09",
    "EndEffector": "M67",  # EE via M67 Ex Qx
    "zero": "G9 G90 X0 Y0 Z0 A0 B0 C0",
}

miromax_gcode = _merge(
    COMMON,
    {
        **_ha_family,
        "Home8": "$h",  # MiroMax mode=8 uses $h
    },
)
harobot_gcode = _merge(COMMON, _ha_family)

# MS4220 stepper (RS485 only): home is bare $h
ms4220_gcode = _merge(
    COMMON,
    {
        "HomeFallback": "$h",
        "HomePrefix": "$h",
        "continue": "G6",  # continuous jog
    },
)

GCODE = {
    "mirobot": mirobot_gcode,
    "miromax": miromax_gcode,
    "harobot": harobot_gcode,
    "mt4": mt4_gcode,
    "e4": e4_gcode,
    "ms4220": ms4220_gcode,
}

# Backward-compatible alias
wlkata_gcode = COMMON


def get_gcode(model: str) -> dict:
    """Return a **copy** of the gcode dict for a robot model name.

    Callers may mutate the returned mapping without affecting other robots.
    """
    key = model.lower()
    if key not in GCODE:
        raise KeyError(f"Unknown robot model gcode: {model!r}; choose from {sorted(GCODE)}")
    return dict(GCODE[key])
