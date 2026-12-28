#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Pendulum Wave Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Fala wahadeł — zsynchronizowana kinetyka wektorowa z łukowymi torami i smugami ruchu.
EN: Pendulum wave — synchronized vector kinetics with guide arcs and motion trails.
"""

from __future__ import annotations

import colorsys
import math
import os
from pathlib import Path
import platform
import random
import subprocess # nosec B404
import sys
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

BASE_DIR = Path(__file__).resolve().parents[2]

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

# Parametry animacji i zachowania / Animation and behavior settings
FRAME_MS = 16
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety: "aqua" (Kajotte Studio) | "ice" | "amber" | "mono"
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, object]] = {
    "aqua": {
        "hue_low": 0.432,
        "hue_high": 0.488,
        "sat": 0.72,
        "guide": (16, 40, 38),
        "axis": (22, 54, 50),
        "cord": (42, 108, 98),
        "wave": (52, 168, 148),
        "glint": (218, 252, 244),
        "pivot": (92, 224, 196),
        "brand": (92, 236, 204),
    },
    "ice": {
        "hue_low": 0.535,
        "hue_high": 0.595,
        "sat": 0.62,
        "guide": (16, 32, 46),
        "axis": (24, 48, 68),
        "cord": (48, 92, 128),
        "wave": (72, 146, 202),
        "glint": (228, 244, 255),
        "pivot": (128, 196, 236),
        "brand": (132, 204, 240),
    },
    "amber": {
        "hue_low": 0.068,
        "hue_high": 0.115,
        "sat": 0.76,
        "guide": (44, 30, 14),
        "axis": (58, 40, 18),
        "cord": (118, 78, 32),
        "wave": (182, 122, 46),
        "glint": (254, 238, 202),
        "pivot": (236, 166, 68),
        "brand": (244, 174, 72),
    },
    "mono": {
        "hue_low": 0.55,
        "hue_high": 0.55,
        "sat": 0.06,
        "guide": (26, 28, 30),
        "axis": (40, 42, 46),
        "cord": (74, 78, 84),
        "wave": (122, 128, 134),
        "glint": (242, 244, 246),
        "pivot": (186, 192, 198),
        "brand": (204, 212, 222),
    },
}

# Układ i fizyka fali / Wave geometry and physics
VIEW_MODE = "fan"            # "fan" (fizyczne L ~ T^2 ze wspólnym punktem) | "cascade" (poziome tory)
PENDULUM_COUNT = 15          # liczba wahadeł (najładniej 12..18)
BASE_OSCILLATIONS = 18       # liczba pełnych wahnięć najwolniejszego wahadła w cyklu
CYCLE_SEC = 60.0             # pełny cykl od synchronizacji do synchronizacji (sekundy)
MAX_ANGLE_DEG = 46.0         # maksymalne wychylenie w trybie "fan" (stopnie)
START_PHASE_SEC = 0.0        # 0.0 = start z idealnej linii pionowej

# Elementy wizualne / Visual overlays
SHOW_GUIDES = True           # dyskretne tory łukowe lub poziome
SHOW_CORDS = True            # cienkie linki od punktu zawieszenia (tryb "fan")
SHOW_WAVE_LINE = True        # cienka linia łącząca kolejne kule (eksponuje fale i spirale)
SMOOTH_WAVE_LINE = True      # wygładzona krzywa łącząca kule
SHOW_HALOS = True            # delikatne obwódki wokół kul (w dolnej warstwie)
SHOW_TRAILS = True           # zanikające analityczne smugi ruchu
TRAIL_STEPS = 7              # liczba segmentów smugi za każdą kulą
TRAIL_STEP_SEC = 0.042       # odstęp czasowy między kolejnymi punktami smugi
SPEED_PULSE = True           # subtelne rozjaśnienie kuli przy przejściu przez środek
BRIGHTNESS_LEVELS = 64

# Animowany znak wodny Kajotte Studio (rytm spójny z serią)
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "bottom"    # "bottom" | "roam" | "center"
BRAND_ALPHA = 0.48
BRAND_LINE_ALPHA = 0.26
BRAND_INIT_DELAY_SEC = 1.6
BRAND_FADE_IN_SEC = 2.6
BRAND_HOLD_SEC = 4.2
BRAND_FADE_OUT_SEC = 3.2
BRAND_HIDDEN_SEC = 5.5


def _blend_rgb(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> str:
    t = max(0.0, min(1.0, amount))
    r = max(0, min(255, int(round(bg[0] + (fg[0] - bg[0]) * t))))
    g = max(0, min(255, int(round(bg[1] + (fg[1] - bg[1]) * t))))
    b = max(0, min(255, int(round(bg[2] + (fg[2] - bg[2]) * t))))
    return f"#{r:02x}{g:02x}{b:02x}"


def _hsv_rgb(hue: float, sat: float, val: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(
        hue % 1.0,
        max(0.0, min(1.0, sat)),
        max(0.0, min(1.0, val)),
    )
    return (
        max(0, min(255, int(round(r * 255.0)))),
        max(0, min(255, int(round(g * 255.0)))),
        max(0, min(255, int(round(b * 255.0)))),
    )


def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


_BG_RGB = (0, 0, 0)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
_HUE_LOW = float(_PAL["hue_low"])     # type: ignore[arg-type]
_HUE_HIGH = float(_PAL["hue_high"])   # type: ignore[arg-type]
_BASE_SAT = float(_PAL["sat"])        # type: ignore[arg-type]
_GUIDE_RGB: tuple[int, int, int] = _PAL["guide"]  # type: ignore[assignment]
_AXIS_RGB: tuple[int, int, int] = _PAL["axis"]    # type: ignore[assignment]
_CORD_RGB: tuple[int, int, int] = _PAL["cord"]    # type: ignore[assignment]
_WAVE_RGB: tuple[int, int, int] = _PAL["wave"]    # type: ignore[assignment]
_GLINT_RGB: tuple[int, int, int] = _PAL["glint"]  # type: ignore[assignment]
_PIVOT_RGB: tuple[int, int, int] = _PAL["pivot"]  # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]  # type: ignore[assignment]

COL_GUIDE = _rgb_hex(_GUIDE_RGB)
COL_AXIS = _rgb_hex(_AXIS_RGB)
COL_CORD = _rgb_hex(_CORD_RGB)
COL_WAVE = _rgb_hex(_WAVE_RGB)
COL_GLINT = _rgb_hex(_GLINT_RGB)

PIVOT_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PIVOT_RGB, _BG_RGB, 0.52 + 0.42 * (i / 24))
    for i in range(25)
)
BRAND_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_BRAND_RGB, _BG_RGB, BRAND_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)
BRAND_LINE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_BRAND_RGB, _BG_RGB, BRAND_LINE_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)

_FADE_IN_SEC = max(0.0, BRAND_FADE_IN_SEC)
_HOLD_SEC = max(0.0, BRAND_HOLD_SEC)
_FADE_OUT_SEC = max(0.0, BRAND_FADE_OUT_SEC)
_HIDDEN_SEC = max(0.0, BRAND_HIDDEN_SEC)
BRAND_CYCLE_SEC = _FADE_IN_SEC + _HOLD_SEC + _FADE_OUT_SEC + _HIDDEN_SEC


def _brand_intensity(t: float) -> float:
    """Oblicza płynną jasność znaku wodnego w cyklu wejście -> pauza -> zejście -> cisza."""
    if t < 0.0:
        return 0.0
    if BRAND_CYCLE_SEC <= 0.0:
        return 1.0
    if t < _FADE_IN_SEC:
        return 0.5 - 0.5 * math.cos((t / _FADE_IN_SEC) * math.pi)
    t -= _FADE_IN_SEC
    if t < _HOLD_SEC:
        return 1.0
    t -= _HOLD_SEC
    if t < _FADE_OUT_SEC:
        return 0.5 + 0.5 * math.cos((t / _FADE_OUT_SEC) * math.pi)
    return 0.0


def _pick_ui_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


class _Pendulum:
    __slots__ = (
        "idx",
        "frac",
        "omega",
        "length",
        "lane_y",
        "amp",
        "radius",
        "hue",
        "core_lut",
        "halo_col",
        "cord_id",
        "trail_ids",
        "halo_id",
        "core_id",
        "glint_id",
        "last_core_idx",
    )

    def __init__(self, idx: int, count: int) -> None:
        self.idx = idx
        self.frac = idx / max(1, count - 1)
        osc = max(1, BASE_OSCILLATIONS) + idx
        self.omega = (math.tau * osc) / max(1.0, CYCLE_SEC)
        self.length = 200.0
        self.lane_y = 0.0
        self.amp = 200.0
        self.radius = 6.0
        self.hue = _HUE_LOW + (_HUE_HIGH - _HUE_LOW) * self.frac

        # Paleta jasności rdzenia (puls przy przejściu przez środek)
        self.core_lut: tuple[str, ...] = tuple(
            _rgb_hex(
                _hsv_rgb(
                    self.hue,
                    max(0.0, _BASE_SAT * (1.0 - 0.34 * (lvl / 16))),
                    min(1.0, 0.72 + 0.26 * (lvl / 16)),
                )
            )
            for lvl in range(17)
        )
        halo_rgb = _hsv_rgb(self.hue, _BASE_SAT, 0.85)
        self.halo_col = _blend_rgb(halo_rgb, _BG_RGB, 0.30)

        self.cord_id = 0
        self.trail_ids: list[int] = []
        self.halo_id = 0
        self.core_id = 0
        self.glint_id = 0
        self.last_core_idx = -1


def run_pendulum_wave() -> None:
    ui_family = _pick_ui_font()
    count = max(3, PENDULUM_COUNT)
    is_fan = VIEW_MODE.strip().lower() != "cascade"
    max_angle_rad = math.radians(max(12.0, min(68.0, MAX_ANGLE_DEG)))
    max_angle_deg = math.degrees(max_angle_rad)

    root = tk.Tk()
    root.title("Kajotte Studio")
    root.configure(bg=BG_COLOR, cursor="none")

    try:
        root.attributes("-fullscreen", True)
    except tk.TclError:
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{sw}x{sh}+0+0")

    try:
        root.attributes("-topmost", True)
    except tk.TclError:
        pass

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    pendulums: list[_Pendulum] = [_Pendulum(i, count) for i in range(count)]
    wave_coords: list[float] = [0.0] * (count * 2)
    init_brand_t = -max(0.0, BRAND_INIT_DELAY_SEC) if BRAND_CYCLE_SEC > 0.0 else 0.0

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "cx": 960.0,
        "pivot_y": 64.0,
        "scale": 1.0,
        "thin_width": 1,
        "anim_t": START_PHASE_SEC,
        "wave_id": None,
        "pivot_ring_id": None,
        "pivot_dot_id": None,
        "last_pivot_idx": -1,
        "brand_id": None,
        "brand_line_id": None,
        "brand_font": None,
        "brand_text_w": 120.0,
        "brand_text_h": 22.0,
        "brand_scale": 1.0,
        "brand_pos_idx": 0,
        "brand_t": init_brand_t,
        "brand_visible": False,
        "brand_last_level": -1,
    }

    def _pick_next_brand_pos() -> None:
        prev = int(state["brand_pos_idx"])
        choices = [i for i in range(5) if i != prev]
        state["brand_pos_idx"] = random.choice(choices)

    def _position_brand() -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        sw = float(state["sw"])
        sh = float(state["sh"])
        half_w = float(state["brand_text_w"]) * 0.5
        text_h = float(state["brand_text_h"])
        scale_text = float(state["brand_scale"])
        margin_x = max(36.0, sw * 0.055)
        margin_y = max(34.0, sh * 0.065)

        pos_mode = BRAND_POSITION.strip().lower()
        if pos_mode == "center":
            bx, by = sw * 0.5, sh * 0.5
        elif pos_mode == "roam":
            spots = (
                (sw * 0.5, sh - margin_y),
                (margin_x + half_w, sh - margin_y),
                (sw - margin_x - half_w, sh - margin_y),
                (margin_x + half_w, margin_y),
                (sw - margin_x - half_w, margin_y),
            )
            bx, by = spots[int(state["brand_pos_idx"]) % len(spots)]
        else:
            bx, by = sw * 0.5, sh - margin_y

        canvas.coords(int(brand_id), bx, by)
        line_id = state.get("brand_line_id")
        if line_id is not None:
            line_half_w = max(24.0, half_w * 0.84)
            line_y = by + text_h * 0.5 + max(4.0, 5.0 * scale_text)
            canvas.coords(
                int(line_id),
                bx - line_half_w,
                line_y,
                bx + line_half_w,
                line_y,
            )

    def _render_brand(brand_t: float) -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        level = int(round(_brand_intensity(brand_t) * BRIGHTNESS_LEVELS))
        level = max(0, min(BRIGHTNESS_LEVELS, level))
        if level == int(state["brand_last_level"]):
            return
        state["brand_last_level"] = level

        line_id = state.get("brand_line_id")
        if level == 0:
            if state["brand_visible"]:
                state["brand_visible"] = False
                canvas.itemconfigure(int(brand_id), state="hidden")
                if line_id is not None:
                    canvas.itemconfigure(int(line_id), state="hidden")
            return

        col_text = BRAND_LUT[level]
        col_line = BRAND_LINE_LUT[level]
        if not state["brand_visible"]:
            state["brand_visible"] = True
            canvas.itemconfigure(int(brand_id), fill=col_text, state="normal")
            if line_id is not None:
                canvas.itemconfigure(int(line_id), fill=col_line, state="normal")
        else:
            canvas.itemconfigure(int(brand_id), fill=col_text)
            if line_id is not None:
                canvas.itemconfigure(int(line_id), fill=col_line)

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        cx = sw * 0.5
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        geom_scale = max(0.55, min(1.85, sh / 1080.0))
        bottom_reserve = (
            max(98.0, sh * 0.145)
            if (SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom")
            else max(48.0, sh * 0.08)
        )

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = cx
        state["scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["brand_visible"] = False
        state["brand_last_level"] = -1
        state["last_pivot_idx"] = -1

        create_line = canvas.create_line
        create_oval = canvas.create_oval
        create_arc = canvas.create_arc

        # 1. Obliczenie geometrii fizycznej wahadeł
        if is_fan:
            pivot_y = max(36.0, sh * 0.06)
            state["pivot_y"] = pivot_y
            usable_h = max(180.0, sh - pivot_y - bottom_reserve)
            max_l_by_w = (sw * 0.44) / max(0.18, math.sin(max_angle_rad))
            l_max = min(usable_h, max_l_by_w)
            n0 = float(max(1, BASE_OSCILLATIONS))
            for p in pendulums:
                ratio = n0 / (n0 + p.idx)
                p.length = l_max * (ratio * ratio)
                # Większa kula dla dłuższego wahadła, mniejsza dla krótszego przy górze
                p.radius = max(3.0, (8.2 - 3.6 * p.frac) * geom_scale)
        else:
            top_y = max(46.0, sh * 0.125)
            bot_y = sh - bottom_reserve
            span_y = max(160.0, bot_y - top_y)
            base_amp = min(sw * 0.36, sh * 0.62)
            for p in pendulums:
                p.lane_y = bot_y - p.frac * span_y
                persp = 0.56 + 0.44 * (1.0 - p.frac)
                p.amp = base_amp * persp
                p.radius = max(3.2, (8.0 - 3.2 * p.frac) * geom_scale)

        # 2. Warstwa tła: dyskretne tory łukowe lub poziome i belka mocowania
        if SHOW_GUIDES:
            if is_fan:
                pivot_y = float(state["pivot_y"])
                arc_start = 270.0 - max_angle_deg - 1.5
                arc_extent = max_angle_deg * 2.0 + 3.0
                for p in pendulums:
                    r_arc = p.length
                    create_arc(
                        cx - r_arc,
                        pivot_y - r_arc,
                        cx + r_arc,
                        pivot_y + r_arc,
                        start=arc_start,
                        extent=arc_extent,
                        style=tk.ARC,
                        outline=COL_GUIDE,
                        width=thin_w,
                    )
                # Pionowa oś synchronizacji
                l_outer = pendulums[0].length
                create_line(
                    cx,
                    pivot_y,
                    cx,
                    pivot_y + l_outer + 12.0 * geom_scale,
                    fill=COL_AXIS,
                    width=thin_w,
                    dash=(3, 7),
                )
            else:
                top_y = pendulums[-1].lane_y
                bot_y = pendulums[0].lane_y
                create_line(
                    cx,
                    top_y - 18.0 * geom_scale,
                    cx,
                    bot_y + 18.0 * geom_scale,
                    fill=COL_AXIS,
                    width=thin_w,
                    dash=(3, 7),
                )
                tick_h = max(3.0, 4.5 * geom_scale)
                for p in pendulums:
                    lx0 = cx - p.amp
                    lx1 = cx + p.amp
                    ly = p.lane_y
                    create_line(lx0, ly, lx1, ly, fill=COL_GUIDE, width=thin_w)
                    create_line(lx0, ly - tick_h, lx0, ly + tick_h, fill=COL_AXIS, width=thin_w)
                    create_line(lx1, ly - tick_h, lx1, ly + tick_h, fill=COL_AXIS, width=thin_w)

        if is_fan:
            pivot_y = float(state["pivot_y"])
            bar_half = max(68.0, sw * 0.085)
            create_line(
                cx - bar_half,
                pivot_y,
                cx + bar_half,
                pivot_y,
                fill=COL_CORD,
                width=thin_w,
                capstyle=tk.ROUND,
            )

        # 3. Linki zawieszenia (w trybie "fan" pod kulami i smugami)
        if is_fan and SHOW_CORDS:
            for p in pendulums:
                p.cord_id = create_line(
                    cx,
                    float(state["pivot_y"]),
                    cx,
                    float(state["pivot_y"]) + p.length,
                    fill=COL_CORD,
                    width=thin_w,
                )
        else:
            for p in pendulums:
                p.cord_id = 0

        # 4. Cienka krzywa łącząca kolejne kule
        if SHOW_WAVE_LINE:
            init_pts: list[float] = []
            for p in pendulums:
                init_pts.extend((cx, p.length if is_fan else p.lane_y))
            state["wave_id"] = create_line(
                *init_pts,
                fill=COL_WAVE,
                width=thin_w,
                smooth=SMOOTH_WAVE_LINE,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
        else:
            state["wave_id"] = None

        # 5. Delikatne pierścienie zewnętrzne pod smugami i rdzeniami
        if SHOW_HALOS:
            for p in pendulums:
                p.halo_id = create_oval(
                    0, 0, 1, 1,
                    fill="",
                    outline=p.halo_col,
                    width=thin_w,
                )
        else:
            for p in pendulums:
                p.halo_id = 0

        # 6. Zanikające smugi ruchu (segmenty od ogona ku kuli)
        if SHOW_TRAILS and TRAIL_STEPS > 0:
            for p in pendulums:
                p.trail_ids = []
                base_rgb = _hsv_rgb(p.hue, _BASE_SAT, 0.90)
                for s in range(TRAIL_STEPS):
                    # s = 0 -> koniec ogona (najciemniejszy), s = TRAIL_STEPS - 1 -> tuż przy kuli
                    seg_t = (s + 1) / TRAIL_STEPS
                    col = _blend_rgb(base_rgb, _BG_RGB, 0.14 + 0.56 * (seg_t ** 1.45))
                    w_seg = max(1, int(round(thin_w + (p.radius * 0.55) * (seg_t ** 1.6))))
                    p.trail_ids.append(
                        create_line(
                            0, 0, 0, 0,
                            fill=col,
                            width=w_seg,
                            capstyle=tk.ROUND,
                        )
                    )
        else:
            for p in pendulums:
                p.trail_ids = []

        # 7. Główne kule wahadeł + drobne bliki świetlne
        for p in pendulums:
            p.last_core_idx = -1
            p.core_id = create_oval(0, 0, 1, 1, fill=p.core_lut[0], outline="")
            p.glint_id = create_oval(0, 0, 1, 1, fill=COL_GLINT, outline="")

        # 8. Punkt zaczepienia (pulsuje dyskretnie przy pełnej synchronizacji)
        if is_fan:
            pivot_y = float(state["pivot_y"])
            pr = max(7.0, 10.5 * geom_scale)
            dr = max(2.2, 3.4 * geom_scale)
            state["pivot_ring_id"] = create_oval(
                cx - pr,
                pivot_y - pr,
                cx + pr,
                pivot_y + pr,
                fill="",
                outline=PIVOT_LUT[0],
                width=thin_w,
            )
            state["pivot_dot_id"] = create_oval(
                cx - dr,
                pivot_y - dr,
                cx + dr,
                pivot_y + dr,
                fill=PIVOT_LUT[12],
                outline="",
            )
        else:
            state["pivot_ring_id"] = None
            state["pivot_dot_id"] = None

        # 9. Rytmiczny znak wodny Kajotte Studio
        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(12, int(round(16 * brand_scale))),
                weight="normal",
            )
            state["brand_font"] = brand_font
            state["brand_text_w"] = max(48.0, float(brand_font.measure(BRAND_TEXT)))
            state["brand_text_h"] = max(14.0, float(brand_font.metrics("linespace")))
            state["brand_id"] = canvas.create_text(
                0, 0,
                text=BRAND_TEXT,
                font=brand_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            if SHOW_BRAND_LINE:
                state["brand_line_id"] = canvas.create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    state="hidden",
                )
            _position_brand()
            _render_brand(float(state["brand_t"]))
        else:
            state["brand_id"] = None
            state["brand_line_id"] = None

    def _draw_wave(t: float) -> None:
        cx = float(state["cx"])
        pivot_y = float(state["pivot_y"])
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        sin = math.sin
        cos = math.cos
        step_sec = TRAIL_STEP_SEC
        trail_n = TRAIL_STEPS

        for i, p in enumerate(pendulums):
            phase = p.omega * t
            if is_fan:
                theta = max_angle_rad * sin(phase)
                bx = cx + p.length * sin(theta)
                by = pivot_y + p.length * cos(theta)
                if p.cord_id:
                    coords(p.cord_id, cx, pivot_y, bx, by)
            else:
                bx = cx + p.amp * sin(phase)
                by = p.lane_y

            wave_coords[i * 2] = bx
            wave_coords[i * 2 + 1] = by

            if p.trail_ids:
                prev_x = bx
                prev_y = by
                # Idziemy wstecz od kuli ku końcowi ogona
                for back in range(1, trail_n + 1):
                    t_prev = t - back * step_sec
                    ph_prev = p.omega * t_prev
                    if is_fan:
                        th_prev = max_angle_rad * sin(ph_prev)
                        tx = cx + p.length * sin(th_prev)
                        ty = pivot_y + p.length * cos(th_prev)
                    else:
                        tx = cx + p.amp * sin(ph_prev)
                        ty = p.lane_y
                    seg_id = p.trail_ids[trail_n - back]
                    coords(seg_id, tx, ty, prev_x, prev_y)
                    prev_x = tx
                    prev_y = ty

            r = p.radius
            if p.halo_id:
                hr = r * 1.92
                coords(p.halo_id, bx - hr, by - hr, bx + hr, by + hr)

            coords(p.core_id, bx - r, by - r, bx + r, by + r)

            gr = max(1.1, r * 0.34)
            gx = bx - r * 0.24
            gy = by - r * 0.24
            coords(p.glint_id, gx - gr, gy - gr, gx + gr, gy + gr)

            if SPEED_PULSE:
                vel = abs(cos(phase))
                core_idx = int(round((vel ** 4) * 16))
            else:
                core_idx = 6
            if core_idx != p.last_core_idx:
                p.last_core_idx = core_idx
                itemconfigure(p.core_id, fill=p.core_lut[core_idx])

        wave_id = state.get("wave_id")
        if wave_id is not None:
            coords(int(wave_id), *wave_coords)

        pivot_ring_id = state.get("pivot_ring_id")
        if pivot_ring_id is not None:
            cyc_pos = (t % CYCLE_SEC) / max(1.0, CYCLE_SEC)
            dist_sync = min(cyc_pos, 1.0 - cyc_pos)
            pulse = math.exp(-((dist_sync * 18.0) ** 2))
            p_idx = int(round(pulse * 24))
            if p_idx != int(state["last_pivot_idx"]):
                state["last_pivot_idx"] = p_idx
                itemconfigure(int(pivot_ring_id), outline=PIVOT_LUT[p_idx])

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _build_scene(sw, sh)
        _draw_wave(float(state["anim_t"]))
        state["last_mono"] = time.monotonic()
        state["ready"] = True
        state["job"] = root.after(FRAME_MS, tick)

    def _on_configure(event: tk.Event) -> None:
        if event.widget is not canvas or not state["ready"] or state["closed"]:
            return
        w = float(event.width)
        h = float(event.height)
        if w < 64.0 or h < 64.0:
            return
        if abs(w - float(state["sw"])) < 6.0 and abs(h - float(state["sh"])) < 6.0:
            return
        _build_scene(w, h)
        _draw_wave(float(state["anim_t"]))

    def close_saver() -> None:
        if state["closed"]:
            return
        state["closed"] = True
        job = state.get("job")
        if job is not None:
            try:
                root.after_cancel(str(job))
            except tk.TclError:
                pass
            state["job"] = None
        try:
            root.destroy()
        except tk.TclError:
            pass

    def on_key_or_click(_event: tk.Event) -> None:
        if time.monotonic() - float(state["start_time"]) >= KEY_GRACE_SEC:
            close_saver()

    def on_motion(event: tk.Event) -> None:
        if time.monotonic() - float(state["start_time"]) < MOTION_GRACE_SEC:
            return
        anchor = state["mouse_anchor"]
        pos = (event.x_root, event.y_root)
        if anchor is None:
            state["mouse_anchor"] = pos
            return
        ax, ay = anchor  # type: ignore[misc]
        if abs(pos[0] - ax) + abs(pos[1] - ay) > MOTION_THRESHOLD_PX:
            close_saver()

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        dt = min(0.08, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        anim_t = float(state["anim_t"]) + dt
        state["anim_t"] = anim_t
        _draw_wave(anim_t)

        if SHOW_BRAND:
            brand_t = float(state["brand_t"]) + dt
            if BRAND_CYCLE_SEC > 0.0 and brand_t >= BRAND_CYCLE_SEC:
                brand_t %= BRAND_CYCLE_SEC
                if BRAND_POSITION.strip().lower() == "roam":
                    _pick_next_brand_pos()
                    _position_brand()
            state["brand_t"] = brand_t
            _render_brand(brand_t)

        elapsed_ms = int((time.monotonic() - now_mono) * 1000)
        delay = max(4, FRAME_MS - elapsed_ms)
        state["job"] = root.after(delay, tick)

    canvas.bind("<Configure>", _on_configure)
    root.bind("<Key>", on_key_or_click)
    root.bind("<Button>", on_key_or_click)
    root.bind("<Motion>", on_motion)
    root.protocol("WM_DELETE_WINDOW", close_saver)

    try:
        root.focus_force()
    except tk.TclError:
        pass

    state["job"] = root.after(60, _init_layout)
    root.mainloop()


if __name__ == "__main__":
    run_pendulum_wave()