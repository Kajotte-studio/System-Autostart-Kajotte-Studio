#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Damped Harmonograph Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Tłumiony harmonograf — złożenie czterech oscylatorów gasnących w palecie green aqua.
EN: Damped harmonograph — four decaying harmonic oscillators weaving silk ribbons.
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
        "hue_start": 0.415,
        "hue_end": 0.506,
        "sat": 0.76,
        "ring": (22, 58, 52),
        "origin": (42, 108, 96),
        "arm": (40, 128, 114),
        "pivot": (86, 204, 184),
        "glow": (182, 255, 238),
        "head_halo": (88, 232, 202),
        "head_core": (228, 255, 248),
        "brand": (92, 236, 204),
    },
    "ice": {
        "hue_start": 0.525,
        "hue_end": 0.615,
        "sat": 0.64,
        "ring": (20, 42, 62),
        "origin": (44, 88, 126),
        "arm": (48, 102, 148),
        "pivot": (110, 178, 236),
        "glow": (210, 242, 255),
        "head_halo": (118, 192, 244),
        "head_core": (236, 248, 255),
        "brand": (132, 204, 240),
    },
    "amber": {
        "hue_start": 0.048,
        "hue_end": 0.122,
        "sat": 0.78,
        "ring": (48, 32, 14),
        "origin": (108, 72, 28),
        "arm": (122, 82, 34),
        "pivot": (220, 152, 62),
        "glow": (255, 234, 186),
        "head_halo": (242, 176, 74),
        "head_core": (255, 246, 222),
        "brand": (244, 174, 72),
    },
    "mono": {
        "hue_start": 0.55,
        "hue_end": 0.55,
        "sat": 0.04,
        "ring": (30, 32, 36),
        "origin": (70, 76, 84),
        "arm": (78, 84, 92),
        "pivot": (166, 174, 184),
        "glow": (232, 236, 240),
        "head_halo": (188, 194, 202),
        "head_core": (246, 248, 250),
        "brand": (204, 212, 222),
    },
}

# Geometria i cykl życia figury / Curve resolution and cycle timing
BAND_COUNT = 96              # liczba pasm polilinii (płynny gradient i poświata)
SEGS_PER_BAND = 72           # segmenty w paśmie (razem 6912 gładkich odcinków)
DRAW_DURATION_SEC = 24.0     # czas kreślenia jednej figury
HOLD_DURATION_SEC = 4.8      # czas spokojnej ekspozycji gotowej wstęgi
FADE_OUT_SEC = 2.8           # płynne wygaszanie przed kolejnym wzorem
PAUSE_SEC = 0.5              # krótka pauza między figurami
AFTERGLOW_BANDS = 10.0       # zasięg jasnej poświaty tuż za rysikiem (w pasmach)

SHOW_DIAL = True             # subtelny pierścień odniesienia z 12 podziałkami
SHOW_ARMS = True             # ramiona składowych oscylatorów prowadzące rysik
SHOW_ORIGIN = True           # dyskretny krzyżyk w środku układu współrzędnych
RANDOM_JITTER = True         # delikatna wariacja faz i rozstrojenia w każdym cyklu

CURVE_LEVELS = 40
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

# Klasyczne układy harmoniczne (interwały muzyczne i lekkie rozstrojenia)
# Format: (f1, f2, f3, f4, a1, a2, a3, a4, d1, d2, d3, d4, p1, p2, p3, p4, t_max)
PRESETS: tuple[tuple[float, ...], ...] = (
    # Kwinta 3:2 — jedwabna rozeta o trzech węzłach
    (2.002, 3.001, 2.000, 3.004, 0.56, 0.44, 0.56, 0.44, 0.019, 0.023, 0.021, 0.018, 0.00, math.pi * 0.50, math.pi * 0.50, 0.00, 82.0),
    # Kwarta 4:3 — głęboka plecionka czteropłatkowa
    (3.003, 4.001, 3.000, 4.005, 0.54, 0.46, 0.54, 0.46, 0.020, 0.018, 0.019, 0.023, 0.30, 1.40, 1.85, 0.25, 84.0),
    # Unisono + harmoniczna 3 — płynna wstęga spiralna
    (1.001, 3.004, 1.000, 3.001, 0.62, 0.38, 0.62, 0.38, 0.018, 0.022, 0.019, 0.021, 0.00, math.pi * 0.35, math.pi * 0.50, math.pi * 0.90, 92.0),
    # Tercja wielka 5:4 — gęsta siatka interferencyjna
    (4.002, 5.001, 4.000, 5.004, 0.52, 0.48, 0.52, 0.48, 0.024, 0.021, 0.022, 0.025, 0.15, 1.10, 1.72, 2.65, 80.0),
    # Oktawa + kwinta (1:2:3) — przestrzenna wstęga asymetryczna
    (2.001, 1.003, 2.000, 3.002, 0.55, 0.45, 0.52, 0.48, 0.021, 0.025, 0.022, 0.019, 0.40, 1.20, 1.95, 0.00, 88.0),
    # Splot 2:5 — gwiaździsta figura obrotowa
    (2.003, 5.001, 2.000, 5.004, 0.58, 0.42, 0.58, 0.42, 0.020, 0.022, 0.021, 0.019, 0.20, 0.85, 1.75, 2.40, 84.0),
    # Harmonograf obrotowy 2:2 — przeciwbieżny wir płatków
    (2.000, 2.009, 2.000, 2.009, 0.54, 0.46, 0.54, 0.46, 0.014, 0.017, 0.015, 0.018, 0.00, 0.00, math.pi * 0.50, -math.pi * 0.50, 96.0),
)

_TOTAL_SEGS = BAND_COUNT * SEGS_PER_BAND
_DIAL_STEPS = 96
_TICK_COUNT = 12


def _mix_rgb(
    c0: tuple[int, int, int],
    c1: tuple[int, int, int],
    amount: float,
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, amount))
    return (
        max(0, min(255, int(round(c0[0] + (c1[0] - c0[0]) * t)))),
        max(0, min(255, int(round(c0[1] + (c1[1] - c0[1]) * t)))),
        max(0, min(255, int(round(c0[2] + (c1[2] - c0[2]) * t)))),
    )


def _blend_rgb(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> str:
    r, g, b = _mix_rgb(bg, fg, amount)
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


_BG_RGB = (0, 0, 0)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
_HUE_START = float(_PAL["hue_start"])                     # type: ignore[arg-type]
_HUE_END = float(_PAL["hue_end"])                         # type: ignore[arg-type]
_BASE_SAT = float(_PAL["sat"])                            # type: ignore[arg-type]
_RING_RGB: tuple[int, int, int] = _PAL["ring"]            # type: ignore[assignment]
_ORIGIN_RGB: tuple[int, int, int] = _PAL["origin"]        # type: ignore[assignment]
_ARM_RGB: tuple[int, int, int] = _PAL["arm"]              # type: ignore[assignment]
_PIVOT_RGB: tuple[int, int, int] = _PAL["pivot"]          # type: ignore[assignment]
_GLOW_RGB: tuple[int, int, int] = _PAL["glow"]            # type: ignore[assignment]
_HEAD_HALO_RGB: tuple[int, int, int] = _PAL["head_halo"]  # type: ignore[assignment]
_HEAD_CORE_RGB: tuple[int, int, int] = _PAL["head_core"]  # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]          # type: ignore[assignment]

# Kolory bazowe pasm (od zewnętrznego szmaragdu po świetlistą akwamarynę w środku)
_BAND_BASE_RGB: tuple[tuple[int, int, int], ...] = tuple(
    _hsv_rgb(
        _HUE_START + (_HUE_END - _HUE_START) * (b / max(1, BAND_COUNT - 1)),
        _BASE_SAT * (0.98 - 0.24 * (b / max(1, BAND_COUNT - 1))),
        0.74 + 0.16 * (b / max(1, BAND_COUNT - 1)),
    )
    for b in range(BAND_COUNT)
)

# Tablice jasności: osiadła wstęga jedwabna (settled) i świeży ślad rysika (glow)
BAND_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(_blend_rgb(rgb, _BG_RGB, lvl / CURVE_LEVELS) for lvl in range(CURVE_LEVELS + 1))
    for rgb in _BAND_BASE_RGB
)
GLOW_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(
        _blend_rgb(_mix_rgb(rgb, _GLOW_RGB, 0.58), _BG_RGB, lvl / CURVE_LEVELS)
        for lvl in range(CURVE_LEVELS + 1)
    )
    for rgb in _BAND_BASE_RGB
)

# Delikatne wygaszenie przy samym końcu spirali utrzymuje lekkość w gęstym centrum
BAND_GAIN: tuple[float, ...] = tuple(
    0.72 + 0.16 * math.sin((b / max(1, BAND_COUNT - 1)) * math.pi * 0.85)
    for b in range(BAND_COUNT)
)

AUX_LUT_COUNT = 24
ARM_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_ARM_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
PIVOT_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PIVOT_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
HALO_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_HEAD_HALO_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
CORE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_HEAD_CORE_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
RING_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RING_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
ORIGIN_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_ORIGIN_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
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

_DIAL_UNIT: tuple[tuple[float, float], ...] = tuple(
    (math.cos((i / _DIAL_STEPS) * math.tau), math.sin((i / _DIAL_STEPS) * math.tau))
    for i in range(_DIAL_STEPS + 1)
)
_TICK_UNIT: tuple[tuple[float, float], ...] = tuple(
    (math.cos((i / _TICK_COUNT) * math.tau), math.sin((i / _TICK_COUNT) * math.tau))
    for i in range(_TICK_COUNT)
)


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


def _sample_harmonograph(
    preset_idx: int,
) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """
    Generuje znormalizowane punkty krzywej oraz pierwszej składowej harmonicznej
    (dla mechanicznego ramienia pomocniczego).
    """
    f1, f2, f3, f4, a1, a2, a3, a4, d1, d2, d3, d4, p1, p2, p3, p4, t_max = PRESETS[
        preset_idx % len(PRESETS)
    ]

    if RANDOM_JITTER:
        # Subtelna wariacja sprawia, że ten sam interwał rysuje za każdym razem inny splot
        f1 += random.uniform(-0.0014, 0.0014)
        f2 += random.uniform(-0.0014, 0.0014)
        f3 += random.uniform(-0.0014, 0.0014)
        f4 += random.uniform(-0.0014, 0.0014)
        p1 += random.uniform(-0.22, 0.22)
        p2 += random.uniform(-0.22, 0.22)
        p3 += random.uniform(-0.22, 0.22)
        p4 += random.uniform(-0.22, 0.22)
        rot = random.uniform(0.0, math.tau)
    else:
        rot = 0.0

    c_rot = math.cos(rot)
    s_rot = math.sin(rot)
    sin = math.sin
    exp = math.exp
    dt = t_max / _TOTAL_SEGS

    raw_pts: list[tuple[float, float]] = []
    raw_pri: list[tuple[float, float]] = []
    max_r = 0.0

    for i in range(_TOTAL_SEGS + 1):
        t = i * dt
        x1 = a1 * sin(f1 * t + p1) * exp(-d1 * t)
        y1 = a3 * sin(f3 * t + p3) * exp(-d3 * t)
        x2 = a2 * sin(f2 * t + p2) * exp(-d2 * t)
        y2 = a4 * sin(f4 * t + p4) * exp(-d4 * t)
        xt = x1 + x2
        yt = y1 + y2

        rx = xt * c_rot - yt * s_rot
        ry = xt * s_rot + yt * c_rot
        px = x1 * c_rot - y1 * s_rot
        py = x1 * s_rot + y1 * c_rot

        r = math.hypot(rx, ry)
        if r > max_r:
            max_r = r
        raw_pts.append((rx, ry))
        raw_pri.append((px, py))

    inv_r = 1.0 / max(1e-6, max_r)
    norm_pts = [(x * inv_r, y * inv_r) for x, y in raw_pts]
    norm_pri = [(x * inv_r, y * inv_r) for x, y in raw_pri]
    return norm_pts, norm_pri


def run_harmonograph() -> None:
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

    preset_order = list(range(len(PRESETS)))
    random.shuffle(preset_order)

    band_ids: list[int] = []
    band_keys: list[tuple[int, bool]] = [(-1, False)] * BAND_COUNT
    band_shown: list[bool] = [False] * BAND_COUNT
    dial_tick_ids: list[int] = []
    origin_ids: list[int] = []
    init_brand_t = -max(0.0, BRAND_INIT_DELAY_SEC) if BRAND_CYCLE_SEC > 0.0 else 0.0

    norm_pts: list[tuple[float, float]] = []
    norm_pri: list[tuple[float, float]] = []
    screen_pts: list[tuple[float, float]] = []
    screen_pri: list[tuple[float, float]] = []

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
        "radius": 400.0,
        "geom_scale": 1.0,
        "thin_width": 1,
        "preset_cursor": 0,
        "phase": "draw",       # "draw" | "hold" | "fade" | "pause"
        "phase_t": 0.0,
        "anim_t": 0.0,
        "drawn_bands": -1,
        "last_seg": -1,
        "dial_lvl": -1,
        "arms_lvl": -1,
        "arms_visible": False,
        "ring_id": None,
        "arm1_id": None,
        "arm2_id": None,
        "pivot_id": None,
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

    def _project_current_curve() -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["radius"]) * 0.94
        screen_pts.clear()
        screen_pri.clear()
        screen_pts.extend((cx + x * r, cy - y * r) for x, y in norm_pts)
        screen_pri.extend((cx + x * r, cy - y * r) for x, y in norm_pri)

    def _reset_bands_hidden() -> None:
        itemconfigure = canvas.itemconfigure
        for b, bid in enumerate(band_ids):
            if band_shown[b]:
                band_shown[b] = False
                itemconfigure(bid, state="hidden")
            band_keys[b] = (-1, False)
        state["drawn_bands"] = -1
        state["last_seg"] = -1

    def _load_next_preset() -> None:
        nonlocal norm_pts, norm_pri
        cursor = int(state["preset_cursor"])
        if cursor >= len(preset_order):
            random.shuffle(preset_order)
            cursor = 0
        preset_idx = preset_order[cursor]
        state["preset_cursor"] = cursor + 1
        norm_pts, norm_pri = _sample_harmonograph(preset_idx)
        _project_current_curve()
        _reset_bands_hidden()
        state["phase"] = "draw"
        state["phase_t"] = 0.0

    def _fill_band_coords(band_idx: int, end_seg: int) -> None:
        start_idx = band_idx * SEGS_PER_BAND
        clamped_end = max(start_idx + 1, min(start_idx + SEGS_PER_BAND, end_seg))
        flat: list[float] = []
        for idx in range(start_idx, clamped_end + 1):
            sx, sy = screen_pts[idx]
            flat.append(sx)
            flat.append(sy)
        canvas.coords(band_ids[band_idx], *flat)
        if not band_shown[band_idx]:
            band_shown[band_idx] = True
            canvas.itemconfigure(band_ids[band_idx], state="normal")

    def _set_band_style(band_idx: int, level: int, use_glow: bool) -> None:
        lv = max(0, min(CURVE_LEVELS, level))
        key = (lv, use_glow)
        if band_keys[band_idx] == key:
            return
        band_keys[band_idx] = key
        col = GLOW_LUTS[band_idx][lv] if use_glow else BAND_LUTS[band_idx][lv]
        canvas.itemconfigure(band_ids[band_idx], fill=col)

    def _set_arms_alpha(alpha: float) -> None:
        lvl = max(0, min(AUX_LUT_COUNT, int(round(alpha * AUX_LUT_COUNT))))
        if lvl == int(state["arms_lvl"]):
            return
        state["arms_lvl"] = lvl
        visible = lvl > 0
        itemconfigure = canvas.itemconfigure

        arm1 = state.get("arm1_id")
        arm2 = state.get("arm2_id")
        pivot = state.get("pivot_id")
        halo = state.get("head_halo_id")
        core = state.get("head_core_id")

        if not visible:
            if state["arms_visible"]:
                state["arms_visible"] = False
                if arm1 is not None and arm2 is not None and pivot is not None:
                    itemconfigure(int(arm1), state="hidden")
                    itemconfigure(int(arm2), state="hidden")
                    itemconfigure(int(pivot), state="hidden")
                itemconfigure(int(halo), state="hidden")
                itemconfigure(int(core), state="hidden")
            return

        if not state["arms_visible"]:
            state["arms_visible"] = True
            if arm1 is not None and arm2 is not None and pivot is not None:
                itemconfigure(int(arm1), state="normal", fill=ARM_LUT[lvl])
                itemconfigure(int(arm2), state="normal", fill=ARM_LUT[lvl])
                itemconfigure(int(pivot), state="normal", fill=PIVOT_LUT[lvl])
            itemconfigure(int(halo), state="normal", outline=HALO_LUT[lvl])
            itemconfigure(int(core), state="normal", fill=CORE_LUT[lvl])
        else:
            if arm1 is not None and arm2 is not None and pivot is not None:
                itemconfigure(int(arm1), fill=ARM_LUT[lvl])
                itemconfigure(int(arm2), fill=ARM_LUT[lvl])
                itemconfigure(int(pivot), fill=PIVOT_LUT[lvl])
            itemconfigure(int(halo), outline=HALO_LUT[lvl])
            itemconfigure(int(core), fill=CORE_LUT[lvl])

    def _set_dial_alpha(alpha: float) -> None:
        lvl = max(0, min(AUX_LUT_COUNT, int(round(alpha * AUX_LUT_COUNT))))
        if lvl == int(state["dial_lvl"]):
            return
        state["dial_lvl"] = lvl
        itemconfigure = canvas.itemconfigure
        ring_id = state.get("ring_id")
        if ring_id is not None:
            col_r = RING_LUT[lvl]
            itemconfigure(int(ring_id), fill=col_r)
            for tid in dial_tick_ids:
                itemconfigure(tid, fill=col_r)
        if origin_ids:
            col_o = ORIGIN_LUT[lvl]
            for oid in origin_ids:
                itemconfigure(oid, fill=col_o)

    def _position_stylus(seg_idx: int) -> None:
        if not screen_pts:
            return
        idx = max(0, min(_TOTAL_SEGS, seg_idx))
        sx, sy = screen_pts[idx]
        geom_scale = float(state["geom_scale"])
        coords = canvas.coords

        arm1 = state.get("arm1_id")
        arm2 = state.get("arm2_id")
        pivot = state.get("pivot_id")
        if arm1 is not None and arm2 is not None and pivot is not None:
            cx = float(state["cx"])
            cy = float(state["cy"])
            px, py = screen_pri[idx]
            coords(int(arm1), cx, cy, px, py)
            coords(int(arm2), px, py, sx, sy)
            pr = max(1.8, 2.5 * geom_scale)
            coords(int(pivot), px - pr, py - pr, px + pr, py + pr)

        hr = max(5.2, 7.6 * geom_scale)
        cr = max(2.1, 3.1 * geom_scale)
        coords(int(state["head_halo_id"]), sx - hr, sy - hr, sx + hr, sy + hr)
        coords(int(state["head_core_id"]), sx - cr, sy - cr, sx + cr, sy + cr)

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
        band_ids.clear()
        dial_tick_ids.clear()
        origin_ids.clear()
        for b in range(BAND_COUNT):
            band_keys[b] = (-1, False)
            band_shown[b] = False

        geom_scale = max(0.62, min(2.05, sh / 1080.0))
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2

        top_reserve = max(42.0, sh * 0.065)
        bottom_reserve = (
            max(108.0, sh * 0.145)
            if (SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom")
            else top_reserve
        )
        avail_h = max(180.0, sh - top_reserve - bottom_reserve)
        avail_w = max(240.0, sw * 0.88)
        radius = min(avail_w * 0.5, avail_h * 0.5) / 1.05
        cx = sw * 0.5
        cy = top_reserve + avail_h * 0.5

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = cx
        state["cy"] = cy
        state["radius"] = radius
        state["geom_scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["dial_lvl"] = -1
        state["arms_lvl"] = -1
        state["arms_visible"] = False
        state["drawn_bands"] = -1
        state["last_seg"] = -1
        state["brand_visible"] = False
        state["brand_last_level"] = -1

        create_line = canvas.create_line
        create_oval = canvas.create_oval

        # 1. Subtelna tarcza harmonografu z 12 podziałkami
        if SHOW_DIAL:
            ring_r = radius * 1.02
            flat_ring: list[float] = []
            for ux, uy in _DIAL_UNIT:
                flat_ring.append(cx + ux * ring_r)
                flat_ring.append(cy + uy * ring_r)
            state["ring_id"] = create_line(
                *flat_ring,
                fill=BG_COLOR,
                width=thin_w,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            t_in = radius * 0.992
            t_out = radius * 1.045
            for ux, uy in _TICK_UNIT:
                dial_tick_ids.append(
                    create_line(
                        cx + ux * t_in,
                        cy + uy * t_in,
                        cx + ux * t_out,
                        cy + uy * t_out,
                        fill=BG_COLOR,
                        width=thin_w,
                        capstyle=tk.ROUND,
                    )
                )
        else:
            state["ring_id"] = None

        # 2. Dyskretny krzyżyk środka układu współrzędnych
        if SHOW_ORIGIN:
            arm = max(5.0, 7.5 * geom_scale)
            origin_ids.append(create_line(cx - arm, cy, cx + arm, cy, fill=BG_COLOR, width=thin_w))
            origin_ids.append(create_line(cx, cy - arm, cx, cy + arm, fill=BG_COLOR, width=thin_w))

        # 3. Pasma jedwabnej wstęgi harmonografu (stała pula obiektów)
        for _ in range(BAND_COUNT):
            band_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                    state="hidden",
                )
            )

        # 4. Mechaniczne ramiona prowadzące rysik
        if SHOW_ARMS:
            state["arm1_id"] = create_line(
                cx, cy, cx, cy,
                fill=BG_COLOR,
                width=thin_w,
                dash=(3, 5),
                state="hidden",
            )
            state["arm2_id"] = create_line(
                cx, cy, cx, cy,
                fill=BG_COLOR,
                width=thin_w,
                state="hidden",
            )
            state["pivot_id"] = create_oval(
                0, 0, 1, 1,
                fill=BG_COLOR,
                outline="",
                state="hidden",
            )
        else:
            state["arm1_id"] = None
            state["arm2_id"] = None
            state["pivot_id"] = None

        # 5. Świecąca głowica rysika
        state["head_halo_id"] = create_oval(
            0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, state="hidden"
        )
        state["head_core_id"] = create_oval(
            0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden"
        )

        # 6. Warstwa najwyższa: rytmiczny znak wodny Kajotte Studio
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

        if norm_pts:
            _project_current_curve()
            _redraw_current_phase()

    def _redraw_current_phase() -> None:
        phase = str(state["phase"])
        phase_t = float(state["phase_t"])
        if phase == "draw":
            prog = max(0.0, min(1.0, phase_t / max(0.1, DRAW_DURATION_SEC)))
            target_seg = max(1, int(round(prog * _TOTAL_SEGS)))
            cur_band = min(BAND_COUNT - 1, (target_seg - 1) // SEGS_PER_BAND)
            for b in range(cur_band + 1):
                end_s = min((b + 1) * SEGS_PER_BAND, target_seg)
                _fill_band_coords(b, end_s)
            state["drawn_bands"] = cur_band
            state["last_seg"] = target_seg
            _position_stylus(target_seg)
        elif phase in ("hold", "fade"):
            for b in range(BAND_COUNT):
                _fill_band_coords(b, (b + 1) * SEGS_PER_BAND)
            state["drawn_bands"] = BAND_COUNT - 1
            state["last_seg"] = _TOTAL_SEGS

    def _render_scene(dt: float, anim_t: float) -> None:
        phase = str(state["phase"])
        phase_t = float(state["phase_t"]) + dt
        state["phase_t"] = phase_t
        cos = math.cos
        sin = math.sin

        if phase == "draw":
            dur = max(0.1, DRAW_DURATION_SEC)
            prog = min(1.0, phase_t / dur)
            dial_alpha = min(1.0, phase_t / 1.0)
            _set_dial_alpha(dial_alpha)

            target_seg = max(1, int(round(prog * _TOTAL_SEGS)))
            cur_band = min(BAND_COUNT - 1, (target_seg - 1) // SEGS_PER_BAND)
            prev_band = int(state["drawn_bands"])

            # Przerysowujemy wyłącznie pasma domknięte w tej klatce i pasmo bieżące
            start_b = max(0, prev_band)
            for b in range(start_b, cur_band + 1):
                end_s = (b + 1) * SEGS_PER_BAND if b < cur_band else target_seg
                _fill_band_coords(b, end_s)
            state["drawn_bands"] = cur_band
            state["last_seg"] = target_seg

            # Efekt świeżej poświaty oscyloskopowej za przesuwającym się rysikiem
            head_pos = target_seg / SEGS_PER_BAND
            for b in range(cur_band + 1):
                age = head_pos - (b + 0.5)
                if age < AFTERGLOW_BANDS:
                    glow_t = max(0.0, 1.0 - max(0.0, age) / AFTERGLOW_BANDS)
                    use_glow = glow_t > 0.36
                    gain = BAND_GAIN[b] + (1.0 - BAND_GAIN[b]) * glow_t
                else:
                    use_glow = False
                    gain = BAND_GAIN[b]
                lvl = int(round(CURVE_LEVELS * gain * dial_alpha))
                _set_band_style(b, lvl, use_glow)

            _position_stylus(target_seg)
            _set_arms_alpha(dial_alpha)

            if prog >= 1.0:
                state["phase"] = "hold"
                state["phase_t"] = 0.0

        elif phase == "hold":
            dur = max(0.1, HOLD_DURATION_SEC)
            cool_t = max(0.0, 1.0 - phase_t / 1.05)
            _set_arms_alpha(0.5 - 0.5 * cos(cool_t * math.pi))
            _set_dial_alpha(1.0 - 0.32 * (1.0 - cool_t))

            # Płynne wygaszanie końcowej poświaty i łagodny „oddech” gotowej figury
            pulse = 0.94 + 0.06 * sin(anim_t * 1.15)
            env = 1.0 - (1.0 - pulse) * (1.0 - cool_t)
            for b in range(BAND_COUNT):
                age = BAND_COUNT - (b + 0.5)
                if cool_t > 0.0 and age < AFTERGLOW_BANDS:
                    base_glow = max(0.0, 1.0 - max(0.0, age) / AFTERGLOW_BANDS)
                    glow_t = base_glow * cool_t
                    use_glow = glow_t > 0.36
                    gain = BAND_GAIN[b] + (1.0 - BAND_GAIN[b]) * glow_t
                else:
                    use_glow = False
                    gain = BAND_GAIN[b]
                lvl = int(round(CURVE_LEVELS * gain * env))
                _set_band_style(b, lvl, use_glow)

            if phase_t >= dur:
                state["phase"] = "fade"
                state["phase_t"] = 0.0

        elif phase == "fade":
            dur = max(0.1, FADE_OUT_SEC)
            u = min(1.0, phase_t / dur)
            env = 0.5 + 0.5 * cos(u * math.pi)
            _set_arms_alpha(0.0)
            _set_dial_alpha(0.68 * env)

            # Lekka kaskada wygaszania od najstarszych pasm ku centrum
            for b in range(BAND_COUNT):
                lag = (b / max(1, BAND_COUNT - 1)) * 0.18
                local_u = max(0.0, min(1.0, (u - lag) / (1.0 - 0.18)))
                local_env = 0.5 + 0.5 * cos(local_u * math.pi)
                lvl = int(round(CURVE_LEVELS * BAND_GAIN[b] * local_env))
                _set_band_style(b, lvl, False)

            if u >= 1.0:
                _reset_bands_hidden()
                state["phase"] = "pause"
                state["phase_t"] = 0.0

        else:  # "pause"
            _set_arms_alpha(0.0)
            _set_dial_alpha(0.0)
            if phase_t >= max(0.0, PAUSE_SEC):
                _load_next_preset()

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _build_scene(sw, sh)
        _load_next_preset()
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
    run_harmonograph()