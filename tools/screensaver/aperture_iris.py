#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Optical Aperture Iris Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczna przysłona optyczna z płynnym oddechem f/1.4 - f/16.
EN: Minimalist optical aperture iris screensaver breathing smoothly from f/1.4 to f/16.
"""

from __future__ import annotations

import locale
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

# Parametry animacji i zachowania / Animation and behavior settings
FRAME_MS = 25
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety: "aqua" (nocny szmaragd Kajotte) | "swiss" (kolejowa czerwień) | "amber" (nocny bursztyn)
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "ring": (22, 34, 33),
        "knurl": (36, 52, 50),
        "blade_lo": (7, 13, 12),
        "blade_hi": (19, 32, 30),
        "seam": (40, 62, 58),
        "edge": (118, 152, 145),
        "rivet": (54, 80, 76),
        "scale_tick": (58, 80, 76),
        "scale_text": (82, 110, 105),
        "accent": (50, 142, 124),
        "readout": (106, 140, 134),
        "readout_box": (34, 52, 50),
        "brand": (88, 132, 124),
    },
    "swiss": {
        "ring": (30, 34, 38),
        "knurl": (46, 50, 56),
        "blade_lo": (10, 11, 13),
        "blade_hi": (25, 28, 32),
        "seam": (52, 56, 62),
        "edge": (146, 152, 160),
        "rivet": (68, 74, 82),
        "scale_tick": (72, 76, 84),
        "scale_text": (104, 110, 118),
        "accent": (184, 50, 44),
        "readout": (126, 132, 140),
        "readout_box": (46, 50, 56),
        "brand": (126, 132, 140),
    },
    "amber": {
        "ring": (36, 26, 16),
        "knurl": (56, 40, 24),
        "blade_lo": (13, 9, 5),
        "blade_hi": (32, 23, 13),
        "seam": (66, 48, 28),
        "edge": (160, 132, 92),
        "rivet": (84, 62, 36),
        "scale_tick": (86, 64, 38),
        "scale_text": (118, 90, 56),
        "accent": (176, 104, 34),
        "readout": (138, 108, 68),
        "readout_box": (58, 40, 22),
        "brand": (148, 112, 68),
    },
}

# Ustawienia przysłony i animacji / Iris and animation options
BLADE_COUNT = 9                # liczba listków (zalecane: 7, 9 lub 11)
CURVED_BLADES = True           # True = zaokrąglone listki (Leica/Zeiss) | False = proste krawędzie
ANIMATION_MODE = "breathe"     # "breathe" (płynny oddech) | "detents" (płynne skoki co działkę EV)
CYCLE_SEC = 18.0               # pełny czas cyklu f/1.4 -> f/16 -> f/1.4 dla trybu "breathe"
DETENT_MOVE_SEC = 0.85         # czas płynnego przejścia między działkami w trybie "detents"
DETENT_HOLD_SEC = 1.6          # czas postoju na każdej działce w trybie "detents"
IRIS_TWIST_DEG = 26.0          # subtelny obrót mechaniczny listków podczas przymykania

SHOW_KNURL = True              # drobne nacięcia pierścienia obiektywu na obwodzie
SHOW_RIVETS = True             # mikropiny / nity na zewnętrznym brzegu listków
SHOW_SCALE = True              # wygrawerowana skala f/1.4 .. f/16 na górnym łuku pierścienia
SHOW_READOUT = True            # okienko z bieżącą wartością przysłony (np. f/2.8)
SHOW_READOUT_FRAME = True      # cienka ramka wokół wartości przysłony (1 px)
SHOW_CAPTION = False           # True = dyskretna etykieta PL/EN nad wartością f/x
LANGUAGE = "auto"              # "auto" (wg systemu / SAKS_LANG) | "pl" | "en"

# Dyskretna ochrona przed wypalaniem matrycy / Subtle anti-burn-in pixel shift
ENABLE_PIXEL_SHIFT = True
PIXEL_SHIFT_INTERVAL_SEC = 60.0
PIXEL_SHIFT_OFFSETS: tuple[tuple[int, int], ...] = (
    (0, 0), (1, 0), (2, 1), (1, 2), (0, 2), (-1, 1), (-2, 0), (-1, -1),
)

# Stały podpis Kajotte Studio / Static brand watermark
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_ALPHA = 0.82
BRAND_LINE_ALPHA = 0.45

# Kalibrowane pełne działki przysłony (zakres 7 EV) / Standard full-stop aperture scale
F_STOPS: tuple[float, ...] = (1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0)
F_STOP_LABELS: tuple[str, ...] = ("1.4", "2", "2.8", "4", "5.6", "8", "11", "16")
MAX_EV = float(len(F_STOPS) - 1)
SCALE_ARC_HALF_DEG = 63.0      # rozpiętość łuku skali wokół godziny 12:00 (-63° .. +63°)
LIGHT_ANGLE_RAD = math.radians(-125.0)
SEAM_BOW_FACTOR = -0.105       # płynne przejście styczne C1 w narożniku listka

_RAW_EV_MIN = 2.0 ** (-MAX_EV * 0.5)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 6:
        try:
            return (
                int(cleaned[0:2], 16),
                int(cleaned[2:4], 16),
                int(cleaned[4:6], 16),
            )
        except ValueError:
            pass
    return (0, 0, 0)


def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    return (
        f"#{max(0, min(255, int(round(rgb[0])))):02x}"
        f"{max(0, min(255, int(round(rgb[1])))):02x}"
        f"{max(0, min(255, int(round(rgb[2])))):02x}"
    )


def _blend_rgb(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> str:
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
    if mode in ("pl", "en"):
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


def _ev_to_fnumber(ev: float) -> float:
    return 1.4 * (2.0 ** (ev * 0.5))


def _format_fnumber(ev: float) -> str:
    if ev <= 0.03:
        return "f/1.4"
    if ev >= MAX_EV - 0.03:
        return "f/16"
    n = _ev_to_fnumber(ev)
    if n < 9.95:
        return f"f/{n:.1f}"
    return f"f/{round(n):.0f}"


def _ev_to_radius_frac(ev: float) -> float:
    """Prawdziwa skala optyczna (r ~ 1/N) z lekkim podbiciem minimum dla f/16."""
    raw = 2.0 ** (-ev * 0.5)
    t = max(0.0, min(1.0, (raw - _RAW_EV_MIN) / (1.0 - _RAW_EV_MIN)))
    return 0.105 + (0.845 - 0.105) * t


def _smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def _sample_ev(elapsed_sec: float) -> float:
    mode = ANIMATION_MODE.strip().lower()
    if mode == "detents":
        step_sec = max(0.4, DETENT_MOVE_SEC + DETENT_HOLD_SEC)
        stop_count = len(F_STOPS)
        ping_len = (stop_count - 1) * 2
        idx_f = elapsed_sec / step_sec
        step_idx = int(idx_f) % ping_len
        local_t = (idx_f - math.floor(idx_f)) * step_sec

        cur = step_idx if step_idx < stop_count else ping_len - step_idx
        next_idx = step_idx + 1
        nxt = next_idx if next_idx < stop_count else ping_len - next_idx

        if local_t <= DETENT_HOLD_SEC:
            return float(cur)
        move_t = (local_t - DETENT_HOLD_SEC) / max(0.1, DETENT_MOVE_SEC)
        return float(cur) + (float(nxt) - float(cur)) * _smoothstep(move_t)

    # Płynny, spokojny oddech między f/1.4 i f/16 (domyślnie)
    period = max(4.0, CYCLE_SEC)
    phase = (elapsed_sec % period) / period
    return MAX_EV * 0.5 * (1.0 - math.cos(phase * math.tau))


def _compute_blade_geometry(
    cx: float,
    cy: float,
    iris_r: float,
    r_ap: float,
    rot: float,
    blade_count: int,
    curved: bool,
) -> tuple[
    list[list[float]],
    list[list[float]],
    list[list[float]],
    list[tuple[float, float, float]],
]:
    """
    Oblicza N cyklicznie przylegających listków bez luk i bez błędów kolejności warstw.
    Każdy sąsiedni listek współdzieli dokładnie tę samą krzywą szwu (V_i -> P_i).
    """
    sin = math.sin
    cos = math.cos
    hypot = math.hypot
    sqrt = math.sqrt
    atan2 = math.atan2
    tau = math.tau

    dtheta = tau / blade_count
    verts: list[tuple[float, float]] = []
    hits: list[tuple[float, float]] = []
    hit_angles: list[float] = []

    for i in range(blade_count):
        a0 = rot + i * dtheta
        a1 = rot + (i + 1) * dtheta
        v0x, v0y = r_ap * cos(a0), r_ap * sin(a0)
        v1x, v1y = r_ap * cos(a1), r_ap * sin(a1)
        dx, dy = v1x - v0x, v1y - v0y
        seg_len = hypot(dx, dy)
        ux, uy = dx / seg_len, dy / seg_len
        b = v1x * ux + v1y * uy
        c = (v1x * v1x + v1y * v1y) - (iris_r * iris_r)
        s = -b + sqrt(max(0.0, b * b - c))
        px, py = v1x + s * ux, v1y + s * uy
        verts.append((v1x, v1y))
        hits.append((px, py))
        hit_angles.append(atan2(py, px))

    open_ratio = max(0.0, min(1.0, (iris_r - r_ap) / (iris_r * 0.85)))
    max_inner_r = iris_r * 0.9995
    seam_steps = 8 if curved else 1
    inner_steps = 5 if curved else 1
    arc_steps = 8

    # Wspólne krzywe szwów V_i -> P_i
    seams: list[list[tuple[float, float]]] = []
    for i in range(blade_count):
        vx, vy = verts[i]
        px, py = hits[i]
        if not curved:
            seams.append([(vx, vy), (px, py)])
            continue
        dx, dy = px - vx, py - vy
        seg_len = hypot(dx, dy)
        nx, ny = dy / seg_len, -dx / seg_len
        bend = seg_len * SEAM_BOW_FACTOR * open_ratio
        ctrl_x = (vx + px) * 0.5 + nx * bend
        ctrl_y = (vy + py) * 0.5 + ny * bend
        pts: list[tuple[float, float]] = []
        for k in range(seam_steps + 1):
            t = k / seam_steps
            mt = 1.0 - t
            qx = mt * mt * vx + 2.0 * mt * t * ctrl_x + t * t * px
            qy = mt * mt * vy + 2.0 * mt * t * ctrl_y + t * t * py
            if 0 < k < seam_steps:
                qr = hypot(qx, qy)
                if qr > max_inner_r:
                    scale_r = max_inner_r / qr
                    qx *= scale_r
                    qy *= scale_r
            pts.append((qx, qy))
        seams.append(pts)

    # Wewnętrzne krawędzie otworu V_i -> V_{i+1}
    inners: list[list[tuple[float, float]]] = []
    for i in range(blade_count):
        vix, viy = verts[(i - 1) % blade_count]
        vnx, vny = verts[i]
        if not curved:
            inners.append([(vix, viy), (vnx, vny)])
            continue
        mx, my = (vix + vnx) * 0.5, (viy + vny) * 0.5
        mr = hypot(mx, my)
        target_r = mr + (r_ap - mr) * 0.55 * open_ratio
        ctrl_r = 2.0 * target_r - mr
        ctrl_x = (mx / mr) * ctrl_r
        ctrl_y = (my / mr) * ctrl_r
        pts = []
        for k in range(inner_steps + 1):
            t = k / inner_steps
            mt = 1.0 - t
            pts.append(
                (
                    mt * mt * vix + 2.0 * mt * t * ctrl_x + t * t * vnx,
                    mt * mt * viy + 2.0 * mt * t * ctrl_y + t * t * vny,
                )
            )
        inners.append(pts)

    blade_polys: list[list[float]] = []
    seam_lines: list[list[float]] = []
    edge_lines: list[list[float]] = []
    rivets: list[tuple[float, float, float]] = []
    pin_r = iris_r * 0.942

    for i in range(blade_count):
        prev_idx = (i - 1) % blade_count
        inner = inners[i]
        seam_curr = seams[i]
        seam_prev = seams[prev_idx]

        a_prev = hit_angles[prev_idx]
        a_curr = hit_angles[i]
        sweep = (a_curr - a_prev) % tau

        flat_poly: list[float] = []
        for qx, qy in inner:
            flat_poly.append(cx + qx)
            flat_poly.append(cy + qy)
        for qx, qy in seam_curr[1:]:
            flat_poly.append(cx + qx)
            flat_poly.append(cy + qy)
        for k in range(1, arc_steps):
            ang = a_curr - sweep * (k / arc_steps)
            flat_poly.append(cx + iris_r * cos(ang))
            flat_poly.append(cy + iris_r * sin(ang))
        for qx, qy in reversed(seam_prev[1:]):
            flat_poly.append(cx + qx)
            flat_poly.append(cy + qy)
        blade_polys.append(flat_poly)

        flat_seam: list[float] = []
        for qx, qy in seam_curr:
            flat_seam.append(cx + qx)
            flat_seam.append(cy + qy)
        seam_lines.append(flat_seam)

        flat_edge: list[float] = []
        for qx, qy in inner:
            flat_edge.append(cx + qx)
            flat_edge.append(cy + qy)
        edge_lines.append(flat_edge)

        pin_ang = a_prev + sweep * 0.28
        rivets.append((cx + pin_r * cos(pin_ang), cy + pin_r * sin(pin_ang), pin_ang))

    return blade_polys, seam_lines, edge_lines, rivets


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
COL_RING = _rgb_hex(_PAL["ring"])
COL_KNURL = _rgb_hex(_PAL["knurl"])
RGB_BLADE_LO = _PAL["blade_lo"]
RGB_BLADE_HI = _PAL["blade_hi"]
COL_SEAM = _rgb_hex(_PAL["seam"])
COL_EDGE = _rgb_hex(_PAL["edge"])
COL_RIVET = _rgb_hex(_PAL["rivet"])
COL_SCALE_TICK = _rgb_hex(_PAL["scale_tick"])
COL_SCALE_TEXT = _rgb_hex(_PAL["scale_text"])
COL_ACCENT = _rgb_hex(_PAL["accent"])
COL_READOUT = _rgb_hex(_PAL["readout"])
COL_READOUT_BOX = _rgb_hex(_PAL["readout_box"])
COL_BRAND = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_ALPHA)
COL_BRAND_LINE = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_LINE_ALPHA)


def _pick_ui_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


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


def run_aperture_iris() -> None:
    lang = _resolve_language()
    blade_count = max(5, min(15, int(BLADE_COUNT)))
    caption_text = "PRZYSŁONA" if lang == "pl" else "APERTURE"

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

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_shift_time": time.monotonic(),
        "shift_idx": 0,
        "shift_x": 0,
        "shift_y": 0,
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "cx": 960.0,
        "cy": 520.0,
        "barrel_r": 420.0,
        "iris_r": 330.0,
        "scale": 1.0,
        "brand_scale": 1.0,
        "thin_width": 1,
        "blade_ids": [],
        "seam_ids": [],
        "edge_ids": [],
        "rivet_ids": [],
        "marker_id": None,
        "readout_id": None,
        "readout_box_id": None,
        "readout_font": None,
        "readout_text_w": 56.0,
        "readout_text_h": 18.0,
        "caption_id": None,
        "caption_font": None,
        "scale_font": None,
        "brand_id": None,
        "brand_line_id": None,
        "brand_font": None,
        "brand_text_w": 120.0,
        "brand_text_h": 22.0,
        "last_ev": -99.0,
        "last_readout": "",
    }

    def _compute_metrics(sw: float, sh: float) -> None:
        if SHOW_BRAND:
            bottom_reserve = max(66.0, sh * 0.095)
            top_reserve = max(34.0, sh * 0.050)
            usable_h = max(220.0, sh - bottom_reserve - top_reserve)
            barrel_r = min(sw * 0.40, usable_h * 0.47)
            cy = top_reserve + usable_h * 0.5
        else:
            barrel_r = min(sw, sh) * 0.41
            cy = sh * 0.5

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = cy
        state["barrel_r"] = barrel_r
        state["iris_r"] = barrel_r * 0.785
        state["scale"] = max(0.55, min(1.90, barrel_r / 420.0))
        state["brand_scale"] = max(0.78, min(1.32, sh / 1080.0))
        state["thin_width"] = 1 if sh <= 1440.0 else 2

    def _draw_barrel() -> None:
        canvas.delete("barrel")
        cx = float(state["cx"])
        cy = float(state["cy"])
        br = float(state["barrel_r"])
        scale = float(state["scale"])
        thin_w = int(state["thin_width"])
        sin = math.sin
        cos = math.cos
        create_line = canvas.create_line

        # Zewnętrzny pierścień obudowy obiektywu
        canvas.create_oval(
            cx - br, cy - br, cx + br, cy + br,
            fill="",
            outline=COL_RING,
            width=thin_w,
            tags=("barrel", "scene"),
        )

        # Wewnętrzny kołnierz wokół listków przysłony (podwójna cienka linia)
        collar_r = br * 0.805
        canvas.create_oval(
            cx - collar_r, cy - collar_r, cx + collar_r, cy + collar_r,
            fill="",
            outline=COL_RING,
            width=max(1, int(round(1.4 * scale))),
            tags=("barrel", "scene"),
        )
        inner_trim_r = float(state["iris_r"]) + max(1.5, 2.0 * scale)
        canvas.create_oval(
            cx - inner_trim_r, cy - inner_trim_r, cx + inner_trim_r, cy + inner_trim_r,
            fill="",
            outline=COL_KNURL,
            width=thin_w,
            tags=("barrel", "scene"),
        )

        # Radełkowanie na obwodzie obiektywu (72 precyzyjne nacięcia)
        if SHOW_KNURL:
            outer_k = br * 0.996
            for i in range(72):
                ang = (i / 72.0) * math.tau
                inner_k = br * (0.968 if i % 6 == 0 else 0.980)
                create_line(
                    cx + cos(ang) * inner_k,
                    cy + sin(ang) * inner_k,
                    cx + cos(ang) * outer_k,
                    cy + sin(ang) * outer_k,
                    fill=COL_KNURL,
                    width=thin_w,
                    tags=("barrel", "scene"),
                )

        # Wygrawerowana skala działek f/1.4 .. f/16 na górnym łuku pierścienia
        if SHOW_SCALE:
            scale_font = state.get("scale_font")
            if isinstance(scale_font, tkfont.Font):
                scale_font.configure(size=max(9, int(round(12.0 * scale))))
            r_tick_in = br * 0.812
            r_tick_maj = br * 0.848
            r_tick_min = br * 0.832
            r_label = br * 0.918
            n_stops = len(F_STOPS)

            # Cienki łuk bazowy skali
            start_deg = 90.0 - SCALE_ARC_HALF_DEG
            extent_deg = SCALE_ARC_HALF_DEG * 2.0
            arc_r = br * 0.812
            canvas.create_arc(
                cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r,
                start=start_deg,
                extent=extent_deg,
                style=tk.ARC,
                outline=COL_RING,
                width=thin_w,
                tags=("barrel", "scene"),
            )

            for i, label in enumerate(F_STOP_LABELS):
                frac = i / (n_stops - 1)
                deg = -SCALE_ARC_HALF_DEG + frac * (SCALE_ARC_HALF_DEG * 2.0)
                ang = -math.pi * 0.5 + math.radians(deg)
                ca, sa = cos(ang), sin(ang)
                create_line(
                    cx + ca * r_tick_in,
                    cy + sa * r_tick_in,
                    cx + ca * r_tick_maj,
                    cy + sa * r_tick_maj,
                    fill=COL_SCALE_TICK,
                    width=max(1, int(round(1.4 * scale))),
                    tags=("barrel", "scene"),
                )
                if isinstance(scale_font, tkfont.Font):
                    canvas.create_text(
                        cx + ca * r_label,
                        cy + sa * r_label,
                        text=label,
                        font=scale_font,
                        fill=COL_SCALE_TEXT,
                        anchor="center",
                        tags=("barrel", "scene"),
                    )
                # Półdziałki pomiędzy pełnymi wartościami przysłony
                if i < n_stops - 1:
                    half_deg = deg + (SCALE_ARC_HALF_DEG * 2.0) / (n_stops - 1) * 0.5
                    hang = -math.pi * 0.5 + math.radians(half_deg)
                    hca, hsa = cos(hang), sin(hang)
                    create_line(
                        cx + hca * r_tick_in,
                        cy + hsa * r_tick_in,
                        cx + hca * r_tick_min,
                        cy + hsa * r_tick_min,
                        fill=COL_KNURL,
                        width=thin_w,
                        tags=("barrel", "scene"),
                    )

        canvas.tag_lower("barrel")

    def _measure_fonts() -> None:
        scale = float(state["scale"])
        brand_scale = float(state["brand_scale"])

        readout_font = state.get("readout_font")
        if isinstance(readout_font, tkfont.Font):
            readout_font.configure(size=max(10, int(round(13.5 * scale))))
            state["readout_text_w"] = max(42.0, float(readout_font.measure("f/2.8")))
            state["readout_text_h"] = max(12.0, float(readout_font.metrics("linespace")))

        caption_font = state.get("caption_font")
        if isinstance(caption_font, tkfont.Font):
            caption_font.configure(size=max(8, int(round(9.5 * scale))))

        brand_font = state.get("brand_font")
        if isinstance(brand_font, tkfont.Font):
            brand_font.configure(size=max(12, int(round(15.5 * brand_scale))))
            state["brand_text_w"] = max(48.0, float(brand_font.measure(BRAND_TEXT)))
            state["brand_text_h"] = max(14.0, float(brand_font.metrics("linespace")))

    def _position_overlays() -> None:
        sw = float(state["sw"])
        sh = float(state["sh"])
        cx = float(state["cx"])
        cy = float(state["cy"])
        br = float(state["barrel_r"])
        scale = float(state["scale"])
        thin_w = int(state["thin_width"])

        # Wartość przysłony na dolnej osi pierścienia (6:00)
        readout_id = state.get("readout_id")
        if readout_id is not None:
            ry = cy + br * 0.900
            canvas.coords(int(readout_id), cx, ry)
            box_id = state.get("readout_box_id")
            if box_id is not None:
                pad_x = max(8.0, 11.0 * scale)
                pad_y = max(3.0, 4.0 * scale)
                hw = float(state["readout_text_w"]) * 0.5 + pad_x
                hh = float(state["readout_text_h"]) * 0.5 + pad_y
                canvas.coords(int(box_id), cx - hw, ry - hh, cx + hw, ry + hh)
                canvas.itemconfigure(int(box_id), width=thin_w)

            caption_id = state.get("caption_id")
            if caption_id is not None:
                canvas.coords(
                    int(caption_id),
                    cx,
                    ry - float(state["readout_text_h"]) * 0.5 - max(9.0, 11.5 * scale),
                )

        # Podpis Kajotte Studio w dolnym marginesie ekranu
        brand_id = state.get("brand_id")
        if brand_id is not None:
            brand_scale = float(state["brand_scale"])
            bx = sw * 0.5
            by = sh - max(30.0, sh * 0.050)
            canvas.coords(int(brand_id), bx, by)
            line_id = state.get("brand_line_id")
            if line_id is not None:
                line_hw = max(24.0, float(state["brand_text_w"]) * 0.5 * 0.80)
                line_y = by + float(state["brand_text_h"]) * 0.5 + max(4.0, 5.0 * brand_scale)
                canvas.coords(int(line_id), bx - line_hw, line_y, bx + line_hw, line_y)
                canvas.itemconfigure(int(line_id), width=thin_w)

    def _draw_iris(ev: float) -> None:
        cx = float(state["cx"]) + float(state["shift_x"])
        cy = float(state["cy"]) + float(state["shift_y"])
        br = float(state["barrel_r"])
        iris_r = float(state["iris_r"])
        scale = float(state["scale"])
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        ev_clamped = max(0.0, min(MAX_EV, ev))
        r_ap = iris_r * _ev_to_radius_frac(ev_clamped)
        # Delikatny obrót pierścienia mechanicznego podczas przymykania przysłony
        rot = -math.pi * 0.5 + math.radians((ev_clamped / MAX_EV) * IRIS_TWIST_DEG)

        blade_polys, seam_lines, edge_lines, rivets = _compute_blade_geometry(
            cx, cy, iris_r, r_ap, rot, blade_count, CURVED_BLADES
        )

        blade_ids: list[int] = state["blade_ids"]  # type: ignore[assignment]
        seam_ids: list[int] = state["seam_ids"]    # type: ignore[assignment]
        edge_ids: list[int] = state["edge_ids"]    # type: ignore[assignment]
        rivet_ids: list[int] = state["rivet_ids"]  # type: ignore[assignment]

        rivet_r = max(1.8, 2.7 * scale)
        seam_w = max(1, int(round(1.2 * scale)))
        edge_w = max(1, int(round(1.8 * scale)))

        for i in range(blade_count):
            coords(blade_ids[i], *blade_polys[i])
            # Subtelne kierunkowe cieniowanie anodowanego metalu
            _, _, pin_ang = rivets[i]
            shade = 0.5 + 0.5 * math.cos(pin_ang - LIGHT_ANGLE_RAD)
            itemconfigure(
                blade_ids[i],
                fill=_blend_rgb(RGB_BLADE_HI, RGB_BLADE_LO, shade),
            )
            coords(seam_ids[i], *seam_lines[i])
            itemconfigure(seam_ids[i], width=seam_w)
            coords(edge_ids[i], *edge_lines[i])
            itemconfigure(edge_ids[i], width=edge_w)

            if rivet_ids:
                rx, ry, _ = rivets[i]
                coords(rivet_ids[i], rx - rivet_r, ry - rivet_r, rx + rivet_r, ry + rivet_r)

        # Wskaźnik (trójkąt) jadący płynnie po skali f/1.4 .. f/16
        marker_id = state.get("marker_id")
        if marker_id is not None:
            frac = ev_clamped / MAX_EV
            deg = -SCALE_ARC_HALF_DEG + frac * (SCALE_ARC_HALF_DEG * 2.0)
            ang = -math.pi * 0.5 + math.radians(deg)
            ca, sa = math.cos(ang), math.sin(ang)
            px, py = -sa, ca
            tip_r = br * 0.842
            base_r = br * 0.869
            half_base = max(3.6, 5.2 * scale)
            coords(
                int(marker_id),
                cx + ca * tip_r,
                cy + sa * tip_r,
                cx + ca * base_r + px * half_base,
                cy + sa * base_r + py * half_base,
                cx + ca * base_r - px * half_base,
                cy + sa * base_r - py * half_base,
            )

        readout_id = state.get("readout_id")
        if readout_id is not None:
            label = _format_fnumber(ev_clamped)
            if label != state["last_readout"]:
                state["last_readout"] = label
                itemconfigure(int(readout_id), text=label)

    def _apply_pixel_shift(now_mono: float) -> None:
        if not ENABLE_PIXEL_SHIFT:
            return
        if now_mono - float(state["last_shift_time"]) < PIXEL_SHIFT_INTERVAL_SEC:
            return
        state["last_shift_time"] = now_mono
        next_idx = (int(state["shift_idx"]) + 1) % len(PIXEL_SHIFT_OFFSETS)
        state["shift_idx"] = next_idx
        target_x, target_y = PIXEL_SHIFT_OFFSETS[next_idx]
        dx = target_x - int(state["shift_x"])
        dy = target_y - int(state["shift_y"])
        if dx or dy:
            state["shift_x"] = target_x
            state["shift_y"] = target_y
            state["last_ev"] = -99.0
            canvas.move("scene", dx, dy)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _compute_metrics(sw, sh)

        scale_font = tkfont.Font(root=root, family=mono_family, size=12, weight="normal")
        state["scale_font"] = scale_font

        # Pula obiektów listków (tworzona raz, później aktualizowana przez canvas.coords)
        blade_ids: list[int] = []
        seam_ids: list[int] = []
        edge_ids: list[int] = []
        rivet_ids: list[int] = []
        init_poly = (0, 0, 1, 0, 1, 1)

        for _ in range(blade_count):
            blade_ids.append(
                canvas.create_polygon(
                    *init_poly, fill=_rgb_hex(RGB_BLADE_LO), outline="", tags="iris"
                )
            )
        for _ in range(blade_count):
            seam_ids.append(
                canvas.create_line(
                    0, 0, 1, 0, fill=COL_SEAM, width=1, capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="iris"
                )
            )
        for _ in range(blade_count):
            edge_ids.append(
                canvas.create_line(
                    0, 0, 1, 0, fill=COL_EDGE, width=2, capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="iris"
                )
            )
        if SHOW_RIVETS:
            for _ in range(blade_count):
                rivet_ids.append(
                    canvas.create_oval(
                        0, 0, 1, 1, fill="", outline=COL_RIVET, width=1, tags="iris"
                    )
                )

        state["blade_ids"] = blade_ids
        state["seam_ids"] = seam_ids
        state["edge_ids"] = edge_ids
        state["rivet_ids"] = rivet_ids

        if SHOW_SCALE:
            state["marker_id"] = canvas.create_polygon(
                *init_poly, fill=COL_ACCENT, outline="", tags="marker"
            )

        if SHOW_READOUT:
            readout_font = tkfont.Font(root=root, family=mono_family, size=13, weight="normal")
            state["readout_font"] = readout_font
            if SHOW_READOUT_FRAME:
                state["readout_box_id"] = canvas.create_rectangle(
                    0, 0, 1, 1, fill="", outline=COL_READOUT_BOX, width=1, tags="scene"
                )
            state["readout_id"] = canvas.create_text(
                0, 0, text="", font=readout_font, fill=COL_READOUT, anchor="center", tags="scene"
            )
            if SHOW_CAPTION:
                caption_font = tkfont.Font(root=root, family=ui_family, size=9, weight="normal")
                state["caption_font"] = caption_font
                state["caption_id"] = canvas.create_text(
                    0, 0, text=caption_text, font=caption_font, fill=COL_SCALE_TEXT,
                    anchor="center", tags="scene"
                )

        if SHOW_BRAND:
            brand_font = tkfont.Font(root=root, family=ui_family, size=15, weight="normal")
            state["brand_font"] = brand_font
            if SHOW_BRAND_LINE:
                state["brand_line_id"] = canvas.create_line(
                    0, 0, 1, 0, fill=COL_BRAND_LINE, width=1, capstyle=tk.ROUND, tags="scene"
                )
            state["brand_id"] = canvas.create_text(
                0, 0, text=BRAND_TEXT, font=brand_font, fill=COL_BRAND, anchor="center", tags="scene"
            )

        _measure_fonts()
        _draw_barrel()
        _position_overlays()

        ev0 = _sample_ev(0.0)
        state["last_ev"] = ev0
        _draw_iris(ev0)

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

        state["shift_x"] = 0
        state["shift_y"] = 0
        state["shift_idx"] = 0
        state["last_shift_time"] = time.monotonic()
        _compute_metrics(w, h)
        _measure_fonts()
        _draw_barrel()
        _position_overlays()
        ev = _sample_ev(time.monotonic() - float(state["start_time"]))
        state["last_ev"] = ev
        _draw_iris(ev)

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
        elapsed = now_mono - float(state["start_time"])
        _apply_pixel_shift(now_mono)

        ev = _sample_ev(elapsed)
        if abs(ev - float(state["last_ev"])) >= 0.0005:
            state["last_ev"] = ev
            _draw_iris(ev)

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
    run_aperture_iris()