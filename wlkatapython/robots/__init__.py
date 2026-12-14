"""Robot model APIs (Mirobot / MiroMax / MT4 / E4 / Harobot / MS4220).
"""

from wlkatapython.robots.harobot import Harobot
from wlkatapython.robots.mirobot import Mirobot
from wlkatapython.robots.miromax import MiroMax
from wlkatapython.robots.ms4220 import MS4220
from wlkatapython.robots.mt4 import E4, MT4

__all__ = [
    "Mirobot",
    "MiroMax",
    "MT4",
    "E4",
    "Harobot",
    "MS4220",
    "RobotGui",
    "launch_gui",
]


def __getattr__(name):
    """Lazy-load GUI so importing robots does not pull in tkinter.
    """
    if name in ("RobotGui", "launch_gui"):
        from wlkatapython.robots.gui import RobotGui, launch_gui

        return {"RobotGui": RobotGui, "launch_gui": launch_gui}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

# metadata: English-first last-touch refresh for GitHub UI
