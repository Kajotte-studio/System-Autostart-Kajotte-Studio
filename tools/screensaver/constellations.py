#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Constellations Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Konstelacje — dryfujące gwiazdy łączące się cienkimi liniami z pulsami sygnałów.
EN: Constellations — drifting stars linked by hair-thin lines and subtle signal pulses.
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
        "hue_low": 0.435,
        "hue_high": 0.492,
        "sat": 0.68,
        "bg_star": (146, 188, 184),
        "edge": (66, 206, 180),
        "ring": (82, 224, 194),
        "cross": (108, 228, 202),
        "signal": (198, 252, 240),
        "brand": (92, 236, 204),
    },
    "ice": {
        "hue_low": 0.540,
        "hue_high": 0.598,
        "sat": 0.58,
        "bg_star": (152, 182, 212),
        "edge": (92, 168, 228),
        "ring": (122, 192, 240),
        "cross": (154, 212, 248),
        "signal": (222, 244, 255),
        "brand": (132, 204, 240),
    },
    "amber": {
        "hue_low": 0.072,
        "hue_high": 0.118,
        "sat": 0.72,
        "bg_star": (204, 174, 134),
        "edge": (218, 148, 56),
        "ring": (236, 170, 74),
        "cross": (244, 192, 112),
        "signal": (255, 236, 194),
        "brand": (244, 174, 72),
    },
    "mono": {
        "hue_low": 0.55,
        "hue_high": 0.55,
        "sat": 0.04,
        "bg_star": (162, 168, 174),
        "edge": (162, 170, 178),
        "ring": (188, 194, 202),
        "cross": (204, 210, 216),
        "signal": (242, 244, 248),
        "brand": (204, 212, 222),
    },
}

# Gęstość, ruch i elementy wizualne / Density, motion, and visual details
NODE_COUNT = 64              # liczba aktywnych gwiazd-węzłów (najlepiej 48..76)
DRIFT_SPEED = 15.0           # bazowa prędkość dryfu węzłów (px/s dla 1080p)
EDGE_FALLOFF = 1.75          # krzywa wygasania linii przy zbliżaniu do maksymalnego zasięgu
EDGE_ALPHA_MAX = 0.44        # maksymalna jasność połączeń (napis pozostaje czytelny)
MAX_EDGES = 200              # stała pula linii Canvas (zero alokacji w pętli tick)

SHOW_BG_STARS = True         # odległe, niepołączone tło gwiazd z powolnym migotaniem
SHOW_RINGS = True            # cienki pierścień wokół gwiazd tworzących węzły konstelacji
RING_MIN_DEGREE = 2          # od ilu połączeń zapala się pierścień wokół gwiazdy
SHOW_CROSSHAIRS = True       # dyskretny celownik astronomiczny na głównych węzłach
CROSSHAIR_MIN_DEGREE = 3     # od ilu połączeń pojawia się celownik na głównej gwieździe
SHOW_SIGNALS = True          # subtelne impulsy światła sunące po aktywnych liniach
SIGNAL_COUNT = 3             # maksymalna liczba jednoczesnych impulsów
SIGNAL_TRAIL_STEPS = 4       # liczba wygasających segmentów śladu za impulsem

EDGE_LEVELS = 48
RING_LEVELS = 24
CORE_LEVELS = 24
BG_STAR_LEVELS = 20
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
_BG_STAR_RGB: tuple[int, int, int] = _PAL["bg_star"]  # type: ignore[assignment]
_EDGE_RGB: tuple[int, int, int] = _PAL["edge"]        # type: ignore[assignment]
_RING_RGB: tuple[int, int, int] = _PAL["ring"]        # type: ignore[assignment]
_CROSS_RGB: tuple[int, int, int] = _PAL["cross"]      # type: ignore[assignment]
_SIGNAL_RGB: tuple[int, int, int] = _PAL["signal"]    # type: ignore[assignment]
_BRAND_RGB: tuple[int, int, int] = _PAL["brand"]      # type: ignore[assignment]

EDGE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_EDGE_RGB, _BG_RGB, EDGE_ALPHA_MAX * (i / EDGE_LEVELS))
    for i in range(EDGE_LEVELS + 1)
)
RING_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_RING_RGB, _BG_RGB, 0.42 * (i / RING_LEVELS))
    for i in range(RING_LEVELS + 1)
)
CROSS_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_CROSS_RGB, _BG_RGB, 0.36 * (i / RING_LEVELS))
    for i in range(RING_LEVELS + 1)
)
BG_STAR_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_BG_STAR_RGB, _BG_RGB, 0.08 + 0.30 * (i / BG_STAR_LEVELS))
    for i in range(BG_STAR_LEVELS + 1)
)
SIGNAL_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_SIGNAL_RGB, _BG_RGB, 0.88 * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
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


class _BgStar:
    __slots__ = ("nx", "ny", "radius", "base", "speed", "phase", "item_id", "last_lvl")

    def __init__(self) -> None:
        self.nx = random.random()
        self.ny = random.random()
        self.radius = random.uniform(0.55, 1.15)
        self.base = random.uniform(0.18, 0.78)
        self.speed = random.uniform(0.28, 0.85)
        self.phase = random.uniform(0.0, math.tau)
        self.item_id = 0
        self.last_lvl = -1


class _Node:
    __slots__ = (
        "x",
        "y",
        "vx",
        "vy",
        "depth",
        "is_major",
        "radius",
        "hue",
        "tw_speed",
        "tw_phase",
        "core_lut",
        "core_id",
        "ring_id",
        "cross_h_id",
        "cross_v_id",
        "last_core_lvl",
        "last_ring_lvl",
        "last_cross_lvl",
        "ring_vis",
        "cross_vis",
    )

    def __init__(
        self,
        x: float,
        y: float,
        speed_px: float,
        geom_scale: float,
    ) -> None:
        self.x = x
        self.y = y
        self.depth = random.uniform(0.58, 1.0)
        angle = random.uniform(0.0, math.tau)
        spd = speed_px * self.depth * random.uniform(0.55, 1.25)
        self.vx = math.cos(angle) * spd
        self.vy = math.sin(angle) * spd
        self.is_major = random.random() < 0.22
        base_r = random.uniform(2.55, 3.35) if self.is_major else random.uniform(1.55, 2.35)
        self.radius = max(1.3, base_r * (0.72 + 0.28 * self.depth) * geom_scale)
        self.hue = random.uniform(_HUE_LOW, _HUE_HIGH)
        self.tw_speed = random.uniform(0.45, 1.15)
        self.tw_phase = random.uniform(0.0, math.tau)

        # Paleta jasności rdzenia (reaguje na migotanie i liczbę aktywnych połączeń)
        val_min = 0.34 * self.depth + (0.14 if self.is_major else 0.0)
        self.core_lut = tuple(
            _rgb_hex(
                _hsv_rgb(
                    self.hue,
                    max(0.0, _BASE_SAT * (1.0 - 0.52 * (lvl / CORE_LEVELS))),
                    min(1.0, val_min + (0.98 - val_min) * (lvl / CORE_LEVELS)),
                )
            )
            for lvl in range(CORE_LEVELS + 1)
        )
        self.core_id = 0
        self.ring_id = 0
        self.cross_h_id = 0
        self.cross_v_id = 0
        self.last_core_lvl = -1
        self.last_ring_lvl = 0
        self.last_cross_lvl = 0
        self.ring_vis = False
        self.cross_vis = False


class _Signal:
    __slots__ = (
        "active",
        "src",
        "dst",
        "progress",
        "duration",
        "cooldown",
        "head_id",
        "trail_ids",
        "visible",
        "last_head_lvl",
        "last_trail_lvls",
    )

    def __init__(self, initial_cooldown: float) -> None:
        self.active = False
        self.src = 0
        self.dst = 0
        self.progress = 0.0
        self.duration = 1.4
        self.cooldown = initial_cooldown
        self.head_id = 0
        self.trail_ids: list[int] = []
        self.visible = False
        self.last_head_lvl = 0
        self.last_trail_lvls: list[int] = [0] * SIGNAL_TRAIL_STEPS


def _compute_layout_params(sw: float, sh: float) -> tuple[int, float, float]:
    """Wyznacza liczbę węzłów, zasięg połączeń i margines miękkiego zawijania."""
    node_count = max(16, NODE_COUNT)
    min_dim = min(sw, sh)
    scale_factor = math.sqrt((sw * sh) / (1920.0 * 1080.0))
    connect_dist = max(145.0, min(min_dim * 0.29, 255.0 * scale_factor))
    pad = connect_dist * 1.12
    return node_count, connect_dist, pad


def run_constellations() -> None:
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

    bg_stars: list[_BgStar] = []
    nodes: list[_Node] = []
    degrees: list[int] = []
    edge_ids: list[int] = []
    edge_last_lvls: list[int] = []
    signals: list[_Signal] = []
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
        "connect_dist": 255.0,
        "connect_dist_sq": 65025.0,
        "pad": 285.6,
        "prev_active_edges": 0,
        "anim_t": 0.0,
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

    def _hide_signal(sig: _Signal) -> None:
        if sig.visible:
            sig.visible = False
            canvas.itemconfigure(sig.head_id, state="hidden")
            sig.last_head_lvl = 0
            for idx, tid in enumerate(sig.trail_ids):
                if sig.last_trail_lvls[idx] != 0:
                    canvas.itemconfigure(tid, state="hidden")
                    sig.last_trail_lvls[idx] = 0

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        bg_stars.clear()
        nodes.clear()
        degrees.clear()
        edge_ids.clear()
        edge_last_lvls.clear()
        signals.clear()

        geom_scale = max(0.62, min(2.05, sh / 1080.0))
        brand_scale = max(0.78, min(1.32, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        node_count, connect_dist, pad = _compute_layout_params(sw, sh)
        speed_px = DRIFT_SPEED * geom_scale

        state["sw"] = sw
        state["sh"] = sh
        state["scale"] = geom_scale
        state["brand_scale"] = brand_scale
        state["thin_width"] = thin_w
        state["connect_dist"] = connect_dist
        state["connect_dist_sq"] = connect_dist * connect_dist
        state["pad"] = pad
        state["prev_active_edges"] = 0
        state["brand_visible"] = False
        state["brand_last_level"] = -1

        create_oval = canvas.create_oval
        create_line = canvas.create_line

        # 1. Warstwa najniższa: odległe gwiazdy tła (nie łączą się w konstelacje)
        if SHOW_BG_STARS:
            bg_count = max(65, min(150, int(round((sw * sh) / 18000.0))))
            for _ in range(bg_count):
                star = _BgStar()
                sx = star.nx * sw
                sy = star.ny * sh
                sr = star.radius * geom_scale
                lvl = max(0, min(BG_STAR_LEVELS, int(round(star.base * BG_STAR_LEVELS))))
                star.last_lvl = lvl
                star.item_id = create_oval(
                    sx - sr,
                    sy - sr,
                    sx + sr,
                    sy + sr,
                    fill=BG_STAR_LUT[lvl],
                    outline="",
                )
                bg_stars.append(star)

        # 2. Stała pula linii połączeń (ukryte do momentu zbliżenia pary węzłów)
        for _ in range(MAX_EDGES):
            edge_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    state="hidden",
                )
            )
            edge_last_lvls.append(-1)

        # 3. Subtelne impulsy światła wędrujące pod rdzeniami po aktywnych liniach
        if SHOW_SIGNALS and SIGNAL_COUNT > 0:
            for k in range(SIGNAL_COUNT):
                sig = _Signal(initial_cooldown=0.9 + k * 1.4 + random.uniform(0.0, 0.8))
                for _s in range(SIGNAL_TRAIL_STEPS):
                    sig.trail_ids.append(
                        create_line(
                            0, 0, 1, 0,
                            fill=BG_COLOR,
                            width=thin_w,
                            capstyle=tk.ROUND,
                            state="hidden",
                        )
                    )
                sig.head_id = create_oval(
                    0, 0, 1, 1,
                    fill=BG_COLOR,
                    outline="",
                    state="hidden",
                )
                signals.append(sig)

        # 4. Węzły konstelacji (pierścienie i celowniki pod rdzeniami)
        for _ in range(node_count):
            nx = random.uniform(-pad, sw + pad)
            ny = random.uniform(-pad, sh + pad)
            nodes.append(_Node(nx, ny, speed_px, geom_scale))
            degrees.append(0)

        if SHOW_RINGS:
            for node in nodes:
                node.ring_id = create_oval(
                    0, 0, 1, 1,
                    fill="",
                    outline=BG_COLOR,
                    width=thin_w,
                    state="hidden",
                )

        if SHOW_CROSSHAIRS:
            for node in nodes:
                if node.is_major:
                    node.cross_h_id = create_line(
                        0, 0, 1, 0,
                        fill=BG_COLOR,
                        width=thin_w,
                        capstyle=tk.ROUND,
                        state="hidden",
                    )
                    node.cross_v_id = create_line(
                        0, 0, 0, 1,
                        fill=BG_COLOR,
                        width=thin_w,
                        capstyle=tk.ROUND,
                        state="hidden",
                    )

        for node in nodes:
            node.core_id = create_oval(
                0, 0, 1, 1,
                fill=node.core_lut[0],
                outline="",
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

    def _update_frame(dt: float, t: float) -> None:
        sw = float(state["sw"])
        sh = float(state["sh"])
        pad = float(state["pad"])
        max_dist = float(state["connect_dist"])
        max_dist_sq = float(state["connect_dist_sq"])
        geom_scale = float(state["scale"])
        wrap_w = sw + pad * 2.0
        wrap_h = sh + pad * 2.0
        left_b = -pad
        right_b = sw + pad
        top_b = -pad
        bot_b = sh + pad

        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        sin = math.sin
        sqrt = math.sqrt

        # 1. Delikatne oddychanie odległych gwiazd tła
        for star in bg_stars:
            tw = 0.45 + 0.55 * (0.5 + 0.5 * sin(t * star.speed + star.phase))
            lvl = int(round(star.base * tw * BG_STAR_LEVELS))
            if lvl < 0:
                lvl = 0
            elif lvl > BG_STAR_LEVELS:
                lvl = BG_STAR_LEVELS
            if lvl != star.last_lvl:
                star.last_lvl = lvl
                itemconfigure(star.item_id, fill=BG_STAR_LUT[lvl])

        # 2. Płynny dryf węzłów z miękkim zawijaniem daleko poza ekranem
        node_count = len(nodes)
        for i in range(node_count):
            n = nodes[i]
            nx = n.x + n.vx * dt
            ny = n.y + n.vy * dt
            if nx < left_b:
                nx += wrap_w
            elif nx > right_b:
                nx -= wrap_w
            if ny < top_b:
                ny += wrap_h
            elif ny > bot_b:
                ny -= wrap_h
            n.x = nx
            n.y = ny
            degrees[i] = 0

        # 3. Wyznaczenie widocznych połączeń (pary w zasięgu max_dist)
        visible_edges: list[tuple[float, int, int, float, float, float, float]] = []
        for i in range(node_count):
            ni = nodes[i]
            xi, yi = ni.x, ni.y
            for j in range(i + 1, node_count):
                nj = nodes[j]
                dx = xi - nj.x
                dy = yi - nj.y
                d2 = dx * dx + dy * dy
                if d2 < max_dist_sq:
                    degrees[i] += 1
                    degrees[j] += 1
                    xj, yj = nj.x, nj.y
                    # Pomijamy linie całkowicie poza kadrem, oszczędzając sloty Canvas
                    if (
                        (xi < -4.0 and xj < -4.0)
                        or (xi > sw + 4.0 and xj > sw + 4.0)
                        or (yi < -4.0 and yj < -4.0)
                        or (yi > sh + 4.0 and yj > sh + 4.0)
                    ):
                        continue
                    visible_edges.append((d2, i, j, xi, yi, xj, yj))

        if len(visible_edges) > MAX_EDGES:
            visible_edges.sort(key=lambda e: e[0])
            visible_edges = visible_edges[:MAX_EDGES]

        # 4. Aktualizacja puli linii
        used = len(visible_edges)
        inv_dist = 1.0 / max(1.0, max_dist)
        for slot in range(used):
            d2, i, j, xi, yi, xj, yj = visible_edges[slot]
            norm = 1.0 - (sqrt(d2) * inv_dist)
            if norm <= 0.0:
                lvl = 0
            else:
                depth_mul = 0.62 + 0.38 * min(nodes[i].depth, nodes[j].depth)
                lvl = int(round((norm ** EDGE_FALLOFF) * depth_mul * EDGE_LEVELS))
            if lvl <= 0:
                if edge_last_lvls[slot] != 0:
                    itemconfigure(edge_ids[slot], state="hidden")
                    edge_last_lvls[slot] = 0
                continue
            if lvl > EDGE_LEVELS:
                lvl = EDGE_LEVELS

            eid = edge_ids[slot]
            coords(eid, xi, yi, xj, yj)
            prev_lvl = edge_last_lvls[slot]
            if prev_lvl <= 0:
                itemconfigure(eid, fill=EDGE_LUT[lvl], state="normal")
            elif prev_lvl != lvl:
                itemconfigure(eid, fill=EDGE_LUT[lvl])
            edge_last_lvls[slot] = lvl

        prev_used = int(state["prev_active_edges"])
        for slot in range(used, prev_used):
            if edge_last_lvls[slot] != 0:
                itemconfigure(edge_ids[slot], state="hidden")
                edge_last_lvls[slot] = 0
        state["prev_active_edges"] = used

        # 5. Subtelne impulsy światła jadące po losowych aktywnych krawędziach
        if signals:
            hr = max(1.5, 2.15 * geom_scale)
            trail_span = 0.085
            for sig in signals:
                if not sig.active:
                    sig.cooldown -= dt
                    if sig.cooldown <= 0.0 and used > 0:
                        _d2, a, b, _ax, _ay, _bx, _by = random.choice(visible_edges)
                        if random.random() < 0.5:
                            a, b = b, a
                        sig.src = a
                        sig.dst = b
                        sig.progress = 0.0
                        sig.duration = random.uniform(1.15, 2.05)
                        sig.active = True
                    continue

                sig.progress += dt / sig.duration
                na = nodes[sig.src]
                nb = nodes[sig.dst]
                dx = nb.x - na.x
                dy = nb.y - na.y
                d2 = dx * dx + dy * dy
                if sig.progress >= 1.0 or d2 >= max_dist_sq or d2 < 25.0:
                    sig.active = False
                    sig.cooldown = random.uniform(1.2, 3.6)
                    _hide_signal(sig)
                    continue

                dist_ratio = 1.0 - (sqrt(d2) * inv_dist)
                edge_env = min(1.0, dist_ratio * 2.6)
                flight_env = sin(math.pi * sig.progress)
                head_lvl = int(round(edge_env * flight_env * BRIGHTNESS_LEVELS))
                head_lvl = max(0, min(BRIGHTNESS_LEVELS, head_lvl))
                if head_lvl <= 1:
                    _hide_signal(sig)
                    continue

                hx = na.x + dx * sig.progress
                hy = na.y + dy * sig.progress
                coords(sig.head_id, hx - hr, hy - hr, hx + hr, hy + hr)
                if not sig.visible:
                    sig.visible = True
                    itemconfigure(sig.head_id, fill=SIGNAL_LUT[head_lvl], state="normal")
                elif head_lvl != sig.last_head_lvl:
                    itemconfigure(sig.head_id, fill=SIGNAL_LUT[head_lvl])
                sig.last_head_lvl = head_lvl

                px = hx
                py = hy
                prev_p = sig.progress
                for s_idx in range(SIGNAL_TRAIL_STEPS):
                    p_back = max(0.0, sig.progress - (s_idx + 1) * trail_span)
                    tx = na.x + dx * p_back
                    ty = na.y + dy * p_back
                    t_weight = (1.0 - (s_idx + 1) / (SIGNAL_TRAIL_STEPS + 1)) ** 1.35
                    t_lvl = int(round(head_lvl * 0.72 * t_weight))
                    tid = sig.trail_ids[s_idx]
                    if p_back >= prev_p or t_lvl <= 0:
                        if sig.last_trail_lvls[s_idx] != 0:
                            itemconfigure(tid, state="hidden")
                            sig.last_trail_lvls[s_idx] = 0
                    else:
                        coords(tid, tx, ty, px, py)
                        if sig.last_trail_lvls[s_idx] == 0:
                            itemconfigure(tid, fill=SIGNAL_LUT[t_lvl], state="normal")
                        elif sig.last_trail_lvls[s_idx] != t_lvl:
                            itemconfigure(tid, fill=SIGNAL_LUT[t_lvl])
                        sig.last_trail_lvls[s_idx] = t_lvl
                    px = tx
                    py = ty
                    prev_p = p_back

        # 6. Rdzenie gwiazd, dynamiczne pierścienie i krótkie celowniki na węzłach
        for i in range(node_count):
            n = nodes[i]
            deg = degrees[i]
            r = n.radius
            nx, ny = n.x, n.y

            coords(n.core_id, nx - r, ny - r, nx + r, ny + r)
            tw = 0.76 + 0.24 * (0.5 + 0.5 * sin(t * n.tw_speed + n.tw_phase))
            deg_boost = min(1.0, deg / 5.0)
            core_lvl = int(round((0.36 + 0.64 * deg_boost) * tw * CORE_LEVELS))
            if core_lvl < 0:
                core_lvl = 0
            elif core_lvl > CORE_LEVELS:
                core_lvl = CORE_LEVELS
            if core_lvl != n.last_core_lvl:
                n.last_core_lvl = core_lvl
                itemconfigure(n.core_id, fill=n.core_lut[core_lvl])

            if n.ring_id:
                if deg >= RING_MIN_DEGREE:
                    ring_t = min(1.0, (deg - RING_MIN_DEGREE + 1) / 4.0)
                    r_lvl = max(1, min(RING_LEVELS, int(round(ring_t * RING_LEVELS))))
                    rr = r * 2.15 + (0.65 * geom_scale if deg >= 4 else 0.0)
                    coords(n.ring_id, nx - rr, ny - rr, nx + rr, ny + rr)
                    if not n.ring_vis:
                        n.ring_vis = True
                        itemconfigure(n.ring_id, outline=RING_LUT[r_lvl], state="normal")
                    elif r_lvl != n.last_ring_lvl:
                        itemconfigure(n.ring_id, outline=RING_LUT[r_lvl])
                    n.last_ring_lvl = r_lvl
                elif n.ring_vis:
                    n.ring_vis = False
                    n.last_ring_lvl = 0
                    itemconfigure(n.ring_id, state="hidden")

            if n.cross_h_id:
                if deg >= CROSSHAIR_MIN_DEGREE:
                    cross_t = min(1.0, (deg - CROSSHAIR_MIN_DEGREE + 1) / 3.0)
                    c_lvl = max(1, min(RING_LEVELS, int(round(cross_t * RING_LEVELS))))
                    arm = r * 4.2
                    coords(n.cross_h_id, nx - arm, ny, nx + arm, ny)
                    coords(n.cross_v_id, nx, ny - arm, nx, ny + arm)
                    if not n.cross_vis:
                        n.cross_vis = True
                        col = CROSS_LUT[c_lvl]
                        itemconfigure(n.cross_h_id, fill=col, state="normal")
                        itemconfigure(n.cross_v_id, fill=col, state="normal")
                    elif c_lvl != n.last_cross_lvl:
                        col = CROSS_LUT[c_lvl]
                        itemconfigure(n.cross_h_id, fill=col)
                        itemconfigure(n.cross_v_id, fill=col)
                    n.last_cross_lvl = c_lvl
                elif n.cross_vis:
                    n.cross_vis = False
                    n.last_cross_lvl = 0
                    itemconfigure(n.cross_h_id, state="hidden")
                    itemconfigure(n.cross_v_id, state="hidden")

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
    run_constellations()