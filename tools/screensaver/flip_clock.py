#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - macOS-Style Flip Clock Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Duży zegar kartkowy w stylu macOS z płynną animacją przerzucania klapek.
EN: Large macOS-style flip clock with smooth flap animation.
"""

from __future__ import annotations

from datetime import datetime
import json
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
CONFIG_FILE = BASE_DIR / "data" / "config" / "saks_config.json"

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
FLIP_DURATION_SEC = 0.62
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Paleta (Classic Obsidian Flip)
BG_COLOR = "#000000"
COL_TOP_HI = 30
COL_TOP_LO = 20
COL_BOT_HI = 24
COL_BOT_LO = 16
COL_TOP_EDGE = 45
COL_SPLIT_EDGE = 36
COL_DIGIT = (218, 220, 224)
COL_HINGE_BODY = "#08090b"
COL_HINGE_PIN = "#2a2d34"

# Wspólny kolor bazowy dla daty i podpisu (przezroczystość symulowana mieszaniem z #000000)
FOOTER_BASE_RGB = (146, 198, 224)
DATE_ALPHA = 0.92
BRAND_ALPHA = 0.50

BRAND_TEXT = "Kajotte Studio"

WEEKDAYS = {
    "pl": (
        "PONIEDZIAŁEK",
        "WTOREK",
        "ŚRODA",
        "CZWARTEK",
        "PIĄTEK",
        "SOBOTA",
        "NIEDZIELA",
    ),
    "en": (
        "MONDAY",
        "TUESDAY",
        "WEDNESDAY",
        "THURSDAY",
        "FRIDAY",
        "SATURDAY",
        "SUNDAY",
    ),
}

MONTHS = {
    "pl": (
        "",
        "STYCZNIA",
        "LUTEGO",
        "MARCA",
        "KWIETNIA",
        "MAJA",
        "CZERWCA",
        "LIPCA",
        "SIERPNIA",
        "WRZEŚNIA",
        "PAŹDZIERNIKA",
        "LISTOPADA",
        "GRUDNIA",
    ),
    "en": (
        "",
        "JANUARY",
        "FEBRUARY",
        "MARCH",
        "APRIL",
        "MAY",
        "JUNE",
        "JULY",
        "AUGUST",
        "SEPTEMBER",
        "OCTOBER",
        "NOVEMBER",
        "DECEMBER",
    ),
}

# Prekalkulowane tablice przyciemniania RGB w C (bytes.translate)
_DIM_LEVELS = 40
_DIM_LUTS: tuple[bytes, ...] = tuple(
    bytes(int(round(v * (i / _DIM_LEVELS))) for v in range(256))
    for i in range(_DIM_LEVELS + 1)
)


def _color_with_alpha(rgb: tuple[int, int, int], alpha: float) -> str:
    """Miesza kolor RGB z czystą czernią (#000000) w celu uzyskania efektu przezroczystości."""
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


COL_DATE = _color_with_alpha(FOOTER_BASE_RGB, DATE_ALPHA)
COL_BRAND = _color_with_alpha(FOOTER_BASE_RGB, BRAND_ALPHA)


def _normalize_lang(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower().replace("-", "_")
    if cleaned in ("pl", "polish") or cleaned.startswith("pl_"):
        return "pl"
    if cleaned in ("en", "english") or cleaned.startswith("en_"):
        return "en"
    return None


def _detect_lang() -> str:
    args = sys.argv[1:]
    idx = 0
    while idx < len(args):
        raw = args[idx].strip()
        lower = raw.lower()
        if lower in ("--lang", "-l") and idx + 1 < len(args):
            parsed = _normalize_lang(args[idx + 1])
            if parsed is not None:
                return parsed
            idx += 2
            continue
        if lower in ("--en", "-en", "/en"):
            return "en"
        if lower in ("--pl", "-pl", "/pl"):
            return "pl"
        for prefix in ("--lang=", "-l=", "lang="):
            if lower.startswith(prefix):
                parsed = _normalize_lang(raw[len(prefix):])
                if parsed is not None:
                    return parsed
                break
        else:
            parsed = _normalize_lang(raw)
            if parsed is not None:
                return parsed
        idx += 1

    env_lang = _normalize_lang(os.environ.get("SAKS_LANG"))
    if env_lang is not None:
        return env_lang

    if CONFIG_FILE.is_file():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for key in ("language", "lang"):
                    parsed = _normalize_lang(data.get(key))
                    if parsed is not None:
                        return parsed
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            pass

    return "pl"


def _pick_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _dim_lut(factor: float) -> bytes:
    idx = int(round(max(0.0, min(1.0, factor)) * _DIM_LEVELS))
    return _DIM_LUTS[idx]


def _make_ppm(width: int, height: int, rgb_bytes: bytes) -> bytes:
    return f"P6\n{width} {height}\n255\n".encode("ascii") + rgb_bytes


def _format_footer_date(now: datetime, lang: str) -> str:
    weekday = WEEKDAYS[lang][now.weekday()]
    month = MONTHS[lang][now.month]
    return f"{weekday}  ·  {now.day} {month} {now.year}  ·  :{now.second:02d}"


# --- Generator antyaliasowanych cyfr SDF (Helvetica Bold Condensed feel) ---

_GLYPH_W = 0.58
_GLYPH_H = 1.00


def _sdf_rbox(
    x: float,
    y: float,
    cx: float,
    cy: float,
    hx: float,
    hy: float,
    r: float,
) -> float:
    dx = abs(x - cx) - (hx - r)
    dy = abs(y - cy) - (hy - r)
    ox = dx if dx > 0.0 else 0.0
    oy = dy if dy > 0.0 else 0.0
    inside = dx if dx > dy else dy
    if inside > 0.0:
        inside = 0.0
    return math.hypot(ox, oy) + inside - r


def _sdf_box(x: float, y: float, x0: float, y0: float, x1: float, y1: float) -> float:
    dx = x0 - x if x0 - x > x - x1 else x - x1
    dy = y0 - y if y0 - y > y - y1 else y - y1
    ox = dx if dx > 0.0 else 0.0
    oy = dy if dy > 0.0 else 0.0
    inside = dx if dx > dy else dy
    if inside > 0.0:
        inside = 0.0
    return math.hypot(ox, oy) + inside


def _sdf_ring(
    x: float,
    y: float,
    cx: float,
    cy: float,
    hx: float,
    hy: float,
    r_out: float,
    tv: float,
    th: float,
) -> float:
    d_out = _sdf_rbox(x, y, cx, cy, hx, hy, r_out)
    r_in = r_out - 0.5 * (tv + th)
    if r_in < 0.03:
        r_in = 0.03
    d_in = _sdf_rbox(x, y, cx, cy, hx - tv, hy - th, r_in)
    return d_out if d_out > -d_in else -d_in


def _prepare_poly(verts: list[tuple[float, float]]) -> list[tuple[float, float, float, float, float]]:
    """Wstępnie oblicza znormalizowane krawędzie wypukłego wielokąta (CW, oś Y w dół)."""
    edges: list[tuple[float, float, float, float, float]] = []
    count = len(verts)
    for i in range(count):
        ax, ay = verts[i]
        bx, by = verts[(i + 1) % count]
        ex = bx - ax
        ey = by - ay
        inv_len = 1.0 / math.hypot(ex, ey)
        edges.append((ax, ay, ex, ey, inv_len))
    return edges


def _sdf_poly(
    x: float,
    y: float,
    edges: list[tuple[float, float, float, float, float]],
) -> float:
    best = -1e9
    for ax, ay, ex, ey, inv_len in edges:
        d = (ey * (x - ax) - ex * (y - ay)) * inv_len
        if d > best:
            best = d
    return best


_POLY_1_FLAG = _prepare_poly(
    [(0.115, 0.175), (0.315, 0.005), (0.365, 0.005), (0.365, 0.270), (0.115, 0.270)]
)
_POLY_2_DIAG = _prepare_poly(
    [
        (0.425, 0.265),
        (0.555, 0.265),
        (0.555, 0.315),
        (0.195, 0.880),
        (0.015, 0.880),
    ]
)
_POLY_4_DIAG = _prepare_poly(
    [(0.355, 0.005), (0.490, 0.005), (0.155, 0.640), (0.015, 0.640)]
)
_POLY_7_DIAG = _prepare_poly(
    [(0.422, 0.110), (0.565, 0.110), (0.268, 0.995), (0.122, 0.995)]
)


def _digit_sdf(digit: str, x: float, y: float) -> float:
    if digit == "0":
        return _sdf_ring(x, y, 0.290, 0.500, 0.280, 0.495, 0.245, 0.138, 0.116)

    if digit == "1":
        d_stem = _sdf_box(x, y, 0.315, 0.005, 0.455, 0.995)
        d_flag = _sdf_poly(x, y, _POLY_1_FLAG)
        return d_stem if d_stem < d_flag else d_flag

    if digit == "2":
        d_arch = _sdf_ring(x, y, 0.290, 0.265, 0.265, 0.260, 0.230, 0.130, 0.110)
        d_cut_l = -_sdf_box(x, y, -0.100, 0.340, 0.320, 0.650)
        d_cut_r = -_sdf_box(x, y, 0.300, 0.290, 0.700, 0.650)
        d_top = d_arch if d_arch > d_cut_l else d_cut_l
        if d_cut_r > d_top:
            d_top = d_cut_r
        d_diag = _sdf_poly(x, y, _POLY_2_DIAG)
        d_base = _sdf_box(x, y, 0.015, 0.880, 0.565, 0.995)
        d = d_top if d_top < d_diag else d_diag
        return d if d < d_base else d_base

    if digit == "3":
        d_cut = -_sdf_box(x, y, -0.100, 0.280, 0.220, 0.695)
        d_top = _sdf_ring(x, y, 0.285, 0.275, 0.255, 0.270, 0.220, 0.130, 0.110)
        d_bot = _sdf_ring(x, y, 0.290, 0.720, 0.275, 0.275, 0.230, 0.136, 0.114)
        d_u = d_top if d_top < d_bot else d_bot
        return d_u if d_u > d_cut else d_cut

    if digit == "4":
        d_stem = _sdf_box(x, y, 0.360, 0.005, 0.496, 0.995)
        d_bar = _sdf_box(x, y, 0.015, 0.630, 0.565, 0.746)
        d_diag = _sdf_poly(x, y, _POLY_4_DIAG)
        d = d_stem if d_stem < d_bar else d_bar
        return d if d < d_diag else d_diag

    if digit == "5":
        d_top = _sdf_box(x, y, 0.028, 0.005, 0.530, 0.121)
        d_stem = _sdf_box(x, y, 0.028, 0.005, 0.160, 0.530)
        d_bowl = _sdf_ring(x, y, 0.290, 0.670, 0.270, 0.325, 0.240, 0.136, 0.116)
        d_cut = -_sdf_box(x, y, -0.100, 0.520, 0.210, 0.680)
        d_b = d_bowl if d_bowl > d_cut else d_cut
        d = d_top if d_top < d_stem else d_stem
        return d if d < d_b else d_b

    if digit == "6":
        d_outer = _sdf_ring(x, y, 0.290, 0.500, 0.275, 0.495, 0.245, 0.136, 0.116)
        d_cut = -_sdf_box(x, y, 0.280, 0.265, 0.700, 0.680)
        d_upper = d_outer if d_outer > d_cut else d_cut
        d_loop = _sdf_ring(x, y, 0.290, 0.675, 0.275, 0.320, 0.240, 0.136, 0.116)
        return d_upper if d_upper < d_loop else d_loop

    if digit == "7":
        d_top = _sdf_box(x, y, 0.015, 0.005, 0.565, 0.121)
        d_diag = _sdf_poly(x, y, _POLY_7_DIAG)
        return d_top if d_top < d_diag else d_diag

    # digit == "8"
    d_top = _sdf_ring(x, y, 0.290, 0.270, 0.250, 0.265, 0.215, 0.128, 0.110)
    d_bot = _sdf_ring(x, y, 0.290, 0.720, 0.275, 0.275, 0.235, 0.136, 0.114)
    return d_top if d_top < d_bot else d_bot


def _render_digit_mask(
    digit: str,
    dw: int,
    dh: int,
    cache: dict[str, list[bytearray]],
) -> list[bytearray]:
    """Renderuje maskę alfa (0..255) pojedynczej cyfry; '9' to obrót '6', a '0'/'8' są symetryczne."""
    if digit in cache:
        return cache[digit]

    if digit == "9":
        src = _render_digit_mask("6", dw, dh, cache)
        mask = [bytearray(row[::-1]) for row in src[::-1]]
        cache["9"] = mask
        return mask

    scale_x = _GLYPH_W / dw
    scale_y = _GLYPH_H / dh
    inv_aa = 1.0 / max(scale_x, scale_y)
    symmetric_x = digit in ("0", "8")
    half_x = (dw + 1) // 2

    mask: list[bytearray] = []
    for j in range(dh):
        y = (j + 0.5) * scale_y
        row = bytearray(dw)
        limit = half_x if symmetric_x else dw
        for i in range(limit):
            x = (i + 0.5) * scale_x
            d = _digit_sdf(digit, x, y)
            cov = 0.5 - d * inv_aa
            if cov <= 0.0:
                val = 0
            elif cov >= 1.0:
                val = 255
            else:
                val = int(cov * 255.0 + 0.5)
            row[i] = val
            if symmetric_x:
                row[dw - 1 - i] = val
        mask.append(row)

    cache[digit] = mask
    return mask


# --- Szablon i składanie połówek kart ---

def _build_card_templates(
    card_w: int,
    half_h: int,
    corner_r: int,
) -> tuple[list[bytearray], list[bytearray], list[int], list[int], list[int], list[int]]:
    """
    Buduje gładkie bazowe połówki karty (gradient obsydianowy + fazka 1 px + antyaliasowane rogi).
    Zwraca także bazowe wartości jasności tła i szerokość czarnego marginesu rogów na każdy wiersz.
    """
    top_rows: list[bytearray] = []
    bot_rows: list[bytearray] = []
    top_bg_vals: list[int] = []
    bot_bg_vals: list[int] = []
    top_pads: list[int] = []
    bot_pads: list[int] = []

    inner_r = max(2.0, min(4.0, corner_r * 0.14))

    def build_half(is_top: bool) -> tuple[list[bytearray], list[int], list[int]]:
        rows: list[bytearray] = []
        bg_vals: list[int] = []
        edge_pads: list[int] = []

        for y in range(half_h):
            t = y / max(1, half_h - 1)
            if is_top:
                v_base = int(round(COL_TOP_HI + (COL_TOP_LO - COL_TOP_HI) * t))
                if y == 0:
                    v_base = COL_TOP_EDGE
                elif y == half_h - 1:
                    v_base = max(12, COL_TOP_LO - 5)
            else:
                v_base = int(round(COL_BOT_HI + (COL_BOT_LO - COL_BOT_HI) * t))
                if y == 0:
                    v_base = COL_SPLIT_EDGE
                elif y == half_h - 1:
                    v_base = max(10, COL_BOT_LO - 4)

            bg_vals.append(v_base)
            row = bytearray([v_base]) * (card_w * 3)

            if is_top:
                if y < corner_r:
                    r_cur = float(corner_r)
                    dy = r_cur - (y + 0.5)
                elif y >= half_h - inner_r:
                    r_cur = float(inner_r)
                    dy = (y + 0.5) - (half_h - r_cur)
                else:
                    r_cur = 0.0
                    dy = 0.0
            else:
                if y < inner_r:
                    r_cur = float(inner_r)
                    dy = r_cur - (y + 0.5)
                elif y >= half_h - corner_r:
                    r_cur = float(corner_r)
                    dy = (y + 0.5) - (half_h - r_cur)
                else:
                    r_cur = 0.0
                    dy = 0.0

            pad = 0
            if r_cur > 0.0 and dy > 0.0:
                span = math.ceil(r_cur) + 1
                pad = span
                for x in range(min(span, card_w // 2)):
                    dx = r_cur - (x + 0.5)
                    if dx <= 0.0:
                        continue
                    dist = math.hypot(dx, dy) - r_cur
                    cov = 0.5 - dist
                    if cov <= 0.0:
                        c = 0
                    elif cov >= 1.0:
                        c = v_base
                    else:
                        c = int(round(v_base * cov))
                    li = x * 3
                    ri = (card_w - 1 - x) * 3
                    row[li] = row[li + 1] = row[li + 2] = c
                    row[ri] = row[ri + 1] = row[ri + 2] = c

            rows.append(row)
            edge_pads.append(pad)

        return rows, bg_vals, edge_pads

    top_rows, top_bg_vals, top_pads = build_half(True)
    bot_rows, bot_bg_vals, bot_pads = build_half(False)
    return top_rows, bot_rows, top_bg_vals, bot_bg_vals, top_pads, bot_pads


def run_flip_clock() -> None:
    lang = _detect_lang()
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

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "prewarm_job": None,
        "start_time": time.monotonic(),
        "mouse_anchor": None,
        "cur_hh": None,
        "cur_mm": None,
        "last_footer": None,
        "date_linespace": 28,
        "footer_date_gap": 16,
        "zoom": 1,
        "disp_card_w": 0,
        "disp_card_h": 0,
        "disp_half_h": 0,
        "disp_gap": 0,
        "int_card_w": 0,
        "int_half_h": 0,
        "int_gap": 0,
        "dw": 0,
        "dh": 0,
        "d_left_x": 0,
        "d_right_x": 0,
        "d_top_y": 0,
        "left_x": 0,
        "right_x": 0,
        "top_y": 0,
        "bot_y": 0,
        "mid_y": 0,
        "flips": {},
        "active_refs": {},
    }

    digit_cache: dict[str, list[bytearray]] = {}
    pair_cache: dict[str, tuple[list[bytes], list[bytes], tk.PhotoImage, tk.PhotoImage]] = {}
    templates: dict[str, object] = {}

    canvas_ids: dict[str, int] = {}

    def _make_photo(width: int, height: int, rgb_bytes: bytes) -> tk.PhotoImage:
        photo = tk.PhotoImage(data=_make_ppm(width, height, rgb_bytes))
        zoom = int(state["zoom"])
        if zoom > 1:
            return photo.zoom(zoom, zoom)
        return photo

    def _get_pair(
        pair_text: str,
    ) -> tuple[list[bytes], list[bytes], tk.PhotoImage, tk.PhotoImage]:
        cached = pair_cache.get(pair_text)
        if cached is not None:
            return cached

        int_w = int(state["int_card_w"])
        int_hh = int(state["int_half_h"])
        int_gap = int(state["int_gap"])
        dw = int(state["dw"])
        dh = int(state["dh"])
        lx = int(state["d_left_x"])
        rx = int(state["d_right_x"])
        d_top_y = int(state["d_top_y"])

        mask_l = _render_digit_mask(pair_text[0], dw, dh, digit_cache)
        mask_r = _render_digit_mask(pair_text[1], dw, dh, digit_cache)

        top_tpl: list[bytearray] = templates["top_rows"]  # type: ignore[assignment]
        bot_tpl: list[bytearray] = templates["bot_rows"]  # type: ignore[assignment]
        top_bgs: list[int] = templates["top_bgs"]  # type: ignore[assignment]
        bot_bgs: list[int] = templates["bot_bgs"]  # type: ignore[assignment]
        top_pads: list[int] = templates["top_pads"]  # type: ignore[assignment]
        bot_pads: list[int] = templates["bot_pads"]  # type: ignore[assignment]

        dr, dg, db = COL_DIGIT

        def compose(
            is_top: bool,
            tpl: list[bytearray],
            bgs: list[int],
            pads: list[int],
        ) -> list[bytes]:
            y_offset = 0 if is_top else int_hh + int_gap
            out_rows: list[bytes] = []

            for ry in range(int_hh):
                row = bytearray(tpl[ry])
                gy = ry + y_offset - d_top_y
                if 0 <= gy < dh:
                    bg = bgs[ry]
                    pad = pads[ry]
                    max_x = int_w - pad
                    diff_r = dr - bg
                    diff_g = dg - bg
                    diff_b = db - bg

                    for base_x, m_all in ((lx, mask_l), (rx, mask_r)):
                        m_row = m_all[gy]
                        x_start = 0 if base_x >= pad else pad - base_x
                        x_end = dw if base_x + dw <= max_x else max_x - base_x
                        for i in range(x_start, x_end):
                            a = m_row[i]
                            if a:
                                p = (base_x + i) * 3
                                if a == 255:
                                    row[p] = dr
                                    row[p + 1] = dg
                                    row[p + 2] = db
                                else:
                                    row[p] = bg + ((diff_r * a + 127) // 255)
                                    row[p + 1] = bg + ((diff_g * a + 127) // 255)
                                    row[p + 2] = bg + ((diff_b * a + 127) // 255)
                out_rows.append(bytes(row))

            return out_rows

        top_bytes_rows = compose(True, top_tpl, top_bgs, top_pads)
        bot_bytes_rows = compose(False, bot_tpl, bot_bgs, bot_pads)
        top_photo = _make_photo(int_w, int_hh, b"".join(top_bytes_rows))
        bot_photo = _make_photo(int_w, int_hh, b"".join(bot_bytes_rows))

        entry = (top_bytes_rows, bot_bytes_rows, top_photo, bot_photo)
        if len(pair_cache) > 10:
            keep = {str(state["cur_hh"]), str(state["cur_mm"])}
            for k in list(pair_cache):
                if k not in keep:
                    del pair_cache[k]
        pair_cache[pair_text] = entry
        return entry

    def _build_squashed_photo(
        rows: list[bytes],
        target_h: int,
        brightness: float,
    ) -> tk.PhotoImage:
        int_w = int(state["int_card_w"])
        int_hh = int(state["int_half_h"])
        step = int_hh / target_h
        raw = b"".join(rows[min(int_hh - 1, int(i * step))] for i in range(target_h))
        shaded = raw.translate(_dim_lut(brightness))
        return _make_photo(int_w, target_h, shaded)

    def _build_shadow_photo(
        bot_rows: list[bytes],
        shadow_h: int,
        peak_darkness: float,
    ) -> tk.PhotoImage:
        int_w = int(state["int_card_w"])
        int_hh = int(state["int_half_h"])
        sh_h = max(1, min(int_hh, shadow_h))
        strips = 4
        chunks: list[bytes] = []
        for s in range(strips):
            y0 = (sh_h * s) // strips
            y1 = (sh_h * (s + 1)) // strips
            if y1 <= y0:
                continue
            fade = (s + 0.5) / strips
            factor = 1.0 - peak_darkness * (1.0 - fade)
            block = b"".join(bot_rows[y0:y1])
            chunks.append(block.translate(_dim_lut(factor)))
        return _make_photo(int_w, sh_h, b"".join(chunks))

    def _layout_positions() -> None:
        lx = int(state["left_x"])
        rx = int(state["right_x"])
        top_y = int(state["top_y"])
        bot_y = int(state["bot_y"])
        mid_y = int(state["mid_y"])
        disp_w = int(state["disp_card_w"])
        disp_h = int(state["disp_card_h"])
        disp_gap = int(state["disp_gap"])
        hinge_y = top_y + int(state["disp_half_h"])

        for side, cx in (("L", lx), ("R", rx)):
            canvas.coords(canvas_ids[f"{side}_top"], cx, top_y)
            canvas.coords(canvas_ids[f"{side}_bot"], cx, bot_y)
            canvas.coords(canvas_ids[f"{side}_shadow"], cx, bot_y)

            flips: dict[str, dict[str, object]] = state["flips"]  # type: ignore[assignment]
            if side not in flips:
                canvas.coords(canvas_ids[f"{side}_flap"], cx, mid_y)

            # Dwa dyskretne zawiasy na bocznych krawędziach szczeliny
            pin_w = max(5, int(round(disp_w * 0.016)))
            pin_h = max(18, int(round(disp_h * 0.064)))
            py0 = hinge_y + disp_gap // 2 - pin_h // 2
            py1 = py0 + pin_h
            inner_h = max(4, int(round(pin_h * 0.24)))
            iy0 = hinge_y + disp_gap // 2 - inner_h // 2
            iy1 = iy0 + inner_h

            canvas.coords(canvas_ids[f"{side}_hl"], cx, py0, cx + pin_w, py1)
            canvas.coords(
                canvas_ids[f"{side}_hr"], cx + disp_w - pin_w, py0, cx + disp_w, py1
            )
            canvas.coords(canvas_ids[f"{side}_pl"], cx, iy0, cx + pin_w, iy1)
            canvas.coords(
                canvas_ids[f"{side}_pr"], cx + disp_w - pin_w, iy0, cx + disp_w, iy1
            )

        center_x = (lx + rx + disp_w) // 2
        footer_y = top_y + disp_h + max(22, int(round(disp_h * 0.055)))
        brand_y = (
            footer_y
            + int(state["date_linespace"])
            + int(state["footer_date_gap"])
        )
        canvas.coords(canvas_ids["date"], center_x, footer_y)
        canvas.coords(canvas_ids["brand"], center_x, brand_y)

    def _set_static_card(side: str, pair_text: str) -> None:
        _, _, top_photo, bot_photo = _get_pair(pair_text)
        canvas.itemconfigure(canvas_ids[f"{side}_top"], image=top_photo)
        canvas.itemconfigure(canvas_ids[f"{side}_bot"], image=bot_photo)
        canvas.itemconfigure(canvas_ids[f"{side}_flap"], state="hidden")
        canvas.itemconfigure(canvas_ids[f"{side}_shadow"], state="hidden")
        refs: dict[str, object] = state["active_refs"]  # type: ignore[assignment]
        refs[f"{side}_top"] = top_photo
        refs[f"{side}_bot"] = bot_photo
        refs.pop(f"{side}_flap", None)
        refs.pop(f"{side}_shadow", None)

    def _start_flip(side: str, old_text: str, new_text: str, now_mono: float) -> None:
        old_data = _get_pair(old_text)
        new_data = _get_pair(new_text)
        flips: dict[str, dict[str, object]] = state["flips"]  # type: ignore[assignment]
        flips[side] = {
            "start": now_mono,
            "old": old_data,
            "new": new_data,
            "new_text": new_text,
        }
        canvas.itemconfigure(canvas_ids[f"{side}_top"], image=new_data[2])
        canvas.itemconfigure(canvas_ids[f"{side}_bot"], image=old_data[3])
        refs: dict[str, object] = state["active_refs"]  # type: ignore[assignment]
        refs[f"{side}_top"] = new_data[2]
        refs[f"{side}_bot"] = old_data[3]

    def _update_flips(now_mono: float) -> None:
        flips: dict[str, dict[str, object]] = state["flips"]  # type: ignore[assignment]
        if not flips:
            return

        top_y = int(state["top_y"])
        bot_y = int(state["bot_y"])
        disp_hh = int(state["disp_half_h"])
        int_hh = int(state["int_half_h"])
        zoom = int(state["zoom"])
        refs: dict[str, object] = state["active_refs"]  # type: ignore[assignment]

        done_sides: list[str] = []
        for side, info in flips.items():
            elapsed = now_mono - float(info["start"])
            t = elapsed / FLIP_DURATION_SEC
            if t >= 1.0:
                done_sides.append(side)
                continue

            cx = int(state["left_x"] if side == "L" else state["right_x"])
            old_data = info["old"]  # type: ignore[assignment]
            new_data = info["new"]  # type: ignore[assignment]
            flap_id = canvas_ids[f"{side}_flap"]
            shadow_id = canvas_ids[f"{side}_shadow"]

            if t < 0.5:
                u = t * 2.0
                cos_a = max(0.0, math.cos((u * u) * (math.pi * 0.5)))
                cur_int_h = int(round(int_hh * cos_a))
                cur_disp_h = cur_int_h * zoom

                if cur_int_h >= 2:
                    brightness = 0.34 + 0.66 * cos_a
                    flap_photo = _build_squashed_photo(old_data[0], cur_int_h, brightness)
                    canvas.coords(flap_id, cx, top_y + disp_hh - cur_disp_h)
                    canvas.itemconfigure(flap_id, image=flap_photo, state="normal")
                    refs[f"{side}_flap"] = flap_photo
                else:
                    canvas.itemconfigure(flap_id, state="hidden")

                sh_int_h = int(round(int_hh * (0.04 + 0.22 * u)))
                sh_photo = _build_shadow_photo(old_data[1], sh_int_h, 0.52 * u)
                canvas.coords(shadow_id, cx, bot_y)
                canvas.itemconfigure(shadow_id, image=sh_photo, state="normal")
                refs[f"{side}_shadow"] = sh_photo
            else:
                u = (t - 0.5) * 2.0
                eased = 1.0 - (1.0 - u) ** 2.3
                cos_a = max(0.0, math.sin(eased * (math.pi * 0.5)))
                cur_int_h = int(round(int_hh * cos_a))

                if cur_int_h >= 2:
                    brightness = 0.42 + 0.58 * cos_a
                    flap_photo = _build_squashed_photo(new_data[1], cur_int_h, brightness)
                    canvas.coords(flap_id, cx, bot_y)
                    canvas.itemconfigure(flap_id, image=flap_photo, state="normal")
                    refs[f"{side}_flap"] = flap_photo
                else:
                    canvas.itemconfigure(flap_id, state="hidden")

                remain = 1.0 - eased
                if remain > 0.04:
                    sh_int_h = max(2, int(round(int_hh * (0.06 + 0.26 * remain))))
                    sh_photo = _build_shadow_photo(old_data[1], sh_int_h, 0.48 * remain)
                    canvas.coords(shadow_id, cx, bot_y)
                    canvas.itemconfigure(shadow_id, image=sh_photo, state="normal")
                    refs[f"{side}_shadow"] = sh_photo
                else:
                    canvas.itemconfigure(shadow_id, state="hidden")

        for side in done_sides:
            info = flips.pop(side)
            _set_static_card(side, str(info["new_text"]))

    def _prewarm_digits() -> None:
        if state["closed"] or not state["ready"]:
            return
        for d in "0123456789":
            if d not in digit_cache:
                _render_digit_mask(d, int(state["dw"]), int(state["dh"]), digit_cache)
                state["prewarm_job"] = root.after(220, _prewarm_digits)
                return
        state["prewarm_job"] = None

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = max(canvas.winfo_width(), root.winfo_screenwidth(), 640)
        sh = max(canvas.winfo_height(), root.winfo_screenheight(), 480)

        # Proporcje klasycznego zegara kartkowego (2 duże karty HH | MM)
        disp_h = int(min(sh * 0.62, sw * 0.41))
        disp_w = int(round(disp_h * 0.96))
        card_gap = max(20, int(round(disp_w * 0.088)))
        total_w = disp_w * 2 + card_gap

        if total_w > int(sw * 0.88):
            ratio = (sw * 0.88) / total_w
            disp_w = int(round(disp_w * ratio))
            disp_h = int(round(disp_h * ratio))
            card_gap = max(14, int(round(card_gap * ratio)))
            total_w = disp_w * 2 + card_gap

        disp_gap = max(4, int(round(disp_h * 0.011)))
        disp_half_h = (disp_h - disp_gap) // 2
        disp_h = disp_half_h * 2 + disp_gap

        zoom = 2 if disp_w > 780 else 1
        int_w = max(180, disp_w // zoom)
        int_gap = max(2, disp_gap // zoom)
        int_hh = max(90, disp_half_h // zoom)
        int_h = int_hh * 2 + int_gap

        disp_w = int_w * zoom
        disp_gap = int_gap * zoom
        disp_half_h = int_hh * zoom
        disp_h = disp_half_h * 2 + disp_gap
        total_w = disp_w * 2 + card_gap

        corner_r = max(10, int(round(int_w * 0.082)))
        dw = int(round(int_w * 0.375))
        dh = int(round(int_h * 0.660))
        d_gap = int(round(int_w * 0.064))
        d_left_x = (int_w - (2 * dw + d_gap)) // 2
        d_right_x = d_left_x + dw + d_gap
        d_top_y = (int_h - dh) // 2

        left_x = (sw - total_w) // 2
        right_x = left_x + disp_w + card_gap
        top_y = max(24, int(round((sh - disp_h) * 0.35)))
        bot_y = top_y + disp_half_h + disp_gap
        mid_y = top_y + disp_half_h

        state.update(
            {
                "zoom": zoom,
                "disp_card_w": disp_w,
                "disp_card_h": disp_h,
                "disp_half_h": disp_half_h,
                "disp_gap": disp_gap,
                "int_card_w": int_w,
                "int_half_h": int_hh,
                "int_gap": int_gap,
                "dw": dw,
                "dh": dh,
                "d_left_x": d_left_x,
                "d_right_x": d_right_x,
                "d_top_y": d_top_y,
                "left_x": left_x,
                "right_x": right_x,
                "top_y": top_y,
                "bot_y": bot_y,
                "mid_y": mid_y,
            }
        )

        (
            top_rows,
            bot_rows,
            top_bgs,
            bot_bgs,
            top_pads,
            bot_pads,
        ) = _build_card_templates(int_w, int_hh, corner_r)
        templates.update(
            {
                "top_rows": top_rows,
                "bot_rows": bot_rows,
                "top_bgs": top_bgs,
                "bot_bgs": bot_bgs,
                "top_pads": top_pads,
                "bot_pads": bot_pads,
            }
        )

        for side in ("L", "R"):
            canvas_ids[f"{side}_top"] = canvas.create_image(0, 0, anchor="nw")
            canvas_ids[f"{side}_bot"] = canvas.create_image(0, 0, anchor="nw")
            canvas_ids[f"{side}_shadow"] = canvas.create_image(
                0, 0, anchor="nw", state="hidden"
            )
            canvas_ids[f"{side}_flap"] = canvas.create_image(
                0, 0, anchor="nw", state="hidden"
            )
            canvas_ids[f"{side}_hl"] = canvas.create_rectangle(
                0, 0, 0, 0, fill=COL_HINGE_BODY, outline=""
            )
            canvas_ids[f"{side}_hr"] = canvas.create_rectangle(
                0, 0, 0, 0, fill=COL_HINGE_BODY, outline=""
            )
            canvas_ids[f"{side}_pl"] = canvas.create_rectangle(
                0, 0, 0, 0, fill=COL_HINGE_PIN, outline=""
            )
            canvas_ids[f"{side}_pr"] = canvas.create_rectangle(
                0, 0, 0, 0, fill=COL_HINGE_PIN, outline=""
            )

        scale_text = max(0.75, min(1.3, sh / 1080.0))
        date_font = tkfont.Font(
            root=root,
            family=font_ui,
            size=max(13, int(round(18 * scale_text))),
            weight="normal",
        )
        brand_font = tkfont.Font(
            root=root,
            family=font_ui,
            size=max(18, int(round(28 * scale_text))),
            weight="bold",
        )

        state["date_linespace"] = date_font.metrics("linespace")
        state["footer_date_gap"] = max(12, int(round(16 * scale_text)))

        canvas_ids["date"] = canvas.create_text(
            0, 0, text="", font=date_font, fill=COL_DATE, anchor="n"
        )
        canvas_ids["brand"] = canvas.create_text(
            0, 0, text=BRAND_TEXT, font=brand_font, fill=COL_BRAND, anchor="n"
        )

        now = datetime.now()
        hh = f"{now.hour:02d}"
        mm = f"{now.minute:02d}"
        state["cur_hh"] = hh
        state["cur_mm"] = mm
        _set_static_card("L", hh)
        _set_static_card("R", mm)

        footer = _format_footer_date(now, lang)
        state["last_footer"] = footer
        canvas.itemconfigure(canvas_ids["date"], text=footer)

        _layout_positions()
        state["ready"] = True
        state["prewarm_job"] = root.after(220, _prewarm_digits)
        state["job"] = root.after(FRAME_MS, tick)

    def close_saver() -> None:
        if state["closed"]:
            return
        state["closed"] = True
        for job_key in ("job", "prewarm_job"):
            job = state.get(job_key)
            if job is not None:
                try:
                    root.after_cancel(str(job))
                except tk.TclError:
                    pass
                state[job_key] = None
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

        now = datetime.now()
        now_mono = time.monotonic()
        hh = f"{now.hour:02d}"
        mm = f"{now.minute:02d}"

        flips: dict[str, dict[str, object]] = state["flips"]  # type: ignore[assignment]

        if hh != state["cur_hh"] and "L" not in flips:
            old_hh = str(state["cur_hh"])
            state["cur_hh"] = hh
            _start_flip("L", old_hh, hh, now_mono)

        if mm != state["cur_mm"] and "R" not in flips:
            old_mm = str(state["cur_mm"])
            state["cur_mm"] = mm
            _start_flip("R", old_mm, mm, now_mono)

        _update_flips(now_mono)

        footer = _format_footer_date(now, lang)
        if footer != state["last_footer"]:
            state["last_footer"] = footer
            canvas.itemconfigure(canvas_ids["date"], text=footer)

        delay = FRAME_MS if flips else 200
        state["job"] = root.after(delay, tick)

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
    run_flip_clock()