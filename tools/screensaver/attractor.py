#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Lorenz 3D Attractor Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Atraktor Lorenza 3D — przestrzenna trajektoria chaosu deterministycznego.
EN: Lorenz 3D attractor — rotating deterministic chaos trajectory.
"""

from __future__ import annotations

from collections import deque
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
FRAME_MS = 20
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety: "aqua" (Kajotte Studio) | "ice" | "amber" | "mono"
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, object]] = {
    "aqua": {
        "hue_low": 0.415,
        "hue_high": 0.502,
        "twin_hue": 0.525,
        "sat": 0.74,
        "ring": (22, 58, 52),
        "eq": (52, 134, 120),
        "drop": (32, 86, 78),
        "head_halo": (88, 232, 202),
        "head_core": (226, 255, 248),
        "twin_head": (122, 212, 224),
        "brand": (92, 236, 204),
    },
    "ice": {
        "hue_low": 0.525,
        "hue_high": 0.608,
        "twin_hue": 0.635,
        "sat": 0.62,
        "ring": (20, 42, 62),
        "eq": (56, 108, 152),
        "drop": (34, 68, 98),
        "head_halo": (118, 192, 244),
        "head_core": (234, 248, 255),
        "twin_head": (148, 198, 246),
        "brand": (132, 204, 240),
    },
    "amber": {
        "hue_low": 0.056,
        "hue_high": 0.122,
        "twin_hue": 0.032,
        "sat": 0.78,
        "ring": (48, 32, 14),
        "eq": (128, 86, 36),
        "drop": (78, 52, 20),
        "head_halo": (242, 176, 74),
        "head_core": (255, 244, 216),
        "twin_head": (228, 132, 72),
        "brand": (244, 174, 72),
    },
    "mono": {
        "hue_low": 0.55,
        "hue_high": 0.55,
        "twin_hue": 0.55,
        "sat": 0.04,
        "ring": (30, 32, 36),
        "eq": (86, 92, 98),
        "drop": (52, 56, 62),
        "head_halo": (188, 194, 202),
        "head_core": (244, 246, 248),
        "twin_head": (152, 158, 166),
        "brand": (204, 212, 222),
    },
}

# Parametry układu Lorenza / Lorenz system constants
SIGMA = 10.0
RHO = 28.0
BETA = 8.0 / 3.0
CENTER_Z = 23.0
BASE_PLANE_Z = 2.0
BASE_RING_RADIUS = 30.0
BASE_TICK_INNER = 28.4
BASE_TICK_OUTER = 31.8
CAM_DIST = 112.0

# Renderowanie i dynamika wstęgi / Ribbon geometry and motion tuning
BAND_COUNT = 72              # liczba pasm głównej wstęgi (płynne wygaszanie i głębia)
SEGS_PER_BAND = 26           # segmenty w każdym paśmie (razem 1872 odcinki)
LEAD_BANDS = 16              # liczba najświeższych pasm z lekko wzmocnioną kreską
TWIN_BAND_COUNT = 36         # liczba pasm drugiej trajektorii (efekt chaosu)
TWIN_SEGS_PER_BAND = 24      # segmenty drugiej trajektorii (razem 864 odcinki)
SIM_DT = 0.0058              # krok całkowania RK4
SIM_SPEED = 0.78             # tempo symulacji względem czasu rzeczywistego
YAW_SPEED = 0.14             # prędkość obrotu kamery wokół osi Z (rad/s)
PITCH_BASE = 0.25            # bazowe pochylenie kamery (rad)
PITCH_SWAY = 0.09            # łagodne kołysanie kąta patrzenia
FADE_IN_SEC = 1.4            # płynne wyłonienie się sceny na starcie

SHOW_TWIN = True             # druga, subtelniejsza trajektoria z minimalnym przesunięciem
TWIN_ALPHA = 0.36            # jasność drugiej trajektorii względem głównej
SHOW_BASE_RING = True        # pierścień odniesienia 3D na płaszczyźnie podstawy
SHOW_EQUILIBRIA = True       # dyskretne znaczniki punktów równowagi C+ i C-
SHOW_DROP_LINE = True        # cienka pionowa linia rzutu głowicy na podstawę

CURVE_LEVELS = 36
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

_TOTAL_POINTS = BAND_COUNT * SEGS_PER_BAND + 1
_TWIN_POINTS = TWIN_BAND_COUNT * TWIN_SEGS_PER_BAND + 1
_EQ_XY = math.sqrt(BETA * (RHO - 1.0))
_EQ_Z = RHO - 1.0
_RING_STEPS = 72
_DEPTH_NEAR_SPAN = 29.0
_DEPTH_FULL_SPAN = 59.0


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
_HUE_LOW = float(_PAL["hue_low"])         # type: ignore[arg-type]
_HUE_HIGH = float(_PAL["hue_high"])       # type: ignore[arg-type]
_TWIN_HUE = float(_PAL["twin_hue"])       # type: ignore[arg-type]
_BASE_SAT = float(_PAL["sat"])            # type: ignore[arg-type]
_RING_RGB: tuple[int, int, int] = _PAL["ring"]            # type: ignore[assignment]
_EQ_RGB: tuple[int, int, int] = _PAL["eq"]                # type: ignore[assignment]
_DROP_RGB: tuple[int, int, int] = _PAL["drop"]            # type: ignore[assignment]
_HEAD_HALO_RGB: tuple[int, int, int] = _PAL["head_halo"]  # type: ignore[assignment]
_HEAD_CORE_RGB: tuple[int, int, int] = _PAL["head_core"]  # type: ignore[assignment]
_TWIN_HEAD_RGB: tuple[int, int, int] = _PAL["twin_head"]  # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]          # type: ignore[assignment]

COL_RING = _rgb_hex(_RING_RGB)
COL_EQ = _rgb_hex(_EQ_RGB)
COL_DROP = _rgb_hex(_DROP_RGB)
COL_HEAD_HALO = _rgb_hex(_HEAD_HALO_RGB)
COL_HEAD_CORE = _rgb_hex(_HEAD_CORE_RGB)
COL_TWIN_HEAD = _rgb_hex(_TWIN_HEAD_RGB)

# Tablice jasności pasm głównych (od głębokiego szmaragdu na ogonie po jasną akwamarynę przy głowicy)
PRIMARY_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(
        _blend_rgb(
            _hsv_rgb(
                _HUE_LOW + (_HUE_HIGH - _HUE_LOW) * (b / max(1, BAND_COUNT - 1)),
                _BASE_SAT
                * (0.98 - 0.36 * (max(0.0, (b / max(1, BAND_COUNT - 1)) - 0.72) / 0.28)),
                0.94,
            ),
            _BG_RGB,
            lvl / CURVE_LEVELS,
        )
        for lvl in range(CURVE_LEVELS + 1)
    )
    for b in range(BAND_COUNT)
)

TWIN_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(
        _blend_rgb(
            _hsv_rgb(
                _TWIN_HUE - 0.025 * (b / max(1, TWIN_BAND_COUNT - 1)),
                _BASE_SAT * 0.86,
                0.80,
            ),
            _BG_RGB,
            (lvl / CURVE_LEVELS) * TWIN_ALPHA,
        )
        for lvl in range(CURVE_LEVELS + 1)
    )
    for b in range(TWIN_BAND_COUNT)
)

# Krzywe wygaszania ogona dla głównej i drugiej trajektorii
PRIMARY_AGE_CURVE: tuple[float, ...] = tuple(
    ((b + 1) / BAND_COUNT) ** 1.48 for b in range(BAND_COUNT)
)
TWIN_AGE_CURVE: tuple[float, ...] = tuple(
    ((b + 1) / TWIN_BAND_COUNT) ** 1.45 for b in range(TWIN_BAND_COUNT)
)

RING_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RING_RGB, _BG_RGB, i / 20) for i in range(21)
)
EQ_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_EQ_RGB, _BG_RGB, i / 20) for i in range(21)
)
DROP_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_DROP_RGB, _BG_RGB, i / 20) for i in range(21)
)
HALO_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_HEAD_HALO_RGB, _BG_RGB, i / 20) for i in range(21)
)
CORE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_HEAD_CORE_RGB, _BG_RGB, i / 20) for i in range(21)
)
TWIN_HEAD_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_TWIN_HEAD_RGB, _BG_RGB, i / 20) for i in range(21)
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

_BASE_RING_3D: tuple[tuple[float, float, float], ...] = tuple(
    (
        BASE_RING_RADIUS * math.cos((i / _RING_STEPS) * math.tau),
        BASE_RING_RADIUS * math.sin((i / _RING_STEPS) * math.tau),
        BASE_PLANE_Z,
    )
    for i in range(_RING_STEPS + 1)
)
_RING_TICKS_3D: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = tuple(
    (
        (BASE_TICK_INNER * math.cos(a), BASE_TICK_INNER * math.sin(a), BASE_PLANE_Z),
        (BASE_TICK_OUTER * math.cos(a), BASE_TICK_OUTER * math.sin(a), BASE_PLANE_Z),
    )
    for a in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5)
)
_EQUILIBRIA_3D: tuple[tuple[float, float, float], ...] = (
    (_EQ_XY, _EQ_XY, _EQ_Z),
    (-_EQ_XY, -_EQ_XY, _EQ_Z),
)


def _compute_norm_bounds() -> tuple[float, float, float]:
    """Wyznacza ciasną obwiednię rzutowania dla całego obrotu i kołysania kamery."""
    sample_pts: list[tuple[float, float, float]] = []
    for i in range(36):
        ang = (i / 36.0) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        sample_pts.append((BASE_TICK_OUTER * ca, BASE_TICK_OUTER * sa, BASE_PLANE_Z))
        sample_pts.append((25.5 * ca, 25.5 * sa, 45.8))

    nx_max = 0.0
    ny_min = 999.0
    ny_max = -999.0
    for pitch in (PITCH_BASE - PITCH_SWAY, PITCH_BASE, PITCH_BASE + PITCH_SWAY):
        cp, sp = math.cos(pitch), math.sin(pitch)
        for yd in range(0, 360, 15):
            ang = math.radians(yd)
            cyaw, syaw = math.cos(ang), math.sin(ang)
            for wx, wy, wz in sample_pts:
                dz = wz - CENTER_Z
                rx = wx * cyaw - wy * syaw
                ry = wx * syaw + wy * cyaw
                cam_y = dz * cp + ry * sp
                cam_z = ry * cp - dz * sp + CAM_DIST
                persp = CAM_DIST / max(22.0, cam_z)
                nx = rx * persp
                ny = -cam_y * persp
                if abs(nx) > nx_max:
                    nx_max = abs(nx)
                if ny < ny_min:
                    ny_min = ny
                if ny > ny_max:
                    ny_max = ny

    return nx_max + 0.6, ny_min - 0.6, ny_max + 0.6


_NORM_X_MAX, _NORM_Y_MIN, _NORM_Y_MAX = _compute_norm_bounds()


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


def _rk4_step(x: float, y: float, z: float, dt: float) -> tuple[float, float, float]:
    """Pojedynczy krok całkowania Rungego-Kutty 4. rzędu dla układu Lorenza."""
    k1x = SIGMA * (y - x)
    k1y = x * (RHO - z) - y
    k1z = x * y - BETA * z

    half = 0.5 * dt
    x2 = x + half * k1x
    y2 = y + half * k1y
    z2 = z + half * k1z
    k2x = SIGMA * (y2 - x2)
    k2y = x2 * (RHO - z2) - y2
    k2z = x2 * y2 - BETA * z2

    x3 = x + half * k2x
    y3 = y + half * k2y
    z3 = z + half * k2z
    k3x = SIGMA * (y3 - x3)
    k3y = x3 * (RHO - z3) - y3
    k3z = x3 * y3 - BETA * z3

    x4 = x + dt * k3x
    y4 = y + dt * k3y
    z4 = z + dt * k3z
    k4x = SIGMA * (y4 - x4)
    k4y = x4 * (RHO - z4) - y4
    k4z = x4 * y4 - BETA * z4

    sixth = dt / 6.0
    return (
        x + sixth * (k1x + 2.0 * k2x + 2.0 * k3x + k4x),
        y + sixth * (k1y + 2.0 * k2y + 2.0 * k3y + k4y),
        z + sixth * (k1z + 2.0 * k2z + 2.0 * k3z + k4z),
    )


def _init_trajectories() -> tuple[
    deque[tuple[float, float, float]],
    deque[tuple[float, float, float]],
]:
    """Rozgrzewa atraktor do stabilnej postaci motyla i wypełnia bufory śladu."""
    px = random.uniform(-1.5, 1.5)
    if abs(px) < 0.25:
        px = 0.85
    py = random.uniform(-1.5, 1.5)
    pz = random.uniform(18.0, 26.0)

    # Rozbieg poza fazę przejściową
    for _ in range(1100):
        px, py, pz = _rk4_step(px, py, pz, SIM_DT)

    # Drugi punkt startowy tuż obok pokazuje wrażliwość układu na warunki początkowe
    tx = px + 0.08
    ty = py - 0.05
    tz = pz + 0.04

    primary: deque[tuple[float, float, float]] = deque(maxlen=_TOTAL_POINTS)
    twin: deque[tuple[float, float, float]] = deque(maxlen=_TWIN_POINTS)

    lead = max(0, _TOTAL_POINTS - _TWIN_POINTS)
    for i in range(_TOTAL_POINTS):
        px, py, pz = _rk4_step(px, py, pz, SIM_DT)
        primary.append((px, py, pz))
        if i >= lead:
            tx, ty, tz = _rk4_step(tx, ty, tz, SIM_DT)
            twin.append((tx, ty, tz))

    return primary, twin


def run_attractor() -> None:
    ui_family = _pick_ui_font()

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

    primary_hist, twin_hist = _init_trajectories()
    primary_ids: list[int] = []
    twin_ids: list[int] = []
    primary_lvls: list[int] = [-1] * BAND_COUNT
    twin_lvls: list[int] = [-1] * TWIN_BAND_COUNT
    ring_tick_ids: list[int] = []
    eq_line_ids: list[tuple[int, int]] = []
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
        "cy": 500.0,
        "px_scale": 14.0,
        "geom_scale": 1.0,
        "thin_width": 1,
        "sim_acc": 0.0,
        "anim_t": 0.0,
        "yaw": random.uniform(0.0, math.tau),
        "fade_t": 0.0,
        "aux_lvl": -1,
        "ring_id": None,
        "drop_id": None,
        "drop_dot_id": None,
        "twin_head_id": None,
        "head_halo_id": None,
        "head_core_id": None,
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
        primary_ids.clear()
        twin_ids.clear()
        ring_tick_ids.clear()
        eq_line_ids.clear()
        for i in range(BAND_COUNT):
            primary_lvls[i] = -1
        for i in range(TWIN_BAND_COUNT):
            twin_lvls[i] = -1

        geom_scale = max(0.62, min(2.05, sh / 1080.0))
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        lead_w = 2 if sh <= 1440.0 else 3

        top_reserve = max(42.0, sh * 0.065)
        bottom_reserve = (
            max(108.0, sh * 0.145)
            if (SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom")
            else top_reserve
        )
        avail_h = max(180.0, sh - top_reserve - bottom_reserve)
        avail_w = max(240.0, sw * 0.86)
        span_y = _NORM_Y_MAX - _NORM_Y_MIN
        mid_y_offset = (_NORM_Y_MAX + _NORM_Y_MIN) * 0.5
        px_scale = min(avail_w / (2.0 * _NORM_X_MAX), avail_h / span_y)
        cx = sw * 0.5
        cy = top_reserve + avail_h * 0.5 - mid_y_offset * px_scale

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = cx
        state["cy"] = cy
        state["px_scale"] = px_scale
        state["geom_scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["aux_lvl"] = -1
        state["brand_visible"] = False
        state["brand_last_level"] = -1

        create_line = canvas.create_line
        create_oval = canvas.create_oval

        # 1. Pierścień odniesienia 3D i 4 znaczniki na płaszczyźnie podstawy
        if SHOW_BASE_RING:
            state["ring_id"] = create_line(
                0, 0, 1, 0,
                fill=COL_RING,
                width=thin_w,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            for _ in range(4):
                ring_tick_ids.append(
                    create_line(0, 0, 1, 0, fill=COL_RING, width=thin_w, capstyle=tk.ROUND)
                )
        else:
            state["ring_id"] = None

        # 2. Punkty równowagi C+ i C- jako subtelne krzyżyki odniesienia
        if SHOW_EQUILIBRIA:
            for _ in range(2):
                eq_line_ids.append(
                    (
                        create_line(0, 0, 1, 0, fill=COL_EQ, width=thin_w),
                        create_line(0, 0, 1, 0, fill=COL_EQ, width=thin_w),
                    )
                )

        # 3. Druga trajektoria w głębi (kontrast chaosu deterministycznego)
        if SHOW_TWIN:
            for _ in range(TWIN_BAND_COUNT):
                twin_ids.append(
                    create_line(
                        0, 0, 1, 0,
                        fill=BG_COLOR,
                        width=thin_w,
                        capstyle=tk.ROUND,
                        joinstyle=tk.ROUND,
                    )
                )
            state["twin_head_id"] = create_oval(0, 0, 1, 1, fill=COL_TWIN_HEAD, outline="")
        else:
            state["twin_head_id"] = None

        # 4. Cienka pionowa linia rzutu głowicy na płaszczyznę bazową
        if SHOW_DROP_LINE:
            state["drop_id"] = create_line(
                0, 0, 1, 0,
                fill=COL_DROP,
                width=thin_w,
                dash=(2, 5),
            )
            state["drop_dot_id"] = create_oval(0, 0, 1, 1, fill=COL_DROP, outline="")
        else:
            state["drop_id"] = None
            state["drop_dot_id"] = None

        # 5. Główna wstęga atraktora (najświeższe pasma nieco grubsze dla wrażenia głębi)
        lead_start = max(0, BAND_COUNT - LEAD_BANDS)
        for b in range(BAND_COUNT):
            primary_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=lead_w if b >= lead_start else thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        # 6. Świecąca głowica punktu fazowego
        state["head_halo_id"] = create_oval(
            0, 0, 1, 1, fill="", outline=COL_HEAD_HALO, width=thin_w
        )
        state["head_core_id"] = create_oval(
            0, 0, 1, 1, fill=COL_HEAD_CORE, outline=""
        )

        # 7. Warstwa najwyższa: rytmiczny znak wodny Kajotte Studio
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

    def _render_scene(dt: float, t: float) -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        px_scale = float(state["px_scale"])
        geom_scale = float(state["geom_scale"])
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        sin = math.sin
        cos = math.cos

        # Postęp symulacji RK4 w stałych krokach czasu
        if dt > 0.0:
            sim_acc = float(state["sim_acc"]) + dt * SIM_SPEED
            steps = int(sim_acc // SIM_DT)
            if steps > 12:
                steps = 12
                sim_acc = 0.0
            else:
                sim_acc -= steps * SIM_DT
            state["sim_acc"] = sim_acc

            if steps > 0:
                px, py, pz = primary_hist[-1]
                if SHOW_TWIN:
                    tx, ty, tz = twin_hist[-1]
                for _ in range(steps):
                    px, py, pz = _rk4_step(px, py, pz, SIM_DT)
                    primary_hist.append((px, py, pz))
                    if SHOW_TWIN:
                        tx, ty, tz = _rk4_step(tx, ty, tz, SIM_DT)
                        twin_hist.append((tx, ty, tz))

            state["yaw"] = (float(state["yaw"]) + dt * YAW_SPEED) % math.tau
            state["fade_t"] = min(FADE_IN_SEC, float(state["fade_t"]) + dt)

        fade_prog = (
            1.0
            if FADE_IN_SEC <= 0.0
            else max(0.0, min(1.0, float(state["fade_t"]) / FADE_IN_SEC))
        )
        scene_alpha = 0.5 - 0.5 * cos(fade_prog * math.pi)

        yaw = float(state["yaw"])
        pitch = PITCH_BASE + PITCH_SWAY * sin(t * 0.14)
        cyaw = cos(yaw)
        syaw = sin(yaw)
        cp = cos(pitch)
        sp = sin(pitch)

        def _proj(wx: float, wy: float, wz: float) -> tuple[float, float, float]:
            dz = wz - CENTER_Z
            rx = wx * cyaw - wy * syaw
            ry = wx * syaw + wy * cyaw
            cam_y = dz * cp + ry * sp
            cam_z = ry * cp - dz * sp + CAM_DIST
            persp = CAM_DIST / max(22.0, cam_z)
            return cx + rx * persp * px_scale, cy - cam_y * persp * px_scale, cam_z

        # Aktualizacja kolorów elementów pomocniczych przy wyłanianiu startowym
        aux_lvl = int(round(scene_alpha * 20))
        if aux_lvl != int(state["aux_lvl"]):
            state["aux_lvl"] = aux_lvl
            if state.get("ring_id") is not None:
                itemconfigure(int(state["ring_id"]), fill=RING_LUT[aux_lvl])
            for tid in ring_tick_ids:
                itemconfigure(tid, fill=RING_LUT[aux_lvl])
            for l1, l2 in eq_line_ids:
                itemconfigure(l1, fill=EQ_LUT[aux_lvl])
                itemconfigure(l2, fill=EQ_LUT[aux_lvl])
            if state.get("drop_id") is not None:
                itemconfigure(int(state["drop_id"]), fill=DROP_LUT[aux_lvl])
                itemconfigure(int(state["drop_dot_id"]), fill=DROP_LUT[aux_lvl])
            if state.get("twin_head_id") is not None:
                itemconfigure(int(state["twin_head_id"]), fill=TWIN_HEAD_LUT[aux_lvl])
            itemconfigure(int(state["head_halo_id"]), outline=HALO_LUT[aux_lvl])
            itemconfigure(int(state["head_core_id"]), fill=CORE_LUT[aux_lvl])

        # 1. Pierścień podstawy 3D i 4 znaczniki kierunkowe
        ring_id = state.get("ring_id")
        if ring_id is not None:
            flat_ring: list[float] = []
            for wx, wy, wz in _BASE_RING_3D:
                sx, sy, _ = _proj(wx, wy, wz)
                flat_ring.append(sx)
                flat_ring.append(sy)
            coords(int(ring_id), *flat_ring)
            for idx, (p0, p1) in enumerate(_RING_TICKS_3D):
                x0, y0, _ = _proj(*p0)
                x1, y1, _ = _proj(*p1)
                coords(ring_tick_ids[idx], x0, y0, x1, y1)

        # 2. Punkty równowagi C+ i C-
        if eq_line_ids:
            arm = max(4.0, 5.5 * geom_scale)
            for idx, (ex, ey, ez) in enumerate(_EQUILIBRIA_3D):
                sx, sy, cam_z = _proj(ex, ey, ez)
                a = arm * (CAM_DIST / max(30.0, cam_z))
                l1, l2 = eq_line_ids[idx]
                coords(l1, sx - a, sy, sx + a, sy)
                coords(l2, sx, sy - a, sx, sy + a)

        # 3. Druga trajektoria w tle
        if SHOW_TWIN and twin_ids:
            twin_pts = list(twin_hist)
            for b in range(TWIN_BAND_COUNT):
                s_idx = b * TWIN_SEGS_PER_BAND
                e_idx = s_idx + TWIN_SEGS_PER_BAND + 1
                flat: list[float] = []
                z_sum = 0.0
                for wx, wy, wz in twin_pts[s_idx:e_idx]:
                    sx, sy, cz_cam = _proj(wx, wy, wz)
                    flat.append(sx)
                    flat.append(sy)
                    z_sum += cz_cam
                coords(twin_ids[b], *flat)
                z_avg = z_sum / (TWIN_SEGS_PER_BAND + 1)
                depth_norm = max(
                    0.0, min(1.0, (CAM_DIST + _DEPTH_NEAR_SPAN - z_avg) / _DEPTH_FULL_SPAN)
                )
                lvl = int(
                    round(
                        CURVE_LEVELS
                        * scene_alpha
                        * TWIN_AGE_CURVE[b]
                        * (0.45 + 0.55 * depth_norm)
                    )
                )
                if lvl < 0:
                    lvl = 0
                elif lvl > CURVE_LEVELS:
                    lvl = CURVE_LEVELS
                if lvl != twin_lvls[b]:
                    twin_lvls[b] = lvl
                    itemconfigure(twin_ids[b], fill=TWIN_LUTS[b][lvl])

            tx, ty, tz = twin_pts[-1]
            tsx, tsy, tcam_z = _proj(tx, ty, tz)
            tr = max(1.6, 2.3 * geom_scale * (CAM_DIST / max(30.0, tcam_z)))
            coords(int(state["twin_head_id"]), tsx - tr, tsy - tr, tsx + tr, tsy + tr)

        # 4. Rzutacja głównej wstęgi Lorenza w pasmach
        p_pts = list(primary_hist)
        for b in range(BAND_COUNT):
            s_idx = b * SEGS_PER_BAND
            e_idx = s_idx + SEGS_PER_BAND + 1
            flat_p: list[float] = []
            z_sum = 0.0
            for wx, wy, wz in p_pts[s_idx:e_idx]:
                sx, sy, cz_cam = _proj(wx, wy, wz)
                flat_p.append(sx)
                flat_p.append(sy)
                z_sum += cz_cam
            coords(primary_ids[b], *flat_p)
            z_avg = z_sum / (SEGS_PER_BAND + 1)
            depth_norm = max(
                0.0, min(1.0, (CAM_DIST + _DEPTH_NEAR_SPAN - z_avg) / _DEPTH_FULL_SPAN)
            )
            lvl = int(
                round(
                    CURVE_LEVELS
                    * scene_alpha
                    * PRIMARY_AGE_CURVE[b]
                    * (0.42 + 0.58 * depth_norm)
                )
            )
            if lvl < 0:
                lvl = 0
            elif lvl > CURVE_LEVELS:
                lvl = CURVE_LEVELS
            if lvl != primary_lvls[b]:
                primary_lvls[b] = lvl
                itemconfigure(primary_ids[b], fill=PRIMARY_LUTS[b][lvl])

        # 5. Głowica punktu fazowego i rzut pionowy na płaszczyznę podstawy
        hx, hy, hz = p_pts[-1]
        hsx, hsy, hcam_z = _proj(hx, hy, hz)
        persp_h = CAM_DIST / max(30.0, hcam_z)
        if state.get("drop_id") is not None:
            dsx, dsy, dcam_z = _proj(hx, hy, BASE_PLANE_Z)
            coords(int(state["drop_id"]), hsx, hsy, dsx, dsy)
            dr = max(1.6, 2.2 * geom_scale * (CAM_DIST / max(30.0, dcam_z)))
            coords(int(state["drop_dot_id"]), dsx - dr, dsy - dr, dsx + dr, dsy + dr)

        halo_r = max(5.2, 7.6 * geom_scale * persp_h)
        core_r = max(2.2, 3.2 * geom_scale * persp_h)
        coords(int(state["head_halo_id"]), hsx - halo_r, hsy - halo_r, hsx + halo_r, hsy + halo_r)
        coords(int(state["head_core_id"]), hsx - core_r, hsy - core_r, hsx + core_r, hsy + core_r)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _build_scene(sw, sh)
        _render_scene(0.0, float(state["anim_t"]))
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
        _render_scene(0.0, float(state["anim_t"]))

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
        dt = min(0.06, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        anim_t = float(state["anim_t"]) + dt
        state["anim_t"] = anim_t
        _render_scene(dt, anim_t)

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
    run_attractor()