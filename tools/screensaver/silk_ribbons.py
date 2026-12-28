#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Silk Ribbons Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Stylowy wygaszacz ekranu — rzeźbiarskie, świetliste wstęgi z jedwabnej
    siatki linii falujące w czystej czerni z subtelnym pyłem świetlnym oraz
    dyskretnym, czytelnym napisem "Kajotte Studio" na dole ekranu.
    Chroniony przez SAKS_SESSION_KEY. Czysty Python 3 + tkinter.
EN: Stylish screensaver — sculptural luminous silk-ribbon filaments undulating
    across pure black with subtle floating light motes and a discreet, legible
    fading "Kajotte Studio" label at the bottom.
    Protected by SAKS_SESSION_KEY. Pure Python 3 + tkinter.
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

# Wybór palety / Color theme: "aqua" | "gold" | "silver"
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "veil": (24, 128, 120),
        "edge": (12, 74, 76),
        "mid": (38, 200, 180),
        "sheen": (212, 255, 247),
        "mote": (168, 244, 232),
        "title": (182, 244, 234),
    },
    "gold": {
        "veil": (118, 84, 34),
        "edge": (78, 50, 20),
        "mid": (216, 166, 80),
        "sheen": (255, 242, 204),
        "mote": (248, 214, 146),
        "title": (236, 210, 162),
    },
    "silver": {
        "veil": (64, 78, 96),
        "edge": (38, 48, 62),
        "mid": (158, 180, 204),
        "sheen": (240, 246, 255),
        "mote": (212, 226, 244),
        "title": (210, 224, 238),
    },
}

# Parametry jedwabnych wstęg / Silk ribbon geometry & motion
MAIN_STRANDS = 32        # liczba nici głównej, skręcającej się wstęgi
VEIL_STRANDS = 14        # liczba subtelnych nici tła (efekt głębi)
SAMPLES = 56             # gładkość krzywej na szerokość ekranu
WAVE_SPEED = 0.38        # spokojne, hipnotyczne tempo animacji
LUT_LEVELS = 80

# Subtelny pył świetlny w negatywnej przestrzeni / Floating ambient light motes
MOTE_COUNT = 36
MOTE_LUT_LEVELS = 48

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


def _build_silk_lut(
    edge_rgb: tuple[int, int, int],
    mid_rgb: tuple[int, int, int],
    sheen_rgb: tuple[int, int, int],
) -> tuple[str, ...]:
    """Paleta jedwabiu: od głębokiego cienia przez barwę bazową po perłowy błysk."""
    lut: list[str] = []
    black = (0, 0, 0)
    for i in range(LUT_LEVELS + 1):
        t = i / LUT_LEVELS
        if t < 0.22:
            rgb = _lerp_rgb(black, edge_rgb, (t / 0.22) ** 1.15)
        elif t < 0.66:
            rgb = _lerp_rgb(edge_rgb, mid_rgb, (t - 0.22) / 0.44)
        else:
            rgb = _lerp_rgb(mid_rgb, sheen_rgb, ((t - 0.66) / 0.34) ** 1.25)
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
        candidates = ("Segoe UI", "Calibri", "Arial")
    elif system == "Darwin":
        candidates = ("Helvetica Neue", "Avenir Next", "Helvetica")
    else:
        candidates = ("DejaVu Sans", "Noto Sans", "Liberation Sans")
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return "TkDefaultFont"


_PALETTE = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
SILK_LUT = _build_silk_lut(_PALETTE["edge"], _PALETTE["mid"], _PALETTE["sheen"])
VEIL_LUT = _build_alpha_lut(_PALETTE["veil"], LUT_LEVELS, max_alpha=0.68, gamma=1.25)
MOTE_LUT = _build_alpha_lut(_PALETTE["mote"], MOTE_LUT_LEVELS, max_alpha=0.68, gamma=1.35)
TITLE_LUT = _build_alpha_lut(
    _PALETTE["title"],
    TITLE_LUT_LEVELS,
    max_alpha=TITLE_MAX_ALPHA,
    gamma=1.18,
)


class _Mote:
    __slots__ = ("nx", "ny", "vx", "vy", "size", "phase", "freq", "item_id", "last_lvl")

    def __init__(self) -> None:
        self.nx = random.random()
        self.ny = random.uniform(0.06, 0.88)
        self.vx = random.uniform(-0.008, 0.008)
        self.vy = random.uniform(-0.011, -0.003)
        self.size = random.uniform(1.0, 2.2)
        self.phase = random.uniform(0.0, math.tau)
        self.freq = random.uniform(0.32, 0.85)
        self.item_id = 0
        self.last_lvl = -1


class _Strand:
    __slots__ = ("v", "bell", "item_id", "last_color")

    def __init__(self, v: float, bell: float) -> None:
        self.v = v        # pozycja poprzeczna we wstędze (-1.0 .. 1.0)
        self.bell = bell  # miękkie wygaszanie na brzegach wstęgi (0.0 .. 1.0)
        self.item_id = 0
        self.last_color = BG_COLOR


def run_silk_ribbons() -> None:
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

    # Siatka próbek lekko wysunięta poza krawędzie (brak urwanych końców)
    u_vals: tuple[float, ...] = tuple(
        -0.04 + (i / (SAMPLES - 1)) * 1.08 for i in range(SAMPLES)
    )
    sin_env: tuple[float, ...] = tuple(
        0.62 + 0.38 * math.sin(max(0.0, min(1.0, u)) * math.pi) for u in u_vals
    )

    main_strands: list[_Strand] = []
    for idx in range(MAIN_STRANDS):
        v = -1.0 + 2.0 * (idx / max(1, MAIN_STRANDS - 1))
        bell = math.exp(-(v * v) * 1.45)
        main_strands.append(_Strand(v, bell))

    veil_strands: list[_Strand] = []
    for idx in range(VEIL_STRANDS):
        v = -1.0 + 2.0 * (idx / max(1, VEIL_STRANDS - 1))
        bell = math.exp(-(v * v) * 1.35)
        veil_strands.append(_Strand(v, bell))

    motes: list[_Mote] = [_Mote() for _ in range(MOTE_COUNT)]

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "mouse_anchor": None,
        "sw": 1920,
        "sh": 1080,
        "xs": [],
        "phase": 0.4,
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

        # Subtelny cień 1 px — niewidoczny na czerni, odcina tekst na jasnych pasmach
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
        state["sw"] = sw
        state["sh"] = sh
        state["xs"] = [u * sw for u in u_vals]

        zero_pts = [0.0, sh * 0.5] * SAMPLES

        # 1) Pył świetlny w głębokim tle
        for m in motes:
            m.last_lvl = -1
            m.item_id = canvas.create_oval(
                0, 0, 0, 0,
                fill=BG_COLOR,
                outline="",
                state="hidden",
            )

        # 2) Tylny welon — cicha, głęboka kontrfala
        for s in veil_strands:
            s.last_color = BG_COLOR
            s.item_id = canvas.create_line(
                *zero_pts,
                fill=VEIL_LUT[0],
                width=1,
                capstyle="round",
                joinstyle="round",
            )

        # 3) Główna rzeźba świetlna (jedwabne nici o stałej grubości 1 px)
        for s in main_strands:
            s.last_color = BG_COLOR
            s.item_id = canvas.create_line(
                *zero_pts,
                fill=SILK_LUT[0],
                width=1,
                capstyle="round",
                joinstyle="round",
            )

        # 4) Dyskretny napis w dolnej części ekranu
        _build_title(sw, sh)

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

        phase = float(state["phase"]) + dt * WAVE_SPEED
        state["phase"] = phase

        sw = float(state["sw"])
        sh = float(state["sh"])
        cy_main = sh * 0.455
        cy_veil = sh * 0.490
        xs: list[float] = state["xs"]  # type: ignore[assignment]
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        sin = math.sin
        cos = math.cos

        # Prekalkulacja osi kręgosłupa i kątów skrętu dla bieżącej klatki
        main_spine_y: list[float] = []
        main_twist: list[float] = []
        main_spread: list[float] = []

        veil_spine_y: list[float] = []
        veil_twist: list[float] = []
        veil_spread: list[float] = []

        tilt_main = -0.15 * cos(phase * 0.26)
        tilt_veil = 0.11 * sin(phase * 0.22 + 0.8)
        amp_main = sh * 0.130
        amp_veil = sh * 0.105
        spread_main_base = sh * 0.235
        spread_veil_base = sh * 0.265

        for idx, u in enumerate(u_vals):
            env = sin_env[idx]
            u_c = u - 0.5

            # Główna wstęga (szeroki łuk z naturalnymi węzłami światła)
            spine_m = (
                cy_main
                + amp_main * (
                    0.78 * sin(u * 3.8 - phase * 0.90)
                    + 0.28 * sin(u * 6.3 + phase * 0.52)
                )
                + sh * tilt_main * u_c
            )
            tw_m = u * 3.2 + phase * 0.65 + 0.45 * sin(u * 2.2 - phase * 0.35)
            sp_m = spread_main_base * env * (0.85 + 0.20 * sin(u * 2.6 - phase * 0.42))
            main_spine_y.append(spine_m)
            main_twist.append(tw_m)
            main_spread.append(sp_m)

            # Tylny welon (spokojniejsza kontrfala w głębi)
            spine_v = (
                cy_veil
                + amp_veil * (
                    0.72 * sin(u * 3.1 + phase * 0.58 + 1.6)
                    + 0.28 * cos(u * 5.2 - phase * 0.40)
                )
                + sh * tilt_veil * u_c
            )
            tw_v = u * 2.6 - phase * 0.48 + 2.1
            sp_v = spread_veil_base * env * (0.80 + 0.22 * cos(u * 2.3 + phase * 0.36))
            veil_spine_y.append(spine_v)
            veil_twist.append(tw_v)
            veil_spread.append(sp_v)

        # 1) Unoszący się pył świetlny (wyciszony u samego dołu pod napisem)
        for m in motes:
            m.nx += m.vx * dt
            m.ny += m.vy * dt
            if m.ny < -0.02:
                m.ny = 0.92
                m.nx = random.random()
            if m.nx < -0.02:
                m.nx = 1.02
            elif m.nx > 1.02:
                m.nx = -0.02

            twinkle = 0.5 + 0.5 * sin(phase * m.freq * 2.2 + m.phase)
            bottom_fade = max(0.0, min(1.0, (0.91 - m.ny) / 0.14))
            lvl = int(round((twinkle ** 1.65) * bottom_fade * MOTE_LUT_LEVELS))
            if lvl < 0:
                lvl = 0
            elif lvl > MOTE_LUT_LEVELS:
                lvl = MOTE_LUT_LEVELS

            if lvl == 0:
                if m.last_lvl != 0:
                    m.last_lvl = 0
                    itemconfigure(m.item_id, state="hidden")
                continue

            px = m.nx * sw + sin(phase * 0.65 + m.phase) * 6.0
            py = m.ny * sh
            r = m.size * (0.82 + 0.28 * twinkle)
            coords(m.item_id, px - r, py - r, px + r, py + r)
            if lvl != m.last_lvl:
                was_hidden = m.last_lvl <= 0
                m.last_lvl = lvl
                if was_hidden:
                    itemconfigure(m.item_id, fill=MOTE_LUT[lvl], state="normal")
                else:
                    itemconfigure(m.item_id, fill=MOTE_LUT[lvl])

        # 2) Tylny welon — delikatna głębia tła
        for s in veil_strands:
            v = s.v
            pts_v: list[float] = []
            depth_acc = 0.0
            for idx in range(SAMPLES):
                tw = veil_twist[idx]
                local_phase = tw + v * 0.85
                y = (
                    veil_spine_y[idx]
                    + veil_spread[idx] * (
                        v * sin(local_phase)
                        + 0.10 * sin(u_vals[idx] * 5.2 - phase * 0.65 + v * 2.0)
                    )
                )
                depth_acc += cos(local_phase)
                pts_v.append(xs[idx])
                pts_v.append(y)

            depth_n = 0.5 + 0.5 * (depth_acc / SAMPLES)
            lum = (0.28 + 0.72 * depth_n) * (0.30 + 0.70 * s.bell)
            lvl = max(0, min(LUT_LEVELS, int(round(lum * LUT_LEVELS))))
            col = VEIL_LUT[lvl]
            coords(s.item_id, *pts_v)
            if col != s.last_color:
                s.last_color = col
                itemconfigure(s.item_id, fill=col)

        # 3) Główna rzeźba jedwabna — perłowe rozbłyski na krawędziach fałd
        for s in main_strands:
            v = s.v
            pts_m: list[float] = []
            depth_acc = 0.0
            v_twist = v * 0.72
            for idx in range(SAMPLES):
                u = u_vals[idx]
                tw = main_twist[idx]
                local_phase = tw + v_twist
                harmonic = 0.14 * sin(u * 5.6 + v * 2.2 + phase * 0.80)
                y = (
                    main_spine_y[idx]
                    + main_spread[idx] * (v * sin(local_phase) + harmonic)
                )
                depth_acc += cos(local_phase)
                pts_m.append(xs[idx])
                pts_m.append(y)

            depth_n = 0.5 + 0.5 * (depth_acc / SAMPLES)
            sheen = 0.5 + 0.5 * sin(phase * 1.05 - v * 2.6)
            lum = (0.24 + 0.54 * depth_n + 0.42 * (sheen ** 1.35)) * (0.28 + 0.72 * s.bell)
            lvl = max(0, min(LUT_LEVELS, int(round(lum * LUT_LEVELS))))
            col = SILK_LUT[lvl]

            coords(s.item_id, *pts_m)
            if col != s.last_color:
                s.last_color = col
                itemconfigure(s.item_id, fill=col)

        # 4) Dyskretny napis zawsze nad wstęgami
        title_id = int(state["title_id"])
        if title_id:
            _update_title(now_mono)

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
    run_silk_ribbons()