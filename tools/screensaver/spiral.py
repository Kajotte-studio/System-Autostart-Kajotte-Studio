#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Hypnotic Chromatic Spiral
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Hipnotyzująca, wielowarstwowa spirala logarytmiczna z płynnie zmienną paletą barw.
EN: A mesmerizing, multilayered logarithmic spiral with a smoothly shifting color palette.
"""

from __future__ import annotations

import colorsys
import math
import os
from pathlib import Path
import platform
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

# Parametry animacji i zachowania / Animation and exit behavior
FRAME_MS = 24                # ~42 FPS — aksamitny ruch przy minimalnym obciążeniu CPU
COLOR_UPDATE_EVERY = 2       # aktualizacja barw co 2. klatkę (~21 Hz, bez strat dla oka, 2x mniej itemconfigure)
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

BG_COLOR = "#000000"

# Geometria hipnotycznej spirali / Hypnotic spiral geometry
MAIN_ARMS = 12               # główne ramiona spirali logarytmicznej
BAND_COUNT = 5               # 5 stref płynnego gradientu barw i jasności na ramię
PTS_PER_BAND = 9             # 41 punktów na całe ramię (gładkie łuki, mały narzut CPU)
MAIN_TWIST = 1.92            # liczba pełnych zwojów głównej spirali
EXP_STRETCH = 3.10           # krzywizna głębi tunelu (wyższa = bardziej wciągający lej)
INNER_RADIUS_RATIO = 0.022   # promień świetlistego oka w centrum

ECHO_OFFSET_RAD = 0.085      # przesunięcie kątowe wtórnej nici (efekt jedwabistej wstęgi)
ECHO_TWIST_MUL = 0.96        # subtelne rozchodzenie się echa w kierunku krawędzi

COUNTER_ARMS = 6             # przeciwbieżna delikatna siatka spiralna (harmonia mandali)
COUNTER_PTS = 34
COUNTER_TWIST = -1.28        # odwrotny kierunek zwoju

DEPTH_RINGS = 8              # koncentryczne pierścienie głębi uciekające na zewnątrz
RING_PTS = 44

PEARLS_PER_ARM = 2           # świetliste perły sunące wzdłuż ramion (12 * 2 = 24)
CORE_RINGS = 5               # oddychające jądro hipnotyczne w centrum

# Dynamika ruchu / Motion dynamics (spokojna, płynna, wciągająca)
ROT_SPEED = 0.40             # prędkość rotacji głównej spirali (rad/s)
COUNTER_SPEED = -0.16        # wolniejszy przeciwbieżny obrót siatki (rad/s)
TUNNEL_FLOW_SPEED = 0.15     # tempo wyłaniania się pierścieni i pereł ze środka (cykle/s)
BREATHE_FREQ = 0.40          # rytm spokojnego „oddechu” spirali (rad/s)
WAVE_AMP = 0.15              # amplituda fali skrętu biegnącej wzdłuż ramion (rad)
WAVE_FREQ = 1.12             # prędkość fali skrętu (rad/s)
OVAL_SWAY = 0.042            # bardzo subtelne kołysanie perspektywy elipsy
FADE_IN_SEC = 1.8            # łagodne wyłanianie się obrazu po starcie

# Kuratorowane akordy barwne (pętla zorzy: czyste klejnotowe barwy bez szarych przejść)
# (hue_bazowy, nasycenie_środka, jasność_środka, rozpiętość_barwy_między_ramionami, przesunięcie_kontraspirali)
COLOR_CHORDS: tuple[tuple[float, float, float, float, float], ...] = (
    (0.455, 0.78, 0.90, 0.055, +0.10),   # Emerald Aqua (Kajotte Studio)
    (0.530, 0.75, 0.92, 0.058, +0.11),   # Glacier Cyan
    (0.605, 0.76, 0.93, 0.060, +0.12),   # Ocean Sapphire
    (0.735, 0.68, 0.91, 0.068, +0.14),   # Velvet Amethyst
    (0.895, 0.64, 0.90, 0.065, -0.13),   # Aurora Orchid Rose
    (0.765, 0.66, 0.91, 0.065, -0.12),   # Twilight Violet
    (0.625, 0.74, 0.92, 0.058, -0.10),   # Deep Cobalt
    (0.515, 0.76, 0.91, 0.055, -0.07),   # Lagoon Teal
)
COLOR_CYCLE_SEC = 56.0       # pełne przejście przez całą pętlę akordów (s)
HUE_WAVE_SPEED = 0.28        # powolna opalizacja obiegająca ramiona (rad/s)

# Podpis Kajotte Studio / SAKS Beta (rytmicznie pojawiający się i znikający)
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_SUBTEXT = "SAKS Beta"
BRAND_POSITION = "bottom"    # "bottom" | "center"
BRAND_ALPHA = 0.78
BRAND_SUB_ALPHA = 0.60
BRAND_LINE_ALPHA = 0.36
BRAND_INIT_DELAY_SEC = 1.6
BRAND_FADE_IN_SEC = 3.0
BRAND_HOLD_SEC = 4.6
BRAND_FADE_OUT_SEC = 3.4
BRAND_HIDDEN_SEC = 4.8

_EXP_NORM = math.expm1(EXP_STRETCH)
_INV_EXP_NORM = 1.0 / _EXP_NORM
_BAND_STEP = PTS_PER_BAND - 1
_TOTAL_STEPS = BAND_COUNT * _BAND_STEP
_TOTAL_ARM_PTS = _TOTAL_STEPS + 1

_BRAND_FADE_IN = max(0.0, BRAND_FADE_IN_SEC)
_BRAND_HOLD = max(0.0, BRAND_HOLD_SEC)
_BRAND_FADE_OUT = max(0.0, BRAND_FADE_OUT_SEC)
_BRAND_HIDDEN = max(0.0, BRAND_HIDDEN_SEC)
BRAND_CYCLE_SEC = _BRAND_FADE_IN + _BRAND_HOLD + _BRAND_FADE_OUT + _BRAND_HIDDEN


def _hsv_hex(hue: float, sat: float, val: float) -> str:
    """Konwertuje HSV -> #rrggbb z bezpiecznym ograniczeniem zakresu."""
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


def _lerp_hue(h0: float, h1: float, t: float) -> float:
    """Najkrótsza interpolacja kąta barwy na kole barw [0, 1)."""
    diff = (h1 - h0 + 0.5) % 1.0 - 0.5
    return (h0 + diff * t) % 1.0


def _sample_chord(anim_t: float) -> tuple[float, float, float, float, float]:
    """Płynnie interpoluje aktualny akord barwny w zamkniętej pętli."""
    n = len(COLOR_CHORDS)
    pos = ((anim_t / max(1.0, COLOR_CYCLE_SEC)) % 1.0) * n
    idx = int(pos) % n
    nxt = (idx + 1) % n
    s = 0.5 - 0.5 * math.cos((pos - int(pos)) * math.pi)
    c0 = COLOR_CHORDS[idx]
    c1 = COLOR_CHORDS[nxt]
    return (
        _lerp_hue(c0[0], c1[0], s),
        c0[1] + (c1[1] - c0[1]) * s,
        c0[2] + (c1[2] - c0[2]) * s,
        c0[3] + (c1[3] - c0[3]) * s,
        c0[4] + (c1[4] - c0[4]) * s,
    )


def _brand_intensity(t: float) -> float:
    """Płynna obwiednia jasności podpisu: wejście -> pauza -> zejście -> cisza."""
    if t < 0.0:
        return 0.0
    if BRAND_CYCLE_SEC <= 0.0:
        return 1.0
    if t < _BRAND_FADE_IN:
        return 0.5 - 0.5 * math.cos((t / _BRAND_FADE_IN) * math.pi)
    t -= _BRAND_FADE_IN
    if t < _BRAND_HOLD:
        return 1.0
    t -= _BRAND_HOLD
    if t < _BRAND_FADE_OUT:
        return 0.5 + 0.5 * math.cos((t / _BRAND_FADE_OUT) * math.pi)
    return 0.0


def _pick_ui_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _radial_exp(u: float) -> float:
    """Nieliniowe mapowanie [0, 1] -> [0, 1] dające efekt głębi tunelu."""
    return math.expm1(EXP_STRETCH * u) * _INV_EXP_NORM


def run_hypnotic_spiral() -> None:
    ui_family = _pick_ui_font()

    root = tk.Tk()
    root.title("Kajotte Studio - SAKS Beta")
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

    # Prekalkulacja geometrii parametrycznej
    arm_u: tuple[float, ...] = tuple(i / _TOTAL_STEPS for i in range(_TOTAL_ARM_PTS))
    arm_r_norm: tuple[float, ...] = tuple(_radial_exp(u) for u in arm_u)
    arm_twist_base: tuple[float, ...] = tuple(MAIN_TWIST * math.tau * (u ** 0.90) for u in arm_u)
    arm_echo_twist: tuple[float, ...] = tuple(tw * ECHO_TWIST_MUL - ECHO_OFFSET_RAD for tw in arm_twist_base)
    arm_wave_phase: tuple[float, ...] = tuple(math.tau * 2.2 * u for u in arm_u)
    arm_base_angles: tuple[float, ...] = tuple((k / MAIN_ARMS) * math.tau for k in range(MAIN_ARMS))

    counter_u: tuple[float, ...] = tuple(i / (COUNTER_PTS - 1) for i in range(COUNTER_PTS))
    counter_r_norm: tuple[float, ...] = tuple(_radial_exp(u) * 0.72 for u in counter_u)
    counter_twist_base: tuple[float, ...] = tuple(COUNTER_TWIST * math.tau * (u ** 0.88) for u in counter_u)
    counter_base_angles: tuple[float, ...] = tuple((k / COUNTER_ARMS) * math.tau for k in range(COUNTER_ARMS))

    ring_cos: tuple[float, ...] = tuple(math.cos((i / (RING_PTS - 1)) * math.tau) for i in range(RING_PTS))
    ring_sin: tuple[float, ...] = tuple(math.sin((i / (RING_PTS - 1)) * math.tau) for i in range(RING_PTS))

    # Profil 5 stref gradientu dla każdego ramienia (hue_shift, sat_mul, val_mul)
    band_profiles: tuple[tuple[float, float, float], ...] = (
        (-0.032, 0.42, 0.99),   # świetliste serce oka spirali
        (-0.006, 0.86, 0.98),   # czysta klejnotowa wstęga
        (+0.022, 1.00, 0.84),   # nasycone ciało ramienia
        (+0.050, 1.04, 0.56),   # głębszy łuk zmierzchu
        (+0.078, 1.06, 0.24),   # aksamitny zanik w czerni
    )

    pearl_arm_idx: list[int] = []
    pearl_phase0: list[float] = []
    for k in range(MAIN_ARMS):
        for p_i in range(PEARLS_PER_ARM):
            pearl_arm_idx.append(k)
            pearl_phase0.append((p_i / PEARLS_PER_ARM + (k / MAIN_ARMS) * 0.37) % 1.0)
    pearl_count = len(pearl_arm_idx)

    # Pule obiektów Canvas i cache barw (dirty-checking)
    ring_ids: list[int] = []
    ring_last_col: list[str] = [""] * DEPTH_RINGS
    counter_ids: list[int] = []
    counter_last_col: list[str] = [""] * COUNTER_ARMS
    echo_ids: list[int] = []
    echo_last_col: list[str] = [""] * MAIN_ARMS
    arm_band_ids: list[list[int]] = []
    arm_last_col: list[list[str]] = []
    pearl_ids: list[int] = []
    pearl_last_fill: list[str] = [""] * pearl_count
    pearl_last_out: list[str] = [""] * pearl_count
    core_ids: list[int] = []
    core_last_col: list[str] = [""] * CORE_RINGS

    init_brand_t = -max(0.0, BRAND_INIT_DELAY_SEC) if BRAND_CYCLE_SEC > 0.0 else 0.0

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "frame_idx": 0,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "cx": 960.0,
        "cy": 540.0,
        "r_min": 18.0,
        "r_max": 1150.0,
        "geom_scale": 1.0,
        "anim_t": 0.0,
        "brand_t": init_brand_t,
        "brand_visible": False,
        "brand_last_key": None,
        "brand_title_id": None,
        "brand_title_shadow_id": None,
        "brand_sub_id": None,
        "brand_sub_shadow_id": None,
        "brand_line_id": None,
    }

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        ring_ids.clear()
        counter_ids.clear()
        echo_ids.clear()
        arm_band_ids.clear()
        arm_last_col.clear()
        pearl_ids.clear()
        core_ids.clear()

        for i in range(DEPTH_RINGS):
            ring_last_col[i] = ""
        for i in range(COUNTER_ARMS):
            counter_last_col[i] = ""
        for i in range(MAIN_ARMS):
            echo_last_col[i] = ""
        for i in range(pearl_count):
            pearl_last_fill[i] = ""
            pearl_last_out[i] = ""
        for i in range(CORE_RINGS):
            core_last_col[i] = ""

        geom_scale = max(0.65, min(2.0, sh / 1080.0))
        brand_scale = max(0.80, min(1.36, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        mid_w = 2 if sh <= 1440.0 else 3
        hero_w = 2 if sh <= 1080.0 else (3 if sh <= 1600.0 else 4)

        cx = sw * 0.5
        cy = sh * 0.5
        half_diag = math.hypot(sw * 0.5, sh * 0.5)
        r_min = max(10.0, min(sw, sh) * INNER_RADIUS_RATIO)
        r_max = half_diag * 1.06

        state.update(
            sw=sw,
            sh=sh,
            cx=cx,
            cy=cy,
            r_min=r_min,
            r_max=r_max,
            geom_scale=geom_scale,
            frame_idx=0,
            brand_visible=False,
            brand_last_key=None,
        )

        create_line = canvas.create_line
        create_oval = canvas.create_oval

        # 1. Pierścienie głębi uciekające z centrum
        for _ in range(DEPTH_RINGS):
            ring_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        # 2. Przeciwbieżna delikatna siatka spiralna
        for _ in range(COUNTER_ARMS):
            counter_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        # 3. Jedwabiste nici echa towarzyszące głównym ramionom
        for _ in range(MAIN_ARMS):
            echo_ids.append(
                create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        # 4. Główne ramiona spirali (12 x 5 płynnie połączonych stref barw)
        band_widths = (hero_w, mid_w, mid_w, thin_w, thin_w)
        for _ in range(MAIN_ARMS):
            ids_for_arm: list[int] = []
            for b_idx in range(BAND_COUNT):
                ids_for_arm.append(
                    create_line(
                        0, 0, 1, 0,
                        fill=BG_COLOR,
                        width=band_widths[b_idx],
                        capstyle=tk.ROUND,
                        joinstyle=tk.ROUND,
                    )
                )
            arm_band_ids.append(ids_for_arm)
            arm_last_col.append([""] * BAND_COUNT)

        # 5. Świetliste perły płynące wzdłuż ramion
        for _ in range(pearl_count):
            pearl_ids.append(
                create_oval(
                    0, 0, 1, 1,
                    fill=BG_COLOR,
                    outline=BG_COLOR,
                    width=thin_w,
                )
            )

        # 6. Oddychające jądro hipnotyczne w oku spirali
        for c_idx in range(CORE_RINGS):
            if c_idx == CORE_RINGS - 1:
                core_ids.append(create_oval(0, 0, 1, 1, fill=BG_COLOR, outline=""))
            else:
                core_ids.append(create_oval(0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w))

        # 7. Podpis Kajotte Studio / SAKS Beta (najwyższa warstwa z delikatnym cieniem)
        if SHOW_BRAND:
            title_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(13, int(round(18 * brand_scale))),
                weight="normal",
            )
            sub_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(9, int(round(11 * brand_scale))),
                weight="normal",
            )
            title_w = max(84.0, float(title_font.measure(BRAND_TEXT)))
            title_h = max(16.0, float(title_font.metrics("linespace")))
            sub_h = max(12.0, float(sub_font.metrics("linespace")))

            bx = sw * 0.5
            if BRAND_POSITION.strip().lower() == "center":
                by_title = sh * 0.5 - sub_h * 0.55
            else:
                by_title = sh - max(60.0, sh * 0.092)

            line_y = by_title + title_h * 0.5 + max(4.0, 5.0 * brand_scale)
            by_sub = line_y + max(7.0, 8.0 * brand_scale) + sub_h * 0.45
            line_half_w = max(46.0, title_w * 0.48)
            sh_off = max(1.0, round(brand_scale))

            state["brand_title_shadow_id"] = canvas.create_text(
                bx + sh_off, by_title + sh_off,
                text=BRAND_TEXT,
                font=title_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            state["brand_title_id"] = canvas.create_text(
                bx, by_title,
                text=BRAND_TEXT,
                font=title_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            if SHOW_BRAND_LINE:
                state["brand_line_id"] = create_line(
                    bx - line_half_w, line_y,
                    bx + line_half_w, line_y,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    state="hidden",
                )
            else:
                state["brand_line_id"] = None

            state["brand_sub_shadow_id"] = canvas.create_text(
                bx + sh_off, by_sub + sh_off,
                text=BRAND_SUBTEXT,
                font=sub_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            state["brand_sub_id"] = canvas.create_text(
                bx, by_sub,
                text=BRAND_SUBTEXT,
                font=sub_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
        else:
            state["brand_title_id"] = None
            state["brand_title_shadow_id"] = None
            state["brand_sub_id"] = None
            state["brand_sub_shadow_id"] = None
            state["brand_line_id"] = None

    def _render_brand(brand_t: float, chord_hue: float, fade_env: float) -> None:
        title_id = state.get("brand_title_id")
        if title_id is None:
            return
        alpha = _brand_intensity(brand_t) * fade_env
        level = max(0, min(64, int(round(alpha * 64))))
        hue_q = int(round((chord_hue % 1.0) * 90))
        key = (level, hue_q)
        if key == state["brand_last_key"]:
            return
        state["brand_last_key"] = key

        title_sh_id = state.get("brand_title_shadow_id")
        sub_id = state.get("brand_sub_id")
        sub_sh_id = state.get("brand_sub_shadow_id")
        line_id = state.get("brand_line_id")
        itemconfigure = canvas.itemconfigure

        if level == 0:
            if state["brand_visible"]:
                state["brand_visible"] = False
                for oid in (title_id, title_sh_id, sub_id, sub_sh_id, line_id):
                    if oid is not None:
                        itemconfigure(int(oid), state="hidden")
            return

        a_norm = level / 64.0
        col_title = _hsv_hex(chord_hue, 0.22, BRAND_ALPHA * a_norm)
        col_sub = _hsv_hex(chord_hue + 0.04, 0.34, BRAND_SUB_ALPHA * a_norm)
        col_line = _hsv_hex(chord_hue + 0.02, 0.44, BRAND_LINE_ALPHA * a_norm)

        if not state["brand_visible"]:
            state["brand_visible"] = True
            if title_sh_id is not None:
                itemconfigure(int(title_sh_id), state="normal")
            itemconfigure(int(title_id), fill=col_title, state="normal")
            if line_id is not None:
                itemconfigure(int(line_id), fill=col_line, state="normal")
            if sub_sh_id is not None:
                itemconfigure(int(sub_sh_id), state="normal")
            if sub_id is not None:
                itemconfigure(int(sub_id), fill=col_sub, state="normal")
        else:
            itemconfigure(int(title_id), fill=col_title)
            if line_id is not None:
                itemconfigure(int(line_id), fill=col_line)
            if sub_id is not None:
                itemconfigure(int(sub_id), fill=col_sub)

    def _render_scene(anim_t: float, update_colors: bool) -> float:
        fade_in = min(1.0, anim_t / max(0.1, FADE_IN_SEC))
        fade_env = 0.5 - 0.5 * math.cos(fade_in * math.pi)
        chord_hue, chord_sat, chord_val, hue_spread, counter_shift = _sample_chord(anim_t)

        cx = float(state["cx"])
        cy = float(state["cy"])
        r_min = float(state["r_min"])
        r_max = float(state["r_max"])
        r_span = r_max - r_min
        gs = float(state["geom_scale"])

        breathe = 1.0 + 0.040 * math.sin(anim_t * BREATHE_FREQ)
        sway = OVAL_SWAY * math.sin(anim_t * 0.27)
        aspect_x = 1.0 + sway
        aspect_y = 1.0 - sway

        rot = anim_t * ROT_SPEED
        c_rot = anim_t * COUNTER_SPEED
        flow = (anim_t * TUNNEL_FLOW_SPEED) % 1.0
        wave_t = anim_t * WAVE_FREQ
        hue_t = anim_t * HUE_WAVE_SPEED

        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        sin = math.sin
        cos = math.cos

        # 1. Pierścienie głębi uciekające z jądra
        for ri in range(DEPTH_RINGS):
            ph = (ri / DEPTH_RINGS + flow) % 1.0
            rad = (r_min + r_span * _radial_exp(ph)) * breathe
            rx = rad * aspect_x
            ry = rad * aspect_y
            flat: list[float] = []
            for j in range(RING_PTS):
                flat.append(cx + ring_cos[j] * rx)
                flat.append(cy + ring_sin[j] * ry)
            coords(ring_ids[ri], *flat)

            if update_colors:
                ring_env = sin(ph * math.pi) ** 1.15
                col = _hsv_hex(
                    chord_hue + counter_shift * (0.5 + 0.5 * ph),
                    chord_sat * 0.78,
                    0.26 * ring_env * fade_env,
                )
                if col != ring_last_col[ri]:
                    ring_last_col[ri] = col
                    itemconfigure(ring_ids[ri], fill=col)

        # 2. Przeciwbieżna siatka spiralna
        for k in range(COUNTER_ARMS):
            base_a = counter_base_angles[k] + c_rot
            flat = []
            for i in range(COUNTER_PTS):
                u = counter_u[i]
                rad = (r_min + r_span * counter_r_norm[i]) * breathe
                ang = base_a + counter_twist_base[i] - 0.11 * sin(u * 6.0 - wave_t * 0.8)
                flat.append(cx + cos(ang) * rad * aspect_x)
                flat.append(cy + sin(ang) * rad * aspect_y)
            coords(counter_ids[k], *flat)

            if update_colors:
                arm_wave = 0.5 + 0.5 * sin(counter_base_angles[k] - hue_t * 1.2)
                col = _hsv_hex(
                    chord_hue + counter_shift + 0.03 * arm_wave,
                    chord_sat * 0.72,
                    (0.24 + 0.12 * arm_wave) * fade_env,
                )
                if col != counter_last_col[k]:
                    counter_last_col[k] = col
                    itemconfigure(counter_ids[k], fill=col)

        # 3. Główne ramiona spirali (12 x 5 stref) + towarzyszące nici echa
        arm_x: list[list[float]] = []
        arm_y: list[list[float]] = []
        arm_hues: list[float] = []

        for k in range(MAIN_ARMS):
            base_a = arm_base_angles[k] + rot
            xs: list[float] = []
            ys: list[float] = []
            echo_flat: list[float] = []
            for i in range(_TOTAL_ARM_PTS):
                rad = (r_min + r_span * arm_r_norm[i]) * breathe
                rx = rad * aspect_x
                ry = rad * aspect_y
                w_off = WAVE_AMP * sin(arm_wave_phase[i] - wave_t)
                ang = base_a + arm_twist_base[i] + w_off
                xs.append(cx + cos(ang) * rx)
                ys.append(cy + sin(ang) * ry)
                if i % 2 == 0:
                    e_ang = base_a + arm_echo_twist[i] + w_off * 0.82
                    echo_flat.append(cx + cos(e_ang) * rx)
                    echo_flat.append(cy + sin(e_ang) * ry)

            arm_x.append(xs)
            arm_y.append(ys)
            coords(echo_ids[k], *echo_flat)

            # Ciągłe opalizujące przesunięcie barwy wokół tarczy (brak szwu)
            h_arm = (chord_hue + hue_spread * sin(arm_base_angles[k] + hue_t)) % 1.0
            arm_hues.append(h_arm)

            ids_for_arm = arm_band_ids[k]
            for b_idx in range(BAND_COUNT):
                start = b_idx * _BAND_STEP
                end = start + PTS_PER_BAND
                flat = []
                for idx in range(start, end):
                    flat.append(xs[idx])
                    flat.append(ys[idx])
                coords(ids_for_arm[b_idx], *flat)

            if update_colors:
                e_col = _hsv_hex(
                    h_arm + counter_shift * 0.65,
                    chord_sat * 0.86,
                    0.34 * fade_env,
                )
                if e_col != echo_last_col[k]:
                    echo_last_col[k] = e_col
                    itemconfigure(echo_ids[k], fill=e_col)

                arm_pulse = 0.88 + 0.12 * sin(arm_base_angles[k] * 2.0 - wave_t * 0.7)
                last_cols = arm_last_col[k]
                for b_idx in range(BAND_COUNT):
                    h_off, s_mul, v_mul = band_profiles[b_idx]
                    col = _hsv_hex(
                        h_arm + h_off,
                        min(1.0, chord_sat * s_mul),
                        min(1.0, chord_val * v_mul * arm_pulse * fade_env),
                    )
                    if col != last_cols[b_idx]:
                        last_cols[b_idx] = col
                        itemconfigure(ids_for_arm[b_idx], fill=col)

        # 4. Świetliste perły płynące wzdłuż głównych ramion
        for pi in range(pearl_count):
            k = pearl_arm_idx[pi]
            ph = (pearl_phase0[pi] + flow) % 1.0
            f_idx = ph * _TOTAL_STEPS
            i0 = min(_TOTAL_STEPS - 1, int(f_idx))
            frac = f_idx - i0
            px = arm_x[k][i0] + (arm_x[k][i0 + 1] - arm_x[k][i0]) * frac
            py = arm_y[k][i0] + (arm_y[k][i0 + 1] - arm_y[k][i0]) * frac

            env = sin(ph * math.pi)
            pr = max(1.4, (1.4 + 3.2 * (ph ** 0.75) * (0.55 + 0.45 * env)) * gs)
            coords(pearl_ids[pi], px - pr, py - pr, px + pr, py + pr)

            if update_colors:
                p_hue = arm_hues[k] - 0.02 + 0.06 * ph
                f_col = _hsv_hex(p_hue, 0.22, min(1.0, (0.32 + 0.66 * env) * fade_env))
                o_col = _hsv_hex(p_hue, chord_sat * 0.88, min(1.0, (0.26 + 0.68 * env) * fade_env))
                if f_col != pearl_last_fill[pi] or o_col != pearl_last_out[pi]:
                    pearl_last_fill[pi] = f_col
                    pearl_last_out[pi] = o_col
                    itemconfigure(pearl_ids[pi], fill=f_col, outline=o_col)

        # 5. Oddychające jądro hipnotyczne
        core_pulse = 1.0 + 0.14 * sin(anim_t * 1.4)
        for ci in range(CORE_RINGS):
            frac = (CORE_RINGS - ci) / CORE_RINGS
            cr = max(2.2, r_min * (0.26 + 1.18 * frac) * core_pulse)
            coords(core_ids[ci], cx - cr, cy - cr, cx + cr, cy + cr)

            if update_colors:
                if ci == CORE_RINGS - 1:
                    col = _hsv_hex(chord_hue - 0.02, 0.20, 0.90 * fade_env)
                    if col != core_last_col[ci]:
                        core_last_col[ci] = col
                        itemconfigure(core_ids[ci], fill=col)
                else:
                    v = (0.22 + 0.56 * (1.0 - frac)) * fade_env
                    col = _hsv_hex(chord_hue + 0.03 * frac, chord_sat * 0.68, v)
                    if col != core_last_col[ci]:
                        core_last_col[ci] = col
                        itemconfigure(core_ids[ci], outline=col)

        return chord_hue

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _build_scene(sw, sh)
        chord_hue = _render_scene(float(state["anim_t"]), update_colors=True)
        if SHOW_BRAND:
            _render_brand(float(state["brand_t"]), chord_hue, 0.0)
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
        chord_hue = _render_scene(float(state["anim_t"]), update_colors=True)
        if SHOW_BRAND:
            fade_in = min(1.0, float(state["anim_t"]) / max(0.1, FADE_IN_SEC))
            _render_brand(float(state["brand_t"]), chord_hue, 0.5 - 0.5 * math.cos(fade_in * math.pi))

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
        now = time.monotonic()
        dt = min(0.06, max(0.001, now - float(state["last_mono"])))
        state["last_mono"] = now

        anim_t = float(state["anim_t"]) + dt
        state["anim_t"] = anim_t
        f_idx = int(state["frame_idx"])
        state["frame_idx"] = f_idx + 1
        do_colors = (f_idx % COLOR_UPDATE_EVERY) == 0

        chord_hue = _render_scene(anim_t, update_colors=do_colors)

        if SHOW_BRAND:
            bt = float(state["brand_t"]) + dt
            if BRAND_CYCLE_SEC > 0.0 and bt >= BRAND_CYCLE_SEC:
                bt %= BRAND_CYCLE_SEC
            state["brand_t"] = bt
            if do_colors:
                fade_in = min(1.0, anim_t / max(0.1, FADE_IN_SEC))
                _render_brand(bt, chord_hue, 0.5 - 0.5 * math.cos(fade_in * math.pi))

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
    run_hypnotic_spiral()