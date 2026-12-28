#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Protected Digital 12h Clock
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczny cyfrowy zegar 12h (AM/PM) na czystej czerni z blokadą hasłem.
EN: Protected minimalist 12-hour digital clock screensaver on pure black with password unlock.
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import json
import locale
import math
import os
from pathlib import Path
import platform
import subprocess  # nosec B404
import sys
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"

# Wybór języka: "auto" (wg systemu / SAKS_LANG) | "pl" | "en"
LANGUAGE = "auto"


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


LANG = _resolve_language()
IS_PL = LANG == "pl"

# Słownik komunikatów interfejsu (100% PL albo 100% EN)
UI_TEXT: dict[str, str] = (
    {
        "guard_title": "SAKS Beta",
        "guard_ask": "Czy uruchomić login.py?",
        "guard_missing": "Nie znaleziono pliku login.py.",
        "cfg_missing": "Nie znaleziono pliku konfiguracyjnego:\n{path}",
        "cfg_err_title": "SAKS Beta - Chroniony wygaszacz",
        "cfg_err_body": (
            "Nie można uruchomić chronionego wygaszacza.\n"
            "Nie udało się wczytać konfiguracji hasła:\n\n{exc}"
        ),
        "win_title": "SAKS Beta - Zegar cyfrowy 12h",
        "lock_notice": "Wygaszacz SAKS Beta jest chroniony hasłem",
        "panel_title": "SAKS Beta - Chroniony wygaszacz",
        "panel_desc": "Ten wygaszacz jest chroniony.\nWpisz hasło instalacyjne, aby odblokować.",
        "btn_show": "Pokaż",
        "btn_hide": "Ukryj",
        "btn_unlock": "Odblokuj",
        "btn_cancel": "Anuluj",
        "panel_hint": "Naciśnij Esc, aby wrócić do zegara",
        "err_empty": "Wpisz hasło.",
        "err_lockout": "Zbyt wiele błędnych prób. Spróbuj ponownie za {secs} s.",
        "err_wrong_one": "Nieprawidłowe hasło (została 1 próba przed pauzą).",
        "err_wrong_many": "Nieprawidłowe hasło (zostało {left} prób przed pauzą).",
    }
    if IS_PL
    else {
        "guard_title": "SAKS Beta",
        "guard_ask": "Do you want to run login.py?",
        "guard_missing": "Could not find login.py.",
        "cfg_missing": "Configuration file not found:\n{path}",
        "cfg_err_title": "SAKS Beta - Protected Screensaver",
        "cfg_err_body": (
            "Cannot start the protected screensaver.\n"
            "Password configuration could not be loaded:\n\n{exc}"
        ),
        "win_title": "SAKS Beta - Protected Screensaver",
        "lock_notice": "SAKS Beta screensaver is protected",
        "panel_title": "SAKS Beta - Protected Screensaver",
        "panel_desc": "This screensaver is protected.\nEnter your installation password to unlock.",
        "btn_show": "Show",
        "btn_hide": "Hide",
        "btn_unlock": "Unlock",
        "btn_cancel": "Cancel",
        "panel_hint": "Press Esc to return to the clock",
        "err_empty": "Please enter your password.",
        "err_lockout": "Too many failed attempts. Try again in {secs}s.",
        "err_wrong_one": "Incorrect password (1 attempt left before pause).",
        "err_wrong_many": "Incorrect password ({left} attempts left before pause).",
    }
)

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(UI_TEXT["guard_title"], UI_TEXT["guard_ask"]):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR))  # nosec B603
        else:
            messagebox.showerror(UI_TEXT["guard_title"], UI_TEXT["guard_missing"])

    _root.destroy()
    sys.exit()

# Parametry animacji i zachowania / Animation and behavior settings
FRAME_MS = 20
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Parametry blokady hasłem / Password lock settings
DEFAULT_PBKDF2_ITERATIONS = 100_000
UNLOCK_TIMEOUT_SEC = 20.0      # powrót do zegara po bezczynności w oknie hasła
MAX_FREE_ATTEMPTS = 5          # liczba błędnych prób przed krótką pauzą
LOCKOUT_SECONDS = 15           # czas pauzy po serii błędnych haseł

# Komunikat zabezpieczenia / Security notice
SHOW_LOCK_NOTICE = True
LOCK_NOTICE_POSITION = "auto"  # "auto" | "bottom" | "top"
LOCK_NOTICE_ALPHA = 0.72

# Wybór palety:
# "glacier"  (chłodna platyna + stalowy błękit)
# "sage"     (spokojna zgaszona szałwia + grafit)
# "nightred" (ciemniowa/astronomiczna czerwień nocna)
THEME = "glacier"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "glacier": {
        "digits": (166, 186, 206),
        "seconds": (106, 134, 160),
        "meridiem": (124, 162, 198),
        "colon": (104, 152, 198),
        "colon_dim": (28, 42, 56),
        "track": (26, 36, 48),
        "progress": (96, 152, 202),
        "date": (100, 124, 148),
        "brand": (90, 118, 146),
        "panel_tint": (22, 32, 44),
        "border": (40, 56, 74),
        "accent": (96, 152, 202),
        "btn_text": (8, 14, 22),
        "error": (214, 108, 104),
    },
    "sage": {
        "digits": (168, 186, 174),
        "seconds": (108, 132, 116),
        "meridiem": (132, 168, 144),
        "colon": (122, 162, 136),
        "colon_dim": (30, 42, 34),
        "track": (28, 38, 32),
        "progress": (126, 166, 140),
        "date": (104, 128, 112),
        "brand": (92, 120, 102),
        "panel_tint": (22, 32, 26),
        "border": (42, 58, 48),
        "accent": (130, 166, 142),
        "btn_text": (10, 16, 12),
        "error": (220, 116, 104),
    },
    "nightred": {
        "digits": (176, 68, 62),
        "seconds": (118, 44, 40),
        "meridiem": (168, 64, 58),
        "colon": (156, 56, 52),
        "colon_dim": (42, 14, 14),
        "track": (38, 14, 14),
        "progress": (158, 54, 48),
        "date": (126, 48, 44),
        "brand": (118, 46, 42),
        "panel_tint": (36, 14, 14),
        "border": (72, 28, 28),
        "accent": (178, 66, 60),
        "btn_text": (246, 236, 236),
        "error": (240, 142, 126),
    },
}

# Ustawienia zegara cyfrowego 12h / Digital 12h clock options
LEADING_ZERO = True            # True = "08:05" | False = "8:05"
SHOW_SECONDS = True            # mniejsze sekundy SS wyrównane do dolnej linii
SHOW_MERIDIEM = True           # wskaźnik AM / PM wyrównany do górnej krawędzi cyfr
BLINK_COLON = True             # pulsowanie dwukropka co sekundę
SMOOTH_COLON = True            # True = płynne wygaszanie | False = klasyczne mruganie
SHOW_PROGRESS_BAR = True       # cienka linia postępu sekundy pod godziną
SWEEP_PROGRESS = True          # True = płynny pasek sekundy | False = skok co 1 sekundę
SHOW_DATE = True               # minimalistyczna data nad godziną
SHOW_YEAR = False              # True = dołącz rok (np. "MON · 21 DEC 2026")
PIXEL_SHIFT = True             # delikatne przesunięcie co minutę (ochrona OLED)
PIXEL_SHIFT_PX = 8             # maksymalny zasięg przesunięcia w pikselach

# Stały podpis Kajotte Studio / Static brand watermark
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "under_clock"  # "under_clock" | "top" | "bottom"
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


def _parse_password_record(rec: dict[str, object]) -> tuple[bytes, bytes, int] | None:
    """Parsuje rekord PBKDF2-HMAC-SHA256 (pola: salt + password_hash/hash + opcj. iterations/algorithm)."""
    salt_val = rec.get("salt")
    hash_val = rec.get("password_hash") or rec.get("hash")
    if not isinstance(salt_val, str) or not isinstance(hash_val, str):
        return None

    alg_val = rec.get("algorithm")
    if isinstance(alg_val, str) and alg_val.strip():
        alg_norm = alg_val.strip().lower().replace("-", "_")
        if alg_norm not in ("pbkdf2_hmac_sha256", "pbkdf2_sha256"):
            return None

    raw_iter = rec.get("iterations", DEFAULT_PBKDF2_ITERATIONS)
    if isinstance(raw_iter, bool) or not isinstance(raw_iter, int) or raw_iter < 1:
        return None

    try:
        salt_bytes = bytes.fromhex(salt_val.strip())
        hash_bytes = bytes.fromhex(hash_val.strip())
    except ValueError:
        return None

    if not salt_bytes or not hash_bytes:
        return None
    return (salt_bytes, hash_bytes, raw_iter)


def _load_password_record(config_path: Path) -> tuple[bytes, bytes, int]:
    """Odczytuje sól, hash i liczbę iteracji z pliku data/config/saks_config.json."""
    if not config_path.is_file():
        raise FileNotFoundError(UI_TEXT["cfg_missing"].format(path=config_path))

    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Invalid JSON root structure in saks_config.json.")

    candidates: list[object] = [data]
    for section_key in ("password", "security", "auth", "credentials"):
        nested = data.get(section_key)
        if isinstance(nested, dict):
            candidates.append(nested)

    for candidate in candidates:
        if isinstance(candidate, dict):
            parsed = _parse_password_record(candidate)
            if parsed is not None:
                return parsed

    raise ValueError(
        "No valid PBKDF2-HMAC-SHA256 password record found in saks_config.json."
    )


def _verify_password(
    password: str,
    salt: bytes,
    expected_hash: bytes,
    iterations: int,
) -> bool:
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
        dklen=len(expected_hash),
    )
    return hmac.compare_digest(derived, expected_hash)


def _resolve_lock_position() -> str:
    mode = LOCK_NOTICE_POSITION.strip().lower()
    if mode in ("top", "bottom"):
        return mode
    if SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom":
        return "top"
    return "bottom"


def _format_date(now: datetime.datetime) -> str:
    if IS_PL:
        base = f"{WEEKDAYS_PL[now.weekday()]} · {now.day:02d}.{now.month:02d}"
        return f"{base}.{now.year}" if SHOW_YEAR else base
    base = f"{WEEKDAYS_EN[now.weekday()]} · {now.day:02d} {MONTHS_EN[now.month - 1]}"
    return f"{base} {now.year}" if SHOW_YEAR else base


def _format_time_12h(now: datetime.datetime) -> tuple[str, str, str, str]:
    hour_24 = now.hour
    mer_str = "AM" if hour_24 < 12 else "PM"
    hour_12 = hour_24 % 12 or 12
    hour_str = f"{hour_12:02d}" if LEADING_ZERO else f"{hour_12}"
    return hour_str, f"{now.minute:02d}", f"{now.second:02d}", mer_str


def _pixel_shift_offset(now: datetime.datetime) -> tuple[float, float]:
    if not PIXEL_SHIFT or PIXEL_SHIFT_PX <= 0:
        return (0.0, 0.0)
    idx = now.hour * 60 + now.minute
    amp = float(PIXEL_SHIFT_PX)
    dx = round(math.sin(idx * 0.73) * amp)
    dy = round(math.cos(idx * 0.41) * amp * 0.65)
    return (float(dx), float(dy))


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["glacier"])

COL_DIGITS = _rgb_hex(_PAL["digits"])
COL_SECONDS = _rgb_hex(_PAL["seconds"])
COL_MERIDIEM = _rgb_hex(_PAL["meridiem"])
_COLON_ON_RGB = _PAL["colon"]
_COLON_OFF_RGB = _PAL["colon_dim"]
COL_COLON = _rgb_hex(_COLON_ON_RGB)
COL_TRACK = _rgb_hex(_PAL["track"])
COL_PROGRESS = _rgb_hex(_PAL["progress"])
COL_DATE = _rgb_hex(_PAL["date"])
COL_BRAND = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_ALPHA)
COL_BRAND_LINE = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_LINE_ALPHA)
COL_LOCK_NOTICE = _blend_rgb(_PAL["brand"], _BG_RGB, LOCK_NOTICE_ALPHA)

# Kolory panelu odblokowania dopasowane do aktywnej palety
COL_PANEL_BG = _blend_rgb(_PAL["panel_tint"], _BG_RGB, 0.56)
COL_PANEL_BORDER = _rgb_hex(_PAL["border"])
COL_ENTRY_BG = _blend_rgb(_PAL["panel_tint"], _BG_RGB, 0.28)
COL_TEXT_PRIMARY = _rgb_hex(_PAL["digits"])
COL_TEXT_MUTED = _rgb_hex(_PAL["date"])
COL_ACCENT = _rgb_hex(_PAL["accent"])
COL_ACCENT_ACTIVE = _blend_rgb(_PAL["accent"], (255, 255, 255), 0.14)
COL_BTN_TEXT = _rgb_hex(_PAL["btn_text"])
COL_ERROR = _rgb_hex(_PAL["error"])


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
        candidates = ("Cascadia Mono", "Consolas", "Courier New")
    elif system == "Darwin":
        candidates = ("Menlo", "Monaco", "Courier New")
    else:
        candidates = ("DejaVu Sans Mono", "Liberation Mono", "Ubuntu Mono", "Courier")
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return "TkFixedFont"


def run_protected_digital_clock() -> None:
    try:
        pw_salt, pw_hash, pw_iterations = _load_password_record(CONFIG_PATH)
    except Exception as exc:
        err_root = tk.Tk()
        err_root.withdraw()
        messagebox.showerror(
            UI_TEXT["cfg_err_title"],
            UI_TEXT["cfg_err_body"].format(exc=exc),
        )
        err_root.destroy()
        return

    lock_pos = _resolve_lock_position()

    root = tk.Tk()
    root.title(UI_TEXT["win_title"])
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
        "unlock_visible": False,
        "show_password": False,
        "failed_attempts": 0,
        "lockout_until": 0.0,
        "grace_until": time.monotonic() + MOTION_GRACE_SEC,
        "job": None,
        "idle_job": None,
        "lockout_job": None,
        "flash_job": None,
        "start_time": time.monotonic(),
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "cx": 960.0,
        "cy": 540.0,
        "brand_scale": 1.0,
        "thin_width": 1,
        "main_px": 180,
        "main_ascent": 140.0,
        "main_descent": 36.0,
        "cap_h": 102.0,
        "sec_ascent": 48.0,
        "sec_descent": 12.0,
        "mer_ascent": 34.0,
        "mer_cap_h": 24.0,
        "date_h": 20.0,
        "brand_text_w": 120.0,
        "brand_text_h": 22.0,
        "lock_text_w": 220.0,
        "bar_x0": 0.0,
        "bar_y": 0.0,
        "bar_w": 300.0,
        "shift_x": 0.0,
        "shift_y": 0.0,
        "last_shift_key": (-1, -1),
        "main_font": None,
        "sec_font": None,
        "mer_font": None,
        "date_font": None,
        "brand_font": None,
        "lock_font": None,
        "hour_id": 0,
        "minute_id": 0,
        "colon_top_id": 0,
        "colon_bot_id": 0,
        "sec_id": None,
        "mer_id": None,
        "prog_bg_id": None,
        "prog_fg_id": None,
        "date_id": None,
        "brand_id": None,
        "brand_line_id": None,
        "lock_text_id": None,
        "lock_body_id": None,
        "lock_shackle_id": None,
        "lock_keyhole_id": None,
        "last_hour": "",
        "last_min": "",
        "last_sec": "",
        "last_mer": "",
        "last_date": "",
        "last_colon_step": -1,
        "last_prog_px": -1.0,
    }

    # --- Panel odblokowania (ukryty do czasu wybudzenia) ---
    pw_var = tk.StringVar(root)
    status_var = tk.StringVar(root, value="")

    panel = tk.Frame(
        root,
        bg=COL_PANEL_BG,
        highlightthickness=1,
        highlightbackground=COL_PANEL_BORDER,
        bd=0,
        padx=32,
        pady=26,
    )

    icon_canvas = tk.Canvas(
        panel,
        width=38,
        height=38,
        bg=COL_PANEL_BG,
        highlightthickness=0,
        bd=0,
    )
    icon_canvas.pack(pady=(0, 10))
    icon_canvas.create_arc(
        12.2, 8.2, 25.8, 21.8,
        start=0, extent=180,
        style=tk.ARC,
        outline=COL_ACCENT,
        width=2,
    )
    icon_canvas.create_rectangle(
        9, 15, 29, 30,
        fill="",
        outline=COL_ACCENT,
        width=2,
    )
    icon_canvas.create_oval(
        17, 20, 21, 24,
        fill=COL_ACCENT,
        outline="",
    )
    icon_canvas.create_line(
        19, 23, 19, 27,
        fill=COL_ACCENT,
        width=2,
        capstyle=tk.ROUND,
    )

    tk.Label(
        panel,
        text=UI_TEXT["panel_title"],
        bg=COL_PANEL_BG,
        fg=COL_TEXT_PRIMARY,
        font=(ui_family, 13, "bold"),
    ).pack()

    tk.Label(
        panel,
        text=UI_TEXT["panel_desc"],
        bg=COL_PANEL_BG,
        fg=COL_TEXT_MUTED,
        font=(ui_family, 10),
        justify="center",
    ).pack(pady=(6, 18))

    entry_box = tk.Frame(
        panel,
        bg=COL_ENTRY_BG,
        highlightthickness=1,
        highlightbackground=COL_PANEL_BORDER,
        highlightcolor=COL_ACCENT,
        bd=0,
    )
    entry_box.pack(fill="x")

    pw_entry = tk.Entry(
        entry_box,
        textvariable=pw_var,
        show="•",
        width=22,
        bg=COL_ENTRY_BG,
        fg=COL_TEXT_PRIMARY,
        insertbackground=COL_ACCENT,
        disabledbackground=COL_ENTRY_BG,
        disabledforeground=COL_TEXT_MUTED,
        relief="flat",
        bd=0,
        highlightthickness=0,
        font=(mono_family, 12),
    )
    pw_entry.pack(side="left", fill="x", expand=True, padx=(10, 4), pady=8)

    toggle_btn = tk.Button(
        entry_box,
        text=UI_TEXT["btn_show"],
        bg=COL_ENTRY_BG,
        fg=COL_TEXT_MUTED,
        activebackground=COL_ENTRY_BG,
        activeforeground=COL_TEXT_PRIMARY,
        relief="flat",
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        font=(ui_family, 9),
        padx=8,
    )
    toggle_btn.pack(side="right", fill="y")

    status_lbl = tk.Label(
        panel,
        textvariable=status_var,
        bg=COL_PANEL_BG,
        fg=COL_ERROR,
        font=(ui_family, 9),
        height=2,
        wraplength=290,
        justify="center",
    )
    status_lbl.pack(fill="x", pady=(8, 8))

    btn_row = tk.Frame(panel, bg=COL_PANEL_BG)
    btn_row.pack()

    unlock_btn = tk.Button(
        btn_row,
        text=UI_TEXT["btn_unlock"],
        bg=COL_ACCENT,
        fg=COL_BTN_TEXT,
        activebackground=COL_ACCENT_ACTIVE,
        activeforeground=COL_BTN_TEXT,
        disabledforeground=COL_TEXT_MUTED,
        relief="flat",
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        font=(ui_family, 10, "bold"),
        padx=22,
        pady=7,
    )
    unlock_btn.pack(side="left", padx=(0, 8))

    cancel_btn = tk.Button(
        btn_row,
        text=UI_TEXT["btn_cancel"],
        bg=COL_PANEL_BG,
        fg=COL_TEXT_MUTED,
        activebackground=COL_PANEL_BG,
        activeforeground=COL_TEXT_PRIMARY,
        relief="flat",
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        font=(ui_family, 10),
        padx=14,
        pady=7,
    )
    cancel_btn.pack(side="left")

    tk.Label(
        panel,
        text=UI_TEXT["panel_hint"],
        bg=COL_PANEL_BG,
        fg=COL_BRAND,
        font=(ui_family, 8),
    ).pack(pady=(14, 0))

    # --- Pomocnicze funkcje timera i panelu ---
    def _cancel_job(key: str) -> None:
        job = state.get(key)
        if job is not None:
            try:
                root.after_cancel(str(job))
            except tk.TclError:
                pass
            state[key] = None

    def _is_locked_out() -> bool:
        return time.monotonic() < float(state["lockout_until"])

    def _focus_entry() -> None:
        if state["closed"] or not state["unlock_visible"] or _is_locked_out():
            return
        try:
            pw_entry.focus_set()
        except tk.TclError:
            pass

    def _restore_entry_border() -> None:
        state["flash_job"] = None
        if state["closed"]:
            return
        try:
            has_focus = root.focus_get() is pw_entry
        except (tk.TclError, KeyError):
            has_focus = False
        border = COL_ACCENT if has_focus else COL_PANEL_BORDER
        try:
            entry_box.configure(highlightbackground=border)
        except tk.TclError:
            pass

    def _flash_error_border() -> None:
        _cancel_job("flash_job")
        try:
            entry_box.configure(highlightbackground=COL_ERROR)
        except tk.TclError:
            pass
        state["flash_job"] = root.after(1200, _restore_entry_border)

    def _reset_idle_timer() -> None:
        _cancel_job("idle_job")
        if state["closed"] or not state["unlock_visible"] or _is_locked_out():
            return
        state["idle_job"] = root.after(int(UNLOCK_TIMEOUT_SEC * 1000), hide_unlock_panel)

    def _update_lockout_ui() -> None:
        state["lockout_job"] = None
        if state["closed"]:
            return
        remaining = float(state["lockout_until"]) - time.monotonic()
        if remaining > 0.0:
            secs = max(1, math.ceil(remaining))
            status_var.set(UI_TEXT["err_lockout"].format(secs=secs))
            try:
                pw_entry.configure(state="disabled")
                unlock_btn.configure(state="disabled")
            except tk.TclError:
                pass
            state["lockout_job"] = root.after(250, _update_lockout_ui)
            return

        state["lockout_until"] = 0.0
        state["failed_attempts"] = 0
        try:
            pw_entry.configure(state="normal")
            unlock_btn.configure(state="normal")
        except tk.TclError:
            pass
        status_var.set("")
        if state["unlock_visible"]:
            _focus_entry()
            _reset_idle_timer()

    def _toggle_password() -> None:
        showing = not bool(state["show_password"])
        state["show_password"] = showing
        pw_entry.configure(show="" if showing else "•")
        toggle_btn.configure(text=UI_TEXT["btn_hide"] if showing else UI_TEXT["btn_show"])
        _focus_entry()
        _reset_idle_timer()

    def _attempt_unlock(_event: object = None) -> str:
        if state["closed"] or not state["unlock_visible"] or _is_locked_out():
            return "break"

        candidate = pw_var.get()
        if not candidate:
            status_var.set(UI_TEXT["err_empty"])
            _flash_error_border()
            _reset_idle_timer()
            return "break"

        if _verify_password(candidate, pw_salt, pw_hash, pw_iterations):
            pw_var.set("")
            close_saver()
            return "break"

        pw_var.set("")
        attempts = int(state["failed_attempts"]) + 1
        state["failed_attempts"] = attempts
        _flash_error_border()

        if attempts >= MAX_FREE_ATTEMPTS:
            state["lockout_until"] = time.monotonic() + LOCKOUT_SECONDS
            _cancel_job("idle_job")
            _update_lockout_ui()
        else:
            left = MAX_FREE_ATTEMPTS - attempts
            msg = (
                UI_TEXT["err_wrong_one"]
                if left == 1
                else UI_TEXT["err_wrong_many"].format(left=left)
            )
            status_var.set(msg)
            _focus_entry()
            _reset_idle_timer()
        return "break"

    def show_unlock_panel() -> None:
        if state["closed"] or state["unlock_visible"]:
            return
        state["unlock_visible"] = True
        state["show_password"] = False
        pw_var.set("")
        pw_entry.configure(show="•")
        toggle_btn.configure(text=UI_TEXT["btn_show"])

        if _is_locked_out():
            _update_lockout_ui()
        else:
            status_var.set("")
            pw_entry.configure(state="normal")
            unlock_btn.configure(state="normal")

        try:
            root.configure(cursor="")
            canvas.configure(cursor="")
        except tk.TclError:
            pass

        panel.place(relx=0.5, rely=0.5, anchor="center")
        panel.lift()
        _reset_idle_timer()
        root.after(20, _focus_entry)

    def hide_unlock_panel(_event: object = None) -> str:
        if state["closed"] or not state["unlock_visible"]:
            return "break"
        _cancel_job("idle_job")
        _cancel_job("flash_job")
        state["unlock_visible"] = False
        pw_var.set("")
        if not _is_locked_out():
            status_var.set("")
        panel.place_forget()
        entry_box.configure(highlightbackground=COL_PANEL_BORDER)
        state["mouse_anchor"] = None
        state["grace_until"] = time.monotonic() + MOTION_GRACE_SEC

        try:
            root.configure(cursor="none")
            canvas.configure(cursor="none")
            root.focus_force()
        except tk.TclError:
            pass
        return "break"

    toggle_btn.configure(command=_toggle_password)
    unlock_btn.configure(command=_attempt_unlock)
    cancel_btn.configure(command=hide_unlock_panel)
    pw_entry.bind("<Return>", _attempt_unlock)
    pw_entry.bind("<Escape>", hide_unlock_panel)
    pw_entry.bind(
        "<FocusIn>",
        lambda _e: entry_box.configure(highlightbackground=COL_ACCENT),
    )
    pw_entry.bind(
        "<FocusOut>",
        lambda _e: entry_box.configure(highlightbackground=COL_PANEL_BORDER),
    )

    # --- Typografia i geometria zegara cyfrowego 12h ---
    def _configure_fonts(sw: float, sh: float) -> None:
        main_font = state.get("main_font")
        sec_font = state.get("sec_font")
        mer_font = state.get("mer_font")
        date_font = state.get("date_font")
        brand_font = state.get("brand_font")
        lock_font = state.get("lock_font")

        target_px = max(48, min(320, int(round(min(sw * 0.165, sh * 0.30)))))

        def _apply_clock_px(px: int) -> float:
            sec_px = max(16, int(round(px * 0.34)))
            mer_px = max(13, int(round(px * 0.22)))
            if isinstance(main_font, tkfont.Font):
                main_font.configure(size=-px)
            if isinstance(sec_font, tkfont.Font):
                sec_font.configure(size=-sec_px)
            if isinstance(mer_font, tkfont.Font):
                mer_font.configure(size=-mer_px)
            w_hh = float(main_font.measure("88")) if isinstance(main_font, tkfont.Font) else px * 1.2
            w_mm = w_hh
            colon_w = px * 0.36
            side_w = 0.0
            if SHOW_SECONDS and isinstance(sec_font, tkfont.Font):
                side_w = max(side_w, float(sec_font.measure("88")))
            if SHOW_MERIDIEM and isinstance(mer_font, tkfont.Font):
                side_w = max(side_w, float(mer_font.measure("AM")), float(mer_font.measure("PM")))
            side_block = (px * 0.14 + side_w) if side_w > 0.0 else 0.0
            return w_hh + colon_w + w_mm + side_block

        total_w = _apply_clock_px(target_px)
        max_w = sw * 0.82
        if total_w > max_w and total_w > 0.0:
            target_px = max(36, int(target_px * (max_w / total_w)))
            _apply_clock_px(target_px)

        state["main_px"] = target_px
        if isinstance(main_font, tkfont.Font):
            m_asc = float(main_font.metrics("ascent"))
            m_desc = float(main_font.metrics("descent"))
            state["main_ascent"] = m_asc
            state["main_descent"] = m_desc
            state["cap_h"] = m_asc * 0.73
        if isinstance(sec_font, tkfont.Font):
            state["sec_ascent"] = float(sec_font.metrics("ascent"))
            state["sec_descent"] = float(sec_font.metrics("descent"))
        if isinstance(mer_font, tkfont.Font):
            mer_asc = float(mer_font.metrics("ascent"))
            state["mer_ascent"] = mer_asc
            state["mer_cap_h"] = mer_asc * 0.73

        bs = float(state["brand_scale"])
        if isinstance(date_font, tkfont.Font):
            date_font.configure(size=-max(13, int(round(18.0 * bs))))
            state["date_h"] = max(14.0, float(date_font.metrics("linespace")))
        if isinstance(brand_font, tkfont.Font):
            brand_font.configure(size=-max(14, int(round(18.0 * bs))))
            state["brand_text_w"] = max(48.0, float(brand_font.measure(BRAND_TEXT)))
            state["brand_text_h"] = max(14.0, float(brand_font.metrics("linespace")))
        if isinstance(lock_font, tkfont.Font):
            lock_font.configure(size=-max(12, int(round(14.0 * bs))))
            state["lock_text_w"] = max(80.0, float(lock_font.measure(UI_TEXT["lock_notice"])))

    def _compute_metrics(sw: float, sh: float) -> None:
        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = sh * 0.485
        state["brand_scale"] = max(0.76, min(1.38, sh / 1080.0))
        state["thin_width"] = 1 if sh <= 1440.0 else 2
        _configure_fonts(sw, sh)

    def _position_lock_notice() -> None:
        text_id = state.get("lock_text_id")
        if text_id is None:
            return
        sw = float(state["sw"])
        sh = float(state["sh"])
        bs = float(state["brand_scale"])
        thin_w = int(state["thin_width"])
        text_w = float(state["lock_text_w"])

        body_w = max(9.0, 11.4 * bs)
        body_h = max(6.8, 8.6 * bs)
        shackle_r = body_w * 0.34
        gap = max(7.0, 9.0 * bs)
        total_w = body_w + gap + text_w
        start_x = (sw - total_w) * 0.5

        ly = max(30.0, sh * 0.048) if lock_pos == "top" else sh - max(32.0, sh * 0.050)
        icon_cx = start_x + body_w * 0.5
        body_top = ly - (body_h - shackle_r) * 0.5
        body_bot = body_top + body_h

        shackle_id = state.get("lock_shackle_id")
        if shackle_id is not None:
            canvas.coords(
                int(shackle_id),
                icon_cx - shackle_r, body_top - shackle_r,
                icon_cx + shackle_r, body_top + shackle_r,
            )
            canvas.itemconfigure(int(shackle_id), width=thin_w)

        body_id = state.get("lock_body_id")
        if body_id is not None:
            canvas.coords(
                int(body_id),
                icon_cx - body_w * 0.5, body_top,
                icon_cx + body_w * 0.5, body_bot,
            )
            canvas.itemconfigure(int(body_id), width=thin_w)

        keyhole_id = state.get("lock_keyhole_id")
        if keyhole_id is not None:
            kr = max(1.0, 1.3 * bs)
            ky = body_top + body_h * 0.52
            canvas.coords(
                int(keyhole_id),
                icon_cx - kr, ky - kr,
                icon_cx + kr, ky + kr,
            )

        canvas.coords(int(text_id), start_x + body_w + gap, ly)

    def _position_clock_group(hour_str: str) -> None:
        main_font = state.get("main_font")
        sec_font = state.get("sec_font")
        mer_font = state.get("mer_font")
        if not isinstance(main_font, tkfont.Font):
            return

        sw = float(state["sw"])
        sh = float(state["sh"])
        cx = float(state["cx"]) + float(state["shift_x"])
        cy = float(state["cy"]) + float(state["shift_y"])
        main_px = float(state["main_px"])
        main_desc = float(state["main_descent"])
        cap_h = float(state["cap_h"])
        sec_desc = float(state["sec_descent"])
        mer_asc = float(state["mer_ascent"])
        mer_cap_h = float(state["mer_cap_h"])
        bs = float(state["brand_scale"])
        thin_w = int(state["thin_width"])

        w_hh = float(main_font.measure(hour_str))
        w_mm = float(main_font.measure("88"))
        colon_gap = main_px * 0.135
        dot_r = max(3.0, main_px * 0.044)
        colon_w = colon_gap * 2.0 + dot_r * 2.0

        side_w = 0.0
        if SHOW_SECONDS and isinstance(sec_font, tkfont.Font):
            side_w = max(side_w, float(sec_font.measure("88")))
        if SHOW_MERIDIEM and isinstance(mer_font, tkfont.Font):
            side_w = max(side_w, float(mer_font.measure("AM")), float(mer_font.measure("PM")))
        side_gap = (main_px * 0.135) if side_w > 0.0 else 0.0

        total_w = w_hh + colon_w + w_mm + side_gap + side_w
        left_x = cx - total_w * 0.5
        base_y = cy + cap_h * 0.5
        cap_top = base_y - cap_h

        main_y = base_y + main_desc
        canvas.coords(int(state["hour_id"]), left_x, main_y)

        colon_cx = left_x + w_hh + colon_gap + dot_r
        dot_top_y = cap_top + cap_h * 0.30
        dot_bot_y = cap_top + cap_h * 0.70
        canvas.coords(
            int(state["colon_top_id"]),
            colon_cx - dot_r, dot_top_y - dot_r,
            colon_cx + dot_r, dot_top_y + dot_r,
        )
        canvas.coords(
            int(state["colon_bot_id"]),
            colon_cx - dot_r, dot_bot_y - dot_r,
            colon_cx + dot_r, dot_bot_y + dot_r,
        )

        min_x = left_x + w_hh + colon_w
        canvas.coords(int(state["minute_id"]), min_x, main_y)

        side_x = min_x + w_mm + side_gap
        mer_id = state.get("mer_id")
        if mer_id is not None:
            mer_y = cap_top - (mer_asc - mer_cap_h)
            canvas.coords(int(mer_id), side_x, mer_y)

        sec_id = state.get("sec_id")
        if sec_id is not None:
            sec_y = base_y + sec_desc
            canvas.coords(int(sec_id), side_x, sec_y)

        date_id = state.get("date_id")
        if date_id is not None:
            date_gap = max(24.0, main_px * 0.24)
            date_y = cap_top - date_gap - float(state["date_h"]) * 0.5
            canvas.coords(int(date_id), cx, date_y)

        bar_y = base_y + max(22.0, main_px * 0.17)
        bar_w = max(120.0, total_w)
        bar_x0 = left_x
        state["bar_x0"] = bar_x0
        state["bar_y"] = bar_y
        state["bar_w"] = bar_w

        prog_bg = state.get("prog_bg_id")
        prog_fg = state.get("prog_fg_id")
        bar_h = max(1, int(round(1.6 * bs)))
        if prog_bg is not None:
            canvas.coords(int(prog_bg), bar_x0, bar_y, bar_x0 + bar_w, bar_y)
            canvas.itemconfigure(int(prog_bg), width=bar_h)
        if prog_fg is not None:
            canvas.itemconfigure(int(prog_fg), width=bar_h)

        brand_id = state.get("brand_id")
        if brand_id is not None:
            pos_mode = BRAND_POSITION.strip().lower()
            half_w = float(state["brand_text_w"]) * 0.5
            text_h = float(state["brand_text_h"])
            if pos_mode == "top":
                bx = sw * 0.5
                by = max(32.0, sh * 0.052)
            elif pos_mode == "bottom":
                bx = sw * 0.5
                by = sh - max(32.0, sh * 0.052)
            else:
                bx = cx
                under_gap = max(28.0, main_px * 0.22)
                by = (bar_y if SHOW_PROGRESS_BAR else base_y) + under_gap + text_h * 0.5

            canvas.coords(int(brand_id), bx, by)
            line_id = state.get("brand_line_id")
            if line_id is not None:
                line_half_w = max(22.0, half_w * 0.78)
                line_y = by + text_h * 0.5 + max(4.0, 5.0 * bs)
                canvas.coords(
                    int(line_id),
                    bx - line_half_w, line_y,
                    bx + line_half_w, line_y,
                )
                canvas.itemconfigure(int(line_id), width=thin_w)

        _position_lock_notice()

    def _draw_clock(now: datetime.datetime, force_layout: bool = False) -> None:
        hour_str, min_str, sec_str, mer_str = _format_time_12h(now)

        shift_key = (now.hour, now.minute)
        layout_needed = force_layout
        if shift_key != state["last_shift_key"]:
            state["last_shift_key"] = shift_key
            sx, sy = _pixel_shift_offset(now)
            if sx != state["shift_x"] or sy != state["shift_y"]:
                state["shift_x"] = sx
                state["shift_y"] = sy
                layout_needed = True

        if hour_str != state["last_hour"]:
            prev_len = len(str(state["last_hour"]))
            state["last_hour"] = hour_str
            canvas.itemconfigure(int(state["hour_id"]), text=hour_str)
            if len(hour_str) != prev_len:
                layout_needed = True

        if min_str != state["last_min"]:
            state["last_min"] = min_str
            canvas.itemconfigure(int(state["minute_id"]), text=min_str)

        sec_id = state.get("sec_id")
        if sec_id is not None and sec_str != state["last_sec"]:
            state["last_sec"] = sec_str
            canvas.itemconfigure(int(sec_id), text=sec_str)

        mer_id = state.get("mer_id")
        if mer_id is not None and mer_str != state["last_mer"]:
            state["last_mer"] = mer_str
            canvas.itemconfigure(int(mer_id), text=mer_str)

        date_id = state.get("date_id")
        if date_id is not None:
            date_str = _format_date(now)
            if date_str != state["last_date"]:
                state["last_date"] = date_str
                canvas.itemconfigure(int(date_id), text=date_str)

        if layout_needed:
            _position_clock_group(hour_str)
            state["last_prog_px"] = -1.0

        if BLINK_COLON:
            sec_frac = now.microsecond * 1e-6
            if SMOOTH_COLON:
                pulse = math.cos(sec_frac * math.tau) * 0.5 + 0.5
                step = int(round(pulse * 28.0))
                if step != state["last_colon_step"]:
                    state["last_colon_step"] = step
                    col = _blend_rgb(_COLON_ON_RGB, _COLON_OFF_RGB, step / 28.0)
                    canvas.itemconfigure(int(state["colon_top_id"]), fill=col)
                    canvas.itemconfigure(int(state["colon_bot_id"]), fill=col)
            else:
                step = 1 if sec_frac < 0.5 else 0
                if step != state["last_colon_step"]:
                    state["last_colon_step"] = step
                    col = _rgb_hex(_COLON_ON_RGB if step else _COLON_OFF_RGB)
                    canvas.itemconfigure(int(state["colon_top_id"]), fill=col)
                    canvas.itemconfigure(int(state["colon_bot_id"]), fill=col)

        prog_fg = state.get("prog_fg_id")
        if prog_fg is not None:
            sec_val = now.second + (now.microsecond * 1e-6 if SWEEP_PROGRESS else 0.0)
            bar_w = float(state["bar_w"])
            prog_px = bar_w * (sec_val / 60.0)
            if abs(prog_px - float(state["last_prog_px"])) >= 0.45:
                state["last_prog_px"] = prog_px
                bx0 = float(state["bar_x0"])
                by = float(state["bar_y"])
                if prog_px < 1.0:
                    canvas.itemconfigure(int(prog_fg), state="hidden")
                else:
                    canvas.coords(int(prog_fg), bx0, by, bx0 + prog_px, by)
                    canvas.itemconfigure(int(prog_fg), state="normal")

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))

        state["main_font"] = tkfont.Font(root=root, family=mono_family, size=-180, weight="normal")
        state["sec_font"] = tkfont.Font(root=root, family=mono_family, size=-60, weight="normal")
        state["mer_font"] = tkfont.Font(root=root, family=ui_family, size=-38, weight="bold")
        state["date_font"] = tkfont.Font(root=root, family=mono_family, size=-18, weight="normal")
        state["brand_font"] = tkfont.Font(root=root, family=ui_family, size=-18, weight="normal")
        state["lock_font"] = tkfont.Font(root=root, family=ui_family, size=-14, weight="normal")

        _compute_metrics(sw, sh)

        state["hour_id"] = canvas.create_text(
            0, 0, text="", font=state["main_font"], fill=COL_DIGITS, anchor="sw"
        )
        state["colon_top_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_COLON, outline=""
        )
        state["colon_bot_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_COLON, outline=""
        )
        state["minute_id"] = canvas.create_text(
            0, 0, text="", font=state["main_font"], fill=COL_DIGITS, anchor="sw"
        )
        if SHOW_MERIDIEM:
            state["mer_id"] = canvas.create_text(
                0, 0, text="", font=state["mer_font"], fill=COL_MERIDIEM, anchor="nw"
            )
        if SHOW_SECONDS:
            state["sec_id"] = canvas.create_text(
                0, 0, text="", font=state["sec_font"], fill=COL_SECONDS, anchor="sw"
            )
        if SHOW_DATE:
            state["date_id"] = canvas.create_text(
                0, 0, text="", font=state["date_font"], fill=COL_DATE, anchor="center"
            )
        if SHOW_PROGRESS_BAR:
            state["prog_bg_id"] = canvas.create_line(
                0, 0, 1, 0, fill=COL_TRACK, width=2, capstyle=tk.ROUND
            )
            state["prog_fg_id"] = canvas.create_line(
                0, 0, 1, 0, fill=COL_PROGRESS, width=2, capstyle=tk.ROUND
            )
        if SHOW_BRAND:
            if SHOW_BRAND_LINE:
                state["brand_line_id"] = canvas.create_line(
                    0, 0, 1, 0, fill=COL_BRAND_LINE, width=1, capstyle=tk.ROUND
                )
            state["brand_id"] = canvas.create_text(
                0, 0, text=BRAND_TEXT, font=state["brand_font"], fill=COL_BRAND, anchor="center"
            )
        if SHOW_LOCK_NOTICE:
            state["lock_shackle_id"] = canvas.create_arc(
                0, 0, 1, 1,
                start=0, extent=180,
                style=tk.ARC,
                outline=COL_LOCK_NOTICE,
                width=int(state["thin_width"]),
            )
            state["lock_body_id"] = canvas.create_rectangle(
                0, 0, 1, 1,
                fill="",
                outline=COL_LOCK_NOTICE,
                width=int(state["thin_width"]),
            )
            state["lock_keyhole_id"] = canvas.create_oval(
                0, 0, 1, 1,
                fill=COL_LOCK_NOTICE,
                outline="",
            )
            state["lock_text_id"] = canvas.create_text(
                0, 0,
                text=UI_TEXT["lock_notice"],
                font=state["lock_font"],
                fill=COL_LOCK_NOTICE,
                anchor="w",
            )

        _draw_clock(datetime.datetime.now(), force_layout=True)

        state["ready"] = True
        state["job"] = root.after(FRAME_MS if (SWEEP_PROGRESS or SMOOTH_COLON) else 100, tick)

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
        _draw_clock(datetime.datetime.now(), force_layout=True)

    def close_saver() -> None:
        if state["closed"]:
            return
        state["closed"] = True
        for key in ("job", "idle_job", "lockout_job", "flash_job"):
            _cancel_job(key)
        try:
            root.destroy()
        except tk.TclError:
            pass

    def _ignore_close() -> None:
        if not state["unlock_visible"]:
            show_unlock_panel()

    def on_key(event: tk.Event) -> str | None:
        if state["unlock_visible"]:
            if event.keysym == "Escape":
                return hide_unlock_panel()
            _reset_idle_timer()
            return None
        if time.monotonic() - float(state["start_time"]) >= KEY_GRACE_SEC:
            show_unlock_panel()
            return "break"
        return None

    def on_button(_event: tk.Event) -> str | None:
        if state["unlock_visible"]:
            _reset_idle_timer()
            return None
        if time.monotonic() - float(state["start_time"]) >= KEY_GRACE_SEC:
            show_unlock_panel()
            return "break"
        return None

    def on_motion(event: tk.Event) -> None:
        if state["unlock_visible"]:
            _reset_idle_timer()
            return
        if time.monotonic() < float(state["grace_until"]):
            return
        anchor = state["mouse_anchor"]
        pos = (event.x_root, event.y_root)
        if anchor is None:
            state["mouse_anchor"] = pos
            return
        ax, ay = anchor  # type: ignore[misc]
        if abs(pos[0] - ax) + abs(pos[1] - ay) > MOTION_THRESHOLD_PX:
            show_unlock_panel()

    def tick() -> None:
        if state["closed"]:
            return

        now_mono = time.monotonic()
        _draw_clock(datetime.datetime.now())

        elapsed_ms = int((time.monotonic() - now_mono) * 1000)
        base_ms = FRAME_MS if (SWEEP_PROGRESS or SMOOTH_COLON) else 100
        delay = max(4, base_ms - elapsed_ms)
        state["job"] = root.after(delay, tick)

    canvas.bind("<Configure>", _on_configure)
    root.bind("<Key>", on_key)
    root.bind("<Button>", on_button)
    root.bind("<Motion>", on_motion)
    root.protocol("WM_DELETE_WINDOW", _ignore_close)

    try:
        root.focus_force()
    except tk.TclError:
        pass

    state["job"] = root.after(60, _init_layout)
    root.mainloop()


if __name__ == "__main__":
    run_protected_digital_clock()