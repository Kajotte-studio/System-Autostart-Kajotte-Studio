#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Astronomy Module: Moon Phases
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Moduł faz Księżyca (100% offline, biblioteka standardowa Pythona):
     wizualizacja tarczy z terminatorem i światłem popielatym, kalendarz
     miesięczny, dokładne momenty głównych faz, perygeum/apogeum oraz
     wskazówki do obserwacji nocnego nieba.
[EN] Moon Phases module (100% offline, Python standard library only):
     shaded disc visualization with terminator and earthshine, monthly phase
     calendar, exact principal phase instants, perigee/apogee times, and
     night-sky observing notes.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import argparse
import calendar
from datetime import datetime, timedelta, timezone
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk


_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "data").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

# Stałe astronomiczne / Astronomical constants
SYNODIC_MONTH = 29.530588861
MOON_MEAN_RADIUS_KM = 1737.4
PERIGEE_NEAR_KM = 365000.0
APOGEE_NEAR_KM = 400000.0
SUPERMOON_MAX_KM = 362000.0
MICROMOON_MIN_KM = 404000.0
MIN_YEAR = 1800
MAX_YEAR = 2200

# Uproszczone obszary mórz księżycowych (widok z półkuli północnej)
# (nx, ny, rx, ry, kąt_rad, głębokość_cienia)
MARIA_REGIONS = (
    (-0.22, -0.34, 0.28, 0.23, -0.20, 0.34),  # Mare Imbrium
    (-0.54, -0.06, 0.26, 0.42, 0.15, 0.30),   # Oceanus Procellarum
    (0.22, -0.34, 0.19, 0.18, 0.10, 0.32),    # Mare Serenitatis
    (0.36, -0.04, 0.22, 0.18, -0.15, 0.34),   # Mare Tranquillitatis
    (0.66, -0.20, 0.12, 0.10, 0.25, 0.36),    # Mare Crisium
    (0.56, 0.18, 0.16, 0.18, -0.10, 0.28),    # Mare Fecunditatis
    (0.34, 0.26, 0.11, 0.10, 0.05, 0.28),     # Mare Nectaris
    (-0.18, 0.30, 0.23, 0.17, 0.20, 0.27),    # Mare Nubium
    (-0.46, 0.34, 0.13, 0.11, -0.20, 0.28),   # Mare Humorum
    (-0.02, -0.14, 0.11, 0.09, 0.00, 0.24),   # Mare Vaporum
    (-0.04, -0.66, 0.44, 0.07, 0.04, 0.25),   # Mare Frigoris
)

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
BG_INPUT = "#141b26"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BTN_NEUTRAL_HOVER = "#3b475c"
BORDER_COLOR = "#334155"
STATUS_OK = "#4ade80"
STATUS_WARN = "#fbbf24"
STATUS_INFO = "#93c5fd"
MOON_LIT_COLOR = "#ebe6d4"
MOON_DARK_COLOR = "#1c2536"
MOON_HIGHLIGHT = "#1e3a5f"

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Fazy Księżyca",
        "subtitle": "Wizualizacja tarczy, parametry orbitalne, główne fazy i kalendarz obserwacji (offline)",
        "btn_close": "Zamknij",
        "btn_apply": "Zastosuj",
        "btn_now": "Teraz",
        "btn_copy": "Kopiuj raport",
        "lbl_date": "Data:",
        "lbl_time": "Godzina:",
        "tz_utc": "UTC",
        "tz_local": "Lokalny",
        "lbl_hemi": "Półkula:",
        "hemi_n": "N (Północ)",
        "hemi_s": "S (Południe)",
        "hemi_note_n": "Widok z półkuli północnej (przybywający oświetlony z prawej)",
        "hemi_note_s": "Widok z półkuli południowej (przybywający oświetlony z lewej)",
        "sec_params": "Bieżące parametry",
        "sec_phases": "Najbliższe główne fazy i apsidy (kliknij, aby przejść)",
        "sec_calendar": "Kalendarz faz w miesiącu",
        "lbl_illumination": "Oświetlenie tarczy",
        "lbl_age": "Wiek w cyklu",
        "lbl_elongation": "Elongacja",
        "lbl_distance": "Odległość",
        "lbl_diameter": "Średnica kątowa",
        "lbl_ecl_lon": "Długość ekliptyczna",
        "lbl_obs": "Warunki obserwacji",
        "unit_days": "d",
        "phase_new": "Nów",
        "phase_wax_cres": "Przybywający sierp",
        "phase_first_q": "Pierwsza kwadra",
        "phase_wax_gib": "Księżyc przybywający",
        "phase_full": "Pełnia",
        "phase_wan_gib": "Księżyc ubywający",
        "phase_last_q": "Ostatnia kwadra",
        "phase_wan_cres": "Ubywający sierp",
        "tag_supermoon": "Superksiężyc",
        "tag_micromoon": "Mikroksiężyc",
        "apsis_perigee": "Perygeum (najbliżej Ziemi)",
        "apsis_apogee": "Apogeum (najdalej od Ziemi)",
        "dist_near_perigee": "Blisko perygeum",
        "dist_near_apogee": "Blisko apogeum",
        "dist_average": "Odległość zbliżona do średniej",
        "dist_short_perigee": "bl. perygeum",
        "dist_short_apogee": "bl. apogeum",
        "dist_short_avg": "średnia",
        "obs_new": "Idealne ciemne niebo dla Drogi Mlecznej, mgławic i słabych gwiazd.",
        "obs_cres": "Dobre warunki na światło popielate i ujęcia nad horyzontem o zmierzchu/świcie.",
        "obs_quarter": "Najlepszy czas na kratery i góry przy terminatorze (długie, wyraźne cienie).",
        "obs_gibbous": "Silna łuna rozjaśnia niebo; świetny cel dla samego Księżyca i szerokich kadrów.",
        "obs_full": "Maksymalna jasność tła (trudne obiekty DSO); efektowne wschody i zachody nad horyzontem.",
        "cycle_title": "Postęp cyklu synodycznego",
        "cycle_short": ("Nów", "1K", "Pełnia", "3K", "Nów"),
        "rel_now": "teraz",
        "rel_in": "za {d:.1f} d",
        "weekdays": ("Pn", "Wt", "Śr", "Cz", "Pt", "Sb", "Nd"),
        "months": (
            "Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec",
            "Lipiec", "Sierpień", "Wrzesień", "Październik", "Listopad", "Grudzień",
        ),
        "err_bad_date": "Podaj poprawną datę (RRRR-MM-DD, lata 1800–2200) i godzinę (GG:MM).",
        "status_ready": "Gotowy • Tryb offline • Strzałki ←/→ zmieniają dzień, Esc zamyka okno",
        "status_copied": "Skopiowano raport faz Księżyca do schowka.",
        "status_jumped": "Przeniesiono do: {label} ({ts})",
        "rep_header": "SAKS Beta — Raport faz Księżyca",
    },
    "en": {
        "title": "SAKS Beta — Moon Phases",
        "subtitle": "Shaded disc view, orbital parameters, principal phases, and observing calendar (offline)",
        "btn_close": "Close",
        "btn_apply": "Apply",
        "btn_now": "Now",
        "btn_copy": "Copy Report",
        "lbl_date": "Date:",
        "lbl_time": "Time:",
        "tz_utc": "UTC",
        "tz_local": "Local",
        "lbl_hemi": "Hemisphere:",
        "hemi_n": "N (North)",
        "hemi_s": "S (South)",
        "hemi_note_n": "Northern Hemisphere view (waxing side lit on the right)",
        "hemi_note_s": "Southern Hemisphere view (waxing side lit on the left)",
        "sec_params": "Current Parameters",
        "sec_phases": "Upcoming Principal Phases & Apsides (click to jump)",
        "sec_calendar": "Monthly Phase Calendar",
        "lbl_illumination": "Disc illumination",
        "lbl_age": "Synodic age",
        "lbl_elongation": "Elongation",
        "lbl_distance": "Distance",
        "lbl_diameter": "Angular diameter",
        "lbl_ecl_lon": "Ecliptic longitude",
        "lbl_obs": "Observing conditions",
        "unit_days": "d",
        "phase_new": "New Moon",
        "phase_wax_cres": "Waxing Crescent",
        "phase_first_q": "First Quarter",
        "phase_wax_gib": "Waxing Gibbous",
        "phase_full": "Full Moon",
        "phase_wan_gib": "Waning Gibbous",
        "phase_last_q": "Last Quarter",
        "phase_wan_cres": "Waning Crescent",
        "tag_supermoon": "Supermoon",
        "tag_micromoon": "Micromoon",
        "apsis_perigee": "Perigee (closest to Earth)",
        "apsis_apogee": "Apogee (farthest from Earth)",
        "dist_near_perigee": "Near perigee",
        "dist_near_apogee": "Near apogee",
        "dist_average": "Near mean distance",
        "dist_short_perigee": "near perigee",
        "dist_short_apogee": "near apogee",
        "dist_short_avg": "average",
        "obs_new": "Ideal dark sky for the Milky Way, nebulae, and faint deep-sky targets.",
        "obs_cres": "Great for earthshine photos and twilight scenes near the horizon.",
        "obs_quarter": "Best time for craters and mountains along the terminator (crisp shadows).",
        "obs_gibbous": "Bright moonlit sky; strong target for lunar shots and wide landscapes.",
        "obs_full": "Brightest background (challenging DSOs); great for dramatic moonrise framing.",
        "cycle_title": "Synodic Cycle Progress",
        "cycle_short": ("New", "1Q", "Full", "3Q", "New"),
        "rel_now": "now",
        "rel_in": "in {d:.1f} d",
        "weekdays": ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"),
        "months": (
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December",
        ),
        "err_bad_date": "Enter a valid date (YYYY-MM-DD, years 1800–2200) and time (HH:MM).",
        "status_ready": "Ready • Offline mode • Use ←/→ arrows to step days, Esc to close",
        "status_copied": "Moon phase report copied to clipboard.",
        "status_jumped": "Jumped to: {label} ({ts})",
        "rep_header": "SAKS Beta — Moon Phases Report",
    },
}


def _resolve_lang(explicit_lang=None):
    """
    [PL] Ustala język interfejsu z argumentu funkcji, CLI (--lang) lub zmiennej SAKS_LANG.
    [EN] Resolves UI language from function argument, CLI (--lang), or SAKS_LANG env variable.
    """
    if explicit_lang in ("pl", "en"):
        return explicit_lang

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", default=None)
    args, _ = parser.parse_known_args()

    candidate = (args.lang or os.environ.get("SAKS_LANG") or "pl").strip().lower()
    return "en" if candidate.startswith("en") else "pl"


def _verify_session(parent=None):
    """
    [PL] Strażnik sesji: sprawdza obecność SAKS_SESSION_KEY i pyta o uruchomienie login.py.
    [EN] Session guard: checks for SAKS_SESSION_KEY and prompts to launch login.py.
    """
    if os.environ.get("SAKS_SESSION_KEY", "").strip():
        return True

    from tkinter import messagebox

    temp_root = None
    if parent is None:
        temp_root = tk.Tk()
        temp_root.withdraw()

    try:
        launch_login = messagebox.askyesno(
            "SAKS Beta — Login",
            "Wymagany jest login (login.py). Czy uruchomić teraz?\n\n"
            "Login (login.py) is required. Launch now?",
            parent=parent or temp_root,
        )
        if launch_login:
            login_candidates = [BASE_DIR / "login.py", _SCRIPT_DIR / "login.py"]
            login_script = next((p for p in login_candidates if p.is_file()), None)
            if login_script is not None:
                subprocess.Popen(
                    [sys.executable, str(login_script)],
                    cwd=str(login_script.parent),
                ) # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta — Login",
                    "Nie znaleziono pliku login.py.\nlogin.py file not found.",
                    parent=parent or temp_root,
                )
    finally:
        if temp_root is not None:
            temp_root.destroy()

    return False


# --- Obliczenia astronomiczne (Meeus) / Astronomical calculations (Meeus) ---


def _datetime_to_jd(dt: datetime) -> float:
    """[PL] Zamienia obiekt datetime (UTC) na dzień juliański JD. / [EN] Converts UTC datetime to Julian Date."""
    if dt.tzinfo is None:
        dt_utc = dt.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt.astimezone(timezone.utc)

    year = dt_utc.year
    month = dt_utc.month
    day = dt_utc.day + (
        dt_utc.hour
        + (dt_utc.minute + (dt_utc.second + dt_utc.microsecond / 1_000_000.0) / 60.0) / 60.0
    ) / 24.0
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + a // 4
    return (
        math.floor(365.25 * (year + 4716))
        + math.floor(30.6001 * (month + 1))
        + day
        + b
        - 1524.5
    )


def _jd_to_datetime(jd: float) -> datetime:
    """[PL] Zamienia dzień juliański JD na datetime (UTC). / [EN] Converts Julian Date to UTC datetime."""
    jd_adj = jd + 0.5
    z = math.floor(jd_adj)
    f = jd_adj - z
    if z < 2299161:
        a = z
    else:
        alpha = math.floor((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - math.floor(alpha / 4)
    b = a + 1524
    c = math.floor((b - 122.1) / 365.25)
    d = math.floor(365.25 * c)
    e = math.floor((b - d) / 30.6001)
    day_float = b - d - math.floor(30.6001 * e) + f
    day = int(math.floor(day_float))
    frac = day_float - day
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    total_seconds = round(frac * 86400.0)
    return datetime(year, month, day, tzinfo=timezone.utc) + timedelta(seconds=total_seconds)


def _angle_diff_deg(a: float, b: float) -> float:
    """[PL] Różnica kątów (a - b) zawinięta do przedziału [-180, 180). / [EN] Signed angle difference in [-180, 180)."""
    return ((a - b + 180.0) % 360.0) - 180.0


def _lunar_state(jd: float) -> dict:
    """
    [PL] Oblicza pozycję Słońca i Księżyca (uproszczone szeregi Jeana Meeusa, rozdz. 25, 47, 48).
    [EN] Computes Sun and Moon positions using Jean Meeus series (Ch. 25, 47, 48).
    """
    t = (jd - 2451545.0) / 36525.0
    t2 = t * t
    t3 = t2 * t
    t4 = t3 * t

    # Słońce / Sun
    ms_deg = (357.5291092 + 35999.0502909 * t - 0.0001536 * t2 + t3 / 24490000.0) % 360.0
    l0_deg = (280.46646 + 36000.76983 * t + 0.0003032 * t2) % 360.0
    ms_rad = math.radians(ms_deg)
    sun_eq = (
        (1.914602 - 0.004817 * t - 0.000014 * t2) * math.sin(ms_rad)
        + (0.019993 - 0.000101 * t) * math.sin(2.0 * ms_rad)
        + 0.000289 * math.sin(3.0 * ms_rad)
    )
    sun_lon = (l0_deg + sun_eq) % 360.0

    # Księżyc / Moon
    lp_deg = (218.3164477 + 481267.88123421 * t - 0.0015786 * t2 + t3 / 538841.0 - t4 / 65194000.0) % 360.0
    d_deg = (297.8501921 + 445267.1114034 * t - 0.0018819 * t2 + t3 / 545868.0 - t4 / 113065000.0) % 360.0
    mp_deg = (134.9633964 + 477198.8675055 * t + 0.0087414 * t2 + t3 / 69699.0 - t4 / 14712000.0) % 360.0
    f_deg = (93.2720950 + 483202.0175233 * t - 0.0036539 * t2 - t3 / 3526000.0 + t4 / 863310000.0) % 360.0

    e_corr = 1.0 - 0.002516 * t - 0.0000074 * t2
    dr = math.radians(d_deg)
    mr = math.radians(mp_deg)
    fr = math.radians(f_deg)

    sigma_l = (
        6288774.0 * math.sin(mr)
        + 1274027.0 * math.sin(2.0 * dr - mr)
        + 658314.0 * math.sin(2.0 * dr)
        + 213618.0 * math.sin(2.0 * mr)
        - 185116.0 * e_corr * math.sin(ms_rad)
        - 114332.0 * math.sin(2.0 * fr)
        + 58793.0 * math.sin(2.0 * dr - 2.0 * mr)
        + 57066.0 * e_corr * math.sin(2.0 * dr - ms_rad - mr)
        + 53322.0 * math.sin(2.0 * dr + mr)
        + 45758.0 * e_corr * math.sin(2.0 * dr - ms_rad)
        - 40923.0 * e_corr * math.sin(ms_rad - mr)
        - 34720.0 * math.sin(dr)
        - 30383.0 * e_corr * math.sin(ms_rad + mr)
        + 15327.0 * math.sin(2.0 * dr - 2.0 * fr)
        - 12528.0 * math.sin(mr + 2.0 * fr)
        + 10980.0 * math.sin(mr - 2.0 * fr)
        + 10675.0 * math.sin(4.0 * dr - mr)
        + 10034.0 * math.sin(3.0 * mr)
        + 8548.0 * math.sin(4.0 * dr - 2.0 * mr)
        - 7888.0 * e_corr * math.sin(2.0 * dr + ms_rad - mr)
        - 6766.0 * e_corr * math.sin(2.0 * dr + ms_rad)
        - 5163.0 * math.sin(dr - mr)
        + 4987.0 * e_corr * math.sin(dr + ms_rad)
        + 4036.0 * e_corr * math.sin(2.0 * dr - ms_rad + mr)
    )
    moon_lon = (lp_deg + sigma_l / 1_000_000.0) % 360.0

    sigma_r = (
        -20905355.0 * math.cos(mr)
        - 3699111.0 * math.cos(2.0 * dr - mr)
        - 2955968.0 * math.cos(2.0 * dr)
        - 569925.0 * math.cos(2.0 * mr)
        + 48888.0 * e_corr * math.cos(ms_rad)
        - 3149.0 * math.cos(2.0 * fr)
        + 246158.0 * math.cos(2.0 * dr - 2.0 * mr)
        - 152138.0 * e_corr * math.cos(2.0 * dr - ms_rad - mr)
        - 170733.0 * math.cos(2.0 * dr + mr)
        - 204586.0 * e_corr * math.cos(2.0 * dr - ms_rad)
        - 129620.0 * e_corr * math.cos(ms_rad - mr)
        + 108743.0 * math.cos(dr)
        + 104755.0 * e_corr * math.cos(ms_rad + mr)
        + 79661.0 * math.cos(mr - 2.0 * fr)
    )
    distance_km = 385000.56 + sigma_r / 1000.0

    elongation = (moon_lon - sun_lon) % 360.0
    illumination = 0.5 * (1.0 - math.cos(math.radians(elongation)))
    ang_diam_arcmin = 2.0 * math.degrees(math.asin(min(1.0, MOON_MEAN_RADIUS_KM / distance_km))) * 60.0

    return {
        "jd": jd,
        "sun_lon": sun_lon,
        "moon_lon": moon_lon,
        "elongation": elongation,
        "illumination": illumination,
        "distance_km": distance_km,
        "ang_diam_arcmin": ang_diam_arcmin,
    }


def _mean_phase_jd(k: float) -> float:
    """[PL] Średni moment fazy Księżyca (Meeus rozdz. 49). / [EN] Mean phase JDE (Meeus Ch. 49)."""
    t = k / 1236.85
    return (
        2451550.09766
        + SYNODIC_MONTH * k
        + 0.00015437 * t * t
        - 0.000000150 * t * t * t
        + 0.00000000073 * t * t * t * t
    )


def _find_exact_phase_jd(k_int: int, phase_frac: float) -> float:
    """
    [PL] Wyznacza dokładny moment fazy (bisekcja elongacji względem modelu _lunar_state).
    [EN] Finds exact phase instant by bisecting elongation against _lunar_state.
    """
    target_deg = (phase_frac * 360.0) % 360.0
    center = _mean_phase_jd(k_int + phase_frac)
    lo = center - 1.1
    hi = center + 1.1

    f_lo = _angle_diff_deg(_lunar_state(lo)["elongation"], target_deg)
    for _ in range(24):
        mid = 0.5 * (lo + hi)
        f_mid = _angle_diff_deg(_lunar_state(mid)["elongation"], target_deg)
        if f_mid == 0.0:
            return mid
        if (f_lo < 0.0 and f_mid < 0.0) or (f_lo > 0.0 and f_mid > 0.0):
            lo = mid
            f_lo = f_mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _find_synodic_bounds(jd: float) -> tuple[float, float]:
    """[PL] Zwraca JD poprzedniego i następnego nowiu. / [EN] Returns JD of previous and next New Moon."""
    approx_k = round((jd - 2451550.09766) / SYNODIC_MONTH)
    new_moons = sorted(_find_exact_phase_jd(approx_k + offset, 0.0) for offset in (-1, 0, 1))
    prev_nm = max((nm for nm in new_moons if nm <= jd + 1e-6), default=new_moons[0])
    next_nm = min((nm for nm in new_moons if nm > prev_nm + 10.0), default=new_moons[-1])
    return prev_nm, next_nm


def _upcoming_phases(jd: float) -> list[tuple[str, float]]:
    """[PL] Zwraca najbliższe wystąpienia czterech głównych faz. / [EN] Returns upcoming four principal phases."""
    approx_k = round((jd - 2451550.09766) / SYNODIC_MONTH)
    tol = 2.0 / 1440.0
    defs = (
        ("phase_new", 0.0),
        ("phase_first_q", 0.25),
        ("phase_full", 0.5),
        ("phase_last_q", 0.75),
    )
    results = []
    for key, frac in defs:
        candidates = [_find_exact_phase_jd(approx_k + off, frac) for off in (-1, 0, 1, 2)]
        chosen = min(c for c in candidates if c >= jd - tol)
        results.append((key, chosen))
    results.sort(key=lambda item: item[1])
    return results


def _find_next_apsis(jd: float, find_min: bool) -> tuple[float, float]:
    """
    [PL] Wyszukuje najbliższe perygeum (find_min=True) lub apogeum (find_min=False).
    [EN] Finds the next perigee (find_min=True) or apogee (find_min=False).
    """
    step = 0.5
    tol = 5.0 / 1440.0
    sign = 1.0 if find_min else -1.0
    phi = (math.sqrt(5.0) - 1.0) / 2.0

    def _val(t_jd: float) -> float:
        return sign * _lunar_state(t_jd)["distance_km"]

    n_steps = 124
    times = [jd - 1.0 + i * step for i in range(n_steps + 1)]
    vals = [_val(t) for t in times]

    for i in range(1, n_steps):
        if vals[i] <= vals[i - 1] and vals[i] <= vals[i + 1]:
            a, b = times[i - 1], times[i + 1]
            c = b - phi * (b - a)
            d = a + phi * (b - a)
            fc, fd = _val(c), _val(d)
            for _ in range(22):
                if fc < fd:
                    b, d, fd = d, c, fc
                    c = b - phi * (b - a)
                    fc = _val(c)
                else:
                    a, c, fc = c, d, fd
                    d = a + phi * (b - a)
                    fd = _val(d)
            t_ext = 0.5 * (a + b)
            if t_ext >= jd - tol:
                return t_ext, _lunar_state(t_ext)["distance_km"]

    fallback_jd = jd + 14.0
    return fallback_jd, _lunar_state(fallback_jd)["distance_km"]


def _phase_key_and_obs(elongation: float) -> tuple[str, str]:
    """[PL] Zwraca klucz nazwy fazy oraz wskazówki obserwacyjnej. / [EN] Returns phase name and observing note keys."""
    psi = elongation % 360.0
    if psi < 6.0 or psi >= 354.0:
        return "phase_new", "obs_new"
    if psi < 84.0:
        return "phase_wax_cres", "obs_cres"
    if psi < 96.0:
        return "phase_first_q", "obs_quarter"
    if psi < 174.0:
        return "phase_wax_gib", "obs_gibbous"
    if psi < 186.0:
        return "phase_full", "obs_full"
    if psi < 264.0:
        return "phase_wan_gib", "obs_gibbous"
    if psi < 276.0:
        return "phase_last_q", "obs_quarter"
    return "phase_wan_cres", "obs_cres"


def _render_moon_photo(size: int, elongation_deg: float, south_hemisphere: bool = False) -> tk.PhotoImage:
    """
    [PL] Renderuje wygładzoną tarczę Księżyca z terminatorem 3D, morzami i światłem popielatym.
    [EN] Renders a smooth shaded Moon disc with 3D terminator, maria, and earthshine.
    """
    bg_r, bg_g, bg_b = 13, 17, 23  # #0d1117
    psi_rad = math.radians(elongation_deg)
    sx = math.sin(psi_rad) * (-1.0 if south_hemisphere else 1.0)
    sz = -math.cos(psi_rad)

    radius = size * 0.45
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    edge_w = 1.6 / radius

    earthshine = 0.11 + 0.065 * max(0.0, math.cos(psi_rad))
    cos_sin_maria = [
        (mx, my, rx, ry, math.cos(ang), math.sin(ang), depth)
        for mx, my, rx, ry, ang, depth in MARIA_REGIONS
    ]

    row_strings = []
    for py in range(size):
        ny = (py - cy) / radius
        ny2 = ny * ny
        cols = []
        for px in range(size):
            nx = (px - cx) / radius
            r2 = nx * nx + ny2
            if r2 > (1.0 + edge_w) ** 2:
                cols.append("#0d1117")
                continue

            dist = math.sqrt(r2)
            tx = -nx if south_hemisphere else nx
            ty = -ny if south_hemisphere else ny

            if dist > 1.0:
                nz = 0.0
            else:
                nz = math.sqrt(max(0.0, 1.0 - r2))

            albedo = 0.90 + 0.045 * math.sin(tx * 9.0 + ty * 4.0) * math.cos(ty * 8.0 - tx * 3.0)
            albedo += 0.025 * math.sin(tx * 21.0 - ty * 17.0)
            for mx, my, rx, ry, ca, sa, depth in cos_sin_maria:
                dx = tx - mx
                dy = ty - my
                xr = dx * ca + dy * sa
                yr = -dx * sa + dy * ca
                d2 = (xr / rx) ** 2 + (yr / ry) ** 2
                if d2 < 2.3:
                    albedo -= depth * math.exp(-d2 * 1.45)

            tdx = tx + 0.14
            tdy = ty - 0.68
            td2 = tdx * tdx + tdy * tdy
            if td2 < 0.04:
                albedo += 0.10 * math.exp(-td2 / 0.008)

            albedo = max(0.45, min(1.05, albedo))

            dot = nx * sx + nz * sz
            if dot > 0.0:
                lit = (dot ** 0.72) * (0.94 + 0.06 * nz)
                r = int((239.0 * lit + 26.0 * earthshine * (1.0 - lit)) * albedo)
                g = int((235.0 * lit + 36.0 * earthshine * (1.0 - lit)) * albedo)
                b = int((220.0 * lit + 52.0 * earthshine * (1.0 - lit)) * albedo)
            else:
                es = earthshine * (0.86 + 0.14 * nz) * albedo
                r = int(17.0 + 185.0 * es)
                g = int(23.0 + 205.0 * es)
                b = int(34.0 + 235.0 * es)

            if dist > 1.0 - edge_w:
                alpha = max(0.0, min(1.0, (1.0 + edge_w - dist) / (2.0 * edge_w)))
                r = int(bg_r + (r - bg_r) * alpha)
                g = int(bg_g + (g - bg_g) * alpha)
                b = int(bg_b + (b - bg_b) * alpha)

            r = 0 if r < 0 else (255 if r > 255 else r)
            g = 0 if g < 0 else (255 if g > 255 else g)
            b = 0 if b < 0 else (255 if b > 255 else b)
            cols.append(f"#{r:02x}{g:02x}{b:02x}")
        row_strings.append("{" + " ".join(cols) + "}")

    photo = tk.PhotoImage(width=size, height=size)
    photo.put(" ".join(row_strings))
    return photo


class MoonPhasesApp:
    """
    [PL] Główne okno modułu Fazy Księżyca w SAKS Beta.
    [EN] Main window class for the Moon Phases module in SAKS Beta.
    """

    def __init__(self, root: tk.Tk | tk.Toplevel, lang: str = "pl"):
        """[PL] Inicjalizuje stan i buduje interfejs. / [EN] Initializes state and builds UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"

        now_utc = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        self.current_dt = now_utc
        self.use_local_tz = False
        self.south_hemisphere = False

        self._moon_photo = None
        self._star_positions = self._generate_stars(296, 270)
        self._cal_hitboxes: list[tuple[int, int, int, int, int]] = []
        self._upcoming_phase_rows: list[tuple[tk.Frame, tk.Label, tk.Label, tk.Label]] = []
        self._apsis_rows: list[tuple[tk.Frame, tk.Frame, tk.Label, tk.Label, tk.Label]] = []
        self._report_text = ""

        self.var_date = tk.StringVar(value="")
        self.var_time = tk.StringVar(value="")
        self.var_status = tk.StringVar(value="")
        self.var_param_vals: dict[str, tk.StringVar] = {
            k: tk.StringVar(value="—")
            for k in (
                "illumination", "age", "elongation", "distance",
                "diameter", "ecl_lon", "obs",
            )
        }

        self._configure_window()
        self._build_ui()
        self._sync_inputs_from_dt()
        self._refresh_all()
        self._set_status(self._t("status_ready"), FG_MUTED)

    def _t(self, key: str) -> str:
        """[PL] Zwraca etykietę z aktywnego słownika języka. / [EN] Returns label for active language."""
        return UI_TEXTS[self.lang][key]

    @staticmethod
    def _generate_stars(width: int, height: int) -> list[tuple[int, int, int, str]]:
        """[PL] Generuje deterministyczne tło gwiazdowe. / [EN] Generates deterministic background stars."""
        rng = random.Random(202612)
        stars = []
        colors = ("#475569", "#64748b", "#94a3b8", "#cbd5e1", "#e2e8f0")
        for _ in range(56):
            x = rng.randint(6, width - 6)
            y = rng.randint(6, height - 6)
            if (x - width / 2) ** 2 + (y - height / 2) ** 2 < 112 ** 2:
                continue
            r = 2 if rng.random() > 0.86 else 1
            stars.append((x, y, r, rng.choice(colors)))
        return stars

    def _configure_window(self) -> None:
        """[PL] Konfiguruje rozmiar, kolor tła i skróty klawiszowe. / [EN] Configures window geometry and keybindings."""
        self.root.title(self._t("title"))
        self.root.configure(bg=BG_MAIN)
        self.root.geometry("1000x680")
        self.root.minsize(920, 610)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)
        self.root.bind("<Escape>", lambda _e: self.root.destroy())
        self.root.bind("<Left>", lambda _e: self._on_arrow_step(-1))
        self.root.bind("<Right>", lambda _e: self._on_arrow_step(1))

    def _on_arrow_step(self, days: int) -> None:
        if isinstance(self.root.focus_get(), tk.Entry):
            return
        self._step_days(days)

    def _build_ui(self) -> None:
        """[PL] Buduje nagłówek, pasek sterowania, stopkę i kompaktowy układ 2-kolumnowy. / [EN] Builds header, controls, footer, and compact 2-column layout."""
        # Nagłówek / Header
        header = tk.Frame(self.root, bg=BG_MAIN)
        header.pack(side="top", fill="x", padx=20, pady=(8, 4))

        title_box = tk.Frame(header, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_title = tk.Label(
            title_box, text=self._t("title"), font=("Segoe UI", 13, "bold"),
            fg=ACCENT, bg=BG_MAIN, anchor="w",
        )
        self.lbl_title.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box, text=self._t("subtitle"), font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w",
        )
        self.lbl_subtitle.pack(fill="x")

        hdr_btns = tk.Frame(header, bg=BG_MAIN)
        hdr_btns.pack(side="right")

        self.btn_lang = tk.Button(
            hdr_btns, text="EN" if self.lang == "pl" else "PL",
            font=("Segoe UI", 9, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            relief="flat", padx=10, pady=3, cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left", padx=(0, 8))

        self.btn_close = tk.Button(
            hdr_btns, text=self._t("btn_close"),
            font=("Segoe UI", 9, "bold"), fg="#ffffff", bg=BTN_RED,
            activebackground="#b91c1c", activeforeground="#ffffff",
            relief="flat", padx=12, pady=3, cursor="hand2",
            command=self.root.destroy,
        )
        self.btn_close.pack(side="left")

        # Pasek sterowania datą, czasem i półkulą / Date, time & hemisphere bar
        ctrl_card = tk.Frame(
            self.root, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        ctrl_card.pack(side="top", fill="x", padx=20, pady=(0, 6))

        ctrl_row = tk.Frame(ctrl_card, bg=BG_CARD)
        ctrl_row.pack(fill="x", padx=12, pady=5)

        self.lbl_date = tk.Label(
            ctrl_row, text=self._t("lbl_date"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_date.pack(side="left", padx=(0, 4))

        self.ent_date = tk.Entry(
            ctrl_row, textvariable=self.var_date, font=("Consolas", 9),
            width=11, fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT,
            highlightbackground=BORDER_COLOR, highlightthickness=1, relief="flat",
            justify="center",
        )
        self.ent_date.pack(side="left", ipady=2, padx=(0, 8))
        self.ent_date.bind("<Return>", lambda _e: self._apply_datetime_input())

        self.lbl_time = tk.Label(
            ctrl_row, text=self._t("lbl_time"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_time.pack(side="left", padx=(0, 4))

        self.ent_time = tk.Entry(
            ctrl_row, textvariable=self.var_time, font=("Consolas", 9),
            width=6, fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT,
            highlightbackground=BORDER_COLOR, highlightthickness=1, relief="flat",
            justify="center",
        )
        self.ent_time.pack(side="left", ipady=2, padx=(0, 6))
        self.ent_time.bind("<Return>", lambda _e: self._apply_datetime_input())

        self.btn_tz = tk.Button(
            ctrl_row, text=self._t("tz_utc"), font=("Consolas", 8, "bold"),
            fg=ACCENT, bg=BG_PANEL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=ACCENT, relief="flat", padx=8, pady=2, cursor="hand2",
            command=self._toggle_timezone,
        )
        self.btn_tz.pack(side="left", padx=(0, 6))

        self.btn_apply = tk.Button(
            ctrl_row, text=self._t("btn_apply"), font=("Segoe UI", 8, "bold"),
            fg=BG_MAIN, bg=ACCENT, activebackground="#7dd3fc", activeforeground=BG_MAIN,
            relief="flat", padx=10, pady=2, cursor="hand2",
            command=self._apply_datetime_input,
        )
        self.btn_apply.pack(side="left", padx=(0, 10))

        for label, delta in (("◀ -7d", -7), ("◀ -1d", -1)):
            tk.Button(
                ctrl_row, text=label, font=("Consolas", 8, "bold"),
                fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
                activeforeground=FG_TEXT, relief="flat", padx=7, pady=2, cursor="hand2",
                command=lambda d=delta: self._step_days(d),
            ).pack(side="left", padx=2)

        self.btn_now = tk.Button(
            ctrl_row, text=self._t("btn_now"), font=("Segoe UI", 8, "bold"),
            fg="#ffffff", bg=BTN_GREEN, activebackground="#15803d",
            activeforeground="#ffffff", relief="flat", padx=10, pady=2, cursor="hand2",
            command=self._jump_now,
        )
        self.btn_now.pack(side="left", padx=2)

        for label, delta in (("+1d ▶", 1), ("+7d ▶", 7)):
            tk.Button(
                ctrl_row, text=label, font=("Consolas", 8, "bold"),
                fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
                activeforeground=FG_TEXT, relief="flat", padx=7, pady=2, cursor="hand2",
                command=lambda d=delta: self._step_days(d),
            ).pack(side="left", padx=2)

        self.btn_hemi = tk.Button(
            ctrl_row, text=self._t("hemi_n"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=ACCENT,
            activeforeground=BG_MAIN, relief="flat", padx=10, pady=2, cursor="hand2",
            command=self._toggle_hemisphere,
        )
        self.btn_hemi.pack(side="right")

        self.lbl_hemi = tk.Label(
            ctrl_row, text=self._t("lbl_hemi"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_hemi.pack(side="right", padx=(0, 6))

        # Stopka pakowana PRZED main_frame, żeby nigdy się nie spłaszczała!
        footer = tk.Frame(self.root, bg=BG_MAIN)
        footer.pack(side="bottom", fill="x", padx=20, pady=(0, 8))

        self.btn_copy = tk.Button(
            footer, text=self._t("btn_copy"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=12, pady=4,
            cursor="hand2", command=self._copy_report,
        )
        self.btn_copy.pack(side="right", padx=(10, 0))

        self.lbl_status = tk.Label(
            footer, textvariable=self.var_status, font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        # Główny obszar dwukolumnowy / Main two-column layout
        main_frame = tk.Frame(self.root, bg=BG_MAIN)
        main_frame.pack(fill="both", expand=True, padx=20, pady=(0, 6))

        # --- Lewa kolumna: tarcza Księżyca + pasek cyklu ---
        left_card = tk.Frame(
            main_frame, bg=BG_CARD, highlightbackground=BORDER_COLOR,
            highlightthickness=1, width=320,
        )
        left_card.pack(side="left", fill="y", padx=(0, 10))
        left_card.pack_propagate(False)

        self.moon_canvas = tk.Canvas(
            left_card, width=296, height=270, bg=BG_PANEL,
            highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.moon_canvas.pack(padx=11, pady=(10, 8))

        self.lbl_phase_name = tk.Label(
            left_card, text="—", font=("Segoe UI", 14, "bold"),
            fg=ACCENT, bg=BG_CARD,
        )
        self.lbl_phase_name.pack(fill="x", padx=12)

        self.lbl_phase_sub = tk.Label(
            left_card, text="—", font=("Consolas", 10, "bold"),
            fg=FG_TEXT, bg=BG_CARD,
        )
        self.lbl_phase_sub.pack(fill="x", padx=12, pady=(2, 2))

        self.lbl_hemi_note = tk.Label(
            left_card, text=self._t("hemi_note_n"), font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_CARD, wraplength=290, justify="center",
        )
        self.lbl_hemi_note.pack(fill="x", padx=12, pady=(2, 8))

        tk.Frame(left_card, bg=BORDER_COLOR, height=1).pack(fill="x", padx=12, pady=(0, 8))

        self.lbl_cycle_title = tk.Label(
            left_card, text=self._t("cycle_title"), font=("Segoe UI", 8, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_cycle_title.pack(fill="x", padx=14, pady=(0, 4))

        self.cycle_canvas = tk.Canvas(
            left_card, width=296, height=60, bg=BG_CARD, highlightthickness=0,
        )
        self.cycle_canvas.pack(padx=11, pady=(0, 10))

        # --- Prawa kolumna: parametry (2x3) + fazy/apsidy + kalendarz ---
        right_col = tk.Frame(main_frame, bg=BG_MAIN)
        right_col.pack(side="left", fill="both", expand=True)

        # Karta 1: Kompaktowa siatka 2x3 bieżących parametrów
        params_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        params_card.pack(side="top", fill="x", pady=(0, 6))

        self.lbl_sec_params = tk.Label(
            params_card, text=self._t("sec_params"), font=("Segoe UI", 9, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_params.pack(fill="x", padx=12, pady=(5, 2))

        grid_box = tk.Frame(params_card, bg=BG_CARD)
        grid_box.pack(fill="x", padx=10, pady=(0, 4))
        for col_idx in range(3):
            grid_box.columnconfigure(col_idx, weight=1, uniform="params")

        self.param_key_labels: dict[str, tk.Label] = {}
        triples = (
            ("illumination", "lbl_illumination", 0, 0),
            ("age", "lbl_age", 0, 1),
            ("elongation", "lbl_elongation", 0, 2),
            ("distance", "lbl_distance", 1, 0),
            ("diameter", "lbl_diameter", 1, 1),
            ("ecl_lon", "lbl_ecl_lon", 1, 2),
        )
        for pid, text_key, r, c in triples:
            cell = tk.Frame(
                grid_box, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
            )
            cell.grid(row=r, column=c, sticky="ew", padx=2, pady=2)
            k_lbl = tk.Label(
                cell, text=self._t(text_key), font=("Segoe UI", 7),
                fg=FG_MUTED, bg=BG_PANEL, anchor="w",
            )
            k_lbl.pack(fill="x", padx=7, pady=(2, 0))
            v_lbl = tk.Label(
                cell, textvariable=self.var_param_vals[pid],
                font=("Consolas", 8, "bold"), fg=FG_TEXT, bg=BG_PANEL, anchor="w",
            )
            v_lbl.pack(fill="x", padx=7, pady=(0, 3))
            self.param_key_labels[pid] = k_lbl

        obs_box = tk.Frame(
            params_card, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        obs_box.pack(fill="x", padx=12, pady=(0, 6))

        self.lbl_obs_key = tk.Label(
            obs_box, text=self._t("lbl_obs") + ":", font=("Segoe UI", 8, "bold"),
            fg=ACCENT, bg=BG_PANEL, anchor="w",
        )
        self.lbl_obs_key.pack(side="left", padx=(7, 5), pady=3)

        self.lbl_obs_val = tk.Label(
            obs_box, textvariable=self.var_param_vals["obs"], font=("Segoe UI", 8),
            fg=FG_TEXT, bg=BG_PANEL, anchor="w", wraplength=470, justify="left",
        )
        self.lbl_obs_val.pack(side="left", fill="x", expand=True, padx=(0, 7), pady=3)

        # Karta 2: Najbliższe główne fazy i apsidy (bez ucinania dat!)
        phases_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        phases_card.pack(side="top", fill="x", pady=(0, 6))

        self.lbl_sec_phases = tk.Label(
            phases_card, text=self._t("sec_phases"), font=("Segoe UI", 9, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_phases.pack(fill="x", padx=12, pady=(5, 2))

        two_lists = tk.Frame(phases_card, bg=BG_CARD)
        two_lists.pack(fill="x", padx=12, pady=(0, 6))
        two_lists.columnconfigure(0, weight=3, uniform="ph")
        two_lists.columnconfigure(1, weight=2, uniform="ph")

        left_list = tk.Frame(two_lists, bg=BG_CARD)
        left_list.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        for _ in range(4):
            row = tk.Frame(
                left_list, bg=BG_PANEL, highlightbackground=BORDER_COLOR,
                highlightthickness=1, cursor="hand2",
            )
            row.pack(fill="x", pady=1)
            row.columnconfigure(0, weight=0, minsize=108)
            row.columnconfigure(1, weight=1)
            row.columnconfigure(2, weight=0)

            l_name = tk.Label(row, text="—", font=("Segoe UI", 8, "bold"), fg=FG_TEXT, bg=BG_PANEL, anchor="w")
            l_name.grid(row=0, column=0, sticky="w", padx=(7, 4), pady=2)

            l_dt = tk.Label(row, text="", font=("Consolas", 8), fg=FG_MUTED, bg=BG_PANEL, anchor="w")
            l_dt.grid(row=0, column=1, sticky="w", padx=2, pady=2)

            l_rel = tk.Label(row, text="", font=("Consolas", 8), fg=ACCENT, bg=BG_PANEL, anchor="e")
            l_rel.grid(row=0, column=2, sticky="e", padx=(4, 7), pady=2)

            self._upcoming_phase_rows.append((row, l_name, l_dt, l_rel))

        right_list = tk.Frame(two_lists, bg=BG_CARD)
        right_list.grid(row=0, column=1, sticky="nsew")

        for _ in range(2):
            row = tk.Frame(
                right_list, bg=BG_PANEL, highlightbackground=BORDER_COLOR,
                highlightthickness=1, cursor="hand2",
            )
            row.pack(fill="x", pady=2)
            top = tk.Frame(row, bg=BG_PANEL)
            top.pack(fill="x", padx=7, pady=(4, 0))
            l_name = tk.Label(top, text="—", font=("Segoe UI", 8, "bold"), fg=FG_TEXT, bg=BG_PANEL, anchor="w")
            l_name.pack(side="left")
            l_rel = tk.Label(top, text="", font=("Consolas", 8), fg=STATUS_INFO, bg=BG_PANEL, anchor="e")
            l_rel.pack(side="right")
            l_dt = tk.Label(row, text="—", font=("Consolas", 8), fg=FG_MUTED, bg=BG_PANEL, anchor="w")
            l_dt.pack(fill="x", padx=7, pady=(1, 4))
            self._apsis_rows.append((row, top, l_name, l_dt, l_rel))

        # Karta 3: Klikalny kalendarz faz w miesiącu (dostaje całą resztę wysokości)
        cal_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        cal_card.pack(side="top", fill="both", expand=True)

        cal_hdr = tk.Frame(cal_card, bg=BG_CARD)
        cal_hdr.pack(side="top", fill="x", padx=12, pady=(5, 2))

        self.lbl_sec_cal = tk.Label(
            cal_hdr, text=self._t("sec_calendar"), font=("Segoe UI", 9, "bold"),
            fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_cal.pack(side="left")

        cal_nav = tk.Frame(cal_hdr, bg=BG_CARD)
        cal_nav.pack(side="right")

        tk.Button(
            cal_nav, text="◀", font=("Consolas", 8, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN, relief="flat",
            padx=7, pady=1, cursor="hand2", command=lambda: self._step_month(-1),
        ).pack(side="left", padx=2)

        self.lbl_cal_month = tk.Label(
            cal_nav, text="—", font=("Segoe UI", 8, "bold"), fg=FG_TEXT,
            bg=BG_CARD, width=16, anchor="center",
        )
        self.lbl_cal_month.pack(side="left", padx=2)

        tk.Button(
            cal_nav, text="▶", font=("Consolas", 8, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN, relief="flat",
            padx=7, pady=1, cursor="hand2", command=lambda: self._step_month(1),
        ).pack(side="left", padx=2)

        self.cal_canvas = tk.Canvas(
            cal_card, bg=BG_PANEL, highlightbackground=BORDER_COLOR,
            highlightthickness=1, height=220, cursor="hand2",
        )
        self.cal_canvas.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self.cal_canvas.bind("<Configure>", lambda _e: self._draw_month_calendar())
        self.cal_canvas.bind("<Button-1>", self._on_calendar_click)

    # --- Obsługa daty, czasu i interakcji / Date, time & interaction handlers ---

    def _display_dt(self, dt_utc: datetime) -> datetime:
        return dt_utc.astimezone() if self.use_local_tz else dt_utc.astimezone(timezone.utc)

    def _tz_tag(self, disp: datetime) -> str:
        """
        [PL] Zwraca krótkie oznaczenie strefy (UTC lub np. UTC+1 / UTC+2) zamiast długich nazw z Windowsa.
        [EN] Returns compact timezone tag (UTC or e.g. UTC+1 / UTC+2) instead of verbose OS strings.
        """
        if not self.use_local_tz:
            return "UTC"
        offset = disp.utcoffset()
        if offset is None:
            return "LOC"
        total_min = int(round(offset.total_seconds() / 60))
        sign = "+" if total_min >= 0 else "-"
        total_min = abs(total_min)
        hh, mm = divmod(total_min, 60)
        return f"UTC{sign}{hh}" if mm == 0 else f"UTC{sign}{hh}:{mm:02d}"

    def _format_dt_short(self, dt_utc: datetime) -> str:
        disp = self._display_dt(dt_utc)
        return f"{disp.strftime('%Y-%m-%d %H:%M')} {self._tz_tag(disp)}"

    def _sync_inputs_from_dt(self) -> None:
        disp = self._display_dt(self.current_dt)
        self.var_date.set(disp.strftime("%Y-%m-%d"))
        self.var_time.set(disp.strftime("%H:%M"))

    def _apply_datetime_input(self) -> None:
        raw_d = self.var_date.get().strip()
        raw_t = self.var_time.get().strip() or "00:00"
        try:
            parsed = datetime.strptime(f"{raw_d} {raw_t}", "%Y-%m-%d %H:%M")
            if not (MIN_YEAR <= parsed.year <= MAX_YEAR):
                raise ValueError("YEAR_OUT_OF_RANGE")
            if self.use_local_tz:
                local_tz = datetime.now().astimezone().tzinfo
                self.current_dt = parsed.replace(tzinfo=local_tz).astimezone(timezone.utc)
            else:
                self.current_dt = parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            self._set_status(self._t("err_bad_date"), STATUS_WARN)
            return

        self._sync_inputs_from_dt()
        self._refresh_all()
        self._set_status(self._t("status_ready"), FG_MUTED)

    def _step_days(self, days: int) -> None:
        target = self.current_dt + timedelta(days=days)
        if not (MIN_YEAR <= target.year <= MAX_YEAR):
            return
        self.current_dt = target
        self._sync_inputs_from_dt()
        self._refresh_all()

    def _step_month(self, delta: int) -> None:
        disp = self._display_dt(self.current_dt)
        year = disp.year
        month = disp.month + delta
        if month < 1:
            month = 12
            year -= 1
        elif month > 12:
            month = 1
            year += 1
        if not (MIN_YEAR <= year <= MAX_YEAR):
            return
        last_day = calendar.monthrange(year, month)[1]
        new_disp = disp.replace(year=year, month=month, day=min(disp.day, last_day))
        self.current_dt = new_disp.astimezone(timezone.utc)
        self._sync_inputs_from_dt()
        self._refresh_all()

    def _jump_now(self) -> None:
        self.current_dt = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        self._sync_inputs_from_dt()
        self._refresh_all()
        self._set_status(self._t("status_ready"), FG_MUTED)

    def _jump_to_jd(self, jd: float, label: str) -> None:
        dt_target = _jd_to_datetime(jd)
        if not (MIN_YEAR <= dt_target.year <= MAX_YEAR):
            return
        self.current_dt = dt_target
        self._sync_inputs_from_dt()
        self._refresh_all()
        self._set_status(
            self._t("status_jumped").format(label=label, ts=self._format_dt_short(dt_target)),
            ACCENT,
        )

    def _toggle_timezone(self) -> None:
        self.use_local_tz = not self.use_local_tz
        self.btn_tz.config(text=self._t("tz_local" if self.use_local_tz else "tz_utc"))
        self._sync_inputs_from_dt()
        self._refresh_all()

    def _toggle_hemisphere(self) -> None:
        self.south_hemisphere = not self.south_hemisphere
        self.btn_hemi.config(text=self._t("hemi_s" if self.south_hemisphere else "hemi_n"))
        self.lbl_hemi_note.config(text=self._t("hemi_note_s" if self.south_hemisphere else "hemi_note_n"))
        self._refresh_all()

    def _set_status(self, message: str, color: str = FG_MUTED) -> None:
        self.lbl_status.config(fg=color)
        self.var_status.set(message)

    def _copy_report(self) -> None:
        if not self._report_text:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self._report_text)
        self.root.update()
        self._set_status(self._t("status_copied"), STATUS_OK)

    # --- Rysowanie i odświeżanie widoku / Rendering & UI refresh ---

    def _refresh_all(self) -> None:
        jd = _datetime_to_jd(self.current_dt)
        state = _lunar_state(jd)
        prev_nm, next_nm = _find_synodic_bounds(jd)
        age = max(0.0, jd - prev_nm)
        cycle_len = max(29.0, next_nm - prev_nm)
        pct_illum = state["illumination"] * 100.0
        dist_km = state["distance_km"]
        psi = state["elongation"]

        phase_key, obs_key = _phase_key_and_obs(psi)
        phase_label = self._t(phase_key)

        special_tag = ""
        if phase_key == "phase_full":
            if dist_km <= SUPERMOON_MAX_KM:
                special_tag = f" • {self._t('tag_supermoon')}"
            elif dist_km >= MICROMOON_MIN_KM:
                special_tag = f" • {self._t('tag_micromoon')}"

        self.lbl_phase_name.config(text=phase_label)
        self.lbl_phase_sub.config(text=f"{pct_illum:.1f}%  •  {age:.1f} {self._t('unit_days')}{special_tag}")

        if dist_km <= PERIGEE_NEAR_KM:
            dist_note = self._t("dist_near_perigee")
            dist_short = self._t("dist_short_perigee")
        elif dist_km >= APOGEE_NEAR_KM:
            dist_note = self._t("dist_near_apogee")
            dist_short = self._t("dist_short_apogee")
        else:
            dist_note = self._t("dist_average")
            dist_short = self._t("dist_short_avg")

        dist_fmt = f"{dist_km:,.0f} km".replace(",", " ")
        self.var_param_vals["illumination"].set(f"{pct_illum:.1f}%")
        self.var_param_vals["age"].set(f"{age:.2f} / {cycle_len:.2f} {self._t('unit_days')}")
        self.var_param_vals["elongation"].set(f"{psi:.1f}°")
        self.var_param_vals["distance"].set(f"{dist_fmt} ({dist_short})")
        self.var_param_vals["diameter"].set(f"{state['ang_diam_arcmin']:.1f}'")
        self.var_param_vals["ecl_lon"].set(f"{state['moon_lon']:.1f}°")
        self.var_param_vals["obs"].set(self._t(obs_key))

        self._draw_moon_disc(psi)
        self._draw_cycle_bar(psi / 360.0)

        upcoming = _upcoming_phases(jd)
        report_lines = [
            self._t("rep_header"),
            f"{self._t('lbl_date')} {self._format_dt_short(self.current_dt)}",
            f"{phase_label}{special_tag} — {pct_illum:.1f}% | {age:.2f} / {cycle_len:.2f} {self._t('unit_days')}",
            f"{self._t('lbl_elongation')}: {psi:.1f}°",
            f"{self._t('lbl_distance')}: {dist_fmt} ({dist_note})",
            f"{self._t('lbl_diameter')}: {state['ang_diam_arcmin']:.1f}'",
            f"{self._t('lbl_ecl_lon')}: {state['moon_lon']:.1f}°",
            f"{self._t('lbl_obs')}: {self._t(obs_key)}",
            "",
        ]

        for idx, (pkey, pjd) in enumerate(upcoming):
            row, l_name, l_dt, l_rel = self._upcoming_phase_rows[idx]
            name_txt = self._t(pkey)
            p_dt = _jd_to_datetime(pjd)
            dt_txt = self._format_dt_short(p_dt)
            delta_d = pjd - jd
            rel_txt = self._t("rel_now") if abs(delta_d) < (10.0 / 1440.0) else self._t("rel_in").format(d=max(0.0, delta_d))
            l_name.config(text=name_txt, fg=STATUS_OK if pkey == "phase_full" else FG_TEXT)
            l_dt.config(text=dt_txt)
            l_rel.config(text=rel_txt)
            self._bind_jump_row((row, l_name, l_dt, l_rel), pjd, name_txt)
            report_lines.append(f"{name_txt}: {dt_txt} ({rel_txt})")

        apsides = (
            ("apsis_perigee", _find_next_apsis(jd, find_min=True)),
            ("apsis_apogee", _find_next_apsis(jd, find_min=False)),
        )
        for idx, (akey, (ajd, adist)) in enumerate(apsides):
            row, top, l_name, l_dt, l_rel = self._apsis_rows[idx]
            a_lbl = self._t(akey)
            short_name = a_lbl.split(" (")[0]
            a_dt = _jd_to_datetime(ajd)
            dt_txt = self._format_dt_short(a_dt)
            dist_txt = f"{adist:,.0f} km".replace(",", " ")
            delta_d = ajd - jd
            rel_txt = self._t("rel_now") if abs(delta_d) < (15.0 / 1440.0) else self._t("rel_in").format(d=max(0.0, delta_d))
            l_name.config(text=f"{short_name}  •  {dist_txt}")
            l_rel.config(text=rel_txt)
            l_dt.config(text=dt_txt)
            self._bind_jump_row((row, top, l_name, l_dt, l_rel), ajd, a_lbl)
            report_lines.append(f"{a_lbl}: {dt_txt} — {dist_txt} ({rel_txt})")

        self._report_text = "\n".join(report_lines)
        self._draw_month_calendar()

    def _bind_jump_row(self, widgets: tuple[tk.Widget, ...], target_jd: float, label_txt: str) -> None:
        handler = lambda _e, j=target_jd, lb=label_txt: self._jump_to_jd(j, lb)

        def _enter(_e):
            for widget in widgets:
                widget.config(bg=MOON_HIGHLIGHT)

        def _leave(_e):
            for widget in widgets:
                widget.config(bg=BG_PANEL)

        for widget in widgets:
            widget.bind("<Button-1>", handler)
            widget.bind("<Enter>", _enter)
            widget.bind("<Leave>", _leave)

    def _draw_moon_disc(self, elongation_deg: float) -> None:
        """[PL] Rysuje tło gwiazdowe i wygenerowaną tarczę Księżyca. / [EN] Draws starfield and rendered Moon disc."""
        c = self.moon_canvas
        c.delete("all")
        w, h = 296, 270
        cx, cy = w // 2, h // 2

        for sx, sy, sr, scol in self._star_positions:
            c.create_oval(sx - sr, sy - sr, sx + sr, sy + sr, fill=scol, outline="")

        c.create_oval(cx - 115, cy - 115, cx + 115, cy + 115, outline="#1e293b", width=2)

        self._moon_photo = _render_moon_photo(
            size=240,
            elongation_deg=elongation_deg,
            south_hemisphere=self.south_hemisphere,
        )
        c.create_image(cx, cy, image=self._moon_photo, anchor="center")

        top_dir, bot_dir = ("S", "N") if self.south_hemisphere else ("N", "S")
        c.create_text(cx, 12, text=top_dir, fill="#475569", font=("Consolas", 8, "bold"))
        c.create_text(cx, h - 12, text=bot_dir, fill="#475569", font=("Consolas", 8, "bold"))

    def _draw_cycle_bar(self, progress: float) -> None:
        """[PL] Rysuje oś cyklu synodycznego z aktualnym znacznikiem. / [EN] Draws synodic cycle progress bar."""
        c = self.cycle_canvas
        c.delete("all")
        w = 296
        x0, x1 = 18, w - 18
        cy = 24
        span = x1 - x0

        c.create_line(x0, cy, x1, cy, fill=BORDER_COLOR, width=4, capstyle="round")
        px = x0 + max(0.0, min(1.0, progress)) * span
        c.create_line(x0, cy, px, cy, fill=ACCENT, width=4, capstyle="round")

        labels = self._t("cycle_short")
        for i, frac in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
            tx = x0 + frac * span
            self._draw_mini_moon(c, tx, cy, 6, frac * 360.0)
            c.create_text(tx, 46, text=labels[i], fill=FG_MUTED, font=("Segoe UI", 7))

        c.create_polygon(px - 4, 8, px + 4, 8, px, 14, fill=ACCENT, outline="")

    def _draw_mini_moon(self, canvas: tk.Canvas, cx: float, cy: float, r: float, elongation_deg: float) -> None:
        """[PL] Rysuje małą ikonę fazy Księżyca bezpośrednio na Canvas. / [EN] Draws a crisp mini Moon disc on Canvas."""
        psi = elongation_deg % 360.0
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=MOON_DARK_COLOR, outline="#475569", width=1)

        if psi < 5.0 or psi > 355.0:
            return
        if 175.0 <= psi <= 185.0:
            canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=MOON_LIT_COLOR, outline="#94a3b8", width=1)
            return

        waxing = psi < 180.0
        lit_right = (not waxing) if self.south_hemisphere else waxing
        start_ang = -90 if lit_right else 90
        canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=start_ang, extent=180, style=tk.PIESLICE,
            fill=MOON_LIT_COLOR, outline="",
        )

        rx = abs(math.cos(math.radians(psi))) * r
        fill_mid = MOON_DARK_COLOR if (psi < 90.0 or psi > 270.0) else MOON_LIT_COLOR
        if rx > 0.4:
            canvas.create_oval(cx - rx, cy - r, cx + rx, cy + r, fill=fill_mid, outline="")

        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="", outline="#64748b", width=1)

    def _draw_month_calendar(self) -> None:
        """[PL] Rysuje klikalny kalendarz faz dla bieżącego miesiąca. / [EN] Draws clickable monthly phase calendar."""
        c = self.cal_canvas
        c.delete("all")
        self._cal_hitboxes.clear()

        disp = self._display_dt(self.current_dt)
        year, month, selected_day = disp.year, disp.month, disp.day
        self.lbl_cal_month.config(text=f"{self._t('months')[month - 1]} {year}")

        w = max(320, c.winfo_width())
        h = max(140, c.winfo_height())
        cols = 7
        cal_matrix = calendar.Calendar(firstweekday=0).monthdayscalendar(year, month)
        rows = len(cal_matrix)

        hdr_h = 20
        cell_w = w / cols
        cell_h = (h - hdr_h - 4) / max(1, rows)
        moon_r = max(5.5, min(9.5, min(cell_w * 0.20, cell_h * 0.29)))

        weekdays = self._t("weekdays")
        for col_idx, wd in enumerate(weekdays):
            x = col_idx * cell_w + cell_w / 2
            c.create_text(x, 11, text=wd, fill=FG_MUTED, font=("Segoe UI", 8, "bold"))

        local_tz = datetime.now().astimezone().tzinfo
        for row_idx, week in enumerate(cal_matrix):
            for col_idx, day_num in enumerate(week):
                if day_num == 0:
                    continue
                x0 = int(col_idx * cell_w) + 2
                y0 = int(hdr_h + row_idx * cell_h) + 2
                x1 = int((col_idx + 1) * cell_w) - 2
                y1 = int(hdr_h + (row_idx + 1) * cell_h) - 2

                sample_dt = datetime(
                    year, month, day_num, 12, 0,
                    tzinfo=local_tz if self.use_local_tz else timezone.utc,
                )
                sample_state = _lunar_state(_datetime_to_jd(sample_dt))
                psi = sample_state["elongation"]
                illum = sample_state["illumination"] * 100.0

                is_selected = day_num == selected_day
                bg_fill = MOON_HIGHLIGHT if is_selected else "#131922"
                border_col = ACCENT if is_selected else "#263042"
                c.create_rectangle(x0, y0, x1, y1, fill=bg_fill, outline=border_col, width=1.5 if is_selected else 1)

                c.create_text(
                    x0 + 5, y0 + 3, text=str(day_num), anchor="nw",
                    fill="#ffffff" if is_selected else FG_TEXT,
                    font=("Consolas", 8, "bold" if is_selected else "normal"),
                )

                self._draw_mini_moon(c, (x0 + x1) / 2 + 8, (y0 + y1) / 2 + 2, moon_r, psi)
                if illum <= 2.0 or illum >= 98.0:
                    tag_col = STATUS_WARN if illum >= 98.0 else STATUS_INFO
                    c.create_oval(x1 - 7, y0 + 4, x1 - 3, y0 + 8, fill=tag_col, outline="")

                self._cal_hitboxes.append((x0, y0, x1, y1, day_num))

    def _on_calendar_click(self, event) -> None:
        x, y = event.x, event.y
        for x0, y0, x1, y1, day_num in self._cal_hitboxes:
            if x0 <= x <= x1 and y0 <= y <= y1:
                disp = self._display_dt(self.current_dt)
                new_disp = disp.replace(day=day_num)
                self.current_dt = new_disp.astimezone(timezone.utc)
                self._sync_inputs_from_dt()
                self._refresh_all()
                return

    # --- Przełączanie języka PL / EN / Dynamic language toggle ---

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.config(text=self._t("btn_close"))
        self.lbl_date.config(text=self._t("lbl_date"))
        self.lbl_time.config(text=self._t("lbl_time"))
        self.btn_tz.config(text=self._t("tz_local" if self.use_local_tz else "tz_utc"))
        self.btn_apply.config(text=self._t("btn_apply"))
        self.btn_now.config(text=self._t("btn_now"))
        self.lbl_hemi.config(text=self._t("lbl_hemi"))
        self.btn_hemi.config(text=self._t("hemi_s" if self.south_hemisphere else "hemi_n"))
        self.lbl_hemi_note.config(text=self._t("hemi_note_s" if self.south_hemisphere else "hemi_note_n"))
        self.lbl_cycle_title.config(text=self._t("cycle_title"))
        self.btn_copy.config(text=self._t("btn_copy"))
        self.lbl_sec_params.config(text=self._t("sec_params"))
        self.lbl_sec_phases.config(text=self._t("sec_phases"))
        self.lbl_sec_cal.config(text=self._t("sec_calendar"))
        self.lbl_obs_key.config(text=self._t("lbl_obs") + ":")

        key_map = {
            "illumination": "lbl_illumination",
            "age": "lbl_age",
            "elongation": "lbl_elongation",
            "distance": "lbl_distance",
            "diameter": "lbl_diameter",
            "ecl_lon": "lbl_ecl_lon",
        }
        for pid, lbl in self.param_key_labels.items():
            lbl.config(text=self._t(key_map[pid]))

        self._refresh_all()
        self._set_status(self._t("status_ready"), FG_MUTED)


def open_tool(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu po weryfikacji SAKS_SESSION_KEY.
    [EN] Module entry point after passing SAKS_SESSION_KEY verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = MoonPhasesApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


open_moon_phases = open_tool


if __name__ == "__main__":
    if open_tool() is None:
        sys.exit(0)