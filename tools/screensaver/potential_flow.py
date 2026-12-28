#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - 3D Potential Flow (Lite)
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Lekki opływ sfery 3D (równanie Laplace'a).
EN: Lightweight 3D potential flow around a sphere (Laplace equation).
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
RING_COLORS = ("#175c50", "#1e7a6a", "#269985")   # od wewnętrznych do zewnętrznych linii
SPHERE_COLOR = "#1c4a42"
SPHERE_EQ_COLOR = "#348a7a"
AXIS_COLOR = "#163b34"
BEACON_COLOR = "#9effe8"
BEACON_OUTLINE = "#3ecfb2"
BRAND_RGB = (92, 236, 204)

# Fizyka i geometria (zoptymalizowane)
SPHERE_R = 1.0
DOMAIN_X = 2.75
CAM_DIST = 6.2
ROT_SPEED_Y = 0.18
TILT_BASE_X = 0.34
TILT_SWING_X = 0.16
TILT_FREQ_X = 0.14

STREAM_RINGS: tuple[tuple[float, int], ...] = (
    (0.35, 6),
    (0.75, 6),
    (1.18, 6),
)
STREAM_STEPS = 28            # 1 polilinia na strugę = tylko 18 obiektów Canvas!
BEACON_SPEED = 1.10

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


def _solve_stream_rho(x: float, psi_target: float) -> float:
    """Rozwiązuje funkcję prądu Stokesa dla zadanej współrzędnej x."""
    rhs = 2.0 * psi_target
    r3 = SPHERE_R ** 3
    x2 = x * x
    lo = 0.0
    hi = max(math.sqrt(rhs) + SPHERE_R + 0.5, 1.5)
    for _ in range(22):
        mid = 0.5 * (lo + hi)
        r = math.sqrt(x2 + mid * mid)
        val = -1.0 if r <= SPHERE_R else mid * mid * (1.0 - r3 / (r * r * r))
        if val < rhs:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _speed_ratio(x: float, rho: float) -> float:
    """Moduł prędkości |v| / U∞ wokół sfery (równanie Laplace'a)."""
    r2 = x * x + rho * rho
    r = math.sqrt(r2)
    if r <= SPHERE_R:
        return 0.0
    r3 = SPHERE_R ** 3
    inv_r5 = 1.0 / (r3 * r2)
    vx = 1.0 - r3 * (2.0 * x * x - rho * rho) * 0.5 * inv_r5
    vrho = -1.5 * r3 * x * rho * inv_r5
    return math.sqrt(vx * vx + vrho * vrho)


def _build_geometry():
    """Prekalkuluje wszystkie linie prądu, siatkę sfery i mapy czasu Bernoulliego."""
    lines_3d: list[list[tuple[float, float, float]]] = []
    line_ring_idx: list[int] = []
    ring_time_maps: list[list[float]] = []

    for r_idx, (rho0, count) in enumerate(STREAM_RINGS):
        psi = 0.5 * rho0 * rho0
        px = []
        pr = []
        pv = []
        for s in range(STREAM_STEPS + 1):
            u = (s / STREAM_STEPS) * 2.0 - 1.0
            x = DOMAIN_X * (0.72 * u + 0.28 * (u * u * u))
            rho = _solve_stream_rho(x, psi)
            px.append(x)
            pr.append(rho)
            pv.append(_speed_ratio(x, rho))

        lt = [0.0]
        for s in range(STREAM_STEPS):
            ds = math.hypot(px[s + 1] - px[s], pr[s + 1] - pr[s])
            vm = max(0.20, 0.5 * (pv[s] + pv[s + 1]))
            lt.append(lt[-1] + ds / vm)
        tot = max(1e-6, lt[-1])
        ring_time_maps.append([t / tot for t in lt])

        for k in range(count):
            theta = (k / count) * math.tau + r_idx * (math.pi / max(1, count))
            ct, st = math.cos(theta), math.sin(theta)
            lines_3d.append([(x, r * ct, r * st) for x, r in zip(px, pr)])
            line_ring_idx.append(r_idx)

    # Lekka siatka sfery: 3 równoleżniki + 4 południki
    sphere_curves: list[tuple[list[tuple[float, float, float]], bool]] = []
    for lat in (-0.5, 0.0, 0.5):
        x = SPHERE_R * lat
        rr = SPHERE_R * math.sqrt(max(0.0, 1.0 - lat * lat))
        steps = 28
        sphere_curves.append(
            (
                [
                    (x, rr * math.cos(i / steps * math.tau), rr * math.sin(i / steps * math.tau))
                    for i in range(steps + 1)
                ],
                abs(lat) < 0.01,
            )
        )
    for k in range(4):
        phi = (k / 4) * math.pi
        cp, sp = math.cos(phi), math.sin(phi)
        steps = 24
        sphere_curves.append(
            (
                [
                    (
                        SPHERE_R * math.cos(i / steps * math.tau),
                        SPHERE_R * math.sin(i / steps * math.tau) * cp,
                        SPHERE_R * math.sin(i / steps * math.tau) * sp,
                    )
                    for i in range(steps + 1)
                ],
                False,
            )
        )

    return lines_3d, line_ring_idx, ring_time_maps, sphere_curves


def run_potential_flow() -> None:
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

    lines_3d, line_ring_idx, ring_time_maps, sphere_curves = _build_geometry()
    n_lines = len(lines_3d)
    rng = random.Random(2026)
    beacon_phases = [(i / n_lines + rng.uniform(0.0, 0.25)) % 1.0 for i in range(n_lines)]

    line_ids: list[int] = []
    sphere_ids: list[int] = []
    beacon_ids: list[int] = []
    axis_id: int | None = None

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
        "scale": 200.0,
        "anim_t": 0.0,
        "yaw": 0.55,
        "brand_id": None,
        "brand_line_id": None,
        "brand_t": -max(0.0, BRAND_INIT_DELAY_SEC),
        "brand_last_level": -1,
        "brand_visible": False,
        "geom_scale": 1.0,
    }

    def _u_to_step_pos(ring_idx: int, u_time: float) -> float:
        tmap = ring_time_maps[ring_idx]
        lo, hi = 0, STREAM_STEPS
        while lo < hi:
            mid = (lo + hi) // 2
            if tmap[mid + 1] < u_time:
                lo = mid + 1
            else:
                hi = mid
        t0 = tmap[lo]
        t1 = tmap[min(STREAM_STEPS, lo + 1)]
        frac = max(0.0, min(1.0, (u_time - t0) / max(1e-6, t1 - t0)))
        return lo + frac

    def _build_scene(sw: float, sh: float) -> None:
        nonlocal axis_id
        canvas.delete("all")
        line_ids.clear()
        sphere_ids.clear()
        beacon_ids.clear()

        geom_scale = max(0.65, min(1.9, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        bottom_reserve = max(100.0, sh * 0.14) if SHOW_BRAND else max(40.0, sh * 0.06)
        avail_h = max(180.0, sh - bottom_reserve - max(40.0, sh * 0.06))
        scale = min(sw * 0.42, avail_h * 0.55) / (DOMAIN_X * 0.92)
        cx = sw * 0.5
        cy = max(40.0, sh * 0.06) + avail_h * 0.5

        state.update(sw=sw, sh=sh, cx=cx, cy=cy, scale=scale, geom_scale=geom_scale)
        state["brand_last_level"] = -1
        state["brand_visible"] = False

        axis_id = canvas.create_line(0, 0, 1, 0, fill=AXIS_COLOR, width=thin_w)

        for _pts, is_eq in sphere_curves:
            sphere_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=SPHERE_EQ_COLOR if is_eq else SPHERE_COLOR,
                    width=thin_w,
                    smooth=False,
                )
            )

        for i in range(n_lines):
            r_idx = line_ring_idx[i]
            line_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=RING_COLORS[r_idx % len(RING_COLORS)],
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        for _ in range(n_lines):
            beacon_ids.append(
                canvas.create_oval(
                    0, 0, 1, 1,
                    fill=BEACON_COLOR,
                    outline=BEACON_OUTLINE,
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

        # Oś napływu U∞
        if axis_id is not None:
            ax = DOMAIN_X * 1.05
            p0 = scale * (cam_d / (cam_d + r20 * ax))
            p1 = scale * (cam_d / (cam_d - r20 * ax))
            coords(
                axis_id,
                cx_scr - r00 * ax * p0, cy_scr + r10 * ax * p0,
                cx_scr + r00 * ax * p1, cy_scr - r10 * ax * p1,
            )

        # Siatka sfery (7 krzywych)
        for sid, (pts3, _is_eq) in zip(sphere_ids, sphere_curves):
            flat: list[float] = []
            for x, y, z in pts3:
                p = scale * (cam_d / (cam_d - (r20 * x + r21 * y + r22 * z)))
                flat.append(cx_scr + (r00 * x + r01 * y + r02 * z) * p)
                flat.append(cy_scr - (r10 * x + r11 * y + r12 * z) * p)
            coords(sid, *flat)

        # Linie prądu (18 polilinii) + impulsy przyspieszające wg prawa Bernoulliego
        for li, pts3 in enumerate(lines_3d):
            flat = []
            for x, y, z in pts3:
                p = scale * (cam_d / (cam_d - (r20 * x + r01 * y + r02 * z if False else r20 * x + r21 * y + r22 * z)))
                flat.append(cx_scr + (r00 * x + r01 * y + r02 * z) * p)
                flat.append(cy_scr - (r10 * x + r11 * y + r12 * z) * p)
            coords(line_ids[li], *flat)

            ph = (beacon_phases[li] + (BEACON_SPEED / 5.2) * dt) % 1.0
            beacon_phases[li] = ph
            s_pos = _u_to_step_pos(line_ring_idx[li], ph)
            s0 = min(STREAM_STEPS - 1, int(s_pos))
            frac = s_pos - s0
            x0, y0, z0 = pts3[s0]
            x1, y1, z1 = pts3[s0 + 1]
            bx = x0 + (x1 - x0) * frac
            by = y0 + (y1 - y0) * frac
            bz = z0 + (z1 - z0) * frac
            rz = r20 * bx + r21 * by + r22 * bz
            p = scale * (cam_d / (cam_d - rz))
            sx = cx_scr + (r00 * bx + r01 * by + r02 * bz) * p
            sy = cy_scr - (r10 * bx + r11 * by + r12 * bz) * p
            rad = max(2.2, 3.6 * gs * (cam_d / (cam_d - rz)) * 0.85)
            coords(beacon_ids[li], sx - rad, sy - rad, sx + rad, sy + rad)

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
    run_potential_flow()