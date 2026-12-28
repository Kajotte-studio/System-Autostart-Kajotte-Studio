#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Conway's Game of Life Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Gra w życie Conwaya — organiczna, bioluminescencyjna symulacja z miękką poświatą.
EN: Conway's Game of Life screensaver — organic bioluminescent simulation with soft halos.
"""

from __future__ import annotations

from collections import deque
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
FRAME_MS = 24                # ~42 FPS — aksamitny rozkwit, fale i wygasanie śladów
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Warstwy wizualne / Visual layers (możesz dowolnie włączać/wyłączać)
SHOW_HALOS = True            # miękka optyczna poświata wokół żywych i gasnących komórek
SHOW_SPECULAR = True         # świetliste jądro wewnątrz komórki (efekt 3D sfery)
SHOW_LINKS = True            # delikatne włókna łączące sąsiadujące żywe komórki
SHOW_RIPPLES = True          # subtelny pierścień rozchodzący się przy narodzinach

# Wybór palety: "aqua" (Kajotte Studio) | "phosphor" (szmaragd) | "amber" (bursztyn/miedź) | "mono" (gwiezdny pył)
THEME = "aqua"
BG_COLOR = "#000000"

# Wielotonowe palety barwne — przechodzą płynnie między sąsiednimi odcieniami (głębia zamiast płaskiego koloru)
THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "flash": (230, 253, 248),    # perłowo-miętowy rozbłysk narodzin
        "young": (70, 232, 194),     # żywa aqua (Kajotte Studio)
        "mid": (36, 156, 212),       # krystaliczny cyjan-błękit
        "mature": (24, 92, 148),     # głęboki szafir
        "fade": (18, 62, 104),       # wyciszony ślad zmierzchu
        "halo": (12, 58, 70),        # miękka morska poświata
        "link": (34, 134, 158),      # włókna łączące sąsiadów
        "ripple": (104, 242, 214),   # pierścień narodzin
        "brand": (118, 236, 214),
    },
    "phosphor": {
        "flash": (236, 255, 224),
        "young": (98, 234, 128),
        "mid": (36, 174, 124),
        "mature": (20, 96, 78),
        "fade": (14, 58, 52),
        "halo": (12, 56, 40),
        "link": (32, 128, 86),
        "ripple": (118, 244, 148),
        "brand": (124, 236, 146),
    },
    "amber": {
        "flash": (255, 242, 206),
        "young": (246, 180, 70),
        "mid": (220, 108, 40),
        "mature": (136, 46, 34),
        "fade": (78, 24, 22),
        "halo": (68, 28, 16),
        "link": (146, 72, 34),
        "ripple": (252, 196, 98),
        "brand": (246, 184, 88),
    },
    "mono": {
        "flash": (244, 247, 255),
        "young": (184, 200, 220),
        "mid": (110, 132, 162),
        "mature": (52, 70, 98),
        "fade": (28, 38, 56),
        "halo": (28, 40, 56),
        "link": (74, 96, 124),
        "ripple": (196, 212, 232),
        "brand": (204, 216, 232),
    },
}

# Parametry siatki i symulacji / Grid and simulation tuning
CELL_SIZE_BASE = 26          # odstęp między środkami komórek (px dla 1080p) — dużo przestrzeni i gładkie sfery
MAX_CELLS = 3600             # limit siatki na ekranach 4K
BODY_RADIUS_RATIO = 0.305    # promień żywej sfery jako część pitch (~16 px średnicy na 1080p)
CORE_RADIUS_RATIO = 0.135    # promień jasnego jądra (~7 px średnicy)
HALO_RADIUS_RATIO = 0.78     # promień miękkiej poświaty (~40 px średnicy)
BREATHE_AMP = 0.055          # subtelne organiczne „oddychanie” dojrzałych komórek
BREATHE_SPEED = 1.65         # prędkość oddechu (rad/s)

GENERATION_SEC = 0.28        # czas trwania jednego pokolenia
BIRTH_FLASH_SEC = 0.56       # czas rozkwitu i błysku nowo narodzonej komórki
RIPPLE_SEC = 0.68            # czas rozchodzenia się fali narodzin
TRAIL_FADE_SEC = 1.95        # czas miękkiego zaniku i kurczenia martwej komórki
PREWARM_GENS = 6             # wstępne pokolenia w pamięci (żywy ekran od 1. klatki)

# Limity stałych pul obiektów Canvas (zero tworzenia/usuwania w trakcie animacji)
MAX_CELL_SLOTS = 1200        # maksymalna liczba jednocześnie widocznych sfer (żywe + gasnące)
MAX_ORTHO_LINKS = 520        # maksymalna liczba mostków pion/poziom
MAX_DIAG_LINKS = 520         # maksymalna liczba cienkich włókien skośnych
MAX_RIPPLES = 120            # maksymalna liczba jednoczesnych fal narodzin

# Automatyczne podtrzymywanie życia / Quiet ecosystem reseeding
AUTO_RESEED = True
STAGNANT_HISTORY_LEN = 24
STAGNANT_LIMIT_GENS = 18
PERIODIC_SEED_GENS = 140

# Rozdzielczość palet LUT / Color LUT resolution
AGE_STEPS = 48
FLASH_LEVELS = 24
FADE_LEVELS = 48
HALO_LEVELS = 32
LINK_LEVELS = 24
RIPPLE_LEVELS = 24
BRIGHTNESS_LEVELS = 64

# Animowany znak wodny Kajotte Studio (rytm spójny z rain_ripples.py)
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "bottom"    # "bottom" | "roam" (zmiana narożnika) | "center"
BRAND_ALPHA = 0.58
BRAND_LINE_ALPHA = 0.30
BRAND_INIT_DELAY_SEC = 1.6
BRAND_FADE_IN_SEC = 2.6
BRAND_HOLD_SEC = 4.2
BRAND_FADE_OUT_SEC = 3.2
BRAND_HIDDEN_SEC = 5.5

Pattern = tuple[tuple[int, int], ...]


def _make_pulsar() -> Pattern:
    pts: set[tuple[int, int]] = set()
    bands = (0, 5, 7, 12)
    spans = (2, 3, 4, 8, 9, 10)
    for r in bands:
        for c in spans:
            pts.add((c, r))
            pts.add((r, c))
    return tuple(pts)


PATTERNS: dict[str, Pattern] = {
    "glider": ((1, 0), (2, 1), (0, 2), (1, 2), (2, 2)),
    "lwss": (
        (1, 0), (4, 0),
        (0, 1),
        (0, 2), (4, 2),
        (0, 3), (1, 3), (2, 3), (3, 3),
    ),
    "r_pentomino": ((1, 0), (2, 0), (0, 1), (1, 1), (1, 2)),
    "acorn": ((1, 0), (3, 1), (0, 2), (1, 2), (4, 2), (5, 2), (6, 2)),
    "diehard": ((6, 0), (0, 1), (1, 1), (1, 2), (5, 2), (6, 2), (7, 2)),
    "pentadecathlon": tuple((i, 0) for i in range(10)),
    "pulsar": _make_pulsar(),
    "gosper_gun": (
        (24, 0),
        (22, 1), (24, 1),
        (12, 2), (13, 2), (20, 2), (21, 2), (34, 2), (35, 2),
        (11, 3), (15, 3), (20, 3), (21, 3), (34, 3), (35, 3),
        (0, 4), (1, 4), (10, 4), (16, 4), (20, 4), (21, 4),
        (0, 5), (1, 5), (10, 5), (14, 5), (16, 5), (17, 5), (22, 5), (24, 5),
        (10, 6), (16, 6), (24, 6),
        (11, 7), (15, 7),
        (12, 8), (13, 8),
    ),
}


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


def _blend_rgb_tuple(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, amount))
    return (
        max(0, min(255, int(round(bg[0] + (fg[0] - bg[0]) * t)))),
        max(0, min(255, int(round(bg[1] + (fg[1] - bg[1]) * t)))),
        max(0, min(255, int(round(bg[2] + (fg[2] - bg[2]) * t)))),
    )


def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _blend_rgb(
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    amount: float,
) -> str:
    return _rgb_hex(_blend_rgb_tuple(fg, bg, amount))


def _multi_gradient(
    stops: tuple[tuple[int, int, int], ...],
    t: float,
) -> str:
    tc = max(0.0, min(1.0, t))
    seg = tc * (len(stops) - 1)
    idx = min(len(stops) - 2, int(seg))
    return _blend_rgb(stops[idx + 1], stops[idx], seg - idx)


def _ease_out_back(t: float) -> float:
    """Łagodny rozkwit komórki przy narodzinach (minimalne, szlachetne przeregulowanie ~10%)."""
    s = 1.25
    p = max(0.0, min(1.0, t)) - 1.0
    return 1.0 + (s + 1.0) * (p ** 3) + s * (p ** 2)


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["aqua"])

ALIVE_LUT: tuple[str, ...] = tuple(
    BG_COLOR
    if i == 0
    else _multi_gradient(
        (_PAL["young"], _PAL["mid"], _PAL["mature"]),
        ((i - 1) / max(1, AGE_STEPS - 1)) ** 0.72,
    )
    for i in range(AGE_STEPS + 1)
)
FLASH_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["flash"], _PAL["young"], i / max(1, FLASH_LEVELS))
    for i in range(FLASH_LEVELS + 1)
)
CORE_ALIVE_LUT: tuple[str, ...] = tuple(
    BG_COLOR
    if i == 0
    else _blend_rgb(
        _PAL["flash"],
        _PAL["mid"],
        0.86 - 0.50 * (((i - 1) / max(1, AGE_STEPS - 1)) ** 0.65),
    )
    for i in range(AGE_STEPS + 1)
)
CORE_FLASH_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["flash"], _PAL["young"], 0.65 + 0.35 * (i / max(1, FLASH_LEVELS)))
    for i in range(FLASH_LEVELS + 1)
)
FADE_LUT: tuple[str, ...] = tuple(
    _multi_gradient(
        (_BG_RGB, _PAL["fade"], _PAL["mid"]),
        (i / max(1, FADE_LEVELS)) ** 1.15,
    )
    for i in range(FADE_LEVELS + 1)
)
HALO_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["halo"], _BG_RGB, (i / max(1, HALO_LEVELS)) ** 1.10)
    for i in range(HALO_LEVELS + 1)
)
LINK_ORTHO_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["young"], _blend_rgb_tuple(_PAL["link"], _BG_RGB, 0.72), (i / max(1, LINK_LEVELS)) ** 1.15)
    for i in range(LINK_LEVELS + 1)
)
LINK_DIAG_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["mid"], _blend_rgb_tuple(_PAL["link"], _BG_RGB, 0.42), (i / max(1, LINK_LEVELS)) ** 1.2)
    for i in range(LINK_LEVELS + 1)
)
RIPPLE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["ripple"], _BG_RGB, (i / max(1, RIPPLE_LEVELS)) ** 1.25)
    for i in range(RIPPLE_LEVELS + 1)
)
BRAND_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)
BRAND_LINE_LUT: tuple[str, ...] = tuple(
    _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_LINE_ALPHA * (i / BRIGHTNESS_LEVELS))
    for i in range(BRIGHTNESS_LEVELS + 1)
)

_FADE_IN_SEC = max(0.0, BRAND_FADE_IN_SEC)
_HOLD_SEC = max(0.0, BRAND_HOLD_SEC)
_FADE_OUT_SEC = max(0.0, BRAND_FADE_OUT_SEC)
_HIDDEN_SEC = max(0.0, BRAND_HIDDEN_SEC)
BRAND_CYCLE_SEC = _FADE_IN_SEC + _HOLD_SEC + _FADE_OUT_SEC + _HIDDEN_SEC


def _brand_intensity(t: float) -> float:
    """Oblicza płynną jasność znaku wodnego w cyklu wejście -> pauza -> zejście -> cisza."""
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


def _transform_pattern(
    pattern: Pattern,
    rot: int = 0,
    flip_x: bool = False,
) -> tuple[Pattern, int, int]:
    pts = [(-x if flip_x else x, y) for x, y in pattern]
    for _ in range(rot & 3):
        pts = [(-y, x) for x, y in pts]
    min_x = min(x for x, _ in pts)
    min_y = min(y for _, y in pts)
    shifted = tuple((x - min_x, y - min_y) for x, y in pts)
    width = max(x for x, _ in shifted) + 1
    height = max(y for _, y in shifted) + 1
    return shifted, width, height


def _build_neighbors(cols: int, rows: int) -> list[tuple[int, ...]]:
    neighbors: list[tuple[int, ...]] = []
    for r in range(rows):
        ru = ((r - 1) % rows) * cols
        rm = r * cols
        rd = ((r + 1) % rows) * cols
        for c in range(cols):
            cl = (c - 1) % cols
            cr = (c + 1) % cols
            neighbors.append(
                (
                    ru + cl, ru + c, ru + cr,
                    rm + cl,          rm + cr,
                    rd + cl, rd + c, rd + cr,
                )
            )
    return neighbors


def run_game_of_life() -> None:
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

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    init_brand_t = -max(0.0, BRAND_INIT_DELAY_SEC) if BRAND_CYCLE_SEC > 0.0 else 0.0

    # Geometria siatki i stan symulacji
    neighbors: list[tuple[int, ...]] = []
    cell_cx: list[float] = []
    cell_cy: list[float] = []
    cell_phase: list[float] = []
    ages: list[int] = []
    flashes: list[float] = []
    glows: list[float] = []
    alive: set[int] = set()
    active_cells: set[int] = set()
    history_hashes: deque[int] = deque(maxlen=STAGNANT_HISTORY_LEN)

    # Pule obiektów Canvas (tworzone raz na rozdzielczość — stała kolejność warstw Z!)
    halo_ids: list[int] = []
    body_ids: list[int] = []
    core_ids: list[int] = []
    free_slots: list[int] = []
    cell_slot: dict[int, int] = {}

    slot_body_col: list[str] = [""] * MAX_CELL_SLOTS
    slot_body_rk: list[int] = [-1] * MAX_CELL_SLOTS
    slot_core_col: list[str] = [""] * MAX_CELL_SLOTS
    slot_core_rk: list[int] = [-1] * MAX_CELL_SLOTS
    slot_halo_col: list[str] = [""] * MAX_CELL_SLOTS
    slot_halo_rk: list[int] = [-1] * MAX_CELL_SLOTS
    slot_core_vis: list[bool] = [False] * MAX_CELL_SLOTS
    slot_halo_vis: list[bool] = [False] * MAX_CELL_SLOTS

    link_ortho_ids: list[int] = []
    link_ortho_pairs: list[tuple[int, int]] = []
    link_ortho_col: list[str] = [""] * MAX_ORTHO_LINKS
    link_ortho_count = 0

    link_diag_ids: list[int] = []
    link_diag_pairs: list[tuple[int, int]] = []
    link_diag_col: list[str] = [""] * MAX_DIAG_LINKS
    link_diag_count = 0

    # Pierścienie fal narodzin
    ripple_ids: list[int] = []
    ripple_cx: list[float] = [0.0] * MAX_RIPPLES
    ripple_cy: list[float] = [0.0] * MAX_RIPPLES
    ripple_t: list[float] = [0.0] * MAX_RIPPLES
    ripple_active: list[bool] = [False] * MAX_RIPPLES
    ripple_last_rk: list[int] = [-1] * MAX_RIPPLES
    ripple_last_col: list[str] = [""] * MAX_RIPPLES
    ripple_cursor = 0

    state: dict[str, object] = {
        "closed": False,
        "ready": False,
        "job": None,
        "start_time": time.monotonic(),
        "last_mono": time.monotonic(),
        "anim_t": 0.0,
        "frame_idx": 0,
        "mouse_anchor": None,
        "sw": 0.0,
        "sh": 0.0,
        "cols": 0,
        "rows": 0,
        "total": 0,
        "pitch": 26.0,
        "body_r": 8.0,
        "core_r": 3.5,
        "halo_r": 20.0,
        "gen_accum": 0.0,
        "stagnant_gens": 0,
        "gens_since_seed": 0,
        "thin_width": 1,
        "brand_id": None,
        "brand_shadow_id": None,
        "brand_line_id": None,
        "brand_text_w": 120.0,
        "brand_text_h": 22.0,
        "brand_scale": 1.0,
        "brand_pos_idx": 0,
        "brand_t": init_brand_t,
        "brand_visible": False,
        "brand_last_level": -1,
    }

    def _acquire_slot(idx: int) -> int | None:
        slot = cell_slot.get(idx)
        if slot is not None:
            return slot
        if not free_slots:
            return None
        slot = free_slots.pop()
        cell_slot[idx] = slot
        slot_body_col[slot] = ""
        slot_body_rk[slot] = -1
        slot_core_col[slot] = ""
        slot_core_rk[slot] = -1
        slot_halo_col[slot] = ""
        slot_halo_rk[slot] = -1
        slot_core_vis[slot] = False
        slot_halo_vis[slot] = False
        return slot

    def _release_slot(idx: int) -> None:
        slot = cell_slot.pop(idx, None)
        if slot is None:
            return
        canvas.itemconfigure(body_ids[slot], state="hidden")
        if SHOW_HALOS and slot_halo_vis[slot]:
            canvas.itemconfigure(halo_ids[slot], state="hidden")
            slot_halo_vis[slot] = False
        if SHOW_SPECULAR and slot_core_vis[slot]:
            canvas.itemconfigure(core_ids[slot], state="hidden")
            slot_core_vis[slot] = False
        free_slots.append(slot)

    def _spawn_ripple(idx: int) -> None:
        nonlocal ripple_cursor
        if not SHOW_RIPPLES or not ripple_ids:
            return
        slot = ripple_cursor
        ripple_cursor = (ripple_cursor + 1) % MAX_RIPPLES
        ripple_cx[slot] = cell_cx[idx]
        ripple_cy[slot] = cell_cy[idx]
        ripple_t[slot] = 0.0
        ripple_active[slot] = True
        ripple_last_rk[slot] = -1
        ripple_last_col[slot] = ""

    def _rebuild_links() -> None:
        nonlocal link_ortho_count, link_diag_count
        if not SHOW_LINKS:
            return
        cols = int(state["cols"])
        rows = int(state["rows"])
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        new_ortho: list[tuple[int, int]] = []
        new_diag: list[tuple[int, int]] = []

        # Łączymy tylko sąsiednie komórki w obrębie ekranu (bez zawijania przez krawędź)
        for idx in alive:
            r, c = divmod(idx, cols)
            if c + 1 < cols and (idx + 1) in alive:
                new_ortho.append((idx, idx + 1))
            if r + 1 < rows:
                down = idx + cols
                if down in alive:
                    new_ortho.append((idx, down))
                if c + 1 < cols and (down + 1) in alive:
                    new_diag.append((idx, down + 1))
                if c > 0 and (down - 1) in alive:
                    new_diag.append((idx, down - 1))

        # Mostki ortogonalne
        n_o = min(len(new_ortho), MAX_ORTHO_LINKS)
        link_ortho_pairs.clear()
        for i in range(n_o):
            a, b = new_ortho[i]
            link_ortho_pairs.append((a, b))
            coords(link_ortho_ids[i], cell_cx[a], cell_cy[a], cell_cx[b], cell_cy[b])
            if i >= link_ortho_count:
                itemconfigure(link_ortho_ids[i], state="normal")
            link_ortho_col[i] = ""
        for i in range(n_o, link_ortho_count):
            itemconfigure(link_ortho_ids[i], state="hidden")
        link_ortho_count = n_o

        # Cienkie włókna skośne
        n_d = min(len(new_diag), MAX_DIAG_LINKS)
        link_diag_pairs.clear()
        for i in range(n_d):
            a, b = new_diag[i]
            link_diag_pairs.append((a, b))
            coords(link_diag_ids[i], cell_cx[a], cell_cy[a], cell_cx[b], cell_cy[b])
            if i >= link_diag_count:
                itemconfigure(link_diag_ids[i], state="normal")
            link_diag_col[i] = ""
        for i in range(n_d, link_diag_count):
            itemconfigure(link_diag_ids[i], state="hidden")
        link_diag_count = n_d

    def _update_link_colors() -> None:
        if not SHOW_LINKS:
            return
        itemconfigure = canvas.itemconfigure
        age_denom = max(1, AGE_STEPS - 1)

        for i in range(link_ortho_count):
            a, b = link_ortho_pairs[i]
            fl = max(flashes[a], flashes[b])
            if fl > 0.0:
                lvl = min(LINK_LEVELS, max(0, int(round((0.55 + 0.45 * fl) * LINK_LEVELS))))
            else:
                youngest = min(ages[a], ages[b])
                age_t = (max(1, youngest) - 1) / age_denom
                lvl = min(LINK_LEVELS, max(0, int(round((1.0 - age_t) * 0.58 * LINK_LEVELS))))
            col = LINK_ORTHO_LUT[lvl]
            if col != link_ortho_col[i]:
                link_ortho_col[i] = col
                itemconfigure(link_ortho_ids[i], fill=col)

        for i in range(link_diag_count):
            a, b = link_diag_pairs[i]
            fl = max(flashes[a], flashes[b])
            if fl > 0.0:
                lvl = min(LINK_LEVELS, max(0, int(round((0.45 + 0.55 * fl) * LINK_LEVELS))))
            else:
                youngest = min(ages[a], ages[b])
                age_t = (max(1, youngest) - 1) / age_denom
                lvl = min(LINK_LEVELS, max(0, int(round((1.0 - age_t) * 0.46 * LINK_LEVELS))))
            col = LINK_DIAG_LUT[lvl]
            if col != link_diag_col[i]:
                link_diag_col[i] = col
                itemconfigure(link_diag_ids[i], fill=col)

    def _find_quiet_spot(pw: int, ph: int, tries: int = 12) -> tuple[int, int]:
        cols = int(state["cols"])
        rows = int(state["rows"])
        best_ox = random.randrange(cols)
        best_oy = random.randrange(rows)
        best_hits = 10**9
        pad = 2

        for _ in range(tries):
            ox = random.randrange(cols)
            oy = random.randrange(rows)
            hits = 0
            for dy in range(-pad, ph + pad):
                row_off = ((oy + dy) % rows) * cols
                for dx in range(-pad, pw + pad):
                    if (row_off + ((ox + dx) % cols)) in alive:
                        hits += 1
                        if hits >= best_hits:
                            break
                if hits >= best_hits:
                    break
            if hits < best_hits:
                best_hits = hits
                best_ox = ox
                best_oy = oy
                if hits == 0:
                    break
        return best_ox, best_oy

    def _stamp_pattern(
        name: str,
        ox: int | None = None,
        oy: int | None = None,
        rot: int | None = None,
        flip_x: bool | None = None,
        with_flash: bool = True,
    ) -> None:
        cols = int(state["cols"])
        rows = int(state["rows"])
        raw = PATTERNS[name]
        if rot is None:
            rot = 0 if name == "gosper_gun" else random.randrange(4)
        if flip_x is None:
            flip_x = random.random() < 0.5
        pts, pw, ph = _transform_pattern(raw, rot=rot, flip_x=flip_x)
        if pw >= cols or ph >= rows:
            return

        if ox is None or oy is None:
            ox, oy = _find_quiet_spot(pw, ph)

        fl_val = 1.0 if with_flash else 0.0
        for px, py in pts:
            idx = ((oy + py) % rows) * cols + ((ox + px) % cols)
            alive.add(idx)
            active_cells.add(idx)
            ages[idx] = 1
            flashes[idx] = fl_val
            glows[idx] = 0.0
            if with_flash and random.random() < 0.65:
                _spawn_ripple(idx)

    def _seed_initial_ecosystem() -> None:
        cols = int(state["cols"])
        rows = int(state["rows"])

        if cols >= 54 and rows >= 28 and random.random() < 0.55:
            gx = random.randint(2, max(2, cols - 40))
            gy = random.randint(2, max(2, rows - 16))
            _stamp_pattern("gosper_gun", ox=gx, oy=gy, rot=0, with_flash=False)
            _stamp_pattern("pulsar", with_flash=False)
            _stamp_pattern("lwss", with_flash=False)
            for _ in range(2):
                _stamp_pattern("glider", with_flash=False)
        else:
            _stamp_pattern("r_pentomino", with_flash=False)
            _stamp_pattern("acorn", with_flash=False)
            if cols >= 26 and rows >= 20:
                _stamp_pattern("pulsar", with_flash=False)
            if cols >= 24 and rows >= 14:
                _stamp_pattern("pentadecathlon", with_flash=False)
            for _ in range(2):
                _stamp_pattern("lwss", with_flash=False)
            for _ in range(4):
                _stamp_pattern("glider", with_flash=False)

    def _inject_quiet_pattern() -> None:
        cols = int(state["cols"])
        rows = int(state["rows"])
        pool = ["glider", "lwss", "r_pentomino", "acorn", "diehard"]
        weights = [0.28, 0.24, 0.22, 0.16, 0.10]
        if cols >= 26 and rows >= 20:
            pool.extend(("pulsar", "pentadecathlon"))
            weights.extend((0.12, 0.10))
        choice = random.choices(pool, weights=weights, k=1)[0]
        _stamp_pattern(choice, with_flash=True)
        state["gens_since_seed"] = 0
        state["stagnant_gens"] = 0

    def _step_life(record_fade: bool = True) -> None:
        total = int(state["total"])
        if total <= 0:
            return

        counts: dict[int, int] = {}
        for idx in alive:
            for nb in neighbors[idx]:
                counts[nb] = counts.get(nb, 0) + 1

        new_alive: set[int] = set()
        for idx, cnt in counts.items():
            if cnt == 3 or (cnt == 2 and idx in alive):
                new_alive.add(idx)

        died = alive - new_alive
        born = new_alive - alive
        survived = alive & new_alive

        age_denom = max(1, AGE_STEPS - 1)
        for idx in survived:
            if ages[idx] < AGE_STEPS:
                ages[idx] += 1

        ripple_budget = max(1, min(14, len(born)))
        ripple_emitted = 0
        for idx in born:
            ages[idx] = 1
            flashes[idx] = 1.0 if record_fade else 0.0
            glows[idx] = 0.0
            active_cells.add(idx)
            if record_fade and ripple_emitted < ripple_budget and (len(born) <= 18 or random.random() < 0.35):
                _spawn_ripple(idx)
                ripple_emitted += 1

        for idx in died:
            prev_age = ages[idx]
            ages[idx] = 0
            flashes[idx] = 0.0
            if record_fade:
                age_t = (max(1, prev_age) - 1) / age_denom
                glows[idx] = 0.80 - 0.22 * age_t
                active_cells.add(idx)
            else:
                glows[idx] = 0.48
                active_cells.add(idx)

        alive.clear()
        alive.update(new_alive)

        if not record_fade:
            return

        gens_since = int(state["gens_since_seed"]) + 1
        state["gens_since_seed"] = gens_since

        if AUTO_RESEED:
            live_count = len(alive)
            min_alive = max(12, int(total * 0.015))
            max_alive = int(total * 0.38)

            if live_count < min_alive:
                _inject_quiet_pattern()
                _inject_quiet_pattern()
                history_hashes.clear()
            else:
                sig = hash(frozenset(alive))
                if sig in history_hashes:
                    stagnant = int(state["stagnant_gens"]) + 1
                    state["stagnant_gens"] = stagnant
                    if stagnant >= STAGNANT_LIMIT_GENS and live_count < max_alive:
                        _inject_quiet_pattern()
                        history_hashes.clear()
                else:
                    state["stagnant_gens"] = 0
                    history_hashes.append(sig)

                if gens_since >= PERIODIC_SEED_GENS and live_count < int(total * 0.16):
                    _stamp_pattern(
                        "lwss" if random.random() < 0.5 else "glider",
                        with_flash=True,
                    )
                    state["gens_since_seed"] = 0

        _rebuild_links()

    def _render_cells(dt: float, anim_t: float, update_colors: bool) -> None:
        if not active_cells:
            return

        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        base_r = float(state["body_r"])
        core_r = float(state["core_r"])
        halo_r = float(state["halo_r"])
        fade_step = dt / max(0.05, TRAIL_FADE_SEC)
        flash_step = dt / max(0.05, BIRTH_FLASH_SEC)
        sin = math.sin
        finished: list[int] = []

        for idx in active_cells:
            cx = cell_cx[idx]
            cy = cell_cy[idx]

            if idx in alive:
                slot = _acquire_slot(idx)
                if slot is None:
                    continue
                was_hidden = slot_body_rk[slot] < 0
                fl = flashes[idx]

                if fl > 0.0:
                    bloom = 0.24 + 0.76 * _ease_out_back(1.0 - fl)
                    br = max(1.6, base_r * bloom)
                    hr = max(3.5, halo_r * (0.45 + 0.65 * bloom))
                    cr = max(1.0, core_r * (0.55 + 0.65 * bloom))
                    next_fl = fl - flash_step
                    flashes[idx] = next_fl if next_fl > 0.0 else 0.0

                    f_lvl = min(FLASH_LEVELS, max(0, int(round(fl * FLASH_LEVELS))))
                    b_col = FLASH_LUT[f_lvl]
                    c_col = CORE_FLASH_LUT[f_lvl]
                    h_lvl = min(HALO_LEVELS, max(1, int(round((0.58 + 0.42 * fl) * HALO_LEVELS))))
                    h_col = HALO_LUT[h_lvl]
                else:
                    pulse = 1.0 + BREATHE_AMP * sin(anim_t * BREATHE_SPEED + cell_phase[idx])
                    age_idx = max(1, min(AGE_STEPS, ages[idx]))
                    age_t = (age_idx - 1) / max(1, AGE_STEPS - 1)
                    size_mul = (1.0 - 0.14 * age_t) * pulse
                    br = max(1.6, base_r * size_mul)
                    hr = max(3.5, halo_r * (0.94 - 0.22 * age_t) * pulse)
                    cr = max(1.0, core_r * (1.0 - 0.28 * age_t) * pulse)

                    b_col = ALIVE_LUT[age_idx]
                    c_col = CORE_ALIVE_LUT[age_idx]
                    h_lvl = min(HALO_LEVELS, max(1, int(round((0.68 - 0.36 * age_t) * HALO_LEVELS))))
                    h_col = HALO_LUT[h_lvl]

                if SHOW_HALOS:
                    h_rk = int(round(hr))
                    if (not slot_halo_vis[slot] or update_colors) and h_rk != slot_halo_rk[slot]:
                        slot_halo_rk[slot] = h_rk
                        coords(halo_ids[slot], cx - hr, cy - hr, cx + hr, cy + hr)
                    if not slot_halo_vis[slot]:
                        slot_halo_vis[slot] = True
                        slot_halo_col[slot] = h_col
                        itemconfigure(halo_ids[slot], fill=h_col, state="normal")
                    elif update_colors and h_col != slot_halo_col[slot]:
                        slot_halo_col[slot] = h_col
                        itemconfigure(halo_ids[slot], fill=h_col)

                b_rk = int(round(br * 2.0))
                if b_rk != slot_body_rk[slot]:
                    slot_body_rk[slot] = b_rk
                    coords(body_ids[slot], cx - br, cy - br, cx + br, cy + br)
                if was_hidden:
                    slot_body_col[slot] = b_col
                    itemconfigure(body_ids[slot], fill=b_col, state="normal")
                elif update_colors and b_col != slot_body_col[slot]:
                    slot_body_col[slot] = b_col
                    itemconfigure(body_ids[slot], fill=b_col)

                if SHOW_SPECULAR:
                    c_rk = int(round(cr * 2.0))
                    if c_rk != slot_core_rk[slot]:
                        slot_core_rk[slot] = c_rk
                        coords(core_ids[slot], cx - cr, cy - cr, cx + cr, cy + cr)
                    if not slot_core_vis[slot]:
                        slot_core_vis[slot] = True
                        slot_core_col[slot] = c_col
                        itemconfigure(core_ids[slot], fill=c_col, state="normal")
                    elif update_colors and c_col != slot_core_col[slot]:
                        slot_core_col[slot] = c_col
                        itemconfigure(core_ids[slot], fill=c_col)
            else:
                g = glows[idx]
                if g <= 0.0:
                    finished.append(idx)
                    continue
                next_g = g - fade_step
                glows[idx] = next_g if next_g > 0.0 else 0.0

                f_lvl = min(FADE_LEVELS, int(round(g * FADE_LEVELS)))
                if f_lvl <= 0:
                    glows[idx] = 0.0
                    finished.append(idx)
                    continue

                slot = _acquire_slot(idx)
                if slot is None:
                    finished.append(idx)
                    continue
                was_hidden = slot_body_rk[slot] < 0

                shrink = 0.16 + 0.72 * (g ** 0.76)
                br = max(1.0, base_r * shrink)
                b_col = FADE_LUT[f_lvl]

                if SHOW_HALOS:
                    if g > 0.12:
                        hr = max(2.5, halo_r * (0.28 + 0.56 * g))
                        h_lvl = min(HALO_LEVELS, max(1, int(round(g * 0.44 * HALO_LEVELS))))
                        h_col = HALO_LUT[h_lvl]
                        h_rk = int(round(hr))
                        if (not slot_halo_vis[slot] or update_colors) and h_rk != slot_halo_rk[slot]:
                            slot_halo_rk[slot] = h_rk
                            coords(halo_ids[slot], cx - hr, cy - hr, cx + hr, cy + hr)
                        if not slot_halo_vis[slot]:
                            slot_halo_vis[slot] = True
                            slot_halo_col[slot] = h_col
                            itemconfigure(halo_ids[slot], fill=h_col, state="normal")
                        elif update_colors and h_col != slot_halo_col[slot]:
                            slot_halo_col[slot] = h_col
                            itemconfigure(halo_ids[slot], fill=h_col)
                    elif slot_halo_vis[slot]:
                        slot_halo_vis[slot] = False
                        itemconfigure(halo_ids[slot], state="hidden")

                b_rk = int(round(br * 2.0))
                if b_rk != slot_body_rk[slot]:
                    slot_body_rk[slot] = b_rk
                    coords(body_ids[slot], cx - br, cy - br, cx + br, cy + br)
                if was_hidden:
                    slot_body_col[slot] = b_col
                    itemconfigure(body_ids[slot], fill=b_col, state="normal")
                elif update_colors and b_col != slot_body_col[slot]:
                    slot_body_col[slot] = b_col
                    itemconfigure(body_ids[slot], fill=b_col)

                if SHOW_SPECULAR and slot_core_vis[slot]:
                    if g < 0.58:
                        slot_core_vis[slot] = False
                        itemconfigure(core_ids[slot], state="hidden")
                    elif update_colors:
                        cr = max(0.9, core_r * (g - 0.50) * 1.45)
                        c_rk = int(round(cr * 2.0))
                        if c_rk != slot_core_rk[slot]:
                            slot_core_rk[slot] = c_rk
                            coords(core_ids[slot], cx - cr, cy - cr, cx + cr, cy + cr)
                        c_col = FADE_LUT[min(FADE_LEVELS, f_lvl + 8)]
                        if c_col != slot_core_col[slot]:
                            slot_core_col[slot] = c_col
                            itemconfigure(core_ids[slot], fill=c_col)

        for idx in finished:
            active_cells.discard(idx)
            _release_slot(idx)

    def _render_ripples(dt: float) -> None:
        if not SHOW_RIPPLES or not ripple_ids:
            return
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure
        r_start = float(state["body_r"]) * 0.85
        r_end = float(state["pitch"]) * 1.08
        inv_dur = 1.0 / max(0.1, RIPPLE_SEC)

        for i in range(MAX_RIPPLES):
            if not ripple_active[i]:
                continue
            nt = ripple_t[i] + dt
            ripple_t[i] = nt
            p = nt * inv_dur
            if p >= 1.0:
                ripple_active[i] = False
                itemconfigure(ripple_ids[i], state="hidden")
                continue

            ease = 1.0 - (1.0 - p) ** 2.4
            rr = r_start + (r_end - r_start) * ease
            rk = int(round(rr * 2.0))
            if rk != ripple_last_rk[i]:
                cx = ripple_cx[i]
                cy = ripple_cy[i]
                ripple_last_rk[i] = rk
                coords(ripple_ids[i], cx - rr, cy - rr, cx + rr, cy + rr)

            lvl = min(RIPPLE_LEVELS, max(0, int(round((1.0 - p) * RIPPLE_LEVELS))))
            col = RIPPLE_LUT[lvl]
            was_hidden = ripple_last_col[i] == ""
            if was_hidden:
                ripple_last_col[i] = col
                itemconfigure(ripple_ids[i], outline=col, state="normal")
            elif col != ripple_last_col[i]:
                ripple_last_col[i] = col
                itemconfigure(ripple_ids[i], outline=col)

    def _pick_next_brand_pos() -> None:
        prev = int(state["brand_pos_idx"])
        choices = [i for i in range(5) if i != prev]
        state["brand_pos_idx"] = random.choice(choices)

    def _position_brand() -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        sw = float(state["sw"])
        sh = float(state["sh"])
        half_w = float(state["brand_text_w"]) * 0.5
        text_h = float(state["brand_text_h"])
        scale_text = float(state["brand_scale"])
        margin_x = max(36.0, sw * 0.055)
        margin_y = max(34.0, sh * 0.065)

        pos_mode = BRAND_POSITION.strip().lower()
        if pos_mode == "center":
            bx, by = sw * 0.5, sh * 0.5
        elif pos_mode == "roam":
            spots = (
                (sw * 0.5, sh - margin_y),
                (margin_x + half_w, sh - margin_y),
                (sw - margin_x - half_w, sh - margin_y),
                (margin_x + half_w, margin_y),
                (sw - margin_x - half_w, margin_y),
            )
            bx, by = spots[int(state["brand_pos_idx"]) % len(spots)]
        else:
            bx, by = sw * 0.5, sh - margin_y

        sh_off = max(1.0, round(scale_text))
        shadow_id = state.get("brand_shadow_id")
        if shadow_id is not None:
            canvas.coords(int(shadow_id), bx + sh_off, by + sh_off)
        canvas.coords(int(brand_id), bx, by)
        line_id = state.get("brand_line_id")
        if line_id is not None:
            line_half_w = max(24.0, half_w * 0.84)
            line_y = by + text_h * 0.5 + max(4.0, 5.0 * scale_text)
            canvas.coords(
                int(line_id),
                bx - line_half_w,
                line_y,
                bx + line_half_w,
                line_y,
            )

    def _render_brand(brand_t: float) -> None:
        brand_id = state.get("brand_id")
        if brand_id is None:
            return
        level = max(0, min(BRIGHTNESS_LEVELS, int(round(_brand_intensity(brand_t) * BRIGHTNESS_LEVELS))))
        if level == int(state["brand_last_level"]):
            return
        state["brand_last_level"] = level

        shadow_id = state.get("brand_shadow_id")
        line_id = state.get("brand_line_id")
        if level == 0:
            if state["brand_visible"]:
                state["brand_visible"] = False
                canvas.itemconfigure(int(brand_id), state="hidden")
                if shadow_id is not None:
                    canvas.itemconfigure(int(shadow_id), state="hidden")
                if line_id is not None:
                    canvas.itemconfigure(int(line_id), state="hidden")
            return

        col_text = BRAND_LUT[level]
        col_line = BRAND_LINE_LUT[level]
        if not state["brand_visible"]:
            state["brand_visible"] = True
            if shadow_id is not None:
                canvas.itemconfigure(int(shadow_id), state="normal")
            canvas.itemconfigure(int(brand_id), fill=col_text, state="normal")
            if line_id is not None:
                canvas.itemconfigure(int(line_id), fill=col_line, state="normal")
        else:
            canvas.itemconfigure(int(brand_id), fill=col_text)
            if line_id is not None:
                canvas.itemconfigure(int(line_id), fill=col_line)

    def _rebuild_scene(sw: float, sh: float) -> None:
        nonlocal link_ortho_count, link_diag_count, ripple_cursor
        canvas.delete("all")
        alive.clear()
        active_cells.clear()
        cell_slot.clear()
        history_hashes.clear()
        halo_ids.clear()
        body_ids.clear()
        core_ids.clear()
        link_ortho_ids.clear()
        link_ortho_pairs.clear()
        link_diag_ids.clear()
        link_diag_pairs.clear()
        ripple_ids.clear()
        link_ortho_count = 0
        link_diag_count = 0
        ripple_cursor = 0

        for i in range(MAX_RIPPLES):
            ripple_active[i] = False
            ripple_last_rk[i] = -1
            ripple_last_col[i] = ""

        geom_scale = max(0.72, min(2.0, sh / 1080.0))
        brand_scale = max(0.80, min(1.34, sh / 1080.0))
        thin_w = 1 if sh <= 1440.0 else 2
        ortho_w = 2 if sh <= 1440.0 else 3

        pitch = float(max(18, int(round(CELL_SIZE_BASE * geom_scale))))
        while (int(sw // pitch) * int(sh // pitch)) > MAX_CELLS:
            pitch += 2.0

        cols = max(24, int(sw // pitch))
        rows = max(16, int(sh // pitch))
        total = cols * rows
        ox = (sw - cols * pitch) * 0.5
        oy = (sh - rows * pitch) * 0.5

        body_r = max(3.2, pitch * BODY_RADIUS_RATIO)
        core_r = max(1.4, pitch * CORE_RADIUS_RATIO)
        halo_r = max(7.0, pitch * HALO_RADIUS_RATIO)

        state.update(
            sw=sw,
            sh=sh,
            cols=cols,
            rows=rows,
            total=total,
            pitch=pitch,
            body_r=body_r,
            core_r=core_r,
            halo_r=halo_r,
            brand_scale=brand_scale,
            thin_width=thin_w,
            gen_accum=0.0,
            frame_idx=0,
            stagnant_gens=0,
            gens_since_seed=0,
            brand_visible=False,
            brand_last_level=-1,
        )

        neighbors.clear()
        neighbors.extend(_build_neighbors(cols, rows))

        cell_cx.clear()
        cell_cy.clear()
        cell_phase.clear()
        for r in range(rows):
            cy = oy + (r + 0.5) * pitch
            for c in range(cols):
                cell_cx.append(ox + (c + 0.5) * pitch)
                cell_cy.append(cy)
                cell_phase.append((r * 0.47 + c * 0.63) % math.tau)

        ages[:] = [0] * total
        flashes[:] = [0.0] * total
        glows[:] = [0.0] * total

        create_oval = canvas.create_oval
        create_line = canvas.create_line

        if SHOW_HALOS:
            for _ in range(MAX_CELL_SLOTS):
                halo_ids.append(create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden"))

        if SHOW_LINKS:
            for _ in range(MAX_DIAG_LINKS):
                link_diag_ids.append(
                    create_line(0, 0, 1, 0, fill=BG_COLOR, width=thin_w, capstyle=tk.ROUND, state="hidden")
                )
            for _ in range(MAX_ORTHO_LINKS):
                link_ortho_ids.append(
                    create_line(0, 0, 1, 0, fill=BG_COLOR, width=ortho_w, capstyle=tk.ROUND, state="hidden")
                )

        if SHOW_RIPPLES:
            for _ in range(MAX_RIPPLES):
                ripple_ids.append(create_oval(0, 0, 1, 1, fill="", outline=BG_COLOR, width=thin_w, state="hidden"))

        for _ in range(MAX_CELL_SLOTS):
            body_ids.append(create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden"))

        if SHOW_SPECULAR:
            for _ in range(MAX_CELL_SLOTS):
                core_ids.append(create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="", state="hidden"))

        free_slots[:] = list(range(MAX_CELL_SLOTS - 1, -1, -1))

        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(12, int(round(16 * brand_scale))),
                weight="normal",
            )
            state["brand_text_w"] = max(48.0, float(brand_font.measure(BRAND_TEXT)))
            state["brand_text_h"] = max(14.0, float(brand_font.metrics("linespace")))
            state["brand_shadow_id"] = canvas.create_text(
                0, 0,
                text=BRAND_TEXT,
                font=brand_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            state["brand_id"] = canvas.create_text(
                0, 0,
                text=BRAND_TEXT,
                font=brand_font,
                fill=BG_COLOR,
                anchor="center",
                state="hidden",
            )
            if SHOW_BRAND_LINE:
                state["brand_line_id"] = create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=thin_w,
                    capstyle=tk.ROUND,
                    state="hidden",
                )
            else:
                state["brand_line_id"] = None
            _position_brand()
            _render_brand(float(state["brand_t"]))
        else:
            state["brand_id"] = None
            state["brand_shadow_id"] = None
            state["brand_line_id"] = None

        _seed_initial_ecosystem()
        for _ in range(PREWARM_GENS):
            _step_life(record_fade=False)
        _rebuild_links()
        _update_link_colors()
        _render_cells(0.0, float(state["anim_t"]), update_colors=True)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _rebuild_scene(sw, sh)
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
        if abs(w - float(state["sw"])) < 6.0 and abs(h - float(state["sh"])) < 6.0:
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

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        dt = min(0.06, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        anim_t = float(state["anim_t"]) + dt
        state["anim_t"] = anim_t
        f_idx = int(state["frame_idx"])
        state["frame_idx"] = f_idx + 1
        do_colors = (f_idx % 2) == 0

        gen_accum = float(state["gen_accum"]) + dt
        if gen_accum > GENERATION_SEC * 2.0:
            gen_accum = GENERATION_SEC
        stepped = False
        while gen_accum >= GENERATION_SEC:
            gen_accum -= GENERATION_SEC
            _step_life(record_fade=True)
            stepped = True
        state["gen_accum"] = gen_accum

        if do_colors or stepped:
            _update_link_colors()
        _render_cells(dt, anim_t, update_colors=(do_colors or stepped))
        _render_ripples(dt)

        if SHOW_BRAND:
            brand_t = float(state["brand_t"]) + dt
            if BRAND_CYCLE_SEC > 0.0 and brand_t >= BRAND_CYCLE_SEC:
                brand_t %= BRAND_CYCLE_SEC
                if BRAND_POSITION.strip().lower() == "roam":
                    _pick_next_brand_pos()
                    _position_brand()
            state["brand_t"] = brand_t
            _render_brand(brand_t)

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
    run_game_of_life()