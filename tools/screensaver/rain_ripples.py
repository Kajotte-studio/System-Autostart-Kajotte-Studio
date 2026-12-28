#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Rain Ripples Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczne kręgi na wodzie — spokojne, przecinające się fale po kroplach deszczu.
EN: Minimalist rain ripples screensaver — calm, overlapping concentric water waves.
"""

from __future__ import annotations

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

# Wybór palety: "aqua" (Kajotte Studio green aqua) | "rain" (chłodny błękit) | "moonlight" (srebro)
THEME = "aqua"
BG_COLOR = "#000000"  # np. "#03080a" dla bardzo ciemnej tafli wody

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "body": (48, 198, 172),
        "crest": (196, 246, 236),
        "brand": (82, 224, 192),
    },
    "rain": {
        "body": (96, 152, 208),
        "crest": (210, 228, 248),
        "brand": (132, 178, 218),
    },
    "moonlight": {
        "body": (166, 176, 188),
        "crest": (238, 242, 248),
        "brand": (176, 186, 198),
    },
}

# Parametry kropli i fal / Drop cadence and ripple geometry
MAX_DROPS = 16
RINGS_PER_DROP = 4
PERSPECTIVE_Y = 1.0          # 1.0 = widok z góry (koła); np. 0.60 = perspektywa tafli
DROP_INTERVAL_MIN = 0.85     # sekundy między kolejnymi kroplami
DROP_INTERVAL_MAX = 2.65
CLUSTER_CHANCE = 0.24        # szansa na drugą pobliską kroplę (naturalne przecięcia fal)
CLUSTER_DELAY_MIN = 0.30
CLUSTER_DELAY_MAX = 0.72
SPLASH_DURATION = 0.34       # czas trwania błysku w punkcie uderzenia kropli
BRIGHTNESS_LEVELS = 64
INITIAL_AGES = (0.35, 1.55, 2.95)  # wstępne fale widoczne od pierwszej klatki

# Animowany znak wodny Kajotte Studio / Animated brand watermark
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "bottom"    # "bottom" | "roam" (zmiana narożnika) | "center"
BRAND_ALPHA = 0.42
BRAND_LINE_ALPHA = 0.24
BRAND_INIT_DELAY_SEC = 1.6   # chwila czystej tafli zanim napis pojawi się pierwszy raz
BRAND_FADE_IN_SEC = 2.6
BRAND_HOLD_SEC = 4.2
BRAND_FADE_OUT_SEC = 3.2
BRAND_HIDDEN_SEC = 5.5


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 6:
        try:
            return (
                int(cleaned[0:2], 16),
                int(cleaned[2:4], 16),
                int(cleaned[4:6], 16),
            )
        except ValueError:
            pass
    return (0, 0, 0)


def _blend_rgb(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> str:
    """Miesza kolor pierwszoplanowy z kolorem tła."""
    t = max(0.0, min(1.0, amount))
    r = max(0, min(255, int(round(bg[0] + (fg[0] - bg[0]) * t))))
    g = max(0, min(255, int(round(bg[1] + (fg[1] - bg[1]) * t))))
    b = max(0, min(255, int(round(bg[2] + (fg[2] - bg[2]) * t))))
    return f"#{r:02x}{g:02x}{b:02x}"


def _build_ripple_lut(
    body_rgb: tuple[int, int, int],
    crest_rgb: tuple[int, int, int],
    bg_rgb: tuple[int, int, int],
) -> tuple[str, ...]:
    """Tworzy paletę zanikania z delikatnym rozjaśnieniem przy samym grzbiecie młodej fali."""
    lut: list[str] = []
    for i in range(BRIGHTNESS_LEVELS + 1):
        t = i / BRIGHTNESS_LEVELS
        mix = max(0.0, (t - 0.55) / 0.45) * 0.65
        rgb = (
            body_rgb[0] + (crest_rgb[0] - body_rgb[0]) * mix,
            body_rgb[1] + (crest_rgb[1] - body_rgb[1]) * mix,
            body_rgb[2] + (crest_rgb[2] - body_rgb[2]) * mix,
        )
        lut.append(_blend_rgb(rgb, bg_rgb, t))
    return tuple(lut)


def _build_splash_lut(
    crest_rgb: tuple[int, int, int],
    bg_rgb: tuple[int, int, int],
) -> tuple[str, ...]:
    """Tworzy paletę dla błysku uderzenia kropli (lekki biały refleks w centrum)."""
    lut: list[str] = []
    for i in range(BRIGHTNESS_LEVELS + 1):
        t = i / BRIGHTNESS_LEVELS
        mix = (t ** 1.4) * 0.45
        rgb = (
            crest_rgb[0] + (255.0 - crest_rgb[0]) * mix,
            crest_rgb[1] + (255.0 - crest_rgb[1]) * mix,
            crest_rgb[2] + (255.0 - crest_rgb[2]) * mix,
        )
        lut.append(_blend_rgb(rgb, bg_rgb, t))
    return tuple(lut)


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PALETTE = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
RIPPLE_LUT = _build_ripple_lut(_PALETTE["body"], _PALETTE["crest"], _BG_RGB)
SPLASH_LUT = _build_splash_lut(_PALETTE["crest"], _BG_RGB)
BRAND_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PALETTE["brand"], _BG_RGB, BRAND_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)
BRAND_LINE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PALETTE["brand"], _BG_RGB, BRAND_LINE_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)

_FADE_IN_SEC = max(0.0, BRAND_FADE_IN_SEC)
_HOLD_SEC = max(0.0, BRAND_HOLD_SEC)
_FADE_OUT_SEC = max(0.0, BRAND_FADE_OUT_SEC)
_HIDDEN_SEC = max(0.0, BRAND_HIDDEN_SEC)
BRAND_CYCLE_SEC = _FADE_IN_SEC + _HOLD_SEC + _FADE_OUT_SEC + _HIDDEN_SEC

PERSP_Y = max(0.35, min(1.2, PERSPECTIVE_Y))
RING_COUNT = max(1, RINGS_PER_DROP)
RING_ENERGY_TABLE: tuple[float, ...] = tuple(0.68 ** i for i in range(RING_COUNT))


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


class _Ring:
    __slots__ = ("item_id", "visible", "last_color", "last_width")

    def __init__(self) -> None:
        self.item_id = 0
        self.visible = False
        self.last_color = BG_COLOR
        self.last_width = 1


class _RippleDrop:
    __slots__ = (
        "active",
        "x",
        "y",
        "age",
        "max_r",
        "strength",
        "brightness",
        "active_rings",
        "ring_delays",
        "ring_lifes",
        "splash_id",
        "splash_visible",
        "splash_last_color",
        "rings",
    )

    def __init__(self) -> None:
        self.active = False
        self.x = 0.0
        self.y = 0.0
        self.age = 0.0
        self.max_r = 140.0
        self.strength = 1.0
        self.brightness = 0.85
        self.active_rings = RING_COUNT
        self.ring_delays: list[float] = [0.0] * RING_COUNT
        self.ring_lifes: list[float] = [3.5] * RING_COUNT
        self.splash_id = 0
        self.splash_visible = False
        self.splash_last_color = BG_COLOR
        self.rings: list[_Ring] = [_Ring() for _ in range(RING_COUNT)]


def _spawn_drop(
    drop: _RippleDrop,
    sw: float,
    sh: float,
    min_dim: float,
    origin: tuple[float, float] | None = None,
    initial_age: float = 0.0,
) -> None:
    margin_x = sw * 0.075
    margin_top = sh * 0.09
    margin_bottom = sh * 0.11

    lo_x = margin_x
    hi_x = max(lo_x + 1.0, sw - margin_x)
    lo_y = margin_top
    hi_y = max(lo_y + 1.0, sh - margin_bottom)

    if origin is not None:
        ang = random.uniform(0.0, math.tau)
        dist = min_dim * random.uniform(0.055, 0.145)
        px = origin[0] + math.cos(ang) * dist
        py = origin[1] + math.sin(ang) * dist * PERSP_Y
        px = max(lo_x, min(hi_x, px))
        py = max(lo_y, min(hi_y, py))
    else:
        px = random.uniform(lo_x, hi_x)
        py = random.uniform(lo_y, hi_y)

    strength = random.uniform(0.76, 1.08)
    max_r = min_dim * random.uniform(0.115, 0.220) * strength
    duration = random.uniform(3.8, 5.4) * (0.85 + 0.15 * strength)
    brightness = min(0.95, 0.62 + 0.28 * ((strength - 0.76) / 0.32))

    if RING_COUNT >= 3 and strength < 0.86:
        active_rings = RING_COUNT - 1
    else:
        active_rings = RING_COUNT

    drop.active = True
    drop.x = px
    drop.y = py
    drop.age = initial_age
    drop.max_r = max_r
    drop.strength = strength
    drop.brightness = brightness
    drop.active_rings = active_rings

    for i in range(RING_COUNT):
        drop.ring_delays[i] = i * (0.28 + 0.06 * i) * (0.88 + 0.12 * strength)
        drop.ring_lifes[i] = max(0.8, duration * (1.0 - 0.10 * min(i, 5)))


def run_rain_ripples() -> None:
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

    drops: list[_RippleDrop] = [_RippleDrop() for _ in range(MAX_DROPS)]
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
        "min_dim": 1080.0,
        "scale": 1.0,
        "lead_width": 2,
        "thin_width": 1,
        "next_spawn": random.uniform(0.55, 1.35),
        "cluster_left": 0,
        "cluster_origin": None,
        "brand_id": None,
        "brand_line_id": None,
        "brand_font": None,
        "brand_text_w": 120.0,
        "brand_text_h": 22.0,
        "brand_scale": 1.0,
        "brand_pos_idx": 0,
        "brand_t": init_brand_t,
        "brand_visible": False,
        "brand_last_level": 0,
    }

    def _compute_metrics(sw: float, sh: float) -> None:
        min_dim = max(320.0, min(sw, sh))
        state["sw"] = sw
        state["sh"] = sh
        state["min_dim"] = min_dim
        state["scale"] = max(0.72, min(1.45, min_dim / 1080.0))
        state["brand_scale"] = max(0.78, min(1.32, sh / 1080.0))
        state["lead_width"] = 2 if sh <= 1440.0 else 3
        state["thin_width"] = 1 if sh <= 1440.0 else 2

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
        if level < 0:
            level = 0
        elif level > BRIGHTNESS_LEVELS:
            level = BRIGHTNESS_LEVELS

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

    def _hide_ring(ring: _Ring) -> None:
        if ring.visible:
            ring.visible = False
            ring.last_color = BG_COLOR
            canvas.itemconfigure(ring.item_id, state="hidden")

    def _hide_splash(drop: _RippleDrop) -> None:
        if drop.splash_visible:
            drop.splash_visible = False
            drop.splash_last_color = BG_COLOR
            canvas.itemconfigure(drop.splash_id, state="hidden")

    def _render_drops() -> None:
        scale = float(state["scale"])
        lead_w = int(state["lead_width"])
        thin_w = int(state["thin_width"])
        sin = math.sin
        pi_half = math.pi * 0.5
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        for drop in drops:
            if not drop.active:
                continue

            age = drop.age
            dx = drop.x
            dy = drop.y
            any_alive = False

            # Błysk w punkcie uderzenia kropli
            if age < SPLASH_DURATION:
                any_alive = True
                sp = age / SPLASH_DURATION
                s_level = int(round(((1.0 - sp) ** 1.45) * drop.brightness * BRIGHTNESS_LEVELS))
                if s_level > BRIGHTNESS_LEVELS:
                    s_level = BRIGHTNESS_LEVELS
                if s_level > 0:
                    sr = max(0.8, (2.7 - 1.55 * sp) * scale * drop.strength)
                    s_col = SPLASH_LUT[s_level]
                    coords(drop.splash_id, dx - sr, dy - sr * PERSP_Y, dx + sr, dy + sr * PERSP_Y)
                    if not drop.splash_visible:
                        drop.splash_visible = True
                        drop.splash_last_color = s_col
                        itemconfigure(drop.splash_id, fill=s_col, state="normal")
                    elif s_col != drop.splash_last_color:
                        drop.splash_last_color = s_col
                        itemconfigure(drop.splash_id, fill=s_col)
                else:
                    _hide_splash(drop)
            else:
                _hide_splash(drop)

            # Koncentryczne kręgi fal
            active_rings = drop.active_rings
            for r_idx in range(RING_COUNT):
                ring = drop.rings[r_idx]
                if r_idx >= active_rings:
                    _hide_ring(ring)
                    continue

                r_age = age - drop.ring_delays[r_idx]
                if r_age < 0.0:
                    any_alive = True
                    _hide_ring(ring)
                    continue

                life = drop.ring_lifes[r_idx]
                if r_age >= life:
                    _hide_ring(ring)
                    continue

                any_alive = True
                p = r_age / life
                rx = drop.max_r * (p ** 0.78) * (1.0 - 0.06 * r_idx)
                if rx < 1.2:
                    _hide_ring(ring)
                    continue

                attack = sin((p / 0.06) * pi_half) if p < 0.06 else 1.0
                decay = (1.0 - p) ** 1.65
                energy = RING_ENERGY_TABLE[r_idx] * drop.brightness * attack * decay
                level = int(round(energy * BRIGHTNESS_LEVELS))
                if level <= 0:
                    _hide_ring(ring)
                    continue
                if level > BRIGHTNESS_LEVELS:
                    level = BRIGHTNESS_LEVELS

                ry = rx * PERSP_Y
                col = RIPPLE_LUT[level]
                width = lead_w if (r_idx == 0 and p < 0.24) else thin_w

                coords(ring.item_id, dx - rx, dy - ry, dx + rx, dy + ry)
                if not ring.visible:
                    ring.visible = True
                    ring.last_color = col
                    ring.last_width = width
                    itemconfigure(ring.item_id, outline=col, width=width, state="normal")
                elif col != ring.last_color and width != ring.last_width:
                    ring.last_color = col
                    ring.last_width = width
                    itemconfigure(ring.item_id, outline=col, width=width)
                elif col != ring.last_color:
                    ring.last_color = col
                    itemconfigure(ring.item_id, outline=col)
                elif width != ring.last_width:
                    ring.last_width = width
                    itemconfigure(ring.item_id, width=width)

            if not any_alive:
                drop.active = False

    def _schedule_next_drop(sw: float, sh: float, min_dim: float) -> None:
        slot: _RippleDrop | None = None
        for drop in drops:
            if not drop.active:
                slot = drop
                break

        if slot is None:
            state["next_spawn"] = 0.25
            return

        cluster_left = int(state["cluster_left"])
        origin: tuple[float, float] | None = None
        if cluster_left > 0:
            raw_origin = state.get("cluster_origin")
            if isinstance(raw_origin, tuple):
                origin = raw_origin  # type: ignore[assignment]
            state["cluster_left"] = cluster_left - 1

        _spawn_drop(slot, sw, sh, min_dim, origin=origin, initial_age=0.0)

        if cluster_left <= 0 and random.random() < CLUSTER_CHANCE:
            state["cluster_left"] = 1
            state["cluster_origin"] = (slot.x, slot.y)
            state["next_spawn"] = random.uniform(CLUSTER_DELAY_MIN, CLUSTER_DELAY_MAX)
        else:
            state["cluster_origin"] = None
            state["next_spawn"] = random.uniform(DROP_INTERVAL_MIN, DROP_INTERVAL_MAX)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _compute_metrics(sw, sh)
        min_dim = float(state["min_dim"])

        create_oval = canvas.create_oval
        # Stała pula obiektów Canvas: pierścienie -> błyski uderzenia -> podpis
        for drop in drops:
            for ring in drop.rings:
                ring.item_id = create_oval(
                    0, 0, 1, 1,
                    fill="",
                    outline=BG_COLOR,
                    width=1,
                    state="hidden",
                )
        for drop in drops:
            drop.splash_id = create_oval(
                0, 0, 1, 1,
                fill=BG_COLOR,
                outline="",
                state="hidden",
            )

        if SHOW_BRAND:
            scale_text = float(state["brand_scale"])
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(12, int(round(16 * scale_text))),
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
                    width=int(state["thin_width"]),
                    capstyle=tk.ROUND,
                    state="hidden",
                )
            _position_brand()
            _render_brand(float(state["brand_t"]))

        # Wstępne rozproszenie kilku fal, żeby ekran nie był pusty na starcie
        prev_origin: tuple[float, float] | None = None
        for idx, init_age in enumerate(INITIAL_AGES):
            if idx >= MAX_DROPS:
                break
            use_origin = prev_origin if idx == 1 else None
            _spawn_drop(
                drops[idx],
                sw,
                sh,
                min_dim,
                origin=use_origin,
                initial_age=init_age,
            )
            prev_origin = (drops[idx].x, drops[idx].y)

        _render_drops()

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
        old_w = float(state["sw"])
        old_h = float(state["sh"])
        old_min = float(state["min_dim"])
        if abs(w - old_w) < 2.0 and abs(h - old_h) < 2.0:
            return

        _compute_metrics(w, h)
        new_min = float(state["min_dim"])
        sx = w / old_w if old_w > 0.0 else 1.0
        sy = h / old_h if old_h > 0.0 else 1.0
        sr = new_min / old_min if old_min > 0.0 else 1.0
        for drop in drops:
            if drop.active:
                drop.x *= sx
                drop.y *= sy
                drop.max_r *= sr
        line_id = state.get("brand_line_id")
        if line_id is not None:
            canvas.itemconfigure(int(line_id), width=int(state["thin_width"]))
        _position_brand()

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

        for drop in drops:
            if drop.active:
                drop.age += dt

        next_spawn = float(state["next_spawn"]) - dt
        if next_spawn <= 0.0:
            _schedule_next_drop(
                float(state["sw"]),
                float(state["sh"]),
                float(state["min_dim"]),
            )
        else:
            state["next_spawn"] = next_spawn

        _render_drops()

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
    run_rain_ripples()