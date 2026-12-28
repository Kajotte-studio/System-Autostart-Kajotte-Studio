#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Classic Mystify Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Klasyczny wygaszacz w stylu Windows (Kształty / Mystify) — odbijające się wielokąty.
EN: Classic Windows-style Mystify screensaver — bouncing geometric polygons.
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

# Parametry geometrii i smug / Geometry and trail parameters
POLYGON_COUNT = 2
VERTEX_COUNT = 4  # min. 3 (4 = klasyczne czworokąty Mystify)
TRAIL_COUNT = 12
TRAIL_FRAME_STEP = 3
HISTORY_LEN = (TRAIL_COUNT - 1) * TRAIL_FRAME_STEP + 1
PREWARM_DT = 0.02

# Prędkości wierzchołków (bazowo dla 1920x1080, skalowane do rozdzielczości)
SPEED_MIN = 115.0
SPEED_MAX = 235.0
MIN_AXIS_RATIO = 0.28
BOUNCE_DRIFT = 0.07
EDGE_MARGIN_PX = 8.0

# Wygląd i kolorystyka / Visual styling
BG_COLOR = "#000000"
WIDTH_LEAD = 2
WIDTH_TAIL = 1
HUE_SPEED = 0.055
TRAIL_HUE_SHIFT = 0.06
BASE_SATURATION = 0.90

SHOW_BRAND = True
BRAND_TEXT = "Kajotte Studio"
BRAND_BASE_RGB = (146, 198, 224)
BRAND_ALPHA = 0.30


def _color_with_alpha(rgb: tuple[int, int, int], alpha: float) -> str:
    """Miesza kolor RGB z czystą czernią (#000000) w celu uzyskania efektu przezroczystości."""
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _hsv_to_hex(hue: float, sat: float, val: float) -> str:
    r, g, b = colorsys.hsv_to_rgb(
        hue % 1.0,
        max(0.0, min(1.0, sat)),
        max(0.0, min(1.0, val)),
    )
    return (
        f"#{int(round(r * 255.0)):02x}"
        f"{int(round(g * 255.0)):02x}"
        f"{int(round(b * 255.0)):02x}"
    )


COL_BRAND = _color_with_alpha(BRAND_BASE_RGB, BRAND_ALPHA)


def _pick_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _flatten_points(pts: tuple[tuple[float, float], ...]) -> list[float]:
    flat: list[float] = []
    for px, py in pts:
        flat.append(px)
        flat.append(py)
    return flat


def _bounce_axis(
    pos: float,
    vel: float,
    lo: float,
    hi: float,
) -> tuple[float, float, bool]:
    if pos < lo:
        pos = lo + (lo - pos)
        if pos > hi:
            pos = lo
        return pos, abs(vel), True
    if pos > hi:
        pos = hi - (pos - hi)
        if pos < lo:
            pos = hi
        return pos, -abs(vel), True
    return pos, vel, False


def _enforce_speed(
    vx: float,
    vy: float,
    min_speed: float,
    max_speed: float,
) -> tuple[float, float]:
    speed = math.hypot(vx, vy)
    if speed < 1e-6:
        angle = random.uniform(0.0, math.tau)
        speed = random.uniform(min_speed, max_speed)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed
    elif speed < min_speed:
        scale = min_speed / speed
        vx *= scale
        vy *= scale
        speed = min_speed
    elif speed > max_speed:
        scale = max_speed / speed
        vx *= scale
        vy *= scale
        speed = max_speed

    # Zapobiega płaskiemu ślizganiu się wierzchołka wzdłuż jednej osi
    min_comp = speed * MIN_AXIS_RATIO
    if abs(vx) < min_comp:
        sign_x = 1.0 if vx >= 0.0 else -1.0
        sign_y = 1.0 if vy >= 0.0 else -1.0
        vx = sign_x * min_comp
        vy = sign_y * math.sqrt(max(0.0, speed * speed - vx * vx))
    elif abs(vy) < min_comp:
        sign_x = 1.0 if vx >= 0.0 else -1.0
        sign_y = 1.0 if vy >= 0.0 else -1.0
        vy = sign_y * min_comp
        vx = sign_x * math.sqrt(max(0.0, speed * speed - vy * vy))

    return vx, vy


class _Polygon:
    __slots__ = (
        "xs",
        "ys",
        "vxs",
        "vys",
        "hue",
        "hue_speed",
        "history",
        "head",
        "item_ids",
        "last_colors",
    )

    def __init__(
        self,
        sw: float,
        sh: float,
        speed_scale: float,
        base_hue: float,
        hue_speed: float,
    ) -> None:
        lo_x = EDGE_MARGIN_PX
        hi_x = max(lo_x + 1.0, sw - EDGE_MARGIN_PX)
        lo_y = EDGE_MARGIN_PX
        hi_y = max(lo_y + 1.0, sh - EDGE_MARGIN_PX)
        span_x = hi_x - lo_x
        span_y = hi_y - lo_y

        min_s = SPEED_MIN * speed_scale
        max_s = SPEED_MAX * speed_scale

        # Rozrzucamy wierzchołki wokół różnych części ekranu, żeby od startu były rozpięte
        self.xs: list[float] = []
        self.ys: list[float] = []
        self.vxs: list[float] = []
        self.vys: list[float] = []

        phase = random.uniform(0.0, math.tau)
        for i in range(VERTEX_COUNT):
            ang = phase + (i / VERTEX_COUNT) * math.tau + random.uniform(-0.35, 0.35)
            rx = random.uniform(0.24, 0.44)
            ry = random.uniform(0.24, 0.44)
            px = lo_x + span_x * (0.5 + math.cos(ang) * rx)
            py = lo_y + span_y * (0.5 + math.sin(ang) * ry)
            px = max(lo_x, min(hi_x, px))
            py = max(lo_y, min(hi_y, py))

            v_ang = random.uniform(0.0, math.tau)
            v_mag = random.uniform(min_s, max_s)
            vx, vy = _enforce_speed(
                math.cos(v_ang) * v_mag,
                math.sin(v_ang) * v_mag,
                min_s,
                max_s,
            )

            self.xs.append(px)
            self.ys.append(py)
            self.vxs.append(vx)
            self.vys.append(vy)

        self.hue = base_hue % 1.0
        self.hue_speed = hue_speed

        init_pts = tuple(zip(self.xs, self.ys))
        self.history: list[tuple[tuple[tuple[float, float], ...], float]] = [
            (init_pts, self.hue) for _ in range(HISTORY_LEN)
        ]
        self.head = 0
        self.item_ids: list[int] = [0] * TRAIL_COUNT
        self.last_colors: list[str] = [BG_COLOR] * TRAIL_COUNT


def _step_polygon(
    poly: _Polygon,
    sw: float,
    sh: float,
    dt: float,
    speed_scale: float,
) -> None:
    lo_x = EDGE_MARGIN_PX
    hi_x = max(lo_x + 1.0, sw - EDGE_MARGIN_PX)
    lo_y = EDGE_MARGIN_PX
    hi_y = max(lo_y + 1.0, sh - EDGE_MARGIN_PX)
    min_s = SPEED_MIN * speed_scale
    max_s = SPEED_MAX * speed_scale

    pts: list[tuple[float, float]] = []
    for i in range(VERTEX_COUNT):
        vx = poly.vxs[i]
        vy = poly.vys[i]
        nx = poly.xs[i] + vx * dt
        ny = poly.ys[i] + vy * dt

        nx, vx, hit_x = _bounce_axis(nx, vx, lo_x, hi_x)
        ny, vy, hit_y = _bounce_axis(ny, vy, lo_y, hi_y)

        if hit_x or hit_y:
            # Drobna zmiana prędkości stycznej przy odbiciu zapobiega powtarzalnym pętlom
            cur_s = math.hypot(vx, vy)
            if hit_x:
                vy += random.uniform(-BOUNCE_DRIFT, BOUNCE_DRIFT) * cur_s
            if hit_y:
                vx += random.uniform(-BOUNCE_DRIFT, BOUNCE_DRIFT) * cur_s
            vx, vy = _enforce_speed(vx, vy, min_s, max_s)

        poly.xs[i] = nx
        poly.ys[i] = ny
        poly.vxs[i] = vx
        poly.vys[i] = vy
        pts.append((nx, ny))

    poly.hue = (poly.hue + poly.hue_speed * dt) % 1.0
    poly.head = (poly.head + 1) % HISTORY_LEN
    poly.history[poly.head] = (tuple(pts), poly.hue)


def _clamp_polygon(poly: _Polygon, sw: float, sh: float) -> None:
    lo_x = EDGE_MARGIN_PX
    hi_x = max(lo_x + 1.0, sw - EDGE_MARGIN_PX)
    lo_y = EDGE_MARGIN_PX
    hi_y = max(lo_y + 1.0, sh - EDGE_MARGIN_PX)

    for i in range(VERTEX_COUNT):
        poly.xs[i] = max(lo_x, min(hi_x, poly.xs[i]))
        poly.ys[i] = max(lo_y, min(hi_y, poly.ys[i]))

    for h_idx in range(HISTORY_LEN):
        pts, hue = poly.history[h_idx]
        clamped = tuple(
            (max(lo_x, min(hi_x, px)), max(lo_y, min(hi_y, py)))
            for px, py in pts
        )
        poly.history[h_idx] = (clamped, hue)


def run_mystify() -> None:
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

    polygons: list[_Polygon] = []
    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "speed_scale": 1.0,
        "brand_id": None,
    }

    def _compute_speed_scale(sw: float, sh: float) -> float:
        base_diag = math.hypot(1920.0, 1080.0)
        return max(0.65, min(2.0, math.hypot(sw, sh) / base_diag))

    def _draw_polygons() -> None:
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        denom = max(1, TRAIL_COUNT - 1)

        for poly in polygons:
            head = poly.head
            history = poly.history
            item_ids = poly.item_ids
            last_colors = poly.last_colors

            for idx in range(TRAIL_COUNT):
                ring_idx = (head - idx * TRAIL_FRAME_STEP) % HISTORY_LEN
                pts, hist_hue = history[ring_idx]
                t = idx / denom
                depth = 1.0 - idx / TRAIL_COUNT
                brightness = depth ** 1.55
                sat = BASE_SATURATION - 0.14 * t
                color = _hsv_to_hex(
                    hist_hue - t * TRAIL_HUE_SHIFT,
                    sat,
                    brightness,
                )

                coords(item_ids[idx], *_flatten_points(pts))
                if color != last_colors[idx]:
                    last_colors[idx] = color
                    itemconfigure(item_ids[idx], outline=color)

    def _position_brand() -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        sw = float(state["sw"])
        sh = float(state["sh"])
        margin_bottom = max(24, int(round(sh * 0.04)))
        canvas.coords(int(brand_id), sw * 0.5, sh - margin_bottom)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        speed_scale = _compute_speed_scale(sw, sh)

        state["sw"] = sw
        state["sh"] = sh
        state["speed_scale"] = speed_scale

        polygons.clear()
        start_hue = random.random()
        hue_gap = 1.0 / max(1, POLYGON_COUNT)
        for p_idx in range(POLYGON_COUNT):
            # Kontrastujące kolory startowe i lekko różna prędkość ich przejść
            base_hue = (start_hue + p_idx * hue_gap * 0.84) % 1.0
            h_speed = HUE_SPEED * (1.0 + p_idx * 0.19)
            poly = _Polygon(sw, sh, speed_scale, base_hue, h_speed)

            # Wstępny rozbieg w pamięci, żeby pierwsza klatka od razu miała pełne smugi
            for _ in range(HISTORY_LEN):
                _step_polygon(poly, sw, sh, PREWARM_DT, speed_scale)

            init_flat = _flatten_points(poly.history[poly.head][0])
            # Tworzymy od najstarszego (spód) do najnowszego (wierzch)
            for idx in range(TRAIL_COUNT - 1, -1, -1):
                width = WIDTH_LEAD if idx == 0 else WIDTH_TAIL
                poly.item_ids[idx] = canvas.create_polygon(
                    *init_flat,
                    fill="",
                    outline=BG_COLOR,
                    width=width,
                    joinstyle=tk.ROUND,
                )

            polygons.append(poly)

        _draw_polygons()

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
        w = float(event.width)
        h = float(event.height)
        if w < 64.0 or h < 64.0:
            return
        if w == state["sw"] and h == state["sh"]:
            return
        state["sw"] = w
        state["sh"] = h
        state["speed_scale"] = _compute_speed_scale(w, h)
        for poly in polygons:
            _clamp_polygon(poly, w, h)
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
        dt = min(0.05, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        sw = float(state["sw"])
        sh = float(state["sh"])
        speed_scale = float(state["speed_scale"])

        for poly in polygons:
            _step_polygon(poly, sw, sh, dt, speed_scale)

        _draw_polygons()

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
    run_mystify()