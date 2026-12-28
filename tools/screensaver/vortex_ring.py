#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - 3D Vortex Ring (Lite)
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Pierścień wirowy 3D z głębią Z, podwójną spiralą rdzenia, modami Kelvina
    i przepływem recyrkulacyjnym.
EN: 3D vortex ring with Z-depth cueing, braided core helix, Kelvin wave modes,
    and dipole entrainment flow.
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
LUT_LEVELS = 24
DEPTH_BANDS = 5
BRAND_RGB = (92, 236, 204)

# Parametry fizyczne i wizualne pierścienia wirowego
SHELL_COUNTS = (42, 44, 42, 40)  # liczba cząsteczek w 4 powłokach (suma: 168)
FLOW_COUNT = 44                  # smugi przepływu recyrkulacyjnego przez środek wiru
RIB_COUNT = 18                   # subtelne przekroje poprzeczne torusa (szkielet 3D)
RIB_STEPS = 20
CORE_STEPS = 44                  # segmenty rdzenia i podwójnej spirali
CORE_BRAID_R = 0.056             # promień splecenia podwójnej nici rdzenia
BRAID_TWISTS = 3                 # liczba pełnych skrętów helisy wokół pierścienia
BRAID_SPIN = 0.95                # prędkość wirowania splotu rdzenia (rad/s)

MAJOR_R = 1.48                   # główny promień torusa (R)
BREATH_AMP = 0.032               # delikatne „oddychanie” średnicy wiru
BREATH_FREQ = 0.42
MINOR_MIN = 0.11                 # promień wewnętrznej powłoki rdzenia
MINOR_MAX = 0.54                 # promień zewnętrznej powłoki wiru
BIPOLAR_R = 1.34                 # skala pętli przepływu przez oko pierścienia

KELVIN_MODES = 5                 # główna fala Kelvina wokół pierścienia
KELVIN_AMP = 0.062
KELVIN_FREQ = 1.05
KELVIN_MODES2 = 3                # subtelna druga harmoniczna
KELVIN_AMP2 = 0.024
KELVIN_FREQ2 = -0.62

# Ujemna cyrkulacja => przepływ do góry przez środek i w dół po zewnątrz
GAMMA = -0.92
CORE_SOFTENING = 0.16
SWIRL_TOROIDAL = 0.19            # dryf wzdłuż obwodu pierścienia (rad/s)
TRAIL_DT = 0.14                  # długość łukowej smugi (w sekundach)
FLOW_TRAIL_DT = 0.16             # długość smugi strumienia recyrkulacyjnego

CAM_DIST = 6.5
ROT_SPEED_Y = 0.21
TILT_BASE_X = 0.54
TILT_SWING_X = 0.22
TILT_FREQ_X = 0.18
ROLL_AMP = 0.11
ROLL_FREQ = 0.13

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

_RIB_COS_V = tuple(math.cos((k / RIB_STEPS) * math.tau) for k in range(RIB_STEPS + 1))
_RIB_SIN_V = tuple(math.sin((k / RIB_STEPS) * math.tau) for k in range(RIB_STEPS + 1))


def _blend_hex(rgb: tuple[int, int, int], amount: float) -> str:
    t = max(0.0, min(1.0, amount))
    return f"#{int(rgb[0] * t):02x}{int(rgb[1] * t):02x}{int(rgb[2] * t):02x}"


def _make_lut3(
    c0: tuple[int, int, int],
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    mid: float = 0.65,
    levels: int = LUT_LEVELS,
    gamma: float = 1.2,
) -> tuple[str, ...]:
    """Trzypunktowa tablica kolorów (zachowuje wysokie nasycenie aqua w półtonach)."""
    out: list[str] = []
    for i in range(levels + 1):
        t = (i / levels) ** gamma
        if t <= mid:
            k = t / mid if mid > 0.0 else 1.0
            r = int(round(c0[0] + (c1[0] - c0[0]) * k))
            g = int(round(c0[1] + (c1[1] - c0[1]) * k))
            b = int(round(c0[2] + (c1[2] - c0[2]) * k))
        else:
            k = (t - mid) / (1.0 - mid) if mid < 1.0 else 1.0
            r = int(round(c1[0] + (c2[0] - c1[0]) * k))
            g = int(round(c1[1] + (c2[1] - c1[1]) * k))
            b = int(round(c1[2] + (c2[2] - c1[2]) * k))
        out.append(f"#{r:02x}{g:02x}{b:02x}")
    return tuple(out)


# Tablice głębi Z: od najciemniejszego tyłu po nasycony przód i jasny błysk
SHELL_HEAD_LUTS = (
    _make_lut3((4, 24, 20), (62, 244, 206), (222, 255, 248), mid=0.66, gamma=1.18),
    _make_lut3((3, 20, 17), (36, 206, 176), (118, 250, 224), mid=0.68, gamma=1.24),
    _make_lut3((2, 15, 13), (20, 148, 128), (52, 202, 178), mid=0.70, gamma=1.30),
    _make_lut3((1, 10, 9), (12, 92, 82), (28, 136, 122), mid=0.72, gamma=1.34),
)
SHELL_TAIL_LUTS = (
    _make_lut3((2, 11, 10), (24, 132, 114), (72, 212, 188), mid=0.68, gamma=1.32),
    _make_lut3((1, 9, 8), (15, 98, 86), (40, 156, 138), mid=0.70, gamma=1.36),
    _make_lut3((1, 7, 6), (9, 68, 60), (24, 108, 96), mid=0.72, gamma=1.40),
    _make_lut3((1, 5, 4), (6, 44, 40), (14, 72, 66), mid=0.74, gamma=1.45),
)
GLOW_DOT_LUT = _make_lut3((10, 48, 42), (104, 252, 222), (240, 255, 252), mid=0.60, gamma=1.12)
CORE_HALO_LUT = _make_lut3((1, 8, 7), (10, 56, 48), (22, 98, 86), mid=0.68, gamma=1.28)
CORE_A_LUT = _make_lut3((4, 26, 22), (56, 232, 196), (176, 255, 238), mid=0.65, gamma=1.16)
CORE_B_LUT = _make_lut3((3, 18, 16), (26, 168, 144), (92, 240, 212), mid=0.68, gamma=1.22)
RIB_LUT = _make_lut3((1, 7, 6), (10, 48, 42), (24, 98, 86), mid=0.68, gamma=1.26)
FLOW_LUT = _make_lut3((0, 0, 0), (18, 118, 104), (62, 216, 192), mid=0.62, gamma=1.28)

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


def _torus_point(
    u: float,
    v: float,
    r_minor: float,
    anim_t: float,
    breath_r: float,
) -> tuple[float, float, float]:
    """Pozycja 3D cząsteczki na pierścieniu wirowym z dwiema falami Kelvina."""
    p1 = KELVIN_MODES * u - KELVIN_FREQ * anim_t
    p2 = KELVIN_MODES2 * u - KELVIN_FREQ2 * anim_t
    wave = KELVIN_AMP * math.sin(p1) + KELVIN_AMP2 * math.sin(p2)
    wobble_y = KELVIN_AMP * 0.85 * math.cos(p1) + KELVIN_AMP2 * 0.70 * math.cos(p2)
    rad = breath_r + wave + r_minor * math.cos(v)
    return (
        rad * math.cos(u),
        r_minor * math.sin(v) + wobble_y,
        rad * math.sin(u),
    )


def _bipolar_point(
    u: float,
    xi: float,
    sinh_eta: float,
    cosh_eta: float,
    anim_t: float,
    breath_ratio: float,
) -> tuple[float, float, float]:
    """Punkt na linii prądu przechodzącej przez środek pierścienia wirowego."""
    denom = cosh_eta - math.cos(xi)
    wave = KELVIN_AMP * 0.55 * math.sin(KELVIN_MODES * u - KELVIN_FREQ * anim_t)
    scale_r = (BIPOLAR_R * breath_ratio + wave) / denom
    rho = scale_r * sinh_eta
    return (
        rho * math.cos(u),
        scale_r * math.sin(xi),
        rho * math.sin(u),
    )


def _depth_norm(z: float, inv_span: float, z_min: float) -> float:
    t = (z - z_min) * inv_span
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return t


def run_vortex_ring() -> None:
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

    # Prekalkulacja cząsteczek w 4 koncentrycznych powłokach wokół rdzenia
    rng = random.Random(2026) # nosec B311
    p_u: list[float] = []
    p_v: list[float] = []
    p_r: list[float] = []
    p_omega_v: list[float] = []
    p_shell: list[int] = []
    p_dot_slot: list[int] = []

    n_shells = len(SHELL_COUNTS)
    dot_count = 0
    for shell, count in enumerate(SHELL_COUNTS):
        frac = shell / max(1, n_shells - 1)
        base_r = MINOR_MIN + (MINOR_MAX - MINOR_MIN) * (frac ** 1.12)
        for _ in range(count):
            r_minor = max(0.08, base_r + rng.uniform(-0.028, 0.028))
            u = rng.uniform(0.0, math.tau)
            v = rng.uniform(0.0, math.tau)
            omega_v = GAMMA / (r_minor * r_minor + CORE_SOFTENING)
            p_u.append(u)
            p_v.append(v)
            p_r.append(r_minor)
            p_omega_v.append(omega_v)
            p_shell.append(shell)
            if shell == 0:
                p_dot_slot.append(dot_count)
                dot_count += 1
            else:
                p_dot_slot.append(-1)

    total_particles = len(p_u)

    # Cząsteczki przepływu recyrkulacyjnego (pętle bipolarne przez oko wiru)
    f_u: list[float] = []
    f_xi: list[float] = []
    f_sinh: list[float] = []
    f_cosh: list[float] = []
    f_speed: list[float] = []
    for i in range(FLOW_COUNT):
        eta = rng.uniform(1.08, 1.48)
        f_u.append((i / FLOW_COUNT) * math.tau + rng.uniform(-0.08, 0.08))
        f_xi.append(rng.uniform(0.0, math.tau))
        f_sinh.append(math.sinh(eta))
        f_cosh.append(math.cosh(eta))
        f_speed.append(-rng.uniform(0.55, 0.85))

    # Uchwyty obiektów Canvas i pamięć podręczna stanów (brak zbędnych itemconfigure)
    anchors: list[int] = []
    rib_ids: list[int] = []
    rib_fill_c: list[int] = []
    rib_band_c: list[int] = []

    halo_ids: list[int] = []
    halo_fill_c: list[int] = []
    halo_band_c: list[int] = []
    core_a_ids: list[int] = []
    core_a_fill_c: list[int] = []
    core_a_band_c: list[int] = []
    core_b_ids: list[int] = []
    core_b_fill_c: list[int] = []
    core_b_band_c: list[int] = []

    tail_ids: list[int] = []
    tail_fill_c: list[int] = []
    tail_band_c: list[int] = []
    head_ids: list[int] = []
    head_fill_c: list[int] = []
    head_band_c: list[int] = []
    head_w_c: list[int] = []

    dot_ids: list[int] = []
    dot_fill_c: list[int] = []
    dot_band_c: list[int] = []

    flow_ids: list[int] = []
    flow_fill_c: list[int] = []
    flow_band_c: list[int] = []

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
        "cy": 480.0,
        "scale": 214.0,
        "anim_t": 0.0,
        "yaw": 0.35,
        "brand_id": None,
        "brand_line_id": None,
        "brand_t": -max(0.0, BRAND_INIT_DELAY_SEC),
        "brand_last_level": -1,
        "brand_visible": False,
        "geom_scale": 1.0,
        "thin_w": 1,
    }

    def _build_scene(sw: float, sh: float) -> None:
        canvas.delete("all")
        anchors.clear()
        rib_ids.clear()
        rib_fill_c.clear()
        rib_band_c.clear()
        halo_ids.clear()
        halo_fill_c.clear()
        halo_band_c.clear()
        core_a_ids.clear()
        core_a_fill_c.clear()
        core_a_band_c.clear()
        core_b_ids.clear()
        core_b_fill_c.clear()
        core_b_band_c.clear()
        tail_ids.clear()
        tail_fill_c.clear()
        tail_band_c.clear()
        head_ids.clear()
        head_fill_c.clear()
        head_band_c.clear()
        head_w_c.clear()
        dot_ids.clear()
        dot_fill_c.clear()
        dot_band_c.clear()
        flow_ids.clear()
        flow_fill_c.clear()
        flow_band_c.clear()

        geom_scale = max(0.65, min(2.0, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        halo_w = max(4, int(round(6.0 * geom_scale)))
        core_a_w = max(1, int(round(1.6 * geom_scale)))
        core_b_w = max(1, int(round(1.1 * geom_scale)))

        bottom_reserve = max(92.0, sh * 0.13) if SHOW_BRAND else max(40.0, sh * 0.06)
        top_margin = max(36.0, sh * 0.05)
        avail_h = max(180.0, sh - bottom_reserve - top_margin)
        outer = MAJOR_R + MINOR_MAX + KELVIN_AMP + KELVIN_AMP2
        scale = min(sw * 0.36, avail_h * 0.48) / outer * 1.06
        cx = sw * 0.5
        cy = top_margin + avail_h * 0.48

        state.update(
            sw=sw,
            sh=sh,
            cx=cx,
            cy=cy,
            scale=scale,
            geom_scale=geom_scale,
            thin_w=thin_w,
        )
        state["brand_last_level"] = -1
        state["brand_visible"] = False

        # Kotwice warstw głębi Z (od 0 = najdalej do 4 = najbliżej)
        for _ in range(DEPTH_BANDS):
            anchors.append(canvas.create_line(0, 0, 0, 0, state="hidden"))

        # Przekroje poprzeczne torusa (subtelna przestrzenna klatka)
        for _ in range(RIB_COUNT):
            rib_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=RIB_LUT[0],
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )
            rib_fill_c.append(-1)
            rib_band_c.append(-1)

        # Przepływ recyrkulacyjny przez środek pierścienia
        for _ in range(FLOW_COUNT):
            flow_ids.append(
                canvas.create_line(
                    0, 0, 1, 0, 2, 0,
                    fill=FLOW_LUT[0],
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                    state="hidden",
                )
            )
            flow_fill_c.append(0)
            flow_band_c.append(-1)

        # Miękka poświata rdzenia (podwójna spirala jest rysowana wyżej)
        for _ in range(CORE_STEPS):
            halo_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=CORE_HALO_LUT[0],
                    width=halo_w,
                    capstyle=tk.ROUND,
                )
            )
            halo_fill_c.append(-1)
            halo_band_c.append(-1)

        # Podwójna spleciona nić rdzenia wirowego
        for _ in range(CORE_STEPS):
            core_a_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=CORE_A_LUT[0],
                    width=core_a_w,
                    capstyle=tk.ROUND,
                )
            )
            core_a_fill_c.append(-1)
            core_a_band_c.append(-1)

            core_b_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=CORE_B_LUT[0],
                    width=core_b_w,
                    capstyle=tk.ROUND,
                )
            )
            core_b_fill_c.append(-1)
            core_b_band_c.append(-1)

        # Cząsteczki: łukowy ogon (3 pkt) + jaśniejsza główka (2 pkt)
        for i in range(total_particles):
            sh_idx = p_shell[i]
            tail_ids.append(
                canvas.create_line(
                    0, 0, 1, 0, 2, 0,
                    fill=SHELL_TAIL_LUTS[sh_idx][0],
                    width=thin_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )
            tail_fill_c.append(-1)
            tail_band_c.append(-1)

            head_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=SHELL_HEAD_LUTS[sh_idx][0],
                    width=thin_w,
                    capstyle=tk.ROUND,
                )
            )
            head_fill_c.append(-1)
            head_band_c.append(-1)
            head_w_c.append(thin_w)

        # Świetliste iskry na końcówkach najszybszej wewnętrznej powłoki
        for _ in range(dot_count):
            dot_ids.append(
                canvas.create_oval(
                    0, 0, 2, 2,
                    fill=GLOW_DOT_LUT[0],
                    outline="",
                )
            )
            dot_fill_c.append(-1)
            dot_band_c.append(-1)

        # Podpis Kajotte Studio zawsze na wierzchu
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
        roll = ROLL_AMP * math.sin(anim_t * ROLL_FREQ)
        state["yaw"] = yaw

        cy_r, sy_r = math.cos(yaw), math.sin(yaw)
        cx_r, sx_r = math.cos(pitch), math.sin(pitch)
        cz_r, sz_r = math.cos(roll), math.sin(roll)

        # Rz(roll) * Rx(pitch) * Ry(yaw)
        a00, a01, a02 = cy_r, 0.0, -sy_r
        a10, a11, a12 = -sx_r * sy_r, cx_r, -sx_r * cy_r
        r20, r21, r22 = cx_r * sy_r, sx_r, cx_r * cy_r

        r00 = cz_r * a00 - sz_r * a10
        r01 = cz_r * a01 - sz_r * a11
        r02 = cz_r * a02 - sz_r * a12
        r10 = sz_r * a00 + cz_r * a10
        r11 = sz_r * a01 + cz_r * a11
        r12 = sz_r * a02 + cz_r * a12

        cx_scr = float(state["cx"])
        cy_scr = float(state["cy"])
        scale = float(state["scale"])
        geom_scale = float(state["geom_scale"])
        thin_w = int(state["thin_w"])
        thick_w = thin_w + 1
        cam_d = CAM_DIST

        coords = canvas.coords
        itemcfg = canvas.itemconfigure
        tag_lower = canvas.tag_lower

        breath_ratio = 1.0 + BREATH_AMP * math.sin(anim_t * BREATH_FREQ)
        breath_r = MAJOR_R * breath_ratio
        z_min = -(MAJOR_R + MINOR_MAX + 0.25)
        inv_span = 1.0 / (2.0 * abs(z_min))
        max_band = DEPTH_BANDS - 1

        # 1. Subtelne przekroje poprzeczne torusa (orientacja głębi 3D)
        rib_r = MINOR_MAX * 0.94
        rib_u_shift = anim_t * (SWIRL_TOROIDAL * 0.45)
        for k in range(RIB_COUNT):
            u = (k / RIB_COUNT) * math.tau + rib_u_shift
            cu, su = math.cos(u), math.sin(u)
            p1 = KELVIN_MODES * u - KELVIN_FREQ * anim_t
            p2 = KELVIN_MODES2 * u - KELVIN_FREQ2 * anim_t
            maj_u = breath_r + KELVIN_AMP * math.sin(p1) + KELVIN_AMP2 * math.sin(p2)
            wy_u = KELVIN_AMP * 0.85 * math.cos(p1) + KELVIN_AMP2 * 0.70 * math.cos(p2)

            flat: list[float] = []
            for s in range(RIB_STEPS + 1):
                rad = maj_u + rib_r * _RIB_COS_V[s]
                x = rad * cu
                y = rib_r * _RIB_SIN_V[s] + wy_u
                z = rad * su
                p = scale * (cam_d / (cam_d - (r20 * x + r21 * y + r22 * z)))
                flat.append(cx_scr + (r00 * x + r01 * y + r02 * z) * p)
                flat.append(cy_scr - (r10 * x + r11 * y + r12 * z) * p)

            rid = rib_ids[k]
            coords(rid, *flat)

            xc, yc, zc = maj_u * cu, wy_u, maj_u * su
            zn = _depth_norm(r20 * xc + r21 * yc + r22 * zc, inv_span, z_min)
            idx = int(round(zn * LUT_LEVELS))
            if idx != rib_fill_c[k]:
                rib_fill_c[k] = idx
                itemcfg(rid, fill=RIB_LUT[idx])
            band = min(max_band, int(zn * DEPTH_BANDS))
            if band != rib_band_c[k]:
                rib_band_c[k] = band
                tag_lower(rid, anchors[band])

        # 2. Miękka poświata rdzenia + podwójna spleciona spirala
        sx_n: list[float] = []
        sy_n: list[float] = []
        sz_n: list[float] = []
        ax_n: list[float] = []
        ay_n: list[float] = []
        az_n: list[float] = []
        bx_n: list[float] = []
        by_n: list[float] = []
        bz_n: list[float] = []
        braid_phase = anim_t * BRAID_SPIN

        for k in range(CORE_STEPS + 1):
            u = (k / CORE_STEPS) * math.tau
            x, y, z = _torus_point(u, 0.0, 0.0, anim_t, breath_r)
            zr = r20 * x + r21 * y + r22 * z
            p = scale * (cam_d / (cam_d - zr))
            sx_n.append(cx_scr + (r00 * x + r01 * y + r02 * z) * p)
            sy_n.append(cy_scr - (r10 * x + r11 * y + r12 * z) * p)
            sz_n.append(zr)

            va = BRAID_TWISTS * u + braid_phase
            xa, ya, za = _torus_point(u, va, CORE_BRAID_R, anim_t, breath_r)
            zra = r20 * xa + r21 * ya + r22 * za
            pa = scale * (cam_d / (cam_d - zra))
            ax_n.append(cx_scr + (r00 * xa + r01 * ya + r02 * za) * pa)
            ay_n.append(cy_scr - (r10 * xa + r11 * ya + r12 * za) * pa)
            az_n.append(zra)

            vb = va + math.pi
            xb, yb, zb = _torus_point(u, vb, CORE_BRAID_R, anim_t, breath_r)
            zrb = r20 * xb + r21 * yb + r22 * zb
            pb = scale * (cam_d / (cam_d - zrb))
            bx_n.append(cx_scr + (r00 * xb + r01 * yb + r02 * zb) * pb)
            by_n.append(cy_scr - (r10 * xb + r11 * yb + r12 * zb) * pb)
            bz_n.append(zrb)

        for k in range(CORE_STEPS):
            pulse = 0.88 + 0.12 * math.sin(anim_t * 1.45 - (k / CORE_STEPS) * math.tau * 2.0)

            hid = halo_ids[k]
            coords(hid, sx_n[k], sy_n[k], sx_n[k + 1], sy_n[k + 1])
            zn_h = _depth_norm((sz_n[k] + sz_n[k + 1]) * 0.5, inv_span, z_min)
            h_idx = min(LUT_LEVELS, int(round(zn_h * pulse * LUT_LEVELS)))
            if h_idx != halo_fill_c[k]:
                halo_fill_c[k] = h_idx
                itemcfg(hid, fill=CORE_HALO_LUT[h_idx])
            h_band = max(0, min(max_band, int(zn_h * DEPTH_BANDS)) - 1)
            if h_band != halo_band_c[k]:
                halo_band_c[k] = h_band
                tag_lower(hid, anchors[h_band])

            aid = core_a_ids[k]
            coords(aid, ax_n[k], ay_n[k], ax_n[k + 1], ay_n[k + 1])
            zn_a = _depth_norm((az_n[k] + az_n[k + 1]) * 0.5, inv_span, z_min)
            a_idx = min(LUT_LEVELS, int(round(zn_a * pulse * LUT_LEVELS)))
            if a_idx != core_a_fill_c[k]:
                core_a_fill_c[k] = a_idx
                itemcfg(aid, fill=CORE_A_LUT[a_idx])
            a_band = min(max_band, int(zn_a * DEPTH_BANDS))
            if a_band != core_a_band_c[k]:
                core_a_band_c[k] = a_band
                tag_lower(aid, anchors[a_band])

            bid = core_b_ids[k]
            coords(bid, bx_n[k], by_n[k], bx_n[k + 1], by_n[k + 1])
            zn_b = _depth_norm((bz_n[k] + bz_n[k + 1]) * 0.5, inv_span, z_min)
            b_idx = min(LUT_LEVELS, int(round(zn_b * pulse * LUT_LEVELS)))
            if b_idx != core_b_fill_c[k]:
                core_b_fill_c[k] = b_idx
                itemcfg(bid, fill=CORE_B_LUT[b_idx])
            b_band = min(max_band, int(zn_b * DEPTH_BANDS))
            if b_band != core_b_band_c[k]:
                core_b_band_c[k] = b_band
                tag_lower(bid, anchors[b_band])

        # 3. Cząsteczki w 4 powłokach (łukowy ogon + jasna główka + iskry rdzenia)
        dt_t0 = TRAIL_DT
        dt_t1 = TRAIL_DT * 0.62
        dt_t2 = TRAIL_DT * 0.28
        for i in range(total_particles):
            ov = p_omega_v[i]
            u = (p_u[i] + SWIRL_TOROIDAL * dt) % math.tau
            v = (p_v[i] + ov * dt) % math.tau
            p_u[i] = u
            p_v[i] = v

            rm = p_r[i]
            sh_idx = p_shell[i]

            x3, y3, z3 = _torus_point(u, v, rm, anim_t, breath_r)
            x2, y2, z2 = _torus_point(u - SWIRL_TOROIDAL * dt_t2, v - ov * dt_t2, rm, anim_t - dt_t2, breath_r)
            x1, y1, z1 = _torus_point(u - SWIRL_TOROIDAL * dt_t1, v - ov * dt_t1, rm, anim_t - dt_t1, breath_r)
            x0, y0, z0 = _torus_point(u - SWIRL_TOROIDAL * dt_t0, v - ov * dt_t0, rm, anim_t - dt_t0, breath_r)

            zr3 = r20 * x3 + r21 * y3 + r22 * z3
            zr2 = r20 * x2 + r21 * y2 + r22 * z2
            zr1 = r20 * x1 + r21 * y1 + r22 * z1
            zr0 = r20 * x0 + r21 * y0 + r22 * z0

            p3 = scale * (cam_d / (cam_d - zr3))
            p2 = scale * (cam_d / (cam_d - zr2))
            p1 = scale * (cam_d / (cam_d - zr1))
            p0 = scale * (cam_d / (cam_d - zr0))

            sx3 = cx_scr + (r00 * x3 + r01 * y3 + r02 * z3) * p3
            sy3 = cy_scr - (r10 * x3 + r11 * y3 + r12 * z3) * p3
            sx2 = cx_scr + (r00 * x2 + r01 * y2 + r02 * z2) * p2
            sy2 = cy_scr - (r10 * x2 + r11 * y2 + r12 * z2) * p2
            sx1 = cx_scr + (r00 * x1 + r01 * y1 + r02 * z1) * p1
            sy1 = cy_scr - (r10 * x1 + r11 * y1 + r12 * z1) * p1
            sx0 = cx_scr + (r00 * x0 + r01 * y0 + r02 * z0) * p0
            sy0 = cy_scr - (r10 * x0 + r11 * y0 + r12 * z0) * p0

            tid = tail_ids[i]
            hid = head_ids[i]
            coords(tid, sx0, sy0, sx1, sy1, sx2, sy2)
            coords(hid, sx2, sy2, sx3, sy3)

            zn = _depth_norm(zr3, inv_span, z_min)
            c_idx = int(round(zn * LUT_LEVELS))
            if c_idx != tail_fill_c[i]:
                tail_fill_c[i] = c_idx
                itemcfg(tid, fill=SHELL_TAIL_LUTS[sh_idx][c_idx])
            if c_idx != head_fill_c[i]:
                head_fill_c[i] = c_idx
                itemcfg(hid, fill=SHELL_HEAD_LUTS[sh_idx][c_idx])

            want_w = thick_w if (sh_idx == 0 and zn > 0.35) or (sh_idx == 1 and zn > 0.68) else thin_w
            if want_w != head_w_c[i]:
                head_w_c[i] = want_w
                itemcfg(hid, width=want_w)

            band = min(max_band, int(zn * DEPTH_BANDS))
            if band != tail_band_c[i]:
                tail_band_c[i] = band
                tag_lower(tid, anchors[band])
            if band != head_band_c[i]:
                head_band_c[i] = band
                tag_lower(hid, anchors[band])

            d_slot = p_dot_slot[i]
            if d_slot >= 0:
                did = dot_ids[d_slot]
                rad_px = (1.15 + 1.05 * zn) * geom_scale
                coords(did, sx3 - rad_px, sy3 - rad_px, sx3 + rad_px, sy3 + rad_px)
                if c_idx != dot_fill_c[d_slot]:
                    dot_fill_c[d_slot] = c_idx
                    itemcfg(did, fill=GLOW_DOT_LUT[c_idx])
                if band != dot_band_c[d_slot]:
                    dot_band_c[d_slot] = band
                    tag_lower(did, anchors[band])

        # 4. Przepływ recyrkulacyjny przez środek (pętle bipolarne)
        f_dt1 = FLOW_TRAIL_DT * 0.5
        f_dt0 = FLOW_TRAIL_DT
        for i in range(FLOW_COUNT):
            xi_prev = f_xi[i]
            omega_xi = f_speed[i] * (1.25 - 0.72 * math.cos(xi_prev))
            xi = (xi_prev + omega_xi * dt) % math.tau
            u = (f_u[i] + SWIRL_TOROIDAL * 0.35 * dt) % math.tau
            f_xi[i] = xi
            f_u[i] = u

            # Gładkie zanikanie przy zewnętrznej granicy (xi = 0 / 2pi)
            env = abs(math.sin(xi * 0.5)) ** 1.4
            fid = flow_ids[i]
            if env < 0.04:
                if flow_fill_c[i] != 0:
                    flow_fill_c[i] = 0
                    itemcfg(fid, state="hidden")
                continue

            sh_e = f_sinh[i]
            ch_e = f_cosh[i]
            x2, y2, z2 = _bipolar_point(u, xi, sh_e, ch_e, anim_t, breath_ratio)
            x1, y1, z1 = _bipolar_point(u, xi - omega_xi * f_dt1, sh_e, ch_e, anim_t - f_dt1, breath_ratio)
            x0, y0, z0 = _bipolar_point(u, xi - omega_xi * f_dt0, sh_e, ch_e, anim_t - f_dt0, breath_ratio)

            zr2 = r20 * x2 + r21 * y2 + r22 * z2
            zr1 = r20 * x1 + r21 * y1 + r22 * z1
            zr0 = r20 * x0 + r21 * y0 + r22 * z0

            p2 = scale * (cam_d / (cam_d - zr2))
            p1 = scale * (cam_d / (cam_d - zr1))
            p0 = scale * (cam_d / (cam_d - zr0))

            coords(
                fid,
                cx_scr + (r00 * x0 + r01 * y0 + r02 * z0) * p0,
                cy_scr - (r10 * x0 + r11 * y0 + r12 * z0) * p0,
                cx_scr + (r00 * x1 + r01 * y1 + r02 * z1) * p1,
                cy_scr - (r10 * x1 + r11 * y1 + r12 * z1) * p1,
                cx_scr + (r00 * x2 + r01 * y2 + r02 * z2) * p2,
                cy_scr - (r10 * x2 + r11 * y2 + r12 * z2) * p2,
            )

            zn_f = _depth_norm(zr2, inv_span, z_min)
            f_idx = max(1, min(LUT_LEVELS, int(round(zn_f * env * LUT_LEVELS))))
            if flow_fill_c[i] == 0:
                flow_fill_c[i] = f_idx
                itemcfg(fid, fill=FLOW_LUT[f_idx], state="normal")
            elif f_idx != flow_fill_c[i]:
                flow_fill_c[i] = f_idx
                itemcfg(fid, fill=FLOW_LUT[f_idx])

            f_band = min(max_band, int(zn_f * DEPTH_BANDS))
            if f_band != flow_band_c[i]:
                flow_band_c[i] = f_band
                tag_lower(fid, anchors[f_band])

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
    run_vortex_ring()