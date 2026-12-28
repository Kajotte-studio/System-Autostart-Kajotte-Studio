#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Spirograph Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Spirograf — progresywnie kreślone hipotrochoidy i epitrochoidy z mechanizmem cyrkla.
EN: Spirograph — progressively traced hypotrochoids and epitrochoids with drafting rig.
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
FRAME_MS = 20
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety: "aqua" (Kajotte Studio) | "ice" | "amber" | "mono"
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, object]] = {
    "aqua": {
        "hue_low": 0.428,
        "hue_high": 0.498,
        "sat": 0.72,
        "reticle": (18, 48, 44),
        "rig_fixed": (38, 102, 92),
        "rig_roll": (62, 168, 148),
        "rig_arm": (118, 224, 200),
        "pen_halo": (82, 228, 198),
        "pen_core": (224, 255, 248),
        "brand": (92, 236, 204),
    },
    "ice": {
        "hue_low": 0.535,
        "hue_high": 0.602,
        "sat": 0.60,
        "reticle": (18, 36, 52),
        "rig_fixed": (42, 86, 122),
        "rig_roll": (72, 140, 196),
        "rig_arm": (132, 196, 240),
        "pen_halo": (112, 188, 242),
        "pen_core": (232, 246, 255),
        "brand": (132, 204, 240),
    },
    "amber": {
        "hue_low": 0.068,
        "hue_high": 0.120,
        "sat": 0.76,
        "reticle": (44, 30, 14),
        "rig_fixed": (98, 66, 28),
        "rig_roll": (162, 110, 44),
        "rig_arm": (228, 164, 68),
        "pen_halo": (238, 174, 72),
        "pen_core": (255, 242, 212),
        "brand": (244, 174, 72),
    },
    "mono": {
        "hue_low": 0.55,
        "hue_high": 0.55,
        "sat": 0.04,
        "reticle": (26, 28, 30),
        "rig_fixed": (58, 62, 68),
        "rig_roll": (106, 112, 118),
        "rig_arm": (176, 182, 188),
        "pen_halo": (186, 192, 200),
        "pen_core": (244, 246, 248),
        "brand": (204, 212, 222),
    },
}

# Wygląd krzywej i tempo cyklu / Curve rendering and lifecycle timing
BAND_COUNT = 64              # liczba pasm kolorów (mało obiektów Canvas, płynny fade i połysk)
SEGMENTS_PER_LOBE = 96       # zagęszczenie próbek na każdy płatek rozety
DRAW_BASE_SEC = 9.5          # czas kreślenia dla prostszych figur
DRAW_MAX_SEC = 18.0          # maksymalny czas kreślenia dla gęstych rozet
RIG_FADE_SEC = 0.85          # płynne znikanie mechanizmu po domknięciu krzywej
HOLD_SEC = 6.0               # spokojna ekspozycja ukończonej figury
FADE_OUT_SEC = 2.6           # płynne wygaszanie przed kolejnym wzorem
PAUSE_SEC = 0.9              # krótka cisza czerni między figurami

SHUFFLE_PRESETS = True       # losowa kolejność bez powtórzenia tej samej figury z rzędu
SHOW_RETICLE = True          # subtelny pierścień odniesienia i krótki krzyż środka
SHOW_MECHANISM = True        # widoczny cyrkiel: koło stałe, toczące się i ramię pisaka
SHOW_ECHO_PASS = True        # druga, delikatniejsza warstwa harmoniczna w wybranych figurach
ECHO_ALPHA = 0.38            # względna jasność wewnętrznej warstwy harmonicznej
HOLD_SHIMMER = True          # łagodna fala światła sunąca po ukończonej rozecie

# Zestaw harmonijnych wzorów: (mode, R, r, d_ratio, echo_scale, echo_rot_deg)
PRESETS: tuple[tuple[str, int, int, float, float, float], ...] = (
    ("hypo", 12, 5, 0.88, 0.62, 15.0),
    ("hypo", 13, 5, 0.86, 0.00, 0.0),
    ("hypo", 24, 7, 0.84, 0.00, 0.0),
    ("hypo", 17, 6, 1.12, 0.00, 0.0),
    ("hypo", 11, 4, 0.90, 0.56, 16.4),
    ("hypo", 19, 7, 0.82, 0.00, 0.0),
    ("epi", 9, 4, 0.85, 0.68, 20.0),
    ("hypo", 23, 9, 0.80, 0.00, 0.0),
    ("epi", 15, 4, 0.78, 0.00, 0.0),
    ("hypo", 21, 8, 0.90, 0.00, 0.0),
    ("hypo", 16, 5, 1.18, 0.00, 0.0),
    ("epi", 14, 5, 0.82, 0.00, 0.0),
)

CURVE_LEVELS = 40
RIG_LEVELS = 24
BRIGHTNESS_LEVELS = 64

# Animowany znak wodny Kajotte Studio (rytm 1.6 -> 2.6 -> 4.2 -> 3.2 -> 5.5 s)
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
_RETICLE_RGB: tuple[int, int, int] = _PAL["reticle"]      # type: ignore[assignment]
_RIG_FIXED_RGB: tuple[int, int, int] = _PAL["rig_fixed"]  # type: ignore[assignment]
_RIG_ROLL_RGB: tuple[int, int, int] = _PAL["rig_roll"]    # type: ignore[assignment]
_RIG_ARM_RGB: tuple[int, int, int] = _PAL["rig_arm"]      # type: ignore[assignment]
_PEN_HALO_RGB: tuple[int, int, int] = _PAL["pen_halo"]    # type: ignore[assignment]
_PEN_CORE_RGB: tuple[int, int, int] = _PAL["pen_core"]    # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]          # type: ignore[assignment]

COL_RETICLE = _rgb_hex(_RETICLE_RGB)

# Tablice jasności dla każdego pasma krzywej (okresowy przebieg barwy bez szwu)
BAND_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(
        _blend_rgb(
            _hsv_rgb(
                _HUE_LOW + (_HUE_HIGH - _HUE_LOW) * (0.5 - 0.5 * math.cos((b / BAND_COUNT) * math.tau)),
                _BASE_SAT * (0.96 - 0.34 * max(0.0, (lvl / CURVE_LEVELS) - 0.65) / 0.35),
                0.88,
            ),
            _BG_RGB,
            lvl / CURVE_LEVELS,
        )
        for lvl in range(CURVE_LEVELS + 1)
    )
    for b in range(BAND_COUNT)
)

RIG_FIXED_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RIG_FIXED_RGB, _BG_RGB, i / RIG_LEVELS) for i in range(RIG_LEVELS + 1)
)
RIG_ROLL_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RIG_ROLL_RGB, _BG_RGB, i / RIG_LEVELS) for i in range(RIG_LEVELS + 1)
)
RIG_ARM_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RIG_ARM_RGB, _BG_RGB, i / RIG_LEVELS) for i in range(RIG_LEVELS + 1)
)
PEN_HALO_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PEN_HALO_RGB, _BG_RGB, 0.72 * (i / RIG_LEVELS)) for i in range(RIG_LEVELS + 1)
)
PEN_CORE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PEN_CORE_RGB, _BG_RGB, i / RIG_LEVELS) for i in range(RIG_LEVELS + 1)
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


def _compute_pattern_points(
    preset: tuple[str, int, int, float, float, float],
    cx: float,
    cy: float,
    safe_radius: float,
    rot_rad: float,
) -> dict[str, object]:
    """Wyznacza współrzędne pasm głównej krzywej, echa i wymiary mechanizmu."""
    mode, big_r, small_r, d_ratio, echo_scale, echo_rot_deg = preset
    gcd_val = math.gcd(big_r, small_r)
    turns = small_r // gcd_val
    lobes = big_r // gcd_val
    d_val = small_r * d_ratio
    theta_max = math.tau * turns

    if mode == "hypo":
        curve_max = abs(big_r - small_r) + d_val
        norm_max = max(float(big_r), curve_max) if SHOW_MECHANISM else curve_max
        k_ratio = (big_r - small_r) / small_r
    else:
        curve_max = big_r + small_r + d_val
        norm_max = max(float(big_r + 2 * small_r), curve_max) if SHOW_MECHANISM else curve_max
        k_ratio = (big_r + small_r) / small_r

    px_scale = safe_radius / max(1.0, norm_max)
    r_big_px = big_r * px_scale
    r_small_px = small_r * px_scale
    d_px = d_val * px_scale
    diff_px = (big_r - small_r) * px_scale if mode == "hypo" else (big_r + small_r) * px_scale

    target_segs = max(960, min(2240, lobes * SEGMENTS_PER_LOBE))
    segs_per_band = max(14, int(math.ceil(target_segs / BAND_COUNT)))
    total_segs = BAND_COUNT * segs_per_band

    cos_rot = math.cos(rot_rad)
    sin_rot = math.sin(rot_rad)
    use_echo = SHOW_ECHO_PASS and echo_scale > 0.01
    echo_rot_rad = rot_rad + math.radians(echo_rot_deg)
    cos_er = math.cos(echo_rot_rad)
    sin_er = math.sin(echo_rot_rad)
    echo_diff = diff_px * echo_scale
    echo_d = d_px * echo_scale

    primary_pts: list[tuple[float, float]] = []
    echo_pts: list[tuple[float, float]] = []
    cos = math.cos
    sin = math.sin

    for i in range(total_segs + 1):
        th = (i / total_segs) * theta_max
        c_th = cos(th)
        s_th = sin(th)
        c_k = cos(k_ratio * th)
        s_k = sin(k_ratio * th)

        if mode == "hypo":
            ux = diff_px * c_th + d_px * c_k
            uy = diff_px * s_th - d_px * s_k
        else:
            ux = diff_px * c_th - d_px * c_k
            uy = diff_px * s_th - d_px * s_k

        primary_pts.append((cx + ux * cos_rot - uy * sin_rot, cy + ux * sin_rot + uy * cos_rot))

        if use_echo:
            if mode == "hypo":
                ex = echo_diff * c_th + echo_d * c_k
                ey = echo_diff * s_th - echo_d * s_k
            else:
                ex = echo_diff * c_th - echo_d * c_k
                ey = echo_diff * s_th - echo_d * s_k
            echo_pts.append((cx + ex * cos_er - ey * sin_er, cy + ex * sin_er + ey * cos_er))

    # Zakresy punktów dla każdego pasma (końcowy wierzchołek pokrywa się z początkiem kolejnego)
    primary_bands: list[list[float]] = []
    echo_bands: list[list[float]] = []
    for b in range(BAND_COUNT):
        start_idx = b * segs_per_band
        end_idx = start_idx + segs_per_band + 1
        flat_p: list[float] = []
        for x, y in primary_pts[start_idx:end_idx]:
            flat_p.append(x)
            flat_p.append(y)
        primary_bands.append(flat_p)
        if use_echo:
            flat_e: list[float] = []
            for x, y in echo_pts[start_idx:end_idx]:
                flat_e.append(x)
                flat_e.append(y)
            echo_bands.append(flat_e)

    draw_sec = max(DRAW_BASE_SEC, min(DRAW_MAX_SEC, 6.2 + turns * 1.45))

    return {
        "mode": mode,
        "turns": turns,
        "theta_max": theta_max,
        "k_ratio": k_ratio,
        "r_big_px": r_big_px,
        "r_small_px": r_small_px,
        "diff_px": diff_px,
        "d_px": d_px,
        "cos_rot": cos_rot,
        "sin_rot": sin_rot,
        "total_segs": total_segs,
        "segs_per_band": segs_per_band,
        "primary_pts": primary_pts,
        "echo_pts": echo_pts,
        "primary_bands": primary_bands,
        "echo_bands": echo_bands,
        "use_echo": use_echo,
        "draw_sec": draw_sec,
        "cx": cx,
        "cy": cy,
    }


def _eval_rig_positions(
    pat: dict[str, object],
    progress: float,
) -> tuple[float, float, float, float]:
    """Zwraca (rcx, rcy, px, py) dla aktualnego postępu kreślenia 0..1."""
    mode = str(pat["mode"])
    th = max(0.0, min(1.0, progress)) * float(pat["theta_max"])
    k_ratio = float(pat["k_ratio"])
    diff_px = float(pat["diff_px"])
    d_px = float(pat["d_px"])
    cos_rot = float(pat["cos_rot"])
    sin_rot = float(pat["sin_rot"])
    cx = float(pat["cx"])
    cy = float(pat["cy"])

    c_th = math.cos(th)
    s_th = math.sin(th)
    ucx = diff_px * c_th
    ucy = diff_px * s_th
    if mode == "hypo":
        upx = ucx + d_px * math.cos(k_ratio * th)
        upy = ucy - d_px * math.sin(k_ratio * th)
    else:
        upx = ucx - d_px * math.cos(k_ratio * th)
        upy = ucy - d_px * math.sin(k_ratio * th)

    rcx = cx + ucx * cos_rot - ucy * sin_rot
    rcy = cy + ucx * sin_rot + ucy * cos_rot
    px = cx + upx * cos_rot - upy * sin_rot
    py = cy + upx * sin_rot + upy * cos_rot
    return rcx, rcy, px, py


def run_spirograph() -> None:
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

    primary_ids: list[int] = []
    echo_ids: list[int] = []
    band_primary_lvls: list[int] = [-1] * BAND_COUNT
    band_echo_lvls: list[int] = [-1] * BAND_COUNT
    preset_bag: list[int] = []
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
        "safe_radius": 380.0,
        "scale": 1.0,
        "thin_width": 1,
        "anim_t": 0.0,
        "phase": "draw",         # "draw" | "hold" | "fade" | "pause"
        "phase_t": 0.0,
        "preset_idx": -1,
        "rot_offset": 0.0,
        "pattern": None,
        "drawn_bands": 0,
        "rig_vis": False,
        "rig_last_lvl": -1,
        "rig_fixed_id": None,
        "rig_roll_id": None,
        "rig_spoke_id": None,
        "rig_arm_id": None,
        "rig_hub_id": None,
        "pen_halo_id": None,
        "pen_core_id": None,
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

    def _next_preset_index() -> int:
        if not SHUFFLE_PRESETS:
            return (int(state["preset_idx"]) + 1) % len(PRESETS)
        if not preset_bag:
            pool = list(range(len(PRESETS)))
            random.shuffle(pool)
            prev = int(state["preset_idx"])
            if len(pool) > 1 and pool[-1] == prev:
                pool[0], pool[-1] = pool[-1], pool[0]
            preset_bag.extend(pool)
        return preset_bag.pop()

    def _pick_next_brand_pos() -> None:
        prev = int(state["brand_pos_idx"])
        choices = [i for i in range(5) if i != prev]
        state["brand_pos_idx"] = random.choice(choices) # nosec B311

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

    def _hide_rig() -> None:
        if not state["rig_vis"]:
            return
        state["rig_vis"] = False
        state["rig_last_lvl"] = 0
        for key in (
            "rig_fixed_id",
            "rig_roll_id",
            "rig_spoke_id",
            "rig_arm_id",
            "rig_hub_id",
            "pen_halo_id",
            "pen_core_id",
        ):
            iid = state.get(key)
            if iid is not None:
                canvas.itemconfigure(int(iid), state="hidden")

    def _hide_all_bands() -> None:
        for b in range(BAND_COUNT):
            if band_primary_lvls[b] != 0:
                canvas.itemconfigure(primary_ids[b], state="hidden")
                band_primary_lvls[b] = 0
            if band_echo_lvls[b] != 0:
                canvas.itemconfigure(echo_ids[b], state="hidden")
                band_echo_lvls[b] = 0
        state["drawn_bands"] = 0

    def _start_pattern(idx: int | None = None, keep_rot: bool = False) -> None:
        _hide_all_bands()
        _hide_rig()
        if idx is None:
            idx = _next_preset_index()
        state["preset_idx"] = idx
        if not keep_rot:
            state["rot_offset"] = (float(state["rot_offset"]) + random.uniform(0.32, 0.95)) % math.tau

        pat = _compute_pattern_points(
            PRESETS[idx],
            float(state["cx"]),
            float(state["cy"]),
            float(state["safe_radius"]),
            float(state["rot_offset"]),
        )
        state["pattern"] = pat
        state["phase"] = "draw"
        state["phase_t"] = 0.0
        state["drawn_bands"] = 0

        # Dopasowanie promienia stałego koła mechanizmu do nowej figury
        fixed_id = state.get("rig_fixed_id")
        if fixed_id is not None:
            cx = float(pat["cx"])
            cy = float(pat["cy"])
            rf = float(pat["r_big_px"])
            canvas.coords(int(fixed_id), cx - rf, cy - rf, cx + rf, cy + rf)

    def _set_rig_level(level: int) -> None:
        lvl = max(0, min(RIG_LEVELS, level))
        if lvl == 0:
            _hide_rig()
            return
        if lvl == int(state["rig_last_lvl"]) and state["rig_vis"]:
            return
        state["rig_last_lvl"] = lvl
        vis_now = not state["rig_vis"]
        state["rig_vis"] = True
        opts_extra = {"state": "normal"} if vis_now else {}

        for key, lut, prop in (
            ("rig_fixed_id", RIG_FIXED_LUT, "outline"),
            ("rig_roll_id", RIG_ROLL_LUT, "outline"),
            ("rig_spoke_id", RIG_FIXED_LUT, "fill"),
            ("rig_arm_id", RIG_ARM_LUT, "fill"),
            ("rig_hub_id", RIG_ARM_LUT, "fill"),
            ("pen_halo_id", PEN_HALO_LUT, "outline"),
            ("pen_core_id", PEN_CORE_LUT, "fill"),
        ):
            iid = state.get(key)
            if iid is not None:
                canvas.itemconfigure(int(iid), **{prop: lut[lvl], **opts_extra})

    def _update_rig_geometry(pat: dict[str, object], progress: float) -> None:
        if state.get("pen_core_id") is None:
            return
        rcx, rcy, px, py = _eval_rig_positions(pat, progress)
        cx = float(pat["cx"])
        cy = float(pat["cy"])
        r_roll = float(pat["r_small_px"])
        geom_scale = float(state["scale"])

        if state.get("rig_roll_id") is not None:
            canvas.coords(
                int(state["rig_roll_id"]),
                rcx - r_roll,
                rcy - r_roll,
                rcx + r_roll,
                rcy + r_roll,
            )
        if state.get("rig_spoke_id") is not None:
            canvas.coords(int(state["rig_spoke_id"]), cx, cy, rcx, rcy)
        if state.get("rig_arm_id") is not None:
            canvas.coords(int(state["rig_arm_id"]), rcx, rcy, px, py)
        if state.get("rig_hub_id") is not None:
            hr = max(1.8, 2.5 * geom_scale)
            canvas.coords(int(state["rig_hub_id"]), rcx - hr, rcy - hr, rcx + hr, rcy + hr)

        halo_r = max(5.5, 7.6 * geom_scale)
        core_r = max(2.2, 3.1 * geom_scale)
        canvas.coords(int(state["pen_halo_id"]), px - halo_r, py - halo_r, px + halo_r, py + halo_r)
        canvas.coords(int(state["pen_core_id"]), px - core_r, py - core_r, px + core_r, py + core_r)

    def _set_band_level(
        item_id: int,
        last_lvls: list[int],
        band_idx: int,
        lvl: int,
    ) -> None:
        clamped = max(0, min(CURVE_LEVELS, lvl))
        prev = last_lvls[band_idx]
        if clamped == 0:
            if prev != 0:
                canvas.itemconfigure(item_id, state="hidden")
                last_lvls[band_idx] = 0
            return
        if prev <= 0:
            canvas.itemconfigure(item_id, fill=BAND_LUTS[band_idx][clamped], state="normal")
        elif prev != clamped:
            canvas.itemconfigure(item_id, fill=BAND_LUTS[band_idx][clamped])
        last_lvls[band_idx] = clamped

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        primary_ids.clear()
        echo_ids.clear()
        for b in range(BAND_COUNT):
            band_primary_lvls[b] = 0
            band_echo_lvls[b] = 0

        geom_scale = max(0.62, min(2.05, sh / 1080.0))
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        top_reserve = max(44.0, sh * 0.06)
        bottom_reserve = (
            max(96.0, sh * 0.14)
            if (SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom")
            else max(44.0, sh * 0.06)
        )
        avail_h = max(180.0, sh - top_reserve - bottom_reserve)
        cx = sw * 0.5
        cy = top_reserve + avail_h * 0.5
        safe_radius = min(sw * 0.42, avail_h * 0.46)

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = cx
        state["cy"] = cy
        state["safe_radius"] = safe_radius
        state["scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["rig_vis"] = False
        state["rig_last_lvl"] = -1
        state["brand_visible"] = False
        state["brand_last_level"] = -1

        create_line = canvas.create_line
        create_oval = canvas.create_oval

        # 1. Warstwa odniesienia: subtelny pierścień i drobny krzyż środka
        if SHOW_RETICLE:
            outer_r = safe_radius * 1.035
            create_oval(
                cx - outer_r,
                cy - outer_r,
                cx + outer_r,
                cy + outer_r,
                fill="",
                outline=COL_RETICLE,
                width=thin_w,
            )
            tick_len = max(5.0, 8.0 * geom_scale)
            create_line(cx - tick_len, cy, cx + tick_len, cy, fill=COL_RETICLE, width=thin_w)
            create_line(cx, cy - tick_len, cx, cy + tick_len, fill=COL_RETICLE, width=thin_w)
            for deg in (0, 90, 180, 270):
                ang = math.radians(deg)
                mx = cx + math.cos(ang) * outer_r
                my = cy + math.sin(ang) * outer_r
                mx2 = cx + math.cos(ang) * (outer_r + tick_len * 0.65)
                my2 = cy + math.sin(ang) * (outer_r + tick_len * 0.65)
                create_line(mx, my, mx2, my2, fill=COL_RETICLE, width=thin_w)

        # 2. Pasma warstwy harmonicznej (echo) pod główną krzywą
        for _ in range(BAND_COUNT):
            echo_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                    state="hidden",
                )
            )

        # 3. Pasma głównej krzywej spirografu
        for _ in range(BAND_COUNT):
            primary_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                    state="hidden",
                )
            )

        # 4. Mechanizm cyrkla i głowica pisaka
        if SHOW_MECHANISM:
            state["rig_fixed_id"] = create_oval(
                0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, dash=(4, 6), state="hidden"
            )
            state["rig_roll_id"] = create_oval(
                0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, state="hidden"
            )
            state["rig_spoke_id"] = create_line(
                0, 0, 1, 0, fill=BG_COLOR, width=thin_w, dash=(2, 5), state="hidden"
            )
            state["rig_arm_id"] = create_line(
                0, 0, 1, 0, fill=BG_COLOR, width=thin_w, capstyle=tk.ROUND, state="hidden"
            )
            state["rig_hub_id"] = create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden")
        else:
            state["rig_fixed_id"] = None
            state["rig_roll_id"] = None
            state["rig_spoke_id"] = None
            state["rig_arm_id"] = None
            state["rig_hub_id"] = None

        state["pen_halo_id"] = create_oval(
            0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, state="hidden"
        )
        state["pen_core_id"] = create_oval(
            0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden"
        )

        # 5. Warstwa najwyższa: rytmiczny znak wodny Kajotte Studio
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

        # Zachowujemy bieżący wzór po zmianie rozmiaru okna, albo losujemy pierwszy na starcie
        cur_idx = int(state["preset_idx"])
        _start_pattern(idx=cur_idx if cur_idx >= 0 else None, keep_rot=(cur_idx >= 0))

    def _render_draw_phase(pat: dict[str, object], progress: float) -> None:
        total_segs = int(pat["total_segs"])
        segs_per_band = int(pat["segs_per_band"])
        primary_pts: list[tuple[float, float]] = pat["primary_pts"]      # type: ignore[assignment]
        echo_pts: list[tuple[float, float]] = pat["echo_pts"]            # type: ignore[assignment]
        primary_bands: list[list[float]] = pat["primary_bands"]          # type: ignore[assignment]
        echo_bands: list[list[float]] = pat["echo_bands"]                # type: ignore[assignment]
        use_echo = bool(pat["use_echo"])

        seg_pos = max(0.0, min(float(total_segs), progress * total_segs))
        full_bands = min(BAND_COUNT, int(seg_pos // segs_per_band))
        prev_full = int(state["drawn_bands"])

        # Dopełniamy w pełni ukończone pasma (każde pasmo dotykane raz)
        for b in range(prev_full, full_bands):
            canvas.coords(primary_ids[b], *primary_bands[b])
            _set_band_level(primary_ids[b], band_primary_lvls, b, int(round(CURVE_LEVELS * 0.78)))
            if use_echo:
                canvas.coords(echo_ids[b], *echo_bands[b])
                _set_band_level(
                    echo_ids[b],
                    band_echo_lvls,
                    b,
                    max(1, int(round(CURVE_LEVELS * 0.78 * ECHO_ALPHA))),
                )
        state["drawn_bands"] = full_bands

        # Subtelny ślad gasnący od głowicy ku starszym pasmom
        for b in range(full_bands):
            dist_from_head = full_bands - b
            trail_boost = 0.22 * math.exp(-(dist_from_head * 0.14))
            p_lvl = int(round(CURVE_LEVELS * min(1.0, 0.72 + trail_boost)))
            _set_band_level(primary_ids[b], band_primary_lvls, b, p_lvl)
            if use_echo:
                e_lvl = max(1, int(round(p_lvl * ECHO_ALPHA)))
                _set_band_level(echo_ids[b], band_echo_lvls, b, e_lvl)

        # Aktywne, właśnie kreślone pasmo
        if full_bands < BAND_COUNT:
            start_i = full_bands * segs_per_band
            local_seg = seg_pos - start_i
            whole_local = int(local_seg)
            frac = local_seg - whole_local
            end_i = start_i + whole_local

            flat_p: list[float] = []
            for x, y in primary_pts[start_i : end_i + 1]:
                flat_p.append(x)
                flat_p.append(y)
            if end_i < total_segs and (frac > 1e-4 or len(flat_p) < 4):
                x0, y0 = primary_pts[end_i]
                x1, y1 = primary_pts[end_i + 1]
                flat_p.append(x0 + (x1 - x0) * frac)
                flat_p.append(y0 + (y1 - y0) * frac)
            if len(flat_p) >= 4:
                canvas.coords(primary_ids[full_bands], *flat_p)
                _set_band_level(primary_ids[full_bands], band_primary_lvls, full_bands, CURVE_LEVELS)

            if use_echo:
                flat_e: list[float] = []
                for x, y in echo_pts[start_i : end_i + 1]:
                    flat_e.append(x)
                    flat_e.append(y)
                if end_i < total_segs and (frac > 1e-4 or len(flat_e) < 4):
                    x0, y0 = echo_pts[end_i]
                    x1, y1 = echo_pts[end_i + 1]
                    flat_e.append(x0 + (x1 - x0) * frac)
                    flat_e.append(y0 + (y1 - y0) * frac)
                if len(flat_e) >= 4:
                    canvas.coords(echo_ids[full_bands], *flat_e)
                    _set_band_level(
                        echo_ids[full_bands],
                        band_echo_lvls,
                        full_bands,
                        max(1, int(round(CURVE_LEVELS * ECHO_ALPHA * 1.15))),
                    )

        # Mechanizm cyrkla i głowica pisaka
        fade_in = min(1.0, progress / 0.04) if progress < 0.04 else 1.0
        _update_rig_geometry(pat, progress)
        _set_rig_level(int(round(fade_in * RIG_LEVELS)))

    def _update_frame(dt: float, t: float) -> None:
        pat = state.get("pattern")
        if pat is None:
            return
        pat_dict: dict[str, object] = pat  # type: ignore[assignment]
        phase = str(state["phase"])
        phase_t = float(state["phase_t"]) + dt
        state["phase_t"] = phase_t
        use_echo = bool(pat_dict["use_echo"])

        if phase == "draw":
            draw_sec = float(pat_dict["draw_sec"])
            prog = phase_t / max(1.0, draw_sec)
            if prog >= 1.0:
                _render_draw_phase(pat_dict, 1.0)
                state["phase"] = "hold"
                state["phase_t"] = 0.0
            else:
                # Bardzo delikatne przyspieszenie i wyhamowanie ruchu pisaka
                eased = 0.88 * prog + 0.12 * (0.5 - 0.5 * math.cos(prog * math.pi))
                _render_draw_phase(pat_dict, eased)
        elif phase == "hold":
            # Płynne zgaszenie mechanizmu cyrkla po domknięciu rozety
            if state["rig_vis"]:
                if phase_t >= RIG_FADE_SEC:
                    _hide_rig()
                else:
                    rem = 1.0 - (phase_t / max(0.05, RIG_FADE_SEC))
                    _set_rig_level(int(round((0.5 - 0.5 * math.cos(rem * math.pi)) * RIG_LEVELS)))

            if HOLD_SHIMMER:
                for b in range(BAND_COUNT):
                    wave = 0.5 + 0.5 * math.sin((b / BAND_COUNT) * math.tau * 2.0 - t * 1.15)
                    lvl = int(round(CURVE_LEVELS * (0.64 + 0.30 * (wave ** 2))))
                    _set_band_level(primary_ids[b], band_primary_lvls, b, lvl)
                    if use_echo:
                        e_wave = 0.5 + 0.5 * math.sin((b / BAND_COUNT) * math.tau * 2.0 + t * 0.95)
                        e_lvl = max(1, int(round(CURVE_LEVELS * ECHO_ALPHA * (0.68 + 0.32 * e_wave))))
                        _set_band_level(echo_ids[b], band_echo_lvls, b, e_lvl)
            else:
                base_lvl = int(round(CURVE_LEVELS * 0.78))
                for b in range(BAND_COUNT):
                    _set_band_level(primary_ids[b], band_primary_lvls, b, base_lvl)
                    if use_echo:
                        _set_band_level(echo_ids[b], band_echo_lvls, b, max(1, int(round(base_lvl * ECHO_ALPHA))))

            if phase_t >= HOLD_SEC:
                state["phase"] = "fade"
                state["phase_t"] = 0.0
        elif phase == "fade":
            _hide_rig()
            prog = phase_t / max(0.2, FADE_OUT_SEC)
            if prog >= 1.0:
                _hide_all_bands()
                state["phase"] = "pause"
                state["phase_t"] = 0.0
            else:
                rem = 0.5 + 0.5 * math.cos(prog * math.pi)
                for b in range(BAND_COUNT):
                    if HOLD_SHIMMER:
                        wave = 0.5 + 0.5 * math.sin((b / BAND_COUNT) * math.tau * 2.0 - t * 1.15)
                        lvl = int(round(CURVE_LEVELS * (0.64 + 0.30 * (wave ** 2)) * rem))
                    else:
                        lvl = int(round(CURVE_LEVELS * 0.78 * rem))
                    _set_band_level(primary_ids[b], band_primary_lvls, b, lvl)
                    if use_echo:
                        if HOLD_SHIMMER:
                            e_wave = 0.5 + 0.5 * math.sin((b / BAND_COUNT) * math.tau * 2.0 + t * 0.95)
                            e_lvl = int(round(CURVE_LEVELS * ECHO_ALPHA * (0.68 + 0.32 * e_wave) * rem))
                        else:
                            e_lvl = int(round(CURVE_LEVELS * 0.78 * ECHO_ALPHA * rem))
                        _set_band_level(echo_ids[b], band_echo_lvls, b, e_lvl)
        else:
            if phase_t >= PAUSE_SEC:
                _start_pattern()

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _build_scene(sw, sh)
        _update_frame(0.0, float(state["anim_t"]))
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
        _update_frame(0.0, float(state["anim_t"]))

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
        _update_frame(dt, anim_t)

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
    run_spirograph()