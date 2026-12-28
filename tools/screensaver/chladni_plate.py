#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# Licencja / License: GNU General Public License v3.0 (GPLv3)
# Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Wygaszacz ekranu: Płyta Chladniego
EN: Screensaver: Chladni Plate
"""

from __future__ import annotations

import locale
import math
import os
import platform
import random
import subprocess # nosec B404
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox

# =============================================================================
# KONFIGURACJA
# =============================================================================

LANGUAGE = "auto"  # "auto" | "pl" | "en"
PALETTE = "aqua"   # "aqua" | "swiss" | "amber"

# Elementy interfejsu i podpis
SHOW_TITLE_LABEL = True
SHOW_MODE_READOUT = True
SHOW_PROGRESS_BAR = True
SHOW_BRAND = True
BRAND_TEXT = "Kajotte Studio"
BRAND_ALPHA = 0.82
BRAND_LINE_ALPHA = 0.45

# Parametry fizyki i puli cząstek
PARTICLE_COUNT = 680        # Stała pula owali tworzonych jednorazowo
HOLD_SEC = 13.0             # Czas utrzymania jednego modu rezonansowego (s)
TRANSITION_SEC = 2.2        # Czas przejścia (morfowania) między modami (s)
STARTUP_SETTLE_SEC = 1.8    # Czas początkowego krystalizowania z chaosu (s)
FRAME_MS = 30               # Ok. 33 FPS — płynny ruch i niskie zużycie CPU
BASE_FREQ_HZ = 220.0        # Kalibracja orientacyjna: f ~ n^2 + m^2

# Sekwencja modów własnych kwadratowej płyty: (n, m, znak)
# Równanie: cos(n*pi*u)*cos(m*pi*v) + znak * cos(m*pi*u)*cos(n*pi*v) = 0, u=(x+1)/2
# Wybrane mody mają pełną symetrię 4-krotną (D4) i kontrastujące kształty.
MODES: tuple[tuple[int, int, int], ...] = (
    (1, 3, -1),  # ~220 Hz  — klasyczny krzyż z przekątnymi
    (2, 4,  1),  # ~440 Hz  — symetryczne płatki
    (3, 5, -1),  # ~748 Hz  — gwiazda rezonansowa
    (2, 4, -1),  # ~440 Hz  — ukośna krata diamentowa
    (1, 5,  1),  # ~572 Hz  — podwójny lotos akustyczny
    (4, 6, -1),  # ~1144 Hz — medalion siatkowy
    (2, 6, -1),  # ~880 Hz  — optyczna rozeta
    (4, 6,  1),  # ~1144 Hz — splot harmoniczny
)

# Geometria i anti-burn-in (pixel-shift)
PLATE_MAX_RATIO = 0.72
ENABLE_PIXEL_SHIFT = True
PIXEL_SHIFT_INTERVAL_SEC = 300
PIXEL_SHIFT_OFFSETS: tuple[tuple[int, int], ...] = (
    (0, 0),
    (3, 2),
    (-3, 2),
    (3, -2),
    (-3, -2),
)

# Warunki wyjścia z wygaszacza
EXIT_ON_MOUSE_MOVE = True
MOUSE_MOVE_THRESHOLD = 40
EXIT_GRACE_MS = 1000

# =============================================================================
# PALETY (spójne z aperture_iris.py — nocne, ciemne, bez ostrego neonu)
# =============================================================================

PALETTES: dict[str, dict[str, str]] = {
    "aqua": {
        "bg": "#000000",
        "plate": "#04080b",
        "frame": "#183742",
        "frame_inner": "#0f242b",
        "mount": "#2b5d6d",
        "tick": "#244e5c",
        "pin": "#3d8599",
        "pin_core": "#6fd1e0",
        "grain_lo": "#1b4452",
        "grain_hi": "#8ce2ef",
        "accent": "#52c4d6",
        "box_bg": "#030709",
        "box_border": "#1b3f4b",
        "text": "#8cc6d4",
        "text_muted": "#4b7b88",
        "brand": "#6ea8b8",
    },
    "swiss": {
        "bg": "#000000",
        "plate": "#060708",
        "frame": "#292d32",
        "frame_inner": "#181b1f",
        "mount": "#464c54",
        "tick": "#3a4046",
        "pin": "#5a6068",
        "pin_core": "#c43e38",
        "grain_lo": "#383c42",
        "grain_hi": "#d4d8de",
        "accent": "#c43e38",
        "box_bg": "#060708",
        "box_border": "#2c3036",
        "text": "#c4c8ce",
        "text_muted": "#6e747c",
        "brand": "#969ca4",
    },
    "amber": {
        "bg": "#000000",
        "plate": "#070503",
        "frame": "#362716",
        "frame_inner": "#21170c",
        "mount": "#5c4224",
        "tick": "#4c371f",
        "pin": "#7d5b32",
        "pin_core": "#e3a652",
        "grain_lo": "#4a3216",
        "grain_hi": "#ebba71",
        "accent": "#d99843",
        "box_bg": "#070503",
        "box_border": "#3b2a17",
        "text": "#d4a464",
        "text_muted": "#876336",
        "brand": "#ab8048",
    },
}

STRINGS: dict[str, dict[str, str]] = {
    "pl": {
        "window_title": "Płyta Chladniego",
        "plate_label": "PŁYTA CHLADNIEGO",
        "mode_prefix": "MOD",
        "session_title": "Brak aktywnej sesji",
        "session_msg": "Nie wykryto aktywnej sesji SAKS.\nCzy uruchomić ekran logowania?",
        "session_no_login": "Nie znaleziono pliku login.py w katalogu głównym SAKS.",
    },
    "en": {
        "window_title": "Chladni Plate",
        "plate_label": "CHLADNI PLATE",
        "mode_prefix": "MODE",
        "session_title": "No active session",
        "session_msg": "No active SAKS session detected.\nWould you like to open the login screen?",
        "session_no_login": "Could not find login.py in the SAKS root directory.",
    },
}

_PARENTS = Path(__file__).resolve().parents
BASE_DIR = _PARENTS[2] if len(_PARENTS) > 2 else _PARENTS[-1]


# =============================================================================
# FUNKCJE POMOCNICZE
# =============================================================================


def resolve_language() -> str:
    """Ustala język interfejsu (pl/en) z konfiguracji, zmiennej SAKS_LANG lub locale."""
    configured = LANGUAGE.strip().lower()
    if configured in ("pl", "en"):
        return configured

    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang.startswith("pl"):
        return "pl"
    if env_lang.startswith("en"):
        return "en"

    try:
        loc_info = locale.getlocale()
        loc_name = (loc_info[0] or "").lower() if loc_info else ""
    except (ValueError, TypeError):
        loc_name = ""

    return "pl" if loc_name.startswith("pl") else "en"


def mix_hex(color_a: str, color_b: str, ratio: float) -> str:
    """Liniowo miesza dwa kolory HEX (ratio=0 -> color_a, ratio=1 -> color_b)."""
    t = 0.0 if ratio < 0.0 else (1.0 if ratio > 1.0 else ratio)
    ha, hb = color_a.lstrip("#"), color_b.lstrip("#")
    ra, ga, ba = int(ha[0:2], 16), int(ha[2:4], 16), int(ha[4:6], 16)
    rb, gb, bb = int(hb[0:2], 16), int(hb[2:4], 16), int(hb[4:6], 16)
    r = int(round(ra + (rb - ra) * t))
    g = int(round(ga + (gb - ga) * t))
    b = int(round(ba + (bb - ba) * t))
    return f"#{r:02x}{g:02x}{b:02x}"


def pick_font_family(candidates: tuple[str, ...], fallback: str) -> str:
    """Wybiera pierwszą dostępną rodzinę fontów w systemie."""
    try:
        available = {name.lower(): name for name in tkfont.families()}
    except tk.TclError:
        return fallback
    for candidate in candidates:
        found = available.get(candidate.lower())
        if found:
            return found
    return fallback


def mode_frequency_hz(n: int, m: int) -> int:
    """Zwraca orientacyjną częstotliwość rezonansową (skalowanie n^2 + m^2)."""
    return int(round(BASE_FREQ_HZ * (n * n + m * m) / 10.0))


def format_mode_label(prefix: str, n: int, m: int, sign: int) -> str:
    """Formatuje opis modu z typograficznym znakiem minus (−)."""
    sign_char = "+" if sign >= 0 else "\u2212"
    return f"{prefix} ({n}, {m}) {sign_char}  \u00b7  ~{mode_frequency_hz(n, m)} Hz"


def smoothstep(t: float) -> float:
    """Płynna interpolacja sześcienna na przedziale [0, 1]."""
    x = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return x * x * (3.0 - 2.0 * x)


def check_session(lang: str) -> bool:
    """Weryfikuje obecność klucza SAKS_SESSION_KEY przed uruchomieniem wygaszacza."""
    if os.environ.get("SAKS_SESSION_KEY"):
        return True

    texts = STRINGS[lang]
    guard_root = tk.Tk()
    guard_root.withdraw()
    try:
        if platform.system() == "Windows":
            guard_root.attributes("-topmost", True)
        if messagebox.askyesno(texts["session_title"], texts["session_msg"], parent=guard_root):
            login_path = BASE_DIR / "login.py"
            if login_path.is_file():
                subprocess.Popen([sys.executable, str(login_path)], cwd=str(BASE_DIR)) # nosec B603
            else:
                messagebox.showerror(
                    texts["session_title"], texts["session_no_login"], parent=guard_root
                )
    finally:
        guard_root.destroy()
    return False


# =============================================================================
# APLIKACJA WYGASZACZA
# =============================================================================


class ChladniPlateScreensaver:
    """Pełnoekranowy wygaszacz Płyty Chladniego ze stałą pulą cząstek."""

    def __init__(self, root: tk.Tk, lang: str) -> None:
        self.root = root
        self.lang = lang
        self.texts = STRINGS[lang]
        self.palette = PALETTES.get(PALETTE.strip().lower(), PALETTES["aqua"])

        self.grain_tiers: tuple[str, ...] = tuple(
            mix_hex(self.palette["grain_lo"], self.palette["grain_hi"], t)
            for t in (0.00, 0.36, 0.72, 1.00)
        )
        self.brand_color = mix_hex(self.palette["bg"], self.palette["brand"], BRAND_ALPHA)
        self.brand_line_color = mix_hex(
            self.palette["bg"], self.palette["brand"], BRAND_LINE_ALPHA
        )

        # Stan cyklu życia i timerów
        self._closing = False
        self._after_id: str | None = None
        self._shift_after_id: str | None = None
        self._start_time = time.monotonic()
        self._start_mouse: tuple[int, int] | None = None

        # Anti-burn-in (pixel-shift)
        self._shift_index = 0
        self._shift_x = 0
        self._shift_y = 0

        # Geometria robocza
        self._width = 0
        self._height = 0
        self._cx = 0.0
        self._cy = 0.0
        self._half = 200.0
        self._grain_r = 1.6
        self._pin_r = 7.0
        self._prog_x1 = 0.0
        self._prog_x2 = 0.0
        self._prog_y = 0.0
        self._last_progress_px = -1
        self._last_pin_state = -1

        # Stan fizyczny i zróżnicowany połysk ziaren kwarcu
        self._rng = random.Random()
        self._count = max(120, int(PARTICLE_COUNT))
        self._xs: list[float] = [self._rng.uniform(-0.98, 0.98) for _ in range(self._count)]
        self._ys: list[float] = [self._rng.uniform(-0.98, 0.98) for _ in range(self._count)]
        self._tier_idx: list[int] = [0] * self._count
        self._grain_dim: list[int] = [
            0 if (r := self._rng.random()) < 0.58 else (1 if r < 0.88 else 2)
            for _ in range(self._count)
        ]

        # Sekwencja modów
        self._modes = MODES if MODES else ((1, 3, -1),)
        self._mode_idx = 0
        self._prev_mode = self._modes[0]
        self._curr_mode = self._modes[0]
        self._phase = "startup"  # "startup" | "hold" | "transition"
        self._phase_start = self._start_time
        self._displayed_mode_idx = -1

        # Fonty wieloplatformowe
        ui_family = pick_font_family(
            ("Segoe UI", "Helvetica Neue", "Helvetica", "DejaVu Sans", "Liberation Sans"),
            "Arial",
        )
        mono_family = pick_font_family(
            ("Consolas", "SF Mono", "DejaVu Sans Mono", "Liberation Mono"),
            "Courier",
        )
        self._title_font = tkfont.Font(root=root, family=ui_family, size=10)
        self._mono_font = tkfont.Font(root=root, family=mono_family, size=11)
        self._brand_font = tkfont.Font(root=root, family=ui_family, size=12)

        self._setup_window()

        self.canvas = tk.Canvas(
            self.root, bg=self.palette["bg"], highlightthickness=0, bd=0, cursor="none"
        )
        self.canvas.pack(fill="both", expand=True)

        self._create_canvas_items()
        self._bind_events()

        self.root.update_idletasks()
        try:
            self._start_mouse = self.root.winfo_pointerxy()
        except tk.TclError:
            self._start_mouse = None

        init_w = max(1, self.canvas.winfo_width() or self.root.winfo_screenwidth())
        init_h = max(1, self.canvas.winfo_height() or self.root.winfo_screenheight())
        self._apply_layout(init_w, init_h)
        self._update_mode_readout(force=True)

        if ENABLE_PIXEL_SHIFT and len(PIXEL_SHIFT_OFFSETS) > 1:
            self._schedule_pixel_shift()
        self._after_id = self.root.after(FRAME_MS, self._tick)

    def _setup_window(self) -> None:
        self.root.title(self.texts["window_title"])
        self.root.configure(bg=self.palette["bg"], cursor="none")
        try:
            self.root.attributes("-fullscreen", True)
        except tk.TclError:
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.geometry(f"{sw}x{sh}+0+0")
            self.root.overrideredirect(True)
        try:
            self.root.attributes("-topmost", True)
        except tk.TclError:
            pass
        self.root.focus_force()

    def _create_canvas_items(self) -> None:
        """Tworzy jednorazowo wszystkie obiekty płótna (brak delete/create w pętli)."""
        c, p = self.canvas, self.palette

        self._id_plate = c.create_rectangle(0, 0, 1, 1, fill=p["plate"], outline=p["frame"], width=1)
        self._id_frame_inner = c.create_rectangle(
            0, 0, 1, 1, fill="", outline=p["frame_inner"], width=1
        )
        self._tick_ids: list[int] = [
            c.create_line(0, 0, 0, 0, fill=p["tick"], width=1) for _ in range(4 * 9)
        ]
        self._mount_ids: list[int] = [
            c.create_line(0, 0, 0, 0, fill=p["mount"], width=1) for _ in range(8)
        ]

        base_fill = self.grain_tiers[0]
        self._grain_ids: list[int] = [
            c.create_oval(0, 0, 2, 2, fill=base_fill, outline="") for _ in range(self._count)
        ]

        self._id_pin_ring = c.create_oval(0, 0, 1, 1, fill="", outline=p["pin"], width=1)
        self._id_pin_core = c.create_oval(0, 0, 1, 1, fill=p["pin_core"], outline="")

        self._id_title: int | None = (
            c.create_text(
                0, 0, text=self.texts["plate_label"], fill=p["text_muted"],
                font=self._title_font, anchor="center",
            )
            if SHOW_TITLE_LABEL
            else None
        )

        self._id_box: int | None = None
        self._id_readout: int | None = None
        if SHOW_MODE_READOUT:
            self._id_box = c.create_rectangle(
                0, 0, 1, 1, fill=p["box_bg"], outline=p["box_border"], width=1
            )
            self._id_readout = c.create_text(
                0, 0, text="", fill=p["text"], font=self._mono_font, anchor="center"
            )

        self._id_prog_track: int | None = None
        self._id_prog_fill: int | None = None
        if SHOW_MODE_READOUT and SHOW_PROGRESS_BAR:
            self._id_prog_track = c.create_line(0, 0, 0, 0, fill=p["frame_inner"], width=1)
            self._id_prog_fill = c.create_line(0, 0, 0, 0, fill=p["accent"], width=1)

        self._id_brand: int | None = None
        self._id_brand_line: int | None = None
        if SHOW_BRAND:
            self._id_brand = c.create_text(
                0, 0, text=BRAND_TEXT, fill=self.brand_color,
                font=self._brand_font, anchor="center",
            )
            self._id_brand_line = c.create_line(
                0, 0, 0, 0, fill=self.brand_line_color, width=1
            )

    def _bind_events(self) -> None:
        self.root.bind("<Escape>", self._request_exit)
        self.root.bind("<Key>", self._request_exit)
        self.root.bind("<Button>", self._request_exit)
        self.root.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Configure>", self._on_configure)
        self.root.protocol("WM_DELETE_WINDOW", self._request_exit)

    def _on_configure(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._closing:
            return
        w, h = int(event.width), int(event.height)
        if w > 1 and h > 1 and (w != self._width or h != self._height):
            self._apply_layout(w, h)

    def _on_motion(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._closing or not EXIT_ON_MOUSE_MOVE:
            return
        if self._start_mouse is None:
            self._start_mouse = (event.x_root, event.y_root)
            return
        if (time.monotonic() - self._start_time) * 1000.0 < EXIT_GRACE_MS:
            return
        if math.hypot(event.x_root - self._start_mouse[0], event.y_root - self._start_mouse[1]) >= MOUSE_MOVE_THRESHOLD:
            self._request_exit()

    def _schedule_pixel_shift(self) -> None:
        if self._closing:
            return
        interval_ms = max(1000, int(PIXEL_SHIFT_INTERVAL_SEC * 1000))
        self._shift_after_id = self.root.after(interval_ms, self._apply_pixel_shift)

    def _apply_pixel_shift(self) -> None:
        self._shift_after_id = None
        if self._closing:
            return
        self._shift_index = (self._shift_index + 1) % len(PIXEL_SHIFT_OFFSETS)
        self._shift_x, self._shift_y = PIXEL_SHIFT_OFFSETS[self._shift_index]
        if self._width > 0 and self._height > 0:
            self._apply_layout(self._width, self._height)
        self._schedule_pixel_shift()

    def _apply_layout(self, width: int, height: int) -> None:
        """Przelicza bezpieczne proporcje i pozycjonuje wszystkie elementy statyczne."""
        self._width, self._height = width, height
        min_dim = min(width, height)

        max_sx = max(abs(ox) for ox, _ in PIXEL_SHIFT_OFFSETS) if ENABLE_PIXEL_SHIFT else 0
        max_sy = max(abs(oy) for _, oy in PIXEL_SHIFT_OFFSETS) if ENABLE_PIXEL_SHIFT else 0

        title_px = max(10, min(14, int(round(min_dim * 0.014))))
        mono_px = max(11, min(15, int(round(min_dim * 0.015))))
        brand_px = max(11, min(17, int(round(min_dim * 0.0165))))
        self._title_font.configure(size=-title_px)
        self._mono_font.configure(size=-mono_px)
        self._brand_font.configure(size=-brand_px)

        side_margin = max(24, int(round(width * 0.04)))
        title_gap = max(12, int(round(height * 0.022)))
        top_reserve = max(20, int(round(height * 0.035)))
        if SHOW_TITLE_LABEL:
            top_reserve = max(top_reserve, 18 + title_px + title_gap)

        plate_gap = max(14, int(round(height * 0.024)))
        box_h = max(24, min(38, int(round(height * 0.036)))) if SHOW_MODE_READOUT else 0
        bottom_pad = max(16, int(round(height * 0.024)))
        brand_block = (brand_px + 14 + bottom_pad) if SHOW_BRAND else bottom_pad
        mid_gap = max(14, int(round(height * 0.024))) if (SHOW_MODE_READOUT and SHOW_BRAND) else 0
        readout_block = (plate_gap + box_h + 6) if SHOW_MODE_READOUT else 0
        bottom_reserve = readout_block + mid_gap + brand_block

        avail_w = max(140, width - 2 * side_margin - 2 * max_sx)
        avail_h = max(140, height - top_reserve - bottom_reserve - 2 * max_sy)
        side = max(140, min(avail_w, avail_h, int(round(min_dim * PLATE_MAX_RATIO))))
        half = side / 2.0

        cx = width / 2.0 + self._shift_x
        cy = ((top_reserve + max_sy) + (height - bottom_reserve - max_sy)) / 2.0 + self._shift_y

        self._cx, self._cy, self._half = cx, cy, half
        self._grain_r = max(1.2, min(3.2, side * 0.0023))
        self._pin_r = max(5.0, min(11.0, side * 0.011))
        core_r = max(1.8, min(3.4, self._pin_r * 0.34))

        c = self.canvas
        x1, y1, x2, y2 = cx - half, cy - half, cx + half, cy + half
        inset = max(7.0, min(14.0, side * 0.018))

        c.coords(self._id_plate, x1, y1, x2, y2)
        c.coords(self._id_frame_inner, x1 + inset, y1 + inset, x2 - inset, y2 - inset)

        tick_len = max(4.0, min(9.0, side * 0.011))
        idx = 0
        for step in range(1, 10):
            frac = step / 10.0
            tx, ty = x1 + side * frac, y1 + side * frac
            length = tick_len * (1.45 if step == 5 else 0.72)
            c.coords(self._tick_ids[idx], tx, y1, tx, y1 + length)
            c.coords(self._tick_ids[idx + 1], tx, y2 - length, tx, y2)
            c.coords(self._tick_ids[idx + 2], x1, ty, x1 + length, ty)
            c.coords(self._tick_ids[idx + 3], x2 - length, ty, x2, ty)
            idx += 4

        gap_m = 4.0
        arm = max(10.0, min(20.0, side * 0.025))
        mx1, my1, mx2, my2 = x1 - gap_m, y1 - gap_m, x2 + gap_m, y2 + gap_m
        mounts = (
            (mx1, my1, mx1 + arm, my1), (mx1, my1, mx1, my1 + arm),
            (mx2, my1, mx2 - arm, my1), (mx2, my1, mx2, my1 + arm),
            (mx1, my2, mx1 + arm, my2), (mx1, my2, mx1, my2 - arm),
            (mx2, my2, mx2 - arm, my2), (mx2, my2, mx2, my2 - arm),
        )
        for mid, coords in zip(self._mount_ids, mounts):
            c.coords(mid, *coords)

        c.coords(self._id_pin_ring, cx - self._pin_r, cy - self._pin_r, cx + self._pin_r, cy + self._pin_r)
        c.coords(self._id_pin_core, cx - core_r, cy - core_r, cx + core_r, cy + core_r)
        self._last_pin_state = -1

        if self._id_title is not None:
            c.coords(self._id_title, cx, y1 - title_gap)

        if self._id_box is not None and self._id_readout is not None:
            max_text_w = max(
                self._mono_font.measure(format_mode_label(self.texts["mode_prefix"], n, m, s))
                for n, m, s in self._modes
            )
            box_w = max_text_w + max(28, int(round(mono_px * 2.2)))
            bx1, bx2 = cx - box_w / 2.0, cx + box_w / 2.0
            by1, by2 = y2 + plate_gap, y2 + plate_gap + box_h
            c.coords(self._id_box, bx1, by1, bx2, by2)
            c.coords(self._id_readout, cx, (by1 + by2) / 2.0)

            if self._id_prog_track is not None and self._id_prog_fill is not None:
                self._prog_x1, self._prog_x2, self._prog_y = bx1, bx2, by2 + 5.0
                c.coords(self._id_prog_track, bx1, self._prog_y, bx2, self._prog_y)
                self._last_progress_px = -1

        if self._id_brand is not None and self._id_brand_line is not None:
            bx = width / 2.0 + self._shift_x
            by = height - bottom_pad - brand_px * 0.5 - 6.0 + self._shift_y
            c.coords(self._id_brand, bx, by)
            line_half = max(36.0, self._brand_font.measure(BRAND_TEXT) * 0.56)
            line_y = by + brand_px * 0.5 + 5.0
            c.coords(self._id_brand_line, bx - line_half, line_y, bx + line_half, line_y)

        self._sync_grain_coords()

    def _sync_grain_coords(self) -> None:
        c = self.canvas
        cx, cy = self._cx, self._cy
        scale, r = self._half * 0.96, self._grain_r
        xs, ys, ids = self._xs, self._ys, self._grain_ids
        for i in range(self._count):
            px, py = cx + xs[i] * scale, cy + ys[i] * scale
            c.coords(ids[i], px - r, py - r, px + r, py + r)

    def _update_mode_readout(self, force: bool = False) -> None:
        if self._id_readout is None or (not force and self._displayed_mode_idx == self._mode_idx):
            return
        self._displayed_mode_idx = self._mode_idx
        n, m, sign = self._curr_mode
        self.canvas.itemconfigure(
            self._id_readout, text=format_mode_label(self.texts["mode_prefix"], n, m, sign)
        )

    def _step_physics(self, blend: float, excitation: float, vib_base: float) -> None:
        """Opadanie po gradiencie energii z = 0 z drganiem zależnym od amplitudy |z|."""
        pi_half = 0.5 * math.pi
        sin, cos, rnd = math.sin, math.cos, self._rng.random

        n1, m1, s1 = self._prev_mode
        n2, m2, s2 = self._curr_mode
        pn1, pm1 = n1 * pi_half, m1 * pi_half
        pn2, pm2 = n2 * pi_half, m2 * pi_half

        use_blend = blend < 0.999 and self._prev_mode != self._curr_mode
        inv_b = 1.0 - blend

        xs, ys = self._xs, self._ys
        tiers, dims = self._tier_idx, self._grain_dim
        grain_ids, tier_colors = self._grain_ids, self.grain_tiers
        c = self.canvas

        cx, cy = self._cx, self._cy
        scale, r = self._half * 0.96, self._grain_r
        descent_gain = 0.24 + 0.16 * (1.0 - excitation * 0.65)
        vib_amp = vib_base + 0.075 * excitation
        max_step = 0.056

        for i in range(self._count):
            x, y = xs[i], ys[i]
            u, v = x + 1.0, y + 1.0

            un2, vn2, um2, vm2 = pn2 * u, pn2 * v, pm2 * u, pm2 * v
            c_un2, c_vm2, c_um2, c_vn2 = cos(un2), cos(vm2), cos(um2), cos(vn2)
            z = c_un2 * c_vm2 + s2 * c_um2 * c_vn2
            gx = -pn2 * sin(un2) * c_vm2 - s2 * pm2 * sin(um2) * c_vn2
            gy = -pm2 * c_un2 * sin(vm2) - s2 * pn2 * c_um2 * sin(vn2)

            if use_blend:
                un1, vn1, um1, vm1 = pn1 * u, pn1 * v, pm1 * u, pm1 * v
                c_un1, c_vm1, c_um1, c_vn1 = cos(un1), cos(vm1), cos(um1), cos(vn1)
                z1 = c_un1 * c_vm1 + s1 * c_um1 * c_vn1
                gx1 = -pn1 * sin(un1) * c_vm1 - s1 * pm1 * sin(um1) * c_vn1
                gy1 = -pm1 * c_un1 * sin(vm1) - s1 * pn1 * c_um1 * sin(vn1)
                z = inv_b * z1 + blend * z
                gx = inv_b * gx1 + blend * gx
                gy = inv_b * gy1 + blend * gy

            factor = -descent_gain * z / (gx * gx + gy * gy + 0.16)
            abs_z = abs(z)
            jitter = vib_amp * (abs_z + 0.04)
            dx = factor * gx + (rnd() - 0.5) * jitter
            dy = factor * gy + (rnd() - 0.5) * jitter

            dist_sq = dx * dx + dy * dy
            if dist_sq > max_step * max_step:
                inv_d = max_step / math.sqrt(dist_sq)
                dx *= inv_d
                dy *= inv_d

            nx, ny = x + dx, y + dy
            if nx > 0.985:
                nx = 0.985 - rnd() * 0.015
            elif nx < -0.985:
                nx = -0.985 + rnd() * 0.015
            if ny > 0.985:
                ny = 0.985 - rnd() * 0.015
            elif ny < -0.985:
                ny = -0.985 + rnd() * 0.015

            xs[i], ys[i] = nx, ny
            px, py = cx + nx * scale, cy + ny * scale
            c.coords(grain_ids[i], px - r, py - r, px + r, py + r)

            # 4 dyskretne stopnie jasności z drobną różnicą połysku między ziarnami
            if abs_z < 0.045:
                base_tier = 3
            elif abs_z < 0.145:
                base_tier = 2
            elif abs_z < 0.34:
                base_tier = 1
            else:
                base_tier = 0
            new_tier = base_tier - dims[i]
            if new_tier < 0:
                new_tier = 0
            if new_tier != tiers[i]:
                tiers[i] = new_tier
                c.itemconfigure(grain_ids[i], fill=tier_colors[new_tier])

    def _update_visual_indicators(self, progress: float, excitation: float) -> None:
        c = self.canvas
        pin_state = int(round(excitation * 20))
        if pin_state != self._last_pin_state:
            self._last_pin_state = pin_state
            pr = self._pin_r * (1.0 + 0.55 * excitation)
            c.coords(self._id_pin_ring, self._cx - pr, self._cy - pr, self._cx + pr, self._cy + pr)
            c.itemconfigure(
                self._id_pin_ring, outline=mix_hex(self.palette["pin"], self.palette["accent"], excitation)
            )

        if self._id_prog_fill is not None:
            span = max(0.0, self._prog_x2 - self._prog_x1)
            fill_w = int(round(span * max(0.0, min(1.0, progress))))
            if fill_w != self._last_progress_px:
                self._last_progress_px = fill_w
                c.coords(
                    self._id_prog_fill,
                    self._prog_x1, self._prog_y, self._prog_x1 + fill_w, self._prog_y,
                )

    def _tick(self) -> None:
        self._after_id = None
        if self._closing:
            return

        now = time.monotonic()
        elapsed = now - self._phase_start

        if self._phase == "startup":
            t = min(1.0, elapsed / max(0.2, STARTUP_SETTLE_SEC))
            exc = math.sin(math.pi * (1.0 - t) * 0.5)
            blend, vib, progress = 1.0, 0.004, 0.0
            if t >= 1.0:
                self._phase, self._phase_start = "hold", now
        elif self._phase == "hold":
            t = min(1.0, elapsed / max(1.0, HOLD_SEC))
            exc, blend, vib, progress = 0.0, 1.0, 0.0028, t
            if t >= 1.0:
                self._prev_mode = self._curr_mode
                self._mode_idx = (self._mode_idx + 1) % len(self._modes)
                self._curr_mode = self._modes[self._mode_idx]
                self._phase, self._phase_start = "transition", now
                self._update_mode_readout()
        else:
            t = min(1.0, elapsed / max(0.3, TRANSITION_SEC))
            blend, exc, vib, progress = smoothstep(t), math.sin(math.pi * t), 0.0045, 0.0
            if t >= 1.0:
                self._prev_mode = self._curr_mode
                self._phase, self._phase_start = "hold", now

        try:
            self._step_physics(blend, exc, vib)
            self._update_visual_indicators(progress, exc)
        except tk.TclError:
            return

        if not self._closing:
            self._after_id = self.root.after(FRAME_MS, self._tick)

    def _request_exit(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        if self._closing:
            return
        self._closing = True
        for attr in ("_after_id", "_shift_after_id"):
            aid = getattr(self, attr)
            if aid is not None:
                try:
                    self.root.after_cancel(aid)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        try:
            self.root.destroy()
        except tk.TclError:
            pass


# =============================================================================
# PUNKT WEJŚCIA
# =============================================================================


def main() -> None:
    lang = resolve_language()
    if not check_session(lang):
        return
    root = tk.Tk()
    ChladniPlateScreensaver(root, lang)
    root.mainloop()


if __name__ == "__main__":
    main()