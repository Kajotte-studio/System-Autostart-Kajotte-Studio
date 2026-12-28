#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ---------------------
# (PL)
# SAKS Beta — Dyfuzja reakcyjna (wektorowe wzory Turinga, model Gray-Scott)
# Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
# Projekt: System Autostart Kajotte Studio (SAKS Beta)
# Ścieżka: tools/screensaver/reaction_diffusion.py
# Licencja: GNU General Public License v3.0 (GPLv3)

# Minimalistyczny wygaszacz ekranu renderujący poziomice pola reakcji-dyfuzji
# jako natywne, gładkie krzywe wektorowe (Marching Squares + splajny) w czystym
# Pythonie i tkinter (zero zewnętrznych zależności, brak pikselozy na 1080p/4K).
# --------------------------------------------------------------------------------
# (EN)
# SAKS Beta — Reaction Diffusion (vector Turing patterns, Gray-Scott model)
# Author: Kajotte Studio
# Project: System Autostart Kajotte Studio (SAKS Beta)
# Path: tools/screensaver/reaction_diffusion.py
# License: GNU General Public License v3.0 (GPLv3)

# Minimalist screensaver rendering reaction-diffusion field contours as native,
# smooth vector curves (Marching Squares + splines) in pure Python and tkinter
# (zero external dependencies, crisp rendering on 1080p/4K displays).
# --------------------------------------------------------------------------------
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
"""
PL: Dyfuzja reakcyjna (wektorowe wzory Turinga, model Gray-Scott)
EN: Reaction Diffusion (vector Turing patterns, Gray-Scott model)
"""

from __future__ import annotations

import argparse
import math
import os
import random
import sys
import time
import tkinter as tk


# ---------------------------------------------------------------------------
# Konfiguracja domyślna
# ---------------------------------------------------------------------------

THEME = "aqua"                  # Dostępne: "aqua", "swiss", "amber"
THEME_ORDER = ("aqua", "swiss", "amber")

SIM_W = 80                      # Rozdzielczość siatki PDE (wyjście: wektor 1:1)
SIM_H = 45
STEPS_PER_FRAME = 3             # Podkroki symulacji na klatkę
TARGET_FRAME_MS = 45            # Cel ~22 FPS (niskie obciążenie CPU)
MOUSE_THRESHOLD = 25            # Próg ruchu myszy w px zamykający wygaszacz
GRACE_PERIOD_S = 0.6            # Ignoruje zdarzenia tuż po uruchomieniu

WARMUP_STEPS = 110              # Rozbieg, aby wzór był od razu żywy
PRESET_HOLD_S = 110.0           # Automatyczna zmiana reżimu reakcji (s)
DROPLET_INTERVAL_S = 20.0
HEALTH_CHECK_FRAMES = 40

# Podpis Kajotte Studio — stała pozycja (bez skakania), styl SAKS Beta
SIGNATURE_TEXT = "Kajotte Studio"
SIGNATURE_POS = "bottom"        # "bottom" lub "center"
SIGNATURE_STEPS = 64            # 64-stopniowa tablica jasności
SIG_FADE_IN_S = 2.6
SIG_HOLD_S = 4.2
SIG_FADE_OUT_S = 3.2
SIG_PAUSE_S = 5.5
SIG_CYCLE_S = SIG_FADE_IN_S + SIG_HOLD_S + SIG_FADE_OUT_S + SIG_PAUSE_S
NOTICE_DURATION_S = 2.2

# Poziomice (od najszerszej aury zewnętrznej do najjaśniejszego grzbietu)
CONTOUR_LEVELS: tuple[float, ...] = (0.065, 0.115, 0.165, 0.215, 0.265, 0.312)
CONTOUR_WIDTHS: tuple[float, ...] = (10.5, 5.5, 3.6, 2.7, 2.2, 2.0)


# ---------------------------------------------------------------------------
# Palety kolorystyczne (aqua = green aqua / aqua splash Kajotte Studio)
# ---------------------------------------------------------------------------

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "aqua": {
        "bg":        (0, 0, 0),
        "levels": (
            (6, 52, 40),        # #063428 — głęboka szmaragdowa aura (G > B)
            (12, 108, 86),      # #0c6c56 — ciemny szmaragd
            (36, 198, 166),     # #24c6a6 — korpus green aqua
            (82, 224, 192),     # #52e0c0 — bazowy green aqua Kajotte Studio
            (118, 238, 210),    # #76eed2 — aqua splash / jasny akwamaryn
            (186, 254, 236),    # #bafeec — świetlisty grzbiet
        ),
        "signature": (82, 224, 192),    # #52e0c0
        "notice":    (118, 238, 210),   # #76eed2
    },
    "swiss": {
        "bg":        (0, 0, 0),
        "levels": (
            (24, 27, 31),       # #181b1f — ciemna stal
            (56, 62, 70),       # #383e46
            (112, 120, 130),    # #707882
            (184, 190, 198),    # #b8bec6
            (228, 232, 236),    # #e4e8ec
            (226, 36, 32),      # #e22420 — klasyczna kolejowa czerwień
        ),
        "signature": (222, 226, 230),
        "notice":    (226, 36, 32),
    },
    "amber": {
        "bg":        (0, 0, 0),
        "levels": (
            (46, 20, 4),        # #2e1404 — głęboki bursztyn
            (106, 46, 8),       # #6a2e08
            (178, 86, 16),      # #b25610
            (236, 146, 28),     # #ec921c
            (252, 192, 68),     # #fcc044
            (255, 232, 152),    # #ffe898
        ),
        "signature": (244, 166, 46),
        "notice":    (252, 192, 68),
    },
}


# ---------------------------------------------------------------------------
# Zweryfikowane presety Gray-Scott (Du = 1.0, Dv = 0.5, dt = 1.0)
# ---------------------------------------------------------------------------

PRESETS: tuple[dict[str, object], ...] = (
    {"id": "coral",     "f": 0.0545, "k": 0.0620, "pl": "Koral",      "en": "Coral"},
    {"id": "labyrinth", "f": 0.0290, "k": 0.0570, "pl": "Labirynt",   "en": "Labyrinth"},
    {"id": "mitosis",   "f": 0.0367, "k": 0.0649, "pl": "Mitoza",     "en": "Mitosis"},
    {"id": "spots",     "f": 0.0300, "k": 0.0620, "pl": "Solitony",   "en": "Spots"},
    {"id": "pulse",     "f": 0.0250, "k": 0.0600, "pl": "Pulsowanie", "en": "Pulsing"},
)

TEXTS: dict[str, dict[str, str]] = {
    "pl": {
        "title": "SAKS Beta — Dyfuzja reakcyjna",
        "session_error": (
            "Brak aktywnego klucza sesji (SAKS_SESSION_KEY). "
            "Uruchom moduł przez login.py w systemie SAKS Beta."
        ),
        "theme_label": "Paleta",
        "preset_label": "Wzór",
        "reseed_label": "Nowy zasiew",
    },
    "en": {
        "title": "SAKS Beta — Reaction Diffusion",
        "session_error": (
            "Missing active session key (SAKS_SESSION_KEY). "
            "Launch this module through login.py in SAKS Beta."
        ),
        "theme_label": "Theme",
        "preset_label": "Pattern",
        "reseed_label": "Reseed",
    },
}

# Tablica krawędzi Marching Squares (indeks: TL=8, TR=4, BR=2, BL=1)
# Krawędzie: 0=góra, 1=prawa, 2=dół, 3=lewa
_MS_TABLE: tuple[tuple[tuple[int, int], ...], ...] = (
    (),
    ((3, 2),),
    ((2, 1),),
    ((3, 1),),
    ((0, 1),),
    ((3, 0), (2, 1)),
    ((0, 2),),
    ((3, 0),),
    ((0, 3),),
    ((0, 2),),
    ((0, 1), (3, 2)),
    ((0, 1),),
    ((1, 3),),
    ((1, 2),),
    ((2, 3),),
    (),
)


# ---------------------------------------------------------------------------
# Pomocnicze funkcje kolorów i fontów
# ---------------------------------------------------------------------------

def _rgb_hex(rgb: tuple[int, int, int]) -> str:
    r, g, b = rgb
    return (
        f"#{max(0, min(255, int(r))):02x}"
        f"{max(0, min(255, int(g))):02x}"
        f"{max(0, min(255, int(b))):02x}"
    )


def _build_fade_lut(
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
    steps: int = SIGNATURE_STEPS,
) -> tuple[str, ...]:
    """Buduje 64-stopniową tablicę jasności HEX od tła do koloru docelowego."""
    out: list[str] = []
    denom = max(1, steps - 1)
    for i in range(steps):
        t = i / denom
        rgb = (
            int(bg[0] + (fg[0] - bg[0]) * t),
            int(bg[1] + (fg[1] - bg[1]) * t),
            int(bg[2] + (fg[2] - bg[2]) * t),
        )
        out.append(_rgb_hex(rgb))
    return tuple(out)


def _select_font() -> str:
    if sys.platform.startswith("win"):
        return "Segoe UI"
    if sys.platform == "darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _verify_session(lang: str) -> None:
    if not os.environ.get("SAKS_SESSION_KEY"):
        msg = TEXTS.get(lang, TEXTS["pl"])["session_error"]
        print(msg, file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Silnik Gray-Scott + ekstraktor wektorowych poziomic Marching Squares
# ---------------------------------------------------------------------------

class GrayScottField:
    def __init__(self, width: int, height: int) -> None:
        self.w = width
        self.h = height
        self.pw = width + 2
        self.ph = height + 2
        size = self.pw * self.ph
        self.u = [1.0] * size
        self.v = [0.0] * size
        self.u_next = [1.0] * size
        self.v_next = [0.0] * size
        self.seed_cluster()

    def clear(self) -> None:
        size = self.pw * self.ph
        self.u = [1.0] * size
        self.v = [0.0] * size
        self.u_next = [1.0] * size
        self.v_next = [0.0] * size

    def drop_seed(self, cx: int, cy: int, radius: int) -> None:
        w, h, pw = self.w, self.h, self.pw
        u, v = self.u, self.v
        r2 = radius * radius
        for dy in range(-radius, radius + 1):
            yy = (cy + dy) % h
            row = (yy + 1) * pw
            for dx in range(-radius, radius + 1):
                if dx * dx + dy * dy <= r2:
                    xx = (cx + dx) % w
                    idx = row + xx + 1
                    u[idx] = 0.48 + random.uniform(-0.03, 0.03)
                    v[idx] = 0.36 + random.uniform(-0.03, 0.03)

    def seed_cluster(self, count: int = 8, reset: bool = True) -> None:
        if reset:
            self.clear()
        for _ in range(count):
            cx = random.randint(4, self.w - 5)
            cy = random.randint(4, self.h - 5)
            r = random.randint(3, 5)
            self.drop_seed(cx, cy, r)

    def drop_random_ring(self) -> None:
        cx = random.randint(0, self.w - 1)
        cy = random.randint(0, self.h - 1)
        r = random.randint(3, 5)
        self.drop_seed(cx, cy, r)

    def active_ratio(self, threshold: float = 0.08) -> float:
        w, h, pw = self.w, self.h, self.pw
        v = self.v
        hits = 0
        for y in range(1, h + 1):
            s = y * pw + 1
            for val in v[s:s + w]:
                if val > threshold:
                    hits += 1
        return hits / (w * h)

    def step(self, f: float, k: float) -> None:
        w, h, pw = self.w, self.h, self.pw
        u, v = self.u, self.v
        u2, v2 = self.u_next, self.v_next

        # Warunki periodyczne (torus) kopiowane do pasów brzegowych
        last_row = h * pw
        u[0:pw] = u[last_row:last_row + pw]
        u[last_row + pw:last_row + 2 * pw] = u[pw:2 * pw]
        v[0:pw] = v[last_row:last_row + pw]
        v[last_row + pw:last_row + 2 * pw] = v[pw:2 * pw]
        for y_off in range(0, (h + 2) * pw, pw):
            u[y_off] = u[y_off + w]
            u[y_off + w + 1] = u[y_off + 1]
            v[y_off] = v[y_off + w]
            v[y_off + w + 1] = v[y_off + 1]

        # Du = 1.0, Dv = 0.5, laplasjan 9-punktowy (0.2 orto, 0.05 diag, -1.0 środek)
        n_u_keep = -f
        n_v_keep = 0.5 - f - k

        for y in range(1, h + 1):
            s = y * pw + 1
            e = s + w
            u2[s:e] = [
                0.0 if (nu := ui * n_u_keep + (a + b + c + d) * 0.2 + (g + m + p + q) * 0.05 - ui * vi * vi + f) < 0.0
                else (1.0 if nu > 1.0 else nu)
                for ui, vi, a, b, c, d, g, m, p, q in zip(
                    u[s:e], v[s:e],
                    u[s - 1:e - 1], u[s + 1:e + 1], u[s - pw:e - pw], u[s + pw:e + pw],
                    u[s - pw - 1:e - pw - 1], u[s - pw + 1:e - pw + 1],
                    u[s + pw - 1:e + pw - 1], u[s + pw + 1:e + pw + 1],
                )
            ]
            v2[s:e] = [
                0.0 if (nv := vi * n_v_keep + (a + b + c + d) * 0.1 + (g + m + p + q) * 0.025 + ui * vi * vi) < 0.0
                else (1.0 if nv > 1.0 else nv)
                for ui, vi, a, b, c, d, g, m, p, q in zip(
                    u[s:e], v[s:e],
                    v[s - 1:e - 1], v[s + 1:e + 1], v[s - pw:e - pw], v[s + pw:e + pw],
                    v[s - pw - 1:e - pw - 1], v[s - pw + 1:e - pw + 1],
                    v[s + pw - 1:e + pw - 1], v[s + pw + 1:e + pw + 1],
                )
            ]

        self.u, self.u_next = u2, u
        self.v, self.v_next = v2, v

    def extract_contours(self, iso: float, screen_w: int, screen_h: int) -> list[list[float]]:
        """Zwraca listę płaskich współrzędnych krzywych [x0, y0, x1, y1, ...] dla poziomu iso."""
        w, h, pw = self.w, self.h, self.pw
        v = self.v
        sx = screen_w / (w - 1)
        sy = screen_h / (h - 1)
        table = _MS_TABLE

        adj: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
        pts: dict[tuple[int, int, int], tuple[float, float]] = {}

        for y in range(h - 1):
            r0 = (y + 1) * pw + 1
            r1 = r0 + pw
            for x in range(w - 1):
                a = v[r0 + x]       # TL
                b = v[r0 + x + 1]   # TR
                c = v[r1 + x + 1]   # BR
                d = v[r1 + x]       # BL

                if a < iso and b < iso and c < iso and d < iso:
                    continue
                if a >= iso and b >= iso and c >= iso and d >= iso:
                    continue

                idx = (
                    (8 if a >= iso else 0)
                    | (4 if b >= iso else 0)
                    | (2 if c >= iso else 0)
                    | (1 if d >= iso else 0)
                )
                if idx == 5:
                    pairs = ((3, 0), (2, 1)) if (a + b + c + d) * 0.25 >= iso else ((3, 2), (0, 1))
                elif idx == 10:
                    pairs = ((0, 1), (3, 2)) if (a + b + c + d) * 0.25 >= iso else ((0, 3), (1, 2))
                else:
                    pairs = table[idx]

                for e0, e1 in pairs:
                    if e0 == 0:
                        k0 = (0, x, y)
                        if k0 not in pts:
                            diff = b - a
                            t = (iso - a) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k0] = ((x + t) * sx, y * sy)
                    elif e0 == 1:
                        k0 = (1, x + 1, y)
                        if k0 not in pts:
                            diff = c - b
                            t = (iso - b) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k0] = ((x + 1) * sx, (y + t) * sy)
                    elif e0 == 2:
                        k0 = (0, x, y + 1)
                        if k0 not in pts:
                            diff = c - d
                            t = (iso - d) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k0] = ((x + t) * sx, (y + 1) * sy)
                    else:
                        k0 = (1, x, y)
                        if k0 not in pts:
                            diff = d - a
                            t = (iso - a) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k0] = (x * sx, (y + t) * sy)

                    if e1 == 0:
                        k1 = (0, x, y)
                        if k1 not in pts:
                            diff = b - a
                            t = (iso - a) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k1] = ((x + t) * sx, y * sy)
                    elif e1 == 1:
                        k1 = (1, x + 1, y)
                        if k1 not in pts:
                            diff = c - b
                            t = (iso - b) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k1] = ((x + 1) * sx, (y + t) * sy)
                    elif e1 == 2:
                        k1 = (0, x, y + 1)
                        if k1 not in pts:
                            diff = c - d
                            t = (iso - d) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k1] = ((x + t) * sx, (y + 1) * sy)
                    else:
                        k1 = (1, x, y)
                        if k1 not in pts:
                            diff = d - a
                            t = (iso - a) / diff if (diff > 1e-9 or diff < -1e-9) else 0.5
                            pts[k1] = (x * sx, (y + t) * sy)

                    n0 = adj.get(k0)
                    if n0 is None:
                        adj[k0] = [k1]
                    else:
                        n0.append(k1)
                    n1 = adj.get(k1)
                    if n1 is None:
                        adj[k1] = [k0]
                    else:
                        n1.append(k0)

        visited: set[tuple[int, int, int]] = set()
        polylines: list[list[float]] = []

        # Najpierw ścieżki otwarte (dotykające krawędzi ekranu), potem zamknięte pętle
        for pass_open in (True, False):
            for start, neighbors in adj.items():
                if start in visited:
                    continue
                if pass_open and len(neighbors) != 1:
                    continue

                coords: list[float] = []
                prev: tuple[int, int, int] | None = None
                curr: tuple[int, int, int] | None = start
                closed = False

                while curr is not None:
                    visited.add(curr)
                    px, py = pts[curr]
                    coords.append(px)
                    coords.append(py)
                    nxt: tuple[int, int, int] | None = None
                    for nb in adj[curr]:
                        if nb == prev:
                            continue
                        if not pass_open and nb == start and len(coords) >= 6:
                            closed = True
                            break
                        if nb not in visited:
                            nxt = nb
                            break
                    prev, curr = curr, nxt

                if len(coords) < 6:
                    continue

                if closed:
                    # Zamknięcie przez punkt środkowy gwarantuje gładkość C1 w tk.Canvas
                    mx = 0.5 * (coords[-2] + coords[0])
                    my = 0.5 * (coords[-1] + coords[1])
                    polylines.append([mx, my, *coords, mx, my])
                else:
                    polylines.append(coords)

        return polylines


# ---------------------------------------------------------------------------
# Interfejs tkinter — wektorowy wygaszacz ekranu (pula stałych obiektów)
# ---------------------------------------------------------------------------

class ReactionDiffusionSaver:
    def __init__(self, root: tk.Tk, theme: str, lang: str, windowed: bool = False) -> None:
        self.root = root
        self.theme = theme if theme in THEMES else THEME
        self.lang = lang if lang in TEXTS else "pl"
        self.texts = TEXTS[self.lang]
        self.windowed = windowed

        self._running = True
        self._after_id: str | None = None
        self._start_time = time.monotonic()
        self._last_preset_switch = self._start_time
        self._last_droplet = self._start_time
        self._frame_count = 0

        self._mouse_origin: tuple[int, int] | None = None
        self._notice_until = 0.0
        self._notice_text = ""

        # Presety z płynnym przejściem (f, k)
        self._preset_idx = 0
        self._f_curr = float(PRESETS[0]["f"])
        self._k_curr = float(PRESETS[0]["k"])
        self._f_target = self._f_curr
        self._k_target = self._k_curr

        # Symulacja
        self.field = GrayScottField(SIM_W, SIM_H)
        self._font_family = _select_font()

        # Konfiguracja okna
        self.root.title(self.texts["title"])
        bg_hex = _rgb_hex(THEMES[self.theme]["bg"])
        self.root.configure(bg=bg_hex, cursor="none")

        if windowed:
            self.sw, self.sh = 960, 540
            self.root.geometry(f"{self.sw}x{self.sh}")
        else:
            self.root.attributes("-fullscreen", True)
            self.root.attributes("-topmost", True)
            self.root.update_idletasks()
            self.sw = max(320, self.root.winfo_screenwidth())
            self.sh = max(240, self.root.winfo_screenheight())

        self.canvas = tk.Canvas(
            self.root,
            width=self.sw,
            height=self.sh,
            bg=bg_hex,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Skalowanie grubości linii względem 1080p
        width_scale = max(0.75, min(2.0, self.sh / 1080.0))
        self._level_widths = tuple(round(w * width_scale, 2) for w in CONTOUR_WIDTHS)

        # Kotwice warstw gwarantujące stałą kolejność (l0 -> l5 -> podpis -> komunikat)
        self._layer_anchors = [
            self.canvas.create_line(0, 0, 0, 0, state="hidden")
            for _ in range(len(CONTOUR_LEVELS) + 1)
        ]
        self._pools: list[list[int]] = [[] for _ in CONTOUR_LEVELS]

        # Podpis Kajotte Studio w JEDNYM stałym miejscu (28 pt bold, 64-stopniowy fade)
        sig_size = max(18, min(28, int(self.sh * 0.042)))
        sig_x = self.sw * 0.5
        sig_y = self.sh * (0.50 if SIGNATURE_POS == "center" else 0.87)
        sig_font = (self._font_family, sig_size, "bold")

        self._sig_shadow_id = self.canvas.create_text(
            sig_x + 1,
            sig_y + 2,
            text=SIGNATURE_TEXT,
            fill="#000000",
            font=sig_font,
            anchor="center",
            state="hidden",
        )
        self._sig_id = self.canvas.create_text(
            sig_x,
            sig_y,
            text=SIGNATURE_TEXT,
            fill=bg_hex,
            font=sig_font,
            anchor="center",
            state="hidden",
        )

        notice_size = max(11, min(16, int(self.sh * 0.017)))
        self._notice_id = self.canvas.create_text(
            26,
            self.sh - 24,
            text="",
            fill=bg_hex,
            font=(self._font_family, notice_size),
            anchor="sw",
        )

        self._sig_lut: tuple[str, ...] = ()
        self._notice_lut: tuple[str, ...] = ()
        self._level_colors: tuple[str, ...] = ()
        self._last_sig_step = -1
        self._apply_theme_luts()

        # Rozbieg, aby już pierwsza klatka pokazywała rozwinięte struktury
        for _ in range(WARMUP_STEPS):
            self.field.step(self._f_curr, self._k_curr)

        self._bind_events()
        self.root.protocol("WM_DELETE_WINDOW", self.stop)
        self._tick()

    def _apply_theme_luts(self) -> None:
        pal = THEMES[self.theme]
        bg = pal["bg"]
        bg_hex = _rgb_hex(bg)
        self.root.configure(bg=bg_hex)
        self.canvas.configure(bg=bg_hex)

        self._level_colors = tuple(_rgb_hex(c) for c in pal["levels"])
        self._sig_lut = _build_fade_lut(bg, pal["signature"], SIGNATURE_STEPS)
        self._notice_lut = _build_fade_lut(bg, pal["notice"], SIGNATURE_STEPS)
        self._last_sig_step = -1

        for lvl_idx, pool in enumerate(self._pools):
            color = self._level_colors[lvl_idx]
            for item_id in pool:
                self.canvas.itemconfigure(item_id, fill=color)

    def _bind_events(self) -> None:
        self.root.bind("<Key>", self._on_key)
        self.root.bind("<ButtonPress>", self._on_exit_event)
        self.root.bind("<Motion>", self._on_motion)

    def _show_notice(self, text: str) -> None:
        self._notice_text = text
        self._notice_until = time.monotonic() + NOTICE_DURATION_S

    def _cycle_theme(self) -> None:
        idx = (THEME_ORDER.index(self.theme) + 1) % len(THEME_ORDER)
        self.theme = THEME_ORDER[idx]
        self._apply_theme_luts()
        self._show_notice(f"{self.texts['theme_label']}: {self.theme}")

    def _cycle_preset(self, reseed: bool = False) -> None:
        self._preset_idx = (self._preset_idx + 1) % len(PRESETS)
        preset = PRESETS[self._preset_idx]
        self._f_target = float(preset["f"])
        self._k_target = float(preset["k"])
        self._last_preset_switch = time.monotonic()
        if reseed:
            self.field.seed_cluster(count=6, reset=False)
        label = str(preset[self.lang])
        self._show_notice(f"{self.texts['preset_label']}: {label}")

    def _on_key(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        if key == "t":
            self._cycle_theme()
            return
        if key == "p":
            self._cycle_preset(reseed=True)
            return
        if key == "r":
            self.field.seed_cluster(count=8, reset=True)
            for _ in range(90):
                self.field.step(self._f_curr, self._k_curr)
            self._show_notice(self.texts["reseed_label"])
            return
        self.stop()

    def _on_exit_event(self, _event: tk.Event) -> None:
        if time.monotonic() - self._start_time < GRACE_PERIOD_S:
            return
        self.stop()

    def _on_motion(self, event: tk.Event) -> None:
        if time.monotonic() - self._start_time < GRACE_PERIOD_S:
            return
        if self._mouse_origin is None:
            self._mouse_origin = (event.x_root, event.y_root)
            return
        dx = event.x_root - self._mouse_origin[0]
        dy = event.y_root - self._mouse_origin[1]
        if dx * dx + dy * dy >= MOUSE_THRESHOLD * MOUSE_THRESHOLD:
            self.stop()

    def _render_contours(self) -> None:
        canvas = self.canvas
        extract = self.field.extract_contours
        sw, sh = self.sw, self.sh

        for lvl_idx, iso in enumerate(CONTOUR_LEVELS):
            polylines = extract(iso, sw, sh)
            pool = self._pools[lvl_idx]
            color = self._level_colors[lvl_idx]
            width = self._level_widths[lvl_idx]
            top_anchor = self._layer_anchors[lvl_idx + 1]

            used = 0
            for coords in polylines:
                if used < len(pool):
                    item_id = pool[used]
                    canvas.coords(item_id, *coords)
                    canvas.itemconfigure(item_id, state="normal")
                else:
                    item_id = canvas.create_line(
                        *coords,
                        fill=color,
                        width=width,
                        smooth=True,
                        splinesteps=4,
                        capstyle="round",
                        joinstyle="round",
                    )
                    canvas.tag_lower(item_id, top_anchor)
                    pool.append(item_id)
                used += 1

            for idx in range(used, len(pool)):
                canvas.itemconfigure(pool[idx], state="hidden")

    def _update_signature(self, now: float) -> None:
        phase = (now - self._start_time) % SIG_CYCLE_S
        if phase < SIG_FADE_IN_S:
            alpha = 0.5 - 0.5 * math.cos(math.pi * phase / SIG_FADE_IN_S)
        elif phase < SIG_FADE_IN_S + SIG_HOLD_S:
            alpha = 1.0
        elif phase < SIG_FADE_IN_S + SIG_HOLD_S + SIG_FADE_OUT_S:
            t = (phase - SIG_FADE_IN_S - SIG_HOLD_S) / SIG_FADE_OUT_S
            alpha = 0.5 + 0.5 * math.cos(math.pi * t)
        else:
            alpha = 0.0

        step = int(round(alpha * (SIGNATURE_STEPS - 1)))
        if step == self._last_sig_step:
            return
        self._last_sig_step = step

        if step == 0:
            self.canvas.itemconfigure(self._sig_id, state="hidden")
            self.canvas.itemconfigure(self._sig_shadow_id, state="hidden")
            return

        self.canvas.itemconfigure(
            self._sig_id,
            fill=self._sig_lut[step],
            state="normal",
        )
        # Delikatny cień dopiero gdy napis jest wyraźny, żeby zachować czytelność na liniach
        self.canvas.itemconfigure(
            self._sig_shadow_id,
            state="normal" if step >= 16 else "hidden",
        )

    def _update_notice(self, now: float) -> None:
        remaining = self._notice_until - now
        if remaining <= 0.0 or not self._notice_text:
            self.canvas.itemconfigure(self._notice_id, text="")
            return
        alpha = min(1.0, remaining / 0.7)
        step = int(round(alpha * (SIGNATURE_STEPS - 1)))
        self.canvas.itemconfigure(
            self._notice_id,
            text=self._notice_text,
            fill=self._notice_lut[step],
        )

    def _tick(self) -> None:
        if not self._running:
            return
        t0 = time.monotonic()

        if t0 - self._last_preset_switch >= PRESET_HOLD_S:
            self._cycle_preset(reseed=False)

        self._f_curr += (self._f_target - self._f_curr) * 0.015
        self._k_curr += (self._k_target - self._k_curr) * 0.015

        if t0 - self._last_droplet >= DROPLET_INTERVAL_S:
            self._last_droplet = t0
            self.field.drop_random_ring()

        for _ in range(STEPS_PER_FRAME):
            self.field.step(self._f_curr, self._k_curr)

        self._frame_count += 1
        if self._frame_count % HEALTH_CHECK_FRAMES == 0:
            ratio = self.field.active_ratio()
            if ratio < 0.03:
                self.field.seed_cluster(count=7, reset=False)
            elif ratio > 0.84:
                self.field.seed_cluster(count=8, reset=True)

        self._render_contours()
        self._update_signature(t0)
        self._update_notice(t0)

        elapsed_ms = (time.monotonic() - t0) * 1000.0
        delay_ms = max(8, int(TARGET_FRAME_MS - elapsed_ms))
        self._after_id = self.root.after(delay_ms, self._tick)

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        try:
            self.root.attributes("-topmost", False)
            self.root.destroy()
        except tk.TclError:
            pass


# ---------------------------------------------------------------------------
# Punkt wejścia
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SAKS Beta — wektorowy wygaszacz dyfuzji reakcyjnej (Gray-Scott)"
    )
    parser.add_argument(
        "lang_pos",
        nargs="?",
        choices=("pl", "en"),
        type=str.lower,
        help="Język przekazywany pozycyjnie przez SAKS Beta (pl/en)",
    )
    parser.add_argument(
        "--theme",
        choices=THEME_ORDER,
        default=os.environ.get("SAKS_THEME", THEME),
        help="Paleta kolorystyczna (domyślnie: %(default)s)",
    )
    parser.add_argument(
        "--lang",
        choices=("pl", "en"),
        type=str.lower,
        default=None,
        help="Język komunikatów (opcjonalna flaga)",
    )
    parser.add_argument(
        "--window",
        action="store_true",
        help="Podgląd w oknie 960x540 zamiast trybu pełnoekranowego",
    )
    args = parser.parse_args()
    env_lang = os.environ.get("SAKS_LANG", "pl").lower()
    if env_lang not in ("pl", "en"):
        env_lang = "pl"
    args.lang = args.lang or args.lang_pos or env_lang
    return args


def main() -> None:
    args = parse_args()
    _verify_session(args.lang)

    root = tk.Tk()
    ReactionDiffusionSaver(
        root=root,
        theme=args.theme,
        lang=args.lang,
        windowed=args.window,
    )
    root.mainloop()


if __name__ == "__main__":
    main()