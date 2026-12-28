#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł czasu (katalog time_tools/): Dzień słoneczny i kalkulator solarny (PL / EN)
Time module (time_tools/ directory): Solar Day and Solar Calculator (PL / EN)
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
from tkinter import messagebox
import webbrowser

TIME_TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TIME_TOOLS_DIR.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATA_TIME_DIR = BASE_DIR / "data" / "time_tools"
SOLAR_CONFIG_FILE = DATA_TIME_DIR / "solar_config.json"

BLOG_LINK_19_PL = "https://kajotte-studio.com/index_blog_post_19_pl.html"
BLOG_LINK_18_PL = "https://kajotte-studio.com/index_blog_post_18_pl.html"
BLOG_LINK_19_EN = "https://kajotte-studio.com/index_blog_post_19_en.html"
BLOG_LINK_18_EN = "https://kajotte-studio.com/index_blog_post_18_en.html"


def _detect_initial_lang() -> str:
    """Wykrywa język startowy z argumentów --lang lub zmiennej SAKS_LANG."""
    args_iter = iter(arg.strip().lower() for arg in sys.argv[1:])
    for arg in args_iter:
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            _, _, val = arg.partition("=")
            return "en" if val.startswith("en") else "pl"
        if arg in ("--lang", "-l"):
            nxt = next(args_iter, "")
            return "en" if nxt.startswith("en") else "pl"
    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


def _local_utc_offset_hours() -> float:
    """Zwraca bieżące przesunięcie lokalnej strefy czasowej względem UTC w godzinach."""
    offset = datetime.now().astimezone().utcoffset()
    if offset is None:
        return 0.0
    return round(offset.total_seconds() / 3600.0, 2)


def _current_city_now(tz_hours: float) -> datetime:
    """Zwraca bieżącą datę i godzinę dla wybranego przesunięcia UTC (bez tzinfo)."""
    return (datetime.now(timezone.utc) + timedelta(hours=tz_hours)).replace(tzinfo=None)


def _fmt_utc(tz_hours: float) -> str:
    """Formatuje przesunięcie UTC np. UTC+1, UTC+5:30, UTC-5."""
    total_min = round(tz_hours * 60.0)
    sign = "+" if total_min >= 0 else "-"
    hh, mm = divmod(abs(total_min), 60)
    if mm == 0:
        return f"UTC{sign}{hh}"
    return f"UTC{sign}{hh}:{mm:02d}"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    win.update_idletasks()
    px = max(0, (win.winfo_screenwidth() // 2) - (width // 2))
    py = max(0, (win.winfo_screenheight() // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{px}+{py}")


# 10 oryginalnych wpisów + stolice światowe (standardowe przesunięcia UTC bez czasu letniego DST)
PRESETS = [
    # Polska (oryginalne presety)
    {"id": "waw", "pl": "Warszawa", "en": "Warsaw", "cpl": "Polska", "cen": "Poland", "lat": 52.2297, "lon": 21.0122, "tz": 1.0},
    {"id": "krk", "pl": "Kraków", "en": "Krakow", "cpl": "Polska", "cen": "Poland", "lat": 50.0647, "lon": 19.9450, "tz": 1.0},
    {"id": "gdn", "pl": "Gdańsk", "en": "Gdansk", "cpl": "Polska", "cen": "Poland", "lat": 54.3520, "lon": 18.6466, "tz": 1.0},
    {"id": "wro", "pl": "Wrocław", "en": "Wroclaw", "cpl": "Polska", "cen": "Poland", "lat": 51.1079, "lon": 17.0385, "tz": 1.0},
    {"id": "poz", "pl": "Poznań", "en": "Poznan", "cpl": "Polska", "cen": "Poland", "lat": 52.4064, "lon": 16.9252, "tz": 1.0},
    # Europa
    {"id": "lon", "pl": "Londyn", "en": "London", "cpl": "Wlk. Brytania", "cen": "UK", "lat": 51.5074, "lon": -0.1278, "tz": 0.0},
    {"id": "dub", "pl": "Dublin", "en": "Dublin", "cpl": "Irlandia", "cen": "Ireland", "lat": 53.3498, "lon": -6.2603, "tz": 0.0},
    {"id": "rek", "pl": "Reykjavik", "en": "Reykjavik", "cpl": "Islandia", "cen": "Iceland", "lat": 64.1466, "lon": -21.9426, "tz": 0.0},
    {"id": "lis", "pl": "Lizbona", "en": "Lisbon", "cpl": "Portugalia", "cen": "Portugal", "lat": 38.7223, "lon": -9.1393, "tz": 0.0},
    {"id": "mad", "pl": "Madryt", "en": "Madrid", "cpl": "Hiszpania", "cen": "Spain", "lat": 40.4168, "lon": -3.7038, "tz": 1.0},
    {"id": "par", "pl": "Paryż", "en": "Paris", "cpl": "Francja", "cen": "France", "lat": 48.8566, "lon": 2.3522, "tz": 1.0},
    {"id": "bru", "pl": "Bruksela", "en": "Brussels", "cpl": "Belgia", "cen": "Belgium", "lat": 50.8503, "lon": 4.3517, "tz": 1.0},
    {"id": "ams", "pl": "Amsterdam", "en": "Amsterdam", "cpl": "Holandia", "cen": "Netherlands", "lat": 52.3676, "lon": 4.9041, "tz": 1.0},
    {"id": "ber", "pl": "Berlin", "en": "Berlin", "cpl": "Niemcy", "cen": "Germany", "lat": 52.5200, "lon": 13.4050, "tz": 1.0},
    {"id": "brn", "pl": "Berno", "en": "Bern", "cpl": "Szwajcaria", "cen": "Switzerland", "lat": 46.9480, "lon": 7.4474, "tz": 1.0},
    {"id": "vie", "pl": "Wiedeń", "en": "Vienna", "cpl": "Austria", "cen": "Austria", "lat": 48.2082, "lon": 16.3738, "tz": 1.0},
    {"id": "prg", "pl": "Praga", "en": "Prague", "cpl": "Czechy", "cen": "Czechia", "lat": 50.0755, "lon": 14.4378, "tz": 1.0},
    {"id": "bts", "pl": "Bratysława", "en": "Bratislava", "cpl": "Słowacja", "cen": "Slovakia", "lat": 48.1486, "lon": 17.1077, "tz": 1.0},
    {"id": "bud", "pl": "Budapeszt", "en": "Budapest", "cpl": "Węgry", "cen": "Hungary", "lat": 47.4979, "lon": 19.0402, "tz": 1.0},
    {"id": "rom", "pl": "Rzym", "en": "Rome", "cpl": "Włochy", "cen": "Italy", "lat": 41.9028, "lon": 12.4964, "tz": 1.0},
    {"id": "zag", "pl": "Zagrzeb", "en": "Zagreb", "cpl": "Chorwacja", "cen": "Croatia", "lat": 45.8150, "lon": 15.9819, "tz": 1.0},
    {"id": "beg", "pl": "Belgrad", "en": "Belgrade", "cpl": "Serbia", "cen": "Serbia", "lat": 44.7866, "lon": 20.4489, "tz": 1.0},
    {"id": "cph", "pl": "Kopenhaga", "en": "Copenhagen", "cpl": "Dania", "cen": "Denmark", "lat": 55.6761, "lon": 12.5683, "tz": 1.0},
    {"id": "osl", "pl": "Oslo", "en": "Oslo", "cpl": "Norwegia", "cen": "Norway", "lat": 59.9139, "lon": 10.7522, "tz": 1.0},
    {"id": "tos", "pl": "Tromsø (koło podbiegunowe)", "en": "Tromsø (Arctic Circle)", "cpl": "Norwegia", "cen": "Norway", "lat": 69.6492, "lon": 18.9553, "tz": 1.0},
    {"id": "sto", "pl": "Sztokholm", "en": "Stockholm", "cpl": "Szwecja", "cen": "Sweden", "lat": 59.3293, "lon": 18.0686, "tz": 1.0},
    {"id": "hel", "pl": "Helsinki", "en": "Helsinki", "cpl": "Finlandia", "cen": "Finland", "lat": 60.1699, "lon": 24.9384, "tz": 2.0},
    {"id": "tll", "pl": "Tallinn", "en": "Tallinn", "cpl": "Estonia", "cen": "Estonia", "lat": 59.4370, "lon": 24.7536, "tz": 2.0},
    {"id": "rix", "pl": "Ryga", "en": "Riga", "cpl": "Łotwa", "cen": "Latvia", "lat": 56.9496, "lon": 24.1052, "tz": 2.0},
    {"id": "vno", "pl": "Wilno", "en": "Vilnius", "cpl": "Litwa", "cen": "Lithuania", "lat": 54.6872, "lon": 25.2797, "tz": 2.0},
    {"id": "iev", "pl": "Kijów", "en": "Kyiv", "cpl": "Ukraina", "cen": "Ukraine", "lat": 50.4501, "lon": 30.5234, "tz": 2.0},
    {"id": "buh", "pl": "Bukareszt", "en": "Bucharest", "cpl": "Rumunia", "cen": "Romania", "lat": 44.4268, "lon": 26.1025, "tz": 2.0},
    {"id": "sof", "pl": "Sofia", "en": "Sofia", "cpl": "Bułgaria", "cen": "Bulgaria", "lat": 42.6977, "lon": 23.3219, "tz": 2.0},
    {"id": "ath", "pl": "Ateny", "en": "Athens", "cpl": "Grecja", "cen": "Greece", "lat": 37.9838, "lon": 23.7275, "tz": 2.0},
    {"id": "ank", "pl": "Ankara", "en": "Ankara", "cpl": "Turcja", "cen": "Turkey", "lat": 39.9334, "lon": 32.8597, "tz": 3.0},
    {"id": "mow", "pl": "Moskwa", "en": "Moscow", "cpl": "Rosja", "cen": "Russia", "lat": 55.7558, "lon": 37.6173, "tz": 3.0},
    # Ameryka Północna i Południowa
    {"id": "nyc", "pl": "Nowy Jork", "en": "New York", "cpl": "USA", "cen": "USA", "lat": 40.7128, "lon": -74.0060, "tz": -5.0},
    {"id": "was", "pl": "Waszyngton", "en": "Washington, D.C.", "cpl": "USA", "cen": "USA", "lat": 38.9072, "lon": -77.0369, "tz": -5.0},
    {"id": "yow", "pl": "Ottawa", "en": "Ottawa", "cpl": "Kanada", "cen": "Canada", "lat": 45.4215, "lon": -75.6972, "tz": -5.0},
    {"id": "mex", "pl": "Meksyk", "en": "Mexico City", "cpl": "Meksyk", "cen": "Mexico", "lat": 19.4326, "lon": -99.1332, "tz": -6.0},
    {"id": "bog", "pl": "Bogota", "en": "Bogotá", "cpl": "Kolumbia", "cen": "Colombia", "lat": 4.7110, "lon": -74.0721, "tz": -5.0},
    {"id": "lim", "pl": "Lima", "en": "Lima", "cpl": "Peru", "cen": "Peru", "lat": -12.0464, "lon": -77.0428, "tz": -5.0},
    {"id": "bsb", "pl": "Brasilia", "en": "Brasília", "cpl": "Brazylia", "cen": "Brazil", "lat": -15.7975, "lon": -47.8919, "tz": -3.0},
    {"id": "bue", "pl": "Buenos Aires", "en": "Buenos Aires", "cpl": "Argentyna", "cen": "Argentina", "lat": -34.6037, "lon": -58.3816, "tz": -3.0},
    {"id": "scl", "pl": "Santiago", "en": "Santiago", "cpl": "Chile", "cen": "Chile", "lat": -33.4489, "lon": -70.6693, "tz": -4.0},
    # Afryka i Bliski Wschód
    {"id": "rba", "pl": "Rabat", "en": "Rabat", "cpl": "Maroko", "cen": "Morocco", "lat": 34.0209, "lon": -6.8416, "tz": 1.0},
    {"id": "cai", "pl": "Kair", "en": "Cairo", "cpl": "Egipt", "cen": "Egypt", "lat": 30.0444, "lon": 31.2357, "tz": 2.0},
    {"id": "abv", "pl": "Abudża", "en": "Abuja", "cpl": "Nigeria", "cen": "Nigeria", "lat": 9.0765, "lon": 7.3986, "tz": 1.0},
    {"id": "add", "pl": "Addis Abeba", "en": "Addis Ababa", "cpl": "Etiopia", "cen": "Ethiopia", "lat": 8.9806, "lon": 38.7578, "tz": 3.0},
    {"id": "nbo", "pl": "Nairobi", "en": "Nairobi", "cpl": "Kenia", "cen": "Kenya", "lat": -1.2921, "lon": 36.8219, "tz": 3.0},
    {"id": "pry", "pl": "Pretoria", "en": "Pretoria", "cpl": "RPA", "cen": "South Africa", "lat": -25.7479, "lon": 28.2293, "tz": 2.0},
    {"id": "jrs", "pl": "Jerozolima", "en": "Jerusalem", "cpl": "Izrael", "cen": "Israel", "lat": 31.7683, "lon": 35.2137, "tz": 2.0},
    {"id": "ruh", "pl": "Rijad", "en": "Riyadh", "cpl": "Arabia Saudyjska", "cen": "Saudi Arabia", "lat": 24.7136, "lon": 46.6753, "tz": 3.0},
    {"id": "doh", "pl": "Doha", "en": "Doha", "cpl": "Katar", "cen": "Qatar", "lat": 25.2854, "lon": 51.5310, "tz": 3.0},
    {"id": "auh", "pl": "Abu Zabi", "en": "Abu Dhabi", "cpl": "ZEA", "cen": "UAE", "lat": 24.4539, "lon": 54.3773, "tz": 4.0},
    {"id": "thr", "pl": "Teheran", "en": "Tehran", "cpl": "Iran", "cen": "Iran", "lat": 35.6892, "lon": 51.3890, "tz": 3.5},
    # Azja i Oceania
    {"id": "nqz", "pl": "Astana", "en": "Astana", "cpl": "Kazachstan", "cen": "Kazakhstan", "lat": 51.1694, "lon": 71.4491, "tz": 5.0},
    {"id": "tas", "pl": "Taszkent", "en": "Tashkent", "cpl": "Uzbekistan", "cen": "Uzbekistan", "lat": 41.2995, "lon": 69.2401, "tz": 5.0},
    {"id": "del", "pl": "Nowe Delhi", "en": "New Delhi", "cpl": "Indie", "cen": "India", "lat": 28.6139, "lon": 77.2090, "tz": 5.5},
    {"id": "ktm", "pl": "Katmandu", "en": "Kathmandu", "cpl": "Nepal", "cen": "Nepal", "lat": 27.7172, "lon": 85.3240, "tz": 5.75},
    {"id": "bkk", "pl": "Bangkok", "en": "Bangkok", "cpl": "Tajlandia", "cen": "Thailand", "lat": 13.7563, "lon": 100.5018, "tz": 7.0},
    {"id": "han", "pl": "Hanoi", "en": "Hanoi", "cpl": "Wietnam", "cen": "Vietnam", "lat": 21.0278, "lon": 105.8342, "tz": 7.0},
    {"id": "jkt", "pl": "Dżakarta", "en": "Jakarta", "cpl": "Indonezja", "cen": "Indonesia", "lat": -6.2088, "lon": 106.8456, "tz": 7.0},
    {"id": "kul", "pl": "Kuala Lumpur", "en": "Kuala Lumpur", "cpl": "Malezja", "cen": "Malaysia", "lat": 3.1390, "lon": 101.6869, "tz": 8.0},
    {"id": "sin", "pl": "Singapur", "en": "Singapore", "cpl": "Singapur", "cen": "Singapore", "lat": 1.3521, "lon": 103.8198, "tz": 8.0},
    {"id": "mnl", "pl": "Manila", "en": "Manila", "cpl": "Filipiny", "cen": "Philippines", "lat": 14.5995, "lon": 120.9842, "tz": 8.0},
    {"id": "pek", "pl": "Pekin", "en": "Beijing", "cpl": "Chiny", "cen": "China", "lat": 39.9042, "lon": 116.4074, "tz": 8.0},
    {"id": "uln", "pl": "Ułan Bator", "en": "Ulaanbaatar", "cpl": "Mongolia", "cen": "Mongolia", "lat": 47.8864, "lon": 106.9057, "tz": 8.0},
    {"id": "sel", "pl": "Seul", "en": "Seoul", "cpl": "Korea Płd.", "cen": "South Korea", "lat": 37.5665, "lon": 126.9780, "tz": 9.0},
    {"id": "tyo", "pl": "Tokio", "en": "Tokyo", "cpl": "Japonia", "cen": "Japan", "lat": 35.6762, "lon": 139.6503, "tz": 9.0},
    {"id": "cbr", "pl": "Canberra", "en": "Canberra", "cpl": "Australia", "cen": "Australia", "lat": -35.2809, "lon": 149.1300, "tz": 10.0},
    {"id": "wlg", "pl": "Wellington", "en": "Wellington", "cpl": "Nowa Zelandia", "cen": "New Zealand", "lat": -41.2865, "lon": 174.7762, "tz": 12.0},
]


def _load_config() -> dict:
    if not SOLAR_CONFIG_FILE.is_file():
        return {}
    try:
        data = json.loads(SOLAR_CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_config(cfg: dict) -> None:
    try:
        DATA_TIME_DIR.mkdir(parents=True, exist_ok=True)
        tmp = SOLAR_CONFIG_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(cfg, indent=4, ensure_ascii=False), encoding="utf-8")
        tmp.replace(SOLAR_CONFIG_FILE)
    except OSError:
        pass


def _julian_day(d: date) -> float:
    """Oblicza dzień juliański dla godziny 12:00 UTC podanej daty."""
    y = d.year
    m = d.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + (a // 4)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d.day + b - 1524.5 + 0.5


def _solar_params_for_date(d: date) -> tuple[float, float]:
    """Zwraca (równanie_czasu_min, deklinacja_rad) wg algorytmu NOAA."""
    jd = _julian_day(d)
    t = (jd - 2451545.0) / 36525.0

    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360.0
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)

    m_rad = math.radians(m)
    c = (
        math.sin(m_rad) * (1.914602 - t * (0.004817 + 0.000014 * t))
        + math.sin(2.0 * m_rad) * (0.019993 - 0.000101 * t)
        + math.sin(3.0 * m_rad) * 0.000289
    )
    true_long = l0 + c
    omega = 125.04 - 1934.136 * t
    app_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))

    obliq_0 = 23.0 + (26.0 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60.0) / 60.0
    obliq_corr = obliq_0 + 0.00256 * math.cos(math.radians(omega))

    obliq_rad = math.radians(obliq_corr)
    app_rad = math.radians(app_long)

    decl = math.asin(math.sin(obliq_rad) * math.sin(app_rad))

    y = math.tan(obliq_rad / 2.0) ** 2
    l0_rad = math.radians(l0)
    eot_rad = (
        y * math.sin(2.0 * l0_rad)
        - 2.0 * e * math.sin(m_rad)
        + 4.0 * e * y * math.sin(m_rad) * math.cos(2.0 * l0_rad)
        - 0.5 * y * y * math.sin(4.0 * l0_rad)
        - 1.25 * e * e * math.sin(2.0 * m_rad)
    )
    eot_min = 4.0 * math.degrees(eot_rad)
    return eot_min, decl


def _hour_angle_deg(lat_deg: float, decl_rad: float, zenith_deg: float) -> float | None:
    """
    Zwraca kąt godzinny w stopniach dla podanego kąta zenitalnego.
    Zwraca None, jeśli Słońce nie przekracza tej wysokości (dzień/noc polarna, biała noc).
    """
    lat_rad = math.radians(lat_deg)
    denom = math.cos(lat_rad) * math.cos(decl_rad)
    if abs(denom) <= 1e-12:
        return None
    cos_ha = math.cos(math.radians(zenith_deg)) / denom - math.tan(lat_rad) * math.tan(decl_rad)
    if cos_ha > 1.0 or cos_ha < -1.0:
        return None
    return math.degrees(math.acos(cos_ha))


def _solar_elevation_deg(lat_deg: float, decl_rad: float, ha_deg: float) -> float:
    """Oblicza wysokość Słońca nad horyzontem w stopniach dla kąta godzinnego."""
    lat_rad = math.radians(lat_deg)
    ha_rad = math.radians(ha_deg)
    sin_el = (
        math.sin(lat_rad) * math.sin(decl_rad)
        + math.cos(lat_rad) * math.cos(decl_rad) * math.cos(ha_rad)
    )
    sin_el = max(-1.0, min(1.0, sin_el))
    return math.degrees(math.asin(sin_el))


def elevation_at_minutes(data: dict, lat: float, minutes_from_midnight: float) -> float:
    """Zwraca wysokość Słońca w stopniach dla wskazanej minuty doby (0..1440)."""
    ha_deg = (minutes_from_midnight - data["solar_noon_min"]) / 4.0
    return _solar_elevation_deg(lat, data["decl_rad"], ha_deg)


def _fmt_minutes_hhmm(minutes: float) -> str:
    """Formatuje liczbę minut od północy jako HH:MM:SS (z ewentualnym -1d / +1d)."""
    total_sec = round(minutes * 60.0)
    day_shift, sec_in_day = divmod(total_sec, 86400)
    hh = sec_in_day // 3600
    mm = (sec_in_day % 3600) // 60
    ss = sec_in_day % 60
    base = f"{hh:02d}:{mm:02d}:{ss:02d}"
    if day_shift > 0:
        return f"{base} (+{day_shift}d)"
    if day_shift < 0:
        return f"{base} ({day_shift}d)"
    return base


def _fmt_hhmm_short(minutes: float) -> str:
    """Zwraca samo HH:MM z zawinięciem do doby."""
    total_sec = round(minutes * 60.0) % 86400
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    return f"{hh:02d}:{mm:02d}"


def _fmt_duration(minutes: float) -> str:
    """Formatuje czas trwania w minutach jako HHh MMm SSs."""
    total_sec = max(0, round(minutes * 60.0))
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    ss = total_sec % 60
    return f"{hh:02d}h {mm:02d}m {ss:02d}s"


def compute_solar_day(d: date, lat: float, lon: float, tz_hours: float) -> dict:
    """Oblicza komplet parametrów dnia słonecznego dla daty i współrzędnych."""
    eot_min, decl_rad = _solar_params_for_date(d)
    solar_noon_min = 720.0 - 4.0 * lon - eot_min + tz_hours * 60.0

    decl_deg = math.degrees(decl_rad)
    max_elev = 90.0 - abs(lat - decl_deg)
    min_elev = -90.0 + abs(lat + decl_deg)

    ha_sun = _hour_angle_deg(lat, decl_rad, 90.833)
    ha_blue = _hour_angle_deg(lat, decl_rad, 94.0)
    ha_civ = _hour_angle_deg(lat, decl_rad, 96.0)
    ha_gold = _hour_angle_deg(lat, decl_rad, 84.0)

    polar_state = "normal"
    if ha_sun is None:
        polar_state = "polar_day" if max_elev > -0.833 else "polar_night"
        day_length_min = 1440.0 if polar_state == "polar_day" else 0.0
        sunrise_min = None
        sunset_min = None
    else:
        sunrise_min = solar_noon_min - 4.0 * ha_sun
        sunset_min = solar_noon_min + 4.0 * ha_sun
        day_length_min = 8.0 * ha_sun

    _, prev_decl = _solar_params_for_date(d - timedelta(days=1))
    prev_ha = _hour_angle_deg(lat, prev_decl, 90.833)
    if prev_ha is None:
        prev_max = 90.0 - abs(lat - math.degrees(prev_decl))
        prev_len_min = 1440.0 if prev_max > -0.833 else 0.0
    else:
        prev_len_min = 8.0 * prev_ha
    delta_day_sec = round((day_length_min - prev_len_min) * 60.0)

    curve: list[tuple[float, float]] = []
    for step in range(289):
        t_min = step * 5.0
        ha_deg = (t_min - solar_noon_min) / 4.0
        elev = _solar_elevation_deg(lat, decl_rad, ha_deg)
        curve.append((t_min / 60.0, elev))

    return {
        "date": d,
        "lat": lat,
        "lon": lon,
        "tz_hours": tz_hours,
        "eot_min": eot_min,
        "decl_rad": decl_rad,
        "decl_deg": decl_deg,
        "solar_noon_min": solar_noon_min,
        "max_elev_deg": max_elev,
        "min_elev_deg": min_elev,
        "polar_state": polar_state,
        "sunrise_min": sunrise_min,
        "sunset_min": sunset_min,
        "day_length_min": day_length_min,
        "night_length_min": 1440.0 - day_length_min,
        "delta_day_sec": delta_day_sec,
        "civil_dawn_min": (solar_noon_min - 4.0 * ha_civ) if ha_civ is not None else None,
        "civil_dusk_min": (solar_noon_min + 4.0 * ha_civ) if ha_civ is not None else None,
        "blue_morning_end_min": (solar_noon_min - 4.0 * ha_blue) if ha_blue is not None else None,
        "blue_evening_start_min": (solar_noon_min + 4.0 * ha_blue) if ha_blue is not None else None,
        "golden_morning_end_min": (solar_noon_min - 4.0 * ha_gold) if ha_gold is not None else None,
        "golden_evening_start_min": (solar_noon_min + 4.0 * ha_gold) if ha_gold is not None else None,
        "curve": curve,
    }


TEXTS = {
    "pl": {
        "title": "SAKS Beta — Dzień słoneczny (Kalkulator solarny)",
        "banner": "KALKULATOR DNIA SŁONECZNEGO SAKS BETA",
        "sub": "Wschód, zachód, południe słoneczne, równanie czasu i wskaźnik bieżącej godziny",
        "loc_hdr": "Lokalizacja i data:",
        "preset_lbl": "Miasto (preset — czas standardowy UTC):",
        "search_lbl": "Szukaj:",
        "clear_btn": "×",
        "no_matches": "Brak pasujących miast",
        "date_lbl": "Data (RRRR-MM-DD):",
        "today_btn": "Dziś",
        "local_tz_btn": "Lokalna",
        "lat_lbl": "Szerokość (Lat °):",
        "lon_lbl": "Długość (Lon °):",
        "tz_lbl": "Strefa UTC (godz.):",
        "tz_note": "Presety używają czasu zimowego (std.); w czasie letnim (DST) dodaj +1 h.",
        "calc_btn": "Oblicz dzień słoneczny",
        "save_btn": "Zapisz lokalizację",
        "copy_btn": "Kopiuj raport",
        "links_hdr": "Artykuły na blogu Kajotte Studio:",
        "post19_title": "Niebieska godzina w fotografii",
        "post18_title": "Złota godzina w fotografii",
        "open_btn": "Otwórz",
        "copy_url_btn": "Kopiuj",
        "opened_url": "Otwarto w przeglądarce: {url}",
        "copied_url": "Skopiowano adres: {url}",
        "chart_hdr": "Przebieg wysokości Słońca w ciągu doby:",
        "res_hdr": "Parametry astronomiczne i czasowe:",
        "close": "Zamknij",
        "lang_btn": "EN (English)",
        "lang_switched": "Zmieniono język na polski.",
        "preset_selected": "Wybrano: {name} ({utc}, czas standardowy)",
        "err_input": "Sprawdź dane: data RRRR-MM-DD, szerokość [-90..90], długość [-180..180], strefa [-12..14].",
        "saved_ok": "Zapisano domyślną lokalizację.",
        "local_tz_ok": "Ustawiono lokalne przesunięcie UTC.",
        "copied_ok": "Skopiowano podsumowanie dnia słonecznego do schowka.",
        "polar_day": "Dzień polarny (Słońce nie zachodzi)",
        "polar_night": "Noc polarna (Słońce nie wschodzi)",
        "white_night": "Biała noc (powyżej -6° całą noc)",
        "all_day_golden": "Cały dzień poniżej +6°",
        "k_dawn": "Świt cywilny (-6°)",
        "k_blue_am": "Niebieska godz. (rano)",
        "k_sunrise": "Wschód Słońca",
        "k_golden_am": "Złota godzina (rano)",
        "k_noon": "Południe słoneczne",
        "k_golden_pm": "Złota godzina (wieczór)",
        "k_sunset": "Zachód Słońca",
        "k_blue_pm": "Niebieska godz. (wieczór)",
        "k_dusk": "Zmierzch cywilny (-6°)",
        "k_daylen": "Długość dnia",
        "k_nightlen": "Długość nocy",
        "k_delta": "Zmiana względem wczoraj",
        "k_maxelev": "Maks. wysokość Słońca",
        "k_minelev": "Min. wysokość (północ sł.)",
        "k_decl": "Deklinacja Słońca",
        "k_eot": "Równanie czasu (EoT)",
        "horizon": "Horyzont 0°",
        "golden_band": "Złota godzina (0°–6°)",
        "sunrise_short": "Wschód",
        "sunset_short": "Zachód",
        "noon_short": "Południe",
        "now_short": "Teraz",
        "now_prefix": "Czas w strefie",
        "phase_day": "Dzień",
        "phase_golden": "Złota godzina",
        "phase_blue": "Niebieska godzina",
        "phase_twilight": "Zmierzch / świt cywilny",
        "phase_night": "Noc",
        "rep_title": "SAKS Beta — Dzień słoneczny",
        "rep_custom": "Własne współrzędne",
    },
    "en": {
        "title": "SAKS Beta — Solar Day Calculator",
        "banner": "SAKS BETA SOLAR DAY CALCULATOR",
        "sub": "Sunrise, sunset, solar noon, equation of time & live current-time indicator",
        "loc_hdr": "Location & Date:",
        "preset_lbl": "City preset (standard UTC time):",
        "search_lbl": "Search:",
        "clear_btn": "×",
        "no_matches": "No matching cities",
        "date_lbl": "Date (YYYY-MM-DD):",
        "today_btn": "Today",
        "local_tz_btn": "Local",
        "lat_lbl": "Latitude (°):",
        "lon_lbl": "Longitude (°):",
        "tz_lbl": "UTC offset (hours):",
        "tz_note": "Presets use standard (winter) time; add +1 h during DST.",
        "calc_btn": "Calculate Solar Day",
        "save_btn": "Save location",
        "copy_btn": "Copy report",
        "links_hdr": "Kajotte Studio Blog Articles:",
        "post19_title": "The Blue Hour in Photography",
        "post18_title": "The Golden Hour in Photography",
        "open_btn": "Open",
        "copy_url_btn": "Copy",
        "opened_url": "Opened in browser: {url}",
        "copied_url": "Copied URL: {url}",
        "chart_hdr": "Solar elevation curve over 24h:",
        "res_hdr": "Astronomical & time results:",
        "close": "Close",
        "lang_btn": "PL (Polski)",
        "lang_switched": "Language switched to English.",
        "preset_selected": "Selected: {name} ({utc}, standard time)",
        "err_input": "Check inputs: date YYYY-MM-DD, lat [-90..90], lon [-180..180], UTC [-12..14].",
        "saved_ok": "Default location saved.",
        "local_tz_ok": "Applied local UTC offset.",
        "copied_ok": "Solar day summary copied to clipboard.",
        "polar_day": "Polar day (Sun does not set)",
        "polar_night": "Polar night (Sun does not rise)",
        "white_night": "White night (stays above -6°)",
        "all_day_golden": "Entire day below +6°",
        "k_dawn": "Civil dawn (-6°)",
        "k_blue_am": "Blue hour (morning)",
        "k_sunrise": "Sunrise",
        "k_golden_am": "Golden hour (morning)",
        "k_noon": "Solar noon",
        "k_golden_pm": "Golden hour (evening)",
        "k_sunset": "Sunset",
        "k_blue_pm": "Blue hour (evening)",
        "k_dusk": "Civil dusk (-6°)",
        "k_daylen": "Day length",
        "k_nightlen": "Night length",
        "k_delta": "Change vs yesterday",
        "k_maxelev": "Max solar elevation",
        "k_minelev": "Min elevation (solar midn.)",
        "k_decl": "Solar declination",
        "k_eot": "Equation of time (EoT)",
        "horizon": "Horizon 0°",
        "golden_band": "Golden hour (0°–6°)",
        "sunrise_short": "Sunrise",
        "sunset_short": "Sunset",
        "noon_short": "Noon",
        "now_short": "Now",
        "now_prefix": "Zone time",
        "phase_day": "Daylight",
        "phase_golden": "Golden hour",
        "phase_blue": "Blue hour",
        "phase_twilight": "Civil twilight",
        "phase_night": "Night",
        "rep_title": "SAKS Beta — Solar Day",
        "rep_custom": "Custom coordinates",
    },
}


class SolarDayApp:
    """Interfejs graficzny modułu Dzień słoneczny dla SAKS Beta."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"

        cfg = _load_config()
        default_tz = _local_utc_offset_hours()
        self.date_str = date.today().isoformat()
        self.lat_str = str(cfg.get("lat", 52.2297))
        self.lon_str = str(cfg.get("lon", 21.0122))
        self.tz_str = str(cfg.get("tz", default_tz))
        self.search_str = ""
        self.selected_preset_id: str | None = self._match_preset_id(self.lat_str, self.lon_str)
        self._filtered_presets: list[dict] = list(PRESETS)

        self.last_data: dict | None = None
        self._last_drawn_key: tuple | None = None
        self._clock_job: str | None = None

        self.root.title(self._t("title"))
        self.root.configure(bg="#f5f1e8")
        self.root.resizable(False, False)
        _fit_and_center(self.root, 1000, 680)

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._apply_preset_filter()
        self._calculate()
        self._tick_live_indicator()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    @staticmethod
    def _match_preset_id(lat_str: str, lon_str: str) -> str | None:
        try:
            lat = float(lat_str.replace(",", "."))
            lon = float(lon_str.replace(",", "."))
        except ValueError:
            return None
        for p in PRESETS:
            if abs(p["lat"] - lat) < 1e-4 and abs(p["lon"] - lon) < 1e-4:
                return p["id"]
        return None

    def _preset_by_id(self, pid: str | None) -> dict | None:
        if not pid:
            return None
        for p in PRESETS:
            if p["id"] == pid:
                return p
        return None

    def _on_close(self) -> None:
        if self._clock_job is not None:
            try:
                self.root.after_cancel(self._clock_job)
            except tk.TclError:
                pass
            self._clock_job = None
        self.root.destroy()

    def _toggle_language(self) -> None:
        self.date_str = self.date_var.get()
        self.lat_str = self.lat_var.get()
        self.lon_str = self.lon_var.get()
        self.tz_str = self.tz_var.get()
        self.search_str = self.search_var.get()
        self.lang = "en" if self.lang == "pl" else "pl"

        for child in self.root.winfo_children():
            child.destroy()

        self.root.title(self._t("title"))
        self._last_drawn_key = None
        self._build_ui()
        self._apply_preset_filter()
        self._calculate()
        self._refresh_live_indicator()
        self.status_var.set(self._t("lang_switched"))

    def _open_url(self, url: str) -> None:
        try:
            webbrowser.open(url, new=2)
            self.status_var.set(self._t("opened_url").format(url=url))
        except webbrowser.Error as err:
            self.status_var.set(str(err))

    def _copy_url(self, url: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self.root.update()
        self.status_var.set(self._t("copied_url").format(url=url))

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=62, padx=18)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        tk.Label(
            banner,
            text=self._t("banner"),
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(anchor="w", pady=(8, 0))
        tk.Label(
            banner,
            text=self._t("sub"),
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w")

        bottom = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=8)
        bottom.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="")
        tk.Label(
            bottom,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Button(
            bottom,
            text=self._t("close"),
            width=14,
            bg="#e7e0d2",
            command=self._on_close,
        ).pack(side="right")
        tk.Button(
            bottom,
            text=self._t("lang_btn"),
            width=12,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._toggle_language,
        ).pack(side="right", padx=(0, 8))

        main = tk.Frame(self.root, bg="#f5f1e8", padx=16, pady=10)
        main.pack(fill="both", expand=True)

        left = tk.Frame(
            main,
            bg="#fffdf9",
            width=345,
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=9,
        )
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        tk.Label(
            left,
            text=self._t("loc_hdr"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            left,
            text=self._t("preset_lbl"),
            bg="#fffdf9",
            fg="#475569",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w")

        search_row = tk.Frame(left, bg="#fffdf9")
        search_row.pack(fill="x", pady=(2, 2))
        tk.Label(
            search_row,
            text=self._t("search_lbl"),
            bg="#fffdf9",
            fg="#475569",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 4))
        self.search_var = tk.StringVar(value=self.search_str)
        search_ent = tk.Entry(
            search_row,
            textvariable=self.search_var,
            font=("TkDefaultFont", 8),
            bg="#f8fafc",
            relief="solid",
            bd=1,
        )
        search_ent.pack(side="left", fill="x", expand=True)
        search_ent.bind("<KeyRelease>", lambda _e: self._apply_preset_filter())
        tk.Button(
            search_row,
            text=self._t("clear_btn"),
            width=2,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            pady=0,
            command=self._clear_search,
        ).pack(side="right", padx=(4, 0))

        preset_wrap = tk.Frame(left, bg="#fffdf9")
        preset_wrap.pack(fill="x", pady=(1, 5))
        preset_scroll = tk.Scrollbar(preset_wrap, orient="vertical")
        self.preset_list = tk.Listbox(
            preset_wrap,
            height=6,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("TkDefaultFont", 8),
            relief="solid",
            bd=1,
            exportselection=False,
            yscrollcommand=preset_scroll.set,
        )
        preset_scroll.config(command=self.preset_list.yview)
        self.preset_list.pack(side="left", fill="x", expand=True)
        preset_scroll.pack(side="right", fill="y")
        self.preset_list.bind("<<ListboxSelect>>", self._on_preset_select)

        self.date_var = tk.StringVar(value=self.date_str)
        self.lat_var = tk.StringVar(value=self.lat_str)
        self.lon_var = tk.StringVar(value=self.lon_str)
        self.tz_var = tk.StringVar(value=self.tz_str)

        d_row = tk.Frame(left, bg="#fffdf9")
        d_row.pack(fill="x", pady=2)
        tk.Label(
            d_row,
            text=self._t("date_lbl"),
            width=17,
            anchor="w",
            bg="#fffdf9",
            font=("TkDefaultFont", 8),
        ).pack(side="left")
        tk.Button(
            d_row,
            text=self._t("today_btn"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 7, "bold"),
            cursor="hand2",
            command=self._set_today,
        ).pack(side="right", padx=(4, 0))
        d_ent = tk.Entry(
            d_row,
            textvariable=self.date_var,
            font=("Consolas", 9),
            bg="#f8fafc",
            relief="solid",
            bd=1,
        )
        d_ent.pack(side="right", fill="x", expand=True)
        d_ent.bind("<Return>", lambda _e: self._calculate())

        for lbl_key, var in [
            ("lat_lbl", self.lat_var),
            ("lon_lbl", self.lon_var),
            ("tz_lbl", self.tz_var),
        ]:
            row = tk.Frame(left, bg="#fffdf9")
            row.pack(fill="x", pady=2)
            tk.Label(
                row,
                text=self._t(lbl_key),
                width=17,
                anchor="w",
                bg="#fffdf9",
                font=("TkDefaultFont", 8),
            ).pack(side="left")
            if lbl_key == "tz_lbl":
                tk.Button(
                    row,
                    text=self._t("local_tz_btn"),
                    bg="#e7e0d2",
                    font=("TkDefaultFont", 7, "bold"),
                    cursor="hand2",
                    command=self._set_local_tz,
                ).pack(side="right", padx=(4, 0))
            ent = tk.Entry(
                row,
                textvariable=var,
                font=("Consolas", 9),
                bg="#f8fafc",
                relief="solid",
                bd=1,
            )
            ent.pack(side="right", fill="x", expand=True)
            ent.bind("<Return>", lambda _e: self._calculate())
            if lbl_key in ("lat_lbl", "lon_lbl"):
                ent.bind("<KeyRelease>", self._on_manual_coords)

        tk.Label(
            left,
            text=self._t("tz_note"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 7),
            wraplength=315,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(1, 4))

        tk.Button(
            left,
            text=self._t("calc_btn"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._calculate,
        ).pack(fill="x", pady=(2, 5))

        btn_row = tk.Frame(left, bg="#fffdf9")
        btn_row.pack(fill="x")
        tk.Button(
            btn_row,
            text=self._t("save_btn"),
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self._save_location,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(
            btn_row,
            text=self._t("copy_btn"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._copy_report,
        ).pack(side="right", fill="x", expand=True)

        # Linki do wpisów na blogu Kajotte Studio
        links_box = tk.Frame(left, bg="#f8fafc", highlightbackground="#e2dcd0", highlightthickness=1, padx=8, pady=6)
        links_box.pack(fill="x", pady=(8, 0))
        tk.Label(
            links_box,
            text=self._t("links_hdr"),
            bg="#f8fafc",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 3))

        post19_url = BLOG_LINK_19_EN if self.lang == "en" else BLOG_LINK_19_PL
        post18_url = BLOG_LINK_18_EN if self.lang == "en" else BLOG_LINK_18_PL

        for title_key, url in [("post19_title", post19_url), ("post18_title", post18_url)]:
            item = tk.Frame(links_box, bg="#f8fafc")
            item.pack(fill="x", pady=(0, 3))

            top_line = tk.Frame(item, bg="#f8fafc")
            top_line.pack(fill="x")
            tk.Label(
                top_line,
                text=self._t(title_key),
                bg="#f8fafc",
                fg="#1a4b8c",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
            ).pack(side="left")

            tk.Button(
                top_line,
                text=self._t("copy_url_btn"),
                bg="#e7e0d2",
                font=("TkDefaultFont", 7),
                cursor="hand2",
                padx=5,
                command=lambda u=url: self._copy_url(u),
            ).pack(side="right")

            tk.Button(
                top_line,
                text=self._t("open_btn"),
                bg="#1a4b8c",
                fg="#ffffff",
                font=("TkDefaultFont", 7, "bold"),
                cursor="hand2",
                padx=6,
                command=lambda u=url: self._open_url(u),
            ).pack(side="right", padx=(0, 4))

            tk.Label(
                item,
                text=url,
                bg="#f8fafc",
                fg="#475569",
                font=("Consolas", 7),
                anchor="w",
            ).pack(fill="x")

        right = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        right.pack(side="left", fill="both", expand=True)

        chart_top = tk.Frame(right, bg="#fffdf9")
        chart_top.pack(fill="x", pady=(0, 4))
        tk.Label(
            chart_top,
            text=self._t("chart_hdr"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left")

        self.live_lbl = tk.Label(
            chart_top,
            text="",
            bg="#f1f5f9",
            fg="#0f172a",
            font=("Consolas", 8, "bold"),
            padx=7,
            pady=1,
        )
        self.live_lbl.pack(side="right")

        self.canvas = tk.Canvas(
            right,
            width=600,
            height=215,
            bg="#f8fafc",
            highlightbackground="#e2dcd0",
            highlightthickness=1,
        )
        self.canvas.pack(fill="x", pady=(0, 8))

        tk.Label(
            right,
            text=self._t("res_hdr"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w", pady=(0, 3))

        res_wrap = tk.Frame(right, bg="#fffdf9")
        res_wrap.pack(fill="both", expand=True)
        res_scroll = tk.Scrollbar(res_wrap, orient="vertical")
        self.results_list = tk.Listbox(
            res_wrap,
            bg="#f8fafc",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 9),
            relief="solid",
            bd=1,
            yscrollcommand=res_scroll.set,
        )
        res_scroll.config(command=self.results_list.yview)
        self.results_list.pack(side="left", fill="both", expand=True)
        res_scroll.pack(side="right", fill="y")

    def _clear_search(self) -> None:
        self.search_var.set("")
        self._apply_preset_filter()

    def _apply_preset_filter(self) -> None:
        query = self.search_var.get().strip().lower()
        self.preset_list.delete(0, tk.END)
        filtered: list[dict] = []
        for p in PRESETS:
            utc_txt = _fmt_utc(p["tz"])
            haystack = f"{p['pl']} {p['en']} {p['cpl']} {p['cen']} {utc_txt}".lower()
            if not query or query in haystack:
                filtered.append(p)
        self._filtered_presets = filtered

        if not filtered:
            self.preset_list.insert(tk.END, self._t("no_matches"))
            return

        c_key = "cpl" if self.lang == "pl" else "cen"
        sel_idx: int | None = None
        for idx, p in enumerate(filtered):
            utc_txt = _fmt_utc(p["tz"])
            self.preset_list.insert(tk.END, f"{p[self.lang]} — {p[c_key]} ({utc_txt})")
            if p["id"] == self.selected_preset_id:
                sel_idx = idx
        if sel_idx is not None:
            self.preset_list.selection_set(sel_idx)
            self.preset_list.see(sel_idx)

    def _on_manual_coords(self, _event: tk.Event) -> None:
        self.selected_preset_id = self._match_preset_id(self.lat_var.get(), self.lon_var.get())

    def _on_preset_select(self, _event: tk.Event) -> None:
        sel = self.preset_list.curselection()
        if not sel or not self._filtered_presets:
            return
        idx = sel[0]
        if idx >= len(self._filtered_presets):
            return
        p = self._filtered_presets[idx]
        self.selected_preset_id = p["id"]
        self.lat_var.set(str(p["lat"]))
        self.lon_var.set(str(p["lon"]))
        self.tz_var.set(f"{p['tz']:g}")
        self._calculate()
        self.status_var.set(
            self._t("preset_selected").format(name=p[self.lang], utc=_fmt_utc(p["tz"]))
        )

    def _set_today(self) -> None:
        self.date_var.set(date.today().isoformat())
        self._calculate()

    def _set_local_tz(self) -> None:
        self.tz_var.set(f"{_local_utc_offset_hours():g}")
        self._calculate()
        self.status_var.set(self._t("local_tz_ok"))

    def _read_inputs(self) -> tuple[date, float, float, float] | None:
        try:
            d = date.fromisoformat(self.date_var.get().strip())
            lat = float(self.lat_var.get().strip().replace(",", "."))
            lon = float(self.lon_var.get().strip().replace(",", "."))
            tz = float(self.tz_var.get().strip().replace(",", "."))
            if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0) or not (-12.0 <= tz <= 14.0):
                return None
            return d, lat, lon, tz
        except ValueError:
            return None

    def _calculate(self) -> None:
        parsed = self._read_inputs()
        if parsed is None:
            self.status_var.set(self._t("err_input"))
            return

        d, lat, lon, tz = parsed
        data = compute_solar_day(d, lat, lon, tz)
        self.last_data = data
        self._last_drawn_key = None
        self._draw_curve(data)
        self._populate_results(data)
        self._refresh_live_indicator()
        self.status_var.set("")

    def _tick_live_indicator(self) -> None:
        if self.last_data is not None:
            city_now = _current_city_now(self.last_data["tz_hours"])
            if self.last_data["date"] == city_now.date():
                cur_key = (
                    self.last_data["date"],
                    self.last_data["lat"],
                    self.last_data["lon"],
                    self.last_data["tz_hours"],
                    city_now.hour,
                    city_now.minute,
                    self.lang,
                )
                if cur_key != self._last_drawn_key:
                    self._draw_curve(self.last_data)
        self._refresh_live_indicator()
        try:
            self._clock_job = self.root.after(1000, self._tick_live_indicator)
        except tk.TclError:
            self._clock_job = None

    def _describe_phase(self, elev_deg: float) -> tuple[str, str]:
        if elev_deg >= 6.0:
            return self._t("phase_day"), "#166534"
        if elev_deg >= 0.0:
            return self._t("phase_golden"), "#b45309"
        if elev_deg >= -4.0:
            return self._t("phase_twilight"), "#1a4b8c"
        if elev_deg >= -6.0:
            return self._t("phase_blue"), "#1d4ed8"
        return self._t("phase_night"), "#334155"

    def _refresh_live_indicator(self) -> None:
        if self.last_data is None:
            now_str = datetime.now().strftime("%H:%M:%S")
            self.live_lbl.configure(text=f"{self._t('now_prefix')}: {now_str}", fg="#0f172a")
            return

        tz_hours = self.last_data["tz_hours"]
        city_now = _current_city_now(tz_hours)
        now_min = city_now.hour * 60.0 + city_now.minute + city_now.second / 60.0
        now_str = city_now.strftime("%H:%M:%S")
        elev_now = elevation_at_minutes(self.last_data, self.last_data["lat"], now_min)
        phase_lbl, phase_fg = self._describe_phase(elev_now)

        date_tag = f" ({city_now.strftime('%m-%d')})" if city_now.date() != date.today() else ""
        self.live_lbl.configure(
            text=f"{self._t('now_prefix')} ({_fmt_utc(tz_hours)}): {now_str}{date_tag}  |  {phase_lbl} ({elev_now:+.1f}°)",
            fg=phase_fg,
        )

    def _populate_results(self, data: dict) -> None:
        self.results_list.delete(0, tk.END)
        rows: list[tuple[str, str]] = []

        if data["polar_state"] == "polar_day":
            rows.append((self._t("k_sunrise"), self._t("polar_day")))
            rows.append((self._t("k_sunset"), self._t("polar_day")))
        elif data["polar_state"] == "polar_night":
            rows.append((self._t("k_sunrise"), self._t("polar_night")))
            rows.append((self._t("k_sunset"), self._t("polar_night")))
        else:
            if data["civil_dawn_min"] is not None:
                rows.append((self._t("k_dawn"), _fmt_minutes_hhmm(data["civil_dawn_min"])))
                if data["blue_morning_end_min"] is not None:
                    rows.append((
                        self._t("k_blue_am"),
                        f"{_fmt_hhmm_short(data['civil_dawn_min'])} – {_fmt_hhmm_short(data['blue_morning_end_min'])}",
                    ))
            else:
                rows.append((self._t("k_dawn"), self._t("white_night")))

            rows.append((self._t("k_sunrise"), _fmt_minutes_hhmm(data["sunrise_min"])))

            if data["golden_morning_end_min"] is not None:
                rows.append((
                    self._t("k_golden_am"),
                    f"{_fmt_hhmm_short(data['sunrise_min'])} – {_fmt_hhmm_short(data['golden_morning_end_min'])}",
                ))
            else:
                rows.append((self._t("k_golden_am"), self._t("all_day_golden")))

        rows.append((self._t("k_noon"), _fmt_minutes_hhmm(data["solar_noon_min"])))

        if data["polar_state"] == "normal":
            if data["golden_evening_start_min"] is not None:
                rows.append((
                    self._t("k_golden_pm"),
                    f"{_fmt_hhmm_short(data['golden_evening_start_min'])} – {_fmt_hhmm_short(data['sunset_min'])}",
                ))
            else:
                rows.append((self._t("k_golden_pm"), self._t("all_day_golden")))

            rows.append((self._t("k_sunset"), _fmt_minutes_hhmm(data["sunset_min"])))

            if data["civil_dusk_min"] is not None:
                if data["blue_evening_start_min"] is not None:
                    rows.append((
                        self._t("k_blue_pm"),
                        f"{_fmt_hhmm_short(data['blue_evening_start_min'])} – {_fmt_hhmm_short(data['civil_dusk_min'])}",
                    ))
                rows.append((self._t("k_dusk"), _fmt_minutes_hhmm(data["civil_dusk_min"])))
            else:
                rows.append((self._t("k_dusk"), self._t("white_night")))

        rows.append((self._t("k_daylen"), _fmt_duration(data["day_length_min"])))
        rows.append((self._t("k_nightlen"), _fmt_duration(data["night_length_min"])))

        ds = data["delta_day_sec"]
        sign = "+" if ds > 0 else ("-" if ds < 0 else "")
        rows.append((self._t("k_delta"), f"{sign}{abs(ds) // 60}m {abs(ds) % 60:02d}s"))
        rows.append((self._t("k_maxelev"), f"{data['max_elev_deg']:.2f}°"))
        rows.append((self._t("k_minelev"), f"{data['min_elev_deg']:.2f}°"))
        rows.append((self._t("k_decl"), f"{data['decl_deg']:+.2f}°"))

        eot_sec = round(data["eot_min"] * 60.0)
        eot_sign = "+" if eot_sec >= 0 else "-"
        rows.append((self._t("k_eot"), f"{eot_sign}{abs(eot_sec) // 60}m {abs(eot_sec) % 60:02d}s"))

        for k, v in rows:
            self.results_list.insert(tk.END, f"{k:<26} : {v}")

    def _draw_curve(self, data: dict) -> None:
        c = self.canvas
        c.delete("all")
        w, h = 600, 215
        pad_l, pad_r, pad_t, pad_b = 44, 18, 28, 26
        pw = w - pad_l - pad_r
        ph = h - pad_t - pad_b

        y_of = lambda deg: pad_t + ph * (90.0 - deg) / 180.0
        x_of = lambda hr: pad_l + pw * (hr / 24.0)

        y_golden = y_of(6.0)
        y_zero = y_of(0.0)
        y_blue = y_of(-4.0)
        y_civ = y_of(-6.0)

        # Strefy wysokości: dzień (>6°), złota (0°..6°), zmierzch (-4°..0°), niebieska (-6°..-4°), noc (<-6°)
        c.create_rectangle(pad_l, pad_t, w - pad_r, y_golden, fill="#eef6ff", outline="")
        c.create_rectangle(pad_l, y_golden, w - pad_r, y_zero, fill="#fef3c7", outline="")
        c.create_rectangle(pad_l, y_zero, w - pad_r, y_blue, fill="#e2e8f0", outline="")
        c.create_rectangle(pad_l, y_blue, w - pad_r, y_civ, fill="#c7d9f0", outline="")
        c.create_rectangle(pad_l, y_civ, w - pad_r, h - pad_b, fill="#cbd5e1", outline="")

        # Poziome linie siatki i oś Y
        for deg in (60, 30, -30, -60):
            yg = y_of(deg)
            c.create_line(pad_l, yg, w - pad_r, yg, fill="#cbd5e1", dash=(2, 4))
            c.create_text(pad_l - 4, yg, text=f"{deg:+d}°", anchor="e", fill="#64748b", font=("Consolas", 7))

        # Pionowe linie godzinowe
        for hr in (0, 3, 6, 9, 12, 15, 18, 21, 24):
            x = x_of(hr)
            c.create_line(x, pad_t, x, h - pad_b, fill="#cbd5e1", dash=(2, 3))
            c.create_text(x, h - 11, text=f"{hr:02d}:00", fill="#475569", font=("Consolas", 7))

        # Złota linia 6° i podpis
        c.create_line(pad_l, y_golden, w - pad_r, y_golden, fill="#d97706", width=1, dash=(2, 2))
        sr_early = (
            data["polar_state"] == "normal"
            and data["sunrise_min"] is not None
            and (data["sunrise_min"] % 1440.0) / 60.0 < 5.5
        )
        if sr_early:
            c.create_text(
                w - pad_r - 5,
                y_golden - 7,
                text=self._t("golden_band"),
                anchor="e",
                fill="#92400e",
                font=("TkDefaultFont", 7, "bold"),
            )
        else:
            c.create_text(
                pad_l + 6,
                y_golden - 7,
                text=self._t("golden_band"),
                anchor="w",
                fill="#92400e",
                font=("TkDefaultFont", 7, "bold"),
            )

        # Horyzont 0°
        c.create_line(pad_l, y_zero, w - pad_r, y_zero, fill="#1a4b8c", width=1.5)
        c.create_text(pad_l - 4, y_zero, text="0°", anchor="e", fill="#1a4b8c", font=("Consolas", 7, "bold"))
        if sr_early:
            c.create_text(w - pad_r - 5, y_civ + 7, text=self._t("horizon"), anchor="e", fill="#1a4b8c", font=("TkDefaultFont", 7))
        else:
            c.create_text(pad_l + 6, y_civ + 7, text=self._t("horizon"), anchor="w", fill="#1a4b8c", font=("TkDefaultFont", 7))

        pts: list[float] = []
        for hr, elev in data["curve"]:
            pts.extend([x_of(hr), y_of(elev)])
        c.create_line(*pts, fill="#e09f3e", width=2.4, smooth=False)

        # Wschód i zachód Słońca na wykresie (bez kolizji i ucinania przy krawędziach)
        if data["polar_state"] == "normal":
            sunrise_min = data.get("sunrise_min")
            sunset_min = data.get("sunset_min")
            if sunrise_min is not None:
                sr_hr = (sunrise_min % 1440.0) / 60.0
                sr_x = x_of(sr_hr)
                c.create_line(sr_x, pad_t + 8, sr_x, h - pad_b, fill="#ea580c", dash=(2, 2))
                c.create_oval(sr_x - 3.5, y_zero - 3.5, sr_x + 3.5, y_zero + 3.5, fill="#fb923c", outline="#9a3412", width=1)
                sr_left_room = sr_x - pad_l
                sr_anchor = "e" if sr_left_room >= 78 else "w"
                sr_tx = sr_x - 5 if sr_anchor == "e" else sr_x + 5
                c.create_text(
                    sr_tx,
                    y_zero + 20,
                    text=f"{self._t('sunrise_short')} {_fmt_hhmm_short(sunrise_min)}",
                    anchor=sr_anchor,
                    fill="#9a3412",
                    font=("Consolas", 7, "bold"),
                )

            if sunset_min is not None:
                ss_hr = (sunset_min % 1440.0) / 60.0
                ss_x = x_of(ss_hr)
                c.create_line(ss_x, pad_t + 8, ss_x, h - pad_b, fill="#c2410c", dash=(2, 2))
                c.create_oval(ss_x - 3.5, y_zero - 3.5, ss_x + 3.5, y_zero + 3.5, fill="#f97316", outline="#7c2d12", width=1)
                ss_right_room = (w - pad_r) - ss_x
                ss_anchor = "w" if ss_right_room >= 78 else "e"
                ss_tx = ss_x + 5 if ss_anchor == "w" else ss_x - 5
                c.create_text(
                    ss_tx,
                    y_zero + 20,
                    text=f"{self._t('sunset_short')} {_fmt_hhmm_short(sunset_min)}",
                    anchor=ss_anchor,
                    fill="#7c2d12",
                    font=("Consolas", 7, "bold"),
                )

        # Południe słoneczne
        noon_hr = (data["solar_noon_min"] % 1440.0) / 60.0
        nx = x_of(noon_hr)
        ny = y_of(data["max_elev_deg"])
        c.create_line(nx, pad_t, nx, h - pad_b, fill="#dc2626", dash=(3, 3))
        c.create_oval(nx - 4, ny - 4, nx + 4, ny + 4, fill="#f59e0b", outline="#b45309", width=1.5)
        if nx < pad_l + 48:
            n_anchor, n_tx = "w", nx + 4
        elif nx > w - pad_r - 48:
            n_anchor, n_tx = "e", nx - 4
        else:
            n_anchor, n_tx = "center", nx
        c.create_text(
            n_tx,
            max(pad_t + 8, ny - 11),
            text=f"{self._t('noon_short')} {_fmt_hhmm_short(data['solar_noon_min'])}",
            anchor=n_anchor,
            fill="#991b1b",
            font=("Consolas", 7, "bold"),
        )

        # Wskaźnik obecnej godziny w strefie wybranego miasta
        city_now = _current_city_now(data["tz_hours"])
        if data["date"] == city_now.date():
            now_min = city_now.hour * 60.0 + city_now.minute + city_now.second / 60.0
            now_hr = now_min / 60.0
            now_elev = elevation_at_minutes(data, data["lat"], now_min)
            cx = x_of(now_hr)
            cy = y_of(now_elev)

            c.create_line(cx, pad_t + 6, cx, h - pad_b, fill="#0284c7", width=1.6, dash=(4, 2))
            c.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, outline="#38bdf8", width=1.2)
            c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill="#0284c7", outline="#ffffff", width=1.5)

            now_text = f"{self._t('now_short')} {city_now.strftime('%H:%M')}"
            top_y = pad_t - 11
            box_w = max(58, len(now_text) * 5.6 + 10)
            bx0 = max(pad_l + 2, min(w - pad_r - box_w - 2, cx - box_w / 2))
            bx1 = bx0 + box_w
            c.create_rectangle(bx0, top_y - 7, bx1, top_y + 7, fill="#e0f2fe", outline="#0284c7", width=1)
            c.create_text(
                (bx0 + bx1) / 2,
                top_y,
                text=now_text,
                anchor="center",
                fill="#0369a1",
                font=("Consolas", 7, "bold"),
            )
            self._last_drawn_key = (
                data["date"], data["lat"], data["lon"], data["tz_hours"],
                city_now.hour, city_now.minute, self.lang,
            )
        else:
            self._last_drawn_key = (
                data["date"], data["lat"], data["lon"], data["tz_hours"],
                None, None, self.lang,
            )

    def _save_location(self) -> None:
        parsed = self._read_inputs()
        if parsed is None:
            self.status_var.set(self._t("err_input"))
            return
        _, lat, lon, tz = parsed
        _save_config({"lat": lat, "lon": lon, "tz": tz})
        self.status_var.set(self._t("saved_ok"))

    def _copy_report(self) -> None:
        if not self.last_data:
            return
        p = self._preset_by_id(self.selected_preset_id)
        if p is not None:
            c_key = "cpl" if self.lang == "pl" else "cen"
            loc_name = f"{p[self.lang]} ({p[c_key]})"
        else:
            loc_name = self._t("rep_custom")

        lines = [self.results_list.get(i) for i in range(self.results_list.size())]
        header = (
            f"{self._t('rep_title')} — {loc_name} "
            f"({self.date_var.get().strip()}, "
            f"lat={self.lat_var.get().strip()}, lon={self.lon_var.get().strip()}, "
            f"{_fmt_utc(self.last_data['tz_hours'])})"
        )
        text = header + "\n" + "\n".join(lines)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.status_var.set(self._t("copied_ok"))


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno("SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
            else:
                messagebox.showerror("SAKS Beta", "Nie znaleziono login.py / Could not find login.py.")
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    SolarDayApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()