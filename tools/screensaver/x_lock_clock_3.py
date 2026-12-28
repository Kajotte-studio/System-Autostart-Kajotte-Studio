#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Protected Minimalist Analog Clock
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Minimalistyczny zegar wskazówkowy na czystej czerni z blokadą hasłem
EN: Protected minimalist analog clock screensaver on pure black with password unlock.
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
        "win_title": "SAKS Beta - Zegar wskazówkowy",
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
# "cobalt" (stalowy błękit + kobaltowy sekundnik)
# "copper" (ciemny grafit + szczotkowana miedź)
# "mono"   (minimalistyczny tytan i platyna)
THEME = "cobalt"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "cobalt": {
        "ring": (22, 30, 42),
        "tick_min": (42, 54, 70),
        "tick_hour": (90, 110, 136),
        "tick_cardinal": (124, 146, 174),
        "numeral": (68, 86, 110),
        "date": (96, 122, 152),
        "date_box": (36, 50, 68),
        "hour": (108, 128, 152),
        "minute": (152, 170, 192),
        "second": (68, 128, 192),
        "brand": (88, 116, 148),
        "accent": (68, 128, 192),
        "btn_text": (242, 246, 250),
        "error": (214, 106, 102),
    },
    "copper": {
        "ring": (34, 26, 22),
        "tick_min": (64, 50, 44),
        "tick_hour": (124, 100, 90),
        "tick_cardinal": (154, 126, 112),
        "numeral": (98, 78, 70),
        "date": (130, 104, 92),
        "date_box": (54, 42, 36),
        "hour": (136, 114, 104),
        "minute": (174, 152, 142),
        "second": (178, 108, 84),
        "brand": (136, 108, 96),
        "accent": (178, 108, 84),
        "btn_text": (18, 12, 10),
        "error": (224, 112, 102),
    },
    "mono": {
        "ring": (26, 28, 32),
        "tick_min": (52, 56, 60),
        "tick_hour": (112, 116, 124),
        "tick_cardinal": (148, 152, 158),
        "numeral": (86, 90, 96),
        "date": (114, 120, 128),
        "date_box": (44, 48, 54),
        "hour": (126, 130, 136),
        "minute": (172, 176, 182),
        "second": (196, 202, 210),
        "brand": (110, 116, 124),
        "accent": (150, 158, 170),
        "btn_text": (12, 14, 18),
        "error": (212, 104, 104),
    },
}

# Ustawienia tarczy i wskazówek / Dial and hand options
SWEEP_SECOND = True            # True = płynny ruch sekundnika | False = skok co 1 sekundę
SHOW_HAND_SLITS = True         # dyskretne wycięcie w środku wskazówki godzinowej i minutowej
SHOW_HOLLOW_RING = True        # puste kółko na sekundniku (zamiast pełnej kropki)
SHOW_DOUBLE_TWELVE = True      # podwójny cienki indeks na godzinie 12:00
SHOW_OUTER_RING = True         # pojedynczy cienki pierścień wokół tarczy
SHOW_NUMERALS = False          # True = dyskretne cyfry 12, 3, 6, 9
SHOW_DATE = True               # minimalistyczny datownik
SHOW_DATE_FRAME = True         # subtelna ramka okienka datownika (1 px)
DATE_COMPACT = False           # True = tylko dzień (np. "21") | False = dzień tygodnia i data
DATE_POSITION = "3h"           # "3h" (klasyczne okienko na 3:00) | "top" (oś 12:00) | "bottom" (dół ekranu)

# Stały podpis Kajotte Studio / Static brand watermark
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "dial_bottom"  # "dial_bottom" (oś 6:00) | "dial_top" | "bottom"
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
    brand_uses_bottom = SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom"
    date_uses_bottom = SHOW_DATE and DATE_POSITION.strip().lower() == "bottom"
    if brand_uses_bottom or date_uses_bottom:
        return "top"
    return "bottom"


def _format_date(now: datetime.datetime) -> str:
    if DATE_COMPACT:
        return f"{now.day:02d}"
    if IS_PL:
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
    """Minimalistyczna, lekko zwężana wskazówka batonowa."""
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


def _segment_points(
    cx: float,
    cy: float,
    rad: float,
    start: float,
    end: float,
) -> tuple[float, float, float, float]:
    ux, uy = math.sin(rad), -math.cos(rad)
    return (
        cx + ux * start, cy + uy * start,
        cx + ux * end,   cy + uy * end,
    )


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["cobalt"])
COL_RING = _rgb_hex(_PAL["ring"])
COL_TICK_MIN = _rgb_hex(_PAL["tick_min"])
COL_TICK_HOUR = _rgb_hex(_PAL["tick_hour"])
COL_TICK_CARDINAL = _rgb_hex(_PAL["tick_cardinal"])
COL_NUMERAL = _rgb_hex(_PAL["numeral"])
COL_DATE = _rgb_hex(_PAL["date"])
COL_DATE_BOX = _rgb_hex(_PAL["date_box"])
COL_HOUR = _rgb_hex(_PAL["hour"])
COL_MINUTE = _rgb_hex(_PAL["minute"])
COL_SECOND = _rgb_hex(_PAL["second"])
COL_BRAND = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_ALPHA)
COL_BRAND_LINE = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_LINE_ALPHA)
COL_LOCK_NOTICE = _blend_rgb(_PAL["brand"], _BG_RGB, LOCK_NOTICE_ALPHA)

# Minimalistyczne kolory panelu odblokowania na bazie aktywnej palety
COL_PANEL_BG = _blend_rgb(_PAL["ring"], _BG_RGB, 0.45)
COL_PANEL_BORDER = _rgb_hex(_PAL["date_box"])
COL_ENTRY_BG = _blend_rgb(_PAL["ring"], _BG_RGB, 0.22)
COL_TEXT_PRIMARY = _rgb_hex(_PAL["minute"])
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


def run_protected_minimal_clock() -> None:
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
        "dial_r": 400.0,
        "scale": 1.0,
        "brand_scale": 1.0,
        "thin_width": 1,
        "hour_id": 0,
        "hour_slit_id": 0,
        "minute_id": 0,
        "minute_slit_id": 0,
        "second_id": 0,
        "ring_id": 0,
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
        "lock_text_id": None,
        "lock_body_id": None,
        "lock_shackle_id": None,
        "lock_keyhole_id": None,
        "lock_font": None,
        "lock_text_w": 220.0,
        "last_hr_rad": None,
        "last_min_rad": None,
        "last_sec_rad": None,
        "last_date": "",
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

    # --- Geometria i rysowanie zegara ---
    def _compute_metrics(sw: float, sh: float) -> None:
        brand_bottom = SHOW_BRAND and BRAND_POSITION.strip().lower() == "bottom"
        date_bottom = SHOW_DATE and DATE_POSITION.strip().lower() == "bottom"
        lock_bottom = SHOW_LOCK_NOTICE and lock_pos == "bottom"
        lock_top = SHOW_LOCK_NOTICE and lock_pos == "top"

        uses_bottom = brand_bottom or date_bottom or lock_bottom
        bottom_reserve = max(68.0, sh * 0.095) if uses_bottom else max(32.0, sh * 0.055)
        top_reserve = max(68.0, sh * 0.095) if lock_top else max(32.0, sh * 0.055)

        if uses_bottom or lock_top:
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
        date_at_3h = SHOW_DATE and DATE_POSITION.strip().lower() == "3h"

        if SHOW_OUTER_RING:
            ring_w = max(1, int(round(1.3 * scale)))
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

        outer_frac = 0.966
        w_min = max(1, int(round(1.2 * scale)))
        w_hour = max(2, int(round(3.4 * scale)))
        w_cardinal = max(3, int(round(4.6 * scale)))
        w_double = max(2, int(round(3.0 * scale)))

        for i in range(60):
            rad = (i / 60.0) * math.tau
            ux = sin(rad)
            uy = -cos(rad)

            if i == 0 and SHOW_DOUBLE_TWELVE:
                offset = max(4.2, 6.8 * scale)
                inner_frac = 0.798
                for sign in (-1.0, 1.0):
                    ox = sign * offset
                    create_line(
                        cx + ox,
                        cy - r * inner_frac,
                        cx + ox,
                        cy - r * outer_frac,
                        fill=COL_TICK_CARDINAL,
                        width=w_double,
                        capstyle=tk.BUTT,
                        tags="dial",
                    )
                continue

            if i % 15 == 0:
                inner_frac = 0.798
                width = w_cardinal
                col = COL_TICK_CARDINAL
            elif i % 5 == 0:
                inner_frac = 0.835
                width = w_hour
                col = COL_TICK_HOUR
            else:
                inner_frac = 0.930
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
                if label == "3" and date_at_3h:
                    continue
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

    def _measure_lock_font() -> None:
        lock_font = state.get("lock_font")
        if not isinstance(lock_font, tkfont.Font):
            return
        bs = float(state["brand_scale"])
        lock_font.configure(size=max(10, int(round(12.0 * bs))))
        state["lock_text_w"] = max(80.0, float(lock_font.measure(UI_TEXT["lock_notice"])))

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
            dy = cy
            inner_limit = cx + r * 0.14 + box_half_w
            outer_edge = cx + r * 0.705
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
                icon_cx - shackle_r,
                body_top - shackle_r,
                icon_cx + shackle_r,
                body_top + shackle_r,
            )
            canvas.itemconfigure(int(shackle_id), width=thin_w)

        body_id = state.get("lock_body_id")
        if body_id is not None:
            canvas.coords(
                int(body_id),
                icon_cx - body_w * 0.5,
                body_top,
                icon_cx + body_w * 0.5,
                body_bot,
            )
            canvas.itemconfigure(int(body_id), width=thin_w)

        keyhole_id = state.get("lock_keyhole_id")
        if keyhole_id is not None:
            kr = max(1.0, 1.3 * bs)
            ky = body_top + body_h * 0.52
            canvas.coords(
                int(keyhole_id),
                icon_cx - kr,
                ky - kr,
                icon_cx + kr,
                ky + kr,
            )

        canvas.coords(int(text_id), start_x + body_w + gap, ly)

    def _update_static_overlays() -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        scale = float(state["scale"])
        sec_w = max(1, int(round(1.9 * scale)))
        slit_w = max(1, int(round(1.8 * scale)))

        canvas.itemconfigure(int(state["second_id"]), width=sec_w)
        ring_id = int(state["ring_id"])
        if ring_id:
            canvas.itemconfigure(ring_id, width=sec_w)
        hour_slit_id = int(state["hour_slit_id"])
        if hour_slit_id:
            canvas.itemconfigure(hour_slit_id, width=slit_w)
        minute_slit_id = int(state["minute_slit_id"])
        if minute_slit_id:
            canvas.itemconfigure(minute_slit_id, width=slit_w)

        cap_outer_r = max(6.2, 9.6 * scale)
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
        _position_lock_notice()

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
                    r * 0.140, r * 0.605,
                    max(6.2, 10.6 * scale), max(5.2, 8.4 * scale),
                ),
            )
            hour_slit_id = int(state["hour_slit_id"])
            if hour_slit_id:
                coords(
                    hour_slit_id,
                    *_segment_points(cx, cy, hr_rad, r * 0.215, r * 0.540),
                )

        last_min = state["last_min_rad"]
        if last_min is None or _angle_delta(min_rad, float(last_min)) >= 0.0004:
            state["last_min_rad"] = min_rad
            coords(
                int(state["minute_id"]),
                *_hand_polygon(
                    cx, cy, min_rad,
                    r * 0.170, r * 0.895,
                    max(4.8, 7.8 * scale), max(3.8, 6.0 * scale),
                ),
            )
            minute_slit_id = int(state["minute_slit_id"])
            if minute_slit_id:
                coords(
                    minute_slit_id,
                    *_segment_points(cx, cy, min_rad, r * 0.215, r * 0.820),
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
            ring_id = int(state["ring_id"])
            if ring_id:
                ld = r * 0.725
                lr = max(5.0, 8.6 * scale)
                lx = cx + ux * ld
                ly = cy + uy * ld
                coords(ring_id, lx - lr, ly - lr, lx + lr, ly + lr)

        date_id = state.get("date_id")
        if date_id is not None:
            date_str = _format_date(now)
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

        if SHOW_LOCK_NOTICE:
            lock_font = tkfont.Font(
                root=root,
                family=ui_family,
                size=12,
                weight="normal",
            )
            state["lock_font"] = lock_font
            _measure_lock_font()
            state["lock_shackle_id"] = canvas.create_arc(
                0, 0, 1, 1,
                start=0,
                extent=180,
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
                0,
                0,
                text=UI_TEXT["lock_notice"],
                font=lock_font,
                fill=COL_LOCK_NOTICE,
                anchor="w",
            )

        state["hour_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_HOUR, outline=""
        )
        if SHOW_HAND_SLITS:
            state["hour_slit_id"] = canvas.create_line(
                0, 0, 1, 0, fill=BG_COLOR, width=2, capstyle=tk.ROUND
            )
        state["minute_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_MINUTE, outline=""
        )
        if SHOW_HAND_SLITS:
            state["minute_slit_id"] = canvas.create_line(
                0, 0, 1, 0, fill=BG_COLOR, width=2, capstyle=tk.ROUND
            )
        state["second_id"] = canvas.create_line(
            0, 0, 1, 0, fill=COL_SECOND, width=2, capstyle=tk.ROUND
        )
        if SHOW_HOLLOW_RING:
            state["ring_id"] = canvas.create_oval(
                0, 0, 1, 1, fill=BG_COLOR, outline=COL_SECOND, width=2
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
        _measure_lock_font()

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
        base_ms = FRAME_MS if SWEEP_SECOND else 100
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
    run_protected_minimal_clock()