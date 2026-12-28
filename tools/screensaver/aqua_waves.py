#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Aqua Sinusoid Waves Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Relaksujący wygaszacz w stylu Kajotte Studio — hipnotyzujące fale sinusoidalne.
EN: Relaxing Kajotte Studio-style screensaver — hypnotic sine waves.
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
FRAME_MS = 25
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Parametry fal sinusoidalnych / Sine wave geometry
RIBBON_COUNT = 16
SAMPLE_SPACING_PX = 18
MIN_SAMPLES = 64
MAX_SAMPLES = 128

# Subtelne drobinki świetlne w strefie fal / Ambient floating motes
SHOW_PARTICLES = True
MOTE_COUNT = 22

# Paleta Green Aqua (HSV: 0.42 = szmaragdowa zieleń, 0.48 = jasny akwamaryn)
BG_COLOR = "#000000"
HUE_CENTER = 0.452
HUE_SPREAD = 0.036
HUE_BREATH = 0.012

# Delikatny znak wodny / Subtle brand watermark
SHOW_BRAND = True
BRAND_TEXT = "Kajotte Studio"
BRAND_BASE_RGB = (82, 224, 192)
BRAND_ALPHA = 0.32

# Konfiguracja 3 głównych fal z poświatą:
# (freq1, speed1, freq2, speed2, freq3, speed3, phase_offset, hue_offset, amp_mul)
HERO_SPECS: tuple[tuple[float, float, float, float, float, float, float, float, float], ...] = (
    (1.38, 0.72, 2.35, -0.44, 0.80, 0.26, -0.78, -0.014, 0.92),
    (1.62, 0.88, 2.82, -0.57, 0.92, 0.31, 0.00, 0.000, 1.00),
    (1.86, 0.65, 2.22, -0.49, 0.74, -0.24, 0.84, 0.015, 0.88),
)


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


class _RibbonWave:
    __slots__ = (
        "centered",
        "edge_bell",
        "phase",
        "k1",
        "k2",
        "k3",
        "item_id",
        "flat",
        "last_color",
    )

    def __init__(self, idx: int, total: int) -> None:
        p = idx / max(1, total - 1)
        c = p - 0.5
        self.centered = c
        self.edge_bell = math.sin(p * math.pi) ** 0.88
        self.phase = c * 2.55
        self.k1 = math.tau * (1.55 + c * 0.38)
        self.k2 = math.tau * (2.65 - c * 0.28)
        self.k3 = math.tau * 0.85
        self.item_id = 0
        self.flat: list[float] = []
        self.last_color = BG_COLOR


class _HeroWave:
    __slots__ = (
        "k1",
        "s1",
        "k2",
        "s2",
        "k3",
        "s3",
        "phase",
        "hue_offset",
        "amp_mul",
        "outer_id",
        "inner_id",
        "core_id",
        "flat",
        "last_outer",
        "last_inner",
        "last_core",
    )

    def __init__(
        self,
        spec: tuple[float, float, float, float, float, float, float, float, float],
    ) -> None:
        f1, s1, f2, s2, f3, s3, phase, hue_offset, amp_mul = spec
        self.k1 = math.tau * f1
        self.s1 = s1
        self.k2 = math.tau * f2
        self.s2 = s2
        self.k3 = math.tau * f3
        self.s3 = s3
        self.phase = phase
        self.hue_offset = hue_offset
        self.amp_mul = amp_mul
        self.outer_id = 0
        self.inner_id = 0
        self.core_id = 0
        self.flat: list[float] = []
        self.last_outer = BG_COLOR
        self.last_inner = BG_COLOR
        self.last_core = BG_COLOR


class _Mote:
    __slots__ = (
        "x",
        "y",
        "vx",
        "bob_amp",
        "bob_speed",
        "phase",
        "radius",
        "hue_offset",
        "base_val",
        "item_id",
        "last_color",
    )

    def __init__(self, sw: float, sh: float) -> None:
        self.x = random.uniform(0.0, sw)
        y_raw = random.gauss(sh * 0.5, sh * 0.16)
        self.y = max(sh * 0.18, min(sh * 0.82, y_raw))
        self.vx = random.uniform(7.0, 22.0) * (1.0 if random.random() < 0.72 else -1.0)
        self.bob_amp = random.uniform(5.0, 18.0)
        self.bob_speed = random.uniform(0.35, 0.90)
        self.phase = random.uniform(0.0, math.tau)
        self.radius = random.uniform(1.1, 2.5) * max(0.8, min(1.35, sh / 1080.0))
        self.hue_offset = random.uniform(-0.022, 0.022)
        self.base_val = random.uniform(0.18, 0.42)
        self.item_id = 0
        self.last_color = BG_COLOR


def run_aqua_waves() -> None:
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

    ribbons: list[_RibbonWave] = []
    heroes: list[_HeroWave] = []
    motes: list[_Mote] = []

    us: list[float] = []
    envs_ribbon: list[float] = []
    envs_hero: list[float] = []

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "phase_t": random.uniform(0.0, 12.0),
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "brand_id": None,
    }

    def _rebuild_geometry(sw: float, sh: float) -> None:
        count = max(MIN_SAMPLES, min(MAX_SAMPLES, int(round(sw / SAMPLE_SPACING_PX))))
        denom = max(1, count - 1)
        xs = [(i / denom) * sw for i in range(count)]

        us.clear()
        envs_ribbon.clear()
        envs_hero.clear()
        for i in range(count):
            u = i / denom
            s = math.sin(u * math.pi)
            us.append(u)
            envs_ribbon.append(0.24 + 0.76 * (s ** 0.80))
            envs_hero.append(0.32 + 0.68 * (s ** 0.62))

        flat_len = count * 2
        for wave in ribbons:
            wave.flat = [0.0] * flat_len
            for j in range(count):
                wave.flat[j * 2] = xs[j]

        for hero in heroes:
            hero.flat = [0.0] * flat_len
            for j in range(count):
                hero.flat[j * 2] = xs[j]

    def _position_brand() -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        sw = float(state["sw"])
        sh = float(state["sh"])
        margin_bottom = max(24, int(round(sh * 0.04)))
        canvas.coords(int(brand_id), sw * 0.5, sh - margin_bottom)

    def _draw_frame(t: float, dt: float) -> None:
        sw = float(state["sw"])
        sh = float(state["sh"])
        cy = sh * 0.5
        sample_count = len(us)

        breath = 0.86 + 0.14 * math.sin(t * 0.42)
        hue_drift = math.sin(t * 0.22) * HUE_BREATH
        sin = math.sin
        cos = math.cos
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        # Drobinki unoszące się w tle wokół pasma fal
        if motes:
            pad_x = 24.0
            for mote in motes:
                mote.x += mote.vx * dt
                if mote.x > sw + pad_x:
                    mote.x = -pad_x
                elif mote.x < -pad_x:
                    mote.x = sw + pad_x

                mx = mote.x
                my = mote.y + sin(t * mote.bob_speed + mote.phase) * mote.bob_amp
                r = mote.radius
                coords(mote.item_id, mx - r, my - r, mx + r, my + r)

                twinkle = 0.35 + 0.65 * (0.5 + 0.5 * sin(t * 0.85 + mote.phase))
                m_color = _hsv_to_hex(
                    HUE_CENTER + hue_drift + mote.hue_offset,
                    0.72,
                    mote.base_val * twinkle,
                )
                if m_color != mote.last_color:
                    mote.last_color = m_color
                    itemconfigure(mote.item_id, fill=m_color)

        # Warstwa jedwabistych wstęg sinusoidalnych
        r_amp1 = sh * 0.155 * breath
        r_amp3 = sh * 0.032
        t1 = t * 0.85
        t2 = t * 0.53
        t3 = t * 0.29
        for wave in ribbons:
            c = wave.centered
            k1 = wave.k1
            k2 = wave.k2
            k3 = wave.k3
            ph1 = t1 + wave.phase
            ph2 = -t2 + wave.phase * 1.45
            ph3 = t3 - c * 2.1
            amp2 = sh * 0.055 * (0.85 + 0.15 * cos(t * 0.31 + c * 1.8))
            flat = wave.flat

            for j in range(sample_count):
                u = us[j]
                y = cy + envs_ribbon[j] * (
                    r_amp1 * sin(u * k1 + ph1)
                    + amp2 * sin(u * k2 + ph2)
                    + r_amp3 * sin(u * k3 + ph3)
                )
                flat[j * 2 + 1] = y

            coords(wave.item_id, *flat)

            shimmer = 0.88 + 0.12 * sin(t * 0.90 + c * 5.0)
            hue = HUE_CENTER + c * HUE_SPREAD + hue_drift
            sat = 0.86 - 0.16 * wave.edge_bell
            val = (0.18 + 0.52 * wave.edge_bell) * shimmer
            color = _hsv_to_hex(hue, sat, val)
            if color != wave.last_color:
                wave.last_color = color
                itemconfigure(wave.item_id, fill=color)

        # 3 główne fale z miękką dwuwarstwową poświatą
        h_base1 = sh * 0.165 * breath
        h_base2 = sh * 0.058
        h_base3 = sh * 0.025
        for hero in heroes:
            am = hero.amp_mul
            a1 = h_base1 * am
            a2 = h_base2 * am
            a3 = h_base3 * am
            k1 = hero.k1
            k2 = hero.k2
            k3 = hero.k3
            ph1 = t * hero.s1 + hero.phase
            ph2 = t * hero.s2 + hero.phase * 1.35
            ph3 = t * hero.s3 - hero.phase * 0.8
            flat = hero.flat

            for j in range(sample_count):
                u = us[j]
                y = cy + envs_hero[j] * (
                    a1 * sin(u * k1 + ph1)
                    + a2 * sin(u * k2 + ph2)
                    + a3 * sin(u * k3 + ph3)
                )
                flat[j * 2 + 1] = y

            coords(hero.outer_id, *flat)
            coords(hero.inner_id, *flat)
            coords(hero.core_id, *flat)

            pulse = 0.90 + 0.10 * sin(t * 0.72 + hero.phase)
            h_hue = HUE_CENTER + hero.hue_offset + hue_drift * 0.8
            c_outer = _hsv_to_hex(h_hue - 0.008, 0.92, 0.16 * pulse)
            c_inner = _hsv_to_hex(h_hue - 0.002, 0.84, 0.34 * pulse)
            c_core = _hsv_to_hex(h_hue + 0.008, 0.56, 0.97 * pulse)

            if c_outer != hero.last_outer:
                hero.last_outer = c_outer
                itemconfigure(hero.outer_id, fill=c_outer)
            if c_inner != hero.last_inner:
                hero.last_inner = c_inner
                itemconfigure(hero.inner_id, fill=c_inner)
            if c_core != hero.last_core:
                hero.last_core = c_core
                itemconfigure(hero.core_id, fill=c_core)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        state["sw"] = sw
        state["sh"] = sh

        # Kolejność warstw z-order: drobinki -> wstęgi -> poświaty -> rdzenie -> podpis
        motes.clear()
        if SHOW_PARTICLES:
            for _ in range(MOTE_COUNT):
                mote = _Mote(sw, sh)
                mote.item_id = canvas.create_oval(
                    0, 0, 1, 1, fill=BG_COLOR, outline=""
                )
                motes.append(mote)

        ribbons.clear()
        for i in range(RIBBON_COUNT):
            wave = _RibbonWave(i, RIBBON_COUNT)
            wave.item_id = canvas.create_line(
                0,
                0,
                1,
                0,
                fill=BG_COLOR,
                width=1,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            ribbons.append(wave)

        heroes.clear()
        for spec in HERO_SPECS:
            hero = _HeroWave(spec)
            hero.outer_id = canvas.create_line(
                0,
                0,
                1,
                0,
                fill=BG_COLOR,
                width=9,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            hero.inner_id = canvas.create_line(
                0,
                0,
                1,
                0,
                fill=BG_COLOR,
                width=4,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            hero.core_id = canvas.create_line(
                0,
                0,
                1,
                0,
                fill=BG_COLOR,
                width=2,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
            heroes.append(hero)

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

        _rebuild_geometry(sw, sh)
        _draw_frame(float(state["phase_t"]), 0.0)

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
        old_w = float(state["sw"])
        old_h = float(state["sh"])
        if w == old_w and h == old_h:
            return

        scale_x = w / old_w if old_w > 0.0 else 1.0
        scale_y = h / old_h if old_h > 0.0 else 1.0
        for mote in motes:
            mote.x *= scale_x
            mote.y *= scale_y

        state["sw"] = w
        state["sh"] = h
        _rebuild_geometry(w, h)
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

        phase_t = float(state["phase_t"]) + dt
        state["phase_t"] = phase_t

        _draw_frame(phase_t, dt)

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
    run_aqua_waves()