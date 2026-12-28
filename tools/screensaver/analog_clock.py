#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Minimalist Analog Clock Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczny zegar wskazówkowy z płynnym sekundnikiem.
EN: Minimalist analog clock screensaver with sweep second hand.
"""

from __future__ import annotations

import datetime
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
FRAME_MS = 20
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety: "aqua" (nocny szmaragd Kajotte) | "swiss" (kolejowa czerwień) | "amber" (nocny bursztyn)
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "ring": (20, 32, 31),
        "tick_min": (42, 58, 56),
        "tick_hour": (94, 120, 116),
        "tick_cardinal": (122, 150, 145),
        "numeral": (68, 92, 88),
        "date": (86, 118, 112),
        "date_box": (34, 52, 50),
        "hour": (110, 136, 132),
        "minute": (146, 172, 166),
        "second": (46, 134, 118),
        "brand": (88, 132, 124),
    },
    "swiss": {
        "ring": (28, 32, 36),
        "tick_min": (56, 60, 66),
        "tick_hour": (124, 130, 138),
        "tick_cardinal": (154, 160, 168),
        "numeral": (90, 96, 102),
        "date": (106, 112, 120),
        "date_box": (46, 50, 56),
        "hour": (132, 138, 146),
        "minute": (166, 172, 178),
        "second": (184, 50, 44),
        "brand": (126, 132, 140),
    },
    "amber": {
        "ring": (34, 24, 14),
        "tick_min": (72, 52, 30),
        "tick_hour": (138, 110, 74),
        "tick_cardinal": (164, 136, 96),
        "numeral": (104, 78, 50),
        "date": (122, 92, 56),
        "date_box": (58, 40, 22),
        "hour": (146, 118, 82),
        "minute": (176, 148, 108),
        "second": (172, 102, 32),
        "brand": (148, 112, 68),
    },
}

# Ustawienia tarczy i wskazówek / Dial and hand options
SWEEP_SECOND = True            # True = płynny ruch sekundnika | False = skok co 1 sekundę
SHOW_LOLLIPOP = True           # klasyczne kółko na sekundniku (styl szwajcarski)
SHOW_OUTER_RING = True         # cienki pierścień zewnętrzny wokół tarczy
SHOW_NUMERALS = False          # True = dyskretne cyfry 12, 3, 6, 9
SHOW_DATE = True               # minimalistyczny datownik
SHOW_DATE_FRAME = True         # subtelna ramka okienka datownika (1 px)
DATE_COMPACT = False           # True = tylko dzień (np. "19") | False = dzień tygodnia i data
DATE_POSITION = "3h"           # "3h" (klasyczne okienko na 3:00) | "top" (oś 12:00) | "bottom" (dół ekranu)
LANGUAGE = "auto"              # "auto" (wg systemu / SAKS_LANG) | "pl" | "en"

# Stały podpis Kajotte Studio / Static brand watermark
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "dial_bottom" # "dial_bottom" (na miejscu dawnej daty, oś 6:00) | "dial_top" | "bottom"
BRAND_ALPHA = 0.82
BRAND_LINE_ALPHA = 0.45

WEEKDAYS_PL = ("PN", "WT", "ŚR", "CZ", "PT", "SB", "ND")
WEEKDAYS_EN = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
MONTHS_EN = (
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
)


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


def _format_date(now: datetime.datetime, lang: str) -> str:
    if DATE_COMPACT:
        return f"{now.day:02d}"
    if lang == "pl":
        return f"{WEEKDAYS_PL[now.weekday()]} · {now.day:02d}.{now.month:02d}"
    return f"{WEEKDAYS_EN[now.weekday()]} · {now.day:02d} {MONTHS_EN[now.month - 1]}"


def _angle_delta(a: float, b: float) -> float:
    return abs(((a - b + math.pi) % math.tau) - math.pi)


def _hand_polygon(
    cx: float,
    cy: float,
    rad: float,
    tail: float,
    tip: float,
    tail_width: float,
    tip_width: float,
) -> tuple[float, float, float, float, float, float, float, float]:
    """Zwężana, płasko zakończona wskazówka w stylu Bauhaus / kolejowym."""
    ux, uy = math.sin(rad), -math.cos(rad)
    px, py = -uy, ux
    ht = tail_width * 0.5
    hp = tip_width * 0.5
    return (
        cx - ux * tail - px * ht, cy - uy * tail - py * ht,
        cx - ux * tail + px * ht, cy - uy * tail + py * ht,
        cx + ux * tip + px * hp,  cy + uy * tip + py * hp,
        cx + ux * tip - px * hp,  cy + uy * tip - py * hp,
    )


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
COL_RING = _rgb_hex(_PAL["ring"])
COL_TICK_MIN = _rgb_hex(_PAL["tick_min"])
COL_TICK_HOUR = _rgb_hex(_PAL["tick_hour"])
COL_TICK_CARDINAL = _rgb_hex(_PAL["tick_cardinal"])
COL_NUMERAL = _rgb_hex(_PAL["numeral"])
COL_DATE = _rgb_hex(_PAL["date"])
COL_DATE_BOX = _rgb_hex(_PAL.get("date_box", _PAL["ring"]))
COL_HOUR = _rgb_hex(_PAL["hour"])
COL_MINUTE = _rgb_hex(_PAL["minute"])
COL_SECOND = _rgb_hex(_PAL["second"])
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


def run_analog_clock() -> None:
    lang = _resolve_language()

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
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "cx": 960.0,
        "cy": 540.0,
        "dial_r": 400.0,
        "scale": 1.0,
        "brand_scale": 1.0,
        "thin_width": 1,
        "hour_id": 0,
        "minute_id": 0,
        "second_id": 0,
        "lollipop_id": 0,
        "pivot_outer_id": 0,
        "pivot_inner_id": 0,
        "date_id": None,
        "date_box_id": None,
        "date_font": None,
        "date_text_w": 84.0,
        "date_text_h": 18.0,
        "numeral_font": None,
        "brand_id": None,
        "brand_line_id": None,
        "brand_font": None,
        "brand_text_w": 120.0,
        "brand_text_h": 22.0,
        "last_hr_rad": None,
        "last_min_rad": None,
        "last_sec_rad": None,
        "last_date": "",
    }

    def _compute_metrics(sw: float, sh: float) -> None:
        brand_pos = BRAND_POSITION.strip().lower()
        date_pos = DATE_POSITION.strip().lower()
        uses_screen_bottom = (SHOW_BRAND and brand_pos == "bottom") or (
            SHOW_DATE and date_pos == "bottom"
        )
        if uses_screen_bottom:
            bottom_reserve = max(64.0, sh * 0.095)
            top_reserve = max(32.0, sh * 0.055)
            usable_h = max(200.0, sh - bottom_reserve - top_reserve)
            dial_r = min(sw * 0.42, usable_h * 0.47)
            cy = top_reserve + usable_h * 0.5
        else:
            dial_r = min(sw, sh) * 0.39
            cy = sh * 0.5

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = cy
        state["dial_r"] = dial_r
        state["scale"] = max(0.55, min(1.85, dial_r / 400.0))
        state["brand_scale"] = max(0.78, min(1.32, sh / 1080.0))
        state["thin_width"] = 1 if sh <= 1440.0 else 2

    def _draw_dial() -> None:
        canvas.delete("dial")
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["dial_r"])
        scale = float(state["scale"])
        create_line = canvas.create_line
        sin = math.sin
        cos = math.cos

        if SHOW_OUTER_RING:
            ring_w = max(1, int(round(1.4 * scale)))
            canvas.create_oval(
                cx - r,
                cy - r,
                cx + r,
                cy + r,
                fill="",
                outline=COL_RING,
                width=ring_w,
                tags="dial",
            )

        # 60 indeksów: 4 główne (12/3/6/9), 8 godzinowych i 48 minutowych
        outer_frac = 0.965
        w_min = max(1, int(round(1.4 * scale)))
        w_hour = max(3, int(round(5.0 * scale)))
        w_cardinal = max(4, int(round(6.8 * scale)))

        for i in range(60):
            rad = (i / 60.0) * math.tau
            ux = sin(rad)
            uy = -cos(rad)

            if i % 15 == 0:
                inner_frac = 0.788
                width = w_cardinal
                col = COL_TICK_CARDINAL
            elif i % 5 == 0:
                inner_frac = 0.822
                width = w_hour
                col = COL_TICK_HOUR
            else:
                inner_frac = 0.920
                width = w_min
                col = COL_TICK_MIN

            create_line(
                cx + ux * (r * inner_frac),
                cy + uy * (r * inner_frac),
                cx + ux * (r * outer_frac),
                cy + uy * (r * outer_frac),
                fill=col,
                width=width,
                capstyle=tk.BUTT,
                tags="dial",
            )

        if SHOW_NUMERALS:
            num_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(11, int(round(20 * scale))),
                weight="normal",
            )
            state["numeral_font"] = num_font
            num_r = r * 0.655
            for label, deg in (("12", 0.0), ("3", 90.0), ("6", 180.0), ("9", 270.0)):
                rad = math.radians(deg)
                canvas.create_text(
                    cx + sin(rad) * num_r,
                    cy - cos(rad) * num_r,
                    text=label,
                    font=num_font,
                    fill=COL_NUMERAL,
                    anchor="center",
                    tags="dial",
                )

        canvas.tag_lower("dial")

    def _measure_brand_font() -> None:
        brand_font = state.get("brand_font")
        if not isinstance(brand_font, tkfont.Font):
            return
        pos_mode = BRAND_POSITION.strip().lower()
        target_scale = (
            float(state["brand_scale"])
            if pos_mode == "bottom"
            else float(state["scale"])
        )
        brand_font.configure(size=max(11, int(round(15.5 * target_scale))))
        state["brand_text_w"] = max(48.0, float(brand_font.measure(BRAND_TEXT)))
        state["brand_text_h"] = max(14.0, float(brand_font.metrics("linespace")))

    def _measure_date_text(text: str) -> None:
        date_font = state.get("date_font")
        if not isinstance(date_font, tkfont.Font):
            return
        state["date_text_w"] = max(18.0, float(date_font.measure(text)))
        state["date_text_h"] = max(12.0, float(date_font.metrics("linespace")))

    def _position_date() -> None:
        date_id = state.get("date_id")
        if date_id is None:
            return
        sh = float(state["sh"])
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["dial_r"])
        scale = float(state["scale"])
        text_w = float(state["date_text_w"])
        text_h = float(state["date_text_h"])
        pad_x = max(8.0, 10.5 * scale)
        pad_y = max(3.5, 4.5 * scale)
        box_half_w = text_w * 0.5 + pad_x
        box_half_h = text_h * 0.5 + pad_y

        date_pos = DATE_POSITION.strip().lower()
        if date_pos == "top":
            dx = cx
            dy = cy - r * 0.435
        elif date_pos == "bottom":
            dx = cx
            dy = sh - max(30.0, sh * 0.052)
        else:
            # Klasyczne okienko datownika na godzinie 3 z kontrolą odstępu
            dy = cy
            inner_limit = cx + r * 0.14 + box_half_w
            outer_edge = cx + (r * 0.585 if SHOW_NUMERALS else r * 0.705)
            preferred_dx = cx + r * 0.465
            dx = min(preferred_dx, outer_edge - box_half_w)
            dx = max(dx, inner_limit)

        canvas.coords(int(date_id), dx, dy)
        box_id = state.get("date_box_id")
        if box_id is not None:
            canvas.coords(
                int(box_id),
                dx - box_half_w,
                dy - box_half_h,
                dx + box_half_w,
                dy + box_half_h,
            )
            canvas.itemconfigure(int(box_id), width=int(state["thin_width"]))

    def _position_brand() -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        sw = float(state["sw"])
        sh = float(state["sh"])
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["dial_r"])
        half_w = float(state["brand_text_w"]) * 0.5
        text_h = float(state["brand_text_h"])
        pos_mode = BRAND_POSITION.strip().lower()
        scale_text = float(state["brand_scale"]) if pos_mode == "bottom" else float(state["scale"])

        if pos_mode == "dial_top":
            bx = cx
            by = cy - r * 0.435
        elif pos_mode == "bottom":
            bx = sw * 0.5
            by = sh - max(30.0, sh * 0.052)
        else:
            # Dokładnie na miejscu dawnego datownika (dolna oś tarczy, 6:00)
            bx = cx
            by = cy + r * 0.435

        canvas.coords(int(brand_id), bx, by)
        line_id = state.get("brand_line_id")
        if line_id is not None:
            line_half_w = max(22.0, half_w * 0.78)
            line_y = by + text_h * 0.5 + max(4.0, 5.0 * scale_text)
            canvas.coords(
                int(line_id),
                bx - line_half_w,
                line_y,
                bx + line_half_w,
                line_y,
            )
            canvas.itemconfigure(int(line_id), width=int(state["thin_width"]))

    def _update_static_overlays() -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        scale = float(state["scale"])

        canvas.itemconfigure(int(state["second_id"]), width=max(1, int(round(2.0 * scale))))

        cap_outer_r = max(6.0, 9.6 * scale)
        cap_inner_r = max(2.6, 3.8 * scale)
        canvas.coords(
            int(state["pivot_outer_id"]),
            cx - cap_outer_r,
            cy - cap_outer_r,
            cx + cap_outer_r,
            cy + cap_outer_r,
        )
        canvas.coords(
            int(state["pivot_inner_id"]),
            cx - cap_inner_r,
            cy - cap_inner_r,
            cx + cap_inner_r,
            cy + cap_inner_r,
        )

        _position_date()
        _position_brand()

    def _draw_clock(now: datetime.datetime) -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["dial_r"])
        scale = float(state["scale"])
        coords = canvas.coords
        sin = math.sin
        cos = math.cos
        tau = math.tau

        sec_val = now.second + (now.microsecond * 1e-6 if SWEEP_SECOND else 0.0)
        min_val = now.minute + sec_val / 60.0
        hr_val = (now.hour % 12) + min_val / 60.0

        hr_rad = (hr_val / 12.0) * tau
        min_rad = (min_val / 60.0) * tau
        sec_rad = (sec_val / 60.0) * tau

        last_hr = state["last_hr_rad"]
        if last_hr is None or _angle_delta(hr_rad, float(last_hr)) >= 0.0004:
            state["last_hr_rad"] = hr_rad
            coords(
                int(state["hour_id"]),
                *_hand_polygon(
                    cx, cy, hr_rad,
                    r * 0.145, r * 0.605,
                    max(6.0, 12.0 * scale), max(4.0, 7.2 * scale),
                ),
            )

        last_min = state["last_min_rad"]
        if last_min is None or _angle_delta(min_rad, float(last_min)) >= 0.0004:
            state["last_min_rad"] = min_rad
            coords(
                int(state["minute_id"]),
                *_hand_polygon(
                    cx, cy, min_rad,
                    r * 0.175, r * 0.895,
                    max(4.5, 8.4 * scale), max(2.6, 4.6 * scale),
                ),
            )

        last_sec = state["last_sec_rad"]
        if last_sec is None or _angle_delta(sec_rad, float(last_sec)) >= 0.0005:
            state["last_sec_rad"] = sec_rad
            ux, uy = sin(sec_rad), -cos(sec_rad)
            tail = r * 0.215
            tip = r * 0.905
            coords(
                int(state["second_id"]),
                cx - ux * tail,
                cy - uy * tail,
                cx + ux * tip,
                cy + uy * tip,
            )
            lollipop_id = int(state["lollipop_id"])
            if lollipop_id:
                ld = r * 0.705
                lr = max(4.6, 8.0 * scale)
                lx = cx + ux * ld
                ly = cy + uy * ld
                coords(lollipop_id, lx - lr, ly - lr, lx + lr, ly + lr)

        date_id = state.get("date_id")
        if date_id is not None:
            date_str = _format_date(now, lang)
            if date_str != state["last_date"]:
                state["last_date"] = date_str
                canvas.itemconfigure(int(date_id), text=date_str)
                _measure_date_text(date_str)
                _position_date()

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _compute_metrics(sw, sh)
        scale = float(state["scale"])

        # Kolejność warstw z-order: tarcza -> okienko daty -> data -> podpis -> wskazówki -> oś centralna
        _draw_dial()

        if SHOW_DATE:
            date_font = tkfont.Font(
                root=root,
                family=mono_family,
                size=max(10, int(round(13.0 * scale))),
                weight="normal",
            )
            state["date_font"] = date_font
            if SHOW_DATE_FRAME:
                state["date_box_id"] = canvas.create_rectangle(
                    0, 0, 1, 1,
                    fill="",
                    outline=COL_DATE_BOX,
                    width=int(state["thin_width"]),
                )
            state["date_id"] = canvas.create_text(
                0,
                0,
                text="",
                font=date_font,
                fill=COL_DATE,
                anchor="center",
            )

        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=15,
                weight="normal",
            )
            state["brand_font"] = brand_font
            _measure_brand_font()
            if SHOW_BRAND_LINE:
                state["brand_line_id"] = canvas.create_line(
                    0,
                    0,
                    1,
                    0,
                    fill=COL_BRAND_LINE,
                    width=int(state["thin_width"]),
                    capstyle=tk.ROUND,
                )
            state["brand_id"] = canvas.create_text(
                0,
                0,
                text=BRAND_TEXT,
                font=brand_font,
                fill=COL_BRAND,
                anchor="center",
            )

        state["hour_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_HOUR, outline=""
        )
        state["minute_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_MINUTE, outline=""
        )
        state["second_id"] = canvas.create_line(
            0, 0, 1, 0, fill=COL_SECOND, width=2, capstyle=tk.ROUND
        )
        if SHOW_LOLLIPOP:
            state["lollipop_id"] = canvas.create_oval(
                0, 0, 1, 1, fill=COL_SECOND, outline=""
            )
        state["pivot_outer_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_MINUTE, outline=""
        )
        state["pivot_inner_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_SECOND, outline=""
        )

        _update_static_overlays()
        _draw_clock(datetime.datetime.now())

        state["ready"] = True
        state["job"] = root.after(FRAME_MS if SWEEP_SECOND else 100, tick)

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
        date_font = state.get("date_font")
        if isinstance(date_font, tkfont.Font):
            date_font.configure(size=max(10, int(round(13.0 * scale))))
            last_date = str(state["last_date"])
            if last_date:
                _measure_date_text(last_date)
        _measure_brand_font()

        _draw_dial()
        _update_static_overlays()
        state["last_hr_rad"] = None
        state["last_min_rad"] = None
        state["last_sec_rad"] = None
        _draw_clock(datetime.datetime.now())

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
        _draw_clock(datetime.datetime.now())

        elapsed_ms = int((time.monotonic() - now_mono) * 1000)
        base_ms = FRAME_MS if SWEEP_SECOND else 100
        delay = max(4, base_ms - elapsed_ms)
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
    run_analog_clock()