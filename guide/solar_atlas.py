#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Scientific & Educational Module: Solar System Atlas
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Interaktywny atlas Układu Słonecznego z silnikiem efemeryd Keplera (J2000.0),
     telemetrią orbitalną na żywo, fizyką planetarną IAU/NASA oraz obsługą
     Słońca, 8 planet i 5 największych planet karłowatych (Ceres, Pluton,
     Haumea, Makemake, Eris).
[EN] Interactive Solar System Atlas featuring a Keplerian ephemeris engine
     (J2000.0), live orbital telemetry, IAU/NASA planetary physics, and data
     for the Sun, 8 planets, and 5 largest dwarf planets (Ceres, Pluto,
     Haumea, Makemake, Eris).

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import argparse
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser


# Systemowe ścieżki zapisu danych / System data storage paths
_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "data").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

DATA_DIR = BASE_DIR / "data"
EPOCHS_FILE = DATA_DIR / "solar_atlas_epochs.json"

# Stałe astronomiczne i fizyczne (IAU 2012 / CODATA) / Astronomical & physical constants
AU_KM = 149597870.7               # 1 AU dokładnie w km / Exact IAU 2012 AU in km
C_KM_S = 299792.458               # Prędkość światła w próżni [km/s] / Speed of light
MU_SUN = 1.32712440018e11         # Parametr grawitacyjny Słońca GM [km^3/s^2]
GAUSS_K_DEG = 0.9856076686        # Stała Gaussa w stopniach/dobę / Gaussian constant [deg/day]
J2000_JD = 2451545.0              # Epoka J2000.0 (2000-01-01 12:00:00 TT/UTC)
EARTH_G = 9.80665                 # Standardowe przyspieszenie ziemskie [m/s^2]

# Adresy zewnętrznego panelu obserwacyjnego NASA / External NASA live dashboard URLs
NASA_PORTAL_URLS = {
    "pl": "https://kajotte-studio.com/nasa0_pl.html",
    "en": "https://kajotte-studio.com/nasa0_en.html"
}

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
BG_INPUT = "#141b26"
GRID_COLOR = "#1c2533"
ORBIT_COLOR = "#263347"
ORBIT_DWARF_COLOR = "#222b3a"
ORBIT_ACTIVE = "#38bdf8"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BORDER_COLOR = "#334155"


# Baza parametrów orbitalnych (J2000.0) i fizycznych (IAU / NASA Fact Sheets)
# Orbital (J2000.0) and physical database (IAU / NASA Planetary Fact Sheets)
SOLAR_BODIES = [
    {
        "id": "sun",
        "category": "star",
        "name": {"pl": "Słońce", "en": "Sun"},
        "type": {"pl": "Gwiazda ciągu głównego (G2V)", "en": "Main-sequence star (G2V)"},
        "color": "#fbbf24",
        "radius_px": 9,
        "a": 0.0, "e": 0.0, "i": 0.0, "Omega": 0.0, "varpi": 0.0, "L0": 0.0,
        "da": 0.0, "de": 0.0, "di": 0.0, "dOmega": 0.0, "dvarpi": 0.0, "dL": 0.0,
        "sidereal_period_days": 0.0,
        "synodic_period_days": None,
        "radius_km": 696340.0,
        "radius_earth": 109.2,
        "mass_kg": "1.9885 × 10³⁰",
        "mass_earth": "332 946",
        "density_gcm3": 1.408,
        "gravity_ms2": 274.0,
        "escape_kms": 617.7,
        "rotation_hours": 609.12,
        "axial_tilt_deg": 7.25,
        "albedo": 0.00,
        "temp_k": 5772,
        "moons": 0,
        "atmosphere": {
            "pl": "73.5% H, 24.9% He, 1.6% pierwiastki cięższe (fotosfera / korona)",
            "en": "73.5% H, 24.9% He, 1.6% heavier elements (photosphere / corona)"
        },
        "notes": {
            "pl": "Zawiera 99.86% całkowitej masy Układu Słonecznego. Okrąża centrum Drogi Mlecznej z prędkością ok. 220 km/s.",
            "en": "Contains 99.86% of the Solar System's total mass. Orbits the Milky Way center at ~220 km/s."
        }
    },
    {
        "id": "mercury",
        "category": "planet",
        "name": {"pl": "Merkury", "en": "Mercury"},
        "type": {"pl": "Planeta skalista", "en": "Terrestrial planet"},
        "color": "#a8a29e",
        "radius_px": 4,
        "a": 0.38709893, "e": 0.20563069, "i": 7.00487,
        "Omega": 48.33167, "varpi": 77.45645, "L0": 252.25084,
        "da": 0.00000066, "de": 0.00002527, "di": -0.00594749,
        "dOmega": -0.12534081, "dvarpi": 0.16047689, "dL": 149472.67411175,
        "sidereal_period_days": 87.969,
        "synodic_period_days": 115.88,
        "radius_km": 2439.7,
        "radius_earth": 0.383,
        "mass_kg": "3.3011 × 10²³",
        "mass_earth": "0.0553",
        "density_gcm3": 5.427,
        "gravity_ms2": 3.70,
        "escape_kms": 4.25,
        "rotation_hours": 1407.6,
        "axial_tilt_deg": 0.034,
        "albedo": 0.088,
        "temp_k": 440,
        "moons": 0,
        "atmosphere": {
            "pl": "Śladowa egzosfera: O₂, Na, H₂, He, K (ciśnienie < 10⁻¹⁴ bar)",
            "en": "Trace exosphere: O₂, Na, H₂, He, K (pressure < 10⁻¹⁴ bar)"
        },
        "notes": {
            "pl": "Największy mimośród orbity wśród planet (0.206) oraz rezonans spinowo-orbitalny 3:2.",
            "en": "Highest orbital eccentricity among major planets (0.206) and a 3:2 spin-orbit resonance."
        }
    },
    {
        "id": "venus",
        "category": "planet",
        "name": {"pl": "Wenus", "en": "Venus"},
        "type": {"pl": "Planeta skalista", "en": "Terrestrial planet"},
        "color": "#fde68a",
        "radius_px": 5,
        "a": 0.72333199, "e": 0.00677323, "i": 3.39471,
        "Omega": 76.68069, "varpi": 131.53298, "L0": 181.97973,
        "da": 0.00000092, "de": -0.00004938, "di": -0.00078890,
        "dOmega": -0.27769418, "dvarpi": -0.00268329, "dL": 58517.81538729,
        "sidereal_period_days": 224.701,
        "synodic_period_days": 583.92,
        "radius_km": 6051.8,
        "radius_earth": 0.949,
        "mass_kg": "4.8675 × 10²⁴",
        "mass_earth": "0.815",
        "density_gcm3": 5.243,
        "gravity_ms2": 8.87,
        "escape_kms": 10.36,
        "rotation_hours": -5832.5,
        "axial_tilt_deg": 177.36,
        "albedo": 0.689,
        "temp_k": 737,
        "moons": 0,
        "atmosphere": {
            "pl": "96.5% CO₂, 3.5% N₂, chmury H₂SO₄ (ciśnienie powierzchniowe 92 bar)",
            "en": "96.5% CO₂, 3.5% N₂, H₂SO₄ clouds (surface pressure 92 bar)"
        },
        "notes": {
            "pl": "Najbardziej kołowa orbita spośród planet (e = 0.0068). Obrót wsteczny trwa dłużej niż rok wenusjański.",
            "en": "Most circular orbit of all planets (e = 0.0068). Retrograde rotation takes longer than its orbital year."
        }
    },
    {
        "id": "earth",
        "category": "planet",
        "name": {"pl": "Ziemia", "en": "Earth"},
        "type": {"pl": "Planeta skalista", "en": "Terrestrial planet"},
        "color": "#38bdf8",
        "radius_px": 5,
        "a": 1.00000011, "e": 0.01671022, "i": 0.00005,
        "Omega": -11.26064, "varpi": 102.94719, "L0": 100.46435,
        "da": -0.00000005, "de": -0.00003804, "di": -0.01294668,
        "dOmega": -0.24122500, "dvarpi": 0.32327364, "dL": 35999.37244981,
        "sidereal_period_days": 365.256,
        "synodic_period_days": None,
        "radius_km": 6371.0,
        "radius_earth": 1.000,
        "mass_kg": "5.9722 × 10²⁴",
        "mass_earth": "1.000",
        "density_gcm3": 5.514,
        "gravity_ms2": 9.807,
        "escape_kms": 11.186,
        "rotation_hours": 23.9345,
        "axial_tilt_deg": 23.439,
        "albedo": 0.367,
        "temp_k": 288,
        "moons": 1,
        "atmosphere": {
            "pl": "78.08% N₂, 20.95% O₂, 0.93% Ar, 0.04% CO₂ (ciśnienie 1.013 bar)",
            "en": "78.08% N₂, 20.95% O₂, 0.93% Ar, 0.04% CO₂ (pressure 1.013 bar)"
        },
        "notes": {
            "pl": "Najgęstsza planeta Układu Słonecznego (5.514 g/cm³) i układ odniesienia dla pomiarów geocentrycznych.",
            "en": "Densest planet in the Solar System (5.514 g/cm³) and reference frame for geocentric telemetry."
        }
    },
    {
        "id": "mars",
        "category": "planet",
        "name": {"pl": "Mars", "en": "Mars"},
        "type": {"pl": "Planeta skalista", "en": "Terrestrial planet"},
        "color": "#f97316",
        "radius_px": 4,
        "a": 1.52366231, "e": 0.09341233, "i": 1.85061,
        "Omega": 49.57854, "varpi": 336.04084, "L0": 355.45332,
        "da": -0.00007221, "de": 0.00011902, "di": -0.00813131,
        "dOmega": -0.29257343, "dvarpi": 0.44441088, "dL": 19140.30268499,
        "sidereal_period_days": 686.980,
        "synodic_period_days": 779.94,
        "radius_km": 3389.5,
        "radius_earth": 0.532,
        "mass_kg": "6.4171 × 10²³",
        "mass_earth": "0.107",
        "density_gcm3": 3.933,
        "gravity_ms2": 3.721,
        "escape_kms": 5.027,
        "rotation_hours": 24.6229,
        "axial_tilt_deg": 25.19,
        "albedo": 0.170,
        "temp_k": 210,
        "moons": 2,
        "atmosphere": {
            "pl": "95.3% CO₂, 2.7% N₂, 1.6% Ar (ciśnienie średnie 0.0064 bar)",
            "en": "95.3% CO₂, 2.7% N₂, 1.6% Ar (mean pressure 0.0064 bar)"
        },
        "notes": {
            "pl": "Wyraźna eliptyczność orbity (e = 0.093) powoduje silne zróżnicowanie odległości opozycji (55–101 mln km).",
            "en": "Pronounced orbital eccentricity (e = 0.093) causes wide variation in opposition distances (55–101M km)."
        }
    },
    {
        "id": "ceres",
        "category": "dwarf",
        "name": {"pl": "Ceres", "en": "Ceres"},
        "type": {"pl": "Planeta karłowata (Pas Planetoid)", "en": "Dwarf planet (Asteroid Belt)"},
        "color": "#94a3b8",
        "radius_px": 3,
        "a": 2.7665, "e": 0.0785, "i": 10.587,
        "Omega": 80.393, "varpi": 153.815, "L0": 104.895,
        "da": 0.0, "de": 0.0, "di": 0.0,
        "dOmega": 0.0, "dvarpi": 0.0, "dL": GAUSS_K_DEG * 36525.0 / (2.7665 ** 1.5),
        "sidereal_period_days": 1680.5,
        "synodic_period_days": 466.7,
        "radius_km": 469.7,
        "radius_earth": 0.074,
        "mass_kg": "9.3835 × 10²⁰",
        "mass_earth": "0.000157",
        "density_gcm3": 2.162,
        "gravity_ms2": 0.28,
        "escape_kms": 0.51,
        "rotation_hours": 9.074,
        "axial_tilt_deg": 4.0,
        "albedo": 0.090,
        "temp_k": 168,
        "moons": 0,
        "atmosphere": {
            "pl": "Przejściowa egzosfera pary wodnej (sublimacja lodu wodnego)",
            "en": "Transient water-vapor exosphere (water ice sublimation)"
        },
        "notes": {
            "pl": "Największy obiekt głównego pasa planetoid między Marsem a Jowiszem; zawiera ok. 1/3 masy całego pasa.",
            "en": "Largest body in the main asteroid belt between Mars and Jupiter, accounting for ~1/3 of the belt's mass."
        }
    },
    {
        "id": "jupiter",
        "category": "planet",
        "name": {"pl": "Jowisz", "en": "Jupiter"},
        "type": {"pl": "Gazowy olbrzym", "en": "Gas giant"},
        "color": "#fdba74",
        "radius_px": 8,
        "a": 5.20336301, "e": 0.04839266, "i": 1.30530,
        "Omega": 100.55615, "varpi": 14.75385, "L0": 34.40438,
        "da": 0.00060737, "de": -0.00012880, "di": -0.00415472,
        "dOmega": 0.20469106, "dvarpi": 0.21252668, "dL": 3034.74612775,
        "sidereal_period_days": 4332.59,
        "synodic_period_days": 398.88,
        "radius_km": 69911.0,
        "radius_earth": 10.97,
        "mass_kg": "1.8982 × 10²⁷",
        "mass_earth": "317.8",
        "density_gcm3": 1.326,
        "gravity_ms2": 24.79,
        "escape_kms": 59.5,
        "rotation_hours": 9.925,
        "axial_tilt_deg": 3.13,
        "albedo": 0.538,
        "temp_k": 165,
        "moons": 95,
        "atmosphere": {
            "pl": "89.8% H₂, 10.2% He, śladowe CH₄, NH₃, H₂O (poziom 1 bar)",
            "en": "89.8% H₂, 10.2% He, trace CH₄, NH₃, H₂O (1 bar level)"
        },
        "notes": {
            "pl": "Masywniejszy 2.5-krotnie od wszystkich pozostałych planet razem wziętych; najszybsza rotacja (9h 55m).",
            "en": "2.5 times more massive than all other planets combined; fastest planetary rotation (9h 55m)."
        }
    },
    {
        "id": "saturn",
        "category": "planet",
        "name": {"pl": "Saturn", "en": "Saturn"},
        "type": {"pl": "Gazowy olbrzym", "en": "Gas giant"},
        "color": "#fde047",
        "radius_px": 7,
        "a": 9.53707032, "e": 0.05415060, "i": 2.48446,
        "Omega": 113.71504, "varpi": 92.43194, "L0": 49.94432,
        "da": -0.00301530, "de": -0.00036762, "di": 0.00611144,
        "dOmega": -0.28867794, "dvarpi": -0.41897216, "dL": 1222.49362201,
        "sidereal_period_days": 10759.22,
        "synodic_period_days": 378.09,
        "radius_km": 58232.0,
        "radius_earth": 9.14,
        "mass_kg": "5.6834 × 10²⁶",
        "mass_earth": "95.16",
        "density_gcm3": 0.687,
        "gravity_ms2": 10.44,
        "escape_kms": 35.5,
        "rotation_hours": 10.656,
        "axial_tilt_deg": 26.73,
        "albedo": 0.499,
        "temp_k": 134,
        "moons": 146,
        "atmosphere": {
            "pl": "96.3% H₂, 3.25% He, 0.45% CH₄, śladowy amoniak",
            "en": "96.3% H₂, 3.25% He, 0.45% CH₄, trace ammonia"
        },
        "notes": {
            "pl": "Średnia gęstość mniejsza od gęstości wody (0.687 g/cm³); rozbudowany system pierścieni lodu wodnego.",
            "en": "Mean density lower than liquid water (0.687 g/cm³); extensive system of water-ice rings."
        }
    },
    {
        "id": "uranus",
        "category": "planet",
        "name": {"pl": "Uran", "en": "Uranus"},
        "type": {"pl": "Lodowy olbrzym", "en": "Ice giant"},
        "color": "#67e8f9",
        "radius_px": 6,
        "a": 19.19126393, "e": 0.04716771, "i": 0.76986,
        "Omega": 74.22988, "varpi": 170.96424, "L0": 313.23218,
        "da": 0.00152025, "de": -0.00019150, "di": -0.00209293,
        "dOmega": 0.04240589, "dvarpi": 0.40805281, "dL": 428.48202785,
        "sidereal_period_days": 30688.5,
        "synodic_period_days": 369.66,
        "radius_km": 25362.0,
        "radius_earth": 3.98,
        "mass_kg": "8.6810 × 10²⁵",
        "mass_earth": "14.54",
        "density_gcm3": 1.270,
        "gravity_ms2": 8.69,
        "escape_kms": 21.3,
        "rotation_hours": -17.24,
        "axial_tilt_deg": 97.77,
        "albedo": 0.488,
        "temp_k": 76,
        "moons": 28,
        "atmosphere": {
            "pl": "82.5% H₂, 15.2% He, 2.3% CH₄ (absorpcja czerwieni daje barwę cyjanową)",
            "en": "82.5% H₂, 15.2% He, 2.3% CH₄ (red absorption creates cyan hue)"
        },
        "notes": {
            "pl": "Oś obrotu nachylona pod kątem 97.77° — planeta toczy się niemal w płaszczyźnie swojej orbity.",
            "en": "Axial tilt of 97.77° causes the planet to roll nearly sideways along its orbital plane."
        }
    },
    {
        "id": "neptune",
        "category": "planet",
        "name": {"pl": "Neptun", "en": "Neptune"},
        "type": {"pl": "Lodowy olbrzym", "en": "Ice giant"},
        "color": "#60a5fa",
        "radius_px": 6,
        "a": 30.06896348, "e": 0.00858587, "i": 1.76917,
        "Omega": 131.72169, "varpi": 44.97135, "L0": 304.88003,
        "da": -0.00125196, "de": 0.00002514, "di": -0.00364700,
        "dOmega": -0.00508664, "dvarpi": -0.32256464, "dL": 218.45945325,
        "sidereal_period_days": 60195.0,
        "synodic_period_days": 367.49,
        "radius_km": 24622.0,
        "radius_earth": 3.86,
        "mass_kg": "1.02413 × 10²⁶",
        "mass_earth": "17.15",
        "density_gcm3": 1.638,
        "gravity_ms2": 11.15,
        "escape_kms": 23.5,
        "rotation_hours": 16.11,
        "axial_tilt_deg": 28.32,
        "albedo": 0.442,
        "temp_k": 72,
        "moons": 16,
        "atmosphere": {
            "pl": "80.0% H₂, 19.0% He, 1.5% CH₄; najsilniejsze wiatry (ponad 2100 km/h)",
            "en": "80.0% H₂, 19.0% He, 1.5% CH₄; fastest sustained winds (> 2,100 km/h)"
        },
        "notes": {
            "pl": "Najdalsza z głównych planet (30.07 AU); odkryta w 1846 r. na podstawie obliczeń zaburzeń orbity Urana.",
            "en": "Outermost major planet (30.07 AU); discovered in 1846 via mathematical predictions of Uranus perturbations."
        }
    },
    {
        "id": "pluto",
        "category": "dwarf",
        "name": {"pl": "Pluton", "en": "Pluto"},
        "type": {"pl": "Planeta karłowata (Pas Kuipera)", "en": "Dwarf planet (Kuiper Belt)"},
        "color": "#e2b49a",
        "radius_px": 3,
        "a": 39.48168677, "e": 0.24880766, "i": 17.14175,
        "Omega": 110.30347, "varpi": 224.06676, "L0": 238.92881,
        "da": -0.00076912, "de": 0.00006465, "di": 0.01107148,
        "dOmega": -0.01183482, "dvarpi": -0.04062942, "dL": 145.20780515,
        "sidereal_period_days": 90560.0,
        "synodic_period_days": 366.73,
        "radius_km": 1188.3,
        "radius_earth": 0.186,
        "mass_kg": "1.303 × 10²²",
        "mass_earth": "0.00218",
        "density_gcm3": 1.854,
        "gravity_ms2": 0.62,
        "escape_kms": 1.21,
        "rotation_hours": -153.29,
        "axial_tilt_deg": 122.53,
        "albedo": 0.520,
        "temp_k": 44,
        "moons": 5,
        "atmosphere": {
            "pl": "Rozrzedzona atmosfera N₂, CH₄, CO (ciśnienie ~10 μbar)",
            "en": "Tenuous N₂, CH₄, CO atmosphere (surface pressure ~10 μbar)"
        },
        "notes": {
            "pl": "Największy znany obiekt Pasa Kuipera pod względem promienia; w peryhelium (29.66 AU) zbliża się bardziej niż Neptun.",
            "en": "Largest known Kuiper Belt object by radius; at perihelion (29.66 AU) comes closer to the Sun than Neptune."
        }
    },
    {
        "id": "haumea",
        "category": "dwarf",
        "name": {"pl": "Haumea", "en": "Haumea"},
        "type": {"pl": "Planeta karłowata (Pas Kuipera)", "en": "Dwarf planet (Kuiper Belt)"},
        "color": "#cbd5e1",
        "radius_px": 3,
        "a": 43.13, "e": 0.195, "i": 28.21,
        "Omega": 122.1, "varpi": 361.1, "L0": 206.1,
        "da": 0.0, "de": 0.0, "di": 0.0,
        "dOmega": 0.0, "dvarpi": 0.0, "dL": GAUSS_K_DEG * 36525.0 / (43.13 ** 1.5),
        "sidereal_period_days": 103468.0,
        "synodic_period_days": 366.55,
        "radius_km": 798.0,
        "radius_earth": 0.125,
        "mass_kg": "4.006 × 10²¹",
        "mass_earth": "0.00067",
        "density_gcm3": 1.885,
        "gravity_ms2": 0.40,
        "escape_kms": 0.84,
        "rotation_hours": 3.915,
        "axial_tilt_deg": 126.0,
        "albedo": 0.660,
        "temp_k": 50,
        "moons": 2,
        "atmosphere": {
            "pl": "Brak wykrytej atmosfery; powierzchnia pokryta krystalicznym lodem H₂O",
            "en": "No detected atmosphere; surface coated in crystalline H₂O ice"
        },
        "notes": {
            "pl": "Najszybciej rotujące duże ciało Układu Słonecznego (okres 3.92 h), spłaszczone w elipsoidę trójosiową z pierścieniem.",
            "en": "Fastest rotating large body in the Solar System (3.92 h period), deformed into a triaxial ellipsoid with a ring."
        }
    },
    {
        "id": "makemake",
        "category": "dwarf",
        "name": {"pl": "Makemake", "en": "Makemake"},
        "type": {"pl": "Planeta karłowata (Pas Kuipera)", "en": "Dwarf planet (Kuiper Belt)"},
        "color": "#fca5a5",
        "radius_px": 3,
        "a": 45.43, "e": 0.161, "i": 28.98,
        "Omega": 79.6, "varpi": 374.4, "L0": 166.4,
        "da": 0.0, "de": 0.0, "di": 0.0,
        "dOmega": 0.0, "dvarpi": 0.0, "dL": GAUSS_K_DEG * 36525.0 / (45.43 ** 1.5),
        "sidereal_period_days": 111845.0,
        "synodic_period_days": 366.45,
        "radius_km": 715.0,
        "radius_earth": 0.112,
        "mass_kg": "3.1 × 10²¹",
        "mass_earth": "0.00052",
        "density_gcm3": 1.70,
        "gravity_ms2": 0.57,
        "escape_kms": 0.80,
        "rotation_hours": 22.83,
        "axial_tilt_deg": 29.0,
        "albedo": 0.810,
        "temp_k": 40,
        "moons": 1,
        "atmosphere": {
            "pl": "Brak stałej atmosfery (poniżej 12 nbar); lód metanowy i etanowy",
            "en": "No permanent global atmosphere (< 12 nbar); methane and ethane ices"
        },
        "notes": {
            "pl": "Drugi najjaśniejszy obiekt Pasa Kuipera po Plutonie (albedo 0.81), klasyczny kubewano bez rezonansu z Neptunem.",
            "en": "Second brightest Kuiper Belt object after Pluto (albedo 0.81), a classical cubewano non-resonant with Neptune."
        }
    },
    {
        "id": "eris",
        "category": "dwarf",
        "name": {"pl": "Eris", "en": "Eris"},
        "type": {"pl": "Planeta karłowata (Dysk Rozproszony)", "en": "Dwarf planet (Scattered Disc)"},
        "color": "#e0e7ff",
        "radius_px": 3,
        "a": 67.864, "e": 0.436, "i": 44.04,
        "Omega": 35.95, "varpi": 187.59, "L0": 25.09,
        "da": 0.0, "de": 0.0, "di": 0.0,
        "dOmega": 0.0, "dvarpi": 0.0, "dL": GAUSS_K_DEG * 36525.0 / (67.864 ** 1.5),
        "sidereal_period_days": 204199.0,
        "synodic_period_days": 365.91,
        "radius_km": 1163.0,
        "radius_earth": 0.182,
        "mass_kg": "1.6466 × 10²²",
        "mass_earth": "0.00276",
        "density_gcm3": 2.43,
        "gravity_ms2": 0.82,
        "escape_kms": 1.38,
        "rotation_hours": 25.9,
        "axial_tilt_deg": 78.0,
        "albedo": 0.960,
        "temp_k": 42,
        "moons": 1,
        "atmosphere": {
            "pl": "Zamarznięta otoczka N₂ i CH₄ (sublimuje wyłącznie blisko peryhelium 38 AU)",
            "en": "Frozen N₂ and CH₄ frost (sublimates only near perihelion at 38 AU)"
        },
        "notes": {
            "pl": "Najmasywniejsza znana planeta karłowata (o 27% masywniejsza od Plutona); silnie nachylona orbita (44.04°).",
            "en": "Most massive known dwarf planet (27% more massive than Pluto); highly inclined orbit (44.04°)."
        }
    }
]

BODY_BY_ID = {body["id"]: body for body in SOLAR_BODIES}

# Predefiniowane epoki referencyjne / Predefined astronomical reference epochs
PRESET_EPOCHS = [
    {"utc": "2000-01-01 12:00", "label": "Epoka J2000.0 (Standard IAU)"},
    {"utc": "2015-07-14 11:49", "label": "Przelot New Horizons obok Plutona"},
    {"utc": "2015-03-06 12:39", "label": "Wejście sondy Dawn na orbitę Ceres"}
]

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Atlas Układu Słonecznego",
        "subtitle": "Efemerydy Keplera (J2000.0), telemetria orbitalna oraz baza fizyczna IAU / NASA",
        "btn_close": "Zamknij",
        "scale_log": "Skala logarytmiczna",
        "scale_lin": "Skala rzeczywista (AU)",
        "chk_dwarfs": "Planety karłowate (5)",
        "chk_orbits": "Elipsy orbit",
        "chk_labels": "Etykiety",
        "zoom_label": "Zoom:",
        "epoch_utc_label": "Epoka UTC:",
        "btn_now": "Teraz UTC",
        "btn_set_date": "Ustaw",
        "invalid_date_title": "Nieprawidłowy format daty",
        "invalid_date_msg": "Wprowadź datę w formacie RRRR-MM-DD GG:MM (np. 2026-12-16 12:00).",
        "select_body_label": "Obiekt astronomiczny:",
        "tab_telemetry": "Telemetria i orbita",
        "tab_physics": "Fizyka i atmosfera",
        "tab_calc": "Kalkulator i epoki",
        "sec_live": "Telemetria na żywo dla wybranej epoki",
        "sec_elements": "Elementy orbitalne (IAU / JPL)",
        "sec_phys": "Parametry fizyczne i termiczne",
        "sec_atmo": "Atmosfera i charakterystyka naukowa",
        "sec_calc": "Kalkulator fizyki planetarnej",
        "sec_epochs": "Zapisane epoki w data/solar_atlas_epochs.json",
        "lbl_r_sun": "Odległość od Słońca (r):",
        "lbl_d_earth": "Odległość od Ziemi (Δ):",
        "lbl_light_time": "Czas lotu światła / sygnału:",
        "lbl_v_orb": "Prędkość orbitalna (vis-viva):",
        "lbl_ecl_lon": "Długość ekliptyczna (λ):",
        "lbl_ecl_lat": "Szerokość ekliptyczna (β):",
        "lbl_elongation": "Elongacja od Słońca (ψ):",
        "lbl_a": "Półoś wielka (a):",
        "lbl_q_Q": "Peryhelium (q) / Aphelium (Q):",
        "lbl_e": "Mimośród (e):",
        "lbl_inc": "Nachylenie orbity (i):",
        "lbl_p_sid": "Okres gwiazdowy:",
        "lbl_p_syn": "Okres synodyczny:",
        "lbl_class": "Klasyfikacja:",
        "lbl_radius": "Promień równikowy:",
        "lbl_mass": "Masa:",
        "lbl_density": "Średnia gęstość:",
        "lbl_gravity": "Przyspieszenie grawitacyjne:",
        "lbl_escape": "Prędkość ucieczki:",
        "lbl_rotation": "Okres obrotu (doba gwiazdowa):",
        "lbl_tilt": "Nachylenie osi:",
        "lbl_albedo_temp": "Albedo / Temp. efektywna:",
        "lbl_moons": "Znane księżyce:",
        "calc_mass_in": "Masa próbna [kg]:",
        "calc_height_in": "Wysokość spadku [m]:",
        "calc_weight": "Ciężar na powierzchni:",
        "calc_fall_time": "Czas swobodnego spadku:",
        "calc_impact_v": "Prędkość końcowa spadku:",
        "calc_esc_energy": "Energia ucieczki (1 kg):",
        "calc_rtt": "Sygnał radiowy tam i z powrotem:",
        "btn_save_epoch": "Zapisz epokę",
        "btn_load_epoch": "Wczytaj",
        "btn_del_epoch": "Usuń",
        "legend_peri": "● Peryhelium wybranej orbity   |   Kliknij obiekt na mapie lub użyj kółka myszy (Zoom)",
        "nasa_link_label": "Dane NASA na żywo (przeglądarka): kajotte-studio.com ↗"
    },
    "en": {
        "title": "SAKS Beta — Solar System Atlas",
        "subtitle": "Keplerian ephemerides (J2000.0), live orbital telemetry & IAU / NASA physics database",
        "btn_close": "Close",
        "scale_log": "Logarithmic Scale",
        "scale_lin": "True Linear Scale (AU)",
        "chk_dwarfs": "Dwarf planets (5)",
        "chk_orbits": "Orbit ellipses",
        "chk_labels": "Labels",
        "zoom_label": "Zoom:",
        "epoch_utc_label": "Epoch UTC:",
        "btn_now": "Now UTC",
        "btn_set_date": "Set",
        "invalid_date_title": "Invalid Date Format",
        "invalid_date_msg": "Enter date in YYYY-MM-DD HH:MM format (e.g. 2026-12-16 12:00).",
        "select_body_label": "Astronomical body:",
        "tab_telemetry": "Telemetry & Orbit",
        "tab_physics": "Physics & Atmosphere",
        "tab_calc": "Calculator & Epochs",
        "sec_live": "Live Telemetry for Active Epoch",
        "sec_elements": "Orbital Elements (IAU / JPL)",
        "sec_phys": "Physical & Thermal Parameters",
        "sec_atmo": "Atmosphere & Scientific Notes",
        "sec_calc": "Planetary Physics Calculator",
        "sec_epochs": "Saved Epochs in data/solar_atlas_epochs.json",
        "lbl_r_sun": "Heliocentric distance (r):",
        "lbl_d_earth": "Geocentric distance (Δ):",
        "lbl_light_time": "One-way light / signal time:",
        "lbl_v_orb": "Orbital velocity (vis-viva):",
        "lbl_ecl_lon": "Ecliptic longitude (λ):",
        "lbl_ecl_lat": "Ecliptic latitude (β):",
        "lbl_elongation": "Solar elongation (ψ):",
        "lbl_a": "Semi-major axis (a):",
        "lbl_q_Q": "Perihelion (q) / Aphelion (Q):",
        "lbl_e": "Eccentricity (e):",
        "lbl_inc": "Orbital inclination (i):",
        "lbl_p_sid": "Sidereal period:",
        "lbl_p_syn": "Synodic period:",
        "lbl_class": "Classification:",
        "lbl_radius": "Equatorial radius:",
        "lbl_mass": "Mass:",
        "lbl_density": "Mean density:",
        "lbl_gravity": "Surface gravity:",
        "lbl_escape": "Escape velocity:",
        "lbl_rotation": "Rotation period (sidereal):",
        "lbl_tilt": "Axial tilt:",
        "lbl_albedo_temp": "Albedo / Effective temp.:",
        "lbl_moons": "Known moons:",
        "calc_mass_in": "Test mass [kg]:",
        "calc_height_in": "Drop height [m]:",
        "calc_weight": "Surface weight:",
        "calc_fall_time": "Free-fall time:",
        "calc_impact_v": "Terminal impact speed:",
        "calc_esc_energy": "Escape energy (per kg):",
        "calc_rtt": "Two-way radio signal (RTT):",
        "btn_save_epoch": "Save Epoch",
        "btn_load_epoch": "Load",
        "btn_del_epoch": "Delete",
        "legend_peri": "● Selected orbit perihelion   |   Click any body on map or scroll mouse wheel to zoom",
        "nasa_link_label": "Live NASA telemetry (browser): kajotte-studio.com ↗"
    }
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
    [PL] Strażnik sesji: sprawdza obecność SAKS_SESSION_KEY i wyświetla krótki
         komunikat PL/EN z pytaniem o uruchomienie login.py.
    [EN] Session guard: checks for SAKS_SESSION_KEY and displays a short
         PL/EN prompt asking whether to launch login.py.
    """
    session_key = os.environ.get("SAKS_SESSION_KEY", "").strip()
    if session_key:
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
            parent=parent or temp_root
        )
        if launch_login:
            login_candidates = [
                BASE_DIR / "login.py",
                _SCRIPT_DIR / "login.py"
            ]
            login_script = next((p for p in login_candidates if p.is_file()), None)

            if login_script is not None:
                subprocess.Popen(
                    [sys.executable, str(login_script)],
                    cwd=str(login_script.parent)
                ) # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta — Login",
                    "Nie znaleziono pliku login.py.\n"
                    "login.py file not found.",
                    parent=parent or temp_root
                )
    finally:
        if temp_root is not None:
            temp_root.destroy()

    return False


def _save_epochs(epochs):
    """[PL] Zapisuje listę epok astronomicznych w data/solar_atlas_epochs.json. / [EN] Saves epoch bookmarks to data/solar_atlas_epochs.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with EPOCHS_FILE.open("w", encoding="utf-8") as handle:
        json.dump(epochs, handle, ensure_ascii=False, indent=4)


def _load_epochs():
    """[PL] Wczytuje zapisane epoki lub tworzy plik domyślny w data/. / [EN] Loads saved epochs or creates default file in data/."""
    if not EPOCHS_FILE.exists():
        defaults = [dict(item) for item in PRESET_EPOCHS]
        _save_epochs(defaults)
        return defaults
    try:
        with EPOCHS_FILE.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if isinstance(loaded, list):
            return [
                item for item in loaded
                if isinstance(item, dict) and "utc" in item and "label" in item
            ]
    except (OSError, json.JSONDecodeError):
        pass
    defaults = [dict(item) for item in PRESET_EPOCHS]
    _save_epochs(defaults)
    return defaults


def datetime_to_jd(dt_utc):
    """
    [PL] Konwertuje czas UTC (datetime) na Datę Juliańską (JD).
    [EN] Converts UTC datetime object into Julian Date (JD).
    """
    year = dt_utc.year
    month = dt_utc.month
    day = (
        dt_utc.day
        + (dt_utc.hour + (dt_utc.minute + dt_utc.second / 60.0) / 60.0) / 24.0
    )
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + (a // 4)
    return int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + b - 1524.5


def solve_kepler(mean_anomaly_rad, eccentricity):
    """
    [PL] Rozwiązuje równanie Keplera M = E - e*sin(E) metodą Newtona-Raphsona.
    [EN] Solves Kepler's equation M = E - e*sin(E) via Newton-Raphson iteration.
    """
    m = (mean_anomaly_rad + math.pi) % (2.0 * math.pi) - math.pi
    e_anom = m + eccentricity * math.sin(m) if eccentricity < 0.8 else math.pi

    for _ in range(12):
        f_val = e_anom - eccentricity * math.sin(e_anom) - m
        f_der = 1.0 - eccentricity * math.cos(e_anom)
        if abs(f_der) < 1e-12:
            break
        delta = f_val / f_der
        e_anom -= delta
        if abs(delta) < 1e-11:
            break
    return e_anom


def compute_heliocentric_state(body, jd):
    """
    [PL] Oblicza współrzędne heliocentryczne (X, Y, Z) w AU oraz prędkość orbitalną
         dla danego obiektu i Daty Juliańskiej JD.
    [EN] Computes 3D heliocentric ecliptic coordinates (X, Y, Z) in AU and orbital
         velocity for a given body and Julian Date JD.
    """
    if body["id"] == "sun":
        return {
            "x": 0.0, "y": 0.0, "z": 0.0,
            "r_au": 0.0, "v_kms": 0.0,
            "lon_deg": 0.0, "lat_deg": 0.0,
            "a_curr": 0.0, "e_curr": 0.0, "i_curr": 0.0,
            "Omega_curr": 0.0, "omega_curr": 0.0
        }

    t_cy = (jd - J2000_JD) / 36525.0

    a = body["a"] + body["da"] * t_cy
    e = max(0.0, min(0.99, body["e"] + body["de"] * t_cy))
    inc_deg = body["i"] + body["di"] * t_cy
    omega_asc_deg = body["Omega"] + body["dOmega"] * t_cy
    varpi_deg = body["varpi"] + body["dvarpi"] * t_cy
    mean_lon_deg = body["L0"] + body["dL"] * t_cy

    arg_peri_deg = varpi_deg - omega_asc_deg
    mean_anom_deg = (mean_lon_deg - varpi_deg) % 360.0

    e_rad = solve_kepler(math.radians(mean_anom_deg), e)
    inc = math.radians(inc_deg)
    om = math.radians(omega_asc_deg)
    w = math.radians(arg_peri_deg)

    # Współrzędne w płaszczyźnie orbity / Coordinates in the orbital plane
    x_orb = a * (math.cos(e_rad) - e)
    y_orb = a * math.sqrt(max(0.0, 1.0 - e * e)) * math.sin(e_rad)

    cos_om, sin_om = math.cos(om), math.sin(om)
    cos_w, sin_w = math.cos(w), math.sin(w)
    cos_i, sin_i = math.cos(inc), math.sin(inc)

    # Transformacja do współrzędnych ekliptycznych J2000 / Transform to J2000 ecliptic
    x_ecl = (
        x_orb * (cos_w * cos_om - sin_w * sin_om * cos_i)
        - y_orb * (sin_w * cos_om + cos_w * sin_om * cos_i)
    )
    y_ecl = (
        x_orb * (cos_w * sin_om + sin_w * cos_om * cos_i)
        - y_orb * (sin_w * sin_om - cos_w * cos_om * cos_i)
    )
    z_ecl = x_orb * (sin_w * sin_i) + y_orb * (cos_w * sin_i)

    r_au = math.sqrt(x_ecl * x_ecl + y_ecl * y_ecl + z_ecl * z_ecl)
    r_km = r_au * AU_KM
    a_km = a * AU_KM

    # Równanie vis-viva / Vis-viva instantaneous orbital velocity [km/s]
    v_kms = math.sqrt(max(0.0, MU_SUN * ((2.0 / r_km) - (1.0 / a_km))))

    lon_deg = math.degrees(math.atan2(y_ecl, x_ecl)) % 360.0
    lat_deg = math.degrees(math.asin(max(-1.0, min(1.0, z_ecl / r_au)))) if r_au > 0 else 0.0

    return {
        "x": x_ecl,
        "y": y_ecl,
        "z": z_ecl,
        "r_au": r_au,
        "v_kms": v_kms,
        "lon_deg": lon_deg,
        "lat_deg": lat_deg,
        "a_curr": a,
        "e_curr": e,
        "i_curr": inc_deg,
        "Omega_curr": omega_asc_deg,
        "omega_curr": arg_peri_deg
    }


def compute_orbit_points(body, jd, steps=96):
    """
    [PL] Generuje punkty elipsy orbitalnej (X, Y) oraz punkt peryhelium dla mapy.
    [EN] Generates orbital ellipse (X, Y) coordinates and perihelion point for the map.
    """
    if body["id"] == "sun":
        return [], None

    state = compute_heliocentric_state(body, jd)
    a = state["a_curr"]
    e = state["e_curr"]
    inc = math.radians(state["i_curr"])
    om = math.radians(state["Omega_curr"])
    w = math.radians(state["omega_curr"])

    cos_om, sin_om = math.cos(om), math.sin(om)
    cos_w, sin_w = math.cos(w), math.sin(w)
    cos_i = math.cos(inc)
    sqrt_1_e2 = math.sqrt(max(0.0, 1.0 - e * e))

    px_x = cos_w * cos_om - sin_w * sin_om * cos_i
    py_x = -(sin_w * cos_om + cos_w * sin_om * cos_i)
    px_y = cos_w * sin_om + sin_w * cos_om * cos_i
    py_y = -(sin_w * sin_om - cos_w * cos_om * cos_i)

    points = []
    for step in range(steps):
        e_ang = (2.0 * math.pi * step) / steps
        x_orb = a * (math.cos(e_ang) - e)
        y_orb = a * sqrt_1_e2 * math.sin(e_ang)
        points.append((x_orb * px_x + y_orb * py_x, x_orb * px_y + y_orb * py_y))

    peri_pt = points[0] if points else None
    return points, peri_pt


def format_duration_seconds(seconds):
    """[PL] Formatuje czas lotu sygnału (godz / min / sek). / [EN] Formats light/signal travel time."""
    total = max(0, int(round(seconds)))
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    if hours > 0:
        return f"{hours}h {minutes:02d}m {secs:02d}s"
    if minutes > 0:
        return f"{minutes}m {secs:02d}s"
    return f"{secs}s"


class SolarAtlasApp:
    """
    [PL] Główne okno naukowego modułu Atlas Układu Słonecznego w SAKS Beta.
    [EN] Main window class for the Solar System Atlas scientific module in SAKS Beta.
    """

    def __init__(self, root, lang="pl"):
        """[PL] Inicjalizuje stan symulacji astronomicznej i interfejs. / [EN] Initializes astronomical state and UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"
        self.epochs = _load_epochs()

        self.current_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        self.selected_id = "earth"
        self.active_tab = "telemetry"
        self.scale_mode = "log"  # "log" | "linear"
        self.linear_zoom = 1.0

        self.var_show_dwarfs = tk.BooleanVar(value=True)
        self.var_show_orbits = tk.BooleanVar(value=True)
        self.var_show_labels = tk.BooleanVar(value=True)
        self.var_epoch_entry = tk.StringVar(value=self.current_utc.strftime("%Y-%m-%d %H:%M"))
        self.var_jd_display = tk.StringVar(value="")

        self.var_calc_mass = tk.StringVar(value="75")
        self.var_calc_height = tk.StringVar(value="100")
        self.var_epoch_note = tk.StringVar(value="")

        self.canvas_hitboxes = {}

        self._configure_window()
        self._build_ui()
        self._refresh_all()

    def _t(self, key):
        """[PL] Zwraca etykietę z aktywnego słownika języka. / [EN] Returns label from active language dict."""
        return UI_TEXTS[self.lang][key]

    def _configure_window(self):
        """[PL] Konfiguruje geometrię, tytuł i tło głównego okna. / [EN] Configures window geometry, title, and background."""
        self.root.title(self._t("title"))
        self.root.geometry("1120x755")
        self.root.minsize(1000, 690)
        self.root.configure(bg=BG_MAIN)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

    def _open_nasa_portal(self, _event=None):
        """
        [PL] Otwiera w przeglądarce stronę obserwacyjną NASA na Kajotte Studio
             zgodnie z aktualnie wybranym językiem (PL / EN).
        [EN] Opens the Kajotte Studio live NASA observation page in the default
             browser matching the currently active language (PL / EN).
        """
        url = NASA_PORTAL_URLS["en"] if self.lang == "en" else NASA_PORTAL_URLS["pl"]
        webbrowser.open(url)

    def _build_ui(self):
        """[PL] Tworzy nagłówek, mapę heliocentryczną oraz panel telemetrii i danych. / [EN] Builds header, heliocentric map, and telemetry/physics panel."""
        # Górny nagłówek / Top header
        header_frame = tk.Frame(self.root, bg=BG_MAIN)
        header_frame.pack(fill="x", padx=20, pady=(14, 10))

        title_box = tk.Frame(header_frame, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_title = tk.Label(
            title_box,
            text=self._t("title"),
            font=("Segoe UI", 14, "bold"),
            fg=ACCENT,
            bg=BG_MAIN,
            anchor="w"
        )
        self.lbl_title.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box,
            text=self._t("subtitle"),
            font=("Segoe UI", 9),
            fg=FG_MUTED,
            bg=BG_MAIN,
            anchor="w"
        )
        self.lbl_subtitle.pack(fill="x", pady=(1, 0))

        right_controls = tk.Frame(header_frame, bg=BG_MAIN)
        right_controls.pack(side="right")

        self.btn_lang = tk.Button(
            right_controls,
            text="EN" if self.lang == "pl" else "PL",
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            activebackground=ACCENT,
            activeforeground=BG_MAIN,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._toggle_language
        )
        self.btn_lang.pack(side="left", padx=(0, 8))

        self.btn_close = tk.Button(
            right_controls,
            text=self._t("btn_close"),
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg=BTN_RED,
            activebackground="#b91c1c",
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self.root.destroy
        )
        self.btn_close.pack(side="left")

        # Główny obszar roboczy / Main workspace
        workspace = tk.Frame(self.root, bg=BG_MAIN)
        workspace.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # Lewa strona: mapa ekliptyki i sterowanie epoką / Left side: ecliptic map & epoch controls
        left_col = tk.Frame(
            workspace,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 12))

        # Pasek narzędzi mapy (skala, warstwy, zoom) / Map toolbar (scale, layers, zoom)
        map_toolbar = tk.Frame(left_col, bg=BG_CARD)
        map_toolbar.pack(fill="x", padx=12, pady=(10, 6))

        self.btn_scale_log = tk.Button(
            map_toolbar,
            text=self._t("scale_log"),
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=9,
            pady=4,
            cursor="hand2",
            command=lambda: self._set_scale_mode("log")
        )
        self.btn_scale_log.pack(side="left", padx=(0, 4))

        self.btn_scale_lin = tk.Button(
            map_toolbar,
            text=self._t("scale_lin"),
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=9,
            pady=4,
            cursor="hand2",
            command=lambda: self._set_scale_mode("linear")
        )
        self.btn_scale_lin.pack(side="left", padx=(0, 10))

        self.chk_dwarfs = tk.Checkbutton(
            map_toolbar,
            text=self._t("chk_dwarfs"),
            variable=self.var_show_dwarfs,
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BG_CARD,
            selectcolor=BG_PANEL,
            activebackground=BG_CARD,
            activeforeground=FG_TEXT,
            command=self._render_map
        )
        self.chk_dwarfs.pack(side="left", padx=4)

        self.chk_orbits = tk.Checkbutton(
            map_toolbar,
            text=self._t("chk_orbits"),
            variable=self.var_show_orbits,
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BG_CARD,
            selectcolor=BG_PANEL,
            activebackground=BG_CARD,
            activeforeground=FG_TEXT,
            command=self._render_map
        )
        self.chk_orbits.pack(side="left", padx=4)

        self.chk_labels = tk.Checkbutton(
            map_toolbar,
            text=self._t("chk_labels"),
            variable=self.var_show_labels,
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BG_CARD,
            selectcolor=BG_PANEL,
            activebackground=BG_CARD,
            activeforeground=FG_TEXT,
            command=self._render_map
        )
        self.chk_labels.pack(side="left", padx=4)

        # Przyciski zoomu (aktywne w trybie skali rzeczywistej AU) / Zoom buttons for linear AU scale
        zoom_box = tk.Frame(map_toolbar, bg=BG_CARD)
        zoom_box.pack(side="right")

        self.lbl_zoom = tk.Label(
            zoom_box,
            text=self._t("zoom_label"),
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_zoom.pack(side="left", padx=(0, 4))

        tk.Button(
            zoom_box,
            text="−",
            font=("Consolas", 9, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            relief="flat",
            width=2,
            cursor="hand2",
            command=lambda: self._adjust_zoom(0.72)
        ).pack(side="left", padx=1)

        tk.Button(
            zoom_box,
            text="+",
            font=("Consolas", 9, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            relief="flat",
            width=2,
            cursor="hand2",
            command=lambda: self._adjust_zoom(1.38)
        ).pack(side="left", padx=1)

        # Płótno mapy heliocentrycznej / Heliocentric map Canvas
        self.canvas = tk.Canvas(
            left_col,
            bg=BG_PANEL,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            cursor="crosshair"
        )
        self.canvas.pack(fill="both", expand=True, padx=12, pady=4)
        self.canvas.bind("<Configure>", lambda _e: self._render_map())
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<Button-4>", lambda _e: self._adjust_zoom(1.25))
        self.canvas.bind("<Button-5>", lambda _e: self._adjust_zoom(0.80))

        self.lbl_legend = tk.Label(
            left_col,
            text=self._t("legend_peri"),
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_legend.pack(fill="x", padx=12, pady=(2, 4))

        # Pasek sterowania czasem i Datą Juliańską / Time & Julian Date control bar
        time_bar = tk.Frame(left_col, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1)
        time_bar.pack(fill="x", padx=12, pady=(0, 10))

        top_time_row = tk.Frame(time_bar, bg=BG_PANEL)
        top_time_row.pack(fill="x", padx=10, pady=(6, 4))

        self.lbl_epoch_utc = tk.Label(
            top_time_row,
            text=self._t("epoch_utc_label"),
            font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED,
            bg=BG_PANEL
        )
        self.lbl_epoch_utc.pack(side="left", padx=(0, 6))

        self.entry_utc = tk.Entry(
            top_time_row,
            textvariable=self.var_epoch_entry,
            font=("Consolas", 9, "bold"),
            fg=FG_TEXT,
            bg=BG_INPUT,
            insertbackground=ACCENT,
            relief="flat",
            width=18
        )
        self.entry_utc.pack(side="left", padx=(0, 6), ipady=2)
        self.entry_utc.bind("<Return>", lambda _e: self._apply_manual_epoch())

        self.btn_set_date = tk.Button(
            top_time_row,
            text=self._t("btn_set_date"),
            font=("Segoe UI", 8, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._apply_manual_epoch
        )
        self.btn_set_date.pack(side="left", padx=(0, 8))

        self.btn_now = tk.Button(
            top_time_row,
            text=self._t("btn_now"),
            font=("Segoe UI", 8, "bold"),
            fg="#ffffff",
            bg=BTN_GREEN,
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._set_now_utc
        )
        self.btn_now.pack(side="left")

        tk.Label(
            top_time_row,
            textvariable=self.var_jd_display,
            font=("Consolas", 8, "bold"),
            fg=ACCENT,
            bg=BG_PANEL
        ).pack(side="right")

        step_row = tk.Frame(time_bar, bg=BG_PANEL)
        step_row.pack(fill="x", padx=10, pady=(0, 6))

        step_defs = [
            ("-365d", -365),
            ("-30d", -30),
            ("-1d", -1),
            ("-1h", -1 / 24.0),
            ("+1h", 1 / 24.0),
            ("+1d", 1),
            ("+30d", 30),
            ("+365d", 365)
        ]
        for label, delta_days in step_defs:
            tk.Button(
                step_row,
                text=label,
                font=("Consolas", 8, "bold"),
                fg=FG_TEXT,
                bg=BTN_NEUTRAL,
                relief="flat",
                padx=7,
                pady=2,
                cursor="hand2",
                command=lambda d=delta_days: self._shift_time_days(d)
            ).pack(side="left", padx=2)

        # Prawa kolumna: wybór obiektu i zakładki naukowe / Right column: body selector & scientific tabs
        right_col = tk.Frame(workspace, bg=BG_MAIN, width=410)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        # Karta wyboru ciała niebieskiego / Astronomical body selector card
        selector_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        selector_card.pack(fill="x", pady=(0, 8))

        sel_top = tk.Frame(selector_card, bg=BG_CARD)
        sel_top.pack(fill="x", padx=12, pady=(8, 6))

        self.lbl_select_body = tk.Label(
            sel_top,
            text=self._t("select_body_label"),
            font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_select_body.pack(side="left")

        self.lbl_body_badge = tk.Label(
            sel_top,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=ACCENT,
            bg=BG_PANEL,
            padx=8,
            pady=2
        )
        self.lbl_body_badge.pack(side="right")

        # Siatka szybkiego wyboru wszystkich 14 obiektów / Quick-select grid for all 14 objects
        grid_frame = tk.Frame(selector_card, bg=BG_CARD)
        grid_frame.pack(fill="x", padx=10, pady=(0, 8))

        self.body_buttons = {}
        for idx, body in enumerate(SOLAR_BODIES):
            r_idx = idx // 5
            c_idx = idx % 5
            btn = tk.Button(
                grid_frame,
                text=body["name"][self.lang],
                font=("Segoe UI", 8, "bold"),
                relief="flat",
                padx=4,
                pady=3,
                cursor="hand2",
                command=lambda bid=body["id"]: self._select_body(bid)
            )
            btn.grid(row=r_idx, column=c_idx, sticky="ew", padx=2, pady=2)
            grid_frame.columnconfigure(c_idx, weight=1)
            self.body_buttons[body["id"]] = btn

        # Pasek zakładek / Tab switcher bar
        tab_bar = tk.Frame(right_col, bg=BG_MAIN)
        tab_bar.pack(fill="x", pady=(0, 8))

        self.tab_buttons = {}
        tab_defs = [
            ("telemetry", "tab_telemetry"),
            ("physics", "tab_physics"),
            ("calc", "tab_calc")
        ]
        for idx, (tab_id, text_key) in enumerate(tab_defs):
            btn = tk.Button(
                tab_bar,
                text=self._t(text_key),
                font=("Segoe UI", 8, "bold"),
                relief="flat",
                padx=8,
                pady=6,
                cursor="hand2",
                command=lambda tid=tab_id: self._switch_tab(tid)
            )
            btn.pack(side="left", fill="x", expand=True, padx=(0 if idx == 0 else 3, 0))
            self.tab_buttons[tab_id] = (btn, text_key)

        # Kontener zawartości zakładek / Tab content container
        self.tab_container = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        self.tab_container.pack(fill="both", expand=True)

        self._build_telemetry_tab()
        self._build_physics_tab()
        self._build_calc_tab()

        # Dyskretny odnośnik do danych obserwacyjnych NASA na Kajotte Studio / Subtle NASA live portal footer link
        self.lbl_nasa_link = tk.Label(
            right_col,
            text=self._t("nasa_link_label"),
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_MAIN,
            cursor="hand2",
            anchor="e"
        )
        self.lbl_nasa_link.pack(fill="x", pady=(6, 0))
        self.lbl_nasa_link.bind("<Button-1>", self._open_nasa_portal)
        self.lbl_nasa_link.bind(
            "<Enter>",
            lambda _e: self.lbl_nasa_link.config(fg=ACCENT, font=("Segoe UI", 8, "underline"))
        )
        self.lbl_nasa_link.bind(
            "<Leave>",
            lambda _e: self.lbl_nasa_link.config(fg=FG_MUTED, font=("Segoe UI", 8))
        )

    def _create_kv_row(self, parent, label_key, mono=True):
        """[PL] Tworzy pojedynczy wiersz klucz-wartość w karcie danych. / [EN] Creates a key-value row in a data card."""
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x", padx=12, pady=2)
        lbl_k = tk.Label(row, text=self._t(label_key), font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD, anchor="w")
        lbl_k.pack(side="left")
        val_font = ("Consolas", 8, "bold") if mono else ("Segoe UI", 8, "bold")
        lbl_v = tk.Label(row, text="—", font=val_font, fg=FG_TEXT, bg=BG_CARD, anchor="e")
        lbl_v.pack(side="right")
        return lbl_k, lbl_v

    def _build_telemetry_tab(self):
        """[PL] Buduje zakładkę Telemetria i Orbita. / [EN] Builds the Telemetry & Orbit tab."""
        self.frame_telemetry = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_live = tk.Label(
            self.frame_telemetry,
            text=self._t("sec_live"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_live.pack(fill="x", padx=12, pady=(10, 4))

        self.tele_rows = {}
        live_keys = [
            "lbl_r_sun", "lbl_d_earth", "lbl_light_time",
            "lbl_v_orb", "lbl_ecl_lon", "lbl_ecl_lat", "lbl_elongation"
        ]
        for key in live_keys:
            self.tele_rows[key] = self._create_kv_row(self.frame_telemetry, key, mono=True)

        tk.Frame(self.frame_telemetry, bg=BORDER_COLOR, height=1).pack(fill="x", padx=12, pady=8)

        self.lbl_sec_elements = tk.Label(
            self.frame_telemetry,
            text=self._t("sec_elements"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_elements.pack(fill="x", padx=12, pady=(2, 4))

        elem_keys = ["lbl_a", "lbl_q_Q", "lbl_e", "lbl_inc", "lbl_p_sid", "lbl_p_syn"]
        for key in elem_keys:
            self.tele_rows[key] = self._create_kv_row(self.frame_telemetry, key, mono=True)

    def _build_physics_tab(self):
        """[PL] Buduje zakładkę Fizyka i Atmosfera. / [EN] Builds the Physics & Atmosphere tab."""
        self.frame_physics = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_phys = tk.Label(
            self.frame_physics,
            text=self._t("sec_phys"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_phys.pack(fill="x", padx=12, pady=(10, 4))

        self.phys_rows = {}
        phys_keys = [
            "lbl_class", "lbl_radius", "lbl_mass", "lbl_density",
            "lbl_gravity", "lbl_escape", "lbl_rotation",
            "lbl_tilt", "lbl_albedo_temp", "lbl_moons"
        ]
        for key in phys_keys:
            self.phys_rows[key] = self._create_kv_row(self.frame_physics, key, mono=(key != "lbl_class"))

        tk.Frame(self.frame_physics, bg=BORDER_COLOR, height=1).pack(fill="x", padx=12, pady=8)

        self.lbl_sec_atmo = tk.Label(
            self.frame_physics,
            text=self._t("sec_atmo"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_atmo.pack(fill="x", padx=12, pady=(2, 4))

        self.lbl_atmo_val = tk.Label(
            self.frame_physics,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT,
            bg=BG_PANEL,
            wraplength=365,
            justify="left",
            padx=10,
            pady=6,
            anchor="w"
        )
        self.lbl_atmo_val.pack(fill="x", padx=12, pady=(0, 6))

        self.lbl_notes_val = tk.Label(
            self.frame_physics,
            text="",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            wraplength=375,
            justify="left",
            anchor="w"
        )
        self.lbl_notes_val.pack(fill="x", padx=12, pady=(0, 8))

    def _build_calc_tab(self):
        """[PL] Buduje zakładkę Kalkulator fizyczny i zapisane epoki. / [EN] Builds Physics Calculator and Saved Epochs tab."""
        self.frame_calc = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_calc = tk.Label(
            self.frame_calc,
            text=self._t("sec_calc"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_calc.pack(fill="x", padx=12, pady=(10, 6))

        input_row = tk.Frame(self.frame_calc, bg=BG_CARD)
        input_row.pack(fill="x", padx=12, pady=(0, 6))

        self.lbl_calc_mass = tk.Label(
            input_row, text=self._t("calc_mass_in"), font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD
        )
        self.lbl_calc_mass.pack(side="left", padx=(0, 4))

        ent_mass = tk.Entry(
            input_row, textvariable=self.var_calc_mass, font=("Consolas", 8, "bold"),
            fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT, relief="flat", width=8
        )
        ent_mass.pack(side="left", padx=(0, 12), ipady=2)
        ent_mass.bind("<KeyRelease>", lambda _e: self._refresh_calculator())

        self.lbl_calc_height = tk.Label(
            input_row, text=self._t("calc_height_in"), font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD
        )
        self.lbl_calc_height.pack(side="left", padx=(0, 4))

        ent_height = tk.Entry(
            input_row, textvariable=self.var_calc_height, font=("Consolas", 8, "bold"),
            fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT, relief="flat", width=8
        )
        ent_height.pack(side="left", ipady=2)
        ent_height.bind("<KeyRelease>", lambda _e: self._refresh_calculator())

        self.calc_rows = {}
        calc_keys = ["calc_weight", "calc_fall_time", "calc_impact_v", "calc_esc_energy", "calc_rtt"]
        for key in calc_keys:
            self.calc_rows[key] = self._create_kv_row(self.frame_calc, key, mono=True)

        tk.Frame(self.frame_calc, bg=BORDER_COLOR, height=1).pack(fill="x", padx=12, pady=8)

        self.lbl_sec_epochs = tk.Label(
            self.frame_calc,
            text=self._t("sec_epochs"),
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_sec_epochs.pack(fill="x", padx=12, pady=(2, 6))

        save_row = tk.Frame(self.frame_calc, bg=BG_CARD)
        save_row.pack(fill="x", padx=12, pady=(0, 6))

        self.ent_note = tk.Entry(
            save_row,
            textvariable=self.var_epoch_note,
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BG_INPUT,
            insertbackground=ACCENT,
            relief="flat"
        )
        self.ent_note.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=3)

        self.btn_save_epoch = tk.Button(
            save_row,
            text=self._t("btn_save_epoch"),
            font=("Segoe UI", 8, "bold"),
            fg="#ffffff",
            bg=BTN_GREEN,
            relief="flat",
            padx=8,
            pady=3,
            cursor="hand2",
            command=self._save_current_epoch
        )
        self.btn_save_epoch.pack(side="right")

        self.listbox_epochs = tk.Listbox(
            self.frame_calc,
            font=("Consolas", 8),
            fg=FG_TEXT,
            bg=BG_PANEL,
            selectbackground=ACCENT,
            selectforeground=BG_MAIN,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            relief="flat",
            height=6
        )
        self.listbox_epochs.pack(fill="x", padx=12, pady=(0, 6))
        self.listbox_epochs.bind("<Double-Button-1>", lambda _e: self._load_selected_epoch())

        epoch_actions = tk.Frame(self.frame_calc, bg=BG_CARD)
        epoch_actions.pack(fill="x", padx=12, pady=(0, 8))

        self.btn_load_epoch = tk.Button(
            epoch_actions,
            text=self._t("btn_load_epoch"),
            font=("Segoe UI", 8, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
            command=self._load_selected_epoch
        )
        self.btn_load_epoch.pack(side="left", padx=(0, 6))

        self.btn_del_epoch = tk.Button(
            epoch_actions,
            text=self._t("btn_del_epoch"),
            font=("Segoe UI", 8, "bold"),
            fg="#ffffff",
            bg=BTN_RED,
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
            command=self._delete_selected_epoch
        )
        self.btn_del_epoch.pack(side="left")

        self._refresh_epochs_listbox()

    def _toggle_language(self):
        """[PL] Przełącza język interfejsu między PL i EN bez restartu. / [EN] Switches UI language between PL and EN dynamically."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")

        self.btn_scale_log.config(text=self._t("scale_log"))
        self.btn_scale_lin.config(text=self._t("scale_lin"))
        self.chk_dwarfs.config(text=self._t("chk_dwarfs"))
        self.chk_orbits.config(text=self._t("chk_orbits"))
        self.chk_labels.config(text=self._t("chk_labels"))
        self.lbl_zoom.config(text=self._t("zoom_label"))
        self.lbl_legend.config(text=self._t("legend_peri"))
        self.lbl_epoch_utc.config(text=self._t("epoch_utc_label"))
        self.btn_set_date.config(text=self._t("btn_set_date"))
        self.btn_now.config(text=self._t("btn_now"))
        self.lbl_select_body.config(text=self._t("select_body_label"))
        self.lbl_nasa_link.config(text=self._t("nasa_link_label"))

        for body in SOLAR_BODIES:
            self.body_buttons[body["id"]].config(text=body["name"][self.lang])

        for _, (btn, text_key) in self.tab_buttons.items():
            btn.config(text=self._t(text_key))

        self.lbl_sec_live.config(text=self._t("sec_live"))
        self.lbl_sec_elements.config(text=self._t("sec_elements"))
        self.lbl_sec_phys.config(text=self._t("sec_phys"))
        self.lbl_sec_atmo.config(text=self._t("sec_atmo"))
        self.lbl_sec_calc.config(text=self._t("sec_calc"))
        self.lbl_sec_epochs.config(text=self._t("sec_epochs"))
        self.lbl_calc_mass.config(text=self._t("calc_mass_in"))
        self.lbl_calc_height.config(text=self._t("calc_height_in"))
        self.btn_save_epoch.config(text=self._t("btn_save_epoch"))
        self.btn_load_epoch.config(text=self._t("btn_load_epoch"))
        self.btn_del_epoch.config(text=self._t("btn_del_epoch"))

        for key, (lbl_k, _) in self.tele_rows.items():
            lbl_k.config(text=self._t(key))
        for key, (lbl_k, _) in self.phys_rows.items():
            lbl_k.config(text=self._t(key))
        for key, (lbl_k, _) in self.calc_rows.items():
            lbl_k.config(text=self._t(key))

        self._refresh_all()

    def _set_scale_mode(self, mode):
        """[PL] Przełącza tryb skali mapy (logarytmiczna vs liniowa AU). / [EN] Switches map scale mode (logarithmic vs linear AU)."""
        if mode in ("log", "linear"):
            self.scale_mode = mode
            self._refresh_scale_buttons()
            self._render_map()

    def _refresh_scale_buttons(self):
        """[PL] Podświetla aktywny przycisk trybu skali. / [EN] Highlights active scale mode button."""
        if self.scale_mode == "log":
            self.btn_scale_log.config(bg=ACCENT, fg=BG_MAIN)
            self.btn_scale_lin.config(bg=BTN_NEUTRAL, fg=FG_TEXT)
        else:
            self.btn_scale_lin.config(bg=ACCENT, fg=BG_MAIN)
            self.btn_scale_log.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

    def _adjust_zoom(self, factor):
        """[PL] Zmienia przybliżenie w trybie skali rzeczywistej AU. / [EN] Adjusts zoom level in true linear AU mode."""
        if self.scale_mode != "linear":
            self._set_scale_mode("linear")
        self.linear_zoom = max(0.35, min(65.0, self.linear_zoom * factor))
        self._render_map()

    def _on_mouse_wheel(self, event):
        """[PL] Obsługuje kółko myszy do przybliżania mapy. / [EN] Handles mouse wheel zooming on the map."""
        factor = 1.22 if event.delta > 0 else 0.82
        self._adjust_zoom(factor)

    def _set_now_utc(self):
        """[PL] Ustawia aktualny czas systemowy UTC. / [EN] Sets current system UTC timestamp."""
        self.current_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        self.var_epoch_entry.set(self.current_utc.strftime("%Y-%m-%d %H:%M"))
        self._refresh_all()

    def _shift_time_days(self, delta_days):
        """[PL] Przesuwa epokę symulacji o zadaną liczbę dób. / [EN] Shifts simulation epoch by given days."""
        self.current_utc += timedelta(days=delta_days)
        self.var_epoch_entry.set(self.current_utc.strftime("%Y-%m-%d %H:%M"))
        self._refresh_all()

    def _apply_manual_epoch(self):
        """[PL] Parsuje ręcznie wpisaną datę UTC (RRRR-MM-DD GG:MM). / [EN] Parses manually entered UTC date."""
        raw = self.var_epoch_entry.get().strip()
        parsed = None
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(raw, fmt)
                break
            except ValueError:
                continue

        if parsed is None:
            messagebox.showwarning(
                self._t("invalid_date_title"),
                self._t("invalid_date_msg"),
                parent=self.root
            )
            return

        self.current_utc = parsed
        self.var_epoch_entry.set(self.current_utc.strftime("%Y-%m-%d %H:%M"))
        self._refresh_all()

    def _select_body(self, body_id):
        """[PL] Wybiera ciało niebieskie do analizy. / [EN] Selects an astronomical body for inspection."""
        if body_id in BODY_BY_ID:
            self.selected_id = body_id
            if BODY_BY_ID[body_id]["category"] == "dwarf" and not self.var_show_dwarfs.get():
                self.var_show_dwarfs.set(True)
            self._refresh_all()

    def _switch_tab(self, tab_id):
        """[PL] Przełącza aktywną zakładkę w panelu naukowym. / [EN] Switches active tab in the scientific panel."""
        self.active_tab = tab_id
        for tid, (btn, _) in self.tab_buttons.items():
            if tid == tab_id:
                btn.config(bg=ACCENT, fg=BG_MAIN)
            else:
                btn.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

        self.frame_telemetry.pack_forget()
        self.frame_physics.pack_forget()
        self.frame_calc.pack_forget()

        if tab_id == "telemetry":
            self.frame_telemetry.pack(fill="both", expand=True)
        elif tab_id == "physics":
            self.frame_physics.pack(fill="both", expand=True)
        else:
            self.frame_calc.pack(fill="both", expand=True)

    def _on_canvas_click(self, event):
        """[PL] Wybiera najbliższy obiekt kliknięty na płótnie mapy. / [EN] Selects the nearest body clicked on the map canvas."""
        best_id = None
        best_dist = 18.0
        for body_id, (bx, by) in self.canvas_hitboxes.items():
            dist = math.hypot(event.x - bx, event.y - by)
            if dist < best_dist:
                best_dist = dist
                best_id = body_id
        if best_id is not None:
            self._select_body(best_id)

    def _project_au_to_px(self, x_au, y_au, cx, cy, max_radius_px):
        """
        [PL] Rzutuje współrzędne heliocentryczne (AU) na piksele płótna Canvas
             w trybie skali logarytmicznej lub liniowej.
        [EN] Projects heliocentric (AU) coordinates onto Canvas pixels using
             logarithmic or true linear scale.
        """
        r_au = math.hypot(x_au, y_au)
        if r_au < 1e-9:
            return cx, cy

        if self.scale_mode == "log":
            max_r_au = 98.0 if self.var_show_dwarfs.get() else 31.0
            scaled_r = (
                math.log1p(r_au / 0.35) / math.log1p(max_r_au / 0.35)
            ) * (max_radius_px * 0.94)
        else:
            base_span_au = 70.0 if self.var_show_dwarfs.get() else 31.0
            px_per_au = (max_radius_px * 0.92 / base_span_au) * self.linear_zoom
            scaled_r = r_au * px_per_au

        ux = x_au / r_au
        uy = y_au / r_au
        # Oś Y w Canvas rośnie w dół, więc odwracamy znak Y ekliptycznego (+Y = północ ekliptyczna w górę)
        return cx + ux * scaled_r, cy - uy * scaled_r

    def _render_map(self):
        """[PL] Renderuje płaszczyznę ekliptyki, elipsy orbit oraz pozycje obiektów. / [EN] Renders ecliptic grid, orbital ellipses, and object positions."""
        self.canvas.delete("all")
        self.canvas_hitboxes = {}

        w = max(320, self.canvas.winfo_width())
        h = max(320, self.canvas.winfo_height())
        cx = w / 2.0
        cy = h / 2.0
        max_r_px = min(w, h) / 2.0 - 14.0

        # Siatka odniesienia i osie równonocy wiosennej (0° Baran) / Reference grid & vernal equinox axis
        self.canvas.create_line(14, cy, w - 14, cy, fill=GRID_COLOR, dash=(3, 4))
        self.canvas.create_line(cx, 14, cx, h - 14, fill=GRID_COLOR, dash=(3, 4))
        self.canvas.create_text(
            w - 22, cy - 10, text="0° ♈", font=("Consolas", 8), fill="#475569", anchor="e"
        )

        # Pierścienie skali / Distance reference rings
        if self.scale_mode == "linear":
            ring_aus = [1.0, 5.0, 10.0, 20.0, 30.0, 50.0, 70.0]
        else:
            ring_aus = [1.0, 5.0, 30.0, 70.0] if self.var_show_dwarfs.get() else [1.0, 5.0, 30.0]

        for r_ref in ring_aus:
            rx, _ = self._project_au_to_px(r_ref, 0.0, cx, cy, max_r_px)
            rad = abs(rx - cx)
            if 18 < rad < max(w, h):
                self.canvas.create_oval(
                    cx - rad, cy - rad, cx + rad, cy + rad,
                    outline="#16202e", width=1
                )
                self.canvas.create_text(
                    cx + rad - 4, cy + 10,
                    text=f"{int(r_ref)} AU",
                    font=("Consolas", 7),
                    fill="#475569",
                    anchor="e"
                )

        jd = datetime_to_jd(self.current_utc)
        show_dwarfs = self.var_show_dwarfs.get()

        # Rysowanie orbit / Draw orbital ellipses
        if self.var_show_orbits.get():
            for body in SOLAR_BODIES:
                if body["id"] == "sun":
                    continue
                if body["category"] == "dwarf" and not show_dwarfs and body["id"] != self.selected_id:
                    continue

                is_selected = (body["id"] == self.selected_id)
                pts_au, peri_au = compute_orbit_points(body, jd, steps=96)
                if not pts_au:
                    continue

                poly_coords = []
                for ox, oy in pts_au:
                    px, py = self._project_au_to_px(ox, oy, cx, cy, max_r_px)
                    poly_coords.extend((px, py))

                outline_col = (
                    ORBIT_ACTIVE if is_selected
                    else (ORBIT_DWARF_COLOR if body["category"] == "dwarf" else ORBIT_COLOR)
                )
                self.canvas.create_polygon(
                    poly_coords,
                    outline=outline_col,
                    fill="",
                    width=1.6 if is_selected else 1.0,
                    dash=() if body["category"] == "planet" or is_selected else (2, 3)
                )

                if is_selected and peri_au is not None:
                    p_px, p_py = self._project_au_to_px(peri_au[0], peri_au[1], cx, cy, max_r_px)
                    self.canvas.create_oval(
                        p_px - 3, p_py - 3, p_px + 3, p_py + 3,
                        fill=ACCENT, outline=BG_PANEL, width=1
                    )

        # Rysowanie ciał niebieskich / Draw bodies
        for body in SOLAR_BODIES:
            if body["category"] == "dwarf" and not show_dwarfs and body["id"] != self.selected_id:
                continue

            state = compute_heliocentric_state(body, jd)
            bx, by = self._project_au_to_px(state["x"], state["y"], cx, cy, max_r_px)
            self.canvas_hitboxes[body["id"]] = (bx, by)

            r_dot = body["radius_px"]
            is_selected = (body["id"] == self.selected_id)

            if is_selected:
                self.canvas.create_oval(
                    bx - r_dot - 5, by - r_dot - 5,
                    bx + r_dot + 5, by + r_dot + 5,
                    outline=ACCENT, width=1.5
                )

            self.canvas.create_oval(
                bx - r_dot, by - r_dot,
                bx + r_dot, by + r_dot,
                fill=body["color"],
                outline="#0f172a",
                width=1
            )

            if self.var_show_labels.get() or is_selected:
                self.canvas.create_text(
                    bx + r_dot + 5,
                    by - r_dot - 2,
                    text=body["name"][self.lang],
                    font=("Segoe UI", 8, "bold" if is_selected else "normal"),
                    fill=ACCENT if is_selected else FG_TEXT,
                    anchor="w"
                )

    def _refresh_all(self):
        """[PL] Odświeża mapę, telemetrię, dane fizyczne oraz kalkulator. / [EN] Refreshes map, telemetry, physics, and calculator."""
        jd = datetime_to_jd(self.current_utc)
        self.var_jd_display.set(f"JD {jd:.4f}")

        self._refresh_scale_buttons()
        self._switch_tab(self.active_tab)

        for bid, btn in self.body_buttons.items():
            if bid == self.selected_id:
                btn.config(bg=ACCENT, fg=BG_MAIN)
            else:
                btn.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

        body = BODY_BY_ID[self.selected_id]
        self.lbl_body_badge.config(text=body["name"][self.lang])

        state = compute_heliocentric_state(body, jd)
        earth_state = compute_heliocentric_state(BODY_BY_ID["earth"], jd)

        # Telemetria na żywo / Live telemetry calculations
        if body["id"] == "sun":
            r_sun_str = "0.0000 AU (Centrum / Center)"
            d_earth_au = earth_state["r_au"]
            d_earth_str = f"{d_earth_au:.4f} AU ({d_earth_au * AU_KM / 1e6:.2f} mln km)"
            light_sec = (d_earth_au * AU_KM) / C_KM_S
            light_str = format_duration_seconds(light_sec)
            v_str = "0.00 km/s (heliocentrycznie)" if self.lang == "pl" else "0.00 km/s (heliocentric)"
            lon_str = "—"
            lat_str = "—"
            elong_str = "0.00°"
        else:
            r_au = state["r_au"]
            r_sun_str = f"{r_au:.4f} AU ({r_au * AU_KM / 1e6:.2f} mln km)"
            if body["id"] == "earth":
                d_earth_str = "0.0000 AU (0.00 km)"
                light_str = "0s"
                elong_str = "—"
            else:
                dx = state["x"] - earth_state["x"]
                dy = state["y"] - earth_state["y"]
                dz = state["z"] - earth_state["z"]
                d_earth_au = math.sqrt(dx * dx + dy * dy + dz * dz)
                d_earth_str = f"{d_earth_au:.4f} AU ({d_earth_au * AU_KM / 1e6:.2f} mln km)"
                light_sec = (d_earth_au * AU_KM) / C_KM_S
                light_str = format_duration_seconds(light_sec)

                r_e = earth_state["r_au"]
                denom = 2.0 * r_e * d_earth_au
                if denom > 0:
                    cos_psi = max(-1.0, min(1.0, (r_e * r_e + d_earth_au * d_earth_au - r_au * r_au) / denom))
                    elong_deg = math.degrees(math.acos(cos_psi))
                    elong_str = f"{elong_deg:.2f}°"
                else:
                    elong_str = "—"

            v_str = f"{state['v_kms']:.2f} km/s"
            lon_str = f"{state['lon_deg']:.2f}°"
            lat_str = f"{state['lat_deg']:+.2f}°"

        # Elementy orbitalne / Orbital elements
        if body["id"] == "sun":
            a_str = q_q_str = e_str = inc_str = p_sid_str = p_syn_str = "—"
        else:
            a_val = state["a_curr"]
            e_val = state["e_curr"]
            q_val = a_val * (1.0 - e_val)
            big_q_val = a_val * (1.0 + e_val)
            a_str = f"{a_val:.4f} AU"
            q_q_str = f"{q_val:.3f} AU / {big_q_val:.3f} AU"
            e_str = f"{e_val:.5f}"
            inc_str = f"{state['i_curr']:.3f}°"

            p_days = body["sidereal_period_days"]
            p_years = p_days / 365.256
            if self.lang == "pl":
                p_sid_str = f"{p_days:,.1f} d ({p_years:.2f} lat)".replace(",", " ")
                p_syn_str = f"{body['synodic_period_days']:.2f} d" if body["synodic_period_days"] else "—"
            else:
                p_sid_str = f"{p_days:,.1f} d ({p_years:.2f} yr)"
                p_syn_str = f"{body['synodic_period_days']:.2f} d" if body["synodic_period_days"] else "—"

        tele_values = {
            "lbl_r_sun": r_sun_str,
            "lbl_d_earth": d_earth_str,
            "lbl_light_time": light_str,
            "lbl_v_orb": v_str,
            "lbl_ecl_lon": lon_str,
            "lbl_ecl_lat": lat_str,
            "lbl_elongation": elong_str,
            "lbl_a": a_str,
            "lbl_q_Q": q_q_str,
            "lbl_e": e_str,
            "lbl_inc": inc_str,
            "lbl_p_sid": p_sid_str,
            "lbl_p_syn": p_syn_str
        }
        for key, val in tele_values.items():
            self.tele_rows[key][1].config(text=val)

        # Zakładka Fizyka i Atmosfera / Physics & Atmosphere tab
        rot_h = body["rotation_hours"]
        retro_tag = (" (wsteczny)" if self.lang == "pl" else " (retrograde)") if rot_h < 0 else ""
        rot_str = f"{abs(rot_h):.2f} h{retro_tag}"
        temp_c = body["temp_k"] - 273.15
        g_ratio = body["gravity_ms2"] / EARTH_G

        phys_values = {
            "lbl_class": body["type"][self.lang],
            "lbl_radius": f"{body['radius_km']:,.1f} km ({body['radius_earth']} R⊕)".replace(",", " "),
            "lbl_mass": f"{body['mass_kg']} kg ({body['mass_earth']} M⊕)",
            "lbl_density": f"{body['density_gcm3']:.3f} g/cm³",
            "lbl_gravity": f"{body['gravity_ms2']:.3f} m/s² ({g_ratio:.2f} g)",
            "lbl_escape": f"{body['escape_kms']:.2f} km/s",
            "lbl_rotation": rot_str,
            "lbl_tilt": f"{body['axial_tilt_deg']:.2f}°",
            "lbl_albedo_temp": f"{body['albedo']:.3f} / {body['temp_k']} K ({temp_c:+.0f} °C)",
            "lbl_moons": str(body["moons"])
        }
        for key, val in phys_values.items():
            self.phys_rows[key][1].config(text=val)

        self.lbl_atmo_val.config(text=body["atmosphere"][self.lang])
        self.lbl_notes_val.config(text=body["notes"][self.lang])

        self._refresh_calculator()
        self._render_map()

    def _refresh_calculator(self):
        """[PL] Przelicza parametry fizyczne dla zadanego obiektu, masy i wysokości. / [EN] Recalculates physics metrics for given mass and drop height."""
        body = BODY_BY_ID[self.selected_id]
        g = body["gravity_ms2"]
        v_esc_ms = body["escape_kms"] * 1000.0

        try:
            mass_kg = max(0.0, float(self.var_calc_mass.get().replace(",", ".")))
        except ValueError:
            mass_kg = 0.0

        try:
            height_m = max(0.0, float(self.var_calc_height.get().replace(",", ".")))
        except ValueError:
            height_m = 0.0

        weight_n = mass_kg * g
        eq_earth_kg = weight_n / EARTH_G
        fall_t = math.sqrt((2.0 * height_m) / g) if g > 0 else 0.0
        impact_v = math.sqrt(2.0 * g * height_m)
        esc_energy_mj = 0.5 * (v_esc_ms ** 2) / 1e6

        jd = datetime_to_jd(self.current_utc)
        earth_state = compute_heliocentric_state(BODY_BY_ID["earth"], jd)
        if body["id"] == "sun":
            d_au = earth_state["r_au"]
        elif body["id"] == "earth":
            d_au = 0.0
        else:
            st = compute_heliocentric_state(body, jd)
            d_au = math.sqrt(
                (st["x"] - earth_state["x"]) ** 2
                + (st["y"] - earth_state["y"]) ** 2
                + (st["z"] - earth_state["z"]) ** 2
            )

        rtt_seconds = 2.0 * (d_au * AU_KM) / C_KM_S

        self.calc_rows["calc_weight"][1].config(text=f"{weight_n:.2f} N ({eq_earth_kg:.2f} kg⊕)")
        self.calc_rows["calc_fall_time"][1].config(text=f"{fall_t:.2f} s")
        self.calc_rows["calc_impact_v"][1].config(text=f"{impact_v:.2f} m/s ({impact_v * 3.6:.1f} km/h)")
        self.calc_rows["calc_esc_energy"][1].config(text=f"{esc_energy_mj:,.2f} MJ/kg".replace(",", " "))
        self.calc_rows["calc_rtt"][1].config(text=format_duration_seconds(rtt_seconds) if d_au > 0 else "0s")

    def _refresh_epochs_listbox(self):
        """[PL] Odświeża listę zapisanych epok astronomicznych. / [EN] Refreshes saved astronomical epochs listbox."""
        self.listbox_epochs.delete(0, tk.END)
        for item in self.epochs:
            self.listbox_epochs.insert(tk.END, f"{item['utc']} | {item['label']}")

    def _save_current_epoch(self):
        """[PL] Zapisuje aktualną epokę UTC do data/solar_atlas_epochs.json. / [EN] Saves current UTC epoch to data/solar_atlas_epochs.json."""
        utc_str = self.current_utc.strftime("%Y-%m-%d %H:%M")
        note = self.var_epoch_note.get().strip()
        if not note:
            note = BODY_BY_ID[self.selected_id]["name"][self.lang]
        self.epochs.insert(0, {"utc": utc_str, "label": note})
        _save_epochs(self.epochs)
        self.var_epoch_note.set("")
        self._refresh_epochs_listbox()

    def _load_selected_epoch(self):
        """[PL] Wczytuje zaznaczoną epokę z listy do symulacji. / [EN] Loads selected epoch from list into simulation."""
        sel = self.listbox_epochs.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.epochs):
            self.var_epoch_entry.set(self.epochs[idx]["utc"])
            self._apply_manual_epoch()

    def _delete_selected_epoch(self):
        """[PL] Usuwa zaznaczoną epokę z pliku data/solar_atlas_epochs.json. / [EN] Deletes selected epoch from data/solar_atlas_epochs.json."""
        sel = self.listbox_epochs.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.epochs):
            del self.epochs[idx]
            _save_epochs(self.epochs)
            self._refresh_epochs_listbox()


def open_tool(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu naukowego po pozytywnej weryfikacji klucza sesji SAKS_SESSION_KEY.
    [EN] Scientific module entry point after passing SAKS_SESSION_KEY session verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = SolarAtlasApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


# Aliasy dla spójności wywołań w katalogach tools/ lub guides/ / Aliases for consistent invocation
open_guide = open_tool
open_atlas = open_tool


if __name__ == "__main__":
    if open_tool() is None:
        sys.exit(0)