"""WLKATA multi-model GUI (Serial / WiFi / Bluetooth).

Supports Mirobot / MiroMax / Harobot / MT4 / E4.

Run

    python -m wlkatapython.robots.gui
"""

from __future__ import annotations

import logging
import os
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from serial.tools import list_ports

from wlkatapython.log import ensure_handler, get_logger
from wlkatapython.robots.harobot import Harobot
from wlkatapython.robots.mirobot import Mirobot
from wlkatapython.robots.miromax import MiroMax
from wlkatapython.robots.mt4 import E4, MT4
from wlkatapython.transport.bluetooth import Bluetooth
from wlkatapython.transport.rs485 import Rs485
from wlkatapython.transport.uart import Uart
from wlkatapython.transport.wifi import Wifi

# Link / transport modes shown in GUI
LINK_SERIAL = "Serial"
LINK_WIFI = "WiFi"
LINK_BLE = "Bluetooth"
LINK_MODES = (LINK_SERIAL, LINK_WIFI, LINK_BLE)

logger = get_logger("wlkatapython.gui")
ensure_handler(logger, logging.WARNING)

# Model config: axes/joints + end-effector style
# axes: (label, status field, write_coordinate arg or "D")
# joints: (label, status field, write_angle arg jointN)
_JOINTS_6 = [
    ("J1", "angle_X", "joint1"),
    ("J2", "angle_Y", "joint2"),
    ("J3", "angle_Z", "joint3"),
    ("J4", "angle_A", "joint4"),
    ("J5", "angle_B", "joint5"),
    ("J6", "angle_C", "joint6"),
]
_JOINTS_4 = _JOINTS_6[:4]
_JOINTS_7 = _JOINTS_6 + [("J7", "angle_D", "joint7")]
_AXES_XYZABC_D = [
    ("X", "coordinate_X", "x"),
    ("Y", "coordinate_Y", "y"),
    ("Z", "coordinate_Z", "z"),
    ("A", "coordinate_RX", "a"),
    ("B", "coordinate_RY", "b"),
    ("C", "coordinate_RZ", "c"),
    ("D", "angle_D", "D"),
]
_AXES_XYZA_D = [
    ("X", "coordinate_X", "x"),
    ("Y", "coordinate_Y", "y"),
    ("Z", "coordinate_Z", "z"),
    ("A", "coordinate_RX", "a"),
    ("D", "angle_D", "D"),
]

# Mirobot family: UART / RS485 only (no WiFi / BLE for users)
_LINKS_SERIAL_ONLY = (LINK_SERIAL,)
_LINKS_ALL = LINK_MODES

MODEL_CONFIG = {
    "Mirobot": {
        "cls": Mirobot,
        "baud": "115200",
        "ee": "simple",
        "axes": _AXES_XYZABC_D,
        "joints": _JOINTS_6,
        "links": _LINKS_SERIAL_ONLY,
    },
    "MiroMax": {
        "cls": MiroMax,
        "baud": "115200",
        "ee": "pin",
        "axes": _AXES_XYZABC_D,
        "joints": _JOINTS_7,
        "links": _LINKS_ALL,
    },
    "Harobot": {
        "cls": Harobot,
        "baud": "115200",
        "ee": "simple",
        "axes": _AXES_XYZABC_D,
        "joints": _JOINTS_7,
        "links": _LINKS_SERIAL_ONLY,
    },
    "MT4": {
        "cls": MT4,
        "baud": "115200",
        "ee": "simple",
        "axes": _AXES_XYZA_D,
        "joints": _JOINTS_4,
        "links": _LINKS_SERIAL_ONLY,
    },
    "E4": {
        "cls": E4,
        "baud": "115200",
        "ee": "simple",
        "axes": _AXES_XYZA_D,
        "joints": _JOINTS_4,
        "links": _LINKS_SERIAL_ONLY,
    },
}


# ---------------------------------------------------------------------------
# UI language packs — English uses short labels for layout
# ---------------------------------------------------------------------------
I18N = {
    "en": {
        "model": "Model",
        "link": "Link",
        "port": "Port",
        "host": "Host",
        "device": "Device",
        "addr": "Addr",
        "baud": "Baud",
        "tcp_port": "TCP",
        "connect": "Connect",
        "disconnect": "Close",
        "status": "Status",
        "refresh": "Refresh",
        "lang": "zh",
        "tab_cart": " Cartesian ",
        "tab_joint": " Joint ",
        "ctrl": "Control",
        "act": "Action",
        "rec": "Record",
        "home": "Home",
        "zero": "Zero",
        "restart": "Restart",
        "rec_xyz": "XYZ F1",
        "rec_ee": "EE F2",
        "rec_d": "D-axis F3",
        "grip": "Grip",
        "pump": "Pump",
        "ch": "Pin",
        "grip_open": "Open",
        "grip_close": "Close",
        "grip_off": "Release",
        "pump_in": "Suck",
        "pump_out": "Blow",
        "pump_off": "Stop",
        "gcode": "G-code",
        "send": "Send",
        "step": "Step",
        "record_box": "Record (double-click to send)",
        "log_box": "Log",
        "file": "File",
        "open": "Open",
        "browse": "Browse",
        "clear": "Clear",
        "save": "Save",
        "st_idle": "Idle",
        "st_run": "Run",
        "st_home": "Home",
        "st_alarm": "Alarm",
        "st_hold": "Hold",
        "st_offline": "Offline",
        "st_disc": "Unconn",
        "st_busy": "Busy",
        "st_err": "Error",
        "st_jog": "Jog",
        "st_homing": "Homing",
        "st_moving": "Moving",
        "st_restart": "Restart",
        "msg_pick_port": "Select port",
        "msg_pick_host": "Enter WiFi host",
        "msg_pick_ble": "Enter BLE name or MAC",
        "msg_connecting": "Connecting…",
        "msg_connected": "Connected {model} @ {port}",
        "msg_connect_fail": "Connect fail: {err}",
        "msg_disconnected": "Disconnected",
        "msg_need_connect": "Connect first",
        "msg_status": "Status: {st}",
        "msg_status_fail": "Status fail: {err}",
        "msg_busy": "Busy, retry later",
        "msg_home_done": "Home done",
        "msg_zero_done": "Zero done",
        "msg_restart_done": "Restart done",
        "msg_error": "Error: {err}",
        "msg_jog": "Jog {axis} -> {val}",
        "msg_joint": "Joint {axis} -> {val}",
        "msg_rec_xyz": "Rec XYZ: {cmd}",
        "msg_rec_xyz_fail": "Rec XYZ fail: {err}",
        "msg_rec_ee": "Rec EE: {cmd}",
        "msg_rec_ee_fail": "Rec EE fail: {err}",
        "msg_no_d": "No D axis",
        "msg_rec_d": "Rec D: {cmd}",
        "msg_need_path": "Enter save path",
        "msg_saved": "Saved: {path}",
        "msg_save_fail": "Save fail: {err}",
        "msg_opened": "Opened: {path} ({n} lines)",
        "msg_open_fail": "Open fail: {err}",
        "msg_cleared": "Cleared",
        "msg_send": "Send: {msg}",
        "msg_send_fail": "{label} fail: {err}",
        "msg_grip": "Grip -> {n}",
        "msg_pump": "Pump -> {n}",
        "dlg_save": "Save G-code",
        "dlg_open": "Open G-code",
        "done": "Done",
    },
    "zh": {
        "model": "机型",
        "link": "接口",
        "port": "串口",
        "host": "主机",
        "device": "设备",
        "addr": "地址",
        "baud": "波特率",
        "tcp_port": "端口",
        "connect": "连接",
        "disconnect": "断开",
        "status": "状态",
        "refresh": "刷新",
        "lang": "EN",
        "tab_cart": " 坐标点动 ",
        "tab_joint": " 轴角点动 ",
        "ctrl": "控制",
        "act": "动作",
        "rec": "记录",
        "home": "回零",
        "zero": "零位",
        "restart": "重启",
        "rec_xyz": "坐标 F1",
        "rec_ee": "末端状态 F2",
        "rec_d": "扩展轴 F3",
        "grip": "夹爪",
        "pump": "气泵",
        "ch": "通道",
        "grip_open": "张开",
        "grip_close": "闭合",
        "grip_off": "松开",
        "pump_in": "吸气",
        "pump_out": "吹气",
        "pump_off": "停止",
        "gcode": "G码",
        "send": "发送",
        "step": "步长",
        "record_box": "点位 / 指令记录（双击发送）",
        "log_box": "日志",
        "file": "文件",
        "open": "打开",
        "browse": "浏览",
        "clear": "清空",
        "save": "保存",
        "st_idle": "空闲",
        "st_run": "运动中",
        "st_home": "回零中",
        "st_alarm": "报警",
        "st_hold": "暂停",
        "st_offline": "离线",
        "st_disc": "未连接",
        "st_busy": "执行中",
        "st_err": "错误",
        "st_jog": "点动中",
        "st_homing": "回零中",
        "st_moving": "运动中",
        "st_restart": "重启中",
        "msg_pick_port": "请选择串口",
        "msg_pick_host": "请填写 WiFi 主机",
        "msg_pick_ble": "请填写蓝牙广播名或 MAC",
        "msg_connecting": "正在连接…",
        "msg_connected": "已连接 {model} @ {port}",
        "msg_connect_fail": "连接失败: {err}",
        "msg_disconnected": "已断开",
        "msg_need_connect": "请先连接",
        "msg_status": "状态: {st}",
        "msg_status_fail": "读状态失败: {err}",
        "msg_busy": "设备忙，稍后刷新",
        "msg_home_done": "回零完成",
        "msg_zero_done": "回零位完成",
        "msg_restart_done": "重启完成",
        "msg_error": "错误: {err}",
        "msg_jog": "点动 {axis} -> {val}",
        "msg_joint": "轴角 {axis} -> {val}",
        "msg_rec_xyz": "已记录坐标: {cmd}",
        "msg_rec_xyz_fail": "坐标记录失败: {err}",
        "msg_rec_ee": "已记录末端状态: {cmd}",
        "msg_rec_ee_fail": "末端状态记录失败: {err}",
        "msg_no_d": "当前机型无扩展轴 D",
        "msg_rec_d": "已记录扩展轴: {cmd}",
        "msg_need_path": "请填写保存路径",
        "msg_saved": "已保存: {path}",
        "msg_save_fail": "保存失败: {err}",
        "msg_opened": "已打开: {path}（{n} 行）",
        "msg_open_fail": "打开失败: {err}",
        "msg_cleared": "已清空记录",
        "msg_send": "发送: {msg}",
        "msg_send_fail": "{label}失败: {err}",
        "msg_grip": "夹爪 -> {n}",
        "msg_pump": "气泵 -> {n}",
        "dlg_save": "保存 G-code",
        "dlg_open": "打开 G-code",
        "done": "完成",
    },
}

# Robot state name -> I18N key
STATE_KEYS = {
    "Idle": "st_idle",
    "Run": "st_run",
    "Home": "st_home",
    "Alarm": "st_alarm",
    "Hold": "st_hold",
    "Offline": "st_offline",
}


class RobotGui:
    """Multi-model simple control panel"""

    def __init__(self, model_name: str = "Mirobot"):
        """Create GUI state; default model must exist in MODEL_CONFIG.


        Parameters
        -----------------
        model_name : str
            Initial robot model key
        """
        self.model_name = model_name if model_name in MODEL_CONFIG else "Mirobot"
        self.robot = None
        self.lang = "en"
        self.link_mode = LINK_SERIAL
        self._connected = False
        self._connecting = False
        self._ui = {}
        self._state_key = "st_disc"
        self._busy = False  # long jobs lock UI
        self._cmd_lock = threading.Lock()  # serial mutex; jog does not lock UI
        self.axis_entries = []
        self.axis_add_btns = []
        self.axis_cut_btns = []
        self.joint_entries = []
        self.joint_add_btns = []
        self.joint_cut_btns = []
        self.action_widgets = []  # action / G-code / record
        self.ee_widgets = []  # end-effector buttons
        self._jog_mode = "coord"  # coord | joint jog tab

    # ------------------------------------------------------------------ i18n
    def _t(self, key: str, **kwargs) -> str:
        """Look up UI string for current language"""
        pack = I18N.get(self.lang, I18N["en"])
        text = pack.get(key, I18N["en"].get(key, key))
        if kwargs:
            try:
                return text.format(**kwargs)
            except (KeyError, ValueError):
                return text
        return text

    def _toggle_lang(self):
        """Switch en/zh and refresh widget labels"""
        self.lang = "zh" if self.lang == "en" else "en"
        self._apply_lang()

    def _apply_lang(self):
        """Re-apply I18N to all registered widgets"""
        ui = self._ui
        for key, widget in list(ui.items()):
            if key.startswith("_"):
                continue
            try:
                if isinstance(widget, (ttk.Label, ttk.Button)):
                    if key in I18N["en"]:
                        widget.configure(text=self._t(key))
                elif isinstance(widget, ttk.LabelFrame):
                    if key in I18N["en"]:
                        widget.configure(text=self._t(key))
            except tk.TclError:
                pass

        if "connect" in ui:
            ui["connect"].configure(
                text=self._t("disconnect" if self._connected else "connect")
            )
        if "lang" in ui:
            ui["lang"].configure(text=self._t("lang"))
        self._apply_link_ui()

        if hasattr(self, "jog_nb"):
            try:
                self.jog_nb.tab(0, text=self._t("tab_cart"))
                self.jog_nb.tab(1, text=self._t("tab_joint"))
            except tk.TclError:
                pass

        for step_key in ("step_axis", "step_joint"):
            w = ui.get(step_key)
            if w is not None:
                try:
                    w.configure(text=self._t("step"))
                except tk.TclError:
                    pass

        self._rebuild_ee()
        if self._connected and not self._busy:
            self._set_controls_enabled(True)
        elif not self._connected:
            self._set_controls_enabled(False)

        self._set_state(self._state_key)

    # ------------------------------------------------------------------ UI
    def run(self):
        """Build widgets and enter Tk main loop"""
        self.root = tk.Tk()
        self.root.title(f"WLKATA GUI — {self.model_name}")
        self.root.resizable(False, False)
        self.root.bind("<F1>", lambda e: self._copy_coordinate())
        self.root.bind("<F2>", lambda e: self._copy_terminal())
        self.root.bind("<F3>", lambda e: self._copy_axis7())

        self._build_connect_bar()
        self._build_main_area()
        self._build_bottom_area()

        self._set_controls_enabled(False)
        self._refresh_ports()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _build_connect_bar(self):
        """Top bar: connect params | status | language (separated from ops).
        """
        bar = ttk.Frame(self.root, padding=(8, 6, 8, 4))
        bar.pack(fill="x")

        left = ttk.Frame(bar)
        left.pack(side="left")

        lbl_model = ttk.Label(left, text=self._t("model"))
        lbl_model.pack(side="left")
        self._ui["model"] = lbl_model
        self.model_combo = ttk.Combobox(
            left, width=9, values=list(MODEL_CONFIG.keys()), state="readonly"
        )
        self.model_combo.set(self.model_name)
        self.model_combo.pack(side="left", padx=(4, 8))
        self.model_combo.bind("<<ComboboxSelected>>", self._on_model_change)

        lbl_link = ttk.Label(left, text=self._t("link"))
        lbl_link.pack(side="left")
        self._ui["link"] = lbl_link
        self.link_combo = ttk.Combobox(
            left, width=9, values=list(self._allowed_links()), state="readonly"
        )
        self.link_combo.set(self.link_mode)
        self.link_combo.pack(side="left", padx=(4, 8))
        self.link_combo.bind("<<ComboboxSelected>>", self._on_link_change)
        self._sync_link_combo()

        lbl_port = ttk.Label(left, text=self._t("port"))
        lbl_port.pack(side="left")
        self._ui["port"] = lbl_port
        self.port_combo = ttk.Combobox(left, width=14)
        self.port_combo.pack(side="left", padx=(4, 8))
        self.port_combo.bind("<Button-1>", self._refresh_ports)

        lbl_addr = ttk.Label(left, text=self._t("addr"))
        lbl_addr.pack(side="left")
        self._ui["addr"] = lbl_addr
        self.addr_entry = ttk.Entry(left, width=4)
        self.addr_entry.insert(0, "-1")
        self.addr_entry.pack(side="left", padx=(4, 8))

        lbl_baud = ttk.Label(left, text=self._t("baud"))
        lbl_baud.pack(side="left")
        self._ui["baud"] = lbl_baud
        self.baud_combo = ttk.Combobox(
            left, width=7, values=["9600", "38400", "115200"]
        )
        self.baud_combo.set(MODEL_CONFIG[self.model_name]["baud"])
        self.baud_combo.pack(side="left", padx=(4, 8))

        self.connect_btn = ttk.Button(
            left, text=self._t("connect"), width=8, command=self._toggle_connect
        )
        self.connect_btn.pack(side="left")
        self._ui["connect"] = self.connect_btn
        self._apply_link_ui()

        # Language button on the far right
        lang_btn = ttk.Button(
            bar, text=self._t("lang"), width=5, command=self._toggle_lang
        )
        lang_btn.pack(side="right", padx=(10, 0))
        self._ui["lang"] = lang_btn

        right = ttk.Frame(bar)
        right.pack(side="right")

        lbl_status = ttk.Label(right, text=self._t("status"))
        lbl_status.pack(side="left")
        self._ui["status"] = lbl_status
        self.state_var = tk.StringVar(value=self._t("st_disc"))
        self.state_label = ttk.Label(right, textvariable=self.state_var, width=8)
        self.state_label.pack(side="left", padx=(4, 8))
        self.refresh_btn = ttk.Button(
            right, text=self._t("refresh"), width=8, command=self._refresh_status
        )
        self.refresh_btn.pack(side="left")
        self._ui["refresh"] = self.refresh_btn

    def _build_main_area(self):
        """Left: jog (Notebook tabs); right: merged control panel.
        """
        main = ttk.Frame(self.root, padding=(8, 2, 8, 2))
        main.pack(fill="x")

        left = ttk.Frame(main)
        left.pack(side="left", fill="y", padx=(0, 8))

        self.jog_nb = ttk.Notebook(left)
        self.jog_nb.pack(fill="both")
        self.axis_frame = ttk.Frame(self.jog_nb, padding=6)
        self.joint_frame = ttk.Frame(self.jog_nb, padding=6)
        self.jog_nb.add(self.axis_frame, text=self._t("tab_cart"))
        self.jog_nb.add(self.joint_frame, text=self._t("tab_joint"))
        self.jog_nb.bind("<<NotebookTabChanged>>", self._on_jog_tab_changed)

        self._rebuild_axes()
        self._rebuild_joints()
        self._jog_mode = "coord"

        right = ttk.LabelFrame(main, text=self._t("ctrl"), padding=6)
        right.pack(side="left", fill="both", expand=True)
        self._ui["ctrl"] = right
        self._build_control_panel(right)

    def _show_jog_panel(self, mode: str):
        """Keep jog tab after model change"""
        self._jog_mode = mode
        self.jog_nb.select(1 if mode == "joint" else 0)

    def _on_jog_tab_changed(self, _event=None):
        """Notebook tab switch: update jog mode and refresh status"""
        try:
            tab = self.jog_nb.index(self.jog_nb.select())
        except tk.TclError:
            return
        mode = "joint" if tab == 1 else "coord"
        if mode == self._jog_mode:
            return
        self._jog_mode = mode
        # Async refresh on tab change; never block Tk on serial I/O
        if self.robot is not None and not self._busy:
            self._refresh_status(silent=True)

    def _on_jog_mode_change(self):
        """Compatibility stub; real switch via Notebook"""
        pass

    def _rebuild_axes(self):
        """Rebuild Cartesian jog grid for current model"""
        for w in self.axis_frame.winfo_children():
            w.destroy()
        self.axis_entries.clear()
        self.axis_add_btns.clear()
        self.axis_cut_btns.clear()

        cfg = MODEL_CONFIG[self.model_name]
        for i, (label, _field, _key) in enumerate(cfg["axes"]):
            ttk.Label(self.axis_frame, text=label, width=3, anchor="e").grid(
                row=i, column=0, sticky="e", pady=1
            )
            entry = ttk.Entry(self.axis_frame, width=10, justify="right")
            entry.insert(0, "0")
            entry.grid(row=i, column=1, padx=3, pady=1)
            add_btn = ttk.Button(
                self.axis_frame, text="+", width=3,
                command=lambda idx=i: self._jog_coord(idx, +1),
            )
            add_btn.grid(row=i, column=2, padx=1)
            cut_btn = ttk.Button(
                self.axis_frame, text="-", width=3,
                command=lambda idx=i: self._jog_coord(idx, -1),
            )
            cut_btn.grid(row=i, column=3, padx=1)
            self.axis_entries.append(entry)
            self.axis_add_btns.append(add_btn)
            self.axis_cut_btns.append(cut_btn)

        row = len(cfg["axes"])
        ttk.Separator(self.axis_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=4, sticky="ew", pady=4
        )
        step_lbl = ttk.Label(
            self.axis_frame, text=self._t("step"), width=4, anchor="e"
        )
        step_lbl.grid(row=row + 1, column=0, sticky="e")
        self._ui["step_axis"] = step_lbl
        self.step_entry = ttk.Entry(self.axis_frame, width=10, justify="right")
        self.step_entry.insert(0, "5")
        self.step_entry.grid(row=row + 1, column=1, padx=3, pady=1)
        ttk.Button(
            self.axis_frame, text="+", width=3,
            command=lambda: self._nudge_step(self.step_entry, +1),
        ).grid(row=row + 1, column=2, padx=1)
        ttk.Button(
            self.axis_frame, text="-", width=3,
            command=lambda: self._nudge_step(self.step_entry, -1),
        ).grid(row=row + 1, column=3, padx=1)

    def _rebuild_joints(self):
        """Rebuild joint-angle jog grid for current model"""
        for w in self.joint_frame.winfo_children():
            w.destroy()
        self.joint_entries.clear()
        self.joint_add_btns.clear()
        self.joint_cut_btns.clear()

        cfg = MODEL_CONFIG[self.model_name]
        for i, (label, _field, _key) in enumerate(cfg["joints"]):
            ttk.Label(self.joint_frame, text=label, width=3, anchor="e").grid(
                row=i, column=0, sticky="e", pady=1
            )
            entry = ttk.Entry(self.joint_frame, width=10, justify="right")
            entry.insert(0, "0")
            entry.grid(row=i, column=1, padx=3, pady=1)
            add_btn = ttk.Button(
                self.joint_frame, text="+", width=3,
                command=lambda idx=i: self._jog_joint(idx, +1),
            )
            add_btn.grid(row=i, column=2, padx=1)
            cut_btn = ttk.Button(
                self.joint_frame, text="-", width=3,
                command=lambda idx=i: self._jog_joint(idx, -1),
            )
            cut_btn.grid(row=i, column=3, padx=1)
            self.joint_entries.append(entry)
            self.joint_add_btns.append(add_btn)
            self.joint_cut_btns.append(cut_btn)

        row = len(cfg["joints"])
        ttk.Separator(self.joint_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=4, sticky="ew", pady=4
        )
        step_lbl = ttk.Label(
            self.joint_frame, text=self._t("step"), width=4, anchor="e"
        )
        step_lbl.grid(row=row + 1, column=0, sticky="e")
        self._ui["step_joint"] = step_lbl
        self.joint_step_entry = ttk.Entry(self.joint_frame, width=10, justify="right")
        self.joint_step_entry.insert(0, "5")
        self.joint_step_entry.grid(row=row + 1, column=1, padx=3, pady=1)
        ttk.Button(
            self.joint_frame, text="+", width=3,
            command=lambda: self._nudge_step(self.joint_step_entry, +1),
        ).grid(row=row + 1, column=2, padx=1)
        ttk.Button(
            self.joint_frame, text="-", width=3,
            command=lambda: self._nudge_step(self.joint_step_entry, -1),
        ).grid(row=row + 1, column=3, padx=1)

    def _build_control_panel(self, parent):
        """Action / record / EE / G-code in one aligned grid.
        """
        grid = ttk.Frame(parent)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(1, weight=1)

        lbl_act = ttk.Label(grid, text=self._t("act"), width=7, anchor="e")
        lbl_act.grid(row=0, column=0, sticky="e", padx=(0, 6), pady=3)
        self._ui["act"] = lbl_act
        act_row = ttk.Frame(grid)
        act_row.grid(row=0, column=1, sticky="w", pady=3)
        for key, cmd in (
            ("home", self._homing),
            ("zero", self._zero),
            ("restart", self._restart),
        ):
            btn = ttk.Button(act_row, text=self._t(key), width=9, command=cmd)
            btn.pack(side="left", padx=(0, 4))
            self.action_widgets.append(btn)
            self._ui[key] = btn

        lbl_rec = ttk.Label(grid, text=self._t("rec"), width=7, anchor="e")
        lbl_rec.grid(row=1, column=0, sticky="e", padx=(0, 6), pady=3)
        self._ui["rec"] = lbl_rec
        rec_row = ttk.Frame(grid)
        rec_row.grid(row=1, column=1, sticky="w", pady=3)
        for key, cmd in (
            ("rec_xyz", self._copy_coordinate),
            ("rec_ee", self._copy_terminal),
            ("rec_d", self._copy_axis7),
        ):
            btn = ttk.Button(rec_row, text=self._t(key), width=11, command=cmd)
            btn.pack(side="left", padx=(0, 4))
            self.action_widgets.append(btn)
            self._ui[key] = btn

        ttk.Separator(grid, orient="horizontal").grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=6
        )

        self._ee_host = grid
        self._ee_start_row = 3
        self._rebuild_ee()

        self._gcode_row = 5
        lbl_gcode = ttk.Label(grid, text=self._t("gcode"), width=7, anchor="e")
        lbl_gcode.grid(row=self._gcode_row, column=0, sticky="e", padx=(0, 6), pady=3)
        self._ui["gcode"] = lbl_gcode
        g_row = ttk.Frame(grid)
        g_row.grid(row=self._gcode_row, column=1, sticky="ew", pady=3)
        self.gcode_entry = ttk.Entry(g_row)
        self.gcode_entry.insert(0, "o100")
        self.gcode_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.gcode_entry.bind("<Return>", lambda e: self._send_gcode())
        send_btn = ttk.Button(
            g_row, text=self._t("send"), width=6, command=self._send_gcode
        )
        send_btn.pack(side="left")
        self._ui["send"] = send_btn
        self.action_widgets.extend([self.gcode_entry, send_btn])

    def _rebuild_ee(self):
        """Rebuild gripper/pump rows (pin vs simple EE)"""
        # Clear old EE widgets
        for w in getattr(self, "_ee_widgets_extra", []):
            try:
                w.destroy()
            except tk.TclError:
                pass
        self._ee_widgets_extra = []
        self.ee_widgets.clear()
        for k in (
            "grip", "pump", "ch",
            "grip_open", "grip_close", "grip_off",
            "pump_in", "pump_out", "pump_off",
        ):
            self._ui.pop(k, None)

        host = getattr(self, "_ee_host", None)
        if host is None:
            return
        r0 = getattr(self, "_ee_start_row", 3)

        cfg = MODEL_CONFIG[self.model_name]

        lbl0 = ttk.Label(host, text=self._t("grip"), width=7, anchor="e")
        lbl0.grid(row=r0, column=0, sticky="e", padx=(0, 6), pady=3)
        self._ui["grip"] = lbl0
        row0 = ttk.Frame(host)
        row0.grid(row=r0, column=1, sticky="w", pady=3)
        self._ee_widgets_extra.extend([lbl0, row0])

        if cfg["ee"] == "pin":
            pin_lbl = ttk.Label(row0, text=self._t("ch"))
            pin_lbl.pack(side="left")
            self._ui["ch"] = pin_lbl
            self.pin_combo = ttk.Combobox(
                row0, width=3, values=["0", "1"], state="readonly"
            )
            self.pin_combo.set("0")
            self.pin_combo.pack(side="left", padx=(2, 8))
            self.ee_widgets.append(self.pin_combo)
            self._ee_widgets_extra.append(pin_lbl)
        else:
            self.pin_combo = None

        for key, val in (("grip_open", 1), ("grip_close", 2), ("grip_off", 0)):
            btn = ttk.Button(
                row0, text=self._t(key), width=8,
                command=lambda v=val: self._gripper(v),
            )
            btn.pack(side="left", padx=(0, 4))
            self.ee_widgets.append(btn)
            self._ui[key] = btn

        lbl1 = ttk.Label(host, text=self._t("pump"), width=7, anchor="e")
        lbl1.grid(row=r0 + 1, column=0, sticky="e", padx=(0, 6), pady=3)
        self._ui["pump"] = lbl1
        row1 = ttk.Frame(host)
        row1.grid(row=r0 + 1, column=1, sticky="w", pady=3)
        self._ee_widgets_extra.extend([lbl1, row1])
        for key, val in (("pump_in", 1), ("pump_out", 2), ("pump_off", 0)):
            btn = ttk.Button(
                row1, text=self._t(key), width=8,
                command=lambda v=val: self._pump(v),
            )
            btn.pack(side="left", padx=(0, 4))
            self.ee_widgets.append(btn)
            self._ui[key] = btn

    def _build_bottom_area(self):
        """Wider record pane, narrower log; full-width file bar.
        """
        bottom = ttk.Frame(self.root, padding=(8, 4, 8, 4))
        bottom.pack(fill="both", expand=True)

        panes = ttk.Frame(bottom)
        panes.pack(fill="both", expand=True)

        rec = ttk.LabelFrame(panes, text=self._t("record_box"), padding=4)
        rec.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self._ui["record_box"] = rec
        self.record_text = tk.Text(rec, height=10, width=52, wrap="none")
        self.record_text.pack(side="left", fill="both", expand=True)
        scroll_r = ttk.Scrollbar(rec, command=self.record_text.yview)
        scroll_r.pack(side="left", fill="y")
        self.record_text.configure(yscrollcommand=scroll_r.set)
        self.record_text.bind("<Double-Button-1>", self._on_record_double_click)

        log = ttk.LabelFrame(panes, text=self._t("log_box"), padding=4)
        log.pack(side="left", fill="both")
        self._ui["log_box"] = log
        self.log_text = tk.Text(log, height=10, width=28, wrap="word")
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll_l = ttk.Scrollbar(log, command=self.log_text.yview)
        scroll_l.pack(side="left", fill="y")
        self.log_text.configure(yscrollcommand=scroll_l.set)

        save_bar = ttk.Frame(bottom)
        save_bar.pack(fill="x", pady=(6, 0))
        lbl_file = ttk.Label(save_bar, text=self._t("file"))
        lbl_file.pack(side="left")
        self._ui["file"] = lbl_file
        self.save_path = ttk.Entry(save_bar)
        # Default save folder: Documents on Windows, home elsewhere
        if os.name == "nt":
            default_dir = os.path.expanduser(r"~\Documents")
        else:
            default_dir = os.path.expanduser("~")
        self.save_path.insert(0, os.path.join(default_dir, "main.Gcode"))
        self.save_path.pack(side="left", fill="x", expand=True, padx=6)
        open_btn = ttk.Button(
            save_bar, text=self._t("open"), width=7, command=self._open_gcode_file
        )
        open_btn.pack(side="left", padx=(0, 2))
        self._ui["open"] = open_btn
        browse_btn = ttk.Button(
            save_bar, text=self._t("browse"), width=7, command=self._browse_save_path
        )
        browse_btn.pack(side="left", padx=(0, 2))
        self._ui["browse"] = browse_btn
        clear_btn = ttk.Button(
            save_bar, text=self._t("clear"), width=7, command=self._clear_record
        )
        clear_btn.pack(side="left", padx=(0, 2))
        self._ui["clear"] = clear_btn
        save_btn = ttk.Button(
            save_bar, text=self._t("save"), width=7, command=self._save_gcode_file
        )
        save_btn.pack(side="left")
        self._ui["save"] = save_btn
        self.action_widgets.extend(
            [self.save_path, open_btn, browse_btn, clear_btn, save_btn]
        )

    # -------------------------------------------------------------- helpers
    def _log(self, msg: str):
        """Append one line to the log pane"""
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)

    def _cfg(self):
        """Current model entry from MODEL_CONFIG"""
        return MODEL_CONFIG[self.model_name]

    def _set_controls_enabled(self, enabled: bool):
        """Enable or disable jog and action widgets"""
        state = "normal" if enabled else "disabled"
        for entry in self.axis_entries + self.joint_entries:
            entry.configure(state=state)
        for btn in (
            self.axis_add_btns
            + self.axis_cut_btns
            + self.joint_add_btns
            + self.joint_cut_btns
        ):
            btn.configure(state=state)
        if hasattr(self, "refresh_btn"):
            self.refresh_btn.configure(state=state)
        for w in self.action_widgets + self.ee_widgets:
            try:
                if isinstance(w, ttk.Combobox):
                    w.configure(state="readonly" if enabled else "disabled")
                else:
                    w.configure(state=state)
            except tk.TclError:
                pass
        self.model_combo.configure(state="disabled" if enabled else "readonly")

    def _allowed_links(self):
        """Link modes allowed for the current model (Mirobot family: Serial only)."""
        return MODEL_CONFIG[self.model_name].get("links", LINK_MODES)

    def _sync_link_combo(self):
        """Refresh link dropdown for current model; fall back to Serial if needed."""
        allowed = self._allowed_links()
        self.link_combo.configure(values=list(allowed))
        if self.link_mode not in allowed:
            self.link_mode = LINK_SERIAL
        self.link_combo.set(self.link_mode)
        self._apply_link_ui()

    def _on_model_change(self, _event=None):
        """Combo selection: rebuild axes/joints/EE for new model"""
        name = self.model_combo.get()
        if name == self.model_name:
            return
        self.model_name = name
        self.root.title(f"WLKATA GUI — {self.model_name}")
        self.baud_combo.set(MODEL_CONFIG[name]["baud"])
        self._sync_link_combo()
        self._rebuild_axes()
        self._rebuild_joints()
        self._show_jog_panel(self._jog_mode)
        self._rebuild_ee()
        self._set_controls_enabled(False)

    def _on_link_change(self, _event=None):
        """Switch Serial / WiFi / Bluetooth connect fields.
        """
        mode = self.link_combo.get()
        if mode not in self._allowed_links():
            return
        self.link_mode = mode
        self._apply_link_ui()

    def _apply_link_ui(self):
        """Show fields for current link mode"""
        if not hasattr(self, "port_combo"):
            return
        mode = getattr(self, "link_mode", LINK_SERIAL)
        port_lbl = self._ui.get("port")
        baud_lbl = self._ui.get("baud")
        if mode == LINK_WIFI:
            if port_lbl is not None:
                port_lbl.configure(text=self._t("host"))
            if baud_lbl is not None:
                baud_lbl.configure(text=self._t("tcp_port"))
            self.baud_combo.configure(values=["7676", "8080", "8899", "23", "80"])
            if self.baud_combo.get() not in ("7676", "8080", "8899", "23", "80"):
                self.baud_combo.set("7676")
            self.baud_combo.pack(side="left", padx=(4, 8), before=self.connect_btn)
            if baud_lbl is not None:
                baud_lbl.pack(side="left", before=self.baud_combo)
            cur = self.port_combo.get().strip()
            if not cur or cur.upper().startswith("COM"):
                self.port_combo.set("192.168.4.1")
            self.port_combo["values"] = ("192.168.4.1", "192.168.1.1")
        elif mode == LINK_BLE:
            if port_lbl is not None:
                port_lbl.configure(text=self._t("device"))
            self.baud_combo.pack_forget()
            if baud_lbl is not None:
                baud_lbl.pack_forget()
            cur = self.port_combo.get().strip()
            if not cur or cur.upper().startswith("COM") or "." in cur:
                self.port_combo.set("wlkata_blt_")
            self.port_combo["values"] = ()
        else:
            if port_lbl is not None:
                port_lbl.configure(text=self._t("port"))
            if baud_lbl is not None:
                baud_lbl.configure(text=self._t("baud"))
                baud_lbl.pack(side="left", before=self.connect_btn)
            self.baud_combo.configure(values=["9600", "38400", "115200"])
            if self.baud_combo.get() not in ("9600", "38400", "115200"):
                self.baud_combo.set(MODEL_CONFIG[self.model_name]["baud"])
            self.baud_combo.pack(side="left", padx=(4, 8), before=self.connect_btn)
            self._refresh_ports()

    def _refresh_ports(self, _event=None):
        """Refresh serial port list when in Serial mode"""
        if getattr(self, "link_mode", LINK_SERIAL) != LINK_SERIAL:
            return
        ports = [p.device for p in list_ports.comports()]
        self.port_combo["values"] = ports
        if ports and not self.port_combo.get():
            self.port_combo.set(ports[0])

    def _nudge_step(self, entry, sign: int):
        """Increment or decrement step entry by 1"""
        try:
            v = float(entry.get())
        except ValueError:
            v = 5.0
        entry.delete(0, tk.END)
        entry.insert(0, str(round(v + sign, 2)))

    def _read_step(self, entry) -> float:
        """Parse step entry; default 5.0 on invalid"""
        try:
            return float(entry.get())
        except ValueError:
            return 5.0

    def _set_entry_value(self, entry, value):
        """Set entry text while preserving disabled state"""
        prev = str(entry.cget("state"))
        entry.configure(state="normal")
        entry.delete(0, tk.END)
        entry.insert(0, str(value))
        entry.configure(state=prev)

    def _set_state(self, text: str):
        """Update top status; accepts robot state name or i18n key.
        """
        if text in STATE_KEYS:
            key = STATE_KEYS[text]
        elif text in I18N["en"] or text in I18N.get(self.lang, {}):
            key = text
        else:
            key = text
        self._state_key = key
        pack = I18N.get(self.lang, I18N["en"])
        self.state_var.set(pack.get(key, I18N["en"].get(key, text)))

    def _fill_axes_from_status(self, status: dict):
        """Refresh Cartesian and joint displays"""
        for entries, key in (
            (self.axis_entries, "axes"),
            (self.joint_entries, "joints"),
        ):
            for i, (_label, field, _key) in enumerate(self._cfg()[key]):
                try:
                    val = round(float(status.get(field, 0)), 2)
                except (TypeError, ValueError):
                    val = 0
                self._set_entry_value(entries[i], val)

    def _run_bg(
        self,
        fn,
        done_key="done",
        lock_ui=True,
        busy_key="st_busy",
        refresh=True,
        wait_idle=True,
        **done_kwargs,
    ):
        """Run a command in a background thread.


        Parameters
        -----------------
        fn : callable
            Serial command to run under ``_cmd_lock``
        done_key : str
            I18N key for success log line
        lock_ui : bool
            True: long jobs (home etc.), disable controls
            False: short jog; serial mutex only
        busy_key : str
            Status label while running
        refresh : bool
            False skips post-command status read (keep local jog values)
        wait_idle : bool
            False skips wait_until_idle after restart
        """
        if self.robot is None:
            return
        if lock_ui and self._busy:
            return

        def worker():
            if lock_ui:
                self._busy = True
                self.root.after(0, lambda: self._set_controls_enabled(False))
            self.root.after(0, lambda: self._set_state(busy_key))
            err = None
            status = None
            try:
                with self._cmd_lock:
                    fn()
                    if refresh:
                        if wait_idle:
                            try:
                                self.robot.wait_until_idle()
                            except Exception:
                                pass
                        try:
                            status = self.robot.get_status()
                        except Exception:
                            # Status read may fail after restart; still unlock
                            status = None
            except Exception as e:
                err = e
                logger.error("%s failed: %s", done_key, e)

            def finish():
                if lock_ui:
                    self._busy = False
                    connected = self.robot is not None
                    self._set_controls_enabled(connected)
                if status is not None:
                    self._fill_axes_from_status(status)
                    self._set_state(str(status.get("state", "?")))
                elif self.robot is not None:
                    self._set_state("st_err" if err else "st_idle")
                if err is None:
                    self._log(self._t(done_key, **done_kwargs))
                else:
                    self._log(self._t("msg_error", err=err))

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    # ------------------------------------------------------------- actions
    def _set_connect_widgets_enabled(self, enabled: bool):
        """Enable/disable connect-bar widgets"""
        state = "normal" if enabled else "disabled"
        ro = "readonly" if enabled else "disabled"
        self.port_combo.configure(state=state)
        self.baud_combo.configure(state=state)
        self.addr_entry.configure(state=state)
        self.model_combo.configure(state=ro)
        self.link_combo.configure(state=ro)
        self.connect_btn.configure(state="normal")

    def _build_robot_for_link(self, target: str, addr: int):
        """Create robot + transport and connect for current link mode.
        """
        cls = self._cfg()["cls"]
        mode = self.link_mode
        if mode == LINK_WIFI:
            tcp_port = int(self.baud_combo.get())
            robot = cls(transport=Wifi(timeout=10.0), wait_idle=True)
            robot.connect(target, tcp_port, addr)
            return robot
        if mode == LINK_BLE:
            robot = cls(transport=Bluetooth(), wait_idle=True)
            robot.connect(target, addr)
            return robot
        # Serial: addr>=0 -> Rs485, else Uart
        baud = int(self.baud_combo.get())
        if addr >= 0:
            robot = cls(transport=Rs485(), wait_idle=True)
            robot.connect(target, addr, baud)
        else:
            robot = cls(transport=Uart(), wait_idle=True)
            robot.connect(target, -1, baud)
        return robot

    def _toggle_connect(self):
        """Open or close link (Serial / WiFi / Bluetooth).
        """
        if self._connecting:
            return
        if self._connected:
            try:
                if self.robot is not None:
                    self.robot.close()
            except Exception:
                pass
            self.robot = None
            self._connected = False
            self.connect_btn.config(text=self._t("connect"))
            self._set_connect_widgets_enabled(True)
            self._set_controls_enabled(False)
            self._set_state("st_disc")
            self._log(self._t("msg_disconnected"))
            return

        target = self.port_combo.get().strip()
        mode = self.link_mode
        if not target:
            key = {
                LINK_WIFI: "msg_pick_host",
                LINK_BLE: "msg_pick_ble",
            }.get(mode, "msg_pick_port")
            self._log(self._t(key))
            return
        try:
            addr = int(self.addr_entry.get())
        except ValueError:
            self._log(self._t("msg_connect_fail", err="invalid address"))
            return

        self._connecting = True
        self._set_connect_widgets_enabled(False)
        self.connect_btn.configure(state="disabled")
        self._log(self._t("msg_connecting"))
        self._set_state("st_busy")

        def worker():
            robot = None
            err = None
            try:
                robot = self._build_robot_for_link(target, addr)
            except Exception as exc:
                err = exc
                logger.error("Connect failed: %s", exc)

            def finish():
                self._connecting = False
                if err is not None or robot is None:
                    if robot is not None:
                        try:
                            robot.close()
                        except Exception:
                            pass
                    self.robot = None
                    self._connected = False
                    self._set_connect_widgets_enabled(True)
                    self.connect_btn.config(text=self._t("connect"))
                    self._set_state("st_disc")
                    self._log(self._t("msg_connect_fail", err=err))
                    return
                self.robot = robot
                self._connected = True
                self.connect_btn.config(text=self._t("disconnect"))
                self.connect_btn.configure(state="normal")
                self._set_controls_enabled(True)
                label = f"{mode}:{target}"
                self._log(self._t("msg_connected", model=self.model_name, port=label))
                self._refresh_status()

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _on_close(self):
        """Release transport on window close"""
        try:
            if self.robot is not None:
                self.robot.close()
        except Exception:
            pass
        self.robot = None
        self._connected = False
        self.root.destroy()

    def _refresh_status(self, silent: bool = False):
        """Async status read so Tk stays responsive (joint tab used to freeze).
        """
        if self.robot is None:
            return
        if getattr(self, "_refreshing", False):
            return
        self._refreshing = True

        def worker():
            status = None
            err = None
            busy = False
            acquired = self._cmd_lock.acquire(timeout=0.2)
            if not acquired:
                busy = True
            else:
                try:
                    status = self.robot.get_status()
                except Exception as e:
                    err = e
                finally:
                    self._cmd_lock.release()

            def finish():
                self._refreshing = False
                if status is not None:
                    self._fill_axes_from_status(status)
                    self._set_state(str(status.get("state", "?")))
                    if not silent:
                        self._log(self._t("msg_status", st=self.state_var.get()))
                elif busy and not silent:
                    self._log(self._t("msg_busy"))
                elif err is not None and not silent:
                    self._log(self._t("msg_status_fail", err=err))

            try:
                self.root.after(0, finish)
            except tk.TclError:
                self._refreshing = False

        threading.Thread(target=worker, daemon=True).start()

    def _homing(self):
        """Send homing command (UI locked)"""
        self._run_bg(
            lambda: self.robot.homing(),
            "msg_home_done",
            lock_ui=True,
            busy_key="st_homing",
        )

    def _zero(self):
        """Send zero-position command (UI locked)"""
        self._run_bg(
            lambda: self.robot.zero(),
            "msg_zero_done",
            lock_ui=True,
            busy_key="st_moving",
        )

    def _restart(self):
        """Send controller restart (no wait_until_idle after)"""
        # restart() already settle(3s)+wait_ok; no extra sleep or wait_until_idle
        self._run_bg(
            lambda: self.robot.restart(),
            "msg_restart_done",
            lock_ui=True,
            busy_key="st_restart",
            wait_idle=False,
        )

    def _run_ee(self, msg_key: str, fn, **msg_kwargs):
        """Run end-effector or send actions in a background thread.


        Parameters
        -----------------
        msg_key : str
            I18N key for success log
        fn : callable
            Command body (runs under ``_cmd_lock``)
        """
        if self.robot is None or self._busy:
            return

        def job():
            with self._cmd_lock:
                fn()

        def worker():
            try:
                job()
                self.root.after(
                    0, lambda: self._log(self._t(msg_key, **msg_kwargs))
                )
                self.root.after(0, lambda: self._set_state("st_idle"))
            except Exception as e:
                label = self._t(msg_key, **msg_kwargs)
                self.root.after(
                    0,
                    lambda lbl=label, err=e: self._log(
                        self._t("msg_send_fail", label=lbl, err=err)
                    ),
                )

        self._set_state("st_busy")
        threading.Thread(target=worker, daemon=True).start()

    def _gripper(self, num: int):
        """Gripper command; pin only when model uses pin EE"""
        cfg = self._cfg()
        # MiroMax exposes ``pump_gripper``; other models keep ``gripper``.
        robot = self.robot
        send = getattr(robot, "pump_gripper", None) or robot.gripper

        def fn():
            if cfg["ee"] == "pin":
                pin = int(self.pin_combo.get()) if self.pin_combo else 0
                send(num, pin=pin)
            else:
                send(num)

        self._run_ee("msg_grip", fn, n=num)

    def _pump(self, num: int):
        """Pump command; pin only when model uses pin EE"""
        cfg = self._cfg()
        # MiroMax exposes ``pump_suction``; other models (incl. Harobot) keep ``pump``.
        robot = self.robot
        send = getattr(robot, "pump_suction", None) or robot.pump

        def fn():
            if cfg["ee"] == "pin":
                pin = int(self.pin_combo.get()) if self.pin_combo else 0
                send(num, pin=pin)
            else:
                send(num)

        self._run_ee("msg_pump", fn, n=num)

    def _send_gcode(self):
        """Send text from G-code entry"""
        self._send_msg(self.gcode_entry.get())

    def _send_msg(self, msg: str):
        """Send one command in background (G-code box / record double-click).
        """
        msg = (msg or "").strip()
        if not msg:
            return
        if self.robot is None:
            self._log(self._t("msg_need_connect"))
            return

        def fn():
            self.robot.send_msg(msg)

        self._run_ee("msg_send", fn, msg=msg)

    def _on_record_double_click(self, event):
        """Double-click a record line to send that G-code.
        """
        index = self.record_text.index(f"@{event.x},{event.y}")
        line_no = index.split(".")[0]
        line = self.record_text.get(f"{line_no}.0", f"{line_no}.end").strip()
        if not line:
            return "break"
        self._send_msg(line)
        return "break"

    def _jog_coord(self, index: int, sign: int):
        """Step one Cartesian axis (non-blocking UI)"""
        # Jog does not lock other buttons; ignore while long jobs run
        if self.robot is None or self._busy:
            return
        axes = self._cfg()["axes"]
        _label, _field, key = axes[index]
        step = self._read_step(self.step_entry) * sign
        try:
            cur = float(self.axis_entries[index].get())
        except ValueError:
            cur = 0.0
        new_val = round(cur + step, 2)
        self._set_entry_value(self.axis_entries[index], new_val)

        def job():
            if key == "D":
                self.robot.send_msg(f"G91 G01 D{step} F2000")
                self.robot.wait_ok_and_idle()
            else:
                vals = {}
                for i, (_l, _f, k) in enumerate(axes):
                    if k == "D":
                        continue
                    vals[k] = float(self.axis_entries[i].get())
                self.robot.write_coordinate(0, 0, **vals)

        self._run_bg(
            job,
            "msg_jog",
            lock_ui=False,
            busy_key="st_jog",
            refresh=False,
            axis=axes[index][0],
            val=new_val,
        )

    def _jog_joint(self, index: int, sign: int):
        """Step one joint angle (non-blocking UI)"""
        if self.robot is None or self._busy:
            return
        joints = self._cfg()["joints"]
        label, _field, _key = joints[index]
        step = self._read_step(self.joint_step_entry) * sign
        try:
            cur = float(self.joint_entries[index].get())
        except ValueError:
            cur = 0.0
        new_val = round(cur + step, 2)
        self._set_entry_value(self.joint_entries[index], new_val)

        def job():
            vals = {}
            for i, (_l, _f, k) in enumerate(joints):
                vals[k] = float(self.joint_entries[i].get())
            self.robot.write_angle(0, **vals)

        self._run_bg(
            job,
            "msg_joint",
            lock_ui=False,
            busy_key="st_jog",
            refresh=False,
            axis=label,
            val=new_val,
        )

    # ------------------------------------------------------ record / save
    def _append_record(self, line: str):
        """Append a G-code line to the record pane"""
        if not line.endswith("\n"):
            line = line + "\r\n"
        self.record_text.insert(tk.END, line)
        self.record_text.see(tk.END)

    def _axis_value(self, key: str):
        """Read displayed value for axis key (e.g. D)"""
        for i, (_label, _field, k) in enumerate(self._cfg()["axes"]):
            if k == key:
                return self.axis_entries[i].get()
        return None

    def _build_coord_gcode(self) -> str:
        """Build absolute Cartesian rapid G-code for current model.
        """
        letter = {"x": "X", "y": "Y", "z": "Z", "a": "A", "b": "B", "c": "C"}
        parts = []
        for i, (_label, _field, key) in enumerate(self._cfg()["axes"]):
            if key == "D":
                continue
            parts.append(f"{letter[key]}{self.axis_entries[i].get()}")
        body = " ".join(parts)
        if self.robot is not None:
            gc = self.robot.gc
            if self.model_name in ("MiroMax", "Harobot"):
                return f"{gc['abs']} {gc['PTP']} {body}"
            return f"{gc['CoordMode']} {gc['abs']} {gc['Fast']} {body}".strip()
        if self.model_name in ("MiroMax", "Harobot"):
            return f"G90 G07 {body}"
        return f"M20 G90 G00 {body}"

    def _copy_coordinate(self, _event=None):
        """F1: record current Cartesian G-code"""
        try:
            cmd = self._build_coord_gcode()
            self._append_record(cmd)
            self._log(self._t("msg_rec_xyz", cmd=cmd))
        except Exception as e:
            self._log(self._t("msg_rec_xyz_fail", err=e))

    def _copy_terminal(self, _event=None):
        """F2: record end-effector / pump G-code"""
        if self.robot is None:
            self._log(self._t("msg_need_connect"))
            return
        try:
            cfg = self._cfg()
            if cfg["ee"] == "pin":
                pin = int(self.pin_combo.get()) if self.pin_combo else 0
                status = self.robot.get_status()
                pump = status.get("pump", None)
                if pump is not None and pump != -1:
                    cmd = f"{self.robot.gc['SetAnalog']} E{pin} Q{pump}"
                else:
                    cmd = f"{self.robot.gc['SetAnalog']} E{pin} Q0"
            else:
                try:
                    pwm = self.robot.get_pump()
                except Exception:
                    status = self.robot.get_status()
                    pwm = status.get("pump", 0)
                cmd = f"{self.robot.gc['EndEffector']} S{pwm}"
            self._append_record(cmd)
            self._log(self._t("msg_rec_ee", cmd=cmd))
        except Exception as e:
            self._log(self._t("msg_rec_ee_fail", err=e))

    def _copy_axis7(self, _event=None):
        """F3: record D-axis move G-code"""
        d = self._axis_value("D")
        if d is None:
            self._log(self._t("msg_no_d"))
            return
        cmd = f"G90 G01 D{d} F1500"
        self._append_record(cmd)
        self._log(self._t("msg_rec_d", cmd=cmd))

    def _save_gcode_file(self):
        """Write record pane to path in save bar"""
        path = self.save_path.get().strip()
        if not path:
            self._log(self._t("msg_need_path"))
            return
        root, ext = os.path.splitext(path)
        if not ext:
            path = path + ".Gcode"
            self.save_path.delete(0, tk.END)
            self.save_path.insert(0, path)
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.record_text.get("1.0", tk.END))
            self._log(self._t("msg_saved", path=path))
        except Exception as e:
            self._log(self._t("msg_save_fail", err=e))

    def _browse_save_path(self):
        """Pick save path via file dialog"""
        initial = self.save_path.get().strip() or "main.Gcode"
        path = filedialog.asksaveasfilename(
            title=self._t("dlg_save"),
            defaultextension=".Gcode",
            filetypes=[
                ("G-code", "*.Gcode"),
                ("G-code", "*.gcode"),
                ("Text", "*.txt"),
                ("All files", "*.*"),
            ],
            initialfile=os.path.basename(initial),
            initialdir=os.path.dirname(initial) or None,
        )
        if path:
            self.save_path.delete(0, tk.END)
            self.save_path.insert(0, path)

    def _open_gcode_file(self):
        """Open a G-code file into the record pane"""
        initial = self.save_path.get().strip()
        path = filedialog.askopenfilename(
            title=self._t("dlg_open"),
            filetypes=[
                ("G-code", "*.Gcode"),
                ("G-code", "*.gcode"),
                ("Text", "*.txt"),
                ("All files", "*.*"),
            ],
            initialdir=os.path.dirname(initial) if initial else None,
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            self.record_text.delete("1.0", tk.END)
            self.record_text.insert("1.0", content)
            if content and not content.endswith("\n"):
                self.record_text.insert(tk.END, "\n")
            self.save_path.delete(0, tk.END)
            self.save_path.insert(0, path)
            lines = len([ln for ln in content.splitlines() if ln.strip()])
            self._log(self._t("msg_opened", path=path, n=lines))
        except Exception as e:
            self._log(self._t("msg_open_fail", err=e))

    def _clear_record(self):
        """Clear record pane"""
        self.record_text.delete("1.0", tk.END)
        self._log(self._t("msg_cleared"))


def launch_gui(model_name: str = "Mirobot"):
    """Launch GUI (optional default model).


    Parameters
    -----------------
    model_name : str
        Default MODEL_CONFIG key
    """
    RobotGui(model_name=model_name).run()


if __name__ == "__main__":
    # Default model from env WLKATA_GUI_MODEL
    launch_gui(os.environ.get("WLKATA_GUI_MODEL", "Mirobot"))
