#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Photo Planner & Startrails Visualizer
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Planer astrofoto i wizualizator Startrails (100% offline, biblioteka
     standardowa Pythona + tkinter). Interfejs Obsidian Slate, przełącznik
     PL/EN, konfigurator body/obiektywów, dokładny wzór NPF (F. Michaud),
     siatka pikseli NPF oraz rzut gnomoniczny śladów gwiazd z horyzontem
     i biegunem niebieskim.
[EN] Photo Planner & Startrails Visualizer (100% offline, Python stdlib +
     tkinter). Obsidian Slate UI, PL/EN language switch, body/lens
     configurator, exact NPF formula (F. Michaud), NPF pixel grid, and
     gnomonic startrails & horizon preview.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
"""

import argparse
from dataclasses import dataclass
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk


_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "data").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

SIDEREAL_OMEGA = 2.0 * math.pi / 86164.0905  # rad/s (~15.04107 deg/h)
RAD_TO_ARCSEC = 206264.806247

# Paleta Obsidian Slate
PALETTE = {
    "bg": "#0b0f14",
    "panel": "#121821",
    "canvas": "#070a0f",
    "border": "#243040",
    "text": "#e6edf3",
    "muted": "#8b98a9",
    "accent": "#4da3ff",
    "warm": "#ffb454",
    "ok": "#3fb950",
    "warn": "#d29922",
    "bad": "#f85149",
    "frame": "#5d738e",
    "horizon": "#c68b43",
    "grid": "#1c2430",
    "halo_ok": "#173c22",
    "halo_warn": "#423212",
    "halo_bad": "#4a1b19",
}


@dataclass(frozen=True)
class CameraPreset:
    key: str
    label_pl: str
    label_en: str
    w_mm: float
    h_mm: float
    px_w: int
    px_h: int
    crop: float
    iso_rec_mw: int


@dataclass(frozen=True)
class LensPreset:
    key: str
    label_pl: str
    label_en: str
    focal_min: float
    focal_max: float
    f_wide: float
    f_tele: float


CAMERA_PRESETS = [
    CameraPreset(
        "pentax_kr", "Pentax K-r (APS-C, 12.4 MP)", "Pentax K-r (APS-C, 12.4 MP)",
        23.6, 15.8, 4288, 2848, 1.5, 1600
    ),
    CameraPreset(
        "apsc_24", "APS-C 24 MP (Nikon/Sony/Fuji/Pentax)", "APS-C 24 MP (Nikon/Sony/Fuji/Pentax)",
        23.5, 15.6, 6000, 4000, 1.5, 3200
    ),
    CameraPreset(
        "canon_apsc_24", "Canon APS-C 24 MP (crop 1.6x)", "Canon APS-C 24 MP (1.6x crop)",
        22.3, 14.9, 6000, 4000, 1.6, 3200
    ),
    CameraPreset(
        "ff_24", "Full Frame 24 MP (uniwersalne)", "Full Frame 24 MP (generic)",
        36.0, 24.0, 6000, 4000, 1.0, 3200
    ),
    CameraPreset(
        "ff_45", "Full Frame 45 MP (wysoka rozdzielczość)", "Full Frame 45 MP (high resolution)",
        35.9, 23.9, 8192, 5464, 1.0, 3200
    ),
    CameraPreset(
        "mft_20", "Micro 4/3 20 MP (crop 2.0x)", "Micro 4/3 20 MP (2.0x crop)",
        17.3, 13.0, 5184, 3888, 2.0, 1600
    ),
    CameraPreset(
        "phone_12", "Smartfon ~1/1.28\" (12 MP, binned)", "Smartphone ~1/1.28\" (12 MP, binned)",
        9.8, 7.3, 4032, 3024, 3.5, 800
    ),
]

LENS_PRESETS = [
    LensPreset(
        "tamron_10_24", "Tamron SP AF 10-24mm f/3.5-4.5 Di II",
        "Tamron SP AF 10-24mm f/3.5-4.5 Di II", 10.0, 24.0, 3.5, 4.5
    ),
    LensPreset("prime_14_28", "Stałka 14mm f/2.8", "14mm f/2.8 Prime", 14.0, 14.0, 2.8, 2.8),
    LensPreset("prime_20_18", "Stałka 20mm f/1.8", "20mm f/1.8 Prime", 20.0, 20.0, 1.8, 1.8),
    LensPreset("prime_24_14", "Stałka 24mm f/1.4", "24mm f/1.4 Prime", 24.0, 24.0, 1.4, 1.4),
    LensPreset("kit_18_55", "Zoom kit 18-55mm f/3.5-5.6", "18-55mm f/3.5-5.6 Kit Zoom", 18.0, 55.0, 3.5, 5.6),
    LensPreset("prime_35_18", "Stałka 35mm f/1.8", "35mm f/1.8 Prime", 35.0, 35.0, 1.8, 1.8),
    LensPreset("prime_50_18", "Stałka 50mm f/1.8", "50mm f/1.8 Prime", 50.0, 50.0, 1.8, 1.8),
    LensPreset("zoom_70_200", "Teleobiektyw 70-200mm f/2.8", "70-200mm f/2.8 Telephoto", 70.0, 200.0, 2.8, 2.8),
    LensPreset("prime_135_20", "Teleobiektyw 135mm f/2.0", "135mm f/2.0 Telephoto", 135.0, 135.0, 2.0, 2.0),
    LensPreset("phone_main", "Smartfon główny (~6.8mm f/1.8)", "Smartphone Main (~6.8mm f/1.8)", 6.8, 6.8, 1.8, 1.8),
]

# Format: (label_pl, label_en, latitude_deg) — 90 lokalizacji
CITY_LATITUDES = [
    # Polska / Poland
    ("Warszawa (52.2° N)", "Warsaw (52.2° N)", 52.2),
    ("Kraków (50.1° N)", "Krakow (50.1° N)", 50.1),
    ("Gdańsk (54.4° N)", "Gdansk (54.4° N)", 54.4),
    ("Wrocław (51.1° N)", "Wroclaw (51.1° N)", 51.1),
    ("Poznań (52.4° N)", "Poznan (52.4° N)", 52.4),
    ("Bieszczady (49.1° N)", "Bieszczady Mts (49.1° N)", 49.1),
    # Europa — stolice / Europe — capitals
    ("Amsterdam (52.4° N)", "Amsterdam (52.4° N)", 52.4),
    ("Ateny (38.0° N)", "Athens (38.0° N)", 38.0),
    ("Belgrad (44.8° N)", "Belgrade (44.8° N)", 44.8),
    ("Berlin (52.5° N)", "Berlin (52.5° N)", 52.5),
    ("Berno (47.0° N)", "Bern (47.0° N)", 47.0),
    ("Bratysława (48.2° N)", "Bratislava (48.2° N)", 48.2),
    ("Bruksela (50.8° N)", "Brussels (50.8° N)", 50.8),
    ("Budapeszt (47.5° N)", "Budapest (47.5° N)", 47.5),
    ("Bukareszt (44.4° N)", "Bucharest (44.4° N)", 44.4),
    ("Dublin (53.3° N)", "Dublin (53.3° N)", 53.3),
    ("Helsinki (60.2° N)", "Helsinki (60.2° N)", 60.2),
    ("Kijów (50.5° N)", "Kyiv (50.5° N)", 50.5),
    ("Kopenhaga (55.7° N)", "Copenhagen (55.7° N)", 55.7),
    ("Lizbona (38.7° N)", "Lisbon (38.7° N)", 38.7),
    ("Londyn (51.5° N)", "London (51.5° N)", 51.5),
    ("Madryt (40.4° N)", "Madrid (40.4° N)", 40.4),
    ("Oslo (59.9° N)", "Oslo (59.9° N)", 59.9),
    ("Paryż (48.9° N)", "Paris (48.9° N)", 48.9),
    ("Praga (50.1° N)", "Prague (50.1° N)", 50.1),
    ("Reykjavík (64.1° N)", "Reykjavik (64.1° N)", 64.1),
    ("Ryga (57.0° N)", "Riga (57.0° N)", 57.0),
    ("Rzym (41.9° N)", "Rome (41.9° N)", 41.9),
    ("Sofia (42.7° N)", "Sofia (42.7° N)", 42.7),
    ("Sztokholm (59.3° N)", "Stockholm (59.3° N)", 59.3),
    ("Tallinn (59.4° N)", "Tallinn (59.4° N)", 59.4),
    ("Wiedeń (48.2° N)", "Vienna (48.2° N)", 48.2),
    ("Wilno (54.7° N)", "Vilnius (54.7° N)", 54.7),
    ("Zagrzeb (45.8° N)", "Zagreb (45.8° N)", 45.8),
    # Ameryka Północna i Środkowa / North & Central America
    ("Waszyngton (38.9° N)", "Washington, D.C. (38.9° N)", 38.9),
    ("Ottawa (45.4° N)", "Ottawa (45.4° N)", 45.4),
    ("Meksyk (19.4° N)", "Mexico City (19.4° N)", 19.4),
    ("Hawana (23.1° N)", "Havana (23.1° N)", 23.1),
    ("Panama (9.0° N)", "Panama City (9.0° N)", 9.0),
    ("San José (9.9° N)", "San Jose (9.9° N)", 9.9),
    # Ameryka Południowa / South America
    ("Bogota (4.6° N)", "Bogota (4.6° N)", 4.6),
    ("Caracas (10.5° N)", "Caracas (10.5° N)", 10.5),
    ("Quito (0.2° S)", "Quito (0.2° S)", -0.2),
    ("Lima (12.0° S)", "Lima (12.0° S)", -12.0),
    ("Brasília (15.8° S)", "Brasilia (15.8° S)", -15.8),
    ("La Paz (16.5° S)", "La Paz (16.5° S)", -16.5),
    ("Asunción (25.3° S)", "Asuncion (25.3° S)", -25.3),
    ("Santiago (33.5° S)", "Santiago (33.5° S)", -33.5),
    ("Buenos Aires (34.6° S)", "Buenos Aires (34.6° S)", -34.6),
    ("Montevideo (34.9° S)", "Montevideo (34.9° S)", -34.9),
    # Azja i Bliski Wschód / Asia & Middle East
    ("Abu Zabi (24.5° N)", "Abu Dhabi (24.5° N)", 24.5),
    ("Ankara (39.9° N)", "Ankara (39.9° N)", 39.9),
    ("Astana (51.2° N)", "Astana (51.2° N)", 51.2),
    ("Bangkok (13.8° N)", "Bangkok (13.8° N)", 13.8),
    ("Dżakarta (6.2° S)", "Jakarta (6.2° S)", -6.2),
    ("Hanoi (21.0° N)", "Hanoi (21.0° N)", 21.0),
    ("Islamabad (33.7° N)", "Islamabad (33.7° N)", 33.7),
    ("Jerozolima (31.8° N)", "Jerusalem (31.8° N)", 31.8),
    ("Katmandu (27.7° N)", "Kathmandu (27.7° N)", 27.7),
    ("Kuala Lumpur (3.1° N)", "Kuala Lumpur (3.1° N)", 3.1),
    ("Manila (14.6° N)", "Manila (14.6° N)", 14.6),
    ("Maskat (23.6° N)", "Muscat (23.6° N)", 23.6),
    ("Nowe Delhi (28.6° N)", "New Delhi (28.6° N)", 28.6),
    ("Pekin (39.9° N)", "Beijing (39.9° N)", 39.9),
    ("Rijad (24.7° N)", "Riyadh (24.7° N)", 24.7),
    ("Seul (37.6° N)", "Seoul (37.6° N)", 37.6),
    ("Singapur (1.3° N)", "Singapore (1.3° N)", 1.3),
    ("Tajpej (25.0° N)", "Taipei (25.0° N)", 25.0),
    ("Teheran (35.7° N)", "Tehran (35.7° N)", 35.7),
    ("Tokio (35.7° N)", "Tokyo (35.7° N)", 35.7),
    ("Ułan Bator (47.9° N)", "Ulaanbaatar (47.9° N)", 47.9),
    # Afryka / Africa
    ("Abudża (9.1° N)", "Abuja (9.1° N)", 9.1),
    ("Addis Abeba (9.0° N)", "Addis Ababa (9.0° N)", 9.0),
    ("Akra (5.6° N)", "Accra (5.6° N)", 5.6),
    ("Algier (36.8° N)", "Algiers (36.8° N)", 36.8),
    ("Antananarywa (18.9° S)", "Antananarivo (18.9° S)", -18.9),
    ("Dakar (14.7° N)", "Dakar (14.7° N)", 14.7),
    ("Kair (30.0° N)", "Cairo (30.0° N)", 30.0),
    ("Kapsztad (33.9° S)", "Cape Town (33.9° S)", -33.9),
    ("Nairobi (1.3° S)", "Nairobi (1.3° S)", -1.3),
    ("Pretoria (25.7° S)", "Pretoria (25.7° S)", -25.7),
    ("Rabat (34.0° N)", "Rabat (34.0° N)", 34.0),
    ("Windhuk (22.6° S)", "Windhoek (22.6° S)", -22.6),
    # Oceania
    ("Canberra (35.3° S)", "Canberra (35.3° S)", -35.3),
    ("Sydney (33.9° S)", "Sydney (33.9° S)", -33.9),
    ("Suva (18.1° S)", "Suva (18.1° S)", -18.1),
    ("Wellington (41.3° S)", "Wellington (41.3° S)", -41.3),
    # Punkty referencyjne / Reference latitudes
    ("Koło podbiegunowe (66.5° N)", "Arctic Circle (66.5° N)", 66.5),
    ("Równik (0.0°)", "Equator (0.0°)", 0.0),
    ("Patagonia (50.0° S)", "Patagonia (50.0° S)", -50.0),
]

SCENES = [
    ("milky_way", "Droga Mleczna", "Milky Way"),
    ("startrails", "Ślady gwiazd (Startrails)", "Star Trails"),
    ("deep_sky", "Szerokie głębokie niebo", "Widefield Deep-Sky"),
    ("city_night", "Nocne miasto (krajobraz)", "City Nightscape"),
]

STRINGS = {
    "pl": {
        "title": "SAKS Beta — NPF i wizualizacja Startrails",
        "cfg_box": "Konfigurator sprzętu (punkt startowy)",
        "body": "Body / matryca:",
        "lens": "Obiektyw:",
        "scene": "Scena:",
        "apply": "Ustaw zalecane",
        "params_box": "Parametry ekspozycji i optyki (edytowalne)",
        "focal": "Ogniskowa (mm):",
        "aperture": "Przysłona (f/):",
        "sensor_w": "Szer. matrycy (mm):",
        "sensor_h": "Wys. matrycy (mm):",
        "px_w": "Szer. zdjęcia (px):",
        "crop": "Crop factor:",
        "iso": "ISO (sugerowane):",
        "decl": "Deklinacja celu (°):",
        "exposure": "Czas / suma (s):",
        "location": "Horyzont (miasto):",
        "lat": "Szer. geogr. (°):",
        "show_horizon": "Pokaż linię horyzontu",
        "show_pole": "Zaznacz biegun niebieski",
        "viz_mode": "Tryb wizualizacji:",
        "mode_auto": "Auto (≥60s → Kadr)",
        "mode_npf": "Siatka pikseli (NPF)",
        "mode_trails": "Kadr (Startrails)",
        "quick_t": "Szybki czas:",
        "lang_btn": "EN",
        "close_btn": "Zamknij",
        "readout_box": "Wyniki i reguły",
        "r_npf_exact": "NPF dokł. (k=1)",
        "r_npf_corner": "NPF róg kadru  ",
        "r_npf_simple": "NPF 35N+30p    ",
        "r_simple_tag": "uproszcz./WWW",
        "r_rule500": "Reguła 500     ",
        "r_time_rot": "Czas / obrót   ",
        "r_trail": "Ślad (środek)  ",
        "r_rating": "Ocena          ",
        "r_over_frame": "poza półsferą",
        "r_arc_note": "łuk",
        "status_sharp": "Punktowe (≤ NPF k=1)",
        "status_slight": "Lekki owal (≤ NPF k=2)",
        "status_trail": "Wyraźny ślad (> NPF k=2)",
        "status_startrails": "Tryb Startrails (suma/stack)",
        "grid_overflow": "Ślad przekracza siatkę — przełącz na Kadr (Startrails)",
        "pole_label_n": "Biegun N (NCP)",
        "pole_label_s": "Biegun S (SCP)",
        "horizon_label": "Horyzont",
        "below_horizon": "pod horyzontem",
        "dir_lbl": "Kier.",
        "alt_lbl": "Wys.",
        "dashed_lbl": "przerywana: pod horyzontem",
        "rec_prefix": "Zalecenie:",
        "hint_mw": "najszersza ogniskowa, czas ~90% dokładnego NPF (k=1) pod ostre gwiazdy. ISO dostrój do histogramu i zaświetlenia.",
        "hint_st": "kadr przy biegunie, suma np. 120 × 30 s (1 h) w stacku. Sprawdź też NPF w rogu kadru dla pojedynczej klatki.",
        "hint_ds": "najdłuższa ogniskowa, skrócony czas ~75% dokładnego NPF (k=1). Przy >100 mm bez montażu: krótkie klatki + stack.",
        "hint_cn": "f/8 pod głębię ostrości i czyste rogi. Czas 8 s i ISO 100 to punkt wyjścia — dostosuj do świateł miasta.",
        "note_custom": "Zmiana pól poniżej od razu przelicza wizualizację (wszystko możesz nadpisać ręcznie).",
        "npf_hdr": "Widok mikro: siatka pikseli matrycy (rzut osi ruchu)",
        "trails_hdr": "Widok makro: rzut gnomoniczny w ramce kadru",
        "frame_tag": "Kadr sensora",
    },
    "en": {
        "title": "SAKS Beta — NPF & Startrails Visualizer",
        "cfg_box": "Gear Configurator (starting point)",
        "body": "Body / sensor:",
        "lens": "Lens:",
        "scene": "Scene:",
        "apply": "Apply recommended",
        "params_box": "Exposure & optics parameters (editable)",
        "focal": "Focal length (mm):",
        "aperture": "Aperture (f/):",
        "sensor_w": "Sensor width (mm):",
        "sensor_h": "Sensor height (mm):",
        "px_w": "Image width (px):",
        "crop": "Crop factor:",
        "iso": "ISO (suggested):",
        "decl": "Target declination (°):",
        "exposure": "Exposure / total (s):",
        "location": "Horizon (city):",
        "lat": "Latitude (°):",
        "show_horizon": "Show horizon line",
        "show_pole": "Mark celestial pole",
        "viz_mode": "View mode:",
        "mode_auto": "Auto (≥60s → Frame)",
        "mode_npf": "Pixel grid (NPF)",
        "mode_trails": "Frame (Startrails)",
        "quick_t": "Quick time:",
        "lang_btn": "PL",
        "close_btn": "Close",
        "readout_box": "Results & rules",
        "r_npf_exact": "NPF exact (k=1)",
        "r_npf_corner": "NPF corner     ",
        "r_npf_simple": "NPF 35N+30p    ",
        "r_simple_tag": "approx./web",
        "r_rule500": "Rule 500       ",
        "r_time_rot": "Time / rot.    ",
        "r_trail": "Trail (center) ",
        "r_rating": "Rating         ",
        "r_over_frame": "beyond hem.",
        "r_arc_note": "arc",
        "status_sharp": "Pinpoint (≤ NPF k=1)",
        "status_slight": "Slight oval (≤ NPF k=2)",
        "status_trail": "Clear trail (> NPF k=2)",
        "status_startrails": "Startrails mode (stack)",
        "grid_overflow": "Trail exceeds grid — switch to Frame (Startrails)",
        "pole_label_n": "North Pole (NCP)",
        "pole_label_s": "South Pole (SCP)",
        "horizon_label": "Horizon",
        "below_horizon": "below horizon",
        "dir_lbl": "Dir.",
        "alt_lbl": "Alt.",
        "dashed_lbl": "dashed: below horizon",
        "rec_prefix": "Note:",
        "hint_mw": "widest focal length, ~90% exact NPF (k=1) for crisp stars. Tune ISO to histogram and light pollution.",
        "hint_st": "framed near the pole, e.g. 120 × 30 s (1 h) stack. Check corner NPF for individual sub-frames.",
        "hint_ds": "longest focal length, tighter ~75% exact NPF (k=1). Untracked >100 mm relies on short frames + stacking.",
        "hint_cn": "f/8 for depth of field and crisp corners. 8 s at ISO 100 is a baseline — adapt to city lights.",
        "note_custom": "Editing any field updates the preview live (nothing is locked).",
        "npf_hdr": "Micro view: zoomed sensor pixel grid",
        "trails_hdr": "Macro view: gnomonic projection in sensor frame",
        "frame_tag": "Sensor frame",
    },
}


def _resolve_lang(explicit_lang=None) -> str:
    """[PL] Ustala język UI z argumentu, CLI (--lang) lub SAKS_LANG. / [EN] Resolves UI language."""
    if explicit_lang in ("pl", "en"):
        return explicit_lang
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", default=None)
    args, _ = parser.parse_known_args()
    candidate = (args.lang or os.environ.get("SAKS_LANG") or "pl").strip().lower()
    return "en" if candidate.startswith("en") else "pl"


def _verify_session(parent=None) -> bool:
    """[PL] Strażnik SAKS_SESSION_KEY. / [EN] SAKS_SESSION_KEY session guard."""
    if os.environ.get("SAKS_SESSION_KEY", "").strip():
        return True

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


def _fit_window_geometry(root: tk.Tk | tk.Toplevel, req_w: int = 1180, req_h: int = 695) -> None:
    """[PL] Dopasowuje rozmiar okna do rozdzielczości ekranu (nad paskiem zadań). / [EN] Fits window to screen."""
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    w = min(req_w, max(980, sw - 40))
    h = min(req_h, max(610, sh - 80))
    x = max(0, (sw - w) // 2)
    y = max(0, (sh - h) // 3)
    root.geometry(f"{w}x{h}+{x}+{y}")


def interpolate_min_aperture(lens: LensPreset, focal_mm: float) -> float:
    if lens.focal_max <= lens.focal_min:
        return lens.f_wide
    ratio = (focal_mm - lens.focal_min) / (lens.focal_max - lens.focal_min)
    ratio = max(0.0, min(1.0, ratio))
    return lens.f_wide + (lens.f_tele - lens.f_wide) * ratio


def compute_pixel_pitch_um(sensor_w_mm: float, px_w: int) -> float:
    return (sensor_w_mm * 1000.0) / max(1, px_w)


def compute_airy_um(aperture: float, wavelength_um: float = 0.55) -> float:
    return 2.44 * wavelength_um * max(0.7, aperture)


def compute_npf_seconds(
    aperture: float,
    pixel_pitch_um: float,
    focal_mm: float,
    decl_deg: float,
    k: float = 1.0,
) -> float:
    """Dokładny wzór NPF (Frédéric Michaud): k * (16.856*N + 0.0997*f + 13.713*p) / (f * cos(δ))."""
    cos_d = max(0.0175, abs(math.cos(math.radians(decl_deg))))  # ograniczenie przy δ=±89°
    return k * (16.856 * aperture + 0.0997 * focal_mm + 13.713 * pixel_pitch_um) / (max(1.0, focal_mm) * cos_d)


def compute_npf_simplified_seconds(
    aperture: float,
    pixel_pitch_um: float,
    focal_mm: float,
    decl_deg: float,
) -> float:
    """Uproszczony wzór NPF: (35*N + 30*p) / (f * cos(δ)) — bardziej liberalny (małe odbitki / WWW)."""
    cos_d = max(0.0175, abs(math.cos(math.radians(decl_deg))))
    return (35.0 * aperture + 30.0 * pixel_pitch_um) / (max(1.0, focal_mm) * cos_d)


def compute_worst_corner_decl(focal_mm: float, sensor_w_mm: float, sensor_h_mm: float, decl_deg: float) -> float:
    """Najbliższa równikowi deklinacja mieszcząca się w rogu kadru (najdłuższy ślad gwiazdy)."""
    half_diag_mm = 0.5 * math.hypot(sensor_w_mm, sensor_h_mm)
    half_diag_deg = math.degrees(math.atan(half_diag_mm / max(1.0, focal_mm)))
    if abs(decl_deg) <= half_diag_deg:
        return 0.0
    return math.copysign(abs(decl_deg) - half_diag_deg, decl_deg)


def compute_rule_seconds(rule_const: float, focal_mm: float, crop_factor: float) -> float:
    return rule_const / max(1.0, focal_mm * max(0.1, crop_factor))


def compute_trail_pixels(focal_mm: float, exposure_sec: float, decl_deg: float, pixel_pitch_um: float) -> float:
    """
    Rzeczywista długość łuku śladu gwiazdy na matrycy (rzut gnomoniczny) dla celu
    w centrum kadru przy czasie exposure_sec.
    """
    d_ha = SIDEREAL_OMEGA * max(0.0, exposure_sec)
    decl_rad = math.radians(max(-89.99, min(89.99, decl_deg)))
    cos_d = math.cos(decl_rad)
    sin_d = math.sin(decl_rad)
    if d_ha <= 0.0 or cos_d <= 0.0:
        return 0.0

    # Dla krótkich ekspozycji (≤ 5°) wynik pokrywa się z przybliżeniem stycznym f * tan(ΔH * cos δ)
    if d_ha <= math.radians(5.0):
        ang = d_ha * cos_d
        shift_um = max(1.0, focal_mm) * 1000.0 * math.tan(ang)
        return shift_um / max(0.1, pixel_pitch_um)

    # Dla długich ekspozycji całkujemy wzdłuż rzeczywistego łuku na płaszczyźnie gnomonicznej
    steps = min(480, max(60, int(math.degrees(d_ha) * 4)))
    half_ha = 0.5 * d_ha
    total_norm = 0.0
    prev_uv = None
    for i in range(steps + 1):
        h = -half_ha + d_ha * (i / steps)
        cos_h = math.cos(h)
        zc = sin_d * sin_d + cos_d * cos_d * cos_h
        if zc <= 0.08:
            return float("inf")
        u = (cos_d * math.sin(h)) / zc
        v = (sin_d * cos_d * (1.0 - cos_h)) / zc
        if prev_uv is not None:
            total_norm += math.hypot(u - prev_uv[0], v - prev_uv[1])
        prev_uv = (u, v)

    shift_um = max(1.0, focal_mm) * 1000.0 * total_norm
    return shift_um / max(0.1, pixel_pitch_um)


def sky_vec(hour_angle_rad: float, decl_rad: float) -> tuple[float, float, float]:
    """Jednostkowy wektor na sferze niebieskiej (X: południk równika, Y: wschód, Z: biegun N)."""
    cos_d = math.cos(decl_rad)
    return (cos_d * math.cos(hour_angle_rad), -cos_d * math.sin(hour_angle_rad), math.sin(decl_rad))


def camera_basis(decl_deg: float, lat_deg: float):
    """Buduje bazę (F, R, U, Z) dla punktu na niebie tak, by Zenit był u góry."""
    safe_decl = max(-89.9, min(89.9, decl_deg))
    decl_rad = math.radians(safe_decl)
    lat_rad = math.radians(max(-89.9, min(89.9, lat_deg)))

    if (lat_deg >= 0.0 and safe_decl >= lat_deg) or (lat_deg < 0.0 and safe_decl <= lat_deg):
        h0 = math.pi
    else:
        h0 = 0.0

    cos_d, sin_d = math.cos(decl_rad), math.sin(decl_rad)
    cos_h, sin_h = math.cos(h0), math.sin(h0)

    fx, fy, fz = cos_d * cos_h, -cos_d * sin_h, sin_d
    ux, uy, uz = -sin_d * cos_h, sin_d * sin_h, cos_d
    rx, ry, rz = -sin_h, -cos_h, 0.0

    zx, zy, zz = math.cos(lat_rad), 0.0, math.sin(lat_rad)
    if (zx * ux + zy * uy + zz * uz) < 0.0:
        ux, uy, uz = -ux, -uy, -uz
        rx, ry, rz = -rx, -ry, -rz

    return (fx, fy, fz), (rx, ry, rz), (ux, uy, uz), (zx, zy, zz)


def compute_target_alt_dir(decl_deg: float, lat_deg: float) -> tuple[float, str]:
    """Zwraca (wysokość środka kadru w ° nad horyzontem, kierunek kompasowy 'N'/'S')."""
    fwd, _, _, zenith = camera_basis(decl_deg, lat_deg)
    sin_alt = max(-1.0, min(1.0, fwd[0] * zenith[0] + fwd[1] * zenith[1] + fwd[2] * zenith[2]))
    alt_deg = math.degrees(math.asin(sin_alt))
    if lat_deg >= 0.0:
        direction = "N" if fwd[0] < 0.0 else "S"
    else:
        direction = "S" if fwd[0] < 0.0 else "N"
    return alt_deg, direction


def project_vec(vec: tuple[float, float, float], basis):
    fwd, right, up, _ = basis
    vx, vy, vz = vec
    zc = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if zc <= 0.08:
        return None
    u = (vx * right[0] + vy * right[1] + vz * right[2]) / zc
    v = (vx * up[0] + vy * up[1] + vz * up[2]) / zc
    if abs(u) > 5.0 or abs(v) > 5.0:
        return None
    return u, v


def screen_to_ha_dec(u: float, v: float, basis) -> tuple[float, float]:
    fwd, right, up, _ = basis
    sx = fwd[0] + u * right[0] + v * up[0]
    sy = fwd[1] + u * right[1] + v * up[1]
    sz = fwd[2] + u * right[2] + v * up[2]
    norm = math.sqrt(sx * sx + sy * sy + sz * sz)
    sx, sy, sz = sx / norm, sy / norm, sz / norm
    decl_rad = math.asin(max(-1.0, min(1.0, sz)))
    ha_rad = math.atan2(-sy, sx)
    return ha_rad, decl_rad


def recommend_settings(body: CameraPreset, lens: LensPreset, scene_key: str, lat_deg: float) -> dict:
    pitch = compute_pixel_pitch_um(body.w_mm, body.px_w)

    if scene_key == "deep_sky":
        focal = lens.focal_max
    else:
        focal = lens.focal_min

    f_min = interpolate_min_aperture(lens, focal)

    if scene_key == "milky_way":
        if f_min <= 1.6:
            aperture = 2.0
        elif f_min <= 2.0:
            aperture = 2.5
        else:
            aperture = round(f_min, 1)
        decl_deg = -25.0 if lat_deg >= 0 else -29.0
        npf_k1 = compute_npf_seconds(aperture, pitch, focal, decl_deg, k=1.0)
        exposure = max(0.5, round(npf_k1 * 0.9 * 2.0) / 2.0)
        iso = body.iso_rec_mw
        hint_key = "hint_mw"
    elif scene_key == "startrails":
        aperture = round(max(f_min, 2.8), 1)
        decl_deg = 89.0 if lat_deg >= 0 else -89.0
        exposure = 3600.0  # symulacja sumy 1 h (np. 120 x 30 s)
        iso = 400
        hint_key = "hint_st"
    elif scene_key == "deep_sky":
        aperture = round(max(f_min, 2.8 if f_min < 2.2 else f_min), 1)
        decl_deg = -5.0
        npf_k1 = compute_npf_seconds(aperture, pitch, focal, decl_deg, k=1.0)
        exposure = max(0.2, round(npf_k1 * 0.75 * 10.0) / 10.0)
        iso = body.iso_rec_mw
        hint_key = "hint_ds"
    else:  # city_night
        aperture = round(max(f_min, 8.0), 1)
        decl_deg = 15.0
        exposure = 8.0
        iso = 100
        hint_key = "hint_cn"

    return {
        "focal_mm": focal,
        "aperture": aperture,
        "sensor_w_mm": body.w_mm,
        "sensor_h_mm": body.h_mm,
        "px_w": body.px_w,
        "crop": body.crop,
        "iso": iso,
        "decl_deg": decl_deg,
        "exposure_sec": exposure,
        "hint_key": hint_key,
    }


def format_duration(sec: float) -> str:
    if sec < 60:
        return f"{sec:.1f} s" if sec < 10 else f"{sec:.0f} s"
    if sec < 3600:
        m = int(sec // 60)
        s = int(round(sec % 60))
        return f"{m} min {s} s" if s else f"{m} min"
    h = int(sec // 3600)
    m = int(round((sec % 3600) / 60))
    return f"{h} h {m} min" if m else f"{h} h"


class PhotoPlannerApp:
    def __init__(self, root: tk.Tk | tk.Toplevel, lang: str = "pl"):
        self.root = root
        self.lang = lang if lang in STRINGS else "pl"
        self._syncing = False
        self._hint_key = "note_custom"
        self._star_palette = ["#d2e4ff", "#ffffff", "#fff2d9", "#ffd5ad"]

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Escape>", lambda _e: self._on_close())

        self._setup_style()
        self._init_vars()
        self._build_ui()
        self._apply_language()
        self._apply_recommended()

    def _t(self, key: str) -> str:
        return STRINGS[self.lang][key]

    def _on_close(self):
        self.root.destroy()

    def _setup_style(self):
        self.root.configure(bg=PALETTE["bg"])
        self.root.minsize(980, 580)
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", background=PALETTE["bg"], foreground=PALETTE["text"], font=("Segoe UI", 9))
        style.configure("Panel.TFrame", background=PALETTE["panel"])
        style.configure("TLabelframe", background=PALETTE["panel"], bordercolor=PALETTE["border"], relief="solid")
        style.configure(
            "TLabelframe.Label", background=PALETTE["panel"], foreground=PALETTE["accent"], font=("Segoe UI", 9, "bold")
        )
        style.configure("TLabel", background=PALETTE["panel"], foreground=PALETTE["text"])
        style.configure("Muted.TLabel", background=PALETTE["panel"], foreground=PALETTE["muted"], font=("Segoe UI", 8))
        style.configure("Title.TLabel", background=PALETTE["bg"], foreground=PALETTE["text"], font=("Segoe UI", 12, "bold"))
        style.configure("TCheckbutton", background=PALETTE["panel"], foreground=PALETTE["text"])
        style.map("TCheckbutton", background=[("active", PALETTE["panel"])])
        style.configure("TRadiobutton", background=PALETTE["panel"], foreground=PALETTE["text"])
        style.map("TRadiobutton", background=[("active", PALETTE["panel"])])
        style.configure(
            "Accent.TButton", background=PALETTE["accent"], foreground="#06101b",
            font=("Segoe UI", 9, "bold"), padding=(8, 4), borderwidth=0
        )
        style.map("Accent.TButton", background=[("active", "#74b8ff")])
        style.configure(
            "Close.TButton", background=PALETTE["bad"], foreground="#ffffff",
            font=("Segoe UI", 9, "bold"), padding=(10, 3), borderwidth=0
        )
        style.map("Close.TButton", background=[("active", "#dc2626")])
        style.configure("Small.TButton", background="#1c2635", foreground=PALETTE["text"], padding=(6, 2), borderwidth=1)
        style.map("Small.TButton", background=[("active", "#2a384e")])
        style.configure(
            "TEntry", fieldbackground="#0d131c", foreground=PALETTE["text"],
            insertcolor=PALETTE["text"], bordercolor=PALETTE["border"]
        )
        style.configure(
            "TCombobox", fieldbackground="#0d131c", background="#1c2635",
            foreground=PALETTE["text"], bordercolor=PALETTE["border"], arrowcolor=PALETTE["text"]
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#0d131c")],
            foreground=[("readonly", PALETTE["text"])],
            selectbackground=[("readonly", "#1f324d")],
            selectforeground=[("readonly", PALETTE["text"])],
        )
        style.configure(
            "Vertical.TScrollbar", background="#1c2635", troughcolor=PALETTE["panel"],
            bordercolor=PALETTE["border"], arrowcolor=PALETTE["muted"]
        )

    def _init_vars(self):
        self.body_var = tk.StringVar()
        self.lens_var = tk.StringVar()
        self.scene_var = tk.StringVar()
        self.city_var = tk.StringVar()

        self.focal_var = tk.StringVar(value="10.0")
        self.aperture_var = tk.StringVar(value="3.5")
        self.sensor_w_var = tk.StringVar(value="23.6")
        self.sensor_h_var = tk.StringVar(value="15.8")
        self.px_w_var = tk.StringVar(value="4288")
        self.crop_var = tk.StringVar(value="1.5")
        self.iso_var = tk.StringVar(value="1600")
        self.decl_var = tk.StringVar(value="-25.0")
        self.decl_slider_var = tk.DoubleVar(value=-25.0)
        self.exposure_var = tk.StringVar(value="13.5")
        self.log_exp_var = tk.DoubleVar(value=math.log10(13.5))
        self.lat_var = tk.StringVar(value="52.2")

        self.show_horizon_var = tk.BooleanVar(value=True)
        self.show_pole_var = tk.BooleanVar(value=True)
        self.view_mode_var = tk.StringVar(value="auto")

        self.body_idx = 0
        self.lens_idx = 0
        self.scene_idx = 0
        self.city_idx = 0

    def _build_ui(self):
        # Nagłówek z przełącznikiem języka i przyciskiem Zamknij
        top = tk.Frame(self.root, bg=PALETTE["bg"], padx=14, pady=6)
        top.pack(fill="x")
        self.lbl_title = ttk.Label(top, style="Title.TLabel")
        self.lbl_title.pack(side="left")
        self.btn_close = ttk.Button(top, style="Close.TButton", command=self._on_close)
        self.btn_close.pack(side="right", padx=(6, 0))
        self.btn_lang = ttk.Button(top, style="Small.TButton", command=self._toggle_language, width=5)
        self.btn_lang.pack(side="right")

        main = tk.Frame(self.root, bg=PALETTE["bg"], padx=14, pady=0)
        main.pack(fill="both", expand=True, pady=(0, 8))
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        # Lewa kolumna (zwarty układ pionowy)
        left = tk.Frame(main, bg=PALETTE["bg"], width=376)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        left.grid_propagate(False)

        # 1) Konfigurator
        self.lf_cfg = ttk.LabelFrame(left, padding=(8, 4))
        self.lf_cfg.pack(fill="x", pady=(0, 5))
        self.lf_cfg.columnconfigure(1, weight=1)

        self.lbl_body = ttk.Label(self.lf_cfg)
        self.lbl_body.grid(row=0, column=0, sticky="w", pady=1, padx=(0, 6))
        self.cb_body = ttk.Combobox(self.lf_cfg, textvariable=self.body_var, state="readonly")
        self.cb_body.grid(row=0, column=1, sticky="ew", pady=1)
        self.cb_body.bind("<<ComboboxSelected>>", self._on_preset_index_change)

        self.lbl_lens = ttk.Label(self.lf_cfg)
        self.lbl_lens.grid(row=1, column=0, sticky="w", pady=1, padx=(0, 6))
        self.cb_lens = ttk.Combobox(self.lf_cfg, textvariable=self.lens_var, state="readonly")
        self.cb_lens.grid(row=1, column=1, sticky="ew", pady=1)
        self.cb_lens.bind("<<ComboboxSelected>>", self._on_preset_index_change)

        self.lbl_scene = ttk.Label(self.lf_cfg)
        self.lbl_scene.grid(row=2, column=0, sticky="w", pady=1, padx=(0, 6))
        self.cb_scene = ttk.Combobox(self.lf_cfg, textvariable=self.scene_var, state="readonly")
        self.cb_scene.grid(row=2, column=1, sticky="ew", pady=1)
        self.cb_scene.bind("<<ComboboxSelected>>", self._on_preset_index_change)

        self.btn_apply = ttk.Button(self.lf_cfg, style="Accent.TButton", command=self._apply_recommended)
        self.btn_apply.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(5, 2))

        self.lbl_hint = ttk.Label(self.lf_cfg, style="Muted.TLabel", wraplength=346, justify="left")
        self.lbl_hint.grid(row=4, column=0, columnspan=2, sticky="w")

        # 2) Parametry edytowalne
        self.lf_params = ttk.LabelFrame(left, padding=(8, 4))
        self.lf_params.pack(fill="x", pady=(0, 5))
        self.lf_params.columnconfigure(1, weight=1)
        self.lf_params.columnconfigure(3, weight=1)

        self.param_labels = {}
        pair_fields = [
            (0, "focal", self.focal_var, "aperture", self.aperture_var),
            (1, "sensor_w", self.sensor_w_var, "sensor_h", self.sensor_h_var),
            (2, "px_w", self.px_w_var, "crop", self.crop_var),
            (3, "iso", self.iso_var, "lat", self.lat_var),
        ]
        for row, k1, v1, k2, v2 in pair_fields:
            l1 = ttk.Label(self.lf_params)
            l1.grid(row=row, column=0, sticky="w", pady=1, padx=(0, 4))
            e1 = ttk.Entry(self.lf_params, textvariable=v1, width=8)
            e1.grid(row=row, column=1, sticky="ew", pady=1, padx=(0, 8))
            l2 = ttk.Label(self.lf_params)
            l2.grid(row=row, column=2, sticky="w", pady=1, padx=(0, 4))
            e2 = ttk.Entry(self.lf_params, textvariable=v2, width=8)
            e2.grid(row=row, column=3, sticky="ew", pady=1)
            self.param_labels[k1] = l1
            self.param_labels[k2] = l2
            v1.trace_add("write", lambda *_: self._on_manual_change())
            v2.trace_add("write", lambda *_: self._on_manual_change())

        # Miasto -> ustawia wyłącznie szerokość geograficzną horyzontu
        self.lbl_location = ttk.Label(self.lf_params)
        self.lbl_location.grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 1))
        self.cb_city = ttk.Combobox(self.lf_params, textvariable=self.city_var, state="readonly", height=18)
        self.cb_city.grid(row=4, column=2, columnspan=2, sticky="ew", pady=(4, 1))
        self.cb_city.bind("<<ComboboxSelected>>", self._on_city_change)

        # Deklinacja
        self.lbl_decl = ttk.Label(self.lf_params)
        self.lbl_decl.grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.ent_decl = ttk.Entry(self.lf_params, textvariable=self.decl_var, width=8)
        self.ent_decl.grid(row=5, column=3, sticky="e", pady=(4, 0))
        self.sc_decl = ttk.Scale(
            self.lf_params, from_=-90.0, to=90.0, variable=self.decl_slider_var,
            command=self._on_decl_slider
        )
        self.sc_decl.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(1, 2))
        self.decl_var.trace_add("write", lambda *_: self._on_decl_entry())

        # Czas (suwak logarytmiczny 0.1 s .. 6 h)
        self.lbl_exp = ttk.Label(self.lf_params)
        self.lbl_exp.grid(row=7, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.ent_exp = ttk.Entry(self.lf_params, textvariable=self.exposure_var, width=8)
        self.ent_exp.grid(row=7, column=3, sticky="e", pady=(4, 0))
        self.sc_exp = ttk.Scale(
            self.lf_params, from_=-1.0, to=math.log10(21600.0), variable=self.log_exp_var,
            command=self._on_exp_slider
        )
        self.sc_exp.grid(row=8, column=0, columnspan=4, sticky="ew", pady=(1, 2))
        self.exposure_var.trace_add("write", lambda *_: self._on_exp_entry())

        self.lbl_quick = ttk.Label(self.lf_params, style="Muted.TLabel")
        self.lbl_quick.grid(row=9, column=0, columnspan=4, sticky="w", pady=(3, 1))
        qframe = tk.Frame(self.lf_params, bg=PALETTE["panel"])
        qframe.grid(row=10, column=0, columnspan=4, sticky="ew", pady=(0, 1))
        for label, seconds in [("15 s", 15), ("30 s", 30), ("60 s", 60), ("15 m", 900), ("1 h", 3600), ("3 h", 10800)]:
            ttk.Button(
                qframe, text=label, style="Small.TButton", width=5,
                command=lambda s=seconds: self._set_exposure(s)
            ).pack(side="left", padx=(0, 3), expand=True, fill="x")

        # 3) Wyniki (przewijalne pole Text z kolorami statusu)
        self.lf_readout = ttk.LabelFrame(left, padding=(6, 4))
        self.lf_readout.pack(fill="both", expand=True)

        readout_wrap = tk.Frame(self.lf_readout, bg=PALETTE["panel"])
        readout_wrap.pack(fill="both", expand=True)

        self.txt_readout = tk.Text(
            readout_wrap, bg=PALETTE["panel"], fg=PALETTE["text"],
            font=("Consolas", 8), relief="flat", bd=0, padx=2, pady=1,
            wrap="word", state="disabled", cursor="arrow", height=12
        )
        readout_scroll = ttk.Scrollbar(
            readout_wrap, orient="vertical", command=self.txt_readout.yview
        )
        self.txt_readout.configure(yscrollcommand=readout_scroll.set)
        self.txt_readout.tag_configure("normal", foreground=PALETTE["text"])
        self.txt_readout.tag_configure("muted", foreground=PALETTE["muted"])
        self.txt_readout.tag_configure("ok", foreground=PALETTE["ok"], font=("Consolas", 8, "bold"))
        self.txt_readout.tag_configure("warn", foreground=PALETTE["warn"], font=("Consolas", 8, "bold"))
        self.txt_readout.tag_configure("bad", foreground=PALETTE["bad"], font=("Consolas", 8, "bold"))
        self.txt_readout.tag_configure("accent", foreground=PALETTE["accent"], font=("Consolas", 8, "bold"))

        self.txt_readout.pack(side="left", fill="both", expand=True)
        readout_scroll.pack(side="right", fill="y")

        # Prawa kolumna (płótno + 2-wierszowy pasek sterujący bez ucinania napisów)
        right = tk.Frame(main, bg=PALETTE["panel"], highlightbackground=PALETTE["border"], highlightthickness=1)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        ctrl_bar = tk.Frame(right, bg=PALETTE["panel"], padx=10, pady=6)
        ctrl_bar.grid(row=0, column=0, sticky="ew")

        ctrl_row1 = tk.Frame(ctrl_bar, bg=PALETTE["panel"])
        ctrl_row1.pack(fill="x", anchor="w")
        self.lbl_mode = ttk.Label(ctrl_row1)
        self.lbl_mode.pack(side="left", padx=(0, 8))

        self.rb_auto = ttk.Radiobutton(
            ctrl_row1, variable=self.view_mode_var, value="auto", command=self.redraw
        )
        self.rb_auto.pack(side="left", padx=(0, 10))
        self.rb_npf = ttk.Radiobutton(
            ctrl_row1, variable=self.view_mode_var, value="npf", command=self.redraw
        )
        self.rb_npf.pack(side="left", padx=(0, 10))
        self.rb_trails = ttk.Radiobutton(
            ctrl_row1, variable=self.view_mode_var, value="startrails", command=self.redraw
        )
        self.rb_trails.pack(side="left")

        ctrl_row2 = tk.Frame(ctrl_bar, bg=PALETTE["panel"])
        ctrl_row2.pack(fill="x", anchor="w", pady=(3, 0))
        self.chk_horizon = ttk.Checkbutton(ctrl_row2, variable=self.show_horizon_var, command=self.redraw)
        self.chk_horizon.pack(side="left", padx=(0, 16))
        self.chk_pole = ttk.Checkbutton(ctrl_row2, variable=self.show_pole_var, command=self.redraw)
        self.chk_pole.pack(side="left")

        self.canvas = tk.Canvas(right, bg=PALETTE["canvas"], highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.canvas.bind("<Configure>", lambda _e: self.redraw())

    def _apply_language(self):
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.btn_lang.config(text=self._t("lang_btn"))
        self.btn_close.config(text=self._t("close_btn"))

        self.lf_cfg.config(text=self._t("cfg_box"))
        self.lbl_body.config(text=self._t("body"))
        self.lbl_lens.config(text=self._t("lens"))
        self.lbl_scene.config(text=self._t("scene"))
        self.btn_apply.config(text=self._t("apply"))

        self.lf_params.config(text=self._t("params_box"))
        for k, lbl in self.param_labels.items():
            lbl.config(text=self._t(k))
        self.lbl_location.config(text=self._t("location"))
        self.lbl_decl.config(text=self._t("decl"))
        self.lbl_exp.config(text=self._t("exposure"))
        self.lbl_quick.config(text=self._t("quick_t"))

        self.lf_readout.config(text=self._t("readout_box"))
        self.lbl_mode.config(text=self._t("viz_mode"))
        self.rb_auto.config(text=self._t("mode_auto"))
        self.rb_npf.config(text=self._t("mode_npf"))
        self.rb_trails.config(text=self._t("mode_trails"))
        self.chk_horizon.config(text=self._t("show_horizon"))
        self.chk_pole.config(text=self._t("show_pole"))

        i = 0 if self.lang == "pl" else 1
        self.cb_body["values"] = [b.label_pl if i == 0 else b.label_en for b in CAMERA_PRESETS]
        self.cb_body.current(self.body_idx)
        self.cb_lens["values"] = [l.label_pl if i == 0 else l.label_en for l in LENS_PRESETS]
        self.cb_lens.current(self.lens_idx)
        self.cb_scene["values"] = [s[1] if i == 0 else s[2] for s in SCENES]
        self.cb_scene.current(self.scene_idx)
        self.cb_city["values"] = [c[0] if i == 0 else c[1] for c in CITY_LATITUDES]
        self.cb_city.current(self.city_idx)

        self._update_hint_text()
        self.redraw()

    def _toggle_language(self):
        self.lang = "en" if self.lang == "pl" else "pl"
        self._apply_language()

    def _update_hint_text(self):
        if self._hint_key == "note_custom":
            self.lbl_hint.config(text=self._t("note_custom"))
        else:
            self.lbl_hint.config(text=f"{self._t('rec_prefix')} {self._t(self._hint_key)}")

    def _on_preset_index_change(self, _evt=None):
        self.body_idx = max(0, self.cb_body.current())
        self.lens_idx = max(0, self.cb_lens.current())
        self.scene_idx = max(0, self.cb_scene.current())

    def _on_city_change(self, _evt=None):
        idx = self.cb_city.current()
        if idx >= 0:
            self.city_idx = idx
            self._syncing = True
            self.lat_var.set(f"{CITY_LATITUDES[idx][2]:.1f}")
            self._syncing = False
            self.redraw()

    def _apply_recommended(self):
        self._on_preset_index_change()
        body = CAMERA_PRESETS[self.body_idx]
        lens = LENS_PRESETS[self.lens_idx]
        scene_key = SCENES[self.scene_idx][0]
        lat = self._read_float(self.lat_var, 52.2, -89.9, 89.9)
        rec = recommend_settings(body, lens, scene_key, lat)

        self._syncing = True
        self.focal_var.set(f"{rec['focal_mm']:.1f}")
        self.aperture_var.set(f"{rec['aperture']:.1f}")
        self.sensor_w_var.set(f"{rec['sensor_w_mm']:.1f}")
        self.sensor_h_var.set(f"{rec['sensor_h_mm']:.1f}")
        self.px_w_var.set(str(rec["px_w"]))
        self.crop_var.set(f"{rec['crop']:.1f}")
        self.iso_var.set(str(rec["iso"]))
        self.decl_var.set(f"{rec['decl_deg']:.1f}")
        self.decl_slider_var.set(rec["decl_deg"])
        self.exposure_var.set(f"{rec['exposure_sec']:.1f}" if rec["exposure_sec"] < 10 else f"{rec['exposure_sec']:.1f}".rstrip("0").rstrip("."))
        self.log_exp_var.set(math.log10(max(0.1, rec["exposure_sec"])))
        self._syncing = False

        self._hint_key = rec["hint_key"]
        self._update_hint_text()
        self.redraw()

    def _set_exposure(self, seconds: float):
        self._syncing = True
        self.exposure_var.set(f"{seconds:.0f}" if seconds >= 10 else f"{seconds:.1f}")
        self.log_exp_var.set(math.log10(max(0.1, min(21600.0, seconds))))
        self._syncing = False
        self.redraw()

    def _on_decl_slider(self, value):
        if self._syncing:
            return
        self._syncing = True
        self.decl_var.set(f"{float(value):.1f}")
        self._syncing = False
        self.redraw()

    def _on_decl_entry(self):
        if self._syncing:
            return
        val = self._read_float(self.decl_var, None, -90.0, 90.0)
        if val is not None:
            self._syncing = True
            self.decl_slider_var.set(val)
            self._syncing = False
            self.redraw()

    def _on_exp_slider(self, value):
        if self._syncing:
            return
        sec = 10.0 ** float(value)
        if sec < 10.0:
            sec = round(sec, 1)
        elif sec < 120.0:
            sec = round(sec)
        else:
            sec = round(sec / 10.0) * 10.0
        self._syncing = True
        self.exposure_var.set(f"{sec:.1f}" if sec < 10.0 else f"{sec:.0f}")
        self._syncing = False
        self.redraw()

    def _on_exp_entry(self):
        if self._syncing:
            return
        val = self._read_float(self.exposure_var, None, 0.1, 86400.0)
        if val is not None:
            self._syncing = True
            self.log_exp_var.set(math.log10(max(0.1, min(21600.0, val))))
            self._syncing = False
            self.redraw()

    def _on_manual_change(self):
        if self._syncing:
            return
        self.redraw()

    @staticmethod
    def _read_float(var: tk.StringVar, default, lo: float, hi: float):
        try:
            v = float(var.get().replace(",", "."))
            if not math.isfinite(v):
                return default
            return max(lo, min(hi, v))
        except ValueError:
            return default

    def _current_params(self) -> dict:
        focal = self._read_float(self.focal_var, 10.0, 1.0, 2000.0)
        aperture = self._read_float(self.aperture_var, 3.5, 0.7, 64.0)
        sw = self._read_float(self.sensor_w_var, 23.6, 2.0, 100.0)
        sh = self._read_float(self.sensor_h_var, 15.8, 1.5, 100.0)
        px_w = int(round(self._read_float(self.px_w_var, 4288.0, 100.0, 50000.0)))
        crop = self._read_float(self.crop_var, 1.5, 0.2, 20.0)
        iso = int(round(self._read_float(self.iso_var, 1600.0, 50.0, 409600.0)))
        decl = self._read_float(self.decl_var, 0.0, -90.0, 90.0)
        exp = self._read_float(self.exposure_var, 13.5, 0.1, 86400.0)
        lat = self._read_float(self.lat_var, 52.2, -89.9, 89.9)
        return {
            "focal": focal,
            "aperture": aperture,
            "sw": sw,
            "sh": sh,
            "px_w": px_w,
            "crop": crop,
            "iso": iso,
            "decl": decl,
            "exp": exp,
            "lat": lat,
        }

    def redraw(self):
        p = self._current_params()
        pitch_um = compute_pixel_pitch_um(p["sw"], p["px_w"])
        pixel_scale = RAD_TO_ARCSEC * (pitch_um / 1000.0) / p["focal"]
        airy_um = compute_airy_um(p["aperture"])
        airy_px = airy_um / pitch_um

        npf_k1 = compute_npf_seconds(p["aperture"], pitch_um, p["focal"], p["decl"], k=1.0)
        npf_k2 = compute_npf_seconds(p["aperture"], pitch_um, p["focal"], p["decl"], k=2.0)
        corner_decl = compute_worst_corner_decl(p["focal"], p["sw"], p["sh"], p["decl"])
        npf_corner = compute_npf_seconds(p["aperture"], pitch_um, p["focal"], corner_decl, k=1.0)
        npf_simple = compute_npf_simplified_seconds(p["aperture"], pitch_um, p["focal"], p["decl"])

        r500 = compute_rule_seconds(500.0, p["focal"], p["crop"])
        r300 = compute_rule_seconds(300.0, p["focal"], p["crop"])
        trail_px = compute_trail_pixels(p["focal"], p["exp"], p["decl"], pitch_um)
        npf_k1_trail_px = compute_trail_pixels(p["focal"], npf_k1, p["decl"], pitch_um)
        rot_deg = math.degrees(SIDEREAL_OMEGA * p["exp"])
        hfov = math.degrees(2.0 * math.atan(p["sw"] / (2.0 * p["focal"])))
        vfov = math.degrees(2.0 * math.atan(p["sh"] / (2.0 * p["focal"])))

        # Spójna ocena względem dokładnego NPF (k=1 / k=2) i trybu Startrails
        if p["exp"] >= 60.0:
            status_txt, status_col, status_tag, halo_col = (
                self._t("status_startrails"), PALETTE["accent"], "accent", PALETTE["halo_bad"]
            )
        elif p["exp"] <= npf_k1 * 1.01:
            status_txt, status_col, status_tag, halo_col = (
                self._t("status_sharp"), PALETTE["ok"], "ok", PALETTE["halo_ok"]
            )
        elif p["exp"] <= npf_k2 * 1.01:
            status_txt, status_col, status_tag, halo_col = (
                self._t("status_slight"), PALETTE["warn"], "warn", PALETTE["halo_warn"]
            )
        else:
            status_txt, status_col, status_tag, halo_col = (
                self._t("status_trail"), PALETTE["bad"], "bad", PALETTE["halo_bad"]
            )

        if math.isfinite(trail_px):
            if p["exp"] >= 60.0:
                trail_str = f"{trail_px:.1f} px ({self._t('r_arc_note')})"
            else:
                k1_lim_txt = f"{npf_k1_trail_px:.1f}" if math.isfinite(npf_k1_trail_px) else "—"
                trail_str = f"{trail_px:.2f} px (k=1: {k1_lim_txt} px)"
        else:
            trail_str = self._t("r_over_frame")

        t = self.txt_readout
        t.config(state="normal")
        t.delete("1.0", "end")
        t.insert("end", f"Pixel pitch    : {pitch_um:.2f} µm ({pixel_scale:.1f}\"/px)\n", "normal")
        t.insert("end", f"Airy (f/{p['aperture']:g})   : {airy_um:.1f} µm ({airy_px:.2f} px)\n", "normal")
        t.insert("end", f"FOV            : {hfov:.1f}° × {vfov:.1f}° (eq. {p['focal'] * p['crop']:.0f} mm)\n", "normal")
        t.insert("end", "──────────────────────────────────\n", "muted")
        t.insert("end", f"{self._t('r_npf_exact')}: {npf_k1:.1f} s | k=2: {npf_k2:.1f} s\n", "ok")
        t.insert("end", f"{self._t('r_npf_corner')}: {npf_corner:.1f} s (δ={corner_decl:+.0f}°)\n", "normal")
        t.insert("end", f"{self._t('r_npf_simple')}: {npf_simple:.1f} s ({self._t('r_simple_tag')})\n", "muted")
        t.insert("end", f"{self._t('r_rule500')}: {r500:.1f} s | 300: {r300:.1f} s\n", "muted")
        t.insert("end", "──────────────────────────────────\n", "muted")
        t.insert("end", f"{self._t('r_time_rot')}: {format_duration(p['exp'])} ({rot_deg:.2f}°)\n", "normal")
        t.insert("end", f"{self._t('r_trail')}: {trail_str}\n", "normal")
        t.insert("end", f"{self._t('r_rating')}: {status_txt}", status_tag)
        t.config(state="disabled")

        c = self.canvas
        c.delete("all")
        w = max(200, c.winfo_width())
        h = max(200, c.winfo_height())

        mode = self.view_mode_var.get()
        if mode == "auto":
            mode = "startrails" if p["exp"] >= 60.0 else "npf"

        if mode == "npf":
            self._draw_viz_npf(c, w, h, pitch_um, airy_px, trail_px, npf_k1, npf_k1_trail_px, status_col, halo_col)
        else:
            self._draw_viz_startrails(c, w, h, p)

    def _draw_viz_npf(
        self,
        c: tk.Canvas,
        w: int,
        h: int,
        pitch_um: float,
        airy_px: float,
        trail_px: float,
        npf_k1: float,
        npf_k1_trail_px: float,
        status_col: str,
        halo_col: str,
    ):
        c.create_text(14, 14, text=self._t("npf_hdr"), fill=PALETTE["muted"], anchor="nw", font=("Segoe UI", 9))

        pad = 42
        cols = 15
        rows = 11
        cell = min((w - 2 * pad) / cols, (h - 2 * pad - 24) / rows)
        grid_w = cols * cell
        grid_h = rows * cell
        x0 = (w - grid_w) / 2.0
        y0 = (h - grid_h) / 2.0 + 10
        cx = x0 + grid_w / 2.0
        cy = y0 + grid_h / 2.0

        # Siatka pikseli matrycy
        for i in range(cols + 1):
            x = x0 + i * cell
            c.create_line(x, y0, x, y0 + grid_h, fill=PALETTE["grid"], width=1)
        for j in range(rows + 1):
            y = y0 + j * cell
            c.create_line(x0, y, x0 + grid_w, y, fill=PALETTE["grid"], width=1)
        c.create_rectangle(x0, y0, x0 + grid_w, y0 + grid_h, outline=PALETTE["border"], width=1)

        # Podziałka 1 px (lewa) oraz limit NPF k=1 (prawa)
        ly = y0 + grid_h + 15
        c.create_line(x0, ly, x0 + cell, ly, fill=PALETTE["accent"], width=2)
        c.create_line(x0, ly - 3, x0, ly + 3, fill=PALETTE["accent"], width=1)
        c.create_line(x0 + cell, ly - 3, x0 + cell, ly + 3, fill=PALETTE["accent"], width=1)
        c.create_text(
            x0 + cell + 8, ly,
            text=f"1 px ({pitch_um:.2f} µm)", fill=PALETTE["muted"], anchor="w", font=("Segoe UI", 8)
        )
        if math.isfinite(npf_k1_trail_px):
            c.create_text(
                x0 + grid_w, ly,
                text=f"NPF k=1: {npf_k1:.1f} s ({npf_k1_trail_px:.2f} px)",
                fill=PALETTE["ok"], anchor="e", font=("Consolas", 8, "bold")
            )

        # Dyskretna wizualizacja śladu (bez przesadzonej czerwonej „parówki”)
        spot_d = max(0.38, min(1.05, airy_px * 0.72)) * cell
        draw_trail = min(trail_px, cols * 1.1) * cell if math.isfinite(trail_px) else cols * 1.1 * cell
        sx = cx - draw_trail / 2.0
        ex = cx + draw_trail / 2.0

        # Miękkie halo + cienki rdzeń
        if draw_trail >= 1.5:
            c.create_line(sx, cy, ex, cy, fill=halo_col, width=spot_d * 1.35, capstyle="round")
            c.create_line(sx, cy, ex, cy, fill=status_col, width=max(3.0, spot_d * 0.72), capstyle="round")
            c.create_line(sx, cy, ex, cy, fill="#f8fafc", width=max(1.5, spot_d * 0.30), capstyle="round")
        else:
            r_h = spot_d * 0.72
            r_m = spot_d * 0.42
            r_c = max(1.5, spot_d * 0.22)
            c.create_oval(cx - r_h, cy - r_h, cx + r_h, cy + r_h, fill=halo_col, outline="")
            c.create_oval(cx - r_m, cy - r_m, cx + r_m, cy + r_m, fill=status_col, outline="")
            c.create_oval(cx - r_c, cy - r_c, cx + r_c, cy + r_c, fill="#f8fafc", outline="")

        # Okręgi pozycji startu (t=0) i końca (t=exp) + miarka długości śladu
        ar = max(4.0, airy_px * cell * 0.5)
        c.create_oval(sx - ar, cy - ar, sx + ar, cy + ar, outline=PALETTE["accent"], width=1, dash=(3, 2))
        if draw_trail >= cell * 0.25:
            c.create_oval(ex - ar, cy - ar, ex + ar, cy + ar, outline=status_col, width=1, dash=(3, 2))
            my = cy + ar + 12
            c.create_line(sx, my, ex, my, fill=PALETTE["muted"], width=1)
            c.create_line(sx, my - 3, sx, my + 3, fill=PALETTE["muted"], width=1)
            c.create_line(ex, my - 3, ex, my + 3, fill=PALETTE["muted"], width=1)
            if math.isfinite(trail_px):
                c.create_text(cx, my + 9, text=f"{trail_px:.2f} px", fill=PALETTE["text"], font=("Consolas", 8))

        if (not math.isfinite(trail_px)) or trail_px > cols - 2:
            c.create_text(
                w / 2.0, y0 - 12, text=self._t("grid_overflow"),
                fill=PALETTE["warm"], font=("Segoe UI", 9, "bold")
            )

        # Subtelne gwiazdy referencyjne dla poczucia skali
        rng = random.Random(7)
        for _ in range(4):
            ox = rng.uniform(-grid_w * 0.36, grid_w * 0.36)
            oy = rng.choice([-1, 1]) * rng.uniform(cell * 2.4, grid_h * 0.38)
            rx0, rx1 = cx + ox - draw_trail / 2.0, cx + ox + draw_trail / 2.0
            rx0 = max(x0 + 4, min(x0 + grid_w - 4, rx0))
            rx1 = max(x0 + 4, min(x0 + grid_w - 4, rx1))
            if abs(rx1 - rx0) >= 1.5:
                c.create_line(rx0, cy + oy, rx1, cy + oy, fill="#7c96b8", width=1.5, capstyle="round")
            else:
                c.create_oval(rx0 - 1.5, cy + oy - 1.5, rx0 + 1.5, cy + oy + 1.5, fill="#b9d1ee", outline="")

    def _draw_viz_startrails(self, c: tk.Canvas, w: int, h: int, p: dict):
        def clip_segment_rect(
            x0: float, y0: float, x1: float, y1: float,
            xmin: float, ymin: float, xmax: float, ymax: float,
        ):
            dx = x1 - x0
            dy = y1 - y0
            t0, t1 = 0.0, 1.0
            for p_val, q_val in (
                (-dx, x0 - xmin),
                (dx, xmax - x0),
                (-dy, y0 - ymin),
                (dy, ymax - y0),
            ):
                if p_val == 0.0:
                    if q_val < 0.0:
                        return None
                else:
                    r = q_val / p_val
                    if p_val < 0.0:
                        if r > t1:
                            return None
                        if r > t0:
                            t0 = r
                    else:
                        if r < t0:
                            return None
                        if r < t1:
                            t1 = r
            if t0 > t1:
                return None
            return (x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy)

        def draw_label_with_bg(x: float, y: float, text: str, fill: str, anchor: str, font):
            tid = c.create_text(x, y, text=text, fill=fill, anchor=anchor, font=font)
            bbox = c.bbox(tid)
            if bbox is not None:
                bx0, by0, bx1, by1 = bbox
                bid = c.create_rectangle(
                    bx0 - 3, by0 - 1, bx1 + 3, by1 + 1,
                    fill=PALETTE["canvas"], outline="",
                )
                c.tag_lower(bid, tid)

        basis = camera_basis(p["decl"], p["lat"])
        _, _, _, zenith = basis
        alt_deg, direction = compute_target_alt_dir(p["decl"], p["lat"])

        pad_x = 18.0
        pad_top = 36.0
        pad_bot = 30.0
        avail_w = max(60.0, w - 2.0 * pad_x)
        avail_h = max(60.0, h - pad_top - pad_bot)
        frame_scale = min(avail_w / p["sw"], avail_h / p["sh"])
        fw = p["sw"] * frame_scale
        fh = p["sh"] * frame_scale
        scale_px = p["focal"] * frame_scale
        cx = w / 2.0
        cy = pad_top + avail_h / 2.0

        fx0, fy0 = cx - fw / 2.0, cy - fh / 2.0
        fx1, fy1 = cx + fw / 2.0, cy + fh / 2.0

        c.create_text(14, 14, text=self._t("trails_hdr"), fill=PALETTE["muted"], anchor="nw", font=("Segoe UI", 9))

        half_u_frame = (p["sw"] / 2.0) / p["focal"]
        half_v_frame = (p["sh"] / 2.0) / p["focal"]
        span_u = min(1.8, half_u_frame * 1.45)
        span_v = min(1.5, half_v_frame * 1.45)

        exp_sec = p["exp"]
        rot_deg_total = math.degrees(SIDEREAL_OMEGA * exp_sec)
        steps = max(36, min(360, int(rot_deg_total * 2.0) + 36))
        rng = random.Random(42)

        def flush_seg(pts: list[float], above: bool, col: str, width: float):
            if len(pts) >= 4:
                if above:
                    c.create_line(*pts, fill=col, width=width, capstyle="butt", joinstyle="round")
                else:
                    c.create_line(*pts, fill="#24303e", width=1, dash=(2, 3), joinstyle="round")

        jump_limit_sq = (max(w, h) * 0.45) ** 2
        for _ in range(95):
            u0 = rng.uniform(-span_u, span_u)
            v0 = rng.uniform(-span_v, span_v)
            star_col = rng.choice(self._star_palette)
            star_w = rng.choice([1.0, 1.0, 1.5, 2.0])
            ha0, dec_s = screen_to_ha_dec(u0, v0, basis)

            pts: list[float] = []
            cur_above = None
            prev_xy = None
            start_xy = None
            start_above = False

            for i in range(steps + 1):
                t = exp_sec * (i / steps)
                sv = sky_vec(ha0 + SIDEREAL_OMEGA * t, dec_s)
                above = (sv[0] * zenith[0] + sv[1] * zenith[1] + sv[2] * zenith[2]) >= 0.0
                proj = project_vec(sv, basis)
                if proj is None:
                    flush_seg(pts, bool(cur_above), star_col, star_w)
                    pts, cur_above, prev_xy = [], None, None
                    continue

                px = cx + proj[0] * scale_px
                py = cy - proj[1] * scale_px
                if i == 0:
                    start_xy = (px, py)
                    start_above = above
                    prev_xy = (px, py)
                    continue

                if prev_xy is None:
                    prev_xy = (px, py)
                    continue

                dx = px - prev_xy[0]
                dy = py - prev_xy[1]
                if (dx * dx + dy * dy) > jump_limit_sq:
                    flush_seg(pts, bool(cur_above), star_col, star_w)
                    pts, cur_above = [], None
                    prev_xy = (px, py)
                    continue

                clipped = clip_segment_rect(prev_xy[0], prev_xy[1], px, py, fx0, fy0, fx1, fy1)
                prev_xy = (px, py)
                if clipped is None:
                    flush_seg(pts, bool(cur_above), star_col, star_w)
                    pts, cur_above = [], None
                    continue

                cx0, cy0, cx1, cy1 = clipped
                if abs(cx1 - cx0) < 1e-4 and abs(cy1 - cy0) < 1e-4:
                    continue

                if (
                    len(pts) == 0
                    or cur_above != above
                    or abs(cx0 - pts[-2]) > 0.5
                    or abs(cy0 - pts[-1]) > 0.5
                ):
                    flush_seg(pts, bool(cur_above), star_col, star_w)
                    pts = [cx0, cy0, cx1, cy1]
                    cur_above = above
                else:
                    pts.extend((cx1, cy1))

            flush_seg(pts, bool(cur_above), star_col, star_w)

            if start_xy is not None and start_above:
                sx, sy = start_xy
                r = 1.2 + star_w * 0.45
                if (fx0 + r) <= sx <= (fx1 - r) and (fy0 + r) <= sy <= (fy1 - r):
                    c.create_oval(sx - r, sy - r, sx + r, sy + r, fill="#ffffff", outline="")

        # Linia horyzontu przycięta do ramki kadru
        if self.show_horizon_var.get():
            lat_rad = math.radians(max(-89.9, min(89.9, p["lat"])))
            e1 = (0.0, 1.0, 0.0)
            e2 = (-math.sin(lat_rad), 0.0, math.cos(lat_rad))
            h_pts: list[float] = []
            prev_hxy = None
            h_label_pos = None
            steps_h = 240
            for i in range(steps_h + 1):
                ang = 2.0 * math.pi * (i / steps_h)
                ca, sa = math.cos(ang), math.sin(ang)
                hv = (ca * e1[0] + sa * e2[0], ca * e1[1] + sa * e2[1], ca * e1[2] + sa * e2[2])
                proj = project_vec(hv, basis)
                if proj is None:
                    if len(h_pts) >= 4:
                        c.create_line(*h_pts, fill=PALETTE["horizon"], width=1.5, dash=(6, 4))
                    h_pts, prev_hxy = [], None
                    continue
                hx = cx + proj[0] * scale_px
                hy = cy - proj[1] * scale_px
                if prev_hxy is None:
                    prev_hxy = (hx, hy)
                    continue
                dx = hx - prev_hxy[0]
                dy = hy - prev_hxy[1]
                if (dx * dx + dy * dy) > jump_limit_sq:
                    if len(h_pts) >= 4:
                        c.create_line(*h_pts, fill=PALETTE["horizon"], width=1.5, dash=(6, 4))
                    h_pts = []
                    prev_hxy = (hx, hy)
                    continue

                clipped = clip_segment_rect(prev_hxy[0], prev_hxy[1], hx, hy, fx0, fy0, fx1, fy1)
                prev_hxy = (hx, hy)
                if clipped is None:
                    if len(h_pts) >= 4:
                        c.create_line(*h_pts, fill=PALETTE["horizon"], width=1.5, dash=(6, 4))
                    h_pts = []
                    continue

                cx0, cy0, cx1, cy1 = clipped
                if len(h_pts) == 0 or abs(cx0 - h_pts[-2]) > 0.5 or abs(cy0 - h_pts[-1]) > 0.5:
                    if len(h_pts) >= 4:
                        c.create_line(*h_pts, fill=PALETTE["horizon"], width=1.5, dash=(6, 4))
                    h_pts = [cx0, cy0, cx1, cy1]
                else:
                    h_pts.extend((cx1, cy1))

                if h_label_pos is None and (fx0 + 12 <= cx0 <= fx1 - 125) and (fy0 + 20 <= cy0 <= fy1 - 14):
                    h_label_pos = (cx0, cy0)

            if len(h_pts) >= 4:
                c.create_line(*h_pts, fill=PALETTE["horizon"], width=1.5, dash=(6, 4))
            if h_label_pos is not None:
                draw_label_with_bg(
                    h_label_pos[0], h_label_pos[1] - 10,
                    f"{self._t('horizon_label')} ({p['lat']:+.1f}°)",
                    PALETTE["horizon"], "w", ("Segoe UI", 8, "bold"),
                )

        # Ramka kadru matrycy rysowana na wierzchu
        c.create_rectangle(fx0, fy0, fx1, fy1, outline=PALETTE["frame"], width=1.5)

        # Bieguny niebieskie w bezpiecznym obszarze między nagłówkiem a stopką
        if self.show_pole_var.get():
            for pole_z, label_key in ((1.0, "pole_label_n"), (-1.0, "pole_label_s")):
                pole_vec = (0.0, 0.0, pole_z)
                pole = project_vec(pole_vec, basis)
                if pole is not None:
                    px = cx + pole[0] * scale_px
                    py = cy - pole[1] * scale_px
                    if 16 <= px <= w - 16 and pad_top + 4 <= py <= h - pad_bot - 4:
                        above_p = (pole_vec[2] * zenith[2]) >= -1e-6
                        col = PALETTE["warm"] if above_p else PALETTE["muted"]
                        lbl = self._t(label_key) if above_p else f"{self._t(label_key)} ({self._t('below_horizon')})"
                        c.create_oval(px - 5, py - 5, px + 5, py + 5, outline=col, width=1.5)
                        c.create_line(px - 9, py, px + 9, py, fill=col, width=1)
                        c.create_line(px, py - 9, px, py + 9, fill=col, width=1)
                        anchor_x = "e" if px > w - 150 else "w"
                        lx = px - 10 if anchor_x == "e" else px + 10
                        ly = py + 12 if py < pad_top + 18 else py - 10
                        draw_label_with_bg(lx, ly, lbl, col, anchor_x, ("Segoe UI", 8, "bold"))

        # Podpisy pod ramką kadru
        lbl_left_x = fx0 if fw >= 360 else 14
        lbl_right_x = fx1 if fw >= 360 else w - 14
        c.create_text(
            lbl_left_x, fy1 + 6,
            text=f"{self._t('frame_tag')} — {p['focal']:g} mm ({p['sw']:.1f}×{p['sh']:.1f} mm)",
            fill=PALETTE["muted"], anchor="nw", font=("Segoe UI", 8),
        )
        c.create_text(
            lbl_right_x, fy1 + 6,
            text=self._t("dashed_lbl"),
            fill=PALETTE["muted"], anchor="ne", font=("Segoe UI", 7),
        )

        # Podpis czasu, kierunku kompasowego i wysokości celu w górnym pasku
        alt_txt = f"{alt_deg:.1f}°"
        if alt_deg < 0.0:
            alt_txt += f" ({self._t('below_horizon')})"
        dir_txt = (
            f"{format_duration(p['exp'])} | {self._t('dir_lbl')} {direction} | "
            f"{self._t('alt_lbl')} {alt_txt} | δ={p['decl']:+.0f}°"
        )
        c.create_text(
            w - 14, 14, text=dir_txt,
            fill=PALETTE["warn"] if alt_deg < 0.0 else PALETTE["muted"],
            anchor="ne", font=("Segoe UI", 8, "bold" if alt_deg < 0.0 else "normal"),
        )


def open_tool(parent=None, lang=None):
    """[PL] Punkt wejścia modułu zgodny z SAKS Beta. / [EN] SAKS Beta entry point."""
    if not _verify_session(parent=parent):
        return None
    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    _fit_window_geometry(window)
    app = PhotoPlannerApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


def main():
    if open_tool() is None:
        sys.exit(0)


if __name__ == "__main__":
    main()