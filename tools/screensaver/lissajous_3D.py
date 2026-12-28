#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - 3D Lissajous Knot Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Rzutowane węzły harmoniczne z sortowaniem głębi w palecie green aqua.
EN: Perspective-projected harmonic curves in green aqua palette.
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
        "hue_start": 0.412,
        "hue_end": 0.508,
        "sat": 0.76,
        "ring": (22, 58, 52),
        "axis": (34, 86, 78),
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
        "axis": (36, 72, 104),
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
        "axis": (88, 58, 24),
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
        "axis": (58, 64, 72),
        "glow": (232, 236, 240),
        "head_halo": (188, 194, 202),
        "head_core": (246, 248, 250),
        "brand": (204, 212, 222),
    },
}

# Geometria 3D, rotacja i płynne przejścia między węzłami / 3D geometry & timing
SEG_COUNT = 420              # liczba odcinków zamkniętej pętli (gładkie łuki, niski koszt CPU)
CAM_DIST = 4.2               # odległość kamery od środka sfery jednostkowej
ROT_SPEED_Y = 0.27           # prędkość obrotu wokół osi pionowej (rad/s)
ROT_SPEED_Z = 0.065          # bardzo wolne kołysanie horyzontu (rad/s)
TILT_BASE_X = 0.38           # bazowe pochylenie kamery (rad)
TILT_SWING_X = 0.24          # amplituda łagodnego kiwania (rad)
TILT_FREQ_X = 0.16           # częstotliwość kiwania (rad/s)

HOLD_DURATION_SEC = 9.0      # czas prezentacji jednego węzła
MORPH_DURATION_SEC = 4.2     # czas płynnej transformacji do kolejnego węzła
FADE_IN_SEC = 1.4            # łagodne pojawienie się po uruchomieniu

SHOW_RING = True             # subtelny pierścień równikowy z 12 podziałkami (orientacja 3D)
SHOW_AXES = True             # dyskretny krzyż osi współrzędnych w środku bryły
SHOW_BEACONS = True          # wędrujące punkty świetlne z poświatą wzdłuż krzywej
BEACON_COUNT = 2             # liczba świetlistych impulsów na pętli
BEACON_SPEED = 0.095         # prędkość obiegu (pętle/s)
TAIL_SEGMENTS = 28.0         # długość świetlistej smugi za impulsem (w odcinkach)

HUE_BUCKETS = 32
LIGHT_LEVELS = 40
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

# Węzły Lissajous (parami względnie pierwsze częstotliwości + fazy maks. separacji)
# Format: (a, b, c, phi_x, phi_y, phi_z)
PRESETS: tuple[tuple[int, int, int, float, float, float], ...] = (
    (3, 2, 5, 0.00, 2.00, 1.70),  # Węzeł 3:2:5 — szeroka potrójna plecionka
    (2, 3, 5, 0.00, 1.36, 1.70),  # Węzeł 2:3:5 — przestrzenna wstęga
    (3, 4, 5, 0.00, 1.09, 0.50),  # Węzeł 3:4:5 — harmonijna klatka
    (1, 2, 3, 0.00, 2.41, 2.21),  # Węzeł 1:2:3 — czysta pętla podstawowa
    (3, 5, 7, 0.00, 2.47, 2.59),  # Węzeł 3:5:7 — gęsta rzeźba harmoniczna
    (4, 3, 7, 0.00, 1.64, 2.37),  # Węzeł 4:3:7 — asymetryczna rozeta 3D
    (5, 4, 3, 0.00, 1.32, 0.28),  # Węzeł 5:4:3 — sześcian harmoniczny
)

_KNOT_TARGET_R = 0.94
_RING_STEPS = 72
_RING_RADIUS = 1.02
_TICK_COUNT = 12
_AXIS_LEN = 0.24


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
_HUE_START = float(_PAL["hue_start"])                      # type: ignore[arg-type]
_HUE_END = float(_PAL["hue_end"])                          # type: ignore[arg-type]
_BASE_SAT = float(_PAL["sat"])                             # type: ignore[arg-type]
_RING_RGB: tuple[int, int, int] = _PAL["ring"]             # type: ignore[assignment]
_AXIS_RGB: tuple[int, int, int] = _PAL["axis"]             # type: ignore[assignment]
_GLOW_RGB: tuple[int, int, int] = _PAL["glow"]             # type: ignore[assignment]
_HEAD_HALO_RGB: tuple[int, int, int] = _PAL["head_halo"]   # type: ignore[assignment]
_HEAD_CORE_RGB: tuple[int, int, int] = _PAL["head_core"]   # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]           # type: ignore[assignment]

_HUE_MID = 0.5 * (_HUE_START + _HUE_END)
_HUE_SPAN = 0.5 * (_HUE_END - _HUE_START)

# Płynny, bezszwowy cykl barw (cos(u) zamyka się na 0 i 2*pi bez szwu)
_HUE_BASE_RGB: tuple[tuple[int, int, int], ...] = tuple(
    _hsv_rgb(
        _HUE_MID + _HUE_SPAN * math.cos((i / HUE_BUCKETS) * math.tau),
        _BASE_SAT * (0.94 - 0.14 * math.cos((i / HUE_BUCKETS) * math.tau)),
        0.86 + 0.10 * math.cos((i / HUE_BUCKETS) * math.tau),
    )
    for i in range(HUE_BUCKETS)
)

CURVE_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(_blend_rgb(rgb, _BG_RGB, lvl / LIGHT_LEVELS) for lvl in range(LIGHT_LEVELS + 1))
    for rgb in _HUE_BASE_RGB
)
GLOW_LUTS: tuple[tuple[str, ...], ...] = tuple(
    tuple(
        _blend_rgb(_mix_rgb(rgb, _GLOW_RGB, 0.62), _BG_RGB, lvl / LIGHT_LEVELS)
        for lvl in range(LIGHT_LEVELS + 1)
    )
    for rgb in _HUE_BASE_RGB
)

# Indeks palety dla każdego odcinka zamkniętej pętli
_SEG_HUE_IDX: tuple[int, ...] = tuple(
    int(((i + 0.5) / SEG_COUNT) * HUE_BUCKETS) % HUE_BUCKETS
    for i in range(SEG_COUNT)
)

AUX_LUT_COUNT = 24
RING_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RING_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
AXIS_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_AXIS_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
HALO_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_HEAD_HALO_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
)
CORE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_HEAD_CORE_RGB, _BG_RGB, i / AUX_LUT_COUNT) for i in range(AUX_LUT_COUNT + 1)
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

_RING_POINTS_3D: tuple[tuple[float, float, float], ...] = tuple(
    (
        _RING_RADIUS * math.cos((i / _RING_STEPS) * math.tau),
        0.0,
        _RING_RADIUS * math.sin((i / _RING_STEPS) * math.tau),
    )
    for i in range(_RING_STEPS + 1)
)
_TICK_SEGMENTS_3D: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = tuple(
    (
        (
            _RING_RADIUS * 0.96 * math.cos((i / _TICK_COUNT) * math.tau),
            0.0,
            _RING_RADIUS * 0.96 * math.sin((i / _TICK_COUNT) * math.tau),
        ),
        (
            _RING_RADIUS * 1.045 * math.cos((i / _TICK_COUNT) * math.tau),
            0.0,
            _RING_RADIUS * 1.045 * math.sin((i / _TICK_COUNT) * math.tau),
        ),
    )
    for i in range(_TICK_COUNT)
)
_AXIS_SEGMENTS_3D: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = (
    ((-_AXIS_LEN, 0.0, 0.0), (_AXIS_LEN, 0.0, 0.0)),
    ((0.0, -_AXIS_LEN, 0.0), (0.0, _AXIS_LEN, 0.0)),
    ((0.0, 0.0, -_AXIS_LEN), (0.0, 0.0, _AXIS_LEN)),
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


def _sample_preset_3d(preset_idx: int) -> tuple[tuple[float, float, float], ...]:
    """Próbkuje zamknięty węzeł Lissajous 3D i dopasowuje jego promień do pierścienia."""
    a, b, c, px, py, pz = PRESETS[preset_idx % len(PRESETS)]
    sin = math.sin
    raw = [
        (
            sin(a * (i / SEG_COUNT) * math.tau + px),
            sin(b * (i / SEG_COUNT) * math.tau + py),
            sin(c * (i / SEG_COUNT) * math.tau + pz),
        )
        for i in range(SEG_COUNT)
    ]
    max_r = max(math.sqrt(x * x + y * y + z * z) for x, y, z in raw)
    inv = _KNOT_TARGET_R / max(1e-6, max_r)
    return tuple((x * inv, y * inv, z * inv) for x, y, z in raw)


_PRESET_MESHES: tuple[tuple[tuple[float, float, float], ...], ...] = tuple(
    _sample_preset_3d(i) for i in range(len(PRESETS))
)


def run_lissajous() -> None:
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

    # Stałe pule obiektów: slot_ids[0] leży najgłębiej, slot_ids[-1] najbliżej widza
    slot_ids: list[int] = []
    slot_colors: list[str] = [""] * SEG_COUNT
    slot_widths: list[int] = [-1] * SEG_COUNT

    tick_ids: list[int] = []
    axis_ids: list[int] = []

    beacon_count = max(0, min(4, BEACON_COUNT)) if SHOW_BEACONS else 0
    beacon_back_halo: list[int] = []
    beacon_back_core: list[int] = []
    beacon_front_halo: list[int] = []
    beacon_front_core: list[int] = []
    beacon_last_side: list[int] = [-1] * beacon_count   # -1=none, 0=back, 1=front
    beacon_last_lvl: list[int] = [-1] * beacon_count

    # Bufory robocze na punkty 3D i 2D (bez ciągłych alokacji w pętli)
    proj_x = [0.0] * SEG_COUNT
    proj_y = [0.0] * SEG_COUNT
    proj_z = [0.0] * SEG_COUNT
    seg_records: list[tuple[float, int, float, float, float, float]] = [
        (0.0, 0, 0.0, 0.0, 0.0, 0.0)
    ] * SEG_COUNT

    init_brand_t = -max(0.0, BRAND_INIT_DELAY_SEC) if BRAND_CYCLE_SEC > 0.0 else 0.0
    first_preset = preset_order[0]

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
        "scale": 380.0,
        "geom_scale": 1.0,
        "thin_width": 1,
        "width_tiers": (1, 2, 3),
        "anim_t": 0.0,
        "yaw": random.uniform(0.0, math.tau),
        "roll": 0.0,
        "beacon_phase": 0.0,
        "preset_cursor": 1,
        "cur_mesh": _PRESET_MESHES[first_preset],
        "next_mesh": _PRESET_MESHES[first_preset],
        "phase": "hold",          # "hold" | "morph"
        "phase_t": 0.0,
        "ring_id": None,
        "aux_lvl": -1,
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

    def _next_preset_mesh() -> tuple[tuple[float, float, float], ...]:
        cursor = int(state["preset_cursor"])
        if cursor >= len(preset_order):
            last_idx = preset_order[-1]
            random.shuffle(preset_order)
            if len(preset_order) > 1 and preset_order[0] == last_idx:
                preset_order[0], preset_order[1] = preset_order[1], preset_order[0]
            cursor = 0
        idx = preset_order[cursor]
        state["preset_cursor"] = cursor + 1
        return _PRESET_MESHES[idx]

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

    def _set_aux_alpha(alpha: float) -> None:
        lvl = max(0, min(AUX_LUT_COUNT, int(round(alpha * AUX_LUT_COUNT))))
        if lvl == int(state["aux_lvl"]):
            return
        state["aux_lvl"] = lvl
        itemconfigure = canvas.itemconfigure
        ring_id = state.get("ring_id")
        if ring_id is not None:
            col_r = RING_LUT[lvl]
            itemconfigure(int(ring_id), fill=col_r)
            for tid in tick_ids:
                itemconfigure(tid, fill=col_r)
        if axis_ids:
            col_a = AXIS_LUT[lvl]
            for aid in axis_ids:
                itemconfigure(aid, fill=col_a)

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        slot_ids.clear()
        tick_ids.clear()
        axis_ids.clear()
        beacon_back_halo.clear()
        beacon_back_core.clear()
        beacon_front_halo.clear()
        beacon_front_core.clear()

        for i in range(SEG_COUNT):
            slot_colors[i] = ""
            slot_widths[i] = -1
        for k in range(beacon_count):
            beacon_last_side[k] = -1
            beacon_last_lvl[k] = -1

        geom_scale = max(0.62, min(2.05, sh / 1080.0))
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        if sh <= 1440.0:
            thin_w = 1
            width_tiers = (1, 2, 3)
        else:
            thin_w = 2
            width_tiers = (2, 3, 5)

        top_reserve = max(44.0, sh * 0.068)
        bottom_reserve = (
            max(110.0, sh * 0.148)
            if (SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom")
            else top_reserve
        )
        avail_h = max(180.0, sh - top_reserve - bottom_reserve)
        avail_w = max(240.0, sw * 0.88)
        safe_radius = min(avail_w * 0.5, avail_h * 0.5)
        # Dokładne ograniczenie rzutu sfery pierścienia z podziałkami: R * d / sqrt(d^2 - R^2)
        outer_r = _RING_RADIUS * 1.045
        tang_bound = outer_r * (CAM_DIST / math.sqrt(max(0.1, CAM_DIST * CAM_DIST - outer_r * outer_r)))
        scale = safe_radius / tang_bound
        cx = sw * 0.5
        cy = top_reserve + avail_h * 0.5

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = cx
        state["cy"] = cy
        state["scale"] = scale
        state["geom_scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["width_tiers"] = width_tiers
        state["aux_lvl"] = -1
        state["brand_visible"] = False
        state["brand_last_level"] = -1

        create_line = canvas.create_line
        create_oval = canvas.create_oval

        # 1. Subtelny pierścień równikowy i 12 podziałek (warstwa orientacji przestrzennej)
        if SHOW_RING:
            state["ring_id"] = create_line(
                0, 0, 1, 0,
                fill=BG_COLOR,
                width=thin_w,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            for _ in range(_TICK_COUNT):
                tick_ids.append(
                    create_line(0, 0, 1, 0, fill=BG_COLOR, width=thin_w, capstyle=tk.ROUND)
                )
        else:
            state["ring_id"] = None

        # 2. Dyskretny krzyż osi 3D w środku bryły
        if SHOW_AXES:
            for _ in range(3):
                axis_ids.append(create_line(cx, cy, cx, cy, fill=BG_COLOR, width=thin_w))

        # 3. Tylna warstwa impulsów świetlnych (gdy znajdują się za środkiem bryły)
        for _ in range(beacon_count):
            beacon_back_halo.append(
                create_oval(0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, state="hidden")
            )
            beacon_back_core.append(
                create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden")
            )

        # 4. Stała pula odcinków krzywej w ścisłej kolejności malarza (od najdalszego do najbliższego)
        for _ in range(SEG_COUNT):
            slot_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                )
            )

        # 5. Przednia warstwa impulsów świetlnych (nad liniami węzła)
        for _ in range(beacon_count):
            beacon_front_halo.append(
                create_oval(0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, state="hidden")
            )
            beacon_front_core.append(
                create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden")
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

    def _render_scene(dt: float, anim_t: float) -> None:
        # Aktualizacja fazy morphingu między węzłami
        phase = str(state["phase"])
        phase_t = float(state["phase_t"]) + dt
        if phase == "hold":
            blend = 0.0
            if phase_t >= max(0.5, HOLD_DURATION_SEC):
                state["phase"] = "morph"
                state["phase_t"] = 0.0
                state["next_mesh"] = _next_preset_mesh()
            else:
                state["phase_t"] = phase_t
        else:
            morph_dur = max(0.5, MORPH_DURATION_SEC)
            u = min(1.0, phase_t / morph_dur)
            blend = 0.5 - 0.5 * math.cos(u * math.pi)
            if u >= 1.0:
                state["cur_mesh"] = state["next_mesh"]
                state["phase"] = "hold"
                state["phase_t"] = 0.0
                blend = 0.0
            else:
                state["phase_t"] = phase_t

        # Delikatne wejście przy starcie wygaszacza
        fade_in = min(1.0, anim_t / max(0.1, FADE_IN_SEC))
        fade_env = 0.5 - 0.5 * math.cos(fade_in * math.pi)
        _set_aux_alpha(fade_env)

        # Kąty kamery 3D (płynny obrót wokół Y + łagodny przechył X i powolny roll Z)
        yaw = float(state["yaw"]) + ROT_SPEED_Y * dt
        roll = float(state["roll"]) + ROT_SPEED_Z * dt
        pitch = TILT_BASE_X + TILT_SWING_X * math.sin(anim_t * TILT_FREQ_X)
        state["yaw"] = yaw
        state["roll"] = roll

        cy_rot, sy_rot = math.cos(yaw), math.sin(yaw)
        cx_rot, sx_rot = math.cos(pitch), math.sin(pitch)
        cz_rot, sz_rot = math.cos(roll), math.sin(roll)

        # Macierz obrotu R = Rz(roll) * Rx(pitch) * Ry(yaw)
        r00 = cz_rot * cy_rot + sz_rot * sx_rot * sy_rot
        r01 = -sz_rot * cx_rot
        r02 = -cz_rot * sy_rot + sz_rot * sx_rot * cy_rot
        r10 = sz_rot * cy_rot - cz_rot * sx_rot * sy_rot
        r11 = cz_rot * cx_rot
        r12 = -sz_rot * sy_rot - cz_rot * sx_rot * cy_rot
        r20 = cx_rot * sy_rot
        r21 = sx_rot
        r22 = cx_rot * cy_rot

        cx_scr = float(state["cx"])
        cy_scr = float(state["cy"])
        scale = float(state["scale"])
        geom_scale = float(state["geom_scale"])
        cam_d = CAM_DIST
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        # Pierścień równikowy i podziałki 3D
        ring_id = state.get("ring_id")
        if ring_id is not None:
            flat_ring: list[float] = []
            for x, y, z in _RING_POINTS_3D:
                rz = r20 * x + r21 * y + r22 * z
                p = scale * (cam_d / (cam_d - rz))
                flat_ring.append(cx_scr + (r00 * x + r01 * y + r02 * z) * p)
                flat_ring.append(cy_scr - (r10 * x + r11 * y + r12 * z) * p)
            coords(int(ring_id), *flat_ring)

            for tid, ((x0, y0, z0), (x1, y1, z1)) in zip(tick_ids, _TICK_SEGMENTS_3D):
                rz0 = r20 * x0 + r21 * y0 + r22 * z0
                p0 = scale * (cam_d / (cam_d - rz0))
                rz1 = r20 * x1 + r21 * y1 + r22 * z1
                p1 = scale * (cam_d / (cam_d - rz1))
                coords(
                    tid,
                    cx_scr + (r00 * x0 + r01 * y0 + r02 * z0) * p0,
                    cy_scr - (r10 * x0 + r11 * y0 + r12 * z0) * p0,
                    cx_scr + (r00 * x1 + r01 * y1 + r02 * z1) * p1,
                    cy_scr - (r10 * x1 + r11 * y1 + r12 * z1) * p1,
                )

        # Krzyż osi współrzędnych 3D w centrum
        if axis_ids:
            for aid, ((x0, y0, z0), (x1, y1, z1)) in zip(axis_ids, _AXIS_SEGMENTS_3D):
                rz0 = r20 * x0 + r21 * y0 + r22 * z0
                p0 = scale * (cam_d / (cam_d - rz0))
                rz1 = r20 * x1 + r21 * y1 + r22 * z1
                p1 = scale * (cam_d / (cam_d - rz1))
                coords(
                    aid,
                    cx_scr + (r00 * x0 + r01 * y0 + r02 * z0) * p0,
                    cy_scr - (r10 * x0 + r11 * y0 + r12 * z0) * p0,
                    cx_scr + (r00 * x1 + r01 * y1 + r02 * z1) * p1,
                    cy_scr - (r10 * x1 + r11 * y1 + r12 * z1) * p1,
                )

        # Rzutowanie wszystkich wierzchołków krzywej (z opcjonalną interpolacją morphingu)
        cur_mesh: tuple[tuple[float, float, float], ...] = state["cur_mesh"]  # type: ignore[assignment]
        if blend > 0.0:
            nxt_mesh: tuple[tuple[float, float, float], ...] = state["next_mesh"]  # type: ignore[assignment]
            inv_b = 1.0 - blend
            for i in range(SEG_COUNT):
                ax, ay, az = cur_mesh[i]
                bx, by, bz = nxt_mesh[i]
                x = ax * inv_b + bx * blend
                y = ay * inv_b + by * blend
                z = az * inv_b + bz * blend
                rz = r20 * x + r21 * y + r22 * z
                p = scale * (cam_d / (cam_d - rz))
                proj_x[i] = cx_scr + (r00 * x + r01 * y + r02 * z) * p
                proj_y[i] = cy_scr - (r10 * x + r11 * y + r12 * z) * p
                proj_z[i] = rz
        else:
            for i in range(SEG_COUNT):
                x, y, z = cur_mesh[i]
                rz = r20 * x + r21 * y + r22 * z
                p = scale * (cam_d / (cam_d - rz))
                proj_x[i] = cx_scr + (r00 * x + r01 * y + r02 * z) * p
                proj_y[i] = cy_scr - (r10 * x + r11 * y + r12 * z) * p
                proj_z[i] = rz

        # Pozycje wędrujących punktów świetlnych (z płynnym poślizgiem wzdłuż pętli)
        b_phase = (float(state["beacon_phase"]) + BEACON_SPEED * dt) % 1.0
        state["beacon_phase"] = b_phase
        beacon_heads = [
            ((b_phase + k / beacon_count) % 1.0) * SEG_COUNT
            for k in range(beacon_count)
        ]

        # Zbudowanie listy odcinków i sortowanie malarza (back-to-front po z_mid)
        last_idx = SEG_COUNT - 1
        for i in range(SEG_COUNT):
            ni = 0 if i == last_idx else i + 1
            zm = 0.5 * (proj_z[i] + proj_z[ni])
            seg_records[i] = (zm, i, proj_x[i], proj_y[i], proj_x[ni], proj_y[ni])
        seg_records.sort()

        w0, w1, w2 = state["width_tiers"]  # type: ignore[misc]
        tail_len = max(1.0, TAIL_SEGMENTS)
        seg_count_f = float(SEG_COUNT)
        pulse_wave = 0.96 + 0.04 * math.sin(anim_t * 1.1)
        inv_depth_span = 1.0 / (2.0 * _KNOT_TARGET_R)

        # Aktualizacja stałej puli slotów Canvas bez użycia tag_raise/tag_lower
        for rank, (zm, orig_i, x0, y0, x1, y1) in enumerate(seg_records):
            sid = slot_ids[rank]
            coords(sid, x0, y0, x1, y1)

            # Normalizacja głębi: 0.0 = tył bryły, 1.0 = przód bryły
            depth = (zm + _KNOT_TARGET_R) * inv_depth_span
            if depth < 0.0:
                depth = 0.0
            elif depth > 1.0:
                depth = 1.0

            # Atmosferyczna jasność (przód świetlisty, tył wyciszony w głębi)
            base_bright = (0.16 + 0.72 * (depth ** 1.35)) * pulse_wave

            # Sprawdzenie, czy odcinek leży w smudze za którymś impulsem świetlnym
            glow_t = 0.0
            if beacon_heads:
                seg_pos = orig_i + 0.5
                for bh in beacon_heads:
                    dist = (bh - seg_pos) % seg_count_f
                    if dist < tail_len:
                        cand = 1.0 - dist / tail_len
                        if cand > glow_t:
                            glow_t = cand

            hue_idx = _SEG_HUE_IDX[orig_i]
            if glow_t > 0.0:
                boost = base_bright + (1.0 - base_bright) * (glow_t ** 1.15)
                lvl = int(round(LIGHT_LEVELS * boost * fade_env))
                if lvl > LIGHT_LEVELS:
                    lvl = LIGHT_LEVELS
                col = GLOW_LUTS[hue_idx][lvl] if glow_t > 0.25 else CURVE_LUTS[hue_idx][lvl]
            else:
                lvl = int(round(LIGHT_LEVELS * base_bright * fade_env))
                if lvl > LIGHT_LEVELS:
                    lvl = LIGHT_LEVELS
                col = CURVE_LUTS[hue_idx][lvl]

            w = w2 if (depth > 0.68 or glow_t > 0.45) else (w1 if depth > 0.30 else w0)

            if col != slot_colors[rank] or w != slot_widths[rank]:
                slot_colors[rank] = col
                slot_widths[rank] = w
                itemconfigure(sid, fill=col, width=w)

        # Aktualizacja wędrujących punktów świetlnych (warstwa tylna lub przednia względem z)
        for k, bh in enumerate(beacon_heads):
            i0 = int(bh) % SEG_COUNT
            i1 = (i0 + 1) % SEG_COUNT
            frac = bh - math.floor(bh)
            bx = proj_x[i0] + (proj_x[i1] - proj_x[i0]) * frac
            by = proj_y[i0] + (proj_y[i1] - proj_y[i0]) * frac
            bz = proj_z[i0] + (proj_z[i1] - proj_z[i0]) * frac

            depth = max(0.0, min(1.0, (bz + _KNOT_TARGET_R) * inv_depth_span))
            persp = 0.78 + 0.44 * depth
            hr = max(4.8, 7.6 * geom_scale * persp)
            cr = max(2.0, 3.2 * geom_scale * persp)
            lvl = max(
                0,
                min(AUX_LUT_COUNT, int(round((0.36 + 0.64 * depth) * fade_env * AUX_LUT_COUNT))),
            )

            side = 1 if bz >= -0.05 else 0
            if side == 1:
                show_h, show_c = beacon_front_halo[k], beacon_front_core[k]
                hide_h, hide_c = beacon_back_halo[k], beacon_back_core[k]
            else:
                show_h, show_c = beacon_back_halo[k], beacon_back_core[k]
                hide_h, hide_c = beacon_front_halo[k], beacon_front_core[k]

            coords(show_h, bx - hr, by - hr, bx + hr, by + hr)
            coords(show_c, bx - cr, by - cr, bx + cr, by + cr)

            if beacon_last_side[k] != side:
                itemconfigure(hide_h, state="hidden")
                itemconfigure(hide_c, state="hidden")
                itemconfigure(show_h, state="normal", outline=HALO_LUT[lvl])
                itemconfigure(show_c, state="normal", fill=CORE_LUT[lvl])
                beacon_last_side[k] = side
                beacon_last_lvl[k] = lvl
            elif beacon_last_lvl[k] != lvl:
                itemconfigure(show_h, outline=HALO_LUT[lvl])
                itemconfigure(show_c, fill=CORE_LUT[lvl])
                beacon_last_lvl[k] = lvl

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
    run_lissajous()