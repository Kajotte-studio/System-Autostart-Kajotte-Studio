#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Profesjonalny kalendarz astronomiczny i terminarz
Astronomical Calendar & Notes (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import date, datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import uuid
import webbrowser

TIME_TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TIME_TOOLS_DIR.parent
DATA_CAL_DIR = BASE_DIR / "data" / "time_tools"
CALENDAR_FILE = DATA_CAL_DIR / "calendar_data.json"

# Bezpieczny import standardowego modułu calendar (uniknięcie kolizji z plikiem time_tools/calendar.py)
_orig_sys_path = list(sys.path)
try:
    sys.path = [p for p in sys.path if Path(p or ".").resolve() != TIME_TOOLS_DIR]
    import calendar as std_calendar
finally:
    sys.path = _orig_sys_path

SPACE_URL_PL = "https://kajotte-studio.com/nasa0_pl.html"
SPACE_URL_EN = "https://kajotte-studio.com/nasa0_en.html"

SYNODIC_MONTH = 29.530588861

MONTHS_PL = (
    "",
    "Styczeń",
    "Luty",
    "Marzec",
    "Kwiecień",
    "Maj",
    "Czerwiec",
    "Lipiec",
    "Sierpień",
    "Wrzesień",
    "Październik",
    "Listopad",
    "Grudzień",
)

MONTHS_EN = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

WEEKDAYS_SHORT_PL = ("Pon", "Wto", "Śro", "Czw", "Pią", "Sob", "Nie")
WEEKDAYS_SHORT_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

WEEKDAYS_FULL_PL = (
    "Poniedziałek",
    "Wtorek",
    "Środa",
    "Czwartek",
    "Piątek",
    "Sobota",
    "Niedziela",
)
WEEKDAYS_FULL_EN = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

# Stałe coroczne zjawiska astronomiczne (miesiąc, dzień, nazwa PL, nazwa EN)
FIXED_ASTRO_EVENTS: tuple[tuple[int, int, str, str], ...] = (
    (1, 3, "Peryhelium Ziemi (~147,1 mln km od Słońca)", "Earth Perihelion (~147.1M km from Sun)"),
    (1, 4, "Maksimum roju Kwadrantydów (ZHR ~110)", "Quadrantids Meteor Shower Peak (ZHR ~110)"),
    (4, 22, "Maksimum roju Lirydów (ZHR ~18)", "Lyrids Meteor Shower Peak (ZHR ~18)"),
    (5, 6, "Maksimum roju Eta Akwarydów (ZHR ~50)", "Eta Aquariids Meteor Shower Peak (ZHR ~50)"),
    (7, 4, "Aphelium Ziemi (~152,1 mln km od Słońca)", "Earth Aphelion (~152.1M km from Sun)"),
    (8, 12, "Maksimum roju Perseidów (ZHR ~100)", "Perseids Meteor Shower Peak (ZHR ~100)"),
    (10, 21, "Maksimum roju Orionidów (ZHR ~20)", "Orionids Meteor Shower Peak (ZHR ~20)"),
    (11, 17, "Maksimum roju Leonidów (ZHR ~15)", "Leonids Meteor Shower Peak (ZHR ~15)"),
    (12, 14, "Maksimum roju Geminidów (ZHR ~150)", "Geminids Meteor Shower Peak (ZHR ~150)"),
)


def _detect_initial_lang() -> str:
    """Ustala język startowy z argumentu --lang lub zmiennej środowiskowej SAKS_LANG."""
    for idx, arg in enumerate(sys.argv[1:], start=1):
        lowered = arg.strip().lower()
        if lowered in ("--lang=en", "-en", "en"):
            return "en"
        if lowered in ("--lang=pl", "-pl", "pl"):
            return "pl"
        if lowered == "--lang" and idx + 1 < len(sys.argv):
            nxt = sys.argv[idx + 1].strip().lower()
            if nxt.startswith("en"):
                return "en"
            if nxt.startswith("pl"):
                return "pl"

    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


# ==============================================================================
# PUBLICZNE API PAMIĘCI WSPÓŁDZIELONEJ DLA INNYCH MODUŁÓW SAKS BETA
# Przykład użycia w innym module:
#   from time_tools.calendar import get_events_for_date, get_upcoming_events, add_calendar_event
# ==============================================================================
def get_calendar_file_path() -> Path:
    """Zwraca ścieżkę do pliku danych kalendarza (JSON)."""
    return CALENDAR_FILE


def _default_calendar_payload() -> dict:
    """Tworzy domyślną strukturę pliku JSON kalendarza."""
    return {
        "schema_version": 1,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "events": [],
    }


def load_calendar_data() -> dict:
    """Wczytuje wydarzenia i notatki kalendarza z dysku."""
    default_data = _default_calendar_payload()
    if not CALENDAR_FILE.is_file():
        return default_data

    try:
        with CALENDAR_FILE.open("r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            return default_data

        default_data["updated_at"] = str(loaded.get("updated_at", default_data["updated_at"]))
        raw_events = loaded.get("events", [])
        if isinstance(raw_events, list):
            clean_events = []
            for item in raw_events:
                if not isinstance(item, dict):
                    continue
                date_str = str(item.get("date", "")).strip()
                if len(date_str) != 10:
                    continue
                clean_events.append(
                    {
                        "id": str(item.get("id") or uuid.uuid4().hex[:12]),
                        "date": date_str,
                        "title": str(item.get("title", "")).strip(),
                        "category": str(item.get("category", "note")).strip(),
                        "recurring_yearly": bool(item.get("recurring_yearly", False)),
                        "note": str(item.get("note", "")),
                        "created_at": str(item.get("created_at", "")),
                        "updated_at": str(item.get("updated_at", "")),
                    }
                )
            default_data["events"] = clean_events
        return default_data
    except (OSError, json.JSONDecodeError, ValueError):
        return default_data


def save_calendar_data(data: dict) -> bool:
    """Zapisuje dane kalendarza atomowo do data/time_tools/calendar_data.json."""
    try:
        DATA_CAL_DIR.mkdir(parents=True, exist_ok=True)
        data["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        tmp_file = CALENDAR_FILE.with_suffix(".json.tmp")
        with tmp_file.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        tmp_file.replace(CALENDAR_FILE)
        return True
    except OSError:
        return False


def _event_matches_date(event: dict, target_date: date) -> bool:
    """Sprawdza, czy wydarzenie przypada w podanym dniu (uwzględniając cykliczność roczną)."""
    ev_date_str = event.get("date", "")
    if ev_date_str == target_date.isoformat():
        return True
    if event.get("recurring_yearly"):
        try:
            ev_dt = date.fromisoformat(ev_date_str)
            if ev_dt.month == target_date.month and ev_dt.day == target_date.day:
                return True
            # Obsługa 29 lutego w latach nieprzestępnych
            if (
                ev_dt.month == 2
                and ev_dt.day == 29
                and not std_calendar.isleap(target_date.year)
                and target_date.month == 2
                and target_date.day == 28
            ):
                return True
        except ValueError:
            return False
    return False


def get_events_for_date(target_date: date) -> list[dict]:
    """Zwraca listę wydarzeń i notatek dla konkretnego dnia."""
    data = load_calendar_data()
    return [ev for ev in data.get("events", []) if _event_matches_date(ev, target_date)]


def get_upcoming_events(days_ahead: int = 7, from_date: date | None = None) -> list[dict]:
    """Zwraca nadchodzące wydarzenia w zadanym oknie dni (przydatne przy logowaniu SAKS)."""
    start_dt = from_date or date.today()
    data = load_calendar_data()
    upcoming: list[dict] = []
    for offset in range(max(0, days_ahead) + 1):
        check_dt = start_dt + timedelta(days=offset)
        for ev in data.get("events", []):
            if _event_matches_date(ev, check_dt):
                entry = dict(ev)
                entry["occurrence_date"] = check_dt.isoformat()
                entry["days_left"] = offset
                upcoming.append(entry)
    return upcoming


def add_calendar_event(
    target_date: date,
    title: str,
    note: str = "",
    category: str = "note",
    recurring_yearly: bool = False,
) -> dict:
    """Dodaje nowe wydarzenie lub notatkę do kalendarza JSON."""
    data = load_calendar_data()
    now_iso = datetime.now().astimezone().isoformat(timespec="seconds")
    data["events"].append(
        {
            "id": uuid.uuid4().hex[:12],
            "date": target_date.isoformat(),
            "title": title.strip(),
            "category": category,
            "recurring_yearly": bool(recurring_yearly),
            "note": note.rstrip(),
            "created_at": now_iso,
            "updated_at": now_iso,
        }
    )
    save_calendar_data(data)
    return data


# ==============================================================================
# OBLICZENIA ASTRONOMICZNE (FAZY KSIĘŻYCA, PRZESILENIA, RÓWNONOCE, JDN)
# Algorytmy oparte na Jean Meeus, "Astronomical Algorithms"
# ==============================================================================
def julian_day_number(target_date: date) -> int:
    """Oblicza numer dnia juliańskiego (JDN) w południe UT dla podanej daty gregoriańskiej."""
    a = (14 - target_date.month) // 12
    y = target_date.year + 4800 - a
    m = target_date.month + 12 * a - 3
    return (
        target_date.day
        + (153 * m + 2) // 5
        + 365 * y
        + y // 4
        - y // 100
        + y // 400
        - 32045
    )


def _jde_to_local_datetime(jde: float) -> datetime:
    """Konwertuje efemerydalny dzień juliański (JDE) na lokalny obiekt datetime."""
    unix_seconds = (jde - 2440587.5) * 86400.0
    return datetime.fromtimestamp(unix_seconds, tz=timezone.utc).astimezone()


def get_moon_info(target_date: date) -> dict:
    """Oblicza fazę Księżyca, wiek w dniach oraz oświetlenie tarczy dla danego dnia."""
    local_noon = datetime(target_date.year, target_date.month, target_date.day, 12, 0).astimezone()
    utc_noon = local_noon.astimezone(timezone.utc)
    jd = (utc_noon.timestamp() / 86400.0) + 2440587.5

    days_since_new = jd - 2451550.09766
    cycles = days_since_new / SYNODIC_MONTH
    phase = cycles - math.floor(cycles)  # [0.0, 1.0)
    age_days = phase * SYNODIC_MONTH
    illumination = 0.5 * (1.0 - math.cos(2.0 * math.pi * phase)) * 100.0

    # Podział cyklu na 8 faz
    index = int((phase * 8.0) + 0.5) % 8
    phases_meta = (
        ("🌑", "Nów", "New Moon"),
        ("🌒", "Przybywający sierp", "Waxing Crescent"),
        ("🌓", "Pierwsza kwadra", "First Quarter"),
        ("🌔", "Przybywający garb", "Waxing Gibbous"),
        ("🌕", "Pełnia", "Full Moon"),
        ("🌖", "Ubywający garb", "Waning Gibbous"),
        ("🌗", "Ostatnia kwadra", "Last Quarter"),
        ("🌘", "Ubywający sierp", "Waning Crescent"),
    )
    icon, name_pl, name_en = phases_meta[index]
    return {
        "phase": phase,
        "index": index,
        "icon": icon,
        "name_pl": name_pl,
        "name_en": name_en,
        "age_days": round(age_days, 1),
        "illumination": round(illumination, 1),
    }


def _true_moon_phase_jde(k: float, phase_idx: int) -> float:
    """Oblicza dokładny moment fazy Księżyca (Meeus, rozdz. 49)."""
    t = k / 1236.85
    t2 = t * t
    t3 = t2 * t
    t4 = t3 * t

    jde = (
        2451550.09766
        + 29.530588861 * k
        + 0.00015437 * t2
        - 0.000000150 * t3
        + 0.00000000073 * t4
    )

    m_sun = math.radians(
        (2.5534 + 29.10535670 * k - 0.0000014 * t2 - 0.00000011 * t3) % 360.0
    )
    m_moon = math.radians(
        (201.5643 + 385.81693528 * k + 0.0107582 * t2 + 0.00001238 * t3 - 0.000000058 * t4) % 360.0
    )
    f_lat = math.radians(
        (160.7108 + 390.67050284 * k - 0.0016118 * t2 - 0.00000227 * t3 + 0.000000011 * t4) % 360.0
    )
    omega = math.radians(
        (124.7746 - 1.56375588 * k + 0.0020672 * t2 + 0.00000215 * t3) % 360.0
    )

    e = 1.0 - 0.002516 * t - 0.0000074 * t2
    e2 = e * e

    if phase_idx == 0:  # Nów
        corr = (
            -0.40720 * math.sin(m_moon)
            + 0.17241 * e * math.sin(m_sun)
            + 0.01608 * math.sin(2 * m_moon)
            + 0.01039 * math.sin(2 * f_lat)
            + 0.00739 * e * math.sin(m_moon - m_sun)
            - 0.00514 * e * math.sin(m_moon + m_sun)
            + 0.00208 * e2 * math.sin(2 * m_sun)
            - 0.00111 * math.sin(m_moon - 2 * f_lat)
            - 0.00057 * math.sin(m_moon + 2 * f_lat)
            + 0.00056 * e * math.sin(2 * m_moon + m_sun)
            - 0.00042 * math.sin(3 * m_moon)
            + 0.00042 * e * math.sin(m_sun + 2 * f_lat)
            + 0.00038 * e * math.sin(m_sun - 2 * f_lat)
            - 0.00024 * e * math.sin(2 * m_moon - m_sun)
            - 0.00017 * math.sin(omega)
        )
    elif phase_idx == 2:  # Pełnia
        corr = (
            -0.40614 * math.sin(m_moon)
            + 0.17302 * e * math.sin(m_sun)
            + 0.01614 * math.sin(2 * m_moon)
            + 0.01043 * math.sin(2 * f_lat)
            + 0.00734 * e * math.sin(m_moon - m_sun)
            - 0.00515 * e * math.sin(m_moon + m_sun)
            + 0.00209 * e2 * math.sin(2 * m_sun)
            - 0.00111 * math.sin(m_moon - 2 * f_lat)
            - 0.00057 * math.sin(m_moon + 2 * f_lat)
            + 0.00056 * e * math.sin(2 * m_moon + m_sun)
            - 0.00042 * math.sin(3 * m_moon)
            + 0.00042 * e * math.sin(m_sun + 2 * f_lat)
            + 0.00038 * e * math.sin(m_sun - 2 * f_lat)
            - 0.00024 * e * math.sin(2 * m_moon - m_sun)
            - 0.00017 * math.sin(omega)
        )
    else:  # Pierwsza (1) lub Ostatnia (3) kwadra
        corr = (
            -0.62801 * math.sin(m_moon)
            + 0.17172 * e * math.sin(m_sun)
            - 0.01183 * e * math.sin(m_moon + m_sun)
            + 0.00862 * math.sin(2 * m_moon)
            + 0.00804 * math.sin(2 * f_lat)
            + 0.00454 * e * math.sin(m_moon - m_sun)
            + 0.00204 * e2 * math.sin(2 * m_sun)
            - 0.00180 * math.sin(m_moon - 2 * f_lat)
            - 0.00070 * math.sin(m_moon + 2 * f_lat)
            - 0.00040 * math.sin(3 * m_moon)
            - 0.00034 * e * math.sin(2 * m_moon - m_sun)
            + 0.00032 * e * math.sin(m_sun + 2 * f_lat)
            + 0.00032 * e * math.sin(m_sun - 2 * f_lat)
            - 0.00028 * e2 * math.sin(m_moon + 2 * m_sun)
            + 0.00027 * e * math.sin(2 * m_moon + m_sun)
            - 0.00017 * math.sin(omega)
        )
        w = (
            0.00306
            - 0.00038 * e * math.cos(m_sun)
            + 0.00026 * math.cos(m_moon)
            - 0.00002 * math.cos(m_moon - m_sun)
            + 0.00002 * math.cos(m_moon + m_sun)
            + 0.00002 * math.cos(2 * f_lat)
        )
        corr += w if phase_idx == 1 else -w

    return jde + corr


def get_month_moon_phases(year: int, month: int) -> list[dict]:
    """Zwraca listę dokładnych głównych faz Księżyca w danym miesiącu."""
    k_approx = int(math.floor(((year + (month - 1) / 12.0) - 2000.0) * 12.3685)) - 2
    phase_defs = (
        (0, 0.0, "🌑", "Nów", "New Moon"),
        (1, 0.25, "🌓", "Pierwsza kwadra", "First Quarter"),
        (2, 0.50, "🌕", "Pełnia", "Full Moon"),
        (3, 0.75, "🌗", "Ostatnia kwadra", "Last Quarter"),
    )
    results: list[dict] = []
    for k_base in range(k_approx, k_approx + 4):
        for idx, offset, icon, name_pl, name_en in phase_defs:
            jde = _true_moon_phase_jde(k_base + offset, idx)
            dt_local = _jde_to_local_datetime(jde)
            if dt_local.year == year and dt_local.month == month:
                results.append(
                    {
                        "date": dt_local.date(),
                        "datetime": dt_local,
                        "icon": icon,
                        "name_pl": name_pl,
                        "name_en": name_en,
                    }
                )
    results.sort(key=lambda x: x["datetime"])
    return results


_SEASON_PERIODIC_TERMS: tuple[tuple[int, float, float], ...] = (
    (485, 324.96, 1934.136),
    (203, 337.23, 32964.467),
    (199, 342.08, 20.186),
    (182, 27.85, 445267.112),
    (156, 73.14, 45036.886),
    (136, 171.52, 22518.443),
    (77, 222.54, 65928.934),
    (74, 296.72, 3034.906),
    (70, 243.58, 9037.513),
    (58, 119.81, 33718.147),
    (52, 297.17, 150.678),
    (50, 21.02, 2281.226),
    (45, 247.54, 29929.562),
    (44, 325.15, 31555.956),
    (29, 60.93, 4443.417),
    (18, 155.12, 67555.328),
    (17, 288.79, 4562.452),
    (16, 198.04, 62894.029),
    (14, 199.76, 31436.921),
    (12, 95.39, 14577.848),
    (12, 287.11, 31931.756),
    (12, 320.81, 34777.259),
    (9, 227.73, 1222.114),
    (8, 15.45, 16859.074),
)


def get_year_seasons(year: int) -> list[dict]:
    """Oblicza dokładne momenty równonocy i przesileń dla danego roku (Meeus, rozdz. 27)."""
    y = (year - 2000.0) / 1000.0
    y2 = y * y
    y3 = y2 * y
    y4 = y3 * y
    t = y * 1000.0

    w = math.radians(35999.373 * t - 2.47)
    delta_lambda = 1.0 + 0.0334 * math.cos(w) + 0.0007 * math.cos(2.0 * w)
    s_sum = sum(
        a * math.cos(math.radians(b + c * t))
        for a, b, c in _SEASON_PERIODIC_TERMS
    )
    corr = (0.00001 * s_sum) / delta_lambda

    base_seasons = (
        (
            "spring",
            "🌸",
            "Równonoc wiosenna (początek astronomicznej wiosny)",
            "March Equinox (Astronomical Spring)",
            2451623.80984 + 365242.37404 * y + 0.05169 * y2 - 0.00411 * y3 - 0.00057 * y4,
        ),
        (
            "summer",
            "☀️",
            "Przesilenie letnie (najdłuższy dzień w roku)",
            "June Solstice (Longest Day of the Year)",
            2451716.56767 + 365241.62603 * y + 0.00325 * y2 + 0.00888 * y3 - 0.00030 * y4,
        ),
        (
            "autumn",
            "🍂",
            "Równonoc jesienna (początek astronomicznej jesieni)",
            "September Equinox (Astronomical Autumn)",
            2451810.21715 + 365242.01767 * y - 0.11575 * y2 + 0.00337 * y3 + 0.00078 * y4,
        ),
        (
            "winter",
            "❄️",
            "Przesilenie zimowe (najkrótszy dzień w roku)",
            "December Solstice (Shortest Day of the Year)",
            2451900.05952 + 365242.74049 * y - 0.06223 * y2 - 0.00823 * y3 + 0.00032 * y4,
        ),
    )

    seasons: list[dict] = []
    for key, icon, name_pl, name_en, jde0 in base_seasons:
        dt_local = _jde_to_local_datetime(jde0 + corr)
        seasons.append(
            {
                "key": key,
                "icon": icon,
                "date": dt_local.date(),
                "datetime": dt_local,
                "name_pl": name_pl,
                "name_en": name_en,
            }
        )
    return seasons


def get_day_astro_events(target_date: date) -> list[dict]:
    """Zwraca listę zjawisk astronomicznych przypadających w wybranym dniu."""
    events: list[dict] = []

    for season in get_year_seasons(target_date.year):
        if season["date"] == target_date:
            time_str = season["datetime"].strftime("%H:%M")
            events.append(
                {
                    "icon": season["icon"],
                    "pl": f"{season['name_pl']} ({time_str})",
                    "en": f"{season['name_en']} ({time_str})",
                }
            )

    for m_phase in get_month_moon_phases(target_date.year, target_date.month):
        if m_phase["date"] == target_date:
            time_str = m_phase["datetime"].strftime("%H:%M")
            events.append(
                {
                    "icon": m_phase["icon"],
                    "pl": f"{m_phase['name_pl']} Księżyca ({time_str})",
                    "en": f"{m_phase['name_en']} ({time_str})",
                }
            )

    for m, d, label_pl, label_en in FIXED_ASTRO_EVENTS:
        if target_date.month == m and target_date.day == d:
            events.append({"icon": "☄️", "pl": label_pl, "en": label_en})

    return events


# ==============================================================================
# INTERFEJS GRAFICZNY KALENDARZA (TKINTER)
# ==============================================================================
TEXTS: dict[str, dict[str, str]] = {
    "pl": {
        "win_title": "SAKS Beta — Kalendarz astronomiczny i terminarz",
        "banner_title": "KALENDARZ ASTRONOMICZNY SAKS BETA",
        "banner_sub": "Fazy Księżyca, przesilenia, równonoce oraz trwałe notatki w JSON",
        "badge_json": "TERMINARZ • JSON",
        "today_btn": "Dzisiaj",
        "menu_file": "Plik",
        "menu_new_note": "Nowa notatka na wybrany dzień",
        "menu_save_note": "Zapisz bieżącą notatkę",
        "menu_export_txt": "Eksportuj wszystkie wpisy do .txt...",
        "menu_open_dir": "Otwórz katalog danych JSON",
        "menu_exit": "Zamknij",
        "menu_nav": "Nawigacja",
        "menu_today": "Dzisiaj",
        "menu_prev_month": "Poprzedni miesiąc",
        "menu_next_month": "Następny miesiąc",
        "menu_prev_year": "Poprzedni rok",
        "menu_next_year": "Następny rok",
        "menu_goto_date": "Przejdź do daty (RRRR-MM-DD)...",
        "menu_astro": "Astronomia",
        "menu_spring": "Równonoc wiosenna (wiosna)",
        "menu_summer": "Przesilenie letnie (lato)",
        "menu_autumn": "Równonoc jesienna (jesień)",
        "menu_winter": "Przesilenie zimowe (zima)",
        "menu_almanac": "Rocznik astronomiczny roku...",
        "menu_space_web": "Portal kosmiczny Kajotte Studio",
        "menu_tools": "Narzędzia",
        "menu_day_calc": "Kalkulator różnicy dni...",
        "menu_all_notes": "Lista wszystkich notatek i ważnych dat...",
        "menu_help": "Pomoc",
        "menu_legend": "Legenda i skróty klawiszowe",
        "menu_about": "O module",
        "week_col": "Tydz.",
        "month_astro_heading": "Zjawiska astronomiczne i fazy Księżyca w tym miesiącu:",
        "day_info_heading": "Szczegóły wybranego dnia:",
        "notes_heading": "Notatki i wydarzenia zapisane w JSON:",
        "title_lbl": "Tytuł wpisu:",
        "cat_lbl": "Kategoria:",
        "repeat_chk": "Powtarzaj co rok (urodziny / rocznica)",
        "note_lbl": "Treść notatki:",
        "btn_new": "Nowy wpis",
        "btn_save": "Zapisz",
        "btn_delete": "Usuń",
        "cat_note": "Notatka",
        "cat_reminder": "Przypomnienie",
        "cat_birthday": "Urodziny / Rocznica",
        "cat_important": "Ważne wydarzenie",
        "no_events_day": "Brak zapisanych notatek dla wybranego dnia.",
        "no_astro_day": "Brak głównego zjawiska (standardowy dzień astronomiczny).",
        "status_ready": "Gotowy • Baza JSON:",
        "status_saved": "Zapisano wpis dla daty",
        "status_deleted": "Usunięto wybrany wpis.",
        "status_exported": "Wyeksportowano wpisy do pliku:",
        "err_empty_title": "Podaj tytuł lub treść notatki przed zapisem.",
        "err_bad_date": "Nieprawidłowy format daty. Użyj RRRR-MM-DD (np. 2026-12-21).",
        "goto_prompt": "Podaj datę w formacie RRRR-MM-DD:",
        "calc_title": "Kalkulator dni SAKS Beta",
        "calc_d1": "Data początkowa (RRRR-MM-DD):",
        "calc_d2": "Data końcowa (RRRR-MM-DD):",
        "calc_compute": "Oblicz różnicę",
        "calc_offset_lbl": "Dodaj / odejmij dni od daty początkowej (+/-):",
        "calc_offset_btn": "Wyznacz datę",
        "almanac_title": "Rocznik astronomiczny",
        "all_notes_title": "Wszystkie zapisane wydarzenia i notatki",
        "close_btn": "Zamknij",
    },
    "en": {
        "win_title": "SAKS Beta — Astronomical Calendar & Planner",
        "banner_title": "SAKS BETA ASTRONOMICAL CALENDAR",
        "banner_sub": "Moon phases, solstices, equinoxes & persistent JSON notes",
        "badge_json": "PLANNER • JSON",
        "today_btn": "Today",
        "menu_file": "File",
        "menu_new_note": "New note for selected day",
        "menu_save_note": "Save current note",
        "menu_export_txt": "Export all entries to .txt...",
        "menu_open_dir": "Open JSON data directory",
        "menu_exit": "Close",
        "menu_nav": "Navigation",
        "menu_today": "Today",
        "menu_prev_month": "Previous month",
        "menu_next_month": "Next month",
        "menu_prev_year": "Previous year",
        "menu_next_year": "Next year",
        "menu_goto_date": "Go to date (YYYY-MM-DD)...",
        "menu_astro": "Astronomy",
        "menu_spring": "March Equinox (Spring)",
        "menu_summer": "June Solstice (Summer)",
        "menu_autumn": "September Equinox (Autumn)",
        "menu_winter": "December Solstice (Winter)",
        "menu_almanac": "Yearly Astronomical Almanac...",
        "menu_space_web": "Kajotte Studio Space Portal",
        "menu_tools": "Tools",
        "menu_day_calc": "Date Difference Calculator...",
        "menu_all_notes": "All Saved Notes & Important Dates...",
        "menu_help": "Help",
        "menu_legend": "Legend & Keyboard Shortcuts",
        "menu_about": "About module",
        "week_col": "Wk",
        "month_astro_heading": "Astronomical events & Moon phases this month:",
        "day_info_heading": "Selected day details:",
        "notes_heading": "Saved notes & events (JSON):",
        "title_lbl": "Entry title:",
        "cat_lbl": "Category:",
        "repeat_chk": "Repeat annually (birthday / anniversary)",
        "note_lbl": "Note content:",
        "btn_new": "New entry",
        "btn_save": "Save",
        "btn_delete": "Delete",
        "cat_note": "Note",
        "cat_reminder": "Reminder",
        "cat_birthday": "Birthday / Anniversary",
        "cat_important": "Important Event",
        "no_events_day": "No saved notes for the selected day.",
        "no_astro_day": "No primary astronomical event on this date.",
        "status_ready": "Ready • JSON file:",
        "status_saved": "Saved entry for",
        "status_deleted": "Deleted selected entry.",
        "status_exported": "Exported entries to:",
        "err_empty_title": "Please enter a title or note text before saving.",
        "err_bad_date": "Invalid date format. Use YYYY-MM-DD (e.g. 2026-12-21).",
        "goto_prompt": "Enter date in YYYY-MM-DD format:",
        "calc_title": "SAKS Beta Date Calculator",
        "calc_d1": "Start date (YYYY-MM-DD):",
        "calc_d2": "End date (YYYY-MM-DD):",
        "calc_compute": "Calculate difference",
        "calc_offset_lbl": "Add / subtract days from start date (+/-):",
        "calc_offset_btn": "Find date",
        "almanac_title": "Yearly Astronomical Almanac",
        "all_notes_title": "All Saved Events & Notes",
        "close_btn": "Close",
    },
}

CATEGORY_CODES = ("note", "reminder", "birthday", "important")


class AstronomicalCalendarApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.lang = _detect_initial_lang()
        self.cal_data = load_calendar_data()

        today = date.today()
        self.view_year = today.year
        self.view_month = today.month
        self.selected_date = today

        self.selected_event_id: str | None = None
        self.day_events_cache: list[dict] = []

        self.month_title_var = tk.StringVar()
        self.day_header_var = tk.StringVar()
        self.day_metrics_var = tk.StringVar()
        self.day_moon_var = tk.StringVar()
        self.day_astro_var = tk.StringVar()
        self.entry_title_var = tk.StringVar()
        self.entry_cat_var = tk.StringVar()
        self.repeat_yearly_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar()

        self._configure_window()
        self._build_menubar()
        self._build_ui()
        self._refresh_all()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _configure_window(self) -> None:
        width, height = 1040, 690
        self.root.update_idletasks()
        sx = self.root.winfo_screenwidth()
        sy = self.root.winfo_screenheight()
        px = max(0, (sx // 2) - (width // 2))
        py = max(0, (sy // 2) - (height // 2))
        self.root.geometry(f"{width}x{height}+{px}+{py}")
        self.root.resizable(False, False)
        self.root.configure(bg="#f5f1e8")

    # ==========================================================================
    # ROZWIJANE MENU GÓRNE (TK.MENU)
    # ==========================================================================
    def _build_menubar(self) -> None:
        self.menubar = tk.Menu(self.root, tearoff=0)
        self.root.configure(menu=self.menubar)

        # 1. Plik (indeks 0)
        self.menu_file = tk.Menu(self.menubar, tearoff=0)
        self.menu_file.add_command(
            label="", accelerator="Ctrl+N", command=self._prepare_new_entry
        )
        self.menu_file.add_command(
            label="", accelerator="Ctrl+S", command=self._save_current_entry
        )
        self.menu_file.add_separator()
        self.menu_file.add_command(label="", command=self._export_notes_txt)
        self.menu_file.add_command(label="", command=self._open_data_directory)
        self.menu_file.add_separator()
        self.menu_file.add_command(
            label="", accelerator="Esc", command=self.root.destroy
        )
        self.menubar.add_cascade(label="", menu=self.menu_file)

        # 2. Nawigacja (indeks 1)
        self.menu_nav = tk.Menu(self.menubar, tearoff=0)
        self.menu_nav.add_command(
            label="", accelerator="Ctrl+T", command=self._go_today
        )
        self.menu_nav.add_separator()
        self.menu_nav.add_command(
            label="", accelerator="PageUp", command=lambda: self._change_month(-1)
        )
        self.menu_nav.add_command(
            label="", accelerator="PageDown", command=lambda: self._change_month(1)
        )
        self.menu_nav.add_command(label="", command=lambda: self._change_year(-1))
        self.menu_nav.add_command(label="", command=lambda: self._change_year(1))
        self.menu_nav.add_separator()
        self.menu_nav.add_command(
            label="", accelerator="Ctrl+G", command=self._prompt_goto_date
        )
        self.menubar.add_cascade(label="", menu=self.menu_nav)

        # 3. Astronomia (indeks 2)
        self.menu_astro = tk.Menu(self.menubar, tearoff=0)
        self.menu_astro.add_command(
            label="", command=lambda: self._jump_to_season("spring")
        )
        self.menu_astro.add_command(
            label="", command=lambda: self._jump_to_season("summer")
        )
        self.menu_astro.add_command(
            label="", command=lambda: self._jump_to_season("autumn")
        )
        self.menu_astro.add_command(
            label="", command=lambda: self._jump_to_season("winter")
        )
        self.menu_astro.add_separator()
        self.menu_astro.add_command(label="", command=self._open_yearly_almanac)
        self.menu_astro.add_command(label="", command=self._open_space_portal)
        self.menubar.add_cascade(label="", menu=self.menu_astro)

        # 4. Narzędzia (indeks 3)
        self.menu_tools = tk.Menu(self.menubar, tearoff=0)
        self.menu_tools.add_command(label="", command=self._open_date_calculator)
        self.menu_tools.add_command(label="", command=self._open_all_notes_window)
        self.menubar.add_cascade(label="", menu=self.menu_tools)

        # 5. Pomoc (indeks 4)
        self.menu_help = tk.Menu(self.menubar, tearoff=0)
        self.menu_help.add_command(label="", command=self._show_legend_help)
        self.menu_help.add_separator()
        self.menu_help.add_command(label="", command=self._show_about)
        self.menubar.add_cascade(label="", menu=self.menu_help)

    def _update_menubar_labels(self) -> None:
        self.menubar.entryconfigure(0, label=self._t("menu_file"))
        self.menubar.entryconfigure(1, label=self._t("menu_nav"))
        self.menubar.entryconfigure(2, label=self._t("menu_astro"))
        self.menubar.entryconfigure(3, label=self._t("menu_tools"))
        self.menubar.entryconfigure(4, label=self._t("menu_help"))

        self.menu_file.entryconfigure(0, label=self._t("menu_new_note"))
        self.menu_file.entryconfigure(1, label=self._t("menu_save_note"))
        self.menu_file.entryconfigure(3, label=self._t("menu_export_txt"))
        self.menu_file.entryconfigure(4, label=self._t("menu_open_dir"))
        self.menu_file.entryconfigure(6, label=self._t("menu_exit"))

        self.menu_nav.entryconfigure(0, label=self._t("menu_today"))
        self.menu_nav.entryconfigure(2, label=self._t("menu_prev_month"))
        self.menu_nav.entryconfigure(3, label=self._t("menu_next_month"))
        self.menu_nav.entryconfigure(4, label=self._t("menu_prev_year"))
        self.menu_nav.entryconfigure(5, label=self._t("menu_next_year"))
        self.menu_nav.entryconfigure(7, label=self._t("menu_goto_date"))

        self.menu_astro.entryconfigure(0, label=self._t("menu_spring"))
        self.menu_astro.entryconfigure(1, label=self._t("menu_summer"))
        self.menu_astro.entryconfigure(2, label=self._t("menu_autumn"))
        self.menu_astro.entryconfigure(3, label=self._t("menu_winter"))
        self.menu_astro.entryconfigure(5, label=self._t("menu_almanac"))
        self.menu_astro.entryconfigure(6, label=self._t("menu_space_web"))

        self.menu_tools.entryconfigure(0, label=self._t("menu_day_calc"))
        self.menu_tools.entryconfigure(1, label=self._t("menu_all_notes"))

        self.menu_help.entryconfigure(0, label=self._t("menu_legend"))
        self.menu_help.entryconfigure(2, label=self._t("menu_about"))

    # ==========================================================================
    # GŁÓWNY UKŁAD OKNA
    # ==========================================================================
    def _build_ui(self) -> None:
        # --- Górny baner ---
        banner = tk.Frame(self.root, bg="#141e30", height=62, padx=18)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)

        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        title_box = tk.Frame(banner, bg="#141e30")
        title_box.pack(side="left", fill="y", pady=8)

        self.lbl_banner_title = tk.Label(
            title_box,
            text="",
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
            anchor="w",
        )
        self.lbl_banner_title.pack(anchor="w")

        self.lbl_banner_sub = tk.Label(
            title_box,
            text="",
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
            anchor="w",
        )
        self.lbl_banner_sub.pack(anchor="w")

        controls_box = tk.Frame(banner, bg="#141e30")
        controls_box.pack(side="right", pady=14)

        self.lbl_badge_json = tk.Label(
            controls_box,
            text="",
            bg="#1e2f4d",
            fg="#86efac",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=4,
        )
        self.lbl_badge_json.pack(side="left", padx=(0, 8))

        self.btn_today_top = tk.Button(
            controls_box,
            text="",
            bg="#38bdf8",
            fg="#0f172a",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            cursor="hand2",
            command=self._go_today,
        )
        self.btn_today_top.pack(side="left", padx=(0, 6))

        self.btn_lang = tk.Button(
            controls_box,
            text="PL / EN",
            width=7,
            bg="#e09f3e",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left")

        # --- Dolny pasek statusu ---
        bottom_bar = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=7)
        bottom_bar.pack(side="bottom", fill="x")

        self.lbl_status = tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="darkgreen",
            font=("Consolas", 8),
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.btn_close = tk.Button(
            bottom_bar,
            text="",
            width=14,
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
            command=self.root.destroy,
        )
        self.btn_close.pack(side="right")

        # --- Główny obszar roboczy (2 kolumny) ---
        main_area = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=10)
        main_area.pack(side="top", fill="both", expand=True)

        left_col = tk.Frame(main_area, bg="#f5f1e8", width=565)
        left_col.pack(side="left", fill="both", expand=False, padx=(0, 12))
        left_col.pack_propagate(False)

        right_col = tk.Frame(main_area, bg="#f5f1e8")
        right_col.pack(side="right", fill="both", expand=True)

        # ======================================================================
        # LEWA KOLUMNA: SIATKA KALENDARZA + PODSUMOWANIE MIESIĄCA
        # ======================================================================
        cal_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        cal_card.pack(fill="both", expand=True, pady=(0, 8))

        # Pasek nawigacji miesiąca i roku
        nav_bar = tk.Frame(cal_card, bg="#fffdf9")
        nav_bar.pack(fill="x", pady=(0, 8))

        for btn_txt, cmd in (
            ("◀◀", lambda: self._change_year(-1)),
            ("◀", lambda: self._change_month(-1)),
        ):
            tk.Button(
                nav_bar,
                text=btn_txt,
                width=4,
                bg="#e7e0d2",
                fg="#141e30",
                font=("Consolas", 9, "bold"),
                cursor="hand2",
                command=cmd,
            ).pack(side="left", padx=(0, 3))

        tk.Label(
            nav_bar,
            textvariable=self.month_title_var,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 12, "bold"),
            anchor="center",
        ).pack(side="left", fill="x", expand=True)

        for btn_txt, cmd in (
            ("▶", lambda: self._change_month(1)),
            ("▶▶", lambda: self._change_year(1)),
        ):
            tk.Button(
                nav_bar,
                text=btn_txt,
                width=4,
                bg="#e7e0d2",
                fg="#141e30",
                font=("Consolas", 9, "bold"),
                cursor="hand2",
                command=cmd,
            ).pack(side="right", padx=(3, 0))

        # Siatka dni tygodnia + 6 wierszy × 7 kolumn
        grid_frame = tk.Frame(cal_card, bg="#fffdf9")
        grid_frame.pack(fill="both", expand=True)

        grid_frame.columnconfigure(0, weight=0, minsize=40)
        for col in range(1, 8):
            grid_frame.columnconfigure(col, weight=1, uniform="cal_col")

        self.lbl_week_header = tk.Label(
            grid_frame,
            text="",
            bg="#f2ede2",
            fg="#64748b",
            font=("Consolas", 8, "bold"),
            pady=4,
        )
        self.lbl_week_header.grid(row=0, column=0, sticky="nsew", padx=1, pady=(0, 3))

        self.weekday_headers: list[tk.Label] = []
        for idx in range(7):
            fg_col = "#991b1b" if idx == 6 else ("#1a4b8c" if idx == 5 else "#141e30")
            lbl = tk.Label(
                grid_frame,
                text="",
                bg="#f2ede2",
                fg=fg_col,
                font=("TkDefaultFont", 8, "bold"),
                pady=4,
            )
            lbl.grid(row=0, column=idx + 1, sticky="nsew", padx=1, pady=(0, 3))
            self.weekday_headers.append(lbl)

        self.week_num_labels: list[tk.Label] = []
        self.day_cells: list[list[dict]] = []

        for r in range(6):
            grid_frame.rowconfigure(r + 1, weight=1, uniform="cal_row")
            wk_lbl = tk.Label(
                grid_frame,
                text="",
                bg="#f8f5ee",
                fg="#64748b",
                font=("Consolas", 8),
            )
            wk_lbl.grid(row=r + 1, column=0, sticky="nsew", padx=1, pady=1)
            self.week_num_labels.append(wk_lbl)

            row_cells: list[dict] = []
            for c in range(7):
                cell_frame = tk.Frame(
                    grid_frame,
                    bg="#ffffff",
                    highlightbackground="#e2dcd0",
                    highlightthickness=1,
                    cursor="hand2",
                )
                cell_frame.grid(row=r + 1, column=c + 1, sticky="nsew", padx=1, pady=1)
                cell_frame.pack_propagate(False)

                top_line = tk.Frame(cell_frame, bg="#ffffff")
                top_line.pack(fill="x", padx=4, pady=(2, 0))

                lbl_num = tk.Label(
                    top_line,
                    text="",
                    bg="#ffffff",
                    fg="#141e30",
                    font=("Consolas", 10, "bold"),
                    anchor="w",
                )
                lbl_num.pack(side="left")

                lbl_moon = tk.Label(
                    top_line,
                    text="",
                    bg="#ffffff",
                    font=("TkDefaultFont", 8),
                    anchor="e",
                )
                lbl_moon.pack(side="right")

                lbl_badges = tk.Label(
                    cell_frame,
                    text="",
                    bg="#ffffff",
                    fg="#1a4b8c",
                    font=("Consolas", 7, "bold"),
                    anchor="w",
                    padx=4,
                )
                lbl_badges.pack(fill="x", side="bottom", pady=(0, 2))

                row_cells.append(
                    {
                        "frame": cell_frame,
                        "top": top_line,
                        "num": lbl_num,
                        "moon": lbl_moon,
                        "badges": lbl_badges,
                        "date": None,
                    }
                )
            self.day_cells.append(row_cells)

        # Karta zjawisk astronomicznych bieżącego miesiąca
        month_astro_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
            height=135,
        )
        month_astro_card.pack(fill="x")
        month_astro_card.pack_propagate(False)

        self.lbl_month_astro_heading = tk.Label(
            month_astro_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.lbl_month_astro_heading.pack(fill="x", pady=(0, 3))

        self.txt_month_astro = tk.Text(
            month_astro_card,
            bg="#f8fafc",
            fg="#1e293b",
            font=("Consolas", 8),
            relief="flat",
            height=5,
            wrap="word",
            state="disabled",
        )
        self.txt_month_astro.pack(fill="both", expand=True)

        # ======================================================================
        # PRAWA KOLUMNA: INSPEKTOR DNIA + EDYTOR NOTATEK JSON
        # ======================================================================
        info_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        info_card.pack(fill="x", pady=(0, 8))

        self.lbl_day_info_heading = tk.Label(
            info_card,
            text="",
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.lbl_day_info_heading.pack(fill="x")

        tk.Label(
            info_card,
            textvariable=self.day_header_var,
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(2, 2))

        tk.Label(
            info_card,
            textvariable=self.day_metrics_var,
            bg="#f2ede2",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            anchor="w",
            padx=6,
            pady=2,
        ).pack(fill="x", pady=(2, 4))

        tk.Label(
            info_card,
            textvariable=self.day_moon_var,
            bg="#fffdf9",
            fg="#0f172a",
            font=("TkDefaultFont", 9),
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            info_card,
            textvariable=self.day_astro_var,
            bg="#fffdf9",
            fg="#7c2d12",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            wraplength=410,
            justify="left",
        ).pack(fill="x", pady=(3, 0))

        # --- Karta notatek i wydarzeń JSON ---
        notes_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        notes_card.pack(fill="both", expand=True)

        self.lbl_notes_heading = tk.Label(
            notes_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.lbl_notes_heading.pack(fill="x", pady=(0, 4))

        list_box_frame = tk.Frame(notes_card, bg="#fffdf9")
        list_box_frame.pack(fill="x", pady=(0, 6))

        ev_scroll = tk.Scrollbar(list_box_frame, orient="vertical")
        self.events_listbox = tk.Listbox(
            list_box_frame,
            height=4,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 8),
            relief="solid",
            bd=1,
            yscrollcommand=ev_scroll.set,
        )
        ev_scroll.configure(command=self.events_listbox.yview)
        self.events_listbox.pack(side="left", fill="x", expand=True)
        ev_scroll.pack(side="right", fill="y")
        self.events_listbox.bind("<<ListboxSelect>>", self._on_event_select)

        # Formularz edycji notatki
        form_row1 = tk.Frame(notes_card, bg="#fffdf9")
        form_row1.pack(fill="x", pady=(2, 4))

        self.lbl_title = tk.Label(
            form_row1,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.lbl_title.pack(fill="x")

        self.entry_title = tk.Entry(
            form_row1,
            textvariable=self.entry_title_var,
            bg="#f8fafc",
            fg="#141e30",
            font=("TkDefaultFont", 9),
            relief="solid",
            bd=1,
        )
        self.entry_title.pack(fill="x", pady=(2, 0))

        form_row2 = tk.Frame(notes_card, bg="#fffdf9")
        form_row2.pack(fill="x", pady=(2, 4))

        self.lbl_cat = tk.Label(
            form_row2,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        )
        self.lbl_cat.pack(side="left", padx=(0, 6))

        self.combo_category = ttk.Combobox(
            form_row2,
            textvariable=self.entry_cat_var,
            state="readonly",
            width=22,
            font=("TkDefaultFont", 8),
        )
        self.combo_category.pack(side="left")

        self.chk_repeat = tk.Checkbutton(
            notes_card,
            text="",
            variable=self.repeat_yearly_var,
            bg="#fffdf9",
            fg="#141e30",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
            anchor="w",
        )
        self.chk_repeat.pack(fill="x", pady=(0, 4))

        self.lbl_note_body = tk.Label(
            notes_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        )
        self.lbl_note_body.pack(fill="x")

        note_text_frame = tk.Frame(notes_card, bg="#fffdf9")
        note_text_frame.pack(fill="both", expand=True, pady=(2, 6))

        note_scroll = tk.Scrollbar(note_text_frame, orient="vertical")
        self.txt_note = tk.Text(
            note_text_frame,
            bg="#f8fafc",
            fg="#141e30",
            font=("TkDefaultFont", 9),
            relief="solid",
            bd=1,
            wrap="word",
            height=5,
            yscrollcommand=note_scroll.set,
        )
        note_scroll.configure(command=self.txt_note.yview)
        self.txt_note.pack(side="left", fill="both", expand=True)
        note_scroll.pack(side="right", fill="y")

        # Przyciski akcji notatki
        btns_bar = tk.Frame(notes_card, bg="#fffdf9")
        btns_bar.pack(fill="x")

        self.btn_new_entry = tk.Button(
            btns_bar,
            text="",
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            cursor="hand2",
            command=self._prepare_new_entry,
        )
        self.btn_new_entry.pack(side="left", padx=(0, 6))

        self.btn_save_entry = tk.Button(
            btns_bar,
            text="",
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=14,
            cursor="hand2",
            command=self._save_current_entry,
        )
        self.btn_save_entry.pack(side="left")

        self.btn_delete_entry = tk.Button(
            btns_bar,
            text="",
            bg="#fee2e2",
            fg="#991b1b",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            cursor="hand2",
            command=self._delete_current_entry,
        )
        self.btn_delete_entry.pack(side="right")

        # Skróty klawiszowe
        self.root.bind("<Control-n>", lambda _e: self._prepare_new_entry())
        self.root.bind("<Control-s>", lambda _e: self._save_current_entry())
        self.root.bind("<Control-t>", lambda _e: self._go_today())
        self.root.bind("<Control-g>", lambda _e: self._prompt_goto_date())
        self.root.bind("<Prior>", lambda _e: self._change_month(-1))
        self.root.bind("<Next>", lambda _e: self._change_month(1))
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

    # ==========================================================================
    # ODŚWIEŻANIE WIDOKU I TŁUMACZEŃ
    # ==========================================================================
    def _category_labels(self) -> tuple[str, ...]:
        return (
            self._t("cat_note"),
            self._t("cat_reminder"),
            self._t("cat_birthday"),
            self._t("cat_important"),
        )

    def _category_to_code(self, label: str) -> str:
        labels = self._category_labels()
        if label in labels:
            return CATEGORY_CODES[labels.index(label)]
        return "note"

    def _code_to_category(self, code: str) -> str:
        labels = self._category_labels()
        if code in CATEGORY_CODES:
            return labels[CATEGORY_CODES.index(code)]
        return labels[0]

    def _refresh_all(self) -> None:
        self._update_menubar_labels()
        self.root.title(self._t("win_title"))
        self.lbl_banner_title.configure(text=self._t("banner_title"))
        self.lbl_banner_sub.configure(text=self._t("banner_sub"))
        self.lbl_badge_json.configure(text=self._t("badge_json"))
        self.btn_today_top.configure(text=self._t("today_btn"))
        self.btn_close.configure(text=self._t("close_btn"))

        self.lbl_week_header.configure(text=self._t("week_col"))
        wd_short = WEEKDAYS_SHORT_PL if self.lang == "pl" else WEEKDAYS_SHORT_EN
        for idx, lbl in enumerate(self.weekday_headers):
            lbl.configure(text=wd_short[idx])

        self.lbl_month_astro_heading.configure(text=self._t("month_astro_heading"))
        self.lbl_day_info_heading.configure(text=self._t("day_info_heading"))
        self.lbl_notes_heading.configure(text=self._t("notes_heading"))
        self.lbl_title.configure(text=self._t("title_lbl"))
        self.lbl_cat.configure(text=self._t("cat_lbl"))
        self.chk_repeat.configure(text=self._t("repeat_chk"))
        self.lbl_note_body.configure(text=self._t("note_lbl"))
        self.btn_new_entry.configure(text=self._t("btn_new"))
        self.btn_save_entry.configure(text=self._t("btn_save"))
        self.btn_delete_entry.configure(text=self._t("btn_delete"))

        current_cat_idx = self.combo_category.current()
        self.combo_category.configure(values=self._category_labels())
        self.combo_category.current(current_cat_idx if current_cat_idx >= 0 else 0)

        self._render_calendar_grid()
        self._render_month_astronomy()
        self._render_selected_day()

        rel_path = CALENDAR_FILE.relative_to(BASE_DIR)
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_ready')} {rel_path}")

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self._refresh_all()

    def _render_calendar_grid(self) -> None:
        months = MONTHS_PL if self.lang == "pl" else MONTHS_EN
        self.month_title_var.set(f"{months[self.view_month]} {self.view_year}")

        cal = std_calendar.Calendar(firstweekday=0)
        month_days = cal.monthdatescalendar(self.view_year, self.view_month)
        while len(month_days) < 6:
            last_day = month_days[-1][-1]
            month_days.append([last_day + timedelta(days=i) for i in range(1, 8)])

        # Zbierz kluczowe fazy Księżyca i przesilenia dla widocznego zakresu
        visible_years = {d.year for week in month_days for d in week}
        visible_ym = {(d.year, d.month) for week in month_days for d in week}

        moon_key_days: dict[date, str] = {}
        for y, m in visible_ym:
            for mp in get_month_moon_phases(y, m):
                moon_key_days[mp["date"]] = mp["icon"]

        season_days: dict[date, str] = {}
        for y in visible_years:
            for s in get_year_seasons(y):
                season_days[s["date"]] = s["icon"]

        today = date.today()
        all_events = self.cal_data.get("events", [])

        for r in range(6):
            week_dates = month_days[r]
            iso_week = week_dates[0].isocalendar()[1]
            self.week_num_labels[r].configure(text=f"{iso_week:02d}")

            for c in range(7):
                cell_dt = week_dates[c]
                cell = self.day_cells[r][c]
                cell["date"] = cell_dt

                in_month = cell_dt.month == self.view_month
                is_selected = cell_dt == self.selected_date
                is_today = cell_dt == today

                if is_selected:
                    bg_col = "#141e30"
                    fg_num = "#ffffff"
                    border_col = "#e09f3e"
                    border_w = 2
                elif is_today:
                    bg_col = "#e6f4ea"
                    fg_num = "#166534"
                    border_col = "#2b5b44"
                    border_w = 2
                elif not in_month:
                    bg_col = "#f3efe6"
                    fg_num = "#94a3b8"
                    border_col = "#e2dcd0"
                    border_w = 1
                elif c == 6:
                    bg_col = "#fff7f7"
                    fg_num = "#991b1b"
                    border_col = "#e2dcd0"
                    border_w = 1
                elif c == 5:
                    bg_col = "#f7faff"
                    fg_num = "#1a4b8c"
                    border_col = "#e2dcd0"
                    border_w = 1
                else:
                    bg_col = "#ffffff"
                    fg_num = "#141e30"
                    border_col = "#e2dcd0"
                    border_w = 1

                cell["frame"].configure(
                    bg=bg_col,
                    highlightbackground=border_col,
                    highlightthickness=border_w,
                )
                cell["top"].configure(bg=bg_col)
                cell["num"].configure(text=str(cell_dt.day), bg=bg_col, fg=fg_num)

                moon_sym = moon_key_days.get(cell_dt, "")
                cell["moon"].configure(text=moon_sym, bg=bg_col, fg=fg_num)

                # Znaczniki wydarzeń i zjawisk astronomicznych
                badges: list[str] = []
                if cell_dt in season_days:
                    badges.append(season_days[cell_dt])
                elif any(cell_dt.month == m and cell_dt.day == d for m, d, _, _ in FIXED_ASTRO_EVENTS):
                    badges.append("☄")

                day_evs = [ev for ev in all_events if _event_matches_date(ev, cell_dt)]
                if day_evs:
                    has_recurring = any(ev.get("recurring_yearly") for ev in day_evs)
                    badges.append("★" if has_recurring else f"●{len(day_evs)}")

                badge_fg = "#e09f3e" if is_selected else "#1a4b8c"
                cell["badges"].configure(
                    text=" ".join(badges),
                    bg=bg_col,
                    fg=badge_fg,
                )

                for widget in (
                    cell["frame"],
                    cell["top"],
                    cell["num"],
                    cell["moon"],
                    cell["badges"],
                ):
                    widget.bind("<Button-1>", lambda _e, d=cell_dt: self._select_date(d))

    def _render_month_astronomy(self) -> None:
        lines: list[str] = []

        for mp in get_month_moon_phases(self.view_year, self.view_month):
            dt_str = mp["datetime"].strftime("%Y-%m-%d %H:%M")
            label = mp["name_pl"] if self.lang == "pl" else mp["name_en"]
            lines.append(f"{mp['icon']} {dt_str} — {label}")

        for season in get_year_seasons(self.view_year):
            if season["date"].month == self.view_month:
                dt_str = season["datetime"].strftime("%Y-%m-%d %H:%M")
                label = season["name_pl"] if self.lang == "pl" else season["name_en"]
                lines.append(f"{season['icon']} {dt_str} — {label}")

        for m, d, label_pl, label_en in FIXED_ASTRO_EVENTS:
            if m == self.view_month:
                label = label_pl if self.lang == "pl" else label_en
                lines.append(f"☄️ {self.view_year}-{m:02d}-{d:02d} — {label}")

        self.txt_month_astro.configure(state="normal")
        self.txt_month_astro.delete("1.0", tk.END)
        self.txt_month_astro.insert("1.0", "\n".join(lines))
        self.txt_month_astro.configure(state="disabled")

    def _render_selected_day(self) -> None:
        dt = self.selected_date
        wd_full = WEEKDAYS_FULL_PL if self.lang == "pl" else WEEKDAYS_FULL_EN
        months = MONTHS_PL if self.lang == "pl" else MONTHS_EN
        wd_name = wd_full[dt.weekday()]

        if self.lang == "pl":
            self.day_header_var.set(f"{wd_name}, {dt.day} {months[dt.month].lower()} {dt.year}")
        else:
            self.day_header_var.set(f"{wd_name}, {months[dt.month]} {dt.day}, {dt.year}")

        jdn = julian_day_number(dt)
        doy = dt.timetuple().tm_yday
        total_days = 366 if std_calendar.isleap(dt.year) else 365
        iso_wk = dt.isocalendar()[1]

        if self.lang == "pl":
            self.day_metrics_var.set(
                f"JD {jdn}  •  Dzień roku: {doy}/{total_days}  •  Tydzień ISO: {iso_wk:02d}"
            )
        else:
            self.day_metrics_var.set(
                f"JD {jdn}  •  Day of year: {doy}/{total_days}  •  ISO Week: {iso_wk:02d}"
            )

        moon = get_moon_info(dt)
        if self.lang == "pl":
            self.day_moon_var.set(
                f"{moon['icon']} Księżyc: {moon['name_pl']} (wiek {moon['age_days']} d, oświetlenie {moon['illumination']}%)"
            )
        else:
            self.day_moon_var.set(
                f"{moon['icon']} Moon: {moon['name_en']} (age {moon['age_days']} d, illumination {moon['illumination']}%)"
            )

        astro_day = get_day_astro_events(dt)
        if astro_day:
            joined = " | ".join(f"{a['icon']} {a[self.lang]}" for a in astro_day)
            self.day_astro_var.set(joined)
        else:
            self.day_astro_var.set(self._t("no_astro_day"))

        # Załaduj wpisy z JSON dla wybranego dnia
        self.day_events_cache = get_events_for_date(dt)
        self.events_listbox.delete(0, tk.END)
        if not self.day_events_cache:
            self.events_listbox.insert(tk.END, self._t("no_events_day"))
            self._prepare_new_entry()
        else:
            for ev in self.day_events_cache:
                prefix = "★ " if ev.get("recurring_yearly") else "• "
                cat_lbl = self._code_to_category(ev.get("category", "note"))
                title = ev.get("title") or "(bez tytułu)"
                self.events_listbox.insert(tk.END, f"{prefix}[{cat_lbl}] {title}")
            self.events_listbox.selection_set(0)
            self._load_event_into_form(self.day_events_cache[0])

    # ==========================================================================
    # NAWIGACJA PO DATACH
    # ==========================================================================
    def _select_date(self, target: date) -> None:
        self.selected_date = target
        self.view_year = target.year
        self.view_month = target.month
        self._render_calendar_grid()
        self._render_month_astronomy()
        self._render_selected_day()

    def _go_today(self) -> None:
        self._select_date(date.today())

    def _change_month(self, delta: int) -> None:
        m = self.view_month + delta
        y = self.view_year
        while m > 12:
            m -= 12
            y += 1
        while m < 1:
            m += 12
            y -= 1
        max_d = std_calendar.monthrange(y, m)[1]
        self._select_date(date(y, m, min(self.selected_date.day, max_d)))

    def _change_year(self, delta: int) -> None:
        y = max(1900, min(2200, self.view_year + delta))
        max_d = std_calendar.monthrange(y, self.view_month)[1]
        self._select_date(date(y, self.view_month, min(self.selected_date.day, max_d)))

    def _prompt_goto_date(self) -> None:
        raw = simpledialog.askstring(
            "SAKS Beta",
            self._t("goto_prompt"),
            initialvalue=self.selected_date.isoformat(),
            parent=self.root,
        )
        if not raw:
            return
        try:
            target = date.fromisoformat(raw.strip())
            self._select_date(target)
        except ValueError:
            messagebox.showerror("SAKS Beta", self._t("err_bad_date"), parent=self.root)

    def _jump_to_season(self, season_key: str) -> None:
        for s in get_year_seasons(self.view_year):
            if s["key"] == season_key:
                self._select_date(s["date"])
                return

    # ==========================================================================
    # OBSŁUGA NOTATEK I WYDARZEŃ JSON
    # ==========================================================================
    def _prepare_new_entry(self) -> None:
        self.selected_event_id = None
        self.entry_title_var.set("")
        self.combo_category.current(0)
        self.repeat_yearly_var.set(False)
        self.txt_note.delete("1.0", tk.END)
        self.entry_title.focus_set()

    def _load_event_into_form(self, ev: dict) -> None:
        self.selected_event_id = ev.get("id")
        self.entry_title_var.set(ev.get("title", ""))
        self.entry_cat_var.set(self._code_to_category(ev.get("category", "note")))
        self.repeat_yearly_var.set(bool(ev.get("recurring_yearly", False)))
        self.txt_note.delete("1.0", tk.END)
        self.txt_note.insert("1.0", ev.get("note", ""))

    def _on_event_select(self, _event: tk.Event) -> None:
        sel = self.events_listbox.curselection()
        if not sel or not self.day_events_cache:
            return
        idx = sel[0]
        if 0 <= idx < len(self.day_events_cache):
            self._load_event_into_form(self.day_events_cache[idx])

    def _save_current_entry(self) -> None:
        title = self.entry_title_var.get().strip()
        note = self.txt_note.get("1.0", tk.END).rstrip()
        if not title and not note:
            messagebox.showwarning("SAKS Beta", self._t("err_empty_title"), parent=self.root)
            return

        if not title:
            title = note.splitlines()[0][:48]

        cat_code = self._category_to_code(self.entry_cat_var.get())
        repeat = bool(self.repeat_yearly_var.get())
        now_iso = datetime.now().astimezone().isoformat(timespec="seconds")

        self.cal_data = load_calendar_data()
        events = self.cal_data.get("events", [])

        updated = False
        if self.selected_event_id:
            for ev in events:
                if ev.get("id") == self.selected_event_id:
                    ev["title"] = title
                    ev["category"] = cat_code
                    ev["recurring_yearly"] = repeat
                    ev["note"] = note
                    ev["updated_at"] = now_iso
                    updated = True
                    break

        if not updated:
            new_id = uuid.uuid4().hex[:12]
            events.append(
                {
                    "id": new_id,
                    "date": self.selected_date.isoformat(),
                    "title": title,
                    "category": cat_code,
                    "recurring_yearly": repeat,
                    "note": note,
                    "created_at": now_iso,
                    "updated_at": now_iso,
                }
            )
            self.selected_event_id = new_id

        save_calendar_data(self.cal_data)
        self._render_calendar_grid()
        self._render_selected_day()
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_saved')} {self.selected_date.isoformat()}")

    def _delete_current_entry(self) -> None:
        if not self.selected_event_id:
            self._prepare_new_entry()
            return

        self.cal_data = load_calendar_data()
        self.cal_data["events"] = [
            ev for ev in self.cal_data.get("events", []) if ev.get("id") != self.selected_event_id
        ]
        save_calendar_data(self.cal_data)
        self.selected_event_id = None
        self._render_calendar_grid()
        self._render_selected_day()
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(self._t("status_deleted"))

    def _export_notes_txt(self) -> None:
        target = filedialog.asksaveasfilename(
            parent=self.root,
            defaultextension=".txt",
            initialfile=f"saks_kalendarz_{date.today().isoformat()}.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not target:
            return

        data = load_calendar_data()
        events = sorted(data.get("events", []), key=lambda x: x.get("date", ""))
        lines = [
            "SAKS Beta — Kalendarz / Calendar Export",
            f"Generated: {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            "",
        ]
        for ev in events:
            rec = " [CO ROK / YEARLY]" if ev.get("recurring_yearly") else ""
            lines.append(f"[{ev.get('date')}] ({ev.get('category', 'note')}){rec} {ev.get('title', '')}")
            if ev.get("note"):
                lines.append(ev["note"])
            lines.append("-" * 40)

        Path(target).write_text("\n".join(lines), encoding="utf-8")
        self.lbl_status.configure(fg="darkgreen")
        self.status_var.set(f"{self._t('status_exported')} {target}")

    def _open_data_directory(self) -> None:
        DATA_CAL_DIR.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(str(DATA_CAL_DIR))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(DATA_CAL_DIR)]) # nosec B603
        else:
            subprocess.Popen(["xdg-open", str(DATA_CAL_DIR)]) # nosec B603

    def _open_space_portal(self) -> None:
        url = SPACE_URL_EN if self.lang == "en" else SPACE_URL_PL
        webbrowser.open(url, new=2)

    # ==========================================================================
    # DODATKOWE OKNA NARZĘDZIOWE (ROCZNIK ASTRONOMICZNY, KALKULATOR DNI, LISTA)
    # ==========================================================================
    def _open_yearly_almanac(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(f"{self._t('almanac_title')} — {self.view_year}")
        win.geometry("620x480")
        win.configure(bg="#f5f1e8")
        win.transient(self.root)

        txt = tk.Text(
            win,
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 9),
            padx=12,
            pady=10,
            wrap="word",
        )
        txt.pack(fill="both", expand=True, padx=12, pady=12)

        y = self.view_year
        out = [
            f"=== {self._t('almanac_title').upper()}: {y} ({'rok przestępny / leap year' if std_calendar.isleap(y) else '365 dni / days'}) ===",
            "",
            "1. RÓWNONOCE I PRZESILENIA / EQUINOXES & SOLSTICES:",
        ]
        for s in get_year_seasons(y):
            dt_s = s["datetime"].strftime("%Y-%m-%d %H:%M")
            lbl = s["name_pl"] if self.lang == "pl" else s["name_en"]
            out.append(f"  {s['icon']} {dt_s}  —  {lbl}")

        out.extend(["", "2. PEŁNIE I NOWIE KSIĘŻYCA / FULL & NEW MOONS:"])
        for m in range(1, 13):
            for mp in get_month_moon_phases(y, m):
                if mp["icon"] in ("🌑", "🌕"):
                    dt_s = mp["datetime"].strftime("%Y-%m-%d %H:%M")
                    lbl = mp["name_pl"] if self.lang == "pl" else mp["name_en"]
                    out.append(f"  {mp['icon']} {dt_s}  —  {lbl}")

        out.extend(["", "3. ZJAWISKA STAŁE / FIXED ASTRONOMICAL EVENTS:"])
        for m, d, l_pl, l_en in FIXED_ASTRO_EVENTS:
            lbl = l_pl if self.lang == "pl" else l_en
            out.append(f"  ☄️ {y}-{m:02d}-{d:02d}  —  {lbl}")

        txt.insert("1.0", "\n".join(out))
        txt.configure(state="disabled")

    def _open_date_calculator(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("calc_title"))
        win.geometry("460x310")
        win.resizable(False, False)
        win.configure(bg="#f5f1e8")
        win.transient(self.root)

        d1_var = tk.StringVar(value=date.today().isoformat())
        d2_var = tk.StringVar(value=self.selected_date.isoformat())
        offset_var = tk.StringVar(value="30")
        res_var = tk.StringVar(value="—")

        box = tk.Frame(win, bg="#fffdf9", padx=14, pady=12, highlightbackground="#d6cfc2", highlightthickness=1)
        box.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(box, text=self._t("calc_d1"), bg="#fffdf9", font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        tk.Entry(box, textvariable=d1_var, font=("Consolas", 10)).pack(fill="x", pady=(2, 6))

        tk.Label(box, text=self._t("calc_d2"), bg="#fffdf9", font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        tk.Entry(box, textvariable=d2_var, font=("Consolas", 10)).pack(fill="x", pady=(2, 6))

        def _calc_diff() -> None:
            try:
                a = date.fromisoformat(d1_var.get().strip())
                b = date.fromisoformat(d2_var.get().strip())
                delta = (b - a).days
                weeks, rem_days = divmod(abs(delta), 7)
                if self.lang == "pl":
                    res_var.set(f"Różnica: {delta} dni ({weeks} tyg. i {rem_days} dni)")
                else:
                    res_var.set(f"Difference: {delta} days ({weeks} wks, {rem_days} days)")
            except ValueError:
                res_var.set(self._t("err_bad_date"))

        tk.Button(
            box, text=self._t("calc_compute"), bg="#1a4b8c", fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"), command=_calc_diff
        ).pack(fill="x", pady=(0, 8))

        tk.Label(box, text=self._t("calc_offset_lbl"), bg="#fffdf9", font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        row_off = tk.Frame(box, bg="#fffdf9")
        row_off.pack(fill="x", pady=(2, 8))
        tk.Entry(row_off, textvariable=offset_var, width=12, font=("Consolas", 10)).pack(side="left", padx=(0, 8))

        def _calc_offset() -> None:
            try:
                a = date.fromisoformat(d1_var.get().strip())
                shift = int(offset_var.get().strip())
                target = a + timedelta(days=shift)
                wd = (WEEKDAYS_FULL_PL if self.lang == "pl" else WEEKDAYS_FULL_EN)[target.weekday()]
                res_var.set(f"{target.isoformat()} ({wd})")
            except ValueError:
                res_var.set(self._t("err_bad_date"))

        tk.Button(
            row_off, text=self._t("calc_offset_btn"), bg="#2b5b44", fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"), command=_calc_offset
        ).pack(side="left", fill="x", expand=True)

        tk.Label(
            box, textvariable=res_var, bg="#f2ede2", fg="#141e30",
            font=("Consolas", 9, "bold"), padx=8, pady=6
        ).pack(fill="x")

    def _open_all_notes_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("all_notes_title"))
        win.geometry("620x420")
        win.configure(bg="#f5f1e8")
        win.transient(self.root)

        lb = tk.Listbox(
            win,
            bg="#fffdf9",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 9),
        )
        lb.pack(fill="both", expand=True, padx=12, pady=12)

        events = sorted(load_calendar_data().get("events", []), key=lambda x: x.get("date", ""))
        for ev in events:
            rec = "★ " if ev.get("recurring_yearly") else "• "
            cat = self._code_to_category(ev.get("category", "note"))
            lb.insert(tk.END, f"{rec}{ev.get('date')}  [{cat}]  {ev.get('title', '')}")

        def _jump_selected(_e: tk.Event) -> None:
            sel = lb.curselection()
            if not sel or not events:
                return
            try:
                target = date.fromisoformat(events[sel[0]]["date"])
                self._select_date(target)
                win.destroy()
            except ValueError:
                pass

        lb.bind("<Double-Button-1>", _jump_selected)

    def _show_legend_help(self) -> None:
        if self.lang == "pl":
            msg = (
                "Oznaczenia w siatce kalendarza:\n"
                "  🌑 🌓 🌕 🌗 — dokładny dzień nowiu, kwadry lub pełni Księżyca\n"
                "  🌸 ☀️ 🍂 ❄️ — równonoce i przesilenia (początek pór roku)\n"
                "  ☄ — peryhelium, aphelium lub maksimum roju meteorów\n"
                "  ★ — wydarzenie cykliczne co rok (np. urodziny, rocznica)\n"
                "  ●N — liczba zapisanych notatek w danym dniu\n\n"
                "Skróty klawiszowe:\n"
                "  Ctrl+N — nowa notatka  |  Ctrl+S — zapisz notatkę\n"
                "  Ctrl+T — dzisiaj       |  Ctrl+G — idź do daty\n"
                "  PageUp / PageDown — zmiana miesiąca"
            )
        else:
            msg = (
                "Calendar grid legend:\n"
                "  🌑 🌓 🌕 🌗 — exact New Moon, Quarter or Full Moon day\n"
                "  🌸 ☀️ 🍂 ❄️ — Equinoxes and Solstices\n"
                "  ☄ — Perihelion, Aphelion or Meteor Shower peak\n"
                "  ★ — Annual recurring event (birthday / anniversary)\n"
                "  ●N — Number of saved notes on that date\n\n"
                "Keyboard shortcuts:\n"
                "  Ctrl+N — new note      |  Ctrl+S — save note\n"
                "  Ctrl+T — today         |  Ctrl+G — go to date\n"
                "  PageUp / PageDown — previous / next month"
            )
        messagebox.showinfo("SAKS Beta", msg, parent=self.root)

    def _show_about(self) -> None:
        messagebox.showinfo(
            "SAKS Beta",
            "SAKS Beta — System Autostart Kajotte Studio\n"
            "https://kajotte-studio.com\n"
            "License: GNU General Public License v3.0 (GPLv3)",
            parent=self.root,
        )


if __name__ == "__main__":
    # Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()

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

        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    AstronomicalCalendarApp(_app_root)
    _app_root.mainloop()