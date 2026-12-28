#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Protected Time Dashboard (PL/EN)
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
# License: GNU General Public License v3.0 (GPLv3)
# Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
PL: Chroniony panel czasu (PL/EN) na czystej czerni z praktycznymi danymi dziennymi,
    roboczymi, słonecznymi, kalendarzem, DST, paskami postępu i zegarami światowymi.
EN: Protected bilingual (PL/EN) OLED time dashboard on pure black with practical daily,
    workday, solar, calendar, DST, progress, and world-clock telemetry.
"""

from __future__ import annotations

import calendar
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

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover - fallback when tzdata is absent
    ZoneInfo = None  # type: ignore[assignment,misc]

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"

# Wybór języka: "auto" (SAKS_LANG / system) | "pl" | "en"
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
        "cfg_err_title": "SAKS Beta - Chroniony wygaszacz",
        "cfg_err_body": (
            "Nie można uruchomić chronionego wygaszacza.\n"
            "Nie udało się wczytać konfiguracji hasła:\n\n{exc}"
        ),
        "win_title": "SAKS Beta - Panel czasu",
        "lock_notice": "Wygaszacz SAKS Beta jest chroniony hasłem",
        "panel_title": "SAKS Beta - Chroniony wygaszacz",
        "panel_desc": "Ten wygaszacz jest chroniony.\nWpisz hasło instalacyjne, aby odblokować.",
        "btn_show": "Pokaż",
        "btn_hide": "Ukryj",
        "btn_unlock": "Odblokuj",
        "btn_cancel": "Anuluj",
        "panel_hint": "Naciśnij Esc, aby wrócić do panelu czasu",
        "err_empty": "Wpisz hasło.",
        "err_lockout": "Zbyt wiele błędnych prób. Spróbuj ponownie za {secs} s.",
        "err_wrong_one": "Nieprawidłowe hasło (została 1 próba przed pauzą).",
        "err_wrong_many": "Nieprawidłowe hasło (zostało {left} prób przed pauzą).",
        "dst_on": " · Czas letni (DST)",
        "dst_off": " · Czas zimowy (STD)",
        "day_word": "Dzień",
        "left_short": "zostało",
        "cell_utc": "UTC / ZULU",
        "cell_12h": "ZEGAR 12H",
        "cell_unix": "ZNACZNIK UNIX",
        "cell_workday": "DZIEŃ ROBOCZY ({sh:02d}-{eh:02d})",
        "cell_sun": "SŁOŃCE · {coords}",
        "cell_dst": "NAST. ZMIANA CZASU",
        "cell_next_weekend": "NAST. WEEKEND",
        "cell_weekend": "WEEKEND",
        "cell_year_end": "KONIEC ROKU",
        "bar_min": "MINUTA",
        "bar_hour": "GODZINA",
        "bar_week": "TYDZIEŃ ISO",
        "bar_month": "MIESIĄC",
        "bar_quarter": "KWARTAŁ",
        "bar_year": "ROK",
        "day_lbl": "DOBA  ·  {elapsed} / 86 400 s",
        "week_prefix": "T",
        "noon_in": "Południe za {t}",
        "midnight_in": "Północ za {t}",
        "wd_disabled": "Wyłączony",
        "wd_check": "Sprawdź ustawienia WORKDAY",
        "wd_left": "Zostało {t}",
        "wd_done": "{pct:4.1f}% · {sched}",
        "wd_in": "Start za {t}",
        "wd_starts": "Od {sh:02d}:{sm:02d} · {sched}",
        "wd_off": "Poza pracą",
        "wd_next": "Nast.: {wk} {sh:02d}:{sm:02d} ({t})",
        "sun_light": "{lh}h {lm:02d}m dnia · Wschód za {t}",
        "sun_sets": "{lh}h {lm:02d}m dnia · Zachód za {t}",
        "sun_noon": "{lh}h {lm:02d}m dnia · Górowanie {t}",
        "sun_daylight": "{lh}h {lm:02d}m dnia",
        "sun_polar_night": "Noc polarna",
        "sun_no_rise": "Brak wschodu Słońca",
        "sun_polar_day": "Dzień polarny",
        "sun_24h": "24h światła dziennego",
        "sun_na": "Brak danych",
        "sun_check": "Sprawdź SOLAR_LAT / SOLAR_LON",
        "dst_in": "Za {t} · {shift} {dir}",
        "dst_fwd": "do przodu",
        "dst_back": "do tyłu",
        "dst_none": "Brak zmiany",
        "dst_fixed": "Stałe przesunięcie ({off})",
        "wknd_in": "Za {t}",
        "wknd_active": "Trwa",
        "wknd_mon": "Poniedziałek za {t}",
        "wc_open": "Praca",
        "wc_off": "Poza",
        "footer": (
            "Nast. godzina: -{h}   ·   "
            "Północ: -{d}   ·   "
            "Koniec tyg.: -{w}   ·   "
            "Koniec mies.: -{m}   ·   "
            "Bezczynność: {idle}"
        ),
        "cal_week_hdr": "T",
    }
    if IS_PL
    else {
        "guard_title": "SAKS Beta",
        "guard_ask": "Do you want to run login.py?",
        "guard_missing": "Could not find login.py.",
        "cfg_err_title": "SAKS Beta - Protected Screensaver",
        "cfg_err_body": (
            "Cannot start the protected screensaver.\n"
            "Password configuration could not be loaded:\n\n{exc}"
        ),
        "win_title": "SAKS Beta - Time Dashboard",
        "lock_notice": "SAKS Beta screensaver is protected",
        "panel_title": "SAKS Beta - Protected Screensaver",
        "panel_desc": "This screensaver is protected.\nEnter your installation password to unlock.",
        "btn_show": "Show",
        "btn_hide": "Hide",
        "btn_unlock": "Unlock",
        "btn_cancel": "Cancel",
        "panel_hint": "Press Esc to return to the dashboard",
        "err_empty": "Please enter your password.",
        "err_lockout": "Too many failed attempts. Try again in {secs}s.",
        "err_wrong_one": "Incorrect password (1 attempt left before pause).",
        "err_wrong_many": "Incorrect password ({left} attempts left before pause).",
        "dst_on": " · Daylight Saving Time",
        "dst_off": " · Standard Time",
        "day_word": "Day",
        "left_short": "left",
        "cell_utc": "UTC / ZULU",
        "cell_12h": "12-HOUR CLOCK",
        "cell_unix": "UNIX TIMESTAMP",
        "cell_workday": "WORKDAY ({sh:02d}-{eh:02d})",
        "cell_sun": "SUN · {coords}",
        "cell_dst": "NEXT DST CHANGE",
        "cell_next_weekend": "NEXT WEEKEND",
        "cell_weekend": "WEEKEND",
        "cell_year_end": "YEAR END",
        "bar_min": "MINUTE",
        "bar_hour": "HOUR",
        "bar_week": "ISO WEEK",
        "bar_month": "MONTH",
        "bar_quarter": "QUARTER",
        "bar_year": "YEAR",
        "day_lbl": "DAY  ·  {elapsed} / 86 400 s",
        "week_prefix": "W",
        "noon_in": "Noon in {t}",
        "midnight_in": "Midnight in {t}",
        "wd_disabled": "Disabled",
        "wd_check": "Check WORKDAY settings",
        "wd_left": "{t} left",
        "wd_done": "{pct:4.1f}% done · {sched}",
        "wd_in": "In {t}",
        "wd_starts": "Starts {sh:02d}:{sm:02d} · {sched}",
        "wd_off": "Off duty",
        "wd_next": "Next {wk} {sh:02d}:{sm:02d} ({t})",
        "sun_light": "{lh}h {lm:02d}m light · Rises in {t}",
        "sun_sets": "{lh}h {lm:02d}m light · Sets in {t}",
        "sun_noon": "{lh}h {lm:02d}m light · Noon {t}",
        "sun_daylight": "{lh}h {lm:02d}m daylight",
        "sun_polar_night": "Polar night",
        "sun_no_rise": "No sunrise today",
        "sun_polar_day": "Midnight sun",
        "sun_24h": "24h daylight today",
        "sun_na": "Unavailable",
        "sun_check": "Check SOLAR_LAT / SOLAR_LON",
        "dst_in": "In {t} · {shift} {dir}",
        "dst_fwd": "forward",
        "dst_back": "back",
        "dst_none": "No DST",
        "dst_fixed": "Fixed offset ({off})",
        "wknd_in": "In {t}",
        "wknd_active": "Active",
        "wknd_mon": "Mon starts in {t}",
        "wc_open": "Open",
        "wc_off": "Off",
        "footer": (
            "Next hour: -{h}   ·   "
            "Midnight: -{d}   ·   "
            "Week end: -{w}   ·   "
            "Month end: -{m}   ·   "
            "Idle: {idle}"
        ),
        "cal_week_hdr": "W",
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

# Parametry animacji i zachowania / Animation and wake behavior
FRAME_MS = 50
KEY_GRACE_SEC = 0.4
MOTION_GRACE_SEC = 0.8
MOTION_THRESHOLD_PX = 25

# Parametry blokady hasłem / Password lock settings
DEFAULT_PBKDF2_ITERATIONS = 100_000
UNLOCK_TIMEOUT_SEC = 20.0
MAX_FREE_ATTEMPTS = 5
LOCKOUT_SECONDS = 15

# Informacja o zabezpieczeniu / Security notice
SHOW_LOCK_NOTICE = True
LOCK_NOTICE_POSITION = "bottom"  # "bottom" | "top"
LOCK_NOTICE_ALPHA = 0.72

# Wybór palety: "obsidian" | "amber" | "emerald"
THEME = "obsidian"
BG_COLOR = "#000000"

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "obsidian": {
        "digits": (190, 198, 208),
        "seconds": (118, 130, 146),
        "sub": (98, 110, 128),
        "label": (82, 96, 114),
        "colon": (86, 152, 208),
        "colon_dim": (24, 38, 52),
        "divider": (26, 32, 42),
        "track": (26, 32, 42),
        "daylight": (92, 136, 178),
        "accent": (82, 148, 204),
        "bar_alt": (72, 120, 164),
        "tick": (38, 46, 58),
        "tick_major": (72, 86, 104),
        "cal_weekend": (122, 134, 152),
        "brand": (96, 110, 128),
        "panel_tint": (22, 28, 38),
        "border": (44, 56, 72),
        "btn_text": (8, 14, 22),
        "error": (218, 108, 108),
    },
    "amber": {
        "digits": (204, 174, 130),
        "seconds": (142, 116, 82),
        "sub": (118, 96, 68),
        "label": (102, 82, 58),
        "colon": (198, 138, 72),
        "colon_dim": (48, 34, 20),
        "divider": (40, 30, 20),
        "track": (38, 30, 20),
        "daylight": (166, 122, 68),
        "accent": (196, 134, 68),
        "bar_alt": (148, 102, 54),
        "tick": (52, 40, 28),
        "tick_major": (96, 74, 50),
        "cal_weekend": (152, 124, 88),
        "brand": (112, 92, 66),
        "panel_tint": (32, 24, 16),
        "border": (66, 50, 34),
        "btn_text": (18, 12, 8),
        "error": (228, 116, 98),
    },
    "emerald": {
        "digits": (168, 198, 180),
        "seconds": (104, 136, 118),
        "sub": (86, 116, 98),
        "label": (72, 100, 84),
        "colon": (78, 172, 126),
        "colon_dim": (20, 44, 32),
        "divider": (22, 36, 28),
        "track": (22, 36, 28),
        "daylight": (76, 146, 110),
        "accent": (76, 166, 122),
        "bar_alt": (58, 124, 92),
        "tick": (34, 52, 42),
        "tick_major": (64, 96, 78),
        "cal_weekend": (112, 142, 124),
        "brand": (88, 118, 100),
        "panel_tint": (18, 30, 24),
        "border": (38, 62, 48),
        "btn_text": (8, 16, 12),
        "error": (222, 112, 106),
    },
}

# Ustawienia wyświetlania / Display options
BLINK_COLON = True
SMOOTH_COLON = True
COLON_DOT_RATIO = 0.026
COLON_GAP_RATIO = 0.105
SWEEP_BARS = True
SHOW_MONTH_CALENDARS = True

# Ustawienia dnia roboczego i współrzędnych Słońca / Workday & solar coordinates
WORKDAY_START = (9, 0)
WORKDAY_END = (17, 0)
WORKDAYS = (0, 1, 2, 3, 4)

SOLAR_LAT = 52.2297
SOLAR_LON = 21.0122
SHOW_DAYLIGHT_SPAN = True

# Stały podpis Kajotte Studio / Brand watermark
SHOW_BRAND = True
SHOW_BRAND_LINE = True
BRAND_TEXT = "Kajotte Studio"
BRAND_ALPHA = 0.80
BRAND_LINE_ALPHA = 0.42

J2000_JD = 2451545.0

# Nazwy dni i miesięcy niezależne od locale
WEEKDAYS_FULL = (
    ("Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela")
    if IS_PL
    else ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
)
WEEKDAYS_SHORT = (
    ("Pn", "Wt", "Śr", "Cz", "Pt", "Sb", "Nd")
    if IS_PL
    else ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
)
CAL_DAY_HEADERS = (
    ("P", "W", "Ś", "C", "P", "S", "N")
    if IS_PL
    else ("M", "T", "W", "T", "F", "S", "S")
)
MONTHS_HEADER = (
    ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
     "lipca", "sierpnia", "września", "października", "listopada", "grudnia")
    if IS_PL
    else ("January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December")
)
MONTHS_CAL_TITLE = (
    ("Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec",
     "Lipiec", "Sierpień", "Wrzesień", "Październik", "Listopad", "Grudzień")
    if IS_PL
    else ("January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December")
)
MONTHS_SHORT = (
    ("sty", "lut", "mar", "kwi", "maj", "cze",
     "lip", "sie", "wrz", "paź", "lis", "gru")
    if IS_PL
    else ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
)

# 6 stref światowych (code, tz_key, name_pl, name_en, std_offset_h, dst_rule)
WORLD_CITIES: tuple[tuple[str, str, str, str, int, str], ...] = (
    ("LAX", "America/Los_Angeles", "Los Angeles", "Los Angeles", -8, "US"),
    ("NYC", "America/New_York", "Nowy Jork", "New York", -5, "US"),
    ("LON", "Europe/London", "Londyn", "London", 0, "EU"),
    ("DXB", "Asia/Dubai", "Dubaj", "Dubai", 4, "NONE"),
    ("TYO", "Asia/Tokyo", "Tokio", "Tokyo", 9, "NONE"),
    ("SYD", "Australia/Sydney", "Sydney", "Sydney", 10, "AU"),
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
    if not config_path.is_file():
        raise FileNotFoundError(f"{config_path}")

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

    raise ValueError("No valid PBKDF2-HMAC-SHA256 password record found.")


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


def _format_coords(lat: float, lon: float) -> str:
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    return f"{abs(lat):.1f}°{ns} {abs(lon):.1f}°{ew}"


def _format_iso_date(dt: datetime.date | datetime.datetime) -> str:
    return f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"


def _format_short_date(dt: datetime.date | datetime.datetime) -> str:
    return f"{dt.day:02d} {MONTHS_SHORT[dt.month - 1]} {dt.year}"


def _format_utc_offset(offset: datetime.timedelta | None) -> str:
    if offset is None:
        return "UTC"
    total_min = int(round(offset.total_seconds() / 60.0))
    sign = "+" if total_min >= 0 else "-"
    abs_min = abs(total_min)
    hh, mm = divmod(abs_min, 60)
    return f"UTC{sign}{hh:02d}:{mm:02d}"


def _format_utc_offset_short(offset_hours: float) -> str:
    sign = "+" if offset_hours >= 0 else "-"
    abs_h = abs(offset_hours)
    if abs(abs_h - round(abs_h)) < 0.01:
        return f"UTC{sign}{int(round(abs_h))}"
    hh = int(abs_h)
    mm = int(round((abs_h - hh) * 60))
    return f"UTC{sign}{hh}:{mm:02d}"


def _format_duration_hms(seconds: float) -> str:
    total = max(0, int(seconds))
    hh, rem = divmod(total, 3600)
    mm, ss = divmod(rem, 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def _format_days_hours(seconds: float) -> str:
    total = max(0, int(seconds))
    days, rem = divmod(total, 86400)
    hours = rem // 3600
    if days > 0:
        return f"-{days}d {hours:02d}h"
    mins = (rem % 3600) // 60
    return f"-{hours:02d}h {mins:02d}m"


def _format_countdown_words(seconds: float) -> str:
    total = max(0, int(seconds))
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days > 0:
        return f"{days}d {hours:02d}h"
    if hours > 0:
        return f"{hours}h {mins:02d}m"
    secs = rem % 60
    return f"{mins}m {secs:02d}s"


def _format_grouped_int(val: int) -> str:
    return f"{val:,}".replace(",", " ")


def _nth_sunday(year: int, month: int, n: int) -> int:
    first_wd = calendar.weekday(year, month, 1)
    first_sun = 1 + ((6 - first_wd) % 7)
    return first_sun + (n - 1) * 7


def _last_sunday(year: int, month: int) -> int:
    last_day = calendar.monthrange(year, month)[1]
    last_wd = calendar.weekday(year, month, last_day)
    return last_day - ((last_wd - 6) % 7)


def _fallback_world_time(
    now_utc: datetime.datetime,
    std_offset_h: int,
    dst_rule: str,
) -> tuple[datetime.datetime, float, bool]:
    year = now_utc.year
    is_dst = False
    utc_naive = now_utc.replace(tzinfo=None)

    if dst_rule == "EU":
        start = datetime.datetime(year, 3, _last_sunday(year, 3), 1, 0)
        end = datetime.datetime(year, 10, _last_sunday(year, 10), 1, 0)
        is_dst = start <= utc_naive < end
    elif dst_rule == "US":
        start_day = _nth_sunday(year, 3, 2)
        end_day = _nth_sunday(year, 11, 1)
        start = datetime.datetime(year, 3, start_day, 2, 0) - datetime.timedelta(hours=std_offset_h)
        end = datetime.datetime(year, 11, end_day, 2, 0) - datetime.timedelta(hours=std_offset_h + 1)
        is_dst = start <= utc_naive < end
    elif dst_rule == "AU":
        end_day = _nth_sunday(year, 4, 1)
        start_day = _nth_sunday(year, 10, 1)
        end = datetime.datetime(year, 4, end_day, 3, 0) - datetime.timedelta(hours=std_offset_h + 1)
        start = datetime.datetime(year, 10, start_day, 2, 0) - datetime.timedelta(hours=std_offset_h)
        is_dst = utc_naive < end or utc_naive >= start

    eff_offset = float(std_offset_h + (1 if is_dst else 0))
    local_dt = now_utc + datetime.timedelta(hours=eff_offset)
    return local_dt, eff_offset, is_dst


def _load_zoneinfo_cache() -> dict[str, object | None]:
    cache: dict[str, object | None] = {}
    for code, tz_key, *_ in WORLD_CITIES:
        tz_obj: object | None = None
        if ZoneInfo is not None:
            try:
                tz_obj = ZoneInfo(tz_key)
            except Exception:
                tz_obj = None
        cache[code] = tz_obj
    return cache


def _julian_date(utc: datetime.datetime) -> float:
    y = utc.year
    m = utc.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + (a // 4)
    day_frac = (
        utc.hour * 3600.0
        + utc.minute * 60.0
        + utc.second
        + utc.microsecond * 1e-6
    ) / 86400.0
    return (
        int(365.25 * (y + 4716))
        + int(30.6001 * (m + 1))
        + utc.day
        + day_frac
        + b
        - 1524.5
    )


def _solar_times(
    target_date: datetime.date,
    lat: float,
    lon: float,
) -> tuple[datetime.datetime | None, datetime.datetime | None, datetime.datetime | None, str]:
    noon_utc_ref = datetime.datetime(
        target_date.year, target_date.month, target_date.day,
        12, 0, tzinfo=datetime.timezone.utc,
    )
    d = _julian_date(noon_utc_ref) - J2000_JD
    mean_lon = (280.460 + 0.9856474 * d) % 360.0
    g_rad = math.radians((357.528 + 0.9856003 * d) % 360.0)
    lam_rad = math.radians((mean_lon + 1.915 * math.sin(g_rad) + 0.020 * math.sin(2.0 * g_rad)) % 360.0)
    eps_rad = math.radians(23.439 - 0.0000004 * d)

    decl = math.asin(math.sin(eps_rad) * math.sin(lam_rad))
    ra_deg = math.degrees(math.atan2(math.cos(eps_rad) * math.sin(lam_rad), math.cos(lam_rad))) % 360.0
    eot_min = 4.0 * (((mean_lon - ra_deg + 180.0) % 360.0) - 180.0)
    solar_noon_utc_min = 720.0 - 4.0 * lon - eot_min

    base_utc = datetime.datetime(
        target_date.year, target_date.month, target_date.day,
        tzinfo=datetime.timezone.utc,
    )
    noon_local = (base_utc + datetime.timedelta(minutes=solar_noon_utc_min)).astimezone()

    lat_rad = math.radians(max(-89.9, min(89.9, lat)))
    denom = math.cos(lat_rad) * math.cos(decl)
    if abs(denom) < 1e-9:
        return (None, None, noon_local, "polar")

    cos_ha = (math.cos(math.radians(90.833)) - math.sin(lat_rad) * math.sin(decl)) / denom
    if cos_ha > 1.0:
        return (None, None, noon_local, "polar_night")
    if cos_ha < -1.0:
        return (None, None, noon_local, "polar_day")

    ha_deg = math.degrees(math.acos(cos_ha))
    sunrise_local = (base_utc + datetime.timedelta(minutes=solar_noon_utc_min - 4.0 * ha_deg)).astimezone()
    sunset_local = (base_utc + datetime.timedelta(minutes=solar_noon_utc_min + 4.0 * ha_deg)).astimezone()
    return (sunrise_local, sunset_local, noon_local, "ok")


def _find_next_dst_change(
    now_utc: datetime.datetime,
) -> tuple[datetime.datetime, int] | None:
    base_off = now_utc.astimezone().utcoffset()
    if base_off is None:
        return None
    probe = now_utc.replace(minute=0, second=0, microsecond=0)
    step_hours = 6
    step = datetime.timedelta(hours=step_hours)
    for _ in range(400 * 4):
        nxt = probe + step
        nxt_off = nxt.astimezone().utcoffset()
        if nxt_off is not None and nxt_off != base_off:
            lo_m = 0
            hi_m = step_hours * 60
            while hi_m - lo_m > 1:
                mid_m = (lo_m + hi_m) // 2
                mid_dt = probe + datetime.timedelta(minutes=mid_m)
                mid_off = mid_dt.astimezone().utcoffset()
                if mid_off == base_off:
                    lo_m = mid_m
                else:
                    hi_m = mid_m
            transition_utc = probe + datetime.timedelta(minutes=hi_m)
            delta_min = int(round((nxt_off - base_off).total_seconds() / 60.0))
            return (transition_utc, delta_min)
        probe = nxt
    return None


def _is_work_hour(dt: datetime.datetime) -> bool:
    if dt.weekday() not in WORKDAYS:
        return False
    return WORKDAY_START <= (dt.hour, dt.minute) < WORKDAY_END


def _workday_status(now_local: datetime.datetime) -> tuple[str, str]:
    sh, sm = WORKDAY_START
    eh, em = WORKDAY_END
    sched = f"{sh:02d}:{sm:02d}-{eh:02d}:{em:02d}"
    if (eh, em) <= (sh, sm) or not WORKDAYS:
        return (UI_TEXT["wd_disabled"], UI_TEXT["wd_check"])

    now_naive = now_local.replace(tzinfo=None)
    today_start = datetime.datetime(now_local.year, now_local.month, now_local.day, sh, sm)
    today_end = datetime.datetime(now_local.year, now_local.month, now_local.day, eh, em)

    if now_local.weekday() in WORKDAYS:
        if today_start <= now_naive < today_end:
            total_s = (today_end - today_start).total_seconds()
            elapsed_s = (now_naive - today_start).total_seconds()
            rem_s = total_s - elapsed_s
            pct = (elapsed_s / total_s) * 100.0 if total_s > 0 else 0.0
            return (
                UI_TEXT["wd_left"].format(t=_format_duration_hms(rem_s)),
                UI_TEXT["wd_done"].format(pct=pct, sched=sched),
            )
        if now_naive < today_start:
            rem_s = (today_start - now_naive).total_seconds()
            return (
                UI_TEXT["wd_in"].format(t=_format_duration_hms(rem_s)),
                UI_TEXT["wd_starts"].format(sh=sh, sm=sm, sched=sched),
            )

    for offset in range(1, 8):
        cand_date = now_local.date() + datetime.timedelta(days=offset)
        if cand_date.weekday() in WORKDAYS:
            nxt_start = datetime.datetime(cand_date.year, cand_date.month, cand_date.day, sh, sm)
            rem_s = (nxt_start - now_naive).total_seconds()
            wk = WEEKDAYS_SHORT[cand_date.weekday()]
            return (
                UI_TEXT["wd_off"],
                UI_TEXT["wd_next"].format(
                    wk=wk, sh=sh, sm=sm, t=_format_countdown_words(rem_s)
                ),
            )

    return (UI_TEXT["wd_off"], sched)


def _measure_digit_slot(font_obj: tkfont.Font) -> float:
    return max(1.0, max(float(font_obj.measure(str(d))) for d in range(10)))


def _cap_height_ratio(family: str) -> float:
    name = family.strip().lower()
    if "segoe ui" in name:
        return 0.65
    if any(k in name for k in ("arial", "helvetica", "dejavu sans", "liberation sans", "noto sans")):
        return 0.785
    return 0.73


def _pick_ui_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _pick_clock_font(root: tk.Tk) -> str:
    """Clean sans-serif font with an open oval zero (no center dot or slash)."""
    system = platform.system()
    if system == "Windows":
        candidates = ("Segoe UI", "Arial", "Tahoma", "Verdana")
    elif system == "Darwin":
        candidates = ("Helvetica Neue", "Helvetica", "Arial")
    else:
        candidates = ("Liberation Sans", "DejaVu Sans", "Noto Sans", "Ubuntu")
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return "TkDefaultFont"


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


_BG_RGB = _hex_to_rgb(BG_COLOR)
_PAL = THEMES.get(THEME.strip().lower(), THEMES["obsidian"])

COL_DIGITS = _rgb_hex(_PAL["digits"])
COL_SECONDS = _rgb_hex(_PAL["seconds"])
COL_SUB = _rgb_hex(_PAL["sub"])
COL_LABEL = _rgb_hex(_PAL["label"])
_COLON_ON_RGB = _PAL["colon"]
_COLON_OFF_RGB = _PAL["colon_dim"]
COL_COLON = _rgb_hex(_COLON_ON_RGB)
COL_DIVIDER = _rgb_hex(_PAL["divider"])
COL_TRACK = _rgb_hex(_PAL["track"])
COL_DAYLIGHT = _rgb_hex(_PAL["daylight"])
COL_ACCENT = _rgb_hex(_PAL["accent"])
COL_BAR_ALT = _rgb_hex(_PAL["bar_alt"])
COL_TICK = _rgb_hex(_PAL["tick"])
COL_TICK_MAJOR = _rgb_hex(_PAL["tick_major"])
COL_CAL_WEEKEND = _rgb_hex(_PAL["cal_weekend"])
COL_BRAND = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_ALPHA)
COL_BRAND_LINE = _blend_rgb(_PAL["brand"], _BG_RGB, BRAND_LINE_ALPHA)
COL_LOCK_NOTICE = _blend_rgb(_PAL["brand"], _BG_RGB, LOCK_NOTICE_ALPHA)

COL_PANEL_BG = _blend_rgb(_PAL["panel_tint"], _BG_RGB, 0.56)
COL_PANEL_BORDER = _rgb_hex(_PAL["border"])
COL_ENTRY_BG = _blend_rgb(_PAL["panel_tint"], _BG_RGB, 0.28)
COL_TEXT_PRIMARY = _rgb_hex(_PAL["digits"])
COL_TEXT_MUTED = _rgb_hex(_PAL["sub"])
COL_ACCENT_ACTIVE = _blend_rgb(_PAL["accent"], (255, 255, 255), 0.14)
COL_BTN_TEXT = _rgb_hex(_PAL["btn_text"])
COL_ERROR = _rgb_hex(_PAL["error"])


def run_protected_time_dashboard() -> None:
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

    lock_pos = LOCK_NOTICE_POSITION.strip().lower()
    if lock_pos not in ("top", "bottom"):
        lock_pos = "bottom"

    tz_cache = _load_zoneinfo_cache()
    cal_builder = calendar.Calendar(firstweekday=0)
    session_start_mono = time.monotonic()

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
    clock_family = _pick_clock_font(root)
    mono_family = _pick_mono_font(root)
    cap_ratio = _cap_height_ratio(clock_family)

    canvas = tk.Canvas(
        root,
        bg=BG_COLOR,
        highlightthickness=0,
        bd=0,
        cursor="none",
    )
    canvas.pack(fill="both", expand=True)

    cell_titles = (
        UI_TEXT["cell_utc"],
        UI_TEXT["cell_12h"],
        UI_TEXT["cell_unix"],
        UI_TEXT["cell_workday"].format(sh=WORKDAY_START[0], eh=WORKDAY_END[0]),
        UI_TEXT["cell_sun"].format(coords=_format_coords(SOLAR_LAT, SOLAR_LON)),
        UI_TEXT["cell_dst"],
        UI_TEXT["cell_next_weekend"],
        UI_TEXT["cell_year_end"],
    )
    bar_titles = (
        UI_TEXT["bar_min"],
        UI_TEXT["bar_hour"],
        UI_TEXT["bar_week"],
        UI_TEXT["bar_month"],
        UI_TEXT["bar_quarter"],
        UI_TEXT["bar_year"],
    )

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
        "start_time": session_start_mono,
        "mouse_anchor": None,
        "sw": 1920.0,
        "sh": 1080.0,
        "box_x0": 90.0,
        "box_x1": 1830.0,
        "box_y0": 40.0,
        "box_y1": 1000.0,
        "box_w": 1740.0,
        "box_h": 960.0,
        "scale": 1.0,
        "thin_width": 1,
        "main_px": 150,
        "main_slot_w": 84.0,
        "sec_slot_w": 28.0,
        "main_descent": 30.0,
        "sec_descent": 10.0,
        "cap_h": 96.0,
        "cals_visible": True,
        "cal_l_cx": 240.0,
        "cal_r_cx": 1680.0,
        "cal_cy": 160.0,
        "day_bar_x0": 90.0,
        "day_bar_y": 540.0,
        "day_bar_w": 1740.0,
        "bar_geom": [],
        "last_cache": {},
        "last_color_cache": {},
        "last_colon_step": -1,
        "last_bar_px": {},
        "last_cal_key": None,
        "last_solar_key": None,
        "solar_cache": None,
        "last_dst_key": None,
        "dst_cache": None,
        "fonts": {},
        "ids": {},
    }

    # --- Panel odblokowania / Unlock panel ---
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

    # --- Funkcje pomocnicze panelu i timerów ---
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
            msg = UI_TEXT["err_wrong_one"] if left == 1 else UI_TEXT["err_wrong_many"].format(left=left)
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

    def _set_text(key: str, text: str) -> None:
        cache: dict[str, str] = state["last_cache"]  # type: ignore[assignment]
        if cache.get(key) == text:
            return
        cache[key] = text
        ids: dict[str, int] = state["ids"]  # type: ignore[assignment]
        item_id = ids.get(key)
        if item_id is not None:
            canvas.itemconfigure(item_id, text=text)

    def _set_fill(key: str, color: str) -> None:
        cache: dict[str, str] = state["last_color_cache"]  # type: ignore[assignment]
        if cache.get(key) == color:
            return
        cache[key] = color
        ids: dict[str, int] = state["ids"]  # type: ignore[assignment]
        item_id = ids.get(key)
        if item_id is not None:
            canvas.itemconfigure(item_id, fill=color)

    def _draw_mini_calendar(
        year: int,
        month: int,
        today: datetime.date | None,
        cx: float,
        cy: float,
    ) -> None:
        fonts: dict[str, tkfont.Font] = state["fonts"]  # type: ignore[assignment]
        s = float(state["scale"])
        weeks = cal_builder.monthdayscalendar(year, month)
        cell_w = max(19.0, 26.0 * s)
        wk_w = max(21.0, 28.0 * s)
        row_h = max(13.0, 17.5 * s)
        title_h = max(18.0, 23.0 * s)
        hdr_h = max(14.0, 18.0 * s)

        total_w = wk_w + 7.0 * cell_w
        total_h = title_h + hdr_h + len(weeks) * row_h
        x0 = cx - total_w * 0.5
        y0 = cy - total_h * 0.5

        title_text = f"{MONTHS_CAL_TITLE[month - 1].upper()} {year}"
        canvas.create_text(
            cx, y0 + title_h * 0.42,
            text=title_text,
            font=fonts["cal_title"],
            fill=COL_SUB,
            anchor="center",
            tags="cal",
        )

        hdr_y = y0 + title_h + hdr_h * 0.45
        canvas.create_text(
            x0 + wk_w * 0.5, hdr_y,
            text=UI_TEXT["cal_week_hdr"],
            font=fonts["cal_hdr"],
            fill=COL_DIVIDER,
            anchor="center",
            tags="cal",
        )
        for col_idx, letter in enumerate(CAL_DAY_HEADERS):
            hx = x0 + wk_w + (col_idx + 0.5) * cell_w
            canvas.create_text(
                hx, hdr_y,
                text=letter,
                font=fonts["cal_hdr"],
                fill=COL_CAL_WEEKEND if col_idx >= 5 else COL_LABEL,
                anchor="center",
                tags="cal",
            )

        rows_y0 = y0 + title_h + hdr_h
        for row_idx, week in enumerate(weeks):
            ry = rows_y0 + (row_idx + 0.5) * row_h
            first_day = next((d for d in week if d > 0), 0)
            if first_day > 0:
                iso_w = datetime.date(year, month, first_day).isocalendar()[1]
                canvas.create_text(
                    x0 + wk_w * 0.5, ry,
                    text=f"{iso_w:02d}",
                    font=fonts["cal_wk"],
                    fill=COL_LABEL,
                    anchor="center",
                    tags="cal",
                )
            for col_idx, day in enumerate(week):
                if day == 0:
                    continue
                dx = x0 + wk_w + (col_idx + 0.5) * cell_w
                is_today = (
                    today is not None
                    and today.year == year
                    and today.month == month
                    and today.day == day
                )
                if is_today:
                    pad_x = cell_w * 0.43
                    pad_y = row_h * 0.42
                    canvas.create_rectangle(
                        dx - pad_x, ry - pad_y,
                        dx + pad_x, ry + pad_y,
                        fill=COL_ACCENT,
                        outline="",
                        tags=("cal", "cal_bg"),
                    )
                    fg_col = COL_BTN_TEXT
                    fnt = fonts["cal_today"]
                else:
                    fg_col = COL_CAL_WEEKEND if col_idx >= 5 else COL_SUB
                    fnt = fonts["cal_day"]
                canvas.create_text(
                    dx, ry,
                    text=str(day),
                    font=fnt,
                    fill=fg_col,
                    anchor="center",
                    tags="cal",
                )

    def _draw_calendars(today: datetime.date) -> None:
        canvas.delete("cal")
        if not state["cals_visible"]:
            return
        _draw_mini_calendar(
            today.year, today.month, today,
            float(state["cal_l_cx"]), float(state["cal_cy"]),
        )
        ny, nm = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        _draw_mini_calendar(
            ny, nm, None,
            float(state["cal_r_cx"]), float(state["cal_cy"]),
        )
        canvas.tag_lower("cal_bg")

    def _draw_daylight_span(
        local_date: datetime.date,
        sunrise: datetime.datetime | None,
        sunset: datetime.datetime | None,
    ) -> None:
        canvas.delete("day_sun")
        if not SHOW_DAYLIGHT_SPAN or sunrise is None or sunset is None:
            return
        if sunrise.date() != local_date or sunset.date() != local_date or sunset <= sunrise:
            return
        x0 = float(state["day_bar_x0"])
        w = float(state["day_bar_w"])
        y_base = float(state["day_bar_y"])
        s = float(state["scale"])
        thin_w = int(state["thin_width"])

        sr_frac = (sunrise.hour * 3600.0 + sunrise.minute * 60.0 + sunrise.second) / 86400.0
        ss_frac = (sunset.hour * 3600.0 + sunset.minute * 60.0 + sunset.second) / 86400.0
        span_y = y_base - max(5.5, 7.5 * s)
        sx1 = x0 + w * max(0.0, min(1.0, sr_frac))
        sx2 = x0 + w * max(0.0, min(1.0, ss_frac))
        tick_h = max(3.0, 4.0 * s)

        canvas.create_line(sx1, span_y, sx2, span_y, fill=COL_DAYLIGHT, width=max(1, thin_w), tags="day_sun")
        canvas.create_line(sx1, span_y - tick_h * 0.4, sx1, span_y + tick_h, fill=COL_DAYLIGHT, width=thin_w, tags="day_sun")
        canvas.create_line(sx2, span_y - tick_h * 0.4, sx2, span_y + tick_h, fill=COL_DAYLIGHT, width=thin_w, tags="day_sun")
        canvas.tag_lower("day_sun")

    def _configure_metrics(sw: float, sh: float) -> None:
        margin_x = max(32.0, sw * 0.042)
        avail_w = max(560.0, sw - margin_x * 2.0)
        box_w = min(avail_w, max(960.0, sh * 1.66))
        top_pad = max(50.0, sh * 0.068) if (SHOW_LOCK_NOTICE and lock_pos == "top") else max(22.0, sh * 0.032)
        bot_pad = (
            max(72.0, sh * 0.095)
            if (SHOW_BRAND and SHOW_LOCK_NOTICE and lock_pos == "bottom")
            else max(58.0, sh * 0.082)
            if (SHOW_BRAND or (SHOW_LOCK_NOTICE and lock_pos == "bottom"))
            else max(24.0, sh * 0.034)
        )

        box_h = max(420.0, sh - top_pad - bot_pad)
        box_x0 = (sw - box_w) * 0.5
        box_x1 = box_x0 + box_w
        box_y0 = top_pad
        box_y1 = top_pad + box_h

        s = max(0.70, min(1.52, min(box_w / 1460.0, box_h / 820.0)))
        thin_w = 1 if sh <= 1440.0 else 2

        state["sw"] = sw
        state["sh"] = sh
        state["box_x0"] = box_x0
        state["box_x1"] = box_x1
        state["box_y0"] = box_y0
        state["box_y1"] = box_y1
        state["box_w"] = box_w
        state["box_h"] = box_h
        state["scale"] = s
        state["thin_width"] = thin_w

        fonts: dict[str, tkfont.Font] = state["fonts"]  # type: ignore[assignment]
        hero_px = max(54, min(184, int(round(min(box_h * 0.155, box_w * 0.098)))))
        sec_px = max(20, int(round(hero_px * 0.36)))

        fonts["main"].configure(size=-hero_px)
        fonts["sec"].configure(size=-sec_px)
        fonts["eyebrow"].configure(size=-max(11, int(round(16.0 * s))))
        fonts["sub_hero"].configure(size=-max(11, int(round(14.0 * s))))
        fonts["cal_title"].configure(size=-max(9, int(round(11.5 * s))))
        fonts["cal_hdr"].configure(size=-max(8, int(round(10.0 * s))))
        fonts["cal_wk"].configure(size=-max(8, int(round(9.5 * s))))
        fonts["cal_day"].configure(size=-max(9, int(round(11.0 * s))))
        fonts["cal_today"].configure(size=-max(9, int(round(11.0 * s))))
        fonts["cell_lbl"].configure(size=-max(9, int(round(11.5 * s))))
        fonts["cell_val"].configure(size=-max(14, int(round(22.0 * s))))
        fonts["cell_sub"].configure(size=-max(9, int(round(12.0 * s))))
        fonts["bar_lbl"].configure(size=-max(9, int(round(11.5 * s))))
        fonts["bar_val"].configure(size=-max(9, int(round(12.0 * s))))
        fonts["tick_lbl"].configure(size=-max(8, int(round(10.0 * s))))
        fonts["wc_top"].configure(size=-max(9, int(round(11.5 * s))))
        fonts["wc_time"].configure(size=-max(14, int(round(22.5 * s))))
        fonts["wc_sub"].configure(size=-max(9, int(round(11.5 * s))))
        fonts["footer"].configure(size=-max(9, int(round(12.0 * s))))
        fonts["brand"].configure(size=-max(12, int(round(15.0 * s))))
        fonts["lock"].configure(size=-max(10, int(round(12.0 * s))))

        state["main_px"] = hero_px
        state["main_slot_w"] = _measure_digit_slot(fonts["main"])
        state["sec_slot_w"] = _measure_digit_slot(fonts["sec"])
        state["main_descent"] = float(fonts["main"].metrics("descent"))
        state["sec_descent"] = float(fonts["sec"].metrics("descent"))
        state["cap_h"] = float(fonts["main"].metrics("ascent")) * cap_ratio

    def _position_all() -> None:
        ids: dict[str, int] = state["ids"]  # type: ignore[assignment]
        fonts: dict[str, tkfont.Font] = state["fonts"]  # type: ignore[assignment]

        sw = float(state["sw"])
        sh = float(state["sh"])
        x0 = float(state["box_x0"])
        x1 = float(state["box_x1"])
        y0 = float(state["box_y0"])
        y1 = float(state["box_y1"])
        bw = float(state["box_w"])
        bh = float(state["box_h"])
        cx = (x0 + x1) * 0.5
        s = float(state["scale"])
        thin_w = int(state["thin_width"])

        hero_h = bh * 0.285
        grid_h = bh * 0.275
        bars_h = bh * 0.265
        wc_h = bh * 0.125
        foot_h = bh - hero_h - grid_h - bars_h - wc_h

        y_hero_top = y0
        y_grid_top = y_hero_top + hero_h
        y_bars_top = y_grid_top + grid_h
        y_wc_top = y_bars_top + bars_h
        y_foot_top = y_wc_top + wc_h

        canvas.delete("frame")

        def _hline(y_pos: float, lx: float = x0, rx: float = x1) -> None:
            canvas.create_line(lx, y_pos, rx, y_pos, fill=COL_DIVIDER, width=thin_w, tags="frame")

        def _vline(x_pos: float, ty: float, by: float) -> None:
            canvas.create_line(x_pos, ty, x_pos, by, fill=COL_DIVIDER, width=thin_w, tags="frame")

        _hline(y_grid_top)
        _hline(y_bars_top)
        _hline(y_wc_top)
        _hline(y_foot_top)

        hero_px = float(state["main_px"])
        m_slot = float(state["main_slot_w"])
        s_slot = float(state["sec_slot_w"])
        cap_h = float(state["cap_h"])
        main_desc = float(state["main_descent"])
        sec_desc = float(state["sec_descent"])

        colon_gap = hero_px * COLON_GAP_RATIO
        dot_r = max(2.2, hero_px * COLON_DOT_RATIO)
        colon_w = colon_gap * 2.0 + dot_r * 2.0
        sec_gap = hero_px * 0.12

        clock_total_w = m_slot * 4.0 + colon_w + sec_gap + s_slot * 2.0
        clock_left = cx - clock_total_w * 0.5
        clock_right = clock_left + clock_total_w
        hero_center_y = y_hero_top + hero_h * 0.51
        base_y = hero_center_y + cap_h * 0.5
        cap_top = base_y - cap_h

        canvas.coords(ids["eyebrow"], cx, y_hero_top + hero_h * 0.135)
        canvas.coords(ids["sub_hero"], cx, y_hero_top + hero_h * 0.885)

        main_y = base_y + main_desc
        canvas.coords(ids["h1"], clock_left + m_slot * 0.5, main_y)
        canvas.coords(ids["h2"], clock_left + m_slot * 1.5, main_y)

        colon_cx = clock_left + m_slot * 2.0 + colon_gap + dot_r
        dot_top_y = cap_top + cap_h * 0.36
        dot_bot_y = cap_top + cap_h * 0.64
        canvas.coords(
            ids["colon_top"],
            colon_cx - dot_r, dot_top_y - dot_r,
            colon_cx + dot_r, dot_top_y + dot_r,
        )
        canvas.coords(
            ids["colon_bot"],
            colon_cx - dot_r, dot_bot_y - dot_r,
            colon_cx + dot_r, dot_bot_y + dot_r,
        )

        min_x = clock_left + m_slot * 2.0 + colon_w
        canvas.coords(ids["m1"], min_x + m_slot * 0.5, main_y)
        canvas.coords(ids["m2"], min_x + m_slot * 1.5, main_y)

        sec_x = min_x + m_slot * 2.0 + sec_gap
        sec_y = base_y + sec_desc
        canvas.coords(ids["s1"], sec_x + s_slot * 0.5, sec_y)
        canvas.coords(ids["s2"], sec_x + s_slot * 1.5, sec_y)

        side_space_l = clock_left - x0
        side_space_r = x1 - clock_right
        min_cal_w = 240.0 * s
        state["cals_visible"] = (
            SHOW_MONTH_CALENDARS
            and side_space_l >= min_cal_w
            and side_space_r >= min_cal_w
        )
        if state["cals_visible"]:
            state["cal_l_cx"] = x0 + side_space_l * 0.44
            state["cal_r_cx"] = clock_right + side_space_r * 0.56
            state["cal_cy"] = hero_center_y
        state["last_cal_key"] = None

        col_w = bw / 4.0
        row_h = grid_h / 2.0
        _hline(y_grid_top + row_h)
        for c in range(1, 4):
            _vline(x0 + c * col_w, y_grid_top + 10.0 * s, y_bars_top - 10.0 * s)

        for idx in range(8):
            r = idx // 4
            c = idx % 4
            cell_cx = x0 + (c + 0.5) * col_w
            cell_top = y_grid_top + r * row_h
            canvas.coords(ids[f"cell_lbl_{idx}"], cell_cx, cell_top + row_h * 0.22)
            canvas.coords(ids[f"cell_val_{idx}"], cell_cx, cell_top + row_h * 0.52)
            canvas.coords(ids[f"cell_sub_{idx}"], cell_cx, cell_top + row_h * 0.80)

        day_section_h = bars_h * 0.30
        sub_section_top = y_bars_top + day_section_h + 6.0 * s
        sub_section_h = bars_h - day_section_h - 10.0 * s
        bar_pad_x = max(14.0, 22.0 * s)

        db_x0 = x0 + bar_pad_x
        db_x1 = x1 - bar_pad_x
        db_w = db_x1 - db_x0
        db_lbl_y = y_bars_top + day_section_h * 0.26
        db_y = y_bars_top + day_section_h * 0.59
        db_line_w = max(2, int(round(2.8 * s)))

        state["day_bar_x0"] = db_x0
        state["day_bar_y"] = db_y
        state["day_bar_w"] = db_w

        canvas.coords(ids["day_lbl"], db_x0, db_lbl_y)
        canvas.coords(ids["day_val"], db_x1, db_lbl_y)
        canvas.coords(ids["day_bg"], db_x0, db_y, db_x1, db_y)
        canvas.itemconfigure(ids["day_bg"], width=db_line_w)
        canvas.itemconfigure(ids["day_fg"], width=db_line_w)

        tick_top = db_y + max(3.0, 4.0 * s)
        for hr in range(25):
            tx = db_x0 + db_w * (hr / 24.0)
            is_maj = hr % 6 == 0
            th = max(6.0, 8.5 * s) if is_maj else max(3.0, 4.2 * s)
            canvas.create_line(
                tx, tick_top, tx, tick_top + th,
                fill=COL_TICK_MAJOR if is_maj else COL_TICK,
                width=thin_w,
                tags="frame",
            )
        tick_lbl_y = tick_top + max(13.0, 16.0 * s)
        for hr_label in (0, 6, 12, 18, 24):
            tx = db_x0 + db_w * (hr_label / 24.0)
            canvas.coords(ids[f"day_tick_{hr_label}"], tx, tick_lbl_y)

        col_gap = max(28.0, 44.0 * s)
        sub_col_w = (bw - bar_pad_x * 2.0 - col_gap) * 0.5
        sub_row_h = sub_section_h / 3.0
        sub_line_w = max(2, int(round(2.4 * s)))
        bar_geom: list[tuple[float, float, float]] = []

        for idx in range(6):
            col = idx // 3
            row = idx % 3
            bx0 = x0 + bar_pad_x + col * (sub_col_w + col_gap)
            bx1 = bx0 + sub_col_w
            ry = sub_section_top + row * sub_row_h
            lbl_y = ry + sub_row_h * 0.34
            line_y = ry + sub_row_h * 0.68
            bar_geom.append((bx0, line_y, sub_col_w))

            canvas.coords(ids[f"bar_lbl_{idx}"], bx0, lbl_y)
            canvas.coords(ids[f"bar_val_{idx}"], bx1, lbl_y)
            canvas.coords(ids[f"bar_bg_{idx}"], bx0, line_y, bx1, line_y)
            canvas.itemconfigure(ids[f"bar_bg_{idx}"], width=sub_line_w)
            canvas.itemconfigure(ids[f"bar_fg_{idx}"], width=sub_line_w)

        state["bar_geom"] = bar_geom
        state["last_bar_px"] = {}
        state["last_solar_key"] = None

        wc_col_w = bw / 6.0
        for c in range(1, 6):
            _vline(x0 + c * wc_col_w, y_wc_top + 10.0 * s, y_foot_top - 10.0 * s)
        for c in range(6):
            wcx = x0 + (c + 0.5) * wc_col_w
            canvas.coords(ids[f"wc_top_{c}"], wcx, y_wc_top + wc_h * 0.22)
            canvas.coords(ids[f"wc_time_{c}"], wcx, y_wc_top + wc_h * 0.52)
            canvas.coords(ids[f"wc_sub_{c}"], wcx, y_wc_top + wc_h * 0.81)

        canvas.coords(ids["footer"], cx, y_foot_top + foot_h * 0.52)

        bottom_area_y0 = y1 + 8.0 * s
        if SHOW_BRAND and SHOW_LOCK_NOTICE and lock_pos == "bottom":
            brand_y = bottom_area_y0 + (sh - bottom_area_y0) * 0.30
            lock_y = bottom_area_y0 + (sh - bottom_area_y0) * 0.72
        elif SHOW_BRAND:
            brand_y = bottom_area_y0 + (sh - bottom_area_y0) * 0.48
            lock_y = max(24.0, sh * 0.036)
        else:
            brand_y = 0.0
            lock_y = max(24.0, sh * 0.036) if lock_pos == "top" else sh - max(24.0, sh * 0.042)

        if SHOW_BRAND:
            brand_w = max(48.0, float(fonts["brand"].measure(BRAND_TEXT)))
            brand_h = max(12.0, float(fonts["brand"].metrics("linespace")))
            canvas.coords(ids["brand"], sw * 0.5, brand_y)
            if SHOW_BRAND_LINE:
                lhw = max(22.0, brand_w * 0.40)
                ly = brand_y + brand_h * 0.5 + 3.0 * s
                canvas.coords(ids["brand_line"], sw * 0.5 - lhw, ly, sw * 0.5 + lhw, ly)
                canvas.itemconfigure(ids["brand_line"], width=thin_w)

        if SHOW_LOCK_NOTICE:
            text_w = max(80.0, float(fonts["lock"].measure(UI_TEXT["lock_notice"])))
            body_w = max(8.5, 10.6 * s)
            body_h = max(6.4, 8.0 * s)
            shackle_r = body_w * 0.34
            gap = max(6.5, 8.5 * s)
            start_x = (sw - (body_w + gap + text_w)) * 0.5
            icx = start_x + body_w * 0.5
            body_top = lock_y - (body_h - shackle_r) * 0.5
            canvas.coords(
                ids["lock_shackle"],
                icx - shackle_r, body_top - shackle_r,
                icx + shackle_r, body_top + shackle_r,
            )
            canvas.itemconfigure(ids["lock_shackle"], width=thin_w)
            canvas.coords(
                ids["lock_body"],
                icx - body_w * 0.5, body_top,
                icx + body_w * 0.5, body_top + body_h,
            )
            canvas.itemconfigure(ids["lock_body"], width=thin_w)
            kr = max(1.0, 1.2 * s)
            ky = body_top + body_h * 0.52
            canvas.coords(ids["lock_keyhole"], icx - kr, ky - kr, icx + kr, ky + kr)
            canvas.coords(ids["lock_text"], start_x + body_w + gap, lock_y)

        canvas.tag_lower("frame")

    def _update_bar_line(key: str, x0: float, y_pos: float, width_full: float, frac: float) -> None:
        clamped = max(0.0, min(1.0, frac))
        px = width_full * clamped
        last_px: dict[str, float] = state["last_bar_px"]  # type: ignore[assignment]
        prev = last_px.get(key, -1.0)
        if abs(px - prev) < 0.45:
            return
        last_px[key] = px
        ids: dict[str, int] = state["ids"]  # type: ignore[assignment]
        item_id = ids[key]
        if px < 1.0:
            canvas.itemconfigure(item_id, state="hidden")
        else:
            canvas.coords(item_id, x0, y_pos, x0 + px, y_pos)
            canvas.itemconfigure(item_id, state="normal")

    def _draw_all(force_layout: bool = False) -> None:
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        now_local = now_utc.astimezone()
        local_date = now_local.date()
        now_naive = now_local.replace(tzinfo=None)
        ids: dict[str, int] = state["ids"]  # type: ignore[assignment]

        if force_layout:
            _position_all()

        hh_str = f"{now_local.hour:02d}"
        mm_str = f"{now_local.minute:02d}"
        ss_str = f"{now_local.second:02d}"
        _set_text("h1", hh_str[0])
        _set_text("h2", hh_str[1])
        _set_text("m1", mm_str[0])
        _set_text("m2", mm_str[1])
        _set_text("s1", ss_str[0])
        _set_text("s2", ss_str[1])

        if BLINK_COLON:
            sec_frac = now_local.microsecond * 1e-6
            if SMOOTH_COLON:
                pulse = math.cos(sec_frac * math.tau) * 0.5 + 0.5
                step = int(round(pulse * 24.0))
                if step != state["last_colon_step"]:
                    state["last_colon_step"] = step
                    col = _blend_rgb(_COLON_ON_RGB, _COLON_OFF_RGB, step / 24.0)
                    canvas.itemconfigure(ids["colon_top"], fill=col)
                    canvas.itemconfigure(ids["colon_bot"], fill=col)
            else:
                step = 1 if sec_frac < 0.5 else 0
                if step != state["last_colon_step"]:
                    state["last_colon_step"] = step
                    col = _rgb_hex(_COLON_ON_RGB if step else _COLON_OFF_RGB)
                    canvas.itemconfigure(ids["colon_top"], fill=col)
                    canvas.itemconfigure(ids["colon_bot"], fill=col)

        tz_name = now_local.tzname() or "LOCAL"
        tz_off = now_local.utcoffset()
        tz_off_str = _format_utc_offset(tz_off)
        dst_td = now_local.dst()
        if dst_td is None:
            dst_str = ""
        elif dst_td.total_seconds() > 0:
            dst_str = UI_TEXT["dst_on"]
        else:
            dst_str = UI_TEXT["dst_off"]

        eyebrow = (
            f"{WEEKDAYS_FULL[now_local.weekday()].upper()} · "
            f"{now_local.day} {MONTHS_HEADER[now_local.month - 1].upper()} {now_local.year}"
            f"   |   {tz_name} ({tz_off_str}){dst_str}"
        )
        _set_text("eyebrow", eyebrow)

        iso_y, iso_w, _iso_wd = now_local.isocalendar()
        days_in_year = 366 if calendar.isleap(now_local.year) else 365
        day_of_year = now_local.timetuple().tm_yday
        q_num = (now_local.month - 1) // 3 + 1
        days_left_year = days_in_year - day_of_year
        iso_ts = now_local.replace(microsecond=0).isoformat()
        sub_hero = (
            f"ISO {iso_ts}   ·   {iso_y}-{UI_TEXT['week_prefix']}{iso_w:02d}   ·   "
            f"Q{q_num}   ·   {UI_TEXT['day_word']} {day_of_year}/{days_in_year}   ·   "
            f"{days_left_year}d {UI_TEXT['left_short']}"
        )
        _set_text("sub_hero", sub_hero)

        if state["last_cal_key"] != local_date:
            state["last_cal_key"] = local_date
            _draw_calendars(local_date)

        off_min = int(round(tz_off.total_seconds() / 60.0)) if tz_off else 0
        solar_key = (local_date, off_min)
        if state["last_solar_key"] != solar_key:
            state["last_solar_key"] = solar_key
            sr, ss, noon, status = _solar_times(local_date, SOLAR_LAT, SOLAR_LON)
            next_sr, _, _, next_status = _solar_times(
                local_date + datetime.timedelta(days=1), SOLAR_LAT, SOLAR_LON
            )
            state["solar_cache"] = (sr, ss, noon, status, next_sr, next_status)
            _draw_daylight_span(local_date, sr, ss)

        dst_key = (local_date, off_min)
        cached_dst = state["dst_cache"]
        if (
            state["last_dst_key"] != dst_key
            or (isinstance(cached_dst, tuple) and cached_dst[0] <= now_utc)
        ):
            state["last_dst_key"] = dst_key
            state["dst_cache"] = _find_next_dst_change(now_utc)
            cached_dst = state["dst_cache"]

        local_sec_of_day = (
            now_local.hour * 3600.0
            + now_local.minute * 60.0
            + now_local.second
            + now_local.microsecond * 1e-6
        )

        # 0: UTC / Zulu
        _set_text("cell_val_0", f"{now_utc.hour:02d}:{now_utc.minute:02d}:{now_utc.second:02d} UTC")
        _set_text("cell_sub_0", f"{_format_iso_date(now_utc)} · Z (+00:00)")

        # 1: Zegar 12H
        h12 = now_local.hour % 12 or 12
        mer = "AM" if now_local.hour < 12 else "PM"
        if now_local.hour < 12:
            sub_12 = UI_TEXT["noon_in"].format(t=_format_duration_hms(43200.0 - local_sec_of_day))
        else:
            sub_12 = UI_TEXT["midnight_in"].format(t=_format_duration_hms(86400.0 - local_sec_of_day))
        _set_text("cell_val_1", f"{h12:02d}:{now_local.minute:02d}:{now_local.second:02d} {mer}")
        _set_text("cell_sub_1", sub_12)

        # 2: Unix Timestamp
        unix_now = int(now_utc.timestamp())
        day_start_utc = datetime.datetime(
            now_utc.year, now_utc.month, now_utc.day, tzinfo=datetime.timezone.utc
        )
        unix_day0 = int(day_start_utc.timestamp())
        _set_text("cell_val_2", _format_grouped_int(unix_now))
        _set_text("cell_sub_2", f"00:00Z: {_format_grouped_int(unix_day0)}")

        # 3: Dzień roboczy
        wd_val, wd_sub = _workday_status(now_local)
        _set_text("cell_val_3", wd_val)
        _set_text("cell_sub_3", wd_sub)

        # 4: Wschód / zachód Słońca
        sr, ss, noon, s_status, next_sr, next_s_status = state["solar_cache"]  # type: ignore[misc]
        if s_status == "ok" and sr is not None and ss is not None:
            light_sec = max(0.0, (ss - sr).total_seconds())
            lh = int(light_sec // 3600)
            lm = int((light_sec % 3600) // 60)
            sr_str = f"{sr.hour:02d}:{sr.minute:02d}"
            ss_str = f"{ss.hour:02d}:{ss.minute:02d}"
            _set_text("cell_val_4", f"{sr_str} / {ss_str}")
            if now_local < sr:
                rem = (sr - now_local).total_seconds()
                _set_text("cell_sub_4", UI_TEXT["sun_light"].format(lh=lh, lm=lm, t=_format_countdown_words(rem)))
            elif now_local < ss:
                rem = (ss - now_local).total_seconds()
                _set_text("cell_sub_4", UI_TEXT["sun_sets"].format(lh=lh, lm=lm, t=_format_countdown_words(rem)))
            elif next_s_status == "ok" and next_sr is not None:
                rem = (next_sr - now_local).total_seconds()
                _set_text("cell_sub_4", UI_TEXT["sun_light"].format(lh=lh, lm=lm, t=_format_countdown_words(rem)))
            elif noon is not None:
                _set_text("cell_sub_4", UI_TEXT["sun_noon"].format(lh=lh, lm=lm, t=f"{noon.hour:02d}:{noon.minute:02d}"))
            else:
                _set_text("cell_sub_4", UI_TEXT["sun_daylight"].format(lh=lh, lm=lm))
        elif s_status == "polar_night":
            _set_text("cell_val_4", UI_TEXT["sun_polar_night"])
            _set_text("cell_sub_4", UI_TEXT["sun_no_rise"])
        elif s_status == "polar_day":
            _set_text("cell_val_4", UI_TEXT["sun_polar_day"])
            _set_text("cell_sub_4", UI_TEXT["sun_24h"])
        else:
            _set_text("cell_val_4", UI_TEXT["sun_na"])
            _set_text("cell_sub_4", UI_TEXT["sun_check"])

        # 5: Zmiana czasu DST
        if isinstance(cached_dst, tuple):
            dst_utc, delta_min = cached_dst
            dst_local = dst_utc.astimezone()
            rem_dst = (dst_utc - now_utc).total_seconds()
            sign = "+" if delta_min > 0 else "-"
            abs_dm = abs(delta_min)
            shift_txt = f"{sign}{abs_dm // 60}h" if abs_dm % 60 == 0 else f"{sign}{abs_dm}m"
            dir_txt = UI_TEXT["dst_fwd"] if delta_min > 0 else UI_TEXT["dst_back"]
            _set_text("cell_val_5", _format_short_date(dst_local))
            _set_text("cell_sub_5", UI_TEXT["dst_in"].format(t=_format_countdown_words(rem_dst), shift=shift_txt, dir=dir_txt))
        else:
            _set_text("cell_val_5", UI_TEXT["dst_none"])
            _set_text("cell_sub_5", UI_TEXT["dst_fixed"].format(off=tz_off_str))

        # 6: Weekend
        wd = now_local.weekday()
        if wd < 5:
            sat_date = local_date + datetime.timedelta(days=(5 - wd))
            sat_dt = datetime.datetime(sat_date.year, sat_date.month, sat_date.day)
            rem_wknd = (sat_dt - now_naive).total_seconds()
            _set_text("cell_lbl_6", UI_TEXT["cell_next_weekend"])
            _set_text("cell_val_6", f"{WEEKDAYS_SHORT[5]}, {sat_date.day:02d} {MONTHS_SHORT[sat_date.month - 1]}")
            _set_text("cell_sub_6", UI_TEXT["wknd_in"].format(t=_format_countdown_words(rem_wknd)))
        else:
            mon_date = local_date + datetime.timedelta(days=(7 - wd))
            mon_dt = datetime.datetime(mon_date.year, mon_date.month, mon_date.day)
            rem_mon = (mon_dt - now_naive).total_seconds()
            _set_text("cell_lbl_6", UI_TEXT["cell_weekend"])
            _set_text("cell_val_6", UI_TEXT["wknd_active"])
            _set_text("cell_sub_6", UI_TEXT["wknd_mon"].format(t=_format_countdown_words(rem_mon)))

        # 7: Koniec roku
        yr_start_dt = datetime.datetime(now_local.year, 1, 1)
        yr_end_dt = datetime.datetime(now_local.year + 1, 1, 1)
        yr_elapsed = (now_naive - yr_start_dt).total_seconds()
        yr_total = (yr_end_dt - yr_start_dt).total_seconds()
        yr_rem = yr_total - yr_elapsed
        yr_frac = yr_elapsed / yr_total
        ny_wk = WEEKDAYS_SHORT[yr_end_dt.weekday()]
        _set_text("cell_val_7", _format_countdown_words(yr_rem))
        _set_text("cell_sub_7", f"{ny_wk}, 01 {MONTHS_SHORT[0]} {now_local.year + 1} · {yr_frac * 100.0:.1f}%")

        # Paski postępu
        day_frac = local_sec_of_day / 86400.0
        sec_val = now_local.second + (now_local.microsecond * 1e-6 if SWEEP_BARS else 0.0)
        min_frac = sec_val / 60.0
        hour_sec = now_local.minute * 60.0 + sec_val
        hour_frac = hour_sec / 3600.0

        week_sec = now_local.weekday() * 86400.0 + local_sec_of_day
        week_frac = week_sec / (7.0 * 86400.0)

        days_in_month = calendar.monthrange(now_local.year, now_local.month)[1]
        month_sec = (now_local.day - 1) * 86400.0 + local_sec_of_day
        month_total_sec = days_in_month * 86400.0
        month_frac = month_sec / month_total_sec

        q_start_m = (q_num - 1) * 3 + 1
        q_start_dt = datetime.datetime(now_local.year, q_start_m, 1)
        q_end_dt = (
            datetime.datetime(now_local.year + 1, 1, 1)
            if q_num == 4 else
            datetime.datetime(now_local.year, q_start_m + 3, 1)
        )
        q_elapsed = (now_naive - q_start_dt).total_seconds()
        q_total = (q_end_dt - q_start_dt).total_seconds()
        q_frac = q_elapsed / q_total
        q_day_cur = int(q_elapsed // 86400) + 1
        q_days_tot = int(round(q_total / 86400.0))

        day_lbl = UI_TEXT["day_lbl"].format(elapsed=_format_grouped_int(int(local_sec_of_day)))
        day_val = f"{day_frac * 100.0:5.2f}%  ·  -{_format_duration_hms(86400.0 - local_sec_of_day)}"
        _set_text("day_lbl", day_lbl)
        _set_text("day_val", day_val)
        _update_bar_line(
            "day_fg",
            float(state["day_bar_x0"]),
            float(state["day_bar_y"]),
            float(state["day_bar_w"]),
            day_frac if SWEEP_BARS else int(local_sec_of_day) / 86400.0,
        )

        mon_short = MONTHS_SHORT[now_local.month - 1].upper()
        bar_data = (
            (min_frac, f"{now_local.second:02d}/60 s · {min_frac * 100:4.1f}% · -{60 - now_local.second:02d}s"),
            (hour_frac, f"{now_local.minute:02d}/60 m · {hour_frac * 100:4.1f}% · -{_format_duration_hms(3600.0 - hour_sec)[3:]}"),
            (week_frac, f"{UI_TEXT['week_prefix']}{iso_w:02d} ({wd + 1}/7) · {week_frac * 100:4.1f}% · {_format_days_hours(604800.0 - week_sec)}"),
            (month_frac, f"{mon_short} {now_local.day:02d}/{days_in_month} · {month_frac * 100:4.1f}% · {_format_days_hours(month_total_sec - month_sec)}"),
            (q_frac, f"Q{q_num} {q_day_cur}/{q_days_tot}d · {q_frac * 100:4.1f}% · {_format_days_hours(q_total - q_elapsed)}"),
            (yr_frac, f"{day_of_year}/{days_in_year}d · {yr_frac * 100:5.2f}% · {_format_days_hours(yr_rem)}"),
        )
        bar_geom: list[tuple[float, float, float]] = state["bar_geom"]  # type: ignore[assignment]
        for idx, (frac, text_val) in enumerate(bar_data):
            _set_text(f"bar_val_{idx}", text_val)
            if idx < len(bar_geom):
                bx0, by, bw_sub = bar_geom[idx]
                _update_bar_line(f"bar_fg_{idx}", bx0, by, bw_sub, frac)

        # Zegary światowe
        for c, (code, _tz_key, name_pl, name_en, std_h, dst_rule) in enumerate(WORLD_CITIES):
            tz_obj = tz_cache.get(code)
            if tz_obj is not None:
                city_dt = now_utc.astimezone(tz_obj)  # type: ignore[arg-type]
                off_td = city_dt.utcoffset()
                off_h = (off_td.total_seconds() / 3600.0) if off_td else float(std_h)
                dst_td_city = city_dt.dst()
                city_dst = bool(dst_td_city and dst_td_city.total_seconds() > 0)
            else:
                city_dt, off_h, city_dst = _fallback_world_time(now_utc, std_h, dst_rule)

            day_diff = (city_dt.date() - local_date).days
            diff_tag = f" {'+' if day_diff > 0 else ''}{day_diff}d" if day_diff != 0 else ""
            dst_tag = " · DST" if city_dst else ""
            is_open = _is_work_hour(city_dt)
            status_tag = UI_TEXT["wc_open"] if is_open else UI_TEXT["wc_off"]
            city_name = name_pl if IS_PL else name_en

            _set_text(f"wc_top_{c}", f"{code} · {_format_utc_offset_short(off_h)}{dst_tag}")
            _set_text(f"wc_time_{c}", f"{city_dt.hour:02d}:{city_dt.minute:02d}:{city_dt.second:02d}")
            _set_fill(f"wc_time_{c}", COL_DIGITS if is_open else COL_SECONDS)
            _set_text(f"wc_sub_{c}", f"{city_name}{diff_tag} · {status_tag}")

        footer = UI_TEXT["footer"].format(
            h=_format_duration_hms(3600.0 - hour_sec)[3:],
            d=_format_duration_hms(86400.0 - local_sec_of_day),
            w=_format_countdown_words(604800.0 - week_sec),
            m=_format_countdown_words(month_total_sec - month_sec),
            idle=_format_duration_hms(time.monotonic() - session_start_mono),
        )
        _set_text("footer", footer)

    def _init_layout() -> None:
        if state["closed"]:
            return
        root.update_idletasks()
        sw = float(max(canvas.winfo_width(), root.winfo_screenwidth(), 640))
        sh = float(max(canvas.winfo_height(), root.winfo_screenheight(), 480))

        fonts: dict[str, tkfont.Font] = {
            "main": tkfont.Font(root=root, family=clock_family, size=-120, weight="normal"),
            "sec": tkfont.Font(root=root, family=clock_family, size=-44, weight="normal"),
            "eyebrow": tkfont.Font(root=root, family=clock_family, size=-15, weight="normal"),
            "sub_hero": tkfont.Font(root=root, family=clock_family, size=-13, weight="normal"),
            "cal_title": tkfont.Font(root=root, family=clock_family, size=-11, weight="bold"),
            "cal_hdr": tkfont.Font(root=root, family=clock_family, size=-10, weight="normal"),
            "cal_wk": tkfont.Font(root=root, family=clock_family, size=-9, weight="normal"),
            "cal_day": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "cal_today": tkfont.Font(root=root, family=clock_family, size=-11, weight="bold"),
            "cell_lbl": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "cell_val": tkfont.Font(root=root, family=clock_family, size=-21, weight="normal"),
            "cell_sub": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "bar_lbl": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "bar_val": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "tick_lbl": tkfont.Font(root=root, family=clock_family, size=-10, weight="normal"),
            "wc_top": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "wc_time": tkfont.Font(root=root, family=clock_family, size=-21, weight="normal"),
            "wc_sub": tkfont.Font(root=root, family=clock_family, size=-11, weight="normal"),
            "footer": tkfont.Font(root=root, family=clock_family, size=-12, weight="normal"),
            "brand": tkfont.Font(root=root, family=ui_family, size=-14, weight="normal"),
            "lock": tkfont.Font(root=root, family=ui_family, size=-12, weight="normal"),
        }
        state["fonts"] = fonts
        ids: dict[str, int] = {}

        ids["eyebrow"] = canvas.create_text(0, 0, text="", font=fonts["eyebrow"], fill=COL_SUB, anchor="center")
        ids["sub_hero"] = canvas.create_text(0, 0, text="", font=fonts["sub_hero"], fill=COL_LABEL, anchor="center")
        for key in ("h1", "h2", "m1", "m2"):
            ids[key] = canvas.create_text(0, 0, text="", font=fonts["main"], fill=COL_DIGITS, anchor="s")
        ids["colon_top"] = canvas.create_oval(0, 0, 1, 1, fill=COL_COLON, outline="")
        ids["colon_bot"] = canvas.create_oval(0, 0, 1, 1, fill=COL_COLON, outline="")
        ids["s1"] = canvas.create_text(0, 0, text="", font=fonts["sec"], fill=COL_SECONDS, anchor="s")
        ids["s2"] = canvas.create_text(0, 0, text="", font=fonts["sec"], fill=COL_SECONDS, anchor="s")

        for idx, title in enumerate(cell_titles):
            ids[f"cell_lbl_{idx}"] = canvas.create_text(0, 0, text=title, font=fonts["cell_lbl"], fill=COL_LABEL, anchor="center")
            ids[f"cell_val_{idx}"] = canvas.create_text(0, 0, text="", font=fonts["cell_val"], fill=COL_DIGITS, anchor="center")
            ids[f"cell_sub_{idx}"] = canvas.create_text(0, 0, text="", font=fonts["cell_sub"], fill=COL_SUB, anchor="center")

        ids["day_lbl"] = canvas.create_text(0, 0, text="", font=fonts["bar_lbl"], fill=COL_LABEL, anchor="w")
        ids["day_val"] = canvas.create_text(0, 0, text="", font=fonts["bar_val"], fill=COL_SUB, anchor="e")
        ids["day_bg"] = canvas.create_line(0, 0, 1, 0, fill=COL_TRACK, width=3, capstyle=tk.ROUND)
        ids["day_fg"] = canvas.create_line(0, 0, 1, 0, fill=COL_ACCENT, width=3, capstyle=tk.ROUND)
        for hr_label in (0, 6, 12, 18, 24):
            ids[f"day_tick_{hr_label}"] = canvas.create_text(
                0, 0, text=f"{hr_label:02d}", font=fonts["tick_lbl"], fill=COL_LABEL, anchor="center"
            )

        for idx, btitle in enumerate(bar_titles):
            ids[f"bar_lbl_{idx}"] = canvas.create_text(0, 0, text=btitle, font=fonts["bar_lbl"], fill=COL_LABEL, anchor="w")
            ids[f"bar_val_{idx}"] = canvas.create_text(0, 0, text="", font=fonts["bar_val"], fill=COL_SUB, anchor="e")
            ids[f"bar_bg_{idx}"] = canvas.create_line(0, 0, 1, 0, fill=COL_TRACK, width=2, capstyle=tk.ROUND)
            bar_col = COL_ACCENT if idx < 3 else COL_BAR_ALT
            ids[f"bar_fg_{idx}"] = canvas.create_line(0, 0, 1, 0, fill=bar_col, width=2, capstyle=tk.ROUND)

        for c in range(6):
            ids[f"wc_top_{c}"] = canvas.create_text(0, 0, text="", font=fonts["wc_top"], fill=COL_LABEL, anchor="center")
            ids[f"wc_time_{c}"] = canvas.create_text(0, 0, text="", font=fonts["wc_time"], fill=COL_DIGITS, anchor="center")
            ids[f"wc_sub_{c}"] = canvas.create_text(0, 0, text="", font=fonts["wc_sub"], fill=COL_SUB, anchor="center")

        ids["footer"] = canvas.create_text(0, 0, text="", font=fonts["footer"], fill=COL_LABEL, anchor="center")

        if SHOW_BRAND:
            if SHOW_BRAND_LINE:
                ids["brand_line"] = canvas.create_line(0, 0, 1, 0, fill=COL_BRAND_LINE, width=1, capstyle=tk.ROUND)
            ids["brand"] = canvas.create_text(0, 0, text=BRAND_TEXT, font=fonts["brand"], fill=COL_BRAND, anchor="center")

        if SHOW_LOCK_NOTICE:
            ids["lock_shackle"] = canvas.create_arc(
                0, 0, 1, 1, start=0, extent=180, style=tk.ARC, outline=COL_LOCK_NOTICE, width=1
            )
            ids["lock_body"] = canvas.create_rectangle(0, 0, 1, 1, fill="", outline=COL_LOCK_NOTICE, width=1)
            ids["lock_keyhole"] = canvas.create_oval(0, 0, 1, 1, fill=COL_LOCK_NOTICE, outline="")
            ids["lock_text"] = canvas.create_text(
                0, 0, text=UI_TEXT["lock_notice"], font=fonts["lock"], fill=COL_LOCK_NOTICE, anchor="w"
            )

        state["ids"] = ids
        _configure_metrics(sw, sh)
        _draw_all(force_layout=True)

        state["ready"] = True
        smooth_tick = SWEEP_BARS or (BLINK_COLON and SMOOTH_COLON)
        state["job"] = root.after(FRAME_MS if smooth_tick else 100, tick)

    def _on_configure(event: tk.Event) -> None:
        if event.widget is not canvas or not state["ready"] or state["closed"]:
            return
        w = float(event.width)
        h = float(event.height)
        if w < 64.0 or h < 64.0:
            return
        if abs(w - float(state["sw"])) < 2.0 and abs(h - float(state["sh"])) < 2.0:
            return

        _configure_metrics(w, h)
        _draw_all(force_layout=True)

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
        _draw_all()

        elapsed_ms = int((time.monotonic() - now_mono) * 1000)
        smooth_tick = SWEEP_BARS or (BLINK_COLON and SMOOTH_COLON)
        base_ms = FRAME_MS if smooth_tick else 100
        delay = max(8, base_ms - elapsed_ms)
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
    run_protected_time_dashboard()