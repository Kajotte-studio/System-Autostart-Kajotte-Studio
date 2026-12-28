#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Protected Dress Watch Screensaver
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Elegancki zegarek garniturowy (Dauphine + mały sekundnik) z blokadą hasłem.
EN: Protected dress-watch screensaver with Dauphine hands and small seconds sub-dial.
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
        "win_title": "SAKS Beta - Zegar garniturowy",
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
# "sapphire" (granat nocy + szampańskie złoto)
# "burgundy" (głębokie bordo/espresso + różowe złoto)
# "graphite" (antracyt + tytan + chłodny błękit)
THEME = "sapphire"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "sapphire": {
        "screen_bg": (3, 6, 12),
        "dial_bg": (7, 13, 24),
        "sub_bg": (4, 8, 16),
        "bezel_outer": (52, 68, 92),
        "bezel_inner": (92, 108, 128),
        "track_ring": (46, 62, 86),
        "tick_min": (64, 82, 106),
        "tick_sub": (54, 72, 96),
        "marker_light": (196, 166, 114),
        "marker_shadow": (118, 94, 58),
        "numeral": (182, 156, 110),
        "sub_numeral": (108, 126, 148),
        "date": (186, 198, 214),
        "date_box_outer": (86, 76, 56),
        "date_box_inner": (34, 48, 68),
        "hour_light": (214, 186, 136),
        "hour_shadow": (124, 100, 62),
        "minute_light": (224, 218, 206),
        "minute_shadow": (126, 124, 120),
        "second": (204, 168, 106),
        "pivot_outer": (196, 168, 118),
        "pivot_inner": (10, 18, 32),
        "brand": (164, 144, 106),
        "accent": (196, 162, 104),
        "btn_text": (8, 12, 20),
        "error": (216, 104, 100),
    },
    "burgundy": {
        "screen_bg": (9, 4, 5),
        "dial_bg": (20, 8, 11),
        "sub_bg": (12, 5, 7),
        "bezel_outer": (74, 42, 46),
        "bezel_inner": (126, 86, 78),
        "track_ring": (68, 38, 42),
        "tick_min": (96, 62, 62),
        "tick_sub": (82, 52, 54),
        "marker_light": (212, 162, 140),
        "marker_shadow": (128, 86, 72),
        "numeral": (198, 154, 134),
        "sub_numeral": (132, 98, 94),
        "date": (216, 198, 190),
        "date_box_outer": (112, 78, 66),
        "date_box_inner": (56, 30, 34),
        "hour_light": (224, 174, 148),
        "hour_shadow": (134, 90, 74),
        "minute_light": (228, 214, 206),
        "minute_shadow": (136, 118, 112),
        "second": (210, 150, 124),
        "pivot_outer": (208, 158, 136),
        "pivot_inner": (24, 10, 12),
        "brand": (176, 138, 122),
        "accent": (204, 150, 126),
        "btn_text": (18, 8, 10),
        "error": (232, 118, 108),
    },
    "graphite": {
        "screen_bg": (6, 7, 9),
        "dial_bg": (14, 16, 20),
        "sub_bg": (9, 10, 13),
        "bezel_outer": (56, 60, 68),
        "bezel_inner": (106, 112, 122),
        "track_ring": (48, 52, 60),
        "tick_min": (70, 76, 86),
        "tick_sub": (58, 64, 74),
        "marker_light": (192, 198, 208),
        "marker_shadow": (98, 104, 114),
        "numeral": (176, 184, 196),
        "sub_numeral": (112, 122, 136),
        "date": (200, 208, 218),
        "date_box_outer": (78, 86, 98),
        "date_box_inner": (38, 42, 50),
        "hour_light": (206, 212, 222),
        "hour_shadow": (104, 110, 120),
        "minute_light": (222, 226, 232),
        "minute_shadow": (116, 122, 132),
        "second": (108, 156, 208),
        "pivot_outer": (190, 198, 208),
        "pivot_inner": (14, 16, 20),
        "brand": (148, 158, 172),
        "accent": (118, 162, 212),
        "btn_text": (8, 11, 16),
        "error": (214, 104, 104),
    },
}

# Ustawienia tarczy i wskazówek / Dial and hand options
SWEEP_SECOND = True            # True = płynny ruch małego sekundnika | False = skok co 1 s
SHOW_OUTER_BEZEL = True        # subtelna podwójna luneta wokół tarczy
SHOW_ROMAN = True              # True = cyfry rzymskie (XII, IX, III) | False = fasetowane indeksy
SHOW_SUB_NUMERALS = True       # dyskretne cyfry "60" i "30" na sub-tarczy sekundnika
SHOW_DATE = True               # elegancki datownik w fazowanej ramce
DATE_COMPACT = False           # True = tylko dzień (np. "21") | False = dzień tygodnia i data
DATE_POSITION = "3h"           # "3h" (zamiast cyfry III) | "top" (pod podpisem) | "bottom" (dół ekranu)

# Stały podpis Kajotte Studio / Static brand watermark
SHOW_BRAND = True
SHOW_BRAND_WINGS = True        # cienkie linie ozdobne po bokach napisu
BRAND_TEXT = "Kajotte Studio"
BRAND_POSITION = "dial_top"    # "dial_top" (pod XII) | "bottom" (dół ekranu)
BRAND_ALPHA = 0.88
BRAND_LINE_ALPHA = 0.45

WEEKDAYS_PL = ("PN", "WT", "ŚR", "CZ", "PT", "SB", "ND")
WEEKDAYS_EN = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
MONTHS_EN = (
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
)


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


def _dauphine_polygons(
    cx: float,
    cy: float,
    rad: float,
    tail: float,
    tip: float,
    half_width: float,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """
    Zwraca (pełna sylwetka cienia, lewa jasna faseta) dla wskazówki Dauphine.
    Rysowanie jasnej trójkątnej fasety na pełnym cieniu zapobiega szczelinom na osi.
    """
    ux, uy = math.sin(rad), -math.cos(rad)
    px, py = -uy, ux

    tx, ty = cx - ux * tail, cy - uy * tail
    tip_x, tip_y = cx + ux * tip, cy + uy * tip
    lx, ly = cx - px * half_width, cy - py * half_width
    rx, ry = cx + px * half_width, cy + py * half_width

    full_silhouette = (tx, ty, rx, ry, tip_x, tip_y, lx, ly)
    lit_facet = (tx, ty, lx, ly, tip_x, tip_y)
    return full_silhouette, lit_facet


def _needle_polygon(
    cx: float,
    cy: float,
    rad: float,
    tail: float,
    tip: float,
    tail_width: float,
    tip_width: float,
) -> tuple[float, float, float, float, float, float, float, float]:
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


def _chamfered_rect_points(
    cx: float,
    cy: float,
    half_w: float,
    half_h: float,
    chamfer: float,
) -> tuple[float, ...]:
    """Ośmiokątna, delikatnie fazowana ramka okienka datownika."""
    c = max(1.0, min(chamfer, half_w * 0.45, half_h * 0.45))
    x0, x1 = cx - half_w, cx + half_w
    y0, y1 = cy - half_h, cy + half_h
    return (
        x0 + c, y0,
        x1 - c, y0,
        x1, y0 + c,
        x1, y1 - c,
        x1 - c, y1,
        x0 + c, y1,
        x0, y1 - c,
        x0, y0 + c,
    )


_PAL = THEMES.get(THEME.strip().lower(), THEMES["sapphire"])
_SCREEN_RGB = _PAL["screen_bg"]
_DIAL_RGB = _PAL["dial_bg"]

BG_COLOR = _rgb_hex(_SCREEN_RGB)
COL_DIAL_BG = _rgb_hex(_DIAL_RGB)
COL_SUB_BG = _rgb_hex(_PAL["sub_bg"])
COL_BEZEL_OUTER = _rgb_hex(_PAL["bezel_outer"])
COL_BEZEL_INNER = _rgb_hex(_PAL["bezel_inner"])
COL_TRACK_RING = _rgb_hex(_PAL["track_ring"])
COL_TICK_MIN = _rgb_hex(_PAL["tick_min"])
COL_TICK_SUB = _rgb_hex(_PAL["tick_sub"])
COL_MARKER_LIGHT = _rgb_hex(_PAL["marker_light"])
COL_MARKER_SHADOW = _rgb_hex(_PAL["marker_shadow"])
COL_NUMERAL = _rgb_hex(_PAL["numeral"])
COL_SUB_NUMERAL = _rgb_hex(_PAL["sub_numeral"])
COL_DATE = _rgb_hex(_PAL["date"])
COL_DATE_BOX_OUTER = _rgb_hex(_PAL["date_box_outer"])
COL_DATE_BOX_INNER = _rgb_hex(_PAL["date_box_inner"])
COL_HOUR_LIGHT = _rgb_hex(_PAL["hour_light"])
COL_HOUR_SHADOW = _rgb_hex(_PAL["hour_shadow"])
COL_MIN_LIGHT = _rgb_hex(_PAL["minute_light"])
COL_MIN_SHADOW = _rgb_hex(_PAL["minute_shadow"])
COL_SECOND = _rgb_hex(_PAL["second"])
COL_PIVOT_OUTER = _rgb_hex(_PAL["pivot_outer"])
COL_PIVOT_INNER = _rgb_hex(_PAL["pivot_inner"])
COL_BRAND = _blend_rgb(_PAL["brand"], _DIAL_RGB, BRAND_ALPHA)
COL_BRAND_BOTTOM = _blend_rgb(_PAL["brand"], _SCREEN_RGB, BRAND_ALPHA)
COL_BRAND_LINE = _blend_rgb(_PAL["brand"], _DIAL_RGB, BRAND_LINE_ALPHA)
COL_BRAND_LINE_BOTTOM = _blend_rgb(_PAL["brand"], _SCREEN_RGB, BRAND_LINE_ALPHA)
COL_LOCK_NOTICE = _blend_rgb(_PAL["brand"], _SCREEN_RGB, LOCK_NOTICE_ALPHA)

# Kolory panelu odblokowania spójne z wybraną paletą zegarka
COL_PANEL_BG = _rgb_hex(_DIAL_RGB)
COL_PANEL_BORDER = _rgb_hex(_PAL["date_box_outer"])
COL_ENTRY_BG = _rgb_hex(_PAL["sub_bg"])
COL_TEXT_PRIMARY = _rgb_hex(_PAL["minute_light"])
COL_TEXT_MUTED = _rgb_hex(_PAL["sub_numeral"])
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


def _pick_serif_font(root: tk.Tk) -> str:
    system = platform.system()
    if system == "Windows":
        candidates = ("Georgia", "Garamond", "Palatino Linotype", "Times New Roman")
    elif system == "Darwin":
        candidates = ("Palatino", "Baskerville", "Didot", "Georgia", "Times")
    else:
        candidates = ("DejaVu Serif", "Liberation Serif", "Noto Serif", "Times")
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return "TkDefaultFont"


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


def run_protected_dress_watch() -> None:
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
    serif_family = _pick_serif_font(root)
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
        "sub_cy": 712.0,
        "sub_r": 98.0,
        "scale": 1.0,
        "brand_scale": 1.0,
        "thin_width": 1,
        "sub_sec_id": 0,
        "sub_cw_id": 0,
        "sub_cap_id": 0,
        "hour_shadow_id": 0,
        "hour_light_id": 0,
        "minute_shadow_id": 0,
        "minute_light_id": 0,
        "pivot_outer_id": 0,
        "pivot_mid_id": 0,
        "pivot_inner_id": 0,
        "date_id": None,
        "date_box_outer_id": None,
        "date_box_inner_id": None,
        "date_font": None,
        "date_text_w": 84.0,
        "date_text_h": 18.0,
        "roman_font": None,
        "sub_num_font": None,
        "brand_id": None,
        "brand_wing_l_id": None,
        "brand_wing_r_id": None,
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
        padx=34,
        pady=28,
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
        padx=24,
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

    # --- Geometria i rysowanie tarczy garniturowej ---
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
            dial_r = min(sw * 0.42, usable_h * 0.465)
            cy = top_reserve + usable_h * 0.5
        else:
            dial_r = min(sw, sh) * 0.39
            cy = sh * 0.5

        state["sw"] = sw
        state["sh"] = sh
        state["cx"] = sw * 0.5
        state["cy"] = cy
        state["dial_r"] = dial_r
        state["sub_cy"] = cy + dial_r * 0.43
        state["sub_r"] = dial_r * 0.245
        state["scale"] = max(0.55, min(1.85, dial_r / 400.0))
        state["brand_scale"] = max(0.78, min(1.32, sh / 1080.0))
        state["thin_width"] = 1 if sh <= 1440.0 else 2

    def _draw_faceted_marker(
        cx: float,
        cy: float,
        rad: float,
        inner_r: float,
        outer_r: float,
        half_w: float,
    ) -> None:
        """Smukły, dwufasetowy indeks godzinowy z lekkim szlifem."""
        ux, uy = math.sin(rad), -math.cos(rad)
        px, py = -uy, ux

        ix, iy = cx + ux * inner_r, cy + uy * inner_r
        ox, oy = cx + ux * outer_r, cy + uy * outer_r
        tip_in = outer_r - (outer_r - inner_r) * 0.80
        shoulder_r = inner_r + (outer_r - inner_r) * 0.18
        sx, sy = cx + ux * shoulder_r, cy + uy * shoulder_r
        olx, oly = ox - px * (half_w * 0.78), oy - py * (half_w * 0.78)
        orx, ory = ox + px * (half_w * 0.78), oy + py * (half_w * 0.78)
        slx, sly = sx - px * half_w, sy - py * half_w
        srx, sry = sx + px * half_w, sy + py * half_w

        canvas.create_polygon(
            ix, iy, srx, sry, orx, ory, olx, oly, slx, sly,
            fill=COL_MARKER_SHADOW,
            outline="",
            tags="dial",
        )
        mid_ox, mid_oy = cx + ux * tip_in, cy + uy * tip_in
        canvas.create_polygon(
            ix, iy, slx, sly, olx, oly, ox, oy, mid_ox, mid_oy,
            fill=COL_MARKER_LIGHT,
            outline="",
            tags="dial",
        )

    def _draw_dial() -> None:
        canvas.delete("dial")
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["dial_r"])
        sub_cy = float(state["sub_cy"])
        sub_r = float(state["sub_r"])
        scale = float(state["scale"])
        thin_w = int(state["thin_width"])
        sin = math.sin
        cos = math.cos
        date_at_3h = SHOW_DATE and DATE_POSITION.strip().lower() == "3h"

        if SHOW_OUTER_BEZEL:
            bezel_r = r * 1.032
            canvas.create_oval(
                cx - bezel_r, cy - bezel_r, cx + bezel_r, cy + bezel_r,
                fill=COL_DIAL_BG,
                outline=COL_BEZEL_OUTER,
                width=max(1, int(round(1.4 * scale))),
                tags="dial",
            )
            inner_lip = r * 1.008
            canvas.create_oval(
                cx - inner_lip, cy - inner_lip, cx + inner_lip, cy + inner_lip,
                fill="",
                outline=COL_BEZEL_INNER,
                width=thin_w,
                tags="dial",
            )
        else:
            canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=COL_DIAL_BG,
                outline=COL_BEZEL_OUTER,
                width=thin_w,
                tags="dial",
            )

        outer_track = r * 0.962
        inner_track = r * 0.902
        canvas.create_oval(
            cx - outer_track, cy - outer_track, cx + outer_track, cy + outer_track,
            fill="", outline=COL_TRACK_RING, width=thin_w, tags="dial",
        )
        canvas.create_oval(
            cx - inner_track, cy - inner_track, cx + inner_track, cy + inner_track,
            fill="", outline=COL_TRACK_RING, width=thin_w, tags="dial",
        )

        w_dot = max(1, int(round(1.2 * scale)))
        for i in range(60):
            rad = (i / 60.0) * math.tau
            ux, uy = sin(rad), -cos(rad)
            if i % 5 == 0:
                canvas.create_line(
                    cx + ux * inner_track, cy + uy * inner_track,
                    cx + ux * outer_track, cy + uy * outer_track,
                    fill=COL_MARKER_LIGHT,
                    width=max(1, int(round(1.8 * scale))),
                    tags="dial",
                )
            else:
                canvas.create_line(
                    cx + ux * (inner_track + r * 0.012),
                    cy + uy * (inner_track + r * 0.012),
                    cx + ux * (outer_track - r * 0.012),
                    cy + uy * (outer_track - r * 0.012),
                    fill=COL_TICK_MIN,
                    width=w_dot,
                    tags="dial",
                )

        deco_r = r * 0.876
        canvas.create_oval(
            cx - deco_r, cy - deco_r, cx + deco_r, cy + deco_r,
            fill="", outline=COL_TRACK_RING, width=thin_w, tags="dial",
        )

        roman_font = tkfont.Font(
            root=root,
            family=serif_family,
            size=max(12, int(round(26 * scale))),
            weight="normal",
        )
        state["roman_font"] = roman_font

        for hour in range(12):
            if hour == 6:
                continue
            rad = (hour / 12.0) * math.tau
            if hour == 0:
                if SHOW_ROMAN:
                    canvas.create_text(
                        cx, cy - r * 0.77,
                        text="XII",
                        font=roman_font,
                        fill=COL_NUMERAL,
                        anchor="center",
                        tags="dial",
                    )
                else:
                    offset = max(4.5, r * 0.022)
                    _draw_faceted_marker(
                        cx - offset, cy, 0.0,
                        r * 0.71, r * 0.855, max(2.2, r * 0.011),
                    )
                    _draw_faceted_marker(
                        cx + offset, cy, 0.0,
                        r * 0.71, r * 0.855, max(2.2, r * 0.011),
                    )
            elif hour == 3:
                if date_at_3h:
                    continue
                if SHOW_ROMAN:
                    canvas.create_text(
                        cx + r * 0.77, cy,
                        text="III",
                        font=roman_font,
                        fill=COL_NUMERAL,
                        anchor="center",
                        tags="dial",
                    )
                else:
                    _draw_faceted_marker(
                        cx, cy, rad, r * 0.715, r * 0.855, max(2.8, r * 0.014)
                    )
            elif hour == 9:
                if SHOW_ROMAN:
                    canvas.create_text(
                        cx - r * 0.77, cy,
                        text="IX",
                        font=roman_font,
                        fill=COL_NUMERAL,
                        anchor="center",
                        tags="dial",
                    )
                else:
                    _draw_faceted_marker(
                        cx, cy, rad, r * 0.715, r * 0.855, max(2.8, r * 0.014)
                    )
            else:
                _draw_faceted_marker(
                    cx, cy, rad, r * 0.735, r * 0.855, max(2.4, r * 0.0125)
                )

        canvas.create_oval(
            cx - sub_r, sub_cy - sub_r, cx + sub_r, sub_cy + sub_r,
            fill=COL_SUB_BG,
            outline=COL_BEZEL_OUTER,
            width=thin_w,
            tags="dial",
        )
        sub_inner_ring = sub_r * 0.945
        canvas.create_oval(
            cx - sub_inner_ring, sub_cy - sub_inner_ring,
            cx + sub_inner_ring, sub_cy + sub_inner_ring,
            fill="",
            outline=COL_TRACK_RING,
            width=thin_w,
            tags="dial",
        )

        for i in range(60):
            rad = (i / 60.0) * math.tau
            ux, uy = sin(rad), -cos(rad)
            if i % 15 == 0:
                f_in, f_out, col, wd = 0.79, 0.945, COL_MARKER_LIGHT, max(1, int(round(1.6 * scale)))
            elif i % 5 == 0:
                f_in, f_out, col, wd = 0.82, 0.945, COL_SUB_NUMERAL, thin_w
            else:
                f_in, f_out, col, wd = 0.885, 0.945, COL_TICK_SUB, thin_w
            canvas.create_line(
                cx + ux * (sub_r * f_in), sub_cy + uy * (sub_r * f_in),
                cx + ux * (sub_r * f_out), sub_cy + uy * (sub_r * f_out),
                fill=col,
                width=wd,
                tags="dial",
            )

        if SHOW_SUB_NUMERALS and sub_r >= 62.0:
            sub_font = tkfont.Font(
                root=root,
                family=mono_family,
                size=max(7, int(round(10.0 * scale))),
                weight="normal",
            )
            state["sub_num_font"] = sub_font
            canvas.create_text(
                cx, sub_cy - sub_r * 0.61,
                text="60", font=sub_font, fill=COL_SUB_NUMERAL, anchor="center", tags="dial",
            )
            canvas.create_text(
                cx, sub_cy + sub_r * 0.61,
                text="30", font=sub_font, fill=COL_SUB_NUMERAL, anchor="center", tags="dial",
            )

        medallion_r = r * 0.145
        canvas.create_oval(
            cx - medallion_r, cy - medallion_r, cx + medallion_r, cy + medallion_r,
            fill="", outline=COL_TRACK_RING, width=thin_w, tags="dial",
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
        brand_font.configure(size=max(11, int(round(16.0 * target_scale))))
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
        pad_x = max(8.0, 11.5 * scale)
        pad_y = max(3.5, 5.0 * scale)
        half_w = text_w * 0.5 + pad_x
        half_h = text_h * 0.5 + pad_y
        chamfer = max(3.0, 4.8 * scale)

        date_pos = DATE_POSITION.strip().lower()
        if date_pos == "top":
            dx = cx
            dy = cy - r * 0.255
        elif date_pos == "bottom":
            dx = cx
            dy = sh - max(30.0, sh * 0.052)
        else:
            dy = cy
            inner_limit = cx + r * 0.175 + half_w
            outer_edge = cx + r * 0.785
            preferred_dx = cx + r * 0.515
            dx = min(preferred_dx, outer_edge - half_w)
            dx = max(dx, inner_limit)

        canvas.coords(int(date_id), dx, dy)
        box_outer = state.get("date_box_outer_id")
        if box_outer is not None:
            canvas.coords(
                int(box_outer),
                *_chamfered_rect_points(dx, dy, half_w, half_h, chamfer),
            )
            canvas.itemconfigure(int(box_outer), width=int(state["thin_width"]))
        box_inner = state.get("date_box_inner_id")
        if box_inner is not None:
            inset = max(2.2, 3.0 * scale)
            canvas.coords(
                int(box_inner),
                *_chamfered_rect_points(
                    dx, dy,
                    max(4.0, half_w - inset),
                    max(3.0, half_h - inset),
                    max(1.5, chamfer - inset * 0.6),
                ),
            )
            canvas.itemconfigure(int(box_inner), width=1)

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
        pos_mode = BRAND_POSITION.strip().lower()
        is_bottom = pos_mode == "bottom"
        scale_text = float(state["brand_scale"]) if is_bottom else float(state["scale"])

        if is_bottom:
            bx = sw * 0.5
            by = sh - max(30.0, sh * 0.052)
            text_col = COL_BRAND_BOTTOM
            line_col = COL_BRAND_LINE_BOTTOM
        else:
            bx = cx
            by = cy - r * 0.385
            text_col = COL_BRAND
            line_col = COL_BRAND_LINE

        canvas.coords(int(brand_id), bx, by)
        canvas.itemconfigure(int(brand_id), fill=text_col)

        wing_l = state.get("brand_wing_l_id")
        wing_r = state.get("brand_wing_r_id")
        if wing_l is not None and wing_r is not None:
            gap = max(8.0, 12.0 * scale_text)
            wing_len = max(16.0, 28.0 * scale_text)
            canvas.coords(
                int(wing_l),
                bx - half_w - gap - wing_len, by,
                bx - half_w - gap, by,
            )
            canvas.coords(
                int(wing_r),
                bx + half_w + gap, by,
                bx + half_w + gap + wing_len, by,
            )
            canvas.itemconfigure(int(wing_l), fill=line_col, width=int(state["thin_width"]))
            canvas.itemconfigure(int(wing_r), fill=line_col, width=int(state["thin_width"]))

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

    def _update_static_overlays() -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        sub_cy = float(state["sub_cy"])
        scale = float(state["scale"])

        sub_cap_r = max(3.2, 5.0 * scale)
        canvas.coords(
            int(state["sub_cap_id"]),
            cx - sub_cap_r, sub_cy - sub_cap_r,
            cx + sub_cap_r, sub_cy + sub_cap_r,
        )

        p_outer_r = max(8.0, 12.2 * scale)
        p_mid_r = max(4.6, 6.8 * scale)
        p_inner_r = max(2.0, 3.0 * scale)
        canvas.coords(
            int(state["pivot_outer_id"]),
            cx - p_outer_r, cy - p_outer_r,
            cx + p_outer_r, cy + p_outer_r,
        )
        canvas.coords(
            int(state["pivot_mid_id"]),
            cx - p_mid_r, cy - p_mid_r,
            cx + p_mid_r, cy + p_mid_r,
        )
        canvas.coords(
            int(state["pivot_inner_id"]),
            cx - p_inner_r, cy - p_inner_r,
            cx + p_inner_r, cy + p_inner_r,
        )

        _position_date()
        _position_brand()
        _position_lock_notice()

    def _draw_clock(now: datetime.datetime) -> None:
        cx = float(state["cx"])
        cy = float(state["cy"])
        r = float(state["dial_r"])
        sub_cy = float(state["sub_cy"])
        sub_r = float(state["sub_r"])
        scale = float(state["scale"])
        coords = canvas.coords
        tau = math.tau

        sec_val = now.second + (now.microsecond * 1e-6 if SWEEP_SECOND else 0.0)
        min_val = now.minute + sec_val / 60.0
        hr_val = (now.hour % 12) + min_val / 60.0

        hr_rad = (hr_val / 12.0) * tau
        min_rad = (min_val / 60.0) * tau
        sec_rad = (sec_val / 60.0) * tau

        last_sec = state["last_sec_rad"]
        if last_sec is None or _angle_delta(sec_rad, float(last_sec)) >= 0.0005:
            state["last_sec_rad"] = sec_rad
            ux, uy = math.sin(sec_rad), -math.cos(sec_rad)
            coords(
                int(state["sub_sec_id"]),
                *_needle_polygon(
                    cx, sub_cy, sec_rad,
                    sub_r * 0.24, sub_r * 0.855,
                    max(2.6, 4.0 * scale), max(0.8, 1.2 * scale),
                ),
            )
            cw_dist = sub_r * 0.24
            cw_r = max(2.2, 3.6 * scale)
            cwx = cx - ux * cw_dist
            cwy = sub_cy - uy * cw_dist
            coords(
                int(state["sub_cw_id"]),
                cwx - cw_r, cwy - cw_r,
                cwx + cw_r, cwy + cw_r,
            )

        last_hr = state["last_hr_rad"]
        if last_hr is None or _angle_delta(hr_rad, float(last_hr)) >= 0.0004:
            state["last_hr_rad"] = hr_rad
            full_h, lit_h = _dauphine_polygons(
                cx, cy, hr_rad,
                r * 0.125, r * 0.565,
                max(5.5, r * 0.029),
            )
            coords(int(state["hour_shadow_id"]), *full_h)
            coords(int(state["hour_light_id"]), *lit_h)

        last_min = state["last_min_rad"]
        if last_min is None or _angle_delta(min_rad, float(last_min)) >= 0.0004:
            state["last_min_rad"] = min_rad
            full_m, lit_m = _dauphine_polygons(
                cx, cy, min_rad,
                r * 0.155, r * 0.855,
                max(3.8, r * 0.022),
            )
            coords(int(state["minute_shadow_id"]), *full_m)
            coords(int(state["minute_light_id"]), *lit_m)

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

        if SHOW_BRAND:
            brand_font = tkfont.Font(
                root=root,
                family=serif_family,
                size=16,
                weight="normal",
            )
            state["brand_font"] = brand_font
            _measure_brand_font()
            if SHOW_BRAND_WINGS:
                state["brand_wing_l_id"] = canvas.create_line(
                    0, 0, 1, 0, fill=COL_BRAND_LINE, width=1, capstyle=tk.ROUND,
                )
                state["brand_wing_r_id"] = canvas.create_line(
                    0, 0, 1, 0, fill=COL_BRAND_LINE, width=1, capstyle=tk.ROUND,
                )
            state["brand_id"] = canvas.create_text(
                0, 0,
                text=BRAND_TEXT,
                font=brand_font,
                fill=COL_BRAND,
                anchor="center",
            )

        if SHOW_DATE:
            date_font = tkfont.Font(
                root=root,
                family=mono_family,
                size=max(10, int(round(12.5 * scale))),
                weight="normal",
            )
            state["date_font"] = date_font
            state["date_box_outer_id"] = canvas.create_polygon(
                0, 0, 1, 0, 1, 1, 0, 1,
                fill=COL_SUB_BG,
                outline=COL_DATE_BOX_OUTER,
                width=int(state["thin_width"]),
            )
            state["date_box_inner_id"] = canvas.create_polygon(
                0, 0, 1, 0, 1, 1, 0, 1,
                fill="",
                outline=COL_DATE_BOX_INNER,
                width=1,
            )
            state["date_id"] = canvas.create_text(
                0, 0,
                text="",
                font=date_font,
                fill=COL_DATE,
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
                font=lock_font,
                fill=COL_LOCK_NOTICE,
                anchor="w",
            )

        state["sub_sec_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_SECOND, outline="",
        )
        state["sub_cw_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_SUB_BG, outline=COL_SECOND, width=max(1, int(round(1.4 * scale))),
        )
        state["sub_cap_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_SECOND, outline="",
        )

        state["hour_shadow_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_HOUR_SHADOW, outline="",
        )
        state["hour_light_id"] = canvas.create_polygon(
            0, 0, 1, 0, 0, 1, fill=COL_HOUR_LIGHT, outline="",
        )
        state["minute_shadow_id"] = canvas.create_polygon(
            0, 0, 1, 0, 1, 1, 0, 1, fill=COL_MIN_SHADOW, outline="",
        )
        state["minute_light_id"] = canvas.create_polygon(
            0, 0, 1, 0, 0, 1, fill=COL_MIN_LIGHT, outline="",
        )

        state["pivot_outer_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_HOUR_SHADOW, outline="",
        )
        state["pivot_mid_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_PIVOT_OUTER, outline="",
        )
        state["pivot_inner_id"] = canvas.create_oval(
            0, 0, 1, 1, fill=COL_PIVOT_INNER, outline="",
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
            date_font.configure(size=max(10, int(round(12.5 * scale))))
            last_date = str(state["last_date"])
            if last_date:
                _measure_date_text(last_date)
        _measure_brand_font()
        _measure_lock_font()

        canvas.itemconfigure(
            int(state["sub_cw_id"]),
            width=max(1, int(round(1.4 * scale))),
        )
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
    run_protected_dress_watch()