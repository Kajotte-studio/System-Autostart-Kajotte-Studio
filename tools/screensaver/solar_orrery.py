#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Minimalist Solar Orrery Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczne planetarium (widok z góry) — rzeczywiste proporcje okresów orbitalnych.
EN: Minimalist top-down solar orrery screensaver — true orbital period ratios.
"""

from __future__ import annotations

import datetime
import locale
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

# Język podpisów: "auto" (wg systemu / SAKS_LANG) | "pl" | "en" | "both"
LANGUAGE = "auto"

# Ustawienie etykiet: "orbit" (gładko na zewnątrz orbity) | "below" (sztywno pod planetą)
LABEL_MODE = "orbit"
LABEL_SMOOTH_EPS = 0.03

# Tempo symulacji (1 pełny obieg Ziemi w sekundach; reszta planet wg realnych proporcji)
EARTH_ORBIT_SEC = 60.0
EARTH_PERIOD_DAYS = 365.25636
MOON_PERIOD_DAYS = 27.32166
USE_REAL_DATE_EPOCH = True  # False = losowe pozycje początkowe planet

# Elementy sceny / Visual toggles
SHOW_STARS = True
SHOW_ASTEROID_BELT = True
ASTEROID_COUNT = 96
SHOW_MOON = True
SHOW_TRAILS = True
TRAIL_SEGMENTS = 5
SHOW_ECLIPTIC_RING = True
SHOW_LABELS = True
SHOW_READOUT = True
SHOW_BRAND = True

# Kolorystyka nocna / Nighttime palette
BG_COLOR = "#000000"
ORBIT_COLOR = "#1c242c"
ORBIT_RGB = (28, 36, 44)
EARTH_ORBIT_COLOR = "#1e3533"
EARTH_ORBIT_RGB = (30, 53, 51)
ECLIPTIC_RING_COLOR = "#151c24"
ECLIPTIC_TICK_COLOR = "#26323e"
LABEL_RGB = (168, 184, 198)
LABEL_ALPHA = 0.62
READOUT_RGB = (130, 178, 182)
READOUT_ALPHA = 0.42
BRAND_TEXT = "Kajotte Studio"
BRAND_BASE_RGB = (82, 224, 192)
BRAND_ALPHA = 0.30

# Epoka referencyjna J2000.0 (przybliżone średnie długości ekliptyczne, w stopniach)
J2000_UTC = datetime.datetime(2000, 1, 1, 12, 0, 0, tzinfo=datetime.timezone.utc)

# Dane planet (odległości ułożone schematycznie dla czytelnego układu na ekranie):
# (pl, en, okres_dni, L0_deg_J2000, r_orb_frac, size_px_1080p, rgb, trail_deg, has_rings)
PLANET_SPECS: tuple[
    tuple[str, str, float, float, float, float, tuple[int, int, int], float, bool],
    ...,
] = (
    ("Merkury", "Mercury", 87.969, 252.25, 0.155, 2.7, (176, 168, 158), 54.0, False),
    ("Wenus", "Venus", 224.701, 181.98, 0.225, 4.1, (224, 194, 140), 46.0, False),
    ("Ziemia", "Earth", EARTH_PERIOD_DAYS, 100.46, 0.305, 4.4, (92, 174, 206), 42.0, False),
    ("Mars", "Mars", 686.980, 355.45, 0.388, 3.4, (202, 114, 82), 36.0, False),
    ("Jowisz", "Jupiter", 4332.589, 34.35, 0.585, 8.2, (206, 182, 144), 28.0, False),
    ("Saturn", "Saturn", 10759.220, 50.08, 0.720, 6.7, (218, 200, 152), 24.0, True),
    ("Uran", "Uranus", 30688.500, 313.23, 0.855, 5.1, (134, 202, 210), 20.0, False),
    ("Neptun", "Neptune", 60195.000, 304.88, 0.975, 4.9, (92, 134, 208), 18.0, False),
)

# Warstwy korony i tarczy Słońca: (mnożnik promienia względem max_r, rgb bazowy, alfa bazowa, czy oddycha)
SUN_LAYERS: tuple[tuple[float, tuple[int, int, int], float, bool], ...] = (
    (0.118, (186, 94, 24), 0.08, True),
    (0.086, (214, 116, 28), 0.16, True),
    (0.062, (238, 148, 42), 0.30, True),
    (0.045, (248, 184, 72), 0.58, False),
    (0.032, (255, 218, 128), 0.90, False),
    (0.020, (255, 246, 214), 1.00, False),
)

SATURN_RING_TILT_RAD = math.radians(-24.0)
SATURN_RING_COS = math.cos(SATURN_RING_TILT_RAD)
SATURN_RING_SIN = math.sin(SATURN_RING_TILT_RAD)
RING_HALF_STEPS = 14


def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    return (
        f"#{max(0, min(255, int(round(rgb[0])))):02x}"
        f"{max(0, min(255, int(round(rgb[1])))):02x}"
        f"{max(0, min(255, int(round(rgb[2])))):02x}"
    )


def _color_with_alpha(rgb: tuple[int, int, int], alpha: float) -> str:
    """Miesza kolor RGB z czystą czernią (#000000) w celu uzyskania efektu przezroczystości."""
    a = max(0.0, min(1.0, alpha))
    return _rgb_hex((rgb[0] * a, rgb[1] * a, rgb[2] * a))


def _blend_rgb(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> str:
    """Miesza kolor pierwszoplanowy z kolorem tła/orbity."""
    t = max(0.0, min(1.0, amount))
    return _rgb_hex(
        (
            bg[0] + (fg[0] - bg[0]) * t,
            bg[1] + (fg[1] - bg[1]) * t,
            bg[2] + (fg[2] - bg[2]) * t,
        )
    )


def _resolve_language() -> str:
    mode = LANGUAGE.strip().lower()
    if mode in ("pl", "en", "both"):
        return mode

    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang.startswith("pl"):
        return "pl"
    if env_lang.startswith("en"):
        return "en"

    try:
        loc_name = (locale.getlocale()[0] or "").lower()
    except Exception:
        loc_name = ""
    if loc_name.startswith("pl") or "polish" in loc_name:
        return "pl"
    return "en"


def _format_label(name_pl: str, name_en: str, lang: str) -> str:
    if lang == "both":
        if name_pl == name_en:
            return name_pl
        return f"{name_pl} · {name_en}"
    return name_pl if lang == "pl" else name_en


def _pick_mono_font(root: tk.Tk) -> str:
    system = platform.system()
    if system == "Windows":
        candidates = ("Consolas", "Cascadia Mono", "Courier New")
    elif system == "Darwin":
        candidates = ("Menlo", "Monaco", "Courier New")
    else:
        candidates = ("DejaVu Sans Mono", "Liberation Mono", "Ubuntu Mono", "Courier")
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return "TkFixedFont"


def _pick_ui_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _format_sim_date(
    start_date: datetime.date,
    sim_days: float,
    lang: str,
) -> str:
    sec_label = int(round(EARTH_ORBIT_SEC))
    try:
        cur = start_date + datetime.timedelta(days=int(sim_days))
        date_str = f"{cur.year:04d}-{cur.month:02d}"
    except OverflowError:
        year = start_date.year + int(sim_days // EARTH_PERIOD_DAYS)
        date_str = f"{year:04d}"

    if lang == "pl":
        return f"{date_str}   ·   1 rok = {sec_label} s"
    if lang == "en":
        return f"{date_str}   ·   1 yr = {sec_label} s"
    return f"{date_str}   ·   1 rok / yr = {sec_label} s"


def _saturn_ring_points(
    px: float,
    py: float,
    rx: float,
    ry: float,
    back_half: bool,
) -> list[float]:
    start_a = math.pi if back_half else 0.0
    step = math.pi / (RING_HALF_STEPS - 1)
    pts: list[float] = []
    cos = math.cos
    sin = math.sin
    for i in range(RING_HALF_STEPS):
        ang = start_a + i * step
        lx = rx * cos(ang)
        ly = ry * sin(ang)
        pts.append(px + lx * SATURN_RING_COS - ly * SATURN_RING_SIN)
        pts.append(py + lx * SATURN_RING_SIN + ly * SATURN_RING_COS)
    return pts


class _StarDot:
    __slots__ = ("nx", "ny", "radius", "rgb", "base_a", "twinkle", "speed", "phase", "item_id", "last_col")

    def __init__(self) -> None:
        self.nx = random.random() # nosec B311
        self.ny = random.random() # nosec B311
        self.radius = random.uniform(0.65, 1.35)
        tint_roll = random.random() # nosec B311
        if tint_roll < 0.65:
            self.rgb = (228, 236, 245)
        elif tint_roll < 0.85:
            self.rgb = (188, 214, 242)
        else:
            self.rgb = (242, 224, 198)
        self.base_a = random.uniform(0.14, 0.42)
        self.twinkle = random.random() < 0.24
        self.speed = random.uniform(0.45, 1.15)
        self.phase = random.uniform(0.0, math.tau)
        self.item_id = 0
        self.last_col = BG_COLOR


class _Asteroid:
    __slots__ = ("r_frac", "angle0", "period_days", "size", "item_id")

    def __init__(self) -> None:
        self.r_frac = random.uniform(0.450, 0.512)
        self.angle0 = random.uniform(0.0, math.tau)
        # Pas główny (~2.2–3.3 AU -> okres ~1200–2200 dni)
        t_belt = (self.r_frac - 0.450) / 0.062
        self.period_days = 1200.0 + t_belt * 1000.0 + random.uniform(-120.0, 120.0)
        self.size = random.uniform(0.75, 1.25)
        self.item_id = 0


class _Planet:
    __slots__ = (
        "label",
        "period_days",
        "angle0",
        "r_frac",
        "base_size",
        "rgb",
        "trail_deg",
        "has_rings",
        "is_earth",
        "orbit_id",
        "trail_ids",
        "halo_id",
        "ring_back_id",
        "body_id",
        "ring_front_id",
        "label_id",
        "label_hw",
        "label_hh",
        "last_trail_deg",
        "screen_r",
        "disc_r",
        "ring_rx",
        "ring_ry",
        "halo_r",
    )

    def __init__(
        self,
        spec: tuple[str, str, float, float, float, float, tuple[int, int, int], float, bool],
        days_since_j2000: float,
        lang: str,
    ) -> None:
        name_pl, name_en, period_days, l0_deg, r_frac, base_size, rgb, trail_deg, has_rings = spec
        self.label = _format_label(name_pl, name_en, lang)
        self.period_days = period_days
        if USE_REAL_DATE_EPOCH:
            self.angle0 = math.radians((l0_deg + 360.0 * (days_since_j2000 / period_days)) % 360.0)
        else:
            self.angle0 = random.uniform(0.0, math.tau)
        self.r_frac = r_frac
        self.base_size = base_size
        self.rgb = rgb
        self.trail_deg = trail_deg
        self.has_rings = has_rings
        self.is_earth = name_en == "Earth"

        self.orbit_id = 0
        self.trail_ids: list[int] = []
        self.halo_id = 0
        self.ring_back_id = 0
        self.body_id = 0
        self.ring_front_id = 0
        self.label_id = 0
        self.label_hw = 16.0
        self.label_hh = 7.0
        self.last_trail_deg: float | None = None
        self.screen_r = 100.0
        self.disc_r = base_size
        self.ring_rx = 0.0
        self.ring_ry = 0.0
        self.halo_r = 0.0


COL_LABEL = _color_with_alpha(LABEL_RGB, LABEL_ALPHA)
COL_READOUT = _color_with_alpha(READOUT_RGB, READOUT_ALPHA)
COL_BRAND = _color_with_alpha(BRAND_BASE_RGB, BRAND_ALPHA)


def run_solar_orrery() -> None:
    lang = _resolve_language()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    start_date = now_utc.date()
    days_since_j2000 = (now_utc - J2000_UTC).total_seconds() / 86400.0
    days_per_sec = EARTH_PERIOD_DAYS / max(4.0, EARTH_ORBIT_SEC)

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

    ui_family = _pick_ui_font()
    mono_family = _pick_mono_font(root)

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    stars: list[_StarDot] = []
    asteroids: list[_Asteroid] = []
    planets: list[_Planet] = [_Planet(spec, days_since_j2000, lang) for spec in PLANET_SPECS]
    sun_ids: list[int] = []
    sun_last_cols: list[str] = [BG_COLOR] * len(SUN_LAYERS)
    ecliptic_ids: list[int] = []

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "sim_days": 0.0,
        "anim_t": 0.0,
        "frame_idx": 0,
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "cx": 960.0,
        "cy": 500.0,
        "max_r": 420.0,
        "scale": 1.0,
        "moon_id": 0,
        "moon_orbit_r": 10.0,
        "moon_dot_r": 1.4,
        "moon_angle0": random.uniform(0.0, math.tau),
        "readout_id": None,
        "brand_id": None,
        "label_font": None,
        "readout_font": None,
        "brand_font": None,
        "last_readout": "",
    }

    def _compute_metrics(sw: float, sh: float) -> None:
        footer_reserve = max(68.0, sh * 0.105)
        top_margin = max(28.0, sh * 0.045)
        usable_h = max(220.0, sh - footer_reserve - top_margin)
        usable_w = max(260.0, sw * 0.90)
        max_r = min(usable_w * 0.5, usable_h * 0.5) * 0.96
        scale = max(0.68, min(1.45, max_r / 440.0))

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = top_margin + usable_h * 0.5
        state["max_r"] = max_r
        state["scale"] = scale
        state["moon_orbit_r"] = max(8.5, max_r * 0.025)
        state["moon_dot_r"] = max(1.1, 1.55 * scale)

        for planet in planets:
            planet.screen_r = max_r * planet.r_frac
            planet.disc_r = max(2.2, planet.base_size * scale)
            planet.halo_r = planet.disc_r * 2.15
            if planet.has_rings:
                planet.ring_rx = planet.disc_r * 2.15
                planet.ring_ry = planet.disc_r * 0.78

    def _place_static_elements() -> None:
        sw = float(state["sw"])
        sh = float(state["sh"])
        cx = float(state["cx"])
        cy = float(state["cy"])
        max_r = float(state["max_r"])
        scale = float(state["scale"])
        coords = canvas.coords

        # Gwiazdy tła
        for star in stars:
            sx = star.nx * sw
            sy = star.ny * sh
            r = star.radius * max(0.85, min(1.25, scale))
            coords(star.item_id, sx - r, sy - r, sx + r, sy + r)

        # Delikatny zewnętrzny pierścień ekliptyki i 4 znaczniki kardynalne
        if ecliptic_ids:
            outer_r = max_r * 1.022
            coords(ecliptic_ids[0], cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r)
            tick_len = max(5.0, 9.0 * scale)
            cardinal = ((1.0, 0.0), (0.0, -1.0), (-1.0, 0.0), (0.0, 1.0))
            for idx, (ux, uy) in enumerate(cardinal):
                x0 = cx + ux * (outer_r - tick_len * 0.5)
                y0 = cy + uy * (outer_r - tick_len * 0.5)
                x1 = cx + ux * (outer_r + tick_len * 0.5)
                y1 = cy + uy * (outer_r + tick_len * 0.5)
                coords(ecliptic_ids[1 + idx], x0, y0, x1, y1)

        # Orbity planetarne i pola ograniczające łuków smug
        for planet in planets:
            r = planet.screen_r
            coords(planet.orbit_id, cx - r, cy - r, cx + r, cy + r)
            for tid in planet.trail_ids:
                coords(tid, cx - r, cy - r, cx + r, cy + r)

        # Warstwy korony i tarczy Słońca
        for idx, (r_frac, _rgb, _base_a, _breathe) in enumerate(SUN_LAYERS):
            sr = max(4.0 if idx == len(SUN_LAYERS) - 1 else 6.0, max_r * r_frac)
            coords(sun_ids[idx], cx - sr, cy - sr, cx + sr, cy + sr)

        # Stopka (odczyt symulacji + podpis Kajotte Studio)
        margin_bottom = max(22.0, sh * 0.036)
        brand_id = state.get("brand_id")
        readout_id = state.get("readout_id")
        if brand_id is not None:
            coords(int(brand_id), sw * 0.5, sh - margin_bottom)
            readout_y = sh - margin_bottom - max(22.0, 26.0 * scale)
        else:
            readout_y = sh - margin_bottom

        if readout_id is not None:
            coords(int(readout_id), sw * 0.5, readout_y)

    def _update_asteroids(sim_days: float) -> None:
        if not asteroids:
            return
        cx = float(state["cx"])
        cy = float(state["cy"])
        max_r = float(state["max_r"])
        scale = max(0.75, min(1.2, float(state["scale"])))
        cos = math.cos
        sin = math.sin
        tau = math.tau
        coords = canvas.coords
        for ast in asteroids:
            ang = ast.angle0 + tau * (sim_days / ast.period_days)
            ar = max_r * ast.r_frac
            ax = cx + ar * cos(ang)
            ay = cy - ar * sin(ang)
            sz = ast.size * scale
            coords(ast.item_id, ax - sz, ay - sz, ax + sz, ay + sz)

    def _draw_frame(sim_days: float, anim_t: float, update_belt: bool) -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        scale = float(state["scale"])
        cos = math.cos
        sin = math.sin
        sqrt = math.sqrt
        tau = math.tau
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        # Subtelne migotanie pojedynczych gwiazd w tle
        for star in stars:
            if not star.twinkle:
                continue
            tw = 0.60 + 0.40 * (0.5 + 0.5 * sin(anim_t * star.speed + star.phase))
            col = _color_with_alpha(star.rgb, star.base_a * tw)
            if col != star.last_col:
                star.last_col = col
                itemconfigure(star.item_id, fill=col)

        # Delikatne oddychanie korony Słońca
        sun_pulse = 0.88 + 0.12 * sin(anim_t * 0.68)
        for idx, (_r_frac, rgb, base_a, breathe) in enumerate(SUN_LAYERS):
            alpha = base_a * (sun_pulse if breathe else 1.0)
            col = _color_with_alpha(rgb, alpha)
            if col != sun_last_cols[idx]:
                sun_last_cols[idx] = col
                itemconfigure(sun_ids[idx], fill=col)

        # Pas planetoid
        if update_belt:
            _update_asteroids(sim_days)

        # Planety, ich ślady, Księżyc, pierścień Saturna i podpisy
        earth_x = cx
        earth_y = cy
        for planet in planets:
            ang = planet.angle0 + tau * (sim_days / planet.period_days)
            deg = math.degrees(ang) % 360.0
            ux = cos(ang)
            uy = -sin(ang)
            px = cx + planet.screen_r * ux
            py = cy + planet.screen_r * uy

            if planet.is_earth:
                earth_x = px
                earth_y = py

            # Wygasający ślad łukowy za planetą (aktualizowany przy realnej zmianie kąta)
            if planet.trail_ids:
                last_deg = planet.last_trail_deg
                if last_deg is None or abs(((deg - last_deg + 180.0) % 360.0) - 180.0) >= 0.05:
                    planet.last_trail_deg = deg
                    seg_deg = planet.trail_deg / TRAIL_SEGMENTS
                    for s_idx, tid in enumerate(planet.trail_ids):
                        start_deg = deg - (s_idx + 1) * seg_deg
                        itemconfigure(tid, start=start_deg, extent=seg_deg + 0.2)

            # Subtelna poświata wokół planety
            hr = planet.halo_r
            coords(planet.halo_id, px - hr, py - hr, px + hr, py + hr)

            # Pierścień Saturna: tylna połowa (pod tarczą)
            if planet.has_rings:
                coords(
                    planet.ring_back_id,
                    *_saturn_ring_points(px, py, planet.ring_rx, planet.ring_ry, True),
                )

            # Tarcza planety
            dr = planet.disc_r
            coords(planet.body_id, px - dr, py - dr, px + dr, py + dr)

            # Pierścień Saturna: przednia połowa (nad tarczą)
            if planet.has_rings:
                coords(
                    planet.ring_front_id,
                    *_saturn_ring_points(px, py, planet.ring_rx, planet.ring_ry, False),
                )

            # Płynny podpis bez przeskakiwania punktu zaczepienia (stały anchor="center")
            if planet.label_id:
                extra = planet.ring_rx if planet.has_rings else planet.disc_r
                gap = max(7.0, extra + 6.5 * scale)
                if LABEL_MODE == "below":
                    lx = px
                    ly = py + gap + planet.label_hh
                else:
                    ux_s = sqrt(ux * ux + LABEL_SMOOTH_EPS)
                    uy_s = sqrt(uy * uy + LABEL_SMOOTH_EPS)
                    offset = gap + planet.label_hw * ux_s + planet.label_hh * uy_s
                    lx = px + ux * offset
                    ly = py + uy * offset
                coords(planet.label_id, lx, ly)

        # Księżyc wokół Ziemi
        moon_id = int(state["moon_id"])
        if moon_id:
            moon_ang = float(state["moon_angle0"]) + tau * (sim_days / MOON_PERIOD_DAYS)
            mr = float(state["moon_orbit_r"])
            md = float(state["moon_dot_r"])
            mx = earth_x + mr * cos(moon_ang)
            my = earth_y - mr * sin(moon_ang)
            coords(moon_id, mx - md, my - md, mx + md, my + md)

        # Dyskretny odczyt daty symulacji i skali czasu
        readout_id = state.get("readout_id")
        if readout_id is not None:
            txt = _format_sim_date(start_date, sim_days, lang)
            if txt != state["last_readout"]:
                state["last_readout"] = txt
                itemconfigure(int(readout_id), text=txt)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _compute_metrics(sw, sh)
        scale = float(state["scale"])

        create_oval = canvas.create_oval
        create_line = canvas.create_line
        create_arc = canvas.create_arc
        create_text = canvas.create_text

        # 1. Gwiazdy w tle
        stars.clear()
        if SHOW_STARS:
            star_count = max(75, min(145, int(round((sw * sh) / 17000))))
            for _ in range(star_count):
                star = _StarDot()
                col = _color_with_alpha(star.rgb, star.base_a)
                star.last_col = col
                star.item_id = create_oval(0, 0, 1, 1, fill=col, outline="")
                stars.append(star)

        # 2. Zewnętrzny pierścień ekliptyki i 4 subtelne znaczniki
        ecliptic_ids.clear()
        if SHOW_ECLIPTIC_RING:
            ecliptic_ids.append(
                create_oval(0, 0, 1, 1, fill="", outline=ECLIPTIC_RING_COLOR, width=1)
            )
            for _ in range(4):
                ecliptic_ids.append(
                    create_line(0, 0, 1, 1, fill=ECLIPTIC_TICK_COLOR, width=1)
                )

        # 3. Cienkie orbity planetarne
        for planet in planets:
            orb_col = EARTH_ORBIT_COLOR if planet.is_earth else ORBIT_COLOR
            planet.orbit_id = create_oval(0, 0, 1, 1, fill="", outline=orb_col, width=1)

        # 4. Pas planetoid (między Marsem a Jowiszem)
        asteroids.clear()
        if SHOW_ASTEROID_BELT:
            for _ in range(ASTEROID_COUNT):
                ast = _Asteroid()
                shade = random.randint(44, 78)
                col = _rgb_hex((shade, shade + 4, shade + 10))
                ast.item_id = create_oval(0, 0, 1, 1, fill=col, outline="")
                asteroids.append(ast)

        # 5. Wygasające łuki smug za planetami
        if SHOW_TRAILS:
            for planet in planets:
                orb_rgb = EARTH_ORBIT_RGB if planet.is_earth else ORBIT_RGB
                planet.trail_ids = []
                for s_idx in range(TRAIL_SEGMENTS):
                    fade = ((TRAIL_SEGMENTS - s_idx) / TRAIL_SEGMENTS) ** 1.65
                    t_col = _blend_rgb(planet.rgb, orb_rgb, 0.72 * fade)
                    t_width = 2 if s_idx == 0 and planet.base_size >= 4.5 else 1
                    planet.trail_ids.append(
                        create_arc(
                            0, 0, 1, 1,
                            start=0.0,
                            extent=4.0,
                            style=tk.ARC,
                            outline=t_col,
                            width=t_width,
                        )
                    )

        # 6. Ciepła korona i jądro Słońca
        sun_ids.clear()
        for idx, (_r_frac, rgb, base_a, _breathe) in enumerate(SUN_LAYERS):
            col = _color_with_alpha(rgb, base_a)
            sun_last_cols[idx] = col
            sun_ids.append(create_oval(0, 0, 1, 1, fill=col, outline=""))

        # 7. Planety, pierścienie Saturna, Księżyc i podpisy
        label_font = tkfont.Font(
            root=root,
            family=ui_family,
            size=max(9, int(round(11 * max(0.84, min(1.22, scale))))),
            weight="normal",
        )
        state["label_font"] = label_font
        label_hh = max(10, label_font.metrics("linespace")) * 0.5

        ring_back_col = _color_with_alpha((206, 188, 148), 0.42)
        ring_front_col = _color_with_alpha((226, 208, 166), 0.72)

        for planet in planets:
            halo_col = _color_with_alpha(planet.rgb, 0.16)
            planet.halo_id = create_oval(0, 0, 1, 1, fill=halo_col, outline="")

            if planet.has_rings:
                planet.ring_back_id = create_line(
                    0, 0, 1, 0,
                    fill=ring_back_col,
                    width=max(1, int(round(2 * scale))),
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )

            planet.body_id = create_oval(
                0, 0, 1, 1,
                fill=_rgb_hex(planet.rgb),
                outline="",
            )

            if planet.has_rings:
                planet.ring_front_id = create_line(
                    0, 0, 1, 0,
                    fill=ring_front_col,
                    width=max(1, int(round(2 * scale))),
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )

            if SHOW_LABELS:
                planet.label_hw = max(8.0, label_font.measure(planet.label) * 0.5)
                planet.label_hh = label_hh
                planet.label_id = create_text(
                    0, 0,
                    text=planet.label,
                    font=label_font,
                    fill=COL_LABEL,
                    anchor="center",
                )

        if SHOW_MOON:
            state["moon_id"] = create_oval(0, 0, 1, 1, fill="#9ea8b2", outline="")

        # 8. Stopka z odczytem i znakiem wodnym Kajotte Studio
        footer_scale = max(0.75, min(1.3, sh / 1080.0))
        if SHOW_READOUT:
            readout_font = tkfont.Font(
                root=root,
                family=mono_family,
                size=max(10, int(round(12.5 * footer_scale))),
                weight="normal",
            )
            state["readout_font"] = readout_font
            state["readout_id"] = create_text(
                0, 0, text="", font=readout_font, fill=COL_READOUT, anchor="s"
            )

        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(12, int(round(16 * footer_scale))),
                weight="bold",
            )
            state["brand_font"] = brand_font
            state["brand_id"] = create_text(
                0, 0, text=BRAND_TEXT, font=brand_font, fill=COL_BRAND, anchor="s"
            )

        _place_static_elements()
        _draw_frame(0.0, 0.0, True)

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
        if abs(w - float(state["sw"])) < 2.0 and abs(h - float(state["sh"])) < 2.0:
            return
        _compute_metrics(w, h)
        scale = float(state["scale"])
        ring_w = max(1, int(round(2 * scale)))
        for planet in planets:
            if planet.has_rings:
                canvas.itemconfigure(planet.ring_back_id, width=ring_w)
                canvas.itemconfigure(planet.ring_front_id, width=ring_w)
        _place_static_elements()
        _draw_frame(float(state["sim_days"]), float(state["anim_t"]), True)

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

        sim_days = float(state["sim_days"]) + dt * days_per_sec
        anim_t = float(state["anim_t"]) + dt
        frame_idx = int(state["frame_idx"]) + 1
        state["sim_days"] = sim_days
        state["anim_t"] = anim_t
        state["frame_idx"] = frame_idx

        _draw_frame(sim_days, anim_t, (frame_idx % 3) == 0)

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
    run_solar_orrery()