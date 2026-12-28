#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Boids Flock Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Ławica (Boids) — organiczny ruch minimalistycznych grotów z miękkimi smugami toru.
EN: Boids flock — organic murmuration of minimalist vector darts with subtle trails.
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
        "speck": (146, 192, 188),
        "trail": (62, 196, 174),
        "brand": (92, 236, 204),
    },
    "ice": {
        "hue_low": 0.535,
        "hue_high": 0.602,
        "sat": 0.60,
        "speck": (152, 184, 212),
        "trail": (92, 168, 228),
        "brand": (132, 204, 240),
    },
    "amber": {
        "hue_low": 0.068,
        "hue_high": 0.120,
        "sat": 0.76,
        "speck": (204, 174, 134),
        "trail": (218, 148, 56),
        "brand": (244, 174, 72),
    },
    "mono": {
        "hue_low": 0.55,
        "hue_high": 0.55,
        "sat": 0.04,
        "speck": (162, 168, 174),
        "trail": (156, 164, 172),
        "brand": (204, 212, 222),
    },
}

# Tryb lotu i parametry ławicy / Flight mode and flock tuning
FLIGHT_MODE = "murmuration"  # "murmuration" (dwa płynące nurty) | "free" (swobodne stado)
BOID_COUNT = 74              # liczba grotów (najczytelniej 56..86)
SHOW_TRAILS = True           # cienkie, zanikające smugi ruchu za grotami
TRAIL_STEPS = 5              # liczba segmentów smugi za każdym grotem
TRAIL_SAMPLE_SEC = 0.042     # odstęp czasowy między próbkami śladu
SHOW_DEPTH_SPECKS = True     # dyskretne, migoczące drobiny głębi w tle
BANK_GLOW = True             # rozjaśnianie grotów podczas zakrętu i w gęstej ławicy
WING_OUTLINE = False         # True = konturowe groty (styl techniczny), False = pełne groty

BODY_LEVELS = 24
SPECK_LEVELS = 18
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
_SPECK_RGB: tuple[int, int, int] = _PAL["speck"]  # type: ignore[assignment]
_TRAIL_RGB: tuple[int, int, int] = _PAL["trail"]  # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]  # type: ignore[assignment]

SPECK_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_SPECK_RGB, _BG_RGB, 0.06 + 0.24 * (i / SPECK_LEVELS))
    for i in range(SPECK_LEVELS + 1)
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


class _DepthSpeck:
    __slots__ = ("nx", "ny", "radius", "base", "speed", "phase", "item_id", "last_lvl")

    def __init__(self) -> None:
        self.nx = random.random()
        self.ny = random.random()
        self.radius = random.uniform(0.55, 1.15)
        self.base = random.uniform(0.16, 0.72)
        self.speed = random.uniform(0.24, 0.72)
        self.phase = random.uniform(0.0, math.tau)
        self.item_id = 0
        self.last_lvl = -1


class _Boid:
    __slots__ = (
        "x",
        "y",
        "vx",
        "vy",
        "vx_next",
        "vy_next",
        "dir_x",
        "dir_y",
        "depth",
        "group",
        "size",
        "max_spd",
        "min_spd",
        "phase",
        "hue",
        "glow",
        "body_lut",
        "trail_cols",
        "trail_x",
        "trail_y",
        "trail_ids",
        "poly_id",
        "last_body_lvl",
    )

    def __init__(
        self,
        x: float,
        y: float,
        angle: float,
        depth: float,
        group: int,
        geom_scale: float,
    ) -> None:
        self.x = x
        self.y = y
        self.depth = depth
        self.group = group
        depth_factor = 0.76 + 0.24 * depth
        self.max_spd = 168.0 * geom_scale * depth_factor
        self.min_spd = 98.0 * geom_scale * depth_factor
        spd = random.uniform(self.min_spd, self.max_spd)
        self.dir_x = math.cos(angle)
        self.dir_y = math.sin(angle)
        self.vx = self.dir_x * spd
        self.vy = self.dir_y * spd
        self.vx_next = self.vx
        self.vy_next = self.vy
        self.size = max(7.5, (11.2 + 5.8 * depth) * geom_scale)
        self.phase = random.uniform(0.0, math.tau)
        self.glow = 0.25

        # Dwa nurty mają subtelne przesunięcie odcienia w obrębie jednej palety
        hue_span = _HUE_HIGH - _HUE_LOW
        if group == 0:
            self.hue = _HUE_LOW + hue_span * random.uniform(0.0, 0.48)
        else:
            self.hue = _HUE_LOW + hue_span * random.uniform(0.52, 1.0)

        val_min = 0.34 + 0.30 * depth
        self.body_lut = tuple(
            _rgb_hex(
                _hsv_rgb(
                    self.hue,
                    max(0.0, _BASE_SAT * (1.0 - 0.56 * (lvl / BODY_LEVELS))),
                    min(1.0, val_min + (0.98 - val_min) * (lvl / BODY_LEVELS)),
                )
            )
            for lvl in range(BODY_LEVELS + 1)
        )
        trail_rgb = _hsv_rgb(self.hue, _BASE_SAT * 0.90, 0.84)
        mix_rgb = (
            int(round(trail_rgb[0] * 0.7 + _TRAIL_RGB[0] * 0.3)),
            int(round(trail_rgb[1] * 0.7 + _TRAIL_RGB[1] * 0.3)),
            int(round(trail_rgb[2] * 0.7 + _TRAIL_RGB[2] * 0.3)),
        )
        depth_alpha = 0.22 + 0.26 * depth
        self.trail_cols = tuple(
            _blend_rgb(mix_rgb, _BG_RGB, depth_alpha * (((s + 1) / TRAIL_STEPS) ** 1.45))
            for s in range(TRAIL_STEPS)
        )

        # Historia położeń do wygładzania smug (index 0 = najstarszy, -1 = najnowszy)
        self.trail_x: list[float] = [x] * TRAIL_STEPS
        self.trail_y: list[float] = [y] * TRAIL_STEPS
        self.trail_ids: list[int] = []
        self.poly_id = 0
        self.last_body_lvl = -1


def _compute_count(sw: float, sh: float) -> int:
    area_scale = math.sqrt((sw * sh) / (1920.0 * 1080.0))
    return max(44, min(88, int(round(BOID_COUNT * max(0.76, min(1.16, area_scale))))))


def run_boids() -> None:
    ui_family = _pick_ui_font()
    is_murmuration = FLIGHT_MODE.strip().lower() != "free"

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

    specks: list[_DepthSpeck] = []
    boids: list[_Boid] = []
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
        "scale": 1.0,
        "thin_width": 1,
        "sample_acc": 0.0,
        "anim_t": random.uniform(0.0, 20.0),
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
        specks.clear()
        boids.clear()

        geom_scale = max(0.62, min(2.05, sh / 1080.0))
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        count = _compute_count(sw, sh)

        state["sw"] = sw
        state["sh"] = sh
        state["scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["sample_acc"] = 0.0
        state["brand_visible"] = False
        state["brand_last_level"] = -1

        create_oval = canvas.create_oval
        create_line = canvas.create_line
        create_polygon = canvas.create_polygon

        # 1. Warstwa tła: dyskretne drobiny głębi z powolnym migotaniem
        if SHOW_DEPTH_SPECKS:
            speck_count = max(45, min(95, int(round((sw * sh) / 26000.0))))
            for _ in range(speck_count):
                sp = _DepthSpeck()
                sx = sp.nx * sw
                sy = sp.ny * sh
                sr = sp.radius * geom_scale
                lvl = max(0, min(SPECK_LEVELS, int(round(sp.base * SPECK_LEVELS))))
                sp.last_lvl = lvl
                sp.item_id = create_oval(
                    sx - sr,
                    sy - sr,
                    sx + sr,
                    sy + sr,
                    fill=SPECK_LUT[lvl],
                    outline="",
                )
                specks.append(sp)

        # 2. Inicjalizacja ławicy posortowanej wg głębi (dalsze pod bliższymi)
        cx = sw * 0.5
        cy = sh * 0.46
        raw_depths = sorted(random.uniform(0.55, 1.0) for _ in range(count))
        for idx, depth in enumerate(raw_depths):
            group = idx % 2
            ang_base = 0.35 if group == 0 else (math.pi - 0.35)
            ang = ang_base + random.uniform(-0.85, 0.85)
            bx = cx + random.uniform(-sw * 0.34, sw * 0.34)
            by = cy + random.uniform(-sh * 0.26, sh * 0.24)
            boids.append(_Boid(bx, by, ang, depth, group, geom_scale))

        # 3. Smugi toru lotu rysowane w warstwie pod grotami
        if SHOW_TRAILS and TRAIL_STEPS > 0:
            for b in boids:
                b.trail_ids = []
                for s_idx in range(TRAIL_STEPS):
                    b.trail_ids.append(
                        create_line(
                            b.x,
                            b.y,
                            b.x,
                            b.y,
                            fill=b.trail_cols[s_idx],
                            width=thin_w,
                            capstyle=tk.ROUND,
                        )
                    )

        # 4. Minimalistyczne groty wektorowe (strzałki z wyciętym ogonem)
        for b in boids:
            col = b.body_lut[8]
            if WING_OUTLINE:
                b.poly_id = create_polygon(
                    0, 0, 1, 0, 0, 1, -1, 0,
                    fill="",
                    outline=col,
                    width=thin_w,
                    joinstyle=tk.ROUND,
                )
            else:
                b.poly_id = create_polygon(
                    0, 0, 1, 0, 0, 1, -1, 0,
                    fill=col,
                    outline="",
                )
            b.last_body_lvl = 8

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

    def _draw_boids(shift_trails: bool) -> None:
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        trail_n = TRAIL_STEPS

        for b in boids:
            bx = b.x
            by = b.y
            fx = b.dir_x
            fy = b.dir_y
            px = -fy
            py = fx

            # Geometria smukłego grotu z delikatnym wcięciem ogona
            sz = b.size
            nose_x = bx + fx * (sz * 0.62)
            nose_y = by + fy * (sz * 0.62)
            wing_back = -sz * 0.44
            wing_half = sz * 0.36
            notch_x = bx - fx * (sz * 0.20)
            notch_y = by - fy * (sz * 0.20)

            rw_x = bx + fx * wing_back + px * wing_half
            rw_y = by + fy * wing_back + py * wing_half
            lw_x = bx + fx * wing_back - px * wing_half
            lw_y = by + fy * wing_back - py * wing_half

            coords(b.poly_id, nose_x, nose_y, rw_x, rw_y, notch_x, notch_y, lw_x, lw_y)

            lvl = int(round(max(0.0, min(1.0, b.glow)) * BODY_LEVELS))
            if lvl != b.last_body_lvl:
                b.last_body_lvl = lvl
                col = b.body_lut[lvl]
                if WING_OUTLINE:
                    itemconfigure(b.poly_id, outline=col)
                else:
                    itemconfigure(b.poly_id, fill=col)

            if b.trail_ids:
                tail_x = bx - fx * (sz * 0.22)
                tail_y = by - fy * (sz * 0.22)
                tx_list = b.trail_x
                ty_list = b.trail_y
                if shift_trails:
                    for k in range(trail_n - 1):
                        tx_list[k] = tx_list[k + 1]
                        ty_list[k] = ty_list[k + 1]
                    tx_list[trail_n - 1] = tail_x
                    ty_list[trail_n - 1] = tail_y

                # Segment 0 = najstarszy i najciemniejszy, trail_n - 1 = tuż za ogonem
                for k in range(trail_n - 1):
                    coords(
                        b.trail_ids[k],
                        tx_list[k],
                        ty_list[k],
                        tx_list[k + 1],
                        ty_list[k + 1],
                    )
                coords(
                    b.trail_ids[trail_n - 1],
                    tx_list[trail_n - 1],
                    ty_list[trail_n - 1],
                    tail_x,
                    tail_y,
                )

    def _update_frame(dt: float, t: float) -> None:
        sw = float(state["sw"])
        sh = float(state["sh"])
        geom_scale = float(state["scale"])
        sin = math.sin
        cos = math.cos
        hypot = math.hypot
        sqrt = math.sqrt
        itemconfigure = canvas.itemconfigure

        # 1. Powolne oddychanie odległych drobin głębi
        for sp in specks:
            tw = 0.45 + 0.55 * (0.5 + 0.5 * sin(t * sp.speed + sp.phase))
            lvl = int(round(sp.base * tw * SPECK_LEVELS))
            if lvl < 0:
                lvl = 0
            elif lvl > SPECK_LEVELS:
                lvl = SPECK_LEVELS
            if lvl != sp.last_lvl:
                sp.last_lvl = lvl
                itemconfigure(sp.item_id, fill=SPECK_LUT[lvl])

        if dt <= 0.0:
            _draw_boids(shift_trails=False)
            return

        # 2. Fizyka ławicy (Reynolds: separacja, wyrównanie, spójność + dwa miękkie nurty)
        visual_range = 128.0 * geom_scale
        sep_range = 48.0 * geom_scale
        vr2 = visual_range * visual_range
        sr2 = sep_range * sep_range
        max_steer = 240.0 * geom_scale
        sep_gain = 680.0 * geom_scale
        sep_cap = sep_gain * 1.35
        turn_factor = 420.0 * geom_scale
        wander_amp = 44.0 * geom_scale
        fov_cos = -0.57

        margin_x = max(110.0, sw * 0.10)
        margin_y = max(95.0, sh * 0.115)
        bottom_guard = (
            max(122.0, sh * 0.14)
            if (SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom")
            else margin_y
        )

        w_ali = 2.6
        w_coh = 0.85
        w_lure = 0.28 if is_murmuration else 0.0
        lure_norm = 280.0 * geom_scale

        cx = sw * 0.5
        cy = sh * 0.46
        l0x = cx + sw * 0.32 * sin(t * 0.19)
        l0y = cy + sh * 0.24 * sin(t * 0.29 + 0.6)
        l1x = cx + sw * 0.30 * sin(t * 0.17 + 2.4)
        l1y = cy + sh * 0.22 * sin(t * 0.25 + 3.1)

        n_boids = len(boids)
        vis_counts: list[int] = [0] * n_boids

        for i in range(n_boids):
            b = boids[i]
            bx = b.x
            by = b.y
            bvx = b.vx
            bvy = b.vy
            fwd_x = b.dir_x
            fwd_y = b.dir_y

            sep_x = 0.0
            sep_y = 0.0
            ali_x = 0.0
            ali_y = 0.0
            coh_x = 0.0
            coh_y = 0.0
            n_vis = 0
            n_sep = 0

            for j in range(n_boids):
                if i == j:
                    continue
                o = boids[j]
                dx = bx - o.x
                dy = by - o.y
                d2 = dx * dx + dy * dy
                if d2 < vr2 and d2 > 1e-6:
                    d = sqrt(d2)
                    if d2 < sr2:
                        strength = (sep_range - d) / sep_range
                        push = (strength * strength * 1.4 + strength * 0.4) / d
                        sep_x += dx * push
                        sep_y += dy * push
                        n_sep += 1
                    to_ox = -dx / d
                    to_oy = -dy / d
                    if (fwd_x * to_ox + fwd_y * to_oy) >= fov_cos:
                        ali_x += o.vx
                        ali_y += o.vy
                        coh_x += o.x
                        coh_y += o.y
                        n_vis += 1

            vis_counts[i] = n_vis
            ax = 0.0
            ay = 0.0
            if n_vis > 0:
                inv_n = 1.0 / n_vis
                ax += (ali_x * inv_n - bvx) * w_ali
                ay += (ali_y * inv_n - bvy) * w_ali
                ax += (coh_x * inv_n - bx) * w_coh
                ay += (coh_y * inv_n - by) * w_coh

            # Delikatny dryf osobisty zapobiega zamieraniu ławicy w prostej linii
            wander = sin(t * 0.72 + b.phase) * 0.65 + cos(t * 0.37 + b.phase * 1.9) * 0.35
            ax += (-fwd_y) * wander * wander_amp
            ay += fwd_x * wander * wander_amp

            # Dwa powolne nurty Lissajous dzielą i łączą wstęgi grotów
            if w_lure > 0.0:
                lx, ly = (l0x, l0y) if b.group == 0 else (l1x, l1y)
                dxl = lx - bx
                dyl = ly - by
                dl = hypot(dxl, dyl)
                if dl > 20.0:
                    pull = min(1.0, dl / lure_norm) * max_steer * w_lure
                    ax += (dxl / dl) * pull
                    ay += (dyl / dl) * pull

            # Ograniczamy siłę sterującą stada przed separacją i zakrętem przy brzegu
            a_mag = hypot(ax, ay)
            if a_mag > max_steer:
                sc = max_steer / a_mag
                ax *= sc
                ay *= sc

            if n_sep > 0:
                sx_f = sep_x * sep_gain
                sy_f = sep_y * sep_gain
                s_mag = hypot(sx_f, sy_f)
                if s_mag > sep_cap:
                    sc = sep_cap / s_mag
                    sx_f *= sc
                    sy_f *= sc
                ax += sx_f
                ay += sy_f

            # Miękki nawrót przy krawędziach (brak teleportacji i przeciętych smug)
            if bx < margin_x:
                ax += turn_factor * ((margin_x - bx) / margin_x + 0.15)
            elif bx > sw - margin_x:
                ax -= turn_factor * ((bx - (sw - margin_x)) / margin_x + 0.15)
            if by < margin_y:
                ay += turn_factor * ((margin_y - by) / margin_y + 0.15)
            elif by > sh - bottom_guard:
                ay -= turn_factor * ((by - (sh - bottom_guard)) / bottom_guard + 0.15)

            b.vx_next = bvx + ax * dt
            b.vy_next = bvy + ay * dt

        # 3. Integracja prędkości, kierunku i błysku podczas zakrętu
        glow_blend = min(1.0, dt * 6.0)
        for i in range(n_boids):
            b = boids[i]
            vx = b.vx_next
            vy = b.vy_next
            spd = hypot(vx, vy)
            if spd > b.max_spd:
                sc = b.max_spd / spd
                vx *= sc
                vy *= sc
                spd = b.max_spd
            elif spd < b.min_spd:
                if spd < 1e-4:
                    vx = b.dir_x * b.min_spd
                    vy = b.dir_y * b.min_spd
                else:
                    sc = b.min_spd / spd
                    vx *= sc
                    vy *= sc
                spd = b.min_spd

            new_dx = vx / spd
            new_dy = vy / spd
            if BANK_GLOW:
                turn_rate = abs(b.dir_x * new_dy - b.dir_y * new_dx) / max(0.005, dt)
                turn_norm = min(1.0, turn_rate * 0.42)
                dens_norm = min(1.0, vis_counts[i] / 12.0)
                target_glow = 0.22 + 0.46 * dens_norm + 0.32 * turn_norm
                b.glow += (target_glow - b.glow) * glow_blend
            else:
                b.glow = 0.55

            b.dir_x = new_dx
            b.dir_y = new_dy
            b.vx = vx
            b.vy = vy
            b.x += vx * dt
            b.y += vy * dt

        sample_acc = float(state["sample_acc"]) + dt
        shift_trails = False
        if sample_acc >= TRAIL_SAMPLE_SEC:
            sample_acc -= TRAIL_SAMPLE_SEC
            shift_trails = True
        state["sample_acc"] = sample_acc
        _draw_boids(shift_trails=shift_trails)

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
        dt = min(0.06, max(0.001, now_mono - float(state["last_mono"])))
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
    run_boids()