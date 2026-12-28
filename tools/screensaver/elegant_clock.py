#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Elegant Clock Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Elegancki zegar z płynnym przenikaniem i animowanym podpisem Kajotte Studio.
EN: Elegant clock with smooth fading and an animated Kajotte Studio signature.
"""

from __future__ import annotations

from datetime import datetime
import json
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

# Parametry czasu i animacji / Timing and animation constants
FRAME_MS = 33
FADE_IN_SEC = 1.8
HOLD_SEC = 18.0
FADE_OUT_SEC = 1.6
PAUSE_SEC = 0.45

SHIMMER_CYCLE_SEC = 5.8
SHIMMER_SWEEP_SEC = 1.7
SHIMMER_FIRST_DELAY_SEC = 0.9

KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

BRAND_TEXT = "Kajotte Studio"
AMBIENT_COUNT = 22

# Paleta (Obsidian Horology)
BG_COLOR = "#000000"
COL_TIME = "#edf2f7"
COL_SEC = "#94a3b8"
COL_COLON = "#38bdf8"
COL_DATE = "#7b8794"
COL_TRACK = "#1b2636"
COL_PROGRESS = "#38bdf8"
COL_TIP = "#bae6fd"
COL_BRAND_BASE = "#38bdf8"
COL_BRAND_PEAK = "#e0f7ff"
COL_FLANK_BASE = "#1e3a5f"
COL_FLANK_PEAK = "#7dd3fc"
COL_DUST = ("#1a334d", "#244766")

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


def _detect_lang() -> str:
    if len(sys.argv) > 1 and sys.argv[1].strip().lower() in ("pl", "en"):
        return sys.argv[1].strip().lower()
    if CONFIG_FILE.is_file():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            cfg_lang = str(data.get("language", "")).strip().lower()
            if cfg_lang in ("pl", "en"):
                return cfg_lang
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            pass
    return "pl"


def _clamp01(value: float) -> float:
    return 0.0 if value <= 0.0 else (1.0 if value >= 1.0 else value)


def _ease_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out_cubic(t: float) -> float:
    t = _clamp01(t)
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    return (
        int(hex_color[1:3], 16),
        int(hex_color[3:5], 16),
        int(hex_color[5:7], 16),
    )


def _blend_rgb(
    rgb_a: tuple[int, int, int],
    rgb_b: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = _clamp01(t)
    return (
        int(round(rgb_a[0] + (rgb_b[0] - rgb_a[0]) * t)),
        int(round(rgb_a[1] + (rgb_b[1] - rgb_a[1]) * t)),
        int(round(rgb_a[2] + (rgb_b[2] - rgb_a[2]) * t)),
    )


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _fade_hex(rgb: tuple[int, int, int], alpha: float) -> str:
    a = _clamp01(alpha)
    if a <= 0.0:
        return BG_COLOR
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _pick_fonts(root: tk.Tk) -> tuple[str, str]:
    """Wybiera elegancki font wyświetlacza i czytelny font podpisu dla bieżącego OS."""
    try:
        available = {name.lower(): name for name in tkfont.families(root)}
    except tk.TclError:
        available = {}

    system = platform.system()
    if system == "Windows":
        clock_candidates = ("Segoe UI Light", "Segoe UI Semilight", "Segoe UI", "Calibri")
        sub_candidates = ("Segoe UI", "Calibri", "Arial")
    elif system == "Darwin":
        clock_candidates = ("Helvetica Neue", "Avenir Next", "Helvetica")
        sub_candidates = ("Helvetica Neue", "Avenir Next", "Helvetica")
    else:
        clock_candidates = ("Noto Sans", "Liberation Sans", "DejaVu Sans", "Ubuntu")
        sub_candidates = ("DejaVu Sans", "Liberation Sans", "Noto Sans")

    clock_family = next(
        (available[c.lower()] for c in clock_candidates if c.lower() in available),
        clock_candidates[-1],
    )
    sub_family = next(
        (available[c.lower()] for c in sub_candidates if c.lower() in available),
        sub_candidates[-1],
    )
    return clock_family, sub_family


def _format_date(now: datetime, lang: str) -> str:
    weekday = WEEKDAYS[lang][now.weekday()]
    month = MONTHS[lang][now.month]
    return f"{weekday}  ·  {now.day} {month} {now.year}"


def run_elegant_clock() -> None:
    lang = _detect_lang()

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
    root.update_idletasks()

    screen_w = max(canvas.winfo_width(), root.winfo_screenwidth())
    screen_h = max(canvas.winfo_height(), root.winfo_screenheight())
    scale = max(0.68, min(1.35, min(screen_w / 1920.0, screen_h / 1080.0)))

    clock_family, sub_family = _pick_fonts(root)
    clock_size = max(46, int(round(92 * scale)))
    sec_size = max(20, int(round(36 * scale)))
    date_size = max(10, int(round(13 * scale)))
    brand_size = max(11, int(round(15 * scale)))

    clock_font = tkfont.Font(root=root, family=clock_family, size=clock_size, weight="normal")
    sec_font = tkfont.Font(root=root, family=clock_family, size=sec_size, weight="normal")
    date_font = tkfont.Font(root=root, family=sub_family, size=date_size, weight="normal")
    brand_font = tkfont.Font(root=root, family=sub_family, size=brand_size, weight="bold")

    # Stałe metryki slotów (cyfry nie przeskakują w poziomie przy zmianie 1 <-> 8)
    digit_w = max(clock_font.measure(d) for d in "0123456789")
    sec_digit_w = max(sec_font.measure(d) for d in "0123456789")
    colon_w = max(clock_font.measure(":"), int(round(digit_w * 0.42)))
    sec_gap = int(round(sec_digit_w * 0.65))
    time_total_w = 4 * digit_w + colon_w + sec_gap + 2 * sec_digit_w

    clock_ascent = clock_font.metrics("ascent")
    sec_ascent = sec_font.metrics("ascent")
    date_h = date_font.metrics("linespace")
    brand_ascent = brand_font.metrics("ascent")

    gap_time_div = int(round(22 * scale))
    gap_div_date = int(round(20 * scale))
    gap_date_brand = int(round(22 * scale))
    div_w = max(int(round(time_total_w * 0.94)), int(round(420 * scale)))

    # Dokładne szerokości znaków napisu "Kajotte Studio" z równym trackingiem
    brand_tracking = max(3, int(round(5.0 * scale)))
    brand_chars = list(BRAND_TEXT)
    brand_widths = [brand_font.measure(ch) for ch in brand_chars]
    brand_total_w = sum(brand_widths) + brand_tracking * max(0, len(brand_chars) - 1)
    flank_gap = int(round(18 * scale))
    flank_len = int(round(44 * scale))

    visual_clock_h = int(round(clock_ascent * 0.80))
    block_visual_h = (
        visual_clock_h
        + gap_time_div
        + gap_div_date
        + date_h
        + gap_date_brand
        + brand_ascent
    )
    block_visual_w = max(
        time_total_w,
        div_w,
        brand_total_w + 2 * (flank_gap + flank_len),
    )

    # Prekalkulowane wartości RGB (zero parsowania hex w pętli 30 FPS)
    rgb_time = _hex_to_rgb(COL_TIME)
    rgb_sec = _hex_to_rgb(COL_SEC)
    rgb_colon = _hex_to_rgb(COL_COLON)
    rgb_date = _hex_to_rgb(COL_DATE)
    rgb_track = _hex_to_rgb(COL_TRACK)
    rgb_progress = _hex_to_rgb(COL_PROGRESS)
    rgb_tip = _hex_to_rgb(COL_TIP)
    rgb_brand_base = _hex_to_rgb(COL_BRAND_BASE)
    rgb_brand_peak = _hex_to_rgb(COL_BRAND_PEAK)
    rgb_flank_base = _hex_to_rgb(COL_FLANK_BASE)
    rgb_flank_peak = _hex_to_rgb(COL_FLANK_PEAK)
    rgb_dust_palette = tuple(_hex_to_rgb(c) for c in COL_DUST)

    # Subtelne drobinki w tle (małe kwadraty 1–2 px, bez postrzępionego antyaliasingu)
    dust_data: list[dict[str, float | int | tuple[int, int, int]]] = []
    for _ in range(AMBIENT_COUNT):
        size_px = random.choice((1, 2, 2)) # nosec B311
        x_norm = random.uniform(0.03, 0.97)
        y_norm = random.uniform(0.03, 0.97)
        item_id = canvas.create_rectangle(
            0, 0, size_px, size_px, fill=BG_COLOR, outline=""
        )
        dust_data.append(
            {
                "id": item_id,
                "x": x_norm,
                "y": y_norm,
                "vx": random.uniform(-0.0022, 0.0022),
                "vy": random.uniform(-0.0040, -0.0012),
                "phase": random.uniform(0.0, math.tau),
                "speed": random.uniform(0.35, 0.85),
                "size": size_px,
                "rgb": random.choice(rgb_dust_palette),
            }
        )

    # Elementy głównego bloku zegara
    digit_ids = [
        canvas.create_text(0, 0, text="0", font=clock_font, fill=BG_COLOR, anchor="n")
        for _ in range(4)
    ]
    colon_id = canvas.create_text(
        0, 0, text=":", font=clock_font, fill=BG_COLOR, anchor="n"
    )
    sec_ids = [
        canvas.create_text(0, 0, text="0", font=sec_font, fill=BG_COLOR, anchor="n")
        for _ in range(2)
    ]

    track_line_id = canvas.create_line(0, 0, 0, 0, fill=BG_COLOR, width=1)
    prog_line_id = canvas.create_line(0, 0, 0, 0, fill=BG_COLOR, width=2)
    tick_left_id = canvas.create_line(0, 0, 0, 0, fill=BG_COLOR, width=1)
    tick_right_id = canvas.create_line(0, 0, 0, 0, fill=BG_COLOR, width=1)
    tip_id = canvas.create_rectangle(0, 0, 0, 0, fill=BG_COLOR, outline="")

    date_id = canvas.create_text(
        0, 0, text="", font=date_font, fill=BG_COLOR, anchor="n"
    )

    flank_left_id = canvas.create_line(0, 0, 0, 0, fill=BG_COLOR, width=1)
    flank_right_id = canvas.create_line(0, 0, 0, 0, fill=BG_COLOR, width=1)

    brand_ids = [
        canvas.create_text(0, 0, text=ch, font=brand_font, fill=BG_COLOR, anchor="n")
        for ch in brand_chars
    ]

    color_cache: dict[int, str] = {}
    text_cache: dict[int, str] = {}

    def set_fill(item_id: int, hex_color: str) -> None:
        if color_cache.get(item_id) != hex_color:
            canvas.itemconfigure(item_id, fill=hex_color)
            color_cache[item_id] = hex_color

    def set_text(item_id: int, value: str) -> None:
        if text_cache.get(item_id) != value:
            canvas.itemconfigure(item_id, text=value)
            text_cache[item_id] = value

    def get_canvas_size() -> tuple[int, int]:
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 200 or ch < 200:
            cw = root.winfo_screenwidth()
            ch = root.winfo_screenheight()
        return cw, ch

    def pick_next_center(prev_cx: float, prev_cy: float) -> tuple[float, float]:
        cw, ch = get_canvas_size()
        date_w = date_font.measure(text_cache.get(date_id, ""))
        half_w = max(block_visual_w, date_w) * 0.5 + max(48.0, 64.0 * scale)
        half_h = block_visual_h * 0.5 + max(48.0, 64.0 * scale)

        min_x, max_x = half_w, cw - half_w
        min_y, max_y = half_h, ch - half_h
        if max_x <= min_x or max_y <= min_y:
            return cw * 0.5, ch * 0.5

        min_dist = 0.24 * math.hypot(max_x - min_x, max_y - min_y)
        best = (cw * 0.5, ch * 0.5)
        best_dist = -1.0

        for _ in range(28):
            nx = random.uniform(min_x, max_x)
            ny = random.uniform(min_y, max_y)
            dist = math.hypot(nx - prev_cx, ny - prev_cy)
            if dist >= min_dist:
                return nx, ny
            if dist > best_dist:
                best_dist = dist
                best = (nx, ny)
        return best

    start_mono = time.monotonic()
    state: dict[str, object] = {
        "closed": False,
        "job": None,
        "start_time": start_mono,
        "last_frame": start_mono,
        "phase": "fade_in",
        "phase_start": start_mono,
        "shimmer_start": start_mono + FADE_IN_SEC + SHIMMER_FIRST_DELAY_SEC,
        "mouse_anchor": None,
        "cx": screen_w * 0.5,
        "cy": screen_h * 0.5,
        "last_date": None,
    }

    def close_saver() -> None:
        if state["closed"]:
            return
        state["closed"] = True
        job = state["job"]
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

    def update_ambient(now_mono: float, dt: float) -> None:
        cw, ch = get_canvas_size()
        for speck in dust_data:
            x = float(speck["x"]) + float(speck["vx"]) * dt
            y = float(speck["y"]) + float(speck["vy"]) * dt
            if x < 0.0:
                x += 1.0
            elif x > 1.0:
                x -= 1.0
            if y < 0.0:
                y += 1.0
            elif y > 1.0:
                y -= 1.0
            speck["x"] = x
            speck["y"] = y

            px = x * cw
            py = y * ch
            sz = int(speck["size"])
            item_id = int(speck["id"])
            canvas.coords(item_id, px, py, px + sz, py + sz)

            pulse = 0.5 + 0.5 * math.sin(now_mono * float(speck["speed"]) + float(speck["phase"]))
            brightness = 0.12 + 0.58 * pulse
            rgb = speck["rgb"]  # type: ignore[assignment]
            set_fill(item_id, _fade_hex(rgb, brightness))  # type: ignore[arg-type]

    def update_block(
        cx: float,
        cy: float,
        now: datetime,
        now_mono: float,
        clock_alpha: float,
        clock_dy: float,
        div_alpha: float,
        track_scale: float,
        brand_alphas: list[float],
        brand_dys: list[float],
        flank_alpha: float,
        flank_scale: float,
        shimmer_head: float | None,
        shimmer_env: float,
    ) -> None:
        # Aktualizacja tekstu cyfr i daty
        hhmm = f"{now.hour:02d}{now.minute:02d}"
        ss = f"{now.second:02d}"
        for idx, ch in enumerate(hhmm):
            set_text(digit_ids[idx], ch)
        for idx, ch in enumerate(ss):
            set_text(sec_ids[idx], ch)

        today = now.date()
        if state["last_date"] != today:
            state["last_date"] = today
            set_text(date_id, _format_date(now, lang))

        # Pionowe zakotwiczenie całego bloku względem środka (cx, cy)
        base_y = cy - block_visual_h * 0.5 + visual_clock_h
        time_base_y = base_y + clock_dy
        div_y = base_y + gap_time_div + clock_dy * 0.45
        date_y = base_y + gap_time_div + gap_div_date + clock_dy * 0.65
        brand_top_y = date_y + date_h + gap_date_brand - clock_dy * 0.65

        # Pozycje slotów czasu (wspólna linia bazowa dla HH:MM i SS)
        x0 = cx - time_total_w * 0.5
        slot_x = (
            x0 + digit_w * 0.5,
            x0 + digit_w * 1.5,
            x0 + digit_w * 2.5 + colon_w,
            x0 + digit_w * 3.5 + colon_w,
        )
        colon_x = x0 + digit_w * 2.0 + colon_w * 0.5
        sec_x = (
            x0 + digit_w * 4.0 + colon_w + sec_gap + sec_digit_w * 0.5,
            x0 + digit_w * 4.0 + colon_w + sec_gap + sec_digit_w * 1.5,
        )

        digit_top_y = time_base_y - clock_ascent
        sec_top_y = time_base_y - sec_ascent
        colon_top_y = digit_top_y - int(round(clock_ascent * 0.08))

        hex_time = _fade_hex(rgb_time, clock_alpha)
        hex_sec = _fade_hex(rgb_sec, clock_alpha)
        sec_frac = now.second + now.microsecond / 1_000_000.0
        colon_pulse = 0.42 + 0.58 * (0.5 + 0.5 * math.cos(math.tau * (now.microsecond / 1_000_000.0)))
        hex_colon = _fade_hex(rgb_colon, clock_alpha * colon_pulse)

        for idx in range(4):
            canvas.coords(digit_ids[idx], slot_x[idx], digit_top_y)
            set_fill(digit_ids[idx], hex_time)

        canvas.coords(colon_id, colon_x, colon_top_y)
        set_fill(colon_id, hex_colon)

        for idx in range(2):
            canvas.coords(sec_ids[idx], sec_x[idx], sec_top_y)
            set_fill(sec_ids[idx], hex_sec)

        # Precyzyjna linia postępu sekund z końcówkami tarczy
        half_track = div_w * 0.5 * _clamp01(track_scale)
        track_left = cx - half_track
        track_right = cx + half_track
        canvas.coords(track_line_id, track_left, div_y, track_right, div_y)
        set_fill(track_line_id, _fade_hex(rgb_track, div_alpha))

        tick_h = max(3, int(round(4 * scale)))
        hex_tick = _fade_hex(rgb_track, div_alpha * 1.35)
        canvas.coords(tick_left_id, track_left, div_y - tick_h * 0.5, track_left, div_y + tick_h * 0.5)
        canvas.coords(tick_right_id, track_right, div_y - tick_h * 0.5, track_right, div_y + tick_h * 0.5)
        set_fill(tick_left_id, hex_tick)
        set_fill(tick_right_id, hex_tick)

        full_left = cx - div_w * 0.5
        prog_target = full_left + div_w * (sec_frac / 60.0)
        p_left = max(track_left, full_left)
        p_right = min(track_right, prog_target)
        if div_alpha > 0.01 and p_right > p_left + 1.0:
            canvas.coords(prog_line_id, p_left, div_y, p_right, div_y)
            set_fill(prog_line_id, _fade_hex(rgb_progress, div_alpha * 0.85))
            tip_r = max(1.5, 2.0 * scale)
            canvas.coords(tip_id, p_right - tip_r, div_y - tip_r, p_right + tip_r, div_y + tip_r)
            set_fill(tip_id, _fade_hex(rgb_tip, div_alpha))
        else:
            set_fill(prog_line_id, BG_COLOR)
            set_fill(tip_id, BG_COLOR)

        # Data
        canvas.coords(date_id, cx, date_y)
        set_fill(date_id, _fade_hex(rgb_date, clock_alpha))

        # Animowany podpis "Kajotte Studio" — fala pojawiania się i metaliczny błysk
        brand_left = cx - brand_total_w * 0.5
        brand_right = cx + brand_total_w * 0.5
        cursor_x = brand_left
        n_chars = len(brand_ids)

        for i, item_id in enumerate(brand_ids):
            w = brand_widths[i]
            letter_cx = cursor_x + w * 0.5
            cursor_x += w + brand_tracking

            canvas.coords(item_id, letter_cx, brand_top_y + brand_dys[i])

            glow = 0.0
            if shimmer_head is not None and shimmer_env > 0.0:
                u = i / max(1, n_chars - 1)
                dist = u - shimmer_head
                glow = math.exp(-(dist * dist) / (2.0 * 0.14 * 0.14)) * shimmer_env

            letter_rgb = _blend_rgb(rgb_brand_base, rgb_brand_peak, glow * 0.92)
            set_fill(item_id, _fade_hex(letter_rgb, brand_alphas[i]))

        # Cienkie linie boczne obejmujące podpis
        flank_y = brand_top_y + brand_ascent * 0.60
        cur_flank_len = flank_len * _clamp01(flank_scale)
        flank_glow = shimmer_env * 0.65 if shimmer_head is not None else 0.0
        flank_rgb = _blend_rgb(rgb_flank_base, rgb_flank_peak, flank_glow)
        hex_flank = _fade_hex(flank_rgb, flank_alpha)

        canvas.coords(
            flank_left_id,
            brand_left - flank_gap - cur_flank_len,
            flank_y,
            brand_left - flank_gap,
            flank_y,
        )
        canvas.coords(
            flank_right_id,
            brand_right + flank_gap,
            flank_y,
            brand_right + flank_gap + cur_flank_len,
            flank_y,
        )
        set_fill(flank_left_id, hex_flank)
        set_fill(flank_right_id, hex_flank)

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        dt = min(0.1, max(0.0, now_mono - float(state["last_frame"])))
        state["last_frame"] = now_mono

        update_ambient(now_mono, dt)

        phase = str(state["phase"])
        elapsed = now_mono - float(state["phase_start"])
        n_chars = len(brand_ids)

        clock_alpha = 0.0
        clock_dy = 0.0
        div_alpha = 0.0
        track_scale = 0.0
        brand_alphas = [0.0] * n_chars
        brand_dys = [0.0] * n_chars
        flank_alpha = 0.0
        flank_scale = 0.0
        shimmer_head: float | None = None
        shimmer_env = 0.0

        drift_px = 10.0 * scale
        letter_drift_px = 8.0 * scale

        if phase == "fade_in":
            p = _clamp01(elapsed / FADE_IN_SEC)
            clock_e = _ease_out_cubic(p / 0.72)
            clock_alpha = clock_e
            clock_dy = drift_px * (1.0 - clock_e)

            div_e = _ease_out_cubic((p - 0.16) / 0.70)
            div_alpha = div_e
            track_scale = div_e

            for i in range(n_chars):
                u = i / max(1, n_chars - 1)
                lp = _ease_out_cubic((p - (0.24 + u * 0.36)) / 0.40)
                brand_alphas[i] = lp
                brand_dys[i] = letter_drift_px * (1.0 - lp)

            flank_e = _ease_out_cubic((p - 0.56) / 0.44)
            flank_alpha = flank_e
            flank_scale = flank_e

            if p >= 1.0:
                state["phase"] = "hold"
                state["phase_start"] = now_mono
                state["shimmer_start"] = now_mono + SHIMMER_FIRST_DELAY_SEC

        elif phase == "hold":
            clock_alpha = 1.0
            div_alpha = 1.0
            track_scale = 1.0
            brand_alphas = [1.0] * n_chars
            flank_alpha = 1.0
            flank_scale = 1.0

            since_shimmer = now_mono - float(state["shimmer_start"])
            if since_shimmer >= 0.0:
                cycle_t = since_shimmer % SHIMMER_CYCLE_SEC
                if cycle_t <= SHIMMER_SWEEP_SEC:
                    sp = cycle_t / SHIMMER_SWEEP_SEC
                    shimmer_head = -0.35 + sp * 1.70
                    shimmer_env = math.sin(math.pi * sp)

            if elapsed >= HOLD_SEC:
                state["phase"] = "fade_out"
                state["phase_start"] = now_mono

        elif phase == "fade_out":
            p = _clamp01(elapsed / FADE_OUT_SEC)
            out_e = _ease_in_out_cubic(p)
            remain = 1.0 - out_e

            clock_alpha = remain
            clock_dy = drift_px * 0.8 * out_e
            div_alpha = remain
            track_scale = 0.25 + 0.75 * remain

            for i in range(n_chars):
                u = i / max(1, n_chars - 1)
                lp = _ease_in_out_cubic((p - u * 0.18) / 0.82)
                brand_alphas[i] = 1.0 - lp
                brand_dys[i] = letter_drift_px * 0.75 * lp

            flank_alpha = remain
            flank_scale = remain

            if p >= 1.0:
                state["phase"] = "pause"
                state["phase_start"] = now_mono

        else:  # pause
            if elapsed >= PAUSE_SEC:
                nx, ny = pick_next_center(float(state["cx"]), float(state["cy"]))
                state["cx"] = nx
                state["cy"] = ny
                state["phase"] = "fade_in"
                state["phase_start"] = now_mono

        update_block(
            cx=float(state["cx"]),
            cy=float(state["cy"]),
            now=datetime.now(),
            now_mono=now_mono,
            clock_alpha=clock_alpha,
            clock_dy=clock_dy,
            div_alpha=div_alpha,
            track_scale=track_scale,
            brand_alphas=brand_alphas,
            brand_dys=brand_dys,
            flank_alpha=flank_alpha,
            flank_scale=flank_scale,
            shimmer_head=shimmer_head,
            shimmer_env=shimmer_env,
        )

        state["job"] = root.after(FRAME_MS, tick)

    root.bind("<Key>", on_key_or_click)
    root.bind("<Button>", on_key_or_click)
    root.bind("<Motion>", on_motion)
    root.protocol("WM_DELETE_WINDOW", close_saver)

    try:
        root.focus_force()
    except tk.TclError:
        pass

    tick()
    root.mainloop()


if __name__ == "__main__":
    run_elegant_clock()