#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Aqua Matrix Lock Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Wyciszony deszcz kodu w stylu Matrix z napisami zbudowanymi ze znaków kodu.
EN: Calm Matrix-style code rain screensaver with glyph-built titles.
"""

from __future__ import annotations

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
FRAME_MS = 30
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety / Color theme: "aqua" (Kajotte Studio green aqua) | "green" (klasyczny Matrix)
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "head": (222, 252, 245),
        "near": (118, 238, 210),
        "body": (36, 198, 166),
    },
    "green": {
        "head": (218, 255, 224),
        "near": (108, 244, 128),
        "body": (24, 206, 58),
    },
}

# Zestaw znaków (wielkie litery, cyfry i symbole gwarantują równą wysokość i szerokość glifów)
ASCII_GLYPHS = (
    "0123456789"
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "+-*=<>[]{}#$%&@:/|"
)
KATAKANA_GLYPHS = (
    "アイウエオカキクケコサシスセソタチツテト"
    "ナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
)
USE_KATAKANA = False  # True = dodaj katakanę (gdy font systemowy rysuje ją równomiernie)

# Parametry kolumn i smug / Stream layout and timing
COLUMN_GAP_FACTOR = 2.35
ROW_GAP_FACTOR = 1.04
MAX_COLUMNS = 96
MIN_TAIL = 8
MAX_TAIL = 24
SPEED_MIN = 3.2   # wiersze/s (dalsze kolumny)
SPEED_MAX = 11.5  # wiersze/s (bliższe kolumny)
MIN_COOLDOWN = 0.4
MAX_COOLDOWN = 3.8
TAIL_MUTATE_PROB = 0.055
TAIL_FALLOFF = 1.48

DEPTH_MIN = 0.42
DEPTH_LEVELS = 8
BRIGHTNESS_LEVELS = 40

PREWARM_STEPS = 420
PREWARM_DT = 0.05

# Napis z żywych znaków Matrix (opcjonalny, bez czarnej ramki)
SHOW_MATRIX_TITLE = True
MATRIX_TITLE_1 = "KAJOTTE STUDIO"
MATRIX_TITLE_2 = "SAKS BETA"
TITLE_MUTATE_PROB = 0.06
PULSE_INTERVAL_SEC = 5.5

BITMAP_FONT: dict[str, tuple[str, ...]] = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    "D": ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    "E": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    "I": (" ### ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "J": ("  ###", "   # ", "   # ", "   # ", "#  # ", "#  # ", " ##  "),
    "K": ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    "O": (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "S": (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    "T": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    "U": ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    " ": ("   ", "   ", "   ", "   ", "   ", "   ", "   "),
}


def _color_with_alpha(rgb: tuple[int, int, int], alpha: float) -> str:
    """Miesza kolor RGB z czystą czernią (#000000) w celu uzyskania efektu przezroczystości."""
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _build_body_lut(
    body_rgb: tuple[int, int, int],
    near_rgb: tuple[int, int, int],
) -> tuple[str, ...]:
    """Tworzy płynną paletę zanikania z delikatnym rozjaśnieniem przy samej główce."""
    lut: list[str] = []
    for i in range(BRIGHTNESS_LEVELS + 1):
        t = i / BRIGHTNESS_LEVELS
        mix = max(0.0, (t - 0.72) / 0.28) * 0.45
        r = (body_rgb[0] + (near_rgb[0] - body_rgb[0]) * mix) * t
        g = (body_rgb[1] + (near_rgb[1] - body_rgb[1]) * mix) * t
        b = (body_rgb[2] + (near_rgb[2] - body_rgb[2]) * mix) * t
        lut.append(
            f"#{int(round(r)):02x}{int(round(g)):02x}{int(round(b)):02x}"
        )
    return tuple(lut)


_PALETTE = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
DEPTH_VALUES: tuple[float, ...] = tuple(
    DEPTH_MIN + (1.0 - DEPTH_MIN) * (i / max(1, DEPTH_LEVELS - 1))
    for i in range(DEPTH_LEVELS)
)
HEAD_LUT: tuple[str, ...] = tuple(
    _color_with_alpha(_PALETTE["head"], d) for d in DEPTH_VALUES
)
NEAR_LUT: tuple[str, ...] = tuple(
    _color_with_alpha(_PALETTE["near"], d) for d in DEPTH_VALUES
)
BODY_LUT: tuple[str, ...] = _build_body_lut(_PALETTE["body"], _PALETTE["near"])
COL_TITLE_1 = _color_with_alpha(_PALETTE["near"], 0.92)
COL_TITLE_2 = _color_with_alpha(_PALETTE["body"], 0.85)
COL_TITLE_GLOW = _color_with_alpha(_PALETTE["head"], 1.0)
GLYPHS = ASCII_GLYPHS + KATAKANA_GLYPHS if USE_KATAKANA else ASCII_GLYPHS


def _color_for_age(age: int, tail_len: int, depth_idx: int) -> str:
    if age < 0 or age >= tail_len:
        return BG_COLOR
    if age == 0:
        return HEAD_LUT[depth_idx]
    if age == 1:
        return NEAR_LUT[depth_idx]
    fade = ((tail_len - age) / max(1, tail_len - 1)) ** TAIL_FALLOFF
    level = int(round(fade * DEPTH_VALUES[depth_idx] * BRIGHTNESS_LEVELS))
    if level <= 0:
        return BG_COLOR
    if level > BRIGHTNESS_LEVELS:
        level = BRIGHTNESS_LEVELS
    return BODY_LUT[level]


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


def _build_bitmap_points(text: str) -> tuple[list[tuple[int, int]], int, int]:
    """Zwraca listę aktywnych komórek (col, row) oraz wymiary siatki (cols, rows)."""
    points: list[tuple[int, int]] = []
    cursor_x = 0
    for idx, ch in enumerate(text.upper()):
        pattern = BITMAP_FONT.get(ch)
        if pattern is None:
            continue
        glyph_w = len(pattern[0])
        for row_idx, row_str in enumerate(pattern):
            for col_idx, mark in enumerate(row_str):
                if mark == "#":
                    points.append((cursor_x + col_idx, row_idx))
        cursor_x += glyph_w + (1 if idx < len(text) - 1 else 0)
    return points, cursor_x, 7


class _Slot:
    __slots__ = ("item_id", "row", "char", "last_color", "visible")

    def __init__(self) -> None:
        self.item_id = 0
        self.row = -999
        self.char = ""
        self.last_color = BG_COLOR
        self.visible = False


class _Stream:
    __slots__ = (
        "x",
        "active",
        "cooldown",
        "head_row",
        "accum",
        "speed",
        "tail_len",
        "depth_idx",
        "head_slot",
        "slots",
    )

    def __init__(self, x: float) -> None:
        self.x = x
        self.active = False
        self.cooldown = 0.0
        self.head_row = -1
        self.accum = 0.0
        self.speed = SPEED_MIN
        self.tail_len = MIN_TAIL
        self.depth_idx = 0
        self.head_slot = -1
        self.slots: list[_Slot] = [_Slot() for _ in range(MAX_TAIL)]


def _activate_stream(stream: _Stream) -> None:
    depth_idx = random.randrange(DEPTH_LEVELS)
    depth = DEPTH_VALUES[depth_idx]
    depth_t = (depth - DEPTH_MIN) / max(1e-6, 1.0 - DEPTH_MIN)
    base_speed = SPEED_MIN + (SPEED_MAX - SPEED_MIN) * depth_t

    stream.depth_idx = depth_idx
    stream.tail_len = random.randint(MIN_TAIL, MAX_TAIL)
    stream.speed = max(SPEED_MIN, base_speed * random.uniform(0.84, 1.16))
    stream.head_row = -1
    stream.accum = 0.0
    stream.cooldown = 0.0
    stream.active = True


def _step_stream_data(stream: _Stream, rows: int) -> None:
    """Symulacja stanu jednej kolumny bez wywołań Canvas (wstępne zapełnienie ekranu)."""
    if not stream.active:
        stream.cooldown -= PREWARM_DT
        if stream.cooldown <= 0.0:
            _activate_stream(stream)
        return

    stream.accum += stream.speed * PREWARM_DT
    while stream.accum >= 1.0:
        stream.accum -= 1.0
        stream.head_row += 1
        if 0 <= stream.head_row < rows:
            stream.head_slot = (stream.head_slot + 1) % MAX_TAIL
            slot = stream.slots[stream.head_slot]
            slot.row = stream.head_row
            slot.char = random.choice(GLYPHS)
            slot.visible = True

        for slot in stream.slots:
            if slot.visible:
                age = stream.head_row - slot.row
                if age >= stream.tail_len or slot.row >= rows:
                    slot.visible = False
                    slot.row = -999
                    slot.char = ""

        if stream.head_row - stream.tail_len >= rows:
            for slot in stream.slots:
                slot.visible = False
                slot.row = -999
                slot.char = ""
            stream.active = False
            stream.cooldown = random.uniform(MIN_COOLDOWN, MAX_COOLDOWN)
            break


def run_matrix_rain() -> None:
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

    mono_family = _pick_mono_font(root)

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    streams: list[_Stream] = []
    # Każdy element: [item_id, col_pos, base_color, flash_ticks]
    title_cells: list[list[object]] = []
    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "mouse_anchor": None,
        "sw": 0,
        "sh": 0,
        "rows": 40,
        "row_h": 24,
        "text_font": None,
        "title_font": None,
        "max_title_col": 1,
        "wave_active": False,
        "wave_pos": -2.0,
        "next_wave_at": time.monotonic() + 2.0,
    }

    def _rebuild_scene(sw: int, sh: int) -> None:
        canvas.delete("all")
        streams.clear()
        title_cells.clear()

        scale_text = max(0.78, min(1.35, sh / 1080.0))
        font_size = max(11, int(round(14 * scale_text)))
        text_font = tkfont.Font(
            root=root,
            family=mono_family,
            size=font_size,
            weight="bold",
        )
        state["text_font"] = text_font

        char_w = max(8, text_font.measure("M"))
        line_h = max(12, text_font.metrics("linespace"))
        raw_col_w = char_w * COLUMN_GAP_FACTOR
        row_h = max(14, int(round(line_h * ROW_GAP_FACTOR)))

        cols = max(16, int(sw // raw_col_w))
        if cols > MAX_COLUMNS:
            cols = MAX_COLUMNS
        col_w = sw / cols
        rows = max(8, int(sh // row_h))

        state["sw"] = sw
        state["sh"] = sh
        state["rows"] = rows
        state["row_h"] = row_h

        for col in range(cols):
            stream = _Stream((col + 0.5) * col_w)
            stream.active = False
            stream.cooldown = random.uniform(0.0, 5.5)
            streams.append(stream)

        # Wstępne rozproszenie kolumn w pamięci, żeby pierwsza klatka od razu żyła
        for _ in range(PREWARM_STEPS):
            for stream in streams:
                _step_stream_data(stream, rows)

        create_text = canvas.create_text
        for stream in streams:
            for slot in stream.slots:
                if slot.visible and 0 <= slot.row < rows:
                    age = stream.head_row - slot.row
                    color = _color_for_age(age, stream.tail_len, stream.depth_idx)
                    if color != BG_COLOR:
                        slot.last_color = color
                        slot.item_id = create_text(
                            stream.x,
                            slot.row * row_h,
                            text=slot.char,
                            font=text_font,
                            fill=color,
                            anchor="n",
                        )
                        continue
                slot.visible = False
                slot.row = -999
                slot.char = ""
                slot.last_color = BG_COLOR
                slot.item_id = create_text(
                    0,
                    -50,
                    text="",
                    font=text_font,
                    fill=BG_COLOR,
                    anchor="n",
                    state="hidden",
                )

        if SHOW_MATRIX_TITLE:
            pts1, w1, h1 = _build_bitmap_points(MATRIX_TITLE_1)
            pts2, w2, h2 = _build_bitmap_points(MATRIX_TITLE_2)
            cell_step = max(7, min(18, int((sw * 0.84) / max(w1, 1))))
            row_step = int(cell_step * 1.2)
            line_gap = int(row_step * 2.2)

            total_h = h1 * row_step + line_gap + h2 * row_step
            top_y = max(32, (sh - total_h) // 2 - int(row_step * 0.6))
            start_x1 = (sw - w1 * cell_step) // 2
            start_x2 = (sw - w2 * cell_step) // 2
            y2_top = top_y + h1 * row_step + line_gap

            title_font = tkfont.Font(
                root=root,
                family=mono_family,
                size=max(7, min(13, int(round(cell_step * 0.68)))),
                weight="bold",
            )
            state["title_font"] = title_font
            state["max_title_col"] = max(w1, w2)

            for cx, cy in pts1:
                px = start_x1 + cx * cell_step + cell_step * 0.5
                py = top_y + cy * row_step + row_step * 0.5
                item_id = create_text(
                    px,
                    py,
                    text=random.choice(GLYPHS),
                    font=title_font,
                    fill=COL_TITLE_1,
                )
                title_cells.append([item_id, cx, COL_TITLE_1, 0])

            col_shift2 = (w1 - w2) // 2
            for cx, cy in pts2:
                px = start_x2 + cx * cell_step + cell_step * 0.5
                py = y2_top + cy * row_step + row_step * 0.5
                item_id = create_text(
                    px,
                    py,
                    text=random.choice(GLYPHS),
                    font=title_font,
                    fill=COL_TITLE_2,
                )
                title_cells.append([item_id, cx + col_shift2, COL_TITLE_2, 0])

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

    def _animate_title(now_mono: float) -> None:
        if not title_cells:
            return
        itemconfigure = canvas.itemconfigure
        choice = random.choice
        rand = random.random

        if state["wave_active"]:
            wave_pos = float(state["wave_pos"]) + 1.65
            state["wave_pos"] = wave_pos
            band = 2.6
            for cell in title_cells:
                dist = float(cell[1]) - wave_pos
                if -band <= dist <= band:
                    itemconfigure(int(cell[0]), text=choice(GLYPHS), fill=COL_TITLE_GLOW)
                    cell[3] = 2
                elif int(cell[3]) > 0:
                    cell[3] = int(cell[3]) - 1
                    if cell[3] == 0:
                        itemconfigure(int(cell[0]), fill=str(cell[2]))
            if wave_pos > int(state["max_title_col"]) + 5:
                state["wave_active"] = False
                for cell in title_cells:
                    cell[3] = 0
                    itemconfigure(int(cell[0]), fill=str(cell[2]))
                state["next_wave_at"] = now_mono + PULSE_INTERVAL_SEC
        else:
            for cell in title_cells:
                if int(cell[3]) > 0:
                    cell[3] = int(cell[3]) - 1
                    if cell[3] == 0:
                        itemconfigure(int(cell[0]), fill=str(cell[2]))
                elif rand() < TITLE_MUTATE_PROB:
                    if rand() < 0.14:
                        cell[3] = 3
                        itemconfigure(int(cell[0]), text=choice(GLYPHS), fill=COL_TITLE_GLOW)
                    else:
                        itemconfigure(int(cell[0]), text=choice(GLYPHS))
            if now_mono >= float(state["next_wave_at"]):
                state["wave_active"] = True
                state["wave_pos"] = -2.0

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        dt = min(0.08, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        rows = int(state["rows"])
        row_h = int(state["row_h"])
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        choice = random.choice
        rand = random.random

        for stream in streams:
            if not stream.active:
                stream.cooldown -= dt
                if stream.cooldown <= 0.0:
                    _activate_stream(stream)
                continue

            stream.accum += stream.speed * dt
            if stream.accum < 1.0:
                continue

            while stream.accum >= 1.0:
                stream.accum -= 1.0
                stream.head_row += 1
                if 0 <= stream.head_row < rows:
                    stream.head_slot = (stream.head_slot + 1) % MAX_TAIL
                    slot = stream.slots[stream.head_slot]
                    slot.row = stream.head_row
                    slot.char = choice(GLYPHS)
                    head_col = HEAD_LUT[stream.depth_idx]
                    slot.last_color = head_col
                    coords(slot.item_id, stream.x, slot.row * row_h)
                    if slot.visible:
                        itemconfigure(slot.item_id, text=slot.char, fill=head_col)
                    else:
                        slot.visible = True
                        itemconfigure(
                            slot.item_id,
                            text=slot.char,
                            fill=head_col,
                            state="normal",
                        )

                if stream.head_row - stream.tail_len >= rows:
                    for slot in stream.slots:
                        if slot.visible:
                            slot.visible = False
                            slot.row = -999
                            slot.char = ""
                            slot.last_color = BG_COLOR
                            itemconfigure(slot.item_id, state="hidden")
                    stream.active = False
                    stream.cooldown = random.uniform(MIN_COOLDOWN, MAX_COOLDOWN)
                    break

            if not stream.active:
                continue

            tail_len = stream.tail_len
            depth_idx = stream.depth_idx
            head_row = stream.head_row
            for slot in stream.slots:
                if not slot.visible:
                    continue
                age = head_row - slot.row
                color = _color_for_age(age, tail_len, depth_idx)
                if color == BG_COLOR:
                    slot.visible = False
                    slot.row = -999
                    slot.char = ""
                    slot.last_color = BG_COLOR
                    itemconfigure(slot.item_id, state="hidden")
                    continue

                if age >= 1 and rand() < TAIL_MUTATE_PROB:
                    new_ch = choice(GLYPHS)
                    slot.char = new_ch
                    if color != slot.last_color:
                        slot.last_color = color
                        itemconfigure(slot.item_id, text=new_ch, fill=color)
                    else:
                        itemconfigure(slot.item_id, text=new_ch)
                elif color != slot.last_color:
                    slot.last_color = color
                    itemconfigure(slot.item_id, fill=color)

        _animate_title(now_mono)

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
    run_matrix_rain()