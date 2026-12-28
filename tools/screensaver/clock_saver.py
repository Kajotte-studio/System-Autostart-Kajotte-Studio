#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Minimalist Gold Clock Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczny, elegancki wygaszacz zegara w palecie szampańskiego złota
    na czystej czerni. Obsługuje tryb PL, EN oraz dwujęzyczny (PL / EN).
    Czysty Python 3 + tkinter.
EN: Minimalist, elegant champagne-gold clock screensaver on pure black.
    Supports PL, EN, and bilingual (PL / EN) modes.
    Pure Python 3 + tkinter.
"""

from __future__ import annotations

from datetime import datetime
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

# Ustawienia zachowania / Behavior settings
DRIFT_INTERVAL_SEC = 28
FADE_DURATION_SEC = 0.85
TICK_MS = 40
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Paleta: szampańskie złoto na czystej czerni / Gold-on-black palette
BG_COLOR = "#000000"
GOLD_PRIMARY = (243, 223, 171)   # jasne szampańskie złoto (godzina / time)
GOLD_ACCENT = (201, 162, 85)     # klasyczne złoto (sekundy, linia, diament)
GOLD_MUTED = (146, 118, 62)      # przygaszone złoto (data / date)
GOLD_BRAND = (182, 146, 78)      # podpis Kajotte Studio


def _scale_hex(rgb: tuple[int, int, int], alpha: float) -> str:
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _pick_fonts(root: tk.Tk) -> tuple[str, str]:
    """Zwraca parę czcionek / Returns a font pair: (clock_font, ui_font)."""
    available = set(tkfont.families(root))
    system = platform.system()

    if system == "Windows":
        clock_candidates = ("Georgia", "Cambria", "Palatino Linotype", "Segoe UI")
        ui_candidates = ("Segoe UI", "Calibri", "Arial")
    elif system == "Darwin":
        clock_candidates = ("Palatino", "Georgia", "Times New Roman", "Helvetica Neue")
        ui_candidates = ("Helvetica Neue", "Avenir Next", "Helvetica")
    else:
        clock_candidates = ("DejaVu Serif", "Liberation Serif", "Noto Serif", "DejaVu Sans")
        ui_candidates = ("DejaVu Sans", "Liberation Sans", "Noto Sans")

    clock_font = next((f for f in clock_candidates if f in available), "TkDefaultFont")
    ui_font = next((f for f in ui_candidates if f in available), "TkDefaultFont")
    return clock_font, ui_font


def run_clock_saver() -> None:
    root = tk.Tk()
    root.title("Kajotte Studio")
    root.configure(bg=BG_COLOR, cursor="none")

    try:
        root.attributes("-fullscreen", True)
    except tk.TclError:
        w, h = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{w}x{h}+0+0")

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

    clock_family, ui_family = _pick_fonts(root)

    # Elementy kompozycji / Composition items
    hour_id = canvas.create_text(
        0, 0, text="00", fill=_scale_hex(GOLD_PRIMARY, 1.0),
        font=(clock_family, 96, "normal"), anchor="e", tags="content",
    )
    colon_id = canvas.create_text(
        0, 0, text=":", fill=_scale_hex(GOLD_ACCENT, 1.0),
        font=(clock_family, 88, "normal"), anchor="center", tags="content",
    )
    min_id = canvas.create_text(
        0, 0, text="00", fill=_scale_hex(GOLD_PRIMARY, 1.0),
        font=(clock_family, 96, "normal"), anchor="w", tags="content",
    )
    sec_id = canvas.create_text(
        0, 0, text="00", fill=_scale_hex(GOLD_ACCENT, 1.0),
        font=(clock_family, 30, "normal"), anchor="sw", tags="content",
    )

    line_left_id = canvas.create_line(
        0, 0, 0, 0, fill=_scale_hex(GOLD_ACCENT, 0.55), width=1, tags="content",
    )
    line_right_id = canvas.create_line(
        0, 0, 0, 0, fill=_scale_hex(GOLD_ACCENT, 0.55), width=1, tags="content",
    )
    diamond_id = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, 0, 0,
        fill=_scale_hex(GOLD_ACCENT, 0.85), outline="", tags="content",
    )

    date_id = canvas.create_text(
        0, 0, text="", fill=_scale_hex(GOLD_MUTED, 1.0),
        font=(ui_family, 14, "normal"), anchor="n", tags="content",
    )
    brand_id = canvas.create_text(
        0, 0, text="Kajotte Studio", fill=_scale_hex(GOLD_BRAND, 1.0),
        font=(ui_family, 11, "normal"), anchor="n", tags="content",
    )

    state: dict[str, object] = {
        "closed": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_drift": time.monotonic(),
        "mouse_anchor": None,
        "cx": root.winfo_screenwidth() // 2,
        "cy": root.winfo_screenheight() // 2,
        "fade_stage": "idle",  # "out" | "in" | "idle"
        "fade_start": 0.0,
        "last_text_key": "",
        "last_colon_alpha": -1.0,
        "last_alpha": -1.0,
    }

    def place_centered(cx: int, cy: int) -> tuple[int, int]:
        colon_gap = 18
        canvas.coords(colon_id, cx, cy - 26)
        canvas.coords(hour_id, cx - colon_gap, cy - 22)
        canvas.coords(min_id, cx + colon_gap, cy - 22)

        m_box = canvas.bbox(min_id)
        min_right = m_box[2] if m_box else cx + 150
        min_bottom = m_box[3] if m_box else cy + 40
        canvas.coords(sec_id, min_right + 12, min_bottom - 16)

        line_y = min_bottom + 20
        half_len = 148
        d_r = 4
        canvas.coords(line_left_id, cx - half_len, line_y, cx - (d_r + 10), line_y)
        canvas.coords(line_right_id, cx + (d_r + 10), line_y, cx + half_len, line_y)
        canvas.coords(
            diamond_id,
            cx, line_y - d_r,
            cx + d_r, line_y,
            cx, line_y + d_r,
            cx - d_r, line_y,
        )

        canvas.coords(date_id, cx, line_y + 18)
        d_box = canvas.bbox(date_id)
        d_bottom = d_box[3] if d_box else line_y + 42
        canvas.coords(brand_id, cx, d_bottom + 14)

        full_box = canvas.bbox("content")
        if not full_box:
            return 280, 140

        mid_y = (full_box[1] + full_box[3]) // 2
        canvas.move("content", 0, cy - mid_y)
        half_w = (full_box[2] - full_box[0]) // 2 + 48
        half_h = (full_box[3] - full_box[1]) // 2 + 48
        return half_w, half_h

    def update_text() -> None:
        now = datetime.now()
        date_text = now.strftime("%d.%m.%Y")
        text_key = f"{now.hour:02d}{now.minute:02d}{now.second:02d}{date_text}"
        if text_key == state["last_text_key"]:
            return
        state["last_text_key"] = text_key
        canvas.itemconfigure(hour_id, text=f"{now.hour:02d}")
        canvas.itemconfigure(min_id, text=f"{now.minute:02d}")
        canvas.itemconfigure(sec_id, text=f"{now.second:02d}")
        canvas.itemconfigure(date_id, text=date_text)
        place_centered(int(state["cx"]), int(state["cy"]))

    def apply_colors(alpha: float, colon_pulse: float) -> None:
        if (
            abs(alpha - float(state["last_alpha"])) < 0.01
            and abs(colon_pulse - float(state["last_colon_alpha"])) < 0.02
        ):
            return
        state["last_alpha"] = alpha
        state["last_colon_alpha"] = colon_pulse

        canvas.itemconfigure(hour_id, fill=_scale_hex(GOLD_PRIMARY, alpha))
        canvas.itemconfigure(min_id, fill=_scale_hex(GOLD_PRIMARY, alpha))
        canvas.itemconfigure(colon_id, fill=_scale_hex(GOLD_ACCENT, alpha * colon_pulse))
        canvas.itemconfigure(sec_id, fill=_scale_hex(GOLD_ACCENT, alpha * 0.92))
        canvas.itemconfigure(line_left_id, fill=_scale_hex(GOLD_ACCENT, alpha * 0.55))
        canvas.itemconfigure(line_right_id, fill=_scale_hex(GOLD_ACCENT, alpha * 0.55))
        canvas.itemconfigure(diamond_id, fill=_scale_hex(GOLD_ACCENT, alpha * 0.85))
        canvas.itemconfigure(date_id, fill=_scale_hex(GOLD_MUTED, alpha))
        canvas.itemconfigure(brand_id, fill=_scale_hex(GOLD_BRAND, alpha * 0.88))

    def drift_position() -> None:
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 200 or ch < 200:
            cw = root.winfo_screenwidth()
            ch = root.winfo_screenheight()

        half_w, half_h = place_centered(int(state["cx"]), int(state["cy"]))
        max_x = cw - half_w
        max_y = ch - half_h
        nx = random.randint(half_w, max_x) if max_x > half_w else cw // 2
        ny = random.randint(half_h, max_y) if max_y > half_h else ch // 2

        state["cx"] = nx
        state["cy"] = ny
        place_centered(nx, ny)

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

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        update_text()

        colon_pulse = 0.42 + 0.58 * (0.5 + 0.5 * math.cos(now_mono * math.pi))

        stage = str(state["fade_stage"])
        if stage == "idle":
            alpha = 1.0
            if now_mono - float(state["last_drift"]) >= DRIFT_INTERVAL_SEC:
                state["fade_stage"] = "out"
                state["fade_start"] = now_mono
        elif stage == "out":
            t = min(1.0, (now_mono - float(state["fade_start"])) / FADE_DURATION_SEC)
            alpha = 0.5 + 0.5 * math.cos(math.pi * t)
            if t >= 1.0:
                drift_position()
                state["fade_stage"] = "in"
                state["fade_start"] = now_mono
                alpha = 0.0
        else:  # "in"
            t = min(1.0, (now_mono - float(state["fade_start"])) / FADE_DURATION_SEC)
            alpha = 0.5 - 0.5 * math.cos(math.pi * t)
            if t >= 1.0:
                state["fade_stage"] = "idle"
                state["last_drift"] = now_mono
                alpha = 1.0

        apply_colors(alpha, colon_pulse)
        state["job"] = root.after(TICK_MS, tick)

    root.bind("<Key>", on_key_or_click)
    root.bind("<Button>", on_key_or_click)
    root.bind("<Motion>", on_motion)
    root.protocol("WM_DELETE_WINDOW", close_saver)

    update_text()
    place_centered(int(state["cx"]), int(state["cy"]))
    try:
        root.focus_force()
    except tk.TclError:
        pass

    tick()
    root.mainloop()


if __name__ == "__main__":
    run_clock_saver()