#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - 3D Lorenz Attractor (Lite)
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: (model konwekcji Rayleigha–Bénarda) na poliliniach w czystym tkinter.
EN: (Rayleigh–Bénard convection) with polylines in pure tkinter.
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

# Parametry animacji i zachowania
FRAME_MS = 28                # ~35 FPS — płynnie i bardzo niski koszt CPU
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Paleta Green Aqua (Kajotte Studio)
BG_COLOR = "#000000"
TRAIL_COLORS = ("#9effe8", "#48e0c0", "#22917e", "#155449")
AXIS_COLOR = "#163b34"
HEAD_COLOR = "#d8fff6"
HEAD_OUTLINE = "#52e8c8"
BRAND_RGB = (92, 236, 204)

# Parametry układu Lorenza (klasyczny reżim konwekcji)
SIGMA = 10.0
RHO = 28.0
BETA = 8.0 / 3.0
DT_SIM = 0.0065
WARMUP_STEPS = 400
TRAIL_POINTS = 140           # długość pojedynczej polilinii (bez sortowania odcinków)
SUBSTEPS_PER_FRAME = 2       # ile kroków integracji dopisujemy na klatkę

# Kilka trajektorii o minimalnie różnych warunkach początkowych (efekt motyla)
SEEDS: tuple[tuple[float, float, float], ...] = (
    (0.10, 0.00, 0.00),
    (0.105, 0.002, 0.00),
    (-0.12, 0.03, 1.00),
    (1.20, -1.10, 18.0),
)

CAM_DIST = 92.0
ROT_SPEED_Y = 0.20
TILT_BASE_X = 0.34
TILT_SWING_X = 0.16
TILT_FREQ_X = 0.14
CENTER_Z = 25.0              # środek pionowy atraktora Lorenza w przestrzeni 3D

# Rytmiczny podpis Kajotte Studio
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_ALPHA = 0.48
BRAND_LINE_ALPHA = 0.26
BRAND_INIT_DELAY_SEC = 1.6
BRAND_FADE_IN_SEC = 2.6
BRAND_HOLD_SEC = 4.2
BRAND_FADE_OUT_SEC = 3.2
BRAND_HIDDEN_SEC = 5.5
BRIGHTNESS_LEVELS = 48

_FADE_IN_SEC = max(0.0, BRAND_FADE_IN_SEC)
_HOLD_SEC = max(0.0, BRAND_HOLD_SEC)
_FADE_OUT_SEC = max(0.0, BRAND_FADE_OUT_SEC)
_HIDDEN_SEC = max(0.0, BRAND_HIDDEN_SEC)
BRAND_CYCLE_SEC = _FADE_IN_SEC + _HOLD_SEC + _FADE_OUT_SEC + _HIDDEN_SEC


def _blend_hex(rgb: tuple[int, int, int], amount: float) -> str:
    t = max(0.0, min(1.0, amount))
    return f"#{int(rgb[0] * t):02x}{int(rgb[1] * t):02x}{int(rgb[2] * t):02x}"


BRAND_LUT = tuple(
    _blend_hex(BRAND_RGB, BRAND_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)
BRAND_LINE_LUT = tuple(
    _blend_hex(BRAND_RGB, BRAND_LINE_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)


def _brand_intensity(t: float) -> float:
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


def _step_lorenz(x: float, y: float, z: float, h: float) -> tuple[float, float, float]:
    """Jeden krok RK2 (punktu środkowego) dla równań Lorenza."""
    dx1 = SIGMA * (y - x)
    dy1 = x * (RHO - z) - y
    dz1 = x * y - BETA * z

    mx = x + 0.5 * h * dx1
    my = y + 0.5 * h * dy1
    mz = z + 0.5 * h * dz1

    dx2 = SIGMA * (my - mx)
    dy2 = mx * (RHO - mz) - my
    dz2 = mx * my - BETA * mz

    return (
        x + h * dx2,
        y + h * dy2,
        z + h * dz2,
    )


def run_lorenz() -> None:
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

    canvas = tk.Canvas(root, bg=BG_COLOR, highlightthickness=0, bd=0, cursor="none")
    canvas.pack(fill="both", expand=True)

    # Inicjalizacja trajektorii po rozgrzaniu (warmup)
    n_trails = len(SEEDS)
    trails: list[list[tuple[float, float, float]]] = []
    cur_xyz: list[tuple[float, float, float]] = []

    for sx, sy, sz in SEEDS:
        x, y, z = sx, sy, sz
        for _ in range(WARMUP_STEPS):
            x, y, z = _step_lorenz(x, y, z, DT_SIM)
        pts: list[tuple[float, float, float]] = []
        for _ in range(TRAIL_POINTS):
            x, y, z = _step_lorenz(x, y, z, DT_SIM)
            pts.append((x, y, z - CENTER_Z))
        trails.append(pts)
        cur_xyz.append((x, y, z))

    line_ids: list[int] = []
    head_ids: list[int] = []
    axis_ids: list[int] = []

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
        "scale": 12.0,
        "anim_t": 0.0,
        "yaw": 0.45,
        "brand_id": None,
        "brand_line_id": None,
        "brand_t": -max(0.0, BRAND_INIT_DELAY_SEC),
        "brand_last_level": -1,
        "brand_visible": False,
        "geom_scale": 1.0,
    }

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        line_ids.clear()
        head_ids.clear()
        axis_ids.clear()

        geom_scale = max(0.65, min(1.9, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        bottom_reserve = max(100.0, sh * 0.14) if SHOW_BRAND else max(40.0, sh * 0.06)
        avail_h = max(180.0, sh - bottom_reserve - max(40.0, sh * 0.06))
        # Rozpiętość atraktora Lorenza to ok. +-28 w X/Y oraz +-24 w Z względem CENTER_Z
        scale = min(sw * 0.42, avail_h * 0.46) / 28.0 * (CAM_DIST - 28.0) / CAM_DIST * 1.15
        cx = sw * 0.5
        cy = max(40.0, sh * 0.06) + avail_h * 0.5

        state.update(sw=sw, sh=sh, cx=cx, cy=cy, scale=scale, geom_scale=geom_scale)
        state["brand_last_level"] = -1
        state["brand_visible"] = False

        # Subtelny krzyż osi (3 linie)
        for _ in range(3):
            axis_ids.append(canvas.create_line(0, 0, 1, 0, fill=AXIS_COLOR, width=thin_w))

        # Polilinie trajektorii (tylko 4 obiekty Canvas!)
        for i in range(n_trails):
            col = TRAIL_COLORS[i % len(TRAIL_COLORS)]
            w = thin_w + (1 if i == 0 else 0)
            line_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=col,
                    width=w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )
            head_ids.append(
                canvas.create_oval(
                    0, 0, 1, 1,
                    fill=HEAD_COLOR,
                    outline=HEAD_OUTLINE,
                    width=thin_w,
                )
            )

        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(12, int(round(16 * min(1.3, geom_scale)))),
            )
            half_w = max(48.0, float(brand_font.measure(BRAND_TEXT))) * 0.5
            text_h = max(14.0, float(brand_font.metrics("linespace")))
            bx = sw * 0.5
            by = sh - max(34.0, sh * 0.065)
            state["brand_id"] = canvas.create_text(
                bx, by,
                text=BRAND_TEXT,
                font=brand_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            if SHOW_BRAND_LINE:
                line_half_w = max(24.0, half_w * 0.84)
                line_y = by + text_h * 0.5 + 5.0 * min(1.3, geom_scale)
                state["brand_line_id"] = canvas.create_line(
                    bx - line_half_w, line_y, bx + line_half_w, line_y,
                    fill=BG_COLOR,
                    width=thin_w,
                    state="hidden",
                )
        else:
            state["brand_id"] = None
            state["brand_line_id"] = None

    def _render_scene(dt: float, anim_t: float) -> None:
        # Integracja kolejnych kroków Lorenza
        steps = max(1, int(round(SUBSTEPS_PER_FRAME * (dt / 0.028))))
        steps = min(5, steps)
        for ti in range(n_trails):
            x, y, z = cur_xyz[ti]
            pts = trails[ti]
            for _ in range(steps):
                x, y, z = _step_lorenz(x, y, z, DT_SIM)
                pts.append((x, y, z - CENTER_Z))
                if len(pts) > TRAIL_POINTS:
                    pts.pop(0)
            cur_xyz[ti] = (x, y, z)

        yaw = float(state["yaw"]) + ROT_SPEED_Y * dt
        pitch = TILT_BASE_X + TILT_SWING_X * math.sin(anim_t * TILT_FREQ_X)
        state["yaw"] = yaw

        cy_r, sy_r = math.cos(yaw), math.sin(yaw)
        cx_r, sx_r = math.cos(pitch), math.sin(pitch)
        r00, r01, r02 = cy_r, 0.0, -sy_r
        r10, r11, r12 = -sx_r * sy_r, cx_r, -sx_r * cy_r
        r20, r21, r22 = cx_r * sy_r, sx_r, cx_r * cy_r

        cx_scr = float(state["cx"])
        cy_scr = float(state["cy"])
        scale = float(state["scale"])
        gs = float(state["geom_scale"])
        cam_d = CAM_DIST
        coords = canvas.coords

        # Osie współrzędnych w środku atraktora
        axis_len = 26.0
        axes_3d = (
            ((-axis_len, 0.0, 0.0), (axis_len, 0.0, 0.0)),
            ((0.0, -axis_len, 0.0), (0.0, axis_len, 0.0)),
            ((0.0, 0.0, -axis_len), (0.0, 0.0, axis_len)),
        )
        for aid, ((x0, y0, z0), (x1, y1, z1)) in zip(axis_ids, axes_3d):
            p0 = scale * (cam_d / max(12.0, cam_d - (r20 * x0 + r21 * y0 + r22 * z0)))
            p1 = scale * (cam_d / max(12.0, cam_d - (r20 * x1 + r21 * y1 + r22 * z1)))
            coords(
                aid,
                cx_scr + (r00 * x0 + r01 * y0 + r02 * z0) * p0,
                cy_scr - (r10 * x0 + r11 * y0 + r12 * z0) * p0,
                cx_scr + (r00 * x1 + r01 * y1 + r02 * z1) * p1,
                cy_scr - (r10 * x1 + r11 * y1 + r12 * z1) * p1,
            )

        # Rzutowanie i aktualizacja polilinii
        for ti, pts in enumerate(trails):
            flat: list[float] = []
            last_sx = cx_scr
            last_sy = cy_scr
            last_p = scale
            for x, y, z in pts:
                rz = r20 * x + r21 * y + r22 * z
                p = scale * (cam_d / max(12.0, cam_d - rz))
                sx = cx_scr + (r00 * x + r01 * y + r02 * z) * p
                sy = cy_scr - (r10 * x + r11 * y + r12 * z) * p
                flat.append(sx)
                flat.append(sy)
                last_sx, last_sy, last_p = sx, sy, p
            if len(flat) >= 4:
                coords(line_ids[ti], *flat)
            rad = max(2.4, 3.8 * gs * (last_p / max(1.0, scale)))
            coords(head_ids[ti], last_sx - rad, last_sy - rad, last_sx + rad, last_sy + rad)

    def _render_brand(brand_t: float) -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        level = max(0, min(BRIGHTNESS_LEVELS, int(round(_brand_intensity(brand_t) * BRIGHTNESS_LEVELS))))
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
        if not state["brand_visible"]:
            state["brand_visible"] = True
            canvas.itemconfigure(int(brand_id), fill=BRAND_LUT[level], state="normal")
            if line_id is not None:
                canvas.itemconfigure(int(line_id), fill=BRAND_LINE_LUT[level], state="normal")
        else:
            canvas.itemconfigure(int(brand_id), fill=BRAND_LUT[level])
            if line_id is not None:
                canvas.itemconfigure(int(line_id), fill=BRAND_LINE_LUT[level])

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _build_scene(sw, sh)
        _render_scene(0.0, 0.0)
        state["last_mono"] = time.monotonic()
        state["ready"] = True
        state["job"] = root.after(FRAME_MS, tick)

    def _on_configure(event: tk.Event) -> None:
        if event.widget is not canvas or not state["ready"] or state["closed"]:
            return
        w, h = float(event.width), float(event.height)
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
        now = time.monotonic()
        dt = min(0.06, max(0.001, now - float(state["last_mono"])))
        state["last_mono"] = now

        anim_t = float(state["anim_t"]) + dt
        state["anim_t"] = anim_t
        _render_scene(dt, anim_t)

        if SHOW_BRAND:
            bt = float(state["brand_t"]) + dt
            if BRAND_CYCLE_SEC > 0.0 and bt >= BRAND_CYCLE_SEC:
                bt %= BRAND_CYCLE_SEC
            state["brand_t"] = bt
            _render_brand(bt)

        elapsed_ms = int((time.monotonic() - now) * 1000)
        state["job"] = root.after(max(4, FRAME_MS - elapsed_ms), tick)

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
    run_lorenz()