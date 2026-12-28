#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Classic Starfield Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Klasyczny wygaszacz w stylu starego Windows — podróż przez gwiazdy.
EN: Classic old-Windows-style starfield screensaver — flying through space.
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

# Parametry pola gwiazd / Starfield physics
Z_MIN = 0.05
Z_MAX = 1.00
SPEED = 0.22
TRAIL_SECONDS = 0.036
TRAIL_LEN_Z = SPEED * TRAIL_SECONDS
MIN_CENTER_RADIUS_SQ = 0.045 * 0.045
SPAWN_MARGIN = 1.08
OFFSCREEN_MARGIN_PX = 40.0
PREWARM_STEPS = 200
PREWARM_DT = 0.03

# Wygląd i kolorystyka / Visual styling
BG_COLOR = "#000000"
SHOW_BRAND = True
BRAND_TEXT = "Kajotte Studio"
BRAND_BASE_RGB = (146, 198, 224)
BRAND_ALPHA = 0.30

# Odcienie gwiazd (klasyczna biel z subtelną nutą błękitu i ciepłej kości słoniowej)
STAR_TINTS: tuple[tuple[int, int, int], ...] = (
    (255, 255, 255),
    (212, 230, 255),
    (255, 242, 222),
)
BRIGHTNESS_LEVELS = 48


def _color_with_alpha(rgb: tuple[int, int, int], alpha: float) -> str:
    """Miesza kolor RGB z czystą czernią (#000000) w celu uzyskania efektu przezroczystości."""
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _build_palettes() -> tuple[tuple[str, ...], ...]:
    palettes: list[tuple[str, ...]] = []
    for r, g, b in STAR_TINTS:
        levels = tuple(
            f"#{int(round(r * i / BRIGHTNESS_LEVELS)):02x}"
            f"{int(round(g * i / BRIGHTNESS_LEVELS)):02x}"
            f"{int(round(b * i / BRIGHTNESS_LEVELS)):02x}"
            for i in range(BRIGHTNESS_LEVELS + 1)
        )
        palettes.append(levels)
    return tuple(palettes)


STAR_PALETTES = _build_palettes()
COL_BRAND = _color_with_alpha(BRAND_BASE_RGB, BRAND_ALPHA)


def _pick_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _pick_palette_index() -> int:
    roll = random.random() # nosec B311
    if roll < 0.70:
        return 0
    if roll < 0.88:
        return 1
    return 2


class _Star:
    __slots__ = (
        "x",
        "y",
        "z",
        "z_spawn",
        "pal_idx",
        "item_id",
        "last_color",
        "last_width",
    )

    def __init__(self) -> None:
        self.x = 0.0
        self.y = 0.0
        self.z = 1.0
        self.z_spawn = 1.0
        self.pal_idx = 0
        self.item_id = 0
        self.last_color = BG_COLOR
        self.last_width = 1


def _respawn_star(star: _Star, aspect: float) -> None:
    span_x = SPAWN_MARGIN
    span_y = aspect * SPAWN_MARGIN
    while True:
        x = random.uniform(-span_x, span_x)
        y = random.uniform(-span_y, span_y)
        if x * x + y * y >= MIN_CENTER_RADIUS_SQ:
            break

    z_spawn = random.uniform(Z_MAX * 0.88, Z_MAX)
    star.x = x
    star.y = y
    star.z = z_spawn
    star.z_spawn = z_spawn
    star.pal_idx = _pick_palette_index()


def run_starfield() -> None:
    font_ui = _pick_font()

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

    stars: list[_Star] = []
    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "mouse_anchor": None,
        "sw": 1920,
        "sh": 1080,
        "cx": 960.0,
        "cy": 540.0,
        "focal": 960.0,
        "aspect": 1080.0 / 1920.0,
        "brand_id": None,
    }

    def _position_brand() -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        sw = int(state["sw"])
        sh = int(state["sh"])
        margin_bottom = max(24, int(round(sh * 0.04)))
        canvas.coords(int(brand_id), sw * 0.5, sh - margin_bottom)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = max(canvas.winfo_width(), root.winfo_screenwidth(), 640)
        sh = max(canvas.winfo_height(), root.winfo_screenheight(), 480)
        aspect = sh / sw

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = sh * 0.5
        state["focal"] = sw * 0.5
        state["aspect"] = aspect

        star_count = max(180, min(380, int(round((sw * sh) / 7400))))
        stars.clear()
        for _ in range(star_count):
            star = _Star()
            _respawn_star(star, aspect)
            stars.append(star)

        # Wstępna symulacja w pamięci, aby już pierwsza klatka miała pełny stan ustalony
        bound_x = 1.06
        bound_y = aspect * 1.06
        dz_pre = SPEED * PREWARM_DT
        for _ in range(PREWARM_STEPS):
            for star in stars:
                star.z -= dz_pre
                if star.z <= Z_MIN:
                    _respawn_star(star, aspect)
                    continue
                inv_z = 1.0 / star.z
                if abs(star.x * inv_z) > bound_x or abs(star.y * inv_z) > bound_y:
                    _respawn_star(star, aspect)

        for star in stars:
            star.item_id = canvas.create_line(
                0,
                0,
                1,
                0,
                fill=BG_COLOR,
                width=1,
                capstyle=tk.ROUND,
            )

        if SHOW_BRAND:
            scale_text = max(0.75, min(1.3, sh / 1080.0))
            brand_font = tkfont.Font(
                root=root,
                family=font_ui,
                size=max(12, int(round(16 * scale_text))),
                weight="bold",
            )
            state["brand_id"] = canvas.create_text(
                0,
                0,
                text=BRAND_TEXT,
                font=brand_font,
                fill=COL_BRAND,
                anchor="s",
            )
            _position_brand()

        state["last_mono"] = time.monotonic()
        state["ready"] = True
        state["job"] = root.after(FRAME_MS, tick)

    def _on_configure(event: tk.Event) -> None:
        if event.widget is not canvas or not state["ready"]:
            return
        w = int(event.width)
        h = int(event.height)
        if w < 64 or h < 64:
            return
        if w == state["sw"] and h == state["sh"]:
            return
        state["sw"] = w
        state["sh"] = h
        state["cx"] = w * 0.5
        state["cy"] = h * 0.5
        state["focal"] = w * 0.5
        state["aspect"] = h / w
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

        sw = float(state["sw"])
        sh = float(state["sh"])
        cx = float(state["cx"])
        cy = float(state["cy"])
        focal = float(state["focal"])
        aspect = float(state["aspect"])
        max_x = sw + OFFSCREEN_MARGIN_PX
        max_y = sh + OFFSCREEN_MARGIN_PX
        min_x = -OFFSCREEN_MARGIN_PX
        min_y = -OFFSCREEN_MARGIN_PX
        dz = SPEED * dt
        inv_depth_range = 1.0 / (Z_MAX - Z_MIN)

        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        for star in stars:
            z = star.z - dz
            if z <= Z_MIN:
                _respawn_star(star, aspect)
                if star.last_color != BG_COLOR:
                    star.last_color = BG_COLOR
                    itemconfigure(star.item_id, fill=BG_COLOR)
                continue

            inv_z = focal / z
            sx = cx + star.x * inv_z
            sy = cy + star.y * inv_z
            if sx < min_x or sx > max_x or sy < min_y or sy > max_y:
                _respawn_star(star, aspect)
                if star.last_color != BG_COLOR:
                    star.last_color = BG_COLOR
                    itemconfigure(star.item_id, fill=BG_COLOR)
                continue

            star.z = z
            tail_z = z + TRAIL_LEN_Z
            if tail_z > star.z_spawn:
                tail_z = star.z_spawn
            inv_tz = focal / tail_z
            tx = cx + star.x * inv_tz
            ty = cy + star.y * inv_tz

            # Zabezpieczenie, aby odległe punkty przy środku były zawsze widoczne jako 1 px
            if abs(sx - tx) < 0.8 and abs(sy - ty) < 0.8:
                tx = sx + 1.0
                ty = sy

            depth_t = (Z_MAX - z) * inv_depth_range
            if depth_t < 0.0:
                depth_t = 0.0
            elif depth_t > 1.0:
                depth_t = 1.0

            age_fade = (star.z_spawn - z) / 0.12
            if age_fade > 1.0:
                age_fade = 1.0
            elif age_fade < 0.0:
                age_fade = 0.0

            brightness = (depth_t ** 0.72) * age_fade
            level = int(brightness * BRIGHTNESS_LEVELS + 0.5)
            color = STAR_PALETTES[star.pal_idx][level]

            if depth_t >= 0.85:
                width = 3
            elif depth_t >= 0.56:
                width = 2
            else:
                width = 1

            coords(star.item_id, tx, ty, sx, sy)
            if color != star.last_color and width != star.last_width:
                star.last_color = color
                star.last_width = width
                itemconfigure(star.item_id, fill=color, width=width)
            elif color != star.last_color:
                star.last_color = color
                itemconfigure(star.item_id, fill=color)
            elif width != star.last_width:
                star.last_width = width
                itemconfigure(star.item_id, width=width)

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
    run_starfield()