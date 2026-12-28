#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Oscilloscope Lissajous Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Hipnotyzujące krzywe Lissajous w stylu oscyloskopu — ewoluujące wstęgi 3D.
EN: Hypnotic oscilloscope-style Lissajous curves — evolving 3D ribbons.
"""

from __future__ import annotations

import colorsys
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
FRAME_MS = 20
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Wybór palety: "aqua" (Kajotte Studio green aqua) | "phosphor" (CRT zieleń) | "amber" (CRT bursztyn)
THEME = "aqua"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, object]] = {
    "aqua": {
        "hue": 0.452,
        "hue_breath": 0.014,
        "hue_trail_shift": 0.032,
        "reticle": (34, 88, 78),
        "text": (82, 224, 192),
    },
    "phosphor": {
        "hue": 0.345,
        "hue_breath": 0.010,
        "hue_trail_shift": 0.025,
        "reticle": (36, 94, 44),
        "text": (92, 232, 118),
    },
    "amber": {
        "hue": 0.092,
        "hue_breath": 0.008,
        "hue_trail_shift": 0.020,
        "reticle": (98, 64, 22),
        "text": (244, 178, 72),
    },
}

# Parametry krzywej i smug fosforescencyjnych / Curve and phosphor trail geometry
TRAIL_CHUNKS = 56
SEG_PER_CHUNK = 6
TOTAL_PTS = TRAIL_CHUNKS * SEG_PER_CHUNK + 1  # 337 punktów (parzysta liczba odcinków)
ECHO_PTS = (TOTAL_PTS - 1) // 2 + 1           # 169 punktów (co drugi, bez ponownego sin dla Y)
TAIL_SPAN = math.tau

# Równoległe filamenty przesunięte w fazie (efekt 3D wstęgi): (przesunięcie delta, jasność)
SHOW_ECHOES = True
ECHO_SPECS: tuple[tuple[float, float], ...] = (
    (-0.20, 0.10),
    (-0.10, 0.19),
    (0.10, 0.19),
    (0.20, 0.10),
)

# Sekwencja klasycznych proporcji harmonicznych (a : b)
RATIO_SEQUENCE: tuple[tuple[int, int], ...] = (
    (1, 2),
    (2, 3),
    (3, 4),
    (3, 2),
    (3, 5),
    (4, 5),
    (1, 3),
    (5, 4),
    (2, 5),
    (5, 6),
    (4, 3),
    (1, 1),
)
START_INDICES = (1, 2, 4, 5)

HOLD_SEC = 11.0      # czas utrzymywania jednej figury (w trakcie płynnie obraca się faza delta)
MORPH_SEC = 4.6      # czas płynnego przejścia do następnej proporcji
DELTA_SPEED = 0.28   # prędkość obrotu 3D fazy (rad/s)
BEAM_SPEED = 1.65    # prędkość plamki rysującej wzdłuż krzywej (rad/s)

# Elementy dodatkowe / Subtle overlays
SHOW_RETICLE = True
SHOW_RATIO = True
RATIO_ALPHA = 0.42

SHOW_BRAND = True
BRAND_TEXT = "Kajotte Studio"
BRAND_ALPHA = 0.34


def _color_with_alpha(rgb: tuple[int, int, int], alpha: float) -> str:
    """Miesza kolor RGB z czystą czernią (#000000) w celu uzyskania efektu przezroczystości."""
    a = max(0.0, min(1.0, alpha))
    return (
        f"#{int(round(rgb[0] * a)):02x}"
        f"{int(round(rgb[1] * a)):02x}"
        f"{int(round(rgb[2] * a)):02x}"
    )


def _hsv_to_hex(hue: float, sat: float, val: float) -> str:
    r, g, b = colorsys.hsv_to_rgb(
        hue % 1.0,
        max(0.0, min(1.0, sat)),
        max(0.0, min(1.0, val)),
    )
    return (
        f"#{int(round(r * 255.0)):02x}"
        f"{int(round(g * 255.0)):02x}"
        f"{int(round(b * 255.0)):02x}"
    )


_PAL = THEMES.get(THEME.strip().lower(), THEMES["aqua"])
BASE_HUE = float(_PAL["hue"])  # type: ignore[arg-type]
HUE_BREATH = float(_PAL["hue_breath"])  # type: ignore[arg-type]
HUE_TRAIL_SHIFT = float(_PAL["hue_trail_shift"])  # type: ignore[arg-type]
RETICLE_RGB: tuple[int, int, int] = _PAL["reticle"]  # type: ignore[assignment]
TEXT_RGB: tuple[int, int, int] = _PAL["text"]  # type: ignore[assignment]

COL_RETICLE_AXIS = _color_with_alpha(RETICLE_RGB, 0.38)
COL_RETICLE_TICK = _color_with_alpha(RETICLE_RGB, 0.56)
COL_RETICLE_CORNER = _color_with_alpha(RETICLE_RGB, 0.78)
COL_RATIO = _color_with_alpha(TEXT_RGB, RATIO_ALPHA)
COL_BRAND = _color_with_alpha(TEXT_RGB, BRAND_ALPHA)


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


def _pick_ui_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def run_lissajous() -> None:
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
    ui_family = _pick_ui_font()

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    # Wstępnie obliczone przesunięcia fazowe echo-filamentów (sin/cos dla wzoru na sumę kątów)
    echo_cos = [math.cos(d_off) for d_off, _ in ECHO_SPECS]
    echo_sin = [math.sin(d_off) for d_off, _ in ECHO_SPECS]
    echo_vals = [base_v for _, base_v in ECHO_SPECS]
    echo_count = len(ECHO_SPECS) if SHOW_ECHOES else 0

    echo_ids: list[int] = []
    echo_last_colors: list[str] = [BG_COLOR] * echo_count
    echo_flats: list[list[float]] = [[0.0] * (ECHO_PTS * 2) for _ in range(echo_count)]

    glow_ids: list[int] = []
    core_ids: list[int] = []
    glow_last_colors: list[str] = [BG_COLOR] * TRAIL_CHUNKS
    core_last_colors: list[str] = [BG_COLOR] * TRAIL_CHUNKS
    chunk_flat = [0.0] * ((SEG_PER_CHUNK + 1) * 2)

    xs_main = [0.0] * TOTAL_PTS
    ys_main = [0.0] * TOTAL_PTS
    sas_echo = [0.0] * ECHO_PTS
    cas_echo = [0.0] * ECHO_PTS

    head_ids: list[int] = []
    head_last_colors: list[str] = [BG_COLOR, BG_COLOR, BG_COLOR]

    start_idx = random.choice(START_INDICES)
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
        "cy": 500.0,
        "amp_x": 580.0,
        "amp_y": 380.0,
        "scale": 1.0,
        "cur_idx": start_idx,
        "next_idx": (start_idx + 1) % len(RATIO_SEQUENCE),
        "mode": "hold",
        "mode_elapsed": 0.0,
        "delta": 0.65,
        "beam_head": 0.0,
        "hue_t": random.uniform(0.0, 20.0),
        "ratio_id": None,
        "brand_id": None,
        "last_readout": "",
    }

    def _compute_metrics(sw: float, sh: float) -> None:
        footer_reserve = max(72.0, sh * 0.11)
        top_margin = max(36.0, sh * 0.05)
        usable_h = max(180.0, sh - footer_reserve - top_margin)
        usable_w = max(240.0, sw * 0.86)
        amp_y = usable_h * 0.44
        amp_x = min(usable_w * 0.48, amp_y * 1.48)

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = top_margin + usable_h * 0.5
        state["amp_x"] = amp_x
        state["amp_y"] = amp_y
        state["scale"] = max(0.75, min(1.5, sh / 1080.0))

    def _draw_reticle() -> None:
        canvas.delete("reticle")
        if not SHOW_RETICLE:
            return

        cx = float(state["cx"])
        cy = float(state["cy"])
        rx = float(state["amp_x"]) * 1.07
        ry = float(state["amp_y"]) * 1.07
        tick_len = max(4.0, min(7.0, min(rx, ry) * 0.018))
        bracket = max(16.0, min(36.0, min(rx, ry) * 0.085))

        create_line = canvas.create_line
        create_line(
            cx - rx, cy, cx + rx, cy,
            fill=COL_RETICLE_AXIS, width=1, tags="reticle",
        )
        create_line(
            cx, cy - ry, cx, cy + ry,
            fill=COL_RETICLE_AXIS, width=1, tags="reticle",
        )

        # Podziałka osi oscyloskopu (symetrycznie wokół środka)
        for step in (-4, -3, -2, -1, 1, 2, 3, 4):
            tx = cx + rx * (step / 5.0)
            create_line(
                tx, cy - tick_len, tx, cy + tick_len,
                fill=COL_RETICLE_TICK, width=1, tags="reticle",
            )
        for step in (-3, -2, -1, 1, 2, 3):
            ty = cy + ry * (step / 4.0)
            create_line(
                cx - tick_len, ty, cx + tick_len, ty,
                fill=COL_RETICLE_TICK, width=1, tags="reticle",
            )

        # Delikatne narożniki kadru
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                px = cx + sx * rx
                py = cy + sy * ry
                create_line(
                    px, py, px - sx * bracket, py,
                    fill=COL_RETICLE_CORNER, width=1, tags="reticle",
                )
                create_line(
                    px, py, px, py - sy * bracket,
                    fill=COL_RETICLE_CORNER, width=1, tags="reticle",
                )

        canvas.tag_lower("reticle")

    def _position_footer() -> None:
        sw = float(state["sw"])
        sh = float(state["sh"])
        scale = float(state["scale"])
        margin_bottom = max(22.0, sh * 0.036)

        brand_id = state.get("brand_id")
        ratio_id = state.get("ratio_id")
        if brand_id is not None:
            canvas.coords(int(brand_id), sw * 0.5, sh - margin_bottom)
            ratio_y = sh - margin_bottom - max(22.0, 26.0 * scale)
        else:
            ratio_y = sh - margin_bottom

        if ratio_id is not None:
            canvas.coords(int(ratio_id), sw * 0.5, ratio_y)

    def _step_params(dt: float) -> tuple[float, float, float, float, bool]:
        """Zwraca (a, b, delta, morph_bell, is_morphing)."""
        cur_idx = int(state["cur_idx"])
        mode = str(state["mode"])
        elapsed = float(state["mode_elapsed"]) + dt

        if mode == "hold":
            if elapsed >= HOLD_SEC:
                state["mode"] = "morph"
                state["mode_elapsed"] = 0.0
                state["next_idx"] = (cur_idx + 1) % len(RATIO_SEQUENCE)
                a0, b0 = RATIO_SEQUENCE[cur_idx]
                return float(a0), float(b0), float(state["delta"]), 0.0, False
            state["mode_elapsed"] = elapsed
            a0, b0 = RATIO_SEQUENCE[cur_idx]
            is_morph = False
            a_val, b_val, morph_bell = float(a0), float(b0), 0.0
        else:
            p = min(1.0, elapsed / MORPH_SEC)
            next_idx = int(state["next_idx"])
            a0, b0 = RATIO_SEQUENCE[cur_idx]
            a1, b1 = RATIO_SEQUENCE[next_idx]
            ease = 0.5 - 0.5 * math.cos(p * math.pi)
            a_val = a0 + (a1 - a0) * ease
            b_val = b0 + (b1 - b0) * ease
            morph_bell = math.sin(p * math.pi)
            is_morph = True
            if p >= 1.0:
                state["cur_idx"] = next_idx
                state["mode"] = "hold"
                state["mode_elapsed"] = 0.0
                a_val, b_val, morph_bell, is_morph = float(a1), float(b1), 0.0, False
            else:
                state["mode_elapsed"] = elapsed

        delta = (float(state["delta"]) + DELTA_SPEED * dt) % math.tau
        state["delta"] = delta
        state["beam_head"] = (float(state["beam_head"]) + BEAM_SPEED * dt) % (math.tau * 60.0)
        state["hue_t"] = float(state["hue_t"]) + dt
        return a_val, b_val, delta, morph_bell, is_morph

    def _draw_frame(a: float, b: float, delta: float, morph_bell: float, is_morph: bool) -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        amp_x = float(state["amp_x"])
        amp_y = float(state["amp_y"])
        scale = float(state["scale"])
        beam_head = float(state["beam_head"])
        hue_t = float(state["hue_t"])

        sin = math.sin
        cos = math.cos
        coords = canvas.coords
        itemconfigure = canvas.itemconfigure

        u_tail = beam_head - TAIL_SPAN
        du = TAIL_SPAN / (TOTAL_PTS - 1)

        # Główne punkty krzywej (+ sin/cos co drugi punkt dla równoległych echo-filamentów)
        for k in range(TOTAL_PTS):
            u = u_tail + k * du
            ang_x = a * u + delta
            sa = sin(ang_x)
            xs_main[k] = cx + amp_x * sa
            ys_main[k] = cy + amp_y * sin(b * u)
            if (k & 1) == 0 and echo_count:
                ek = k >> 1
                sas_echo[ek] = sa
                cas_echo[ek] = cos(ang_x)

        hue_now = BASE_HUE + sin(hue_t * 0.24) * HUE_BREATH

        # Równoległe filamenty 3D (bez żadnych dodatkowych wywołań sin/cos)
        if echo_count:
            echo_mod = 1.0 - 0.52 * morph_bell
            for e_idx in range(echo_count):
                cd = echo_cos[e_idx]
                sd = echo_sin[e_idx]
                flat = echo_flats[e_idx]
                for ek in range(ECHO_PTS):
                    flat[ek * 2] = cx + amp_x * (sas_echo[ek] * cd + cas_echo[ek] * sd)
                    flat[ek * 2 + 1] = ys_main[ek * 2]
                coords(echo_ids[e_idx], *flat)

                e_hue = hue_now - HUE_TRAIL_SHIFT * 0.45 + (e_idx - 1.5) * 0.006
                e_col = _hsv_to_hex(e_hue, 0.80, echo_vals[e_idx] * echo_mod)
                if e_col != echo_last_colors[e_idx]:
                    echo_last_colors[e_idx] = e_col
                    itemconfigure(echo_ids[e_idx], fill=e_col)

        # Główna krzywa podzielona na segmenty z poświatą i płynnym wygasaniem fosforyzującym
        for c_idx in range(TRAIL_CHUNKS):
            base_k = c_idx * SEG_PER_CHUNK
            for s in range(SEG_PER_CHUNK + 1):
                pk = base_k + s
                chunk_flat[s * 2] = xs_main[pk]
                chunk_flat[s * 2 + 1] = ys_main[pk]

            coords(glow_ids[c_idx], *chunk_flat)
            coords(core_ids[c_idx], *chunk_flat)

            t = (c_idx + 1) / TRAIL_CHUNKS
            seg_hue = hue_now - (1.0 - t) * HUE_TRAIL_SHIFT
            glow_val = (t ** 2.15) * 0.28
            core_val = 0.05 + (t ** 1.48) * 0.94
            core_sat = 0.88 - 0.56 * (t ** 2.8)

            g_col = _hsv_to_hex(seg_hue - 0.006, 0.90, glow_val)
            c_col = _hsv_to_hex(seg_hue + 0.008 * t, core_sat, core_val)

            if g_col != glow_last_colors[c_idx]:
                glow_last_colors[c_idx] = g_col
                itemconfigure(glow_ids[c_idx], fill=g_col)
            if c_col != core_last_colors[c_idx]:
                core_last_colors[c_idx] = c_col
                itemconfigure(core_ids[c_idx], fill=c_col)

        # Świetlista plamka wiązki oscyloskopu na czole śladu
        hx = xs_main[TOTAL_PTS - 1]
        hy = ys_main[TOTAL_PTS - 1]
        radii = (13.0 * scale, 6.2 * scale, 2.7 * scale)
        head_cols = (
            _hsv_to_hex(hue_now - 0.004, 0.88, 0.22),
            _hsv_to_hex(hue_now + 0.006, 0.62, 0.62),
            _hsv_to_hex(hue_now + 0.012, 0.16, 1.00),
        )
        for h_idx in range(3):
            r = radii[h_idx]
            coords(head_ids[h_idx], hx - r, hy - r, hx + r, hy + r)
            if head_cols[h_idx] != head_last_colors[h_idx]:
                head_last_colors[h_idx] = head_cols[h_idx]
                itemconfigure(head_ids[h_idx], fill=head_cols[h_idx])

        # Dyskretny odczyt proporcji i fazy na dole
        ratio_id = state.get("ratio_id")
        if ratio_id is not None:
            deg = int(round(math.degrees(delta))) % 360
            if is_morph:
                readout = f"{a:.2f} : {b:.2f}   ·   δ {deg:03d}°"
            else:
                readout = f"{int(round(a))} : {int(round(b))}   ·   δ {deg:03d}°"
            if readout != state["last_readout"]:
                state["last_readout"] = readout
                itemconfigure(int(ratio_id), text=readout)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))
        _compute_metrics(sw, sh)

        scale = float(state["scale"])
        glow_w = 6 if sh <= 1440 else 9
        core_w = 2 if sh <= 1440 else 3

        _draw_reticle()

        # Kolejność warstw z-order: siatka -> wstęgi 3D -> poświata -> rdzeń -> plamka -> teksty
        echo_ids.clear()
        for _ in range(echo_count):
            echo_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=1,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        glow_ids.clear()
        for _ in range(TRAIL_CHUNKS):
            glow_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=glow_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        core_ids.clear()
        for _ in range(TRAIL_CHUNKS):
            core_ids.append(
                canvas.create_line(
                    0, 0, 1, 0,
                    fill=BG_COLOR,
                    width=core_w,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND,
                )
            )

        head_ids.clear()
        for _ in range(3):
            head_ids.append(
                canvas.create_oval(0, 0, 1, 1, fill=BG_COLOR, outline="")
            )

        if SHOW_RATIO:
            ratio_font = tkfont.Font(
                root=root,
                family=mono_family,
                size=max(10, int(round(13 * scale))),
                weight="normal",
            )
            state["ratio_id"] = canvas.create_text(
                0, 0, text="", font=ratio_font, fill=COL_RATIO, anchor="s"
            )

        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=max(12, int(round(16 * scale))),
                weight="bold",
            )
            state["brand_id"] = canvas.create_text(
                0, 0, text=BRAND_TEXT, font=brand_font, fill=COL_BRAND, anchor="s"
            )

        _position_footer()

        a0, b0 = RATIO_SEQUENCE[int(state["cur_idx"])]
        _draw_frame(float(a0), float(b0), float(state["delta"]), 0.0, False)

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
        if abs(w - float(state["sw"])) < 2.0 and abs(h - float(state["sh"])) < 2.0:
            return
        _compute_metrics(w, h)
        glow_w = 6 if h <= 1440 else 9
        core_w = 2 if h <= 1440 else 3
        for gid in glow_ids:
            canvas.itemconfigure(gid, width=glow_w)
        for cid in core_ids:
            canvas.itemconfigure(cid, width=core_w)
        _draw_reticle()
        _position_footer()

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
        dt = min(0.05, max(0.001, now_mono - float(state["last_mono"])))
        state["last_mono"] = now_mono

        a, b, delta, morph_bell, is_morph = _step_params(dt)
        _draw_frame(a, b, delta, morph_bell, is_morph)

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
    run_lissajous()