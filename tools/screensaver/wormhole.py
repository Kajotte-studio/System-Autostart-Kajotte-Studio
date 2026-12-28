#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Wormhole Tunnel Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Elegancki wygaszacz ekranu — płynny przelot przez zakrzywiony tunel
    czasoprzestrzenny 3D z dyskretnym, czytelnym napisem "Kajotte Studio"
    pojawiającym się i znikającym na dole ekranu. Chroniony przez SAKS_SESSION_KEY.
EN: Elegant screensaver — smooth flight through a curving 3D wormhole tunnel
    with a discreet, legible "Kajotte Studio" label fading in and out at the
    bottom of the screen. Protected by SAKS_SESSION_KEY. Pure Python 3 + tkinter.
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
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

# Parametry animacji i zachowania / Animation and behavior settings
FRAME_MS = 22
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety / Color theme: "aqua" | "cobalt" | "violet"
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "ring_mid": (18, 128, 120),
        "ring_near": (92, 246, 220),
        "rib": (24, 146, 134),
        "streak": (196, 255, 244),
        "title": (182, 244, 234),
    },
    "cobalt": {
        "ring_mid": (24, 96, 192),
        "ring_near": (112, 206, 255),
        "rib": (36, 124, 212),
        "streak": (210, 238, 255),
        "title": (184, 224, 252),
    },
    "violet": {
        "ring_mid": (108, 38, 188),
        "ring_near": (214, 146, 255),
        "rib": (128, 62, 214),
        "streak": (242, 214, 255),
        "title": (224, 186, 250),
    },
}

# Parametry geometrii tunelu 3D / 3D tunnel geometry parameters
RING_COUNT = 32          # liczba pierścieni tworzących ściany tunelu
RING_SEGMENTS = 36       # gładki przekrój okrągłego tunelu
RIB_COUNT = 12           # subtelne zakrzywione żebra wzdłużne
DEPTH_MAX = 34.0         # głębokość tunelu (Z)
DEPTH_MIN = 0.44         # minimalne Z (przy kamerze)
TUNNEL_SPEED = 8.2       # płynna, majestatyczna prędkość lotu
CURVE_SPEED = 0.30       # prędkość falowania zakrzywienia
TWIST_SPEED = 0.18       # powolny obrót tunelu wokół osi lotu
FOV_FACTOR = 0.94        # ogniskowa rzutowania perspektywicznego
RING_RADIUS = 2.95       # bazowy promień tunelu

# Smugi warp przelatujące przez tunel
PARTICLE_COUNT = 110
PARTICLE_SPEED_MULT = 1.75
LUT_LEVELS = 64

# Dyskretny, ale wyraźnie czytelny napis w dolnej części ekranu
SHOW_TITLE = True
TITLE_TEXT = "Kajotte Studio"
TITLE_BOTTOM_MARGIN_RATIO = 0.042  # odstęp od dolnej krawędzi ekranu
TITLE_FONT_SCALE = 0.013           # skala rozmiaru czcionki (14 pt na 1080p)
TITLE_MAX_ALPHA = 0.58             # wyważona jasność (np. 0.48 delikatniej, 0.70 jaśniej)
TITLE_SHADOW_THRESHOLD = 0.35      # próg pojawienia się cienkiego cienia 1 px
TITLE_LUT_LEVELS = 64

# Cykl pojawiania się i znikania napisu (sekundy) / Fade cycle timing (seconds)
TITLE_INITIAL_DELAY_SEC = 1.2
TITLE_FADE_IN_SEC = 2.4
TITLE_HOLD_SEC = 4.6
TITLE_FADE_OUT_SEC = 2.6
TITLE_HIDDEN_SEC = 4.0


def _lerp_rgb(
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _scale_hex(rgb: tuple[int, int, int], alpha: float) -> str:
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _build_ring_lut(
    mid_rgb: tuple[int, int, int],
    near_rgb: tuple[int, int, int],
) -> tuple[str, ...]:
    """Łagodne wyłanianie z idealnej czerni (#000000) aż po jasny pierwszy plan."""
    lut: list[str] = []
    black = (0, 0, 0)
    for i in range(LUT_LEVELS + 1):
        t = (i / LUT_LEVELS) ** 1.55
        if t < 0.58:
            rgb = _lerp_rgb(black, mid_rgb, t / 0.58)
        else:
            rgb = _lerp_rgb(mid_rgb, near_rgb, (t - 0.58) / 0.42)
        lut.append(_rgb_hex(rgb))
    return tuple(lut)


def _build_alpha_lut(
    rgb: tuple[int, int, int],
    levels: int,
    max_alpha: float = 1.0,
    gamma: float = 1.0,
) -> tuple[str, ...]:
    return tuple(
        _scale_hex(rgb, max_alpha * ((i / levels) ** gamma))
        for i in range(levels + 1)
    )


def _smooth_ease(t: float) -> float:
    """Łagodna krzywa kosinusoidalna bez szarpnięć (0 -> 1)."""
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def _title_alpha_at(elapsed: float) -> float:
    """Zwraca przezroczystość napisu (0.0 - 1.0) w zależności od czasu."""
    if elapsed < TITLE_INITIAL_DELAY_SEC:
        return 0.0
    cycle = (
        TITLE_FADE_IN_SEC
        + TITLE_HOLD_SEC
        + TITLE_FADE_OUT_SEC
        + TITLE_HIDDEN_SEC
    )
    t = (elapsed - TITLE_INITIAL_DELAY_SEC) % cycle
    if t < TITLE_FADE_IN_SEC:
        return _smooth_ease(t / max(1e-6, TITLE_FADE_IN_SEC))
    t -= TITLE_FADE_IN_SEC
    if t < TITLE_HOLD_SEC:
        return 1.0
    t -= TITLE_HOLD_SEC
    if t < TITLE_FADE_OUT_SEC:
        return 1.0 - _smooth_ease(t / max(1e-6, TITLE_FADE_OUT_SEC))
    return 0.0


def _pick_subtle_font(root: tk.Tk) -> str:
    system = platform.system()
    if system == "Windows":
        candidates = (
            "Segoe UI",
            "Calibri",
            "Arial",
        )
    elif system == "Darwin":
        candidates = (
            "Helvetica Neue",
            "Avenir Next",
            "Helvetica",
        )
    else:
        candidates = (
            "DejaVu Sans",
            "Noto Sans",
            "Liberation Sans",
        )
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return "TkDefaultFont"


_PALETTE = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
RING_LUT = _build_ring_lut(_PALETTE["ring_mid"], _PALETTE["ring_near"])
RIB_COLOR = _scale_hex(_PALETTE["rib"], 0.42)
STREAK_LUT = _build_alpha_lut(_PALETTE["streak"], LUT_LEVELS, max_alpha=0.95, gamma=1.65)
TITLE_LUT = _build_alpha_lut(
    _PALETTE["title"],
    TITLE_LUT_LEVELS,
    max_alpha=TITLE_MAX_ALPHA,
    gamma=1.18,
)


class _Particle:
    __slots__ = ("angle", "radius", "z", "speed_mult", "length_mult", "item_id")

    def __init__(self, random_z: bool = True) -> None:
        self.angle = random.uniform(0.0, math.tau)
        self.radius = random.uniform(0.28, 0.96) * RING_RADIUS
        self.z = (
            random.uniform(DEPTH_MIN, DEPTH_MAX)
            if random_z
            else random.uniform(DEPTH_MAX * 0.84, DEPTH_MAX)
        )
        self.speed_mult = random.uniform(0.75, 1.50)
        self.length_mult = random.uniform(1.8, 3.6)
        self.item_id = 0


def _tunnel_offset(z: float, phase: float) -> tuple[float, float]:
    """Zwraca płynne zakrzywienie środka tunelu (dx, dy) dla głębokości z."""
    depth_norm = max(0.0, z / DEPTH_MAX)
    bend = (depth_norm ** 1.65) * 4.8
    ox = math.sin(phase * 0.86 + z * 0.125) * bend
    oy = math.cos(phase * 0.62 + z * 0.10) * bend * 0.60
    return ox, oy


def run_wormhole() -> None:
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

    title_family = _pick_subtle_font(root)

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    unit_angles = [
        (i / RING_SEGMENTS) * math.tau for i in range(RING_SEGMENTS)
    ]
    rib_indices = [
        int(round(i * RING_SEGMENTS / RIB_COUNT)) % RING_SEGMENTS
        for i in range(RIB_COUNT)
    ]

    ring_ids: list[int] = []
    rib_ids: list[int] = []
    ring_z: list[float] = [
        DEPTH_MIN + (i / RING_COUNT) * (DEPTH_MAX - DEPTH_MIN)
        for i in range(RING_COUNT)
    ]
    particles: list[_Particle] = [
        _Particle(random_z=True) for _ in range(PARTICLE_COUNT)
    ]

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
        "fov": 900.0,
        "phase": 0.0,
        "twist": 0.0,
        "title_font": None,
        "title_id": 0,
        "title_shadow_id": 0,
        "last_title_lvl": -1,
        "last_shadow_on": False,
    }

    def _build_title(sw: int, sh: int) -> None:
        state["title_id"] = 0
        state["title_shadow_id"] = 0
        state["last_title_lvl"] = -1
        state["last_shadow_on"] = False

        if not SHOW_TITLE or not TITLE_TEXT:
            return

        font_size = max(12, min(16, int(round(sh * TITLE_FONT_SCALE))))
        title_font = tkfont.Font(
            root=root,
            family=title_family,
            size=font_size,
            weight="normal",
        )
        state["title_font"] = title_font

        bottom_margin = max(24, int(round(sh * TITLE_BOTTOM_MARGIN_RATIO)))
        title_y = sh - bottom_margin

        # Subtelny cień 1 px — niewidoczny na czerni, poprawia czytelność na tle pierścieni
        state["title_shadow_id"] = canvas.create_text(
            sw * 0.5,
            title_y + 1.0,
            text=TITLE_TEXT,
            font=title_font,
            fill=BG_COLOR,
            anchor="s",
            state="hidden",
        )
        state["title_id"] = canvas.create_text(
            sw * 0.5,
            title_y,
            text=TITLE_TEXT,
            font=title_font,
            fill=TITLE_LUT[0],
            anchor="s",
            state="hidden",
        )

    def _rebuild_scene(sw: int, sh: int) -> None:
        canvas.delete("all")
        ring_ids.clear()
        rib_ids.clear()

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = sh * 0.5
        state["fov"] = min(sw, sh) * FOV_FACTOR

        # 1) Zakrzywione żebra wzdłużne (delikatne tło siatki)
        for _ in range(RIB_COUNT):
            rid = canvas.create_line(
                0, 0, 0, 0,
                fill=RIB_COLOR,
                width=1,
                smooth=True,
                splinesteps=6,
            )
            rib_ids.append(rid)

        # 2) Gładkie pierścienie tunelu
        for _ in range(RING_COUNT):
            pid = canvas.create_polygon(
                [0, 0] * RING_SEGMENTS,
                fill="",
                outline=RING_LUT[0],
                width=1,
            )
            ring_ids.append(pid)

        # 3) Smugi warp
        for p in particles:
            p.item_id = canvas.create_line(
                0, 0, 0, 0,
                fill=STREAK_LUT[0],
                width=1,
                capstyle="round",
            )

        # 4) Dyskretny napis w dolnej części ekranu
        _build_title(sw, sh)

    def _project(x: float, y: float, z: float) -> tuple[float, float]:
        inv_z = float(state["fov"]) / max(DEPTH_MIN, z)
        return (
            float(state["cx"]) + x * inv_z,
            float(state["cy"]) + y * inv_z,
        )

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = max(canvas.winfo_width(), root.winfo_screenwidth(), 640)
        sh = max(canvas.winfo_height(), root.winfo_screenheight(), 480)
        _rebuild_scene(sw, sh)
        state["last_mono"] = time.monotonic()
        state["ready"] = True
        state["job"] = root.after(FRAME_MS, tick)

    def _on_configure(event: tk.Event) -> None:
        if event.widget is not canvas or not state["ready"] or state["closed"]:
            return
        w = int(event.width)
        h = int(event.height)
        if w < 64 or h < 64:
            return
        if abs(w - int(state["sw"])) < 4 and abs(h - int(state["sh"])) < 4:
            return
        _rebuild_scene(w, h)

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

    def _update_title(now_mono: float) -> None:
        title_id = int(state["title_id"])
        shadow_id = int(state["title_shadow_id"])
        if not title_id:
            return

        elapsed = now_mono - float(state["start_time"])
        alpha = _title_alpha_at(elapsed)
        lvl = max(0, min(TITLE_LUT_LEVELS, int(round(alpha * TITLE_LUT_LEVELS))))
        shadow_on = alpha >= TITLE_SHADOW_THRESHOLD

        if lvl == int(state["last_title_lvl"]) and shadow_on == bool(state["last_shadow_on"]):
            return

        state["last_title_lvl"] = lvl
        state["last_shadow_on"] = shadow_on

        if lvl == 0:
            canvas.itemconfigure(title_id, state="hidden")
            if shadow_id:
                canvas.itemconfigure(shadow_id, state="hidden")
        else:
            canvas.itemconfigure(title_id, fill=TITLE_LUT[lvl], state="normal")
            if shadow_id:
                canvas.itemconfigure(shadow_id, state="normal" if shadow_on else "hidden")

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        dt = min(0.05, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        phase = float(state["phase"]) + dt * CURVE_SPEED
        twist = float(state["twist"]) + dt * TWIST_SPEED
        state["phase"] = phase
        state["twist"] = twist

        dz = dt * TUNNEL_SPEED
        fov = float(state["fov"])
        cx = float(state["cx"])
        cy = float(state["cy"])
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        tag_raise = canvas.tag_raise

        # 1) Przesuń pierścienie w stronę kamery i posortuj od najdalszego
        order: list[tuple[float, int]] = []
        for idx in range(RING_COUNT):
            z = ring_z[idx] - dz
            while z < DEPTH_MIN:
                z += DEPTH_MAX - DEPTH_MIN
            ring_z[idx] = z
            order.append((z, idx))
        order.sort(reverse=True)

        rib_paths: list[list[float]] = [[] for _ in range(RIB_COUNT)]

        # 2) Pierścienie i zbieranie wierzchołków dla żeber
        for z, idx in order:
            ox, oy = _tunnel_offset(z, phase)
            inv_z = fov / z
            z_norm = 1.0 - ((z - DEPTH_MIN) / (DEPTH_MAX - DEPTH_MIN))
            z_twist = twist + z * 0.08
            r_wave = RING_RADIUS * (
                1.0 + 0.07 * math.sin(z * 0.48 - phase * 2.2)
            )

            pts: list[float] = []
            for base_ang in unit_angles:
                ang = base_ang + z_twist
                pts.append(cx + (ox + math.cos(ang) * r_wave) * inv_z)
                pts.append(cy + (oy + math.sin(ang) * r_wave) * inv_z)

            for r_i, seg_idx in enumerate(rib_indices):
                rib_paths[r_i].append(pts[seg_idx * 2])
                rib_paths[r_i].append(pts[seg_idx * 2 + 1])

            lvl = max(0, min(LUT_LEVELS, int(round(z_norm * LUT_LEVELS))))
            width = 1 if z_norm < 0.72 else 2
            rid = ring_ids[idx]
            coords(rid, *pts)
            itemconfigure(rid, outline=RING_LUT[lvl], width=width)
            tag_raise(rid)

        # 3) Zakrzywione żebra biegnące wzdłuż ścian tunelu
        for r_i, rib_id in enumerate(rib_ids):
            path = rib_paths[r_i]
            if len(path) >= 4:
                coords(rib_id, *path)

        # 4) Smugi warp
        for p in particles:
            z_head = p.z - dz * p.speed_mult * PARTICLE_SPEED_MULT
            if z_head < DEPTH_MIN:
                p.angle = random.uniform(0.0, math.tau)
                p.radius = random.uniform(0.28, 0.96) * RING_RADIUS
                p.z = random.uniform(DEPTH_MAX * 0.84, DEPTH_MAX)
                p.speed_mult = random.uniform(0.75, 1.50)
                p.length_mult = random.uniform(1.8, 3.6)
                z_head = p.z
                z_tail = p.z + 0.32
            else:
                z_tail = z_head + dz * p.speed_mult * PARTICLE_SPEED_MULT * p.length_mult
                p.z = z_head

            ox1, oy1 = _tunnel_offset(z_tail, phase)
            ox2, oy2 = _tunnel_offset(z_head, phase)
            ang = p.angle + twist * 0.55
            ca, sa = math.cos(ang), math.sin(ang)

            sx1, sy1 = _project(ox1 + ca * p.radius, oy1 + sa * p.radius, z_tail)
            sx2, sy2 = _project(ox2 + ca * p.radius, oy2 + sa * p.radius, z_head)

            z_norm = 1.0 - ((z_head - DEPTH_MIN) / (DEPTH_MAX - DEPTH_MIN))
            lvl = max(0, min(LUT_LEVELS, int(round(z_norm * LUT_LEVELS))))
            w = 1 if z_norm < 0.65 else 2

            coords(p.item_id, sx1, sy1, sx2, sy2)
            itemconfigure(p.item_id, fill=STREAK_LUT[lvl], width=w)
            tag_raise(p.item_id)

        # 5) Dyskretny napis zawsze nad warstwami tunelu
        title_id = int(state["title_id"])
        if title_id:
            _update_title(now_mono)
            shadow_id = int(state["title_shadow_id"])
            if shadow_id:
                tag_raise(shadow_id)
            tag_raise(title_id)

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
    run_wormhole()