#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł poradnika (katalog guide/): Mapa świata — państwa i stolice
Guide Module (guide/): World Map — Countries and Capitals (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime, timedelta, timezone
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR

SUN_MAP_URL_PL = "https://kajotte-studio.com/photo_sun_map_pl.html"
SUN_MAP_URL_EN = "https://kajotte-studio.com/photo_sun_map_en.html"

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = SCRIPT_DIR / "login.py"
        if not _login.exists():
            _login = SCRIPT_DIR.parent / "login.py"

        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()


_PL_TRANSLIT = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def _normalize(text: str) -> str:
    """Normalizuje tekst do wyszukiwania bez rozróżniania wielkości liter i polskich znaków."""
    return text.strip().lower().translate(_PL_TRANSLIT)


def _detect_initial_lang() -> str:
    """Wykrywa język uruchomienia z argumentów wiersza poleceń lub zmiennych środowiska."""
    args = [arg.strip().lower() for arg in sys.argv[1:]]
    for idx, arg in enumerate(args):
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            _, _, val = arg.partition("=")
            return "en" if val.startswith("en") else "pl"
        if arg in ("--lang", "-l") and idx + 1 < len(args):
            return "en" if args[idx + 1].startswith("en") else "pl"

    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang.startswith("en"):
        return "en"
    return "pl"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    """Centruje okno na aktywnym ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


CONTINENTS: list[dict[str, str]] = [
    {"id": "all", "pl": "Wszystkie", "en": "All"},
    {"id": "eu", "pl": "Europa", "en": "Europe"},
    {"id": "as", "pl": "Azja", "en": "Asia"},
    {"id": "na", "pl": "Ameryka Płn.", "en": "North America"},
    {"id": "sa", "pl": "Ameryka Płd.", "en": "South America"},
    {"id": "af", "pl": "Afryka", "en": "Africa"},
    {"id": "oc", "pl": "Oceania", "en": "Oceania"},
]

CONTINENT_MAP: dict[str, dict[str, str]] = {c["id"]: c for c in CONTINENTS}


# Uproszczone wielokąty kontynentów w stopniach (lon, lat) dla projekcji walcowej równoodległościowej
WORLD_POLYGONS: list[list[tuple[float, float]]] = [
    # Ameryka Północna
    [
        (-168, 65), (-160, 71), (-135, 70), (-110, 72), (-82, 70), (-64, 62),
        (-53, 47), (-66, 44), (-76, 35), (-81, 25), (-83, 30), (-90, 29),
        (-97, 26), (-96, 19), (-87, 21), (-83, 10), (-78, 8), (-85, 11),
        (-93, 15), (-105, 20), (-112, 28), (-117, 32), (-124, 42), (-125, 49),
        (-136, 58), (-152, 60), (-165, 61),
    ],
    # Grenlandia
    [(-52, 60), (-42, 60), (-22, 70), (-18, 81), (-45, 83), (-70, 77), (-55, 68)],
    # Ameryka Południowa
    [
        (-78, 9), (-72, 12), (-62, 10), (-50, 1), (-35, -6), (-38, -14),
        (-40, -22), (-48, -26), (-53, -34), (-62, -40), (-67, -50), (-69, -55),
        (-74, -52), (-73, -42), (-71, -30), (-70, -18), (-81, -5), (-79, 2),
    ],
    # Europa
    [
        (-9, 37), (-9, 43), (-2, 43), (-5, 48), (2, 51), (8, 54), (9, 58),
        (5, 61), (16, 69), (28, 71), (42, 67), (58, 68), (58, 52), (44, 44),
        (36, 45), (29, 41), (24, 38), (19, 40), (16, 38), (12, 42), (9, 44),
        (3, 43), (-2, 36),
    ],
    # Wielka Brytania i Irlandia
    [(-6, 50), (1, 51), (-1, 55), (-5, 58), (-7, 56), (-5, 52)],
    [(-10, 52), (-6, 52), (-6, 55), (-10, 54)],
    # Afryka
    [
        (-17, 15), (-13, 28), (-6, 36), (10, 37), (12, 33), (25, 32), (33, 31),
        (43, 12), (51, 12), (45, 2), (40, -10), (35, -24), (28, -33), (18, -35),
        (14, -22), (12, -6), (9, 4), (2, 6), (-8, 5), (-15, 11),
    ],
    # Madagaskar
    [(44, -25), (47, -25), (50, -15), (49, -12), (44, -17)],
    # Azja
    [
        (27, 41), (36, 37), (35, 31), (43, 13), (58, 22), (56, 26), (50, 30),
        (61, 25), (72, 20), (77, 8), (81, 15), (88, 22), (96, 16), (100, 13),
        (104, 2), (104, 10), (109, 13), (108, 21), (121, 24), (122, 31),
        (119, 39), (126, 35), (129, 38), (132, 43), (141, 52), (140, 59),
        (158, 53), (163, 60), (178, 66), (165, 70), (135, 72), (105, 76),
        (75, 73), (60, 69), (58, 52), (46, 44), (39, 45),
    ],
    # Japonia
    [(130, 31), (136, 34), (141, 38), (145, 44), (140, 42), (136, 37), (131, 34)],
    # Indonezja / Archipelag
    [(96, 5), (105, -6), (114, -8), (106, -3)],
    [(110, 1), (118, 4), (117, -3), (111, -3)],
    # Australia
    [
        (114, -22), (122, -17), (131, -12), (137, -14), (142, -11), (146, -18),
        (153, -27), (150, -37), (140, -38), (132, -32), (122, -34), (115, -34),
    ],
    # Nowa Zelandia
    [(167, -46), (172, -41), (178, -37), (174, -42), (168, -46)],
]


COUNTRIES: list[dict] = [
    # EUROPA
    {
        "id": "PL", "continent": "eu", "name_pl": "Polska", "name_en": "Poland",
        "cap_pl": "Warszawa", "cap_en": "Warsaw", "lat": 52.23, "lon": 21.01,
        "utc_offset": 1.0, "currency_pl": "Złoty (PLN)", "currency_en": "Polish Zloty (PLN)",
        "lang_pl": "polski", "lang_en": "Polish", "phone": "+48", "emergency": "112",
        "tip_pl": "Ruch prawostronny, gniazdka typ E (230 V). Strefa Schengen, czas CET/CEST.",
        "tip_en": "Right-hand traffic, Type E plugs (230 V). Schengen Area, CET/CEST timezone.",
    },
    {
        "id": "DE", "continent": "eu", "name_pl": "Niemcy", "name_en": "Germany",
        "cap_pl": "Berlin", "cap_en": "Berlin", "lat": 52.52, "lon": 13.40,
        "utc_offset": 1.0, "currency_pl": "Euro (EUR)", "currency_en": "Euro (EUR)",
        "lang_pl": "niemiecki", "lang_en": "German", "phone": "+49", "emergency": "112",
        "tip_pl": "W wielu sklepach i piekarniach nadal preferowana jest gotówka. Gniazdka typ F (230 V).",
        "tip_en": "Cash is still preferred in many smaller shops. Type F plugs (230 V).",
    },
    {
        "id": "FR", "continent": "eu", "name_pl": "Francja", "name_en": "France",
        "cap_pl": "Paryż", "cap_en": "Paris", "lat": 48.86, "lon": 2.35,
        "utc_offset": 1.0, "currency_pl": "Euro (EUR)", "currency_en": "Euro (EUR)",
        "lang_pl": "francuski", "lang_en": "French", "phone": "+33", "emergency": "112",
        "tip_pl": "Przywitanie «Bonjour» przed zadaniem pytania jest mile widziane. Gniazdka typ E.",
        "tip_en": "Greeting with 'Bonjour' before asking questions is appreciated. Type E plugs.",
    },
    {
        "id": "GB", "continent": "eu", "name_pl": "Wielka Brytania", "name_en": "United Kingdom",
        "cap_pl": "Londyn", "cap_en": "London", "lat": 51.51, "lon": -0.13,
        "utc_offset": 0.0, "currency_pl": "Funt szterling (GBP)", "currency_en": "Pound Sterling (GBP)",
        "lang_pl": "angielski", "lang_en": "English", "phone": "+44", "emergency": "999 / 112",
        "tip_pl": "Ruch lewostronny! Wymagany adapter do gniazdek typu G (3 płaskie bolce, 230 V).",
        "tip_en": "Left-hand traffic! Type G power adapter required (230 V). Contactless transit works.",
    },
    {
        "id": "ES", "continent": "eu", "name_pl": "Hiszpania", "name_en": "Spain",
        "cap_pl": "Madryt", "cap_en": "Madrid", "lat": 40.42, "lon": -3.70,
        "utc_offset": 1.0, "currency_pl": "Euro (EUR)", "currency_en": "Euro (EUR)",
        "lang_pl": "hiszpański", "lang_en": "Spanish", "phone": "+34", "emergency": "112",
        "tip_pl": "Mniejsze sklepy często mają przerwę po południu (siesta). Kolacje jada się późno (21:00+).",
        "tip_en": "Smaller shops may close mid-afternoon. Dinner is usually served late (after 9 PM).",
    },
    {
        "id": "IT", "continent": "eu", "name_pl": "Włochy", "name_en": "Italy",
        "cap_pl": "Rzym", "cap_en": "Rome", "lat": 41.90, "lon": 12.50,
        "utc_offset": 1.0, "currency_pl": "Euro (EUR)", "currency_en": "Euro (EUR)",
        "lang_pl": "włoski", "lang_en": "Italian", "phone": "+39", "emergency": "112",
        "tip_pl": "W miastach obowiązują strefy ZTL dla aut. W restauracji doliczane jest «coperto» (nakrycie).",
        "tip_en": "Watch out for ZTL driving zones in historic centers. 'Coperto' cover charge is normal.",
    },
    {
        "id": "CZ", "continent": "eu", "name_pl": "Czechy", "name_en": "Czechia",
        "cap_pl": "Praga", "cap_en": "Prague", "lat": 50.08, "lon": 14.44,
        "utc_offset": 1.0, "currency_pl": "Korona czeska (CZK)", "currency_en": "Czech Koruna (CZK)",
        "lang_pl": "czeski", "lang_en": "Czech", "phone": "+420", "emergency": "112",
        "tip_pl": "Waluta lokalna to CZK (nie Euro). Winieta elektroniczna wymagana na autostradach.",
        "tip_en": "Local currency is CZK (not EUR). Electronic vignette required on motorways.",
    },
    {
        "id": "NO", "continent": "eu", "name_pl": "Norwegia", "name_en": "Norway",
        "cap_pl": "Oslo", "cap_en": "Oslo", "lat": 59.91, "lon": 10.75,
        "utc_offset": 1.0, "currency_pl": "Korona norweska (NOK)", "currency_en": "Norwegian Krone (NOK)",
        "lang_pl": "norweski", "lang_en": "Norwegian", "phone": "+47", "emergency": "112",
        "tip_pl": "Płatności niemal wyłącznie bezgotówkowe. Prawo dostępu do natury (Allemannsretten).",
        "tip_en": "Almost completely cashless society. 'Right to roam' allows camping in nature.",
    },
    {
        "id": "UA", "continent": "eu", "name_pl": "Ukraina", "name_en": "Ukraine",
        "cap_pl": "Kijów", "cap_en": "Kyiv", "lat": 50.45, "lon": 30.52,
        "utc_offset": 2.0, "currency_pl": "Hrywna (UAH)", "currency_en": "Hryvnia (UAH)",
        "lang_pl": "ukraiński", "lang_en": "Ukrainian", "phone": "+380", "emergency": "112",
        "tip_pl": "Strefa czasowa EET (UTC+2). Gniazdka typ C/F (230 V). Przed podróżą sprawdź komunikaty MSZ.",
        "tip_en": "EET timezone (UTC+2). Type C/F plugs (230 V). Check travel advisories before visiting.",
    },
    {
        "id": "GR", "continent": "eu", "name_pl": "Grecja", "name_en": "Greece",
        "cap_pl": "Ateny", "cap_en": "Athens", "lat": 37.98, "lon": 23.73,
        "utc_offset": 2.0, "currency_pl": "Euro (EUR)", "currency_en": "Euro (EUR)",
        "lang_pl": "grecki", "lang_en": "Greek", "phone": "+30", "emergency": "112",
        "tip_pl": "Czas UTC+2 (EET). Latem wysokie temperatury — planuj zwiedzanie wcześnie rano.",
        "tip_en": "UTC+2 (EET). Very hot in summer — visit archaeological sites early in the morning.",
    },
    {
        "id": "IS", "continent": "eu", "name_pl": "Islandia", "name_en": "Iceland",
        "cap_pl": "Reykjavík", "cap_en": "Reykjavik", "lat": 64.15, "lon": -21.94,
        "utc_offset": 0.0, "currency_pl": "Korona islandzka (ISK)", "currency_en": "Icelandic Króna (ISK)",
        "lang_pl": "islandzki", "lang_en": "Icelandic", "phone": "+354", "emergency": "112",
        "tip_pl": "Czas UTC+0 przez cały rok. Pogoda zmienia się co kilka minut — ubieraj się warstwowo.",
        "tip_en": "UTC+0 year-round (no DST). Weather changes rapidly — dress in waterproof layers.",
    },
    # AZJA
    {
        "id": "JP", "continent": "as", "name_pl": "Japonia", "name_en": "Japan",
        "cap_pl": "Tokio", "cap_en": "Tokyo", "lat": 35.68, "lon": 139.77,
        "utc_offset": 9.0, "currency_pl": "Jen japoński (JPY)", "currency_en": "Japanese Yen (JPY)",
        "lang_pl": "japoński", "lang_en": "Japanese", "phone": "+81", "emergency": "110 / 119",
        "tip_pl": "Ruch lewostronny, gniazdka typ A/B (100 V!). Nie daje się napiwków; karty IC (Suica) ułatwiają metro.",
        "tip_en": "Left-hand traffic, Type A/B plugs (100 V!). No tipping; IC cards make transit seamless.",
    },
    {
        "id": "CN", "continent": "as", "name_pl": "Chiny", "name_en": "China",
        "cap_pl": "Pekin", "cap_en": "Beijing", "lat": 39.90, "lon": 116.41,
        "utc_offset": 8.0, "currency_pl": "Juan renminbi (CNY)", "currency_en": "Renminbi Yuan (CNY)",
        "lang_pl": "chiński (mandaryński)", "lang_en": "Mandarin Chinese", "phone": "+86", "emergency": "110 / 120",
        "tip_pl": "Cały kraj używa jednej strefy czasowej (UTC+8). Płatności głównie przez Alipay/WeChat Pay.",
        "tip_en": "Single national timezone (UTC+8). Mobile payments (Alipay/WeChat) dominate daily life.",
    },
    {
        "id": "IN", "continent": "as", "name_pl": "Indie", "name_en": "India",
        "cap_pl": "Nowe Delhi", "cap_en": "New Delhi", "lat": 28.61, "lon": 77.21,
        "utc_offset": 5.5, "currency_pl": "Rupia indyjska (INR)", "currency_en": "Indian Rupee (INR)",
        "lang_pl": "hindi, angielski", "lang_en": "Hindi, English", "phone": "+91", "emergency": "112",
        "tip_pl": "Nietypowa strefa czasowa UTC+5:30. Ruch lewostronny. Pij wyłącznie wodę butelkowaną.",
        "tip_en": "Half-hour timezone offset (UTC+5:30). Left-hand traffic. Drink only sealed bottled water.",
    },
    {
        "id": "KR", "continent": "as", "name_pl": "Korea Południowa", "name_en": "South Korea",
        "cap_pl": "Seul", "cap_en": "Seoul", "lat": 37.57, "lon": 126.98,
        "utc_offset": 9.0, "currency_pl": "Won południowokoreański (KRW)", "currency_en": "South Korean Won (KRW)",
        "lang_pl": "koreański", "lang_en": "Korean", "phone": "+82", "emergency": "112 / 119",
        "tip_pl": "Gniazdka typ C/F (220 V). Bardzo szybkie Wi-Fi i komunikacja miejska (karta T-money).",
        "tip_en": "Type C/F plugs (220 V). Ultra-fast Wi-Fi and convenient T-money transit cards.",
    },
    {
        "id": "TH", "continent": "as", "name_pl": "Tajlandia", "name_en": "Thailand",
        "cap_pl": "Bangkok", "cap_en": "Bangkok", "lat": 13.76, "lon": 100.50,
        "utc_offset": 7.0, "currency_pl": "Baht tajski (THB)", "currency_en": "Thai Baht (THB)",
        "lang_pl": "tajski", "lang_en": "Thai", "phone": "+66", "emergency": "191 / 1669",
        "tip_pl": "Ruch lewostronny. W świątyniach zakryj ramiona i kolana oraz zdejmij buty przed wejściem.",
        "tip_en": "Left-hand traffic. Cover shoulders/knees and remove shoes when entering temples.",
    },
    {
        "id": "TR", "continent": "as", "name_pl": "Turcja", "name_en": "Turkey",
        "cap_pl": "Ankara", "cap_en": "Ankara", "lat": 39.93, "lon": 32.86,
        "utc_offset": 3.0, "currency_pl": "Lira turecka (TRY)", "currency_en": "Turkish Lira (TRY)",
        "lang_pl": "turecki", "lang_en": "Turkish", "phone": "+90", "emergency": "112",
        "tip_pl": "Stolica to Ankara (nie Stambuł!). Strefa czasowa UTC+3 przez cały rok, gniazdka typ F.",
        "tip_en": "Capital is Ankara (not Istanbul!). UTC+3 year-round, Type F European plugs (230 V).",
    },
    {
        "id": "AE", "continent": "as", "name_pl": "Zjednoczone Emiraty Arabskie", "name_en": "United Arab Emirates",
        "cap_pl": "Abu Zabi", "cap_en": "Abu Dhabi", "lat": 24.45, "lon": 54.38,
        "utc_offset": 4.0, "currency_pl": "Dirham ZEA (AED)", "currency_en": "UAE Dirham (AED)",
        "lang_pl": "arabski, angielski", "lang_en": "Arabic, English", "phone": "+971", "emergency": "999",
        "tip_pl": "Stolica to Abu Zabi (nie Dubaj). Gniazdka brytyjskie typ G (230 V). Weekend to sob.–niedz.",
        "tip_en": "Capital is Abu Dhabi (not Dubai). Type G UK-style plugs (230 V).",
    },
    # AMERYKA PÓŁNOCNA
    {
        "id": "US", "continent": "na", "name_pl": "Stany Zjednoczone", "name_en": "United States",
        "cap_pl": "Waszyngton", "cap_en": "Washington, D.C.", "lat": 38.91, "lon": -77.04,
        "utc_offset": -5.0, "currency_pl": "Dolar amerykański (USD)", "currency_en": "US Dollar (USD)",
        "lang_pl": "angielski", "lang_en": "English", "phone": "+1", "emergency": "911",
        "tip_pl": "Wiele stref czasowych (Waszyngton: UTC-5). Napięcie 120 V (typ A/B). Ceny w sklepach bez podatku.",
        "tip_en": "Multiple timezones (D.C. is UTC-5). 120 V Type A/B plugs. Sales tax added at checkout.",
    },
    {
        "id": "CA", "continent": "na", "name_pl": "Kanada", "name_en": "Canada",
        "cap_pl": "Ottawa", "cap_en": "Ottawa", "lat": 45.42, "lon": -75.70,
        "utc_offset": -5.0, "currency_pl": "Dolar kanadyjski (CAD)", "currency_en": "Canadian Dollar (CAD)",
        "lang_pl": "angielski, francuski", "lang_en": "English, French", "phone": "+1", "emergency": "911",
        "tip_pl": "Stolica to Ottawa (nie Toronto). System metryczny na drogach (km/h), gniazdka typ A/B (120 V).",
        "tip_en": "Capital is Ottawa (not Toronto). Metric road signs (km/h), Type A/B plugs (120 V).",
    },
    {
        "id": "MX", "continent": "na", "name_pl": "Meksyk", "name_en": "Mexico",
        "cap_pl": "Meksyk", "cap_en": "Mexico City", "lat": 19.43, "lon": -99.13,
        "utc_offset": -6.0, "currency_pl": "Peso meksykańskie (MXN)", "currency_en": "Mexican Peso (MXN)",
        "lang_pl": "hiszpański", "lang_en": "Spanish", "phone": "+52", "emergency": "911",
        "tip_pl": "Stolica leży na wysokości ponad 2200 m n.p.m. Gniazdka typ A/B (127 V).",
        "tip_en": "Mexico City sits over 2,200 m above sea level. Type A/B plugs (127 V).",
    },
    {
        "id": "CU", "continent": "na", "name_pl": "Kuba", "name_en": "Cuba",
        "cap_pl": "Hawana", "cap_en": "Havana", "lat": 23.11, "lon": -82.37,
        "utc_offset": -5.0, "currency_pl": "Peso kubańskie (CUP)", "currency_en": "Cuban Peso (CUP)",
        "lang_pl": "hiszpański", "lang_en": "Spanish", "phone": "+53", "emergency": "106 / 104",
        "tip_pl": "Warto zabrać gotówkę (EUR/USD) oraz przejściówki do gniazdek typu A/B/C.",
        "tip_en": "Bring cash (EUR/USD) and universal plug adapters (Type A/B/C).",
    },
    # AMERYKA POŁUDNIOWA
    {
        "id": "BR", "continent": "sa", "name_pl": "Brazylia", "name_en": "Brazil",
        "cap_pl": "Brasília", "cap_en": "Brasília", "lat": -15.79, "lon": -47.88,
        "utc_offset": -3.0, "currency_pl": "Real brazylijski (BRL)", "currency_en": "Brazilian Real (BRL)",
        "lang_pl": "portugalski", "lang_en": "Portuguese", "phone": "+55", "emergency": "190 / 192",
        "tip_pl": "Stolica to Brasília (nie Rio de Janeiro). Językiem urzędowym jest portugalski, nie hiszpański!",
        "tip_en": "Capital is Brasília (not Rio). Official language is Portuguese, not Spanish!",
    },
    {
        "id": "AR", "continent": "sa", "name_pl": "Argentyna", "name_en": "Argentina",
        "cap_pl": "Buenos Aires", "cap_en": "Buenos Aires", "lat": -34.60, "lon": -58.38,
        "utc_offset": -3.0, "currency_pl": "Peso argentyńskie (ARS)", "currency_en": "Argentine Peso (ARS)",
        "lang_pl": "hiszpański", "lang_en": "Spanish", "phone": "+54", "emergency": "911",
        "tip_pl": "Pory roku odwrotne niż w Europie (lato XII–II). Gniazdka typ I oraz C (220 V).",
        "tip_en": "Southern hemisphere seasons (summer is Dec–Feb). Type I & C plugs (220 V).",
    },
    {
        "id": "CL", "continent": "sa", "name_pl": "Chile", "name_en": "Chile",
        "cap_pl": "Santiago", "cap_en": "Santiago", "lat": -33.45, "lon": -70.67,
        "utc_offset": -4.0, "currency_pl": "Peso chilijskie (CLP)", "currency_en": "Chilean Peso (CLP)",
        "lang_pl": "hiszpański", "lang_en": "Spanish", "phone": "+56", "emergency": "133 / 131",
        "tip_pl": "Bardzo rygorystyczna kontrola wwozu żywności i roślin na lotniskach (SAG).",
        "tip_en": "Strict agricultural border control (SAG) — declare any food or plant items.",
    },
    {
        "id": "PE", "continent": "sa", "name_pl": "Peru", "name_en": "Peru",
        "cap_pl": "Lima", "cap_en": "Lima", "lat": -12.05, "lon": -77.04,
        "utc_offset": -5.0, "currency_pl": "Sol (PEN)", "currency_en": "Peruvian Sol (PEN)",
        "lang_pl": "hiszpański, keczua", "lang_en": "Spanish, Quechua", "phone": "+51", "emergency": "105 / 116",
        "tip_pl": "W Andach (np. Cusco) daj organizmowi 1–2 dni na aklimatyzację wysokościową.",
        "tip_en": "Allow 1–2 days to acclimatize to high altitude when traveling to the Andes.",
    },
    {
        "id": "CO", "continent": "sa", "name_pl": "Kolumbia", "name_en": "Colombia",
        "cap_pl": "Bogota", "cap_en": "Bogotá", "lat": 4.71, "lon": -74.07,
        "utc_offset": -5.0, "currency_pl": "Peso kolumbijskie (COP)", "currency_en": "Colombian Peso (COP)",
        "lang_pl": "hiszpański", "lang_en": "Spanish", "phone": "+57", "emergency": "123",
        "tip_pl": "Bogota leży na 2640 m n.p.m. (chłodne wieczory mimo bliskości równika). Gniazdka typ A/B.",
        "tip_en": "Bogotá sits at 2,640 m (cool evenings near the equator). Type A/B plugs (110 V).",
    },
    # AFRYKA
    {
        "id": "EG", "continent": "af", "name_pl": "Egipt", "name_en": "Egypt",
        "cap_pl": "Kair", "cap_en": "Cairo", "lat": 30.04, "lon": 31.24,
        "utc_offset": 2.0, "currency_pl": "Funt egipski (EGP)", "currency_en": "Egyptian Pound (EGP)",
        "lang_pl": "arabski", "lang_en": "Arabic", "phone": "+20", "emergency": "122 / 123",
        "tip_pl": "Pij tylko wodę butelkowaną. Drobne banknoty przydają się na napiwki (bakszysz).",
        "tip_en": "Drink only bottled water. Keep small bills handy for tipping.",
    },
    {
        "id": "MA", "continent": "af", "name_pl": "Maroko", "name_en": "Morocco",
        "cap_pl": "Rabat", "cap_en": "Rabat", "lat": 34.02, "lon": -6.84,
        "utc_offset": 1.0, "currency_pl": "Dirham marokański (MAD)", "currency_en": "Moroccan Dirham (MAD)",
        "lang_pl": "arabski, berberyjski", "lang_en": "Arabic, Amazigh", "phone": "+212", "emergency": "19 / 15",
        "tip_pl": "Stolica to Rabat (nie Marrakesz ani Casablanca). Gniazdka typ C/E (220 V).",
        "tip_en": "Capital is Rabat (not Marrakech or Casablanca). Type C/E plugs (220 V).",
    },
    {
        "id": "ZA", "continent": "af", "name_pl": "Republika Południowej Afryki", "name_en": "South Africa",
        "cap_pl": "Pretoria", "cap_en": "Pretoria", "lat": -25.75, "lon": 28.23,
        "utc_offset": 2.0, "currency_pl": "Rand (ZAR)", "currency_en": "South African Rand (ZAR)",
        "lang_pl": "angielski, zulu, afrikaans", "lang_en": "English, Zulu, Afrikaans", "phone": "+27", "emergency": "10111 / 112",
        "tip_pl": "RPA ma 3 stolice (Pretoria — wykonawcza). Ruch lewostronny, nietypowe gniazdka typ M.",
        "tip_en": "Has 3 capitals (Pretoria is administrative). Left-hand traffic, Type M plugs.",
    },
    {
        "id": "KE", "continent": "af", "name_pl": "Kenia", "name_en": "Kenya",
        "cap_pl": "Nairobi", "cap_en": "Nairobi", "lat": -1.29, "lon": 36.82,
        "utc_offset": 3.0, "currency_pl": "Szyling kenijski (KES)", "currency_en": "Kenyan Shilling (KES)",
        "lang_pl": "suahili, angielski", "lang_en": "Swahili, English", "phone": "+254", "emergency": "999 / 112",
        "tip_pl": "Zakaz używania jednorazowych torebek plastikowych! Gniazdka typ G, ruch lewostronny.",
        "tip_en": "Single-use plastic bags are strictly banned. Type G plugs, left-hand traffic.",
    },
    {
        "id": "NG", "continent": "af", "name_pl": "Nigeria", "name_en": "Nigeria",
        "cap_pl": "Abudża", "cap_en": "Abuja", "lat": 9.08, "lon": 7.40,
        "utc_offset": 1.0, "currency_pl": "Naira (NGN)", "currency_en": "Nigerian Naira (NGN)",
        "lang_pl": "angielski", "lang_en": "English", "phone": "+234", "emergency": "112",
        "tip_pl": "Stolica to Abudża (przeniesiona z Lagos w 1991 r.). Gniazdka typ D/G (230 V).",
        "tip_en": "Capital is Abuja (moved from Lagos in 1991). Type D/G plugs (230 V).",
    },
    # OCEANIA
    {
        "id": "AU", "continent": "oc", "name_pl": "Australia", "name_en": "Australia",
        "cap_pl": "Canberra", "cap_en": "Canberra", "lat": -35.28, "lon": 149.13,
        "utc_offset": 10.0, "currency_pl": "Dolar australijski (AUD)", "currency_en": "Australian Dollar (AUD)",
        "lang_pl": "angielski", "lang_en": "English", "phone": "+61", "emergency": "000",
        "tip_pl": "Stolica to Canberra (nie Sydney ani Melbourne!). Ruch lewostronny, gniazdka typ I.",
        "tip_en": "Capital is Canberra (not Sydney or Melbourne!). Left-hand traffic, Type I plugs.",
    },
    {
        "id": "NZ", "continent": "oc", "name_pl": "Nowa Zelandia", "name_en": "New Zealand",
        "cap_pl": "Wellington", "cap_en": "Wellington", "lat": -41.29, "lon": 174.78,
        "utc_offset": 12.0, "currency_pl": "Dolar nowozelandzki (NZD)", "currency_en": "New Zealand Dollar (NZD)",
        "lang_pl": "angielski, maoryski", "lang_en": "English, Māori", "phone": "+64", "emergency": "111",
        "tip_pl": "Wellington jest najbardziej wysuniętą na południe stolicą świata. Ruch lewostronny, typ I.",
        "tip_en": "Wellington is the world's southernmost capital. Left-hand traffic, Type I plugs.",
    },
]


def _format_utc_offset(offset: float) -> str:
    """Formatuje przesunięcie UTC, np. +1.0 -> 'UTC+1', +5.5 -> 'UTC+5:30'."""
    sign = "+" if offset >= 0 else "-"
    abs_val = abs(offset)
    hours = int(abs_val)
    minutes = int(round((abs_val - hours) * 60))
    if minutes == 0:
        return f"UTC{sign}{hours}"
    return f"UTC{sign}{hours}:{minutes:02d}"


def _local_time_for_offset(offset: float) -> str:
    """Zwraca przybliżony aktualny czas lokalny dla zadanego przesunięcia UTC."""
    tz = timezone(timedelta(hours=offset))
    now_local = datetime.now(timezone.utc).astimezone(tz)
    return now_local.strftime("%H:%M (%Y-%m-%d)")


def _project_coords(lon: float, lat: float, width: int, height: int) -> tuple[float, float]:
    """Projekcja walcowa równoodległościowa (lon: -180..180, lat: -65..85) na piksele Canvas."""
    x = ((lon + 180.0) / 360.0) * width
    lat_clamped = max(-65.0, min(85.0, lat))
    y = ((85.0 - lat_clamped) / 150.0) * height
    return x, y


class SaksWorldMapGuide:
    """Interfejs graficzny modułu Mapa świata — Państwa i stolice dla SAKS Beta."""

    MAP_W = 540
    MAP_H = 250

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.resizable(False, False)
        if not self.is_standalone:
            self.win.transient(parent)
        self.win.configure(bg="#f5f1e8")

        self.width = 960
        self.height = 710
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.anim_phase = 0.0
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.active_continent = "all"
        self.filtered_countries: list[dict] = []
        self.selected_country: dict | None = None
        self.pin_items: dict[str, int] = {}

        self.quiz_mode = False
        self.quiz_target: dict | None = None
        self.quiz_score = 0
        self.quiz_total = 0

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self._apply_filters())
        self.status_var = tk.StringVar(value="")

        self._build_ui()
        self._draw_world_map()
        self._apply_filters()
        self._animate()

    def t(self, pl_text: str, en_text: str) -> str:
        return pl_text if self.lang == "pl" else en_text

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        prev_selected = self.selected_country

        for child in self.win.winfo_children():
            child.destroy()

        self._build_ui()
        self._draw_world_map()
        self._apply_filters()

        if isinstance(prev_selected, dict) and prev_selected in self.filtered_countries:
            idx = self.filtered_countries.index(prev_selected)
            iid = str(idx)
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)
            self.selected_country = prev_selected
            self._update_map_pins()

        if self.quiz_mode:
            self.btn_quiz_toggle.configure(
                text=self.t("Powrót do poradnika", "Back to Guide"),
                bg="#b45309",
            )
            self._next_quiz_question()
        else:
            self._render_detail_panel()

        self.status_var.set(
            self.t("Zmieniono język na polski.", "Language switched to English.")
        )

    def close_window(self) -> None:
        self.running = False
        self.win.destroy()

    def _sun_map_url(self) -> str:
        return SUN_MAP_URL_PL if self.lang == "pl" else SUN_MAP_URL_EN

    def _open_sun_map_web(self) -> None:
        url = self._sun_map_url()
        try:
            webbrowser.open(url, new=2)
            self.status_var.set(self.t(f"Otwarto w przeglądarce: {url}", f"Opened in browser: {url}"))
        except webbrowser.Error as err:
            self.status_var.set(self.t(f"Błąd przeglądarki: {err}", f"Browser error: {err}"))

    def _build_ui(self) -> None:
        self.win.title(
            self.t(
                "SAKS Beta — Mapa świata: Państwa i stolice",
                "SAKS Beta — World Map: Countries & Capitals",
            )
        )

        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=78,
            bg="#141e30",
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.create_line(0, 76, self.width, 76, fill="#e09f3e", width=2)

        cx, cy = 46, 39
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 25, cy - 25, cx + 25, cy + 25, outline="#38bdf8", width=2
        )
        self.hero_canvas.create_oval(
            cx - 18, cy - 18, cx + 18, cy + 18, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero_canvas.create_text(
            cx, cy, text="MAP", fill="#f8fafc", font=("Consolas", 8, "bold")
        )

        self.banner_title_id = self.hero_canvas.create_text(
            88, 24,
            text=self.t(
                "PORADNIK GEOGRAFICZNY — MAPA ŚWIATA, PAŃSTWA I STOLICE",
                "GEOGRAPHY GUIDE — WORLD MAP, COUNTRIES & CAPITALS",
            ),
            anchor="w", fill="#f8fafc", font=("TkDefaultFont", 12, "bold"),
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            88, 49,
            text=self.t(
                "Kliknij punkt na mapie lub wybierz państwo z listy, aby sprawdzić stolicę, czas i wskazówki",
                "Click a pin on the map or pick a country to view its capital, local time, and travel tips",
            ),
            anchor="w", fill="#cbd5e1", font=("TkDefaultFont", 9),
        )

        self.btn_sun_map = tk.Button(
            self.hero_canvas,
            text=self.t("Mapa świata (Online) ↗", "World map (Online) ↗"),
            bg="#e09f3e",
            fg="#141e30",
            activebackground="#f4b252",
            activeforeground="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._open_sun_map_web,
        )
        self.hero_canvas.create_window(self.width - 18, 39, anchor="e", window=self.btn_sun_map)

        # --- Dolny pasek statusu ---
        bottom_bar = tk.Frame(self.win, bg="#f5f1e8", padx=14, pady=6)
        bottom_bar.pack(side="bottom", fill="x")

        tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        self.btn_close = tk.Button(
            bottom_bar,
            text=self.t("Zamknij", "Close"),
            width=14,
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="right")

        self.btn_lang = tk.Button(
            bottom_bar,
            text=self.t("EN (English)", "PL (Polski)"),
            width=12,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="right", padx=(0, 8))

        # --- Główny obszar roboczy ---
        main = tk.Frame(self.win, bg="#f5f1e8", padx=14, pady=8)
        main.pack(fill="both", expand=True)

        # LEWA KOLUMNA: Wyszukiwanie, kontynenty, lista państw
        left_col = tk.Frame(
            main,
            bg="#fffdf9",
            width=365,
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        search_row = tk.Frame(left_col, bg="#fffdf9")
        search_row.pack(fill="x", pady=(0, 6))

        tk.Label(
            search_row,
            text=self.t("Szukaj:", "Search:"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(side="left", padx=(0, 6))

        ent_search = tk.Entry(
            search_row,
            textvariable=self.search_var,
            bg="#f8f5ee",
            fg="#141e30",
            font=("TkDefaultFont", 9),
        )
        ent_search.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ent_search.focus_set()

        tk.Button(
            search_row,
            text="✕",
            width=2,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda: self.search_var.set(""),
        ).pack(side="left")

        cont_frame = tk.Frame(left_col, bg="#fffdf9")
        cont_frame.pack(fill="x", pady=(0, 6))
        self.cont_buttons: dict[str, tk.Button] = {}
        for idx, cont in enumerate(CONTINENTS):
            cid = cont["id"]
            r, c = divmod(idx, 4)
            btn = tk.Button(
                cont_frame,
                text=cont[self.lang],
                font=("TkDefaultFont", 7, "bold"),
                relief="flat",
                padx=4,
                pady=2,
                cursor="hand2",
                command=lambda x=cid: self._select_continent(x),
            )
            btn.grid(row=r, column=c, sticky="ew", padx=2, pady=2)
            cont_frame.columnconfigure(c, weight=1)
            self.cont_buttons[cid] = btn

        table_wrap = tk.Frame(left_col, bg="#fffdf9")
        table_wrap.pack(fill="both", expand=True, pady=(2, 6))

        style = ttk.Style()
        style.configure("SaksMap.Treeview", rowheight=22, font=("TkDefaultFont", 9))
        style.configure("SaksMap.Treeview.Heading", font=("TkDefaultFont", 8, "bold"))

        self.tree = ttk.Treeview(
            table_wrap,
            columns=("country", "capital"),
            show="headings",
            style="SaksMap.Treeview",
            selectmode="browse",
        )
        self.tree.heading("country", text=self.t("Państwo", "Country"))
        self.tree.heading("capital", text=self.t("Stolica", "Capital"))
        self.tree.column("country", width=165, anchor="w")
        self.tree.column("capital", width=145, anchor="w")

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        self.btn_quiz_toggle = tk.Button(
            left_col,
            text=self.t("Quiz ze stolic — Sprawdź się!", "Capital Quiz — Test Yourself!"),
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            pady=4,
            cursor="hand2",
            command=self._toggle_quiz_mode,
        )
        self.btn_quiz_toggle.pack(fill="x")

        # PRAWA KOLUMNA: Mapa świata Canvas + Karta poradnika / Quizu
        right_col = tk.Frame(main, bg="#f5f1e8")
        right_col.pack(side="left", fill="both", expand=True)

        map_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=8,
        )
        map_card.pack(fill="x", pady=(0, 8))

        self.map_canvas = tk.Canvas(
            map_card,
            width=self.MAP_W,
            height=self.MAP_H,
            bg="#0f2942",
            highlightbackground="#1e3a5f",
            highlightthickness=1,
        )
        self.map_canvas.pack()

        self.detail_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        self.detail_card.pack(fill="both", expand=True)

        self._refresh_continent_buttons()
        self._render_detail_panel()

    def _refresh_continent_buttons(self) -> None:
        for cont in CONTINENTS:
            cid = cont["id"]
            btn = self.cont_buttons[cid]
            active = cid == self.active_continent
            btn.configure(
                bg="#1a4b8c" if active else "#efe9dc",
                fg="#ffffff" if active else "#141e30",
            )

    def _select_continent(self, cid: str) -> None:
        self.active_continent = cid
        self._refresh_continent_buttons()
        self._apply_filters()

    def _draw_world_map(self) -> None:
        c = self.map_canvas
        c.delete("all")
        self.pin_items.clear()

        for lon in range(-150, 180, 30):
            x, _ = _project_coords(float(lon), 0.0, self.MAP_W, self.MAP_H)
            c.create_line(x, 0, x, self.MAP_H, fill="#1a3b5c", dash=(2, 4))
        for lat in (-60, -30, 0, 30, 60):
            _, y = _project_coords(0.0, float(lat), self.MAP_W, self.MAP_H)
            col = "#2c5a85" if lat == 0 else "#1a3b5c"
            c.create_line(0, y, self.MAP_W, y, fill=col, dash=(4, 3) if lat == 0 else (2, 4))

        for poly in WORLD_POLYGONS:
            pts: list[float] = []
            for lon, lat in poly:
                px, py = _project_coords(float(lon), float(lat), self.MAP_W, self.MAP_H)
                pts.extend([px, py])
            c.create_polygon(pts, fill="#355c47", outline="#6ca384", width=1.1)

        self.highlight_ring = c.create_oval(-20, -20, -10, -10, outline="#fbbf24", width=2)

        for country in COUNTRIES:
            px, py = _project_coords(country["lon"], country["lat"], self.MAP_W, self.MAP_H)
            cid = country["id"]
            pin = c.create_oval(
                px - 4, py - 4, px + 4, py + 4,
                fill="#f8fafc", outline="#141e30", width=1,
            )
            self.pin_items[cid] = pin
            c.tag_bind(pin, "<Button-1>", lambda _e, target=country: self._select_country_from_map(target))

    def _update_map_pins(self) -> None:
        visible_ids = {item["id"] for item in self.filtered_countries}
        selected_id = self.selected_country["id"] if isinstance(self.selected_country, dict) else None

        for country in COUNTRIES:
            cid = country["id"]
            pin = self.pin_items.get(cid)
            if pin is None:
                continue
            px, py = _project_coords(country["lon"], country["lat"], self.MAP_W, self.MAP_H)
            if cid == selected_id:
                self.map_canvas.itemconfigure(pin, fill="#ef4444", outline="#ffffff", width=1.5)
                self.map_canvas.coords(pin, px - 5.5, py - 5.5, px + 5.5, py + 5.5)
                self.map_canvas.coords(self.highlight_ring, px - 9, py - 9, px + 9, py + 9)
                self.map_canvas.tag_raise(self.highlight_ring)
                self.map_canvas.tag_raise(pin)
            elif cid in visible_ids:
                self.map_canvas.itemconfigure(pin, fill="#38bdf8", outline="#0f2942", width=1)
                self.map_canvas.coords(pin, px - 4, py - 4, px + 4, py + 4)
            else:
                self.map_canvas.itemconfigure(pin, fill="#475569", outline="#1e293b", width=1)
                self.map_canvas.coords(pin, px - 2.5, py - 2.5, px + 2.5, py + 2.5)

        if selected_id is None:
            self.map_canvas.coords(self.highlight_ring, -20, -20, -10, -10)

    def _apply_filters(self) -> None:
        query = _normalize(self.search_var.get())
        self.filtered_countries.clear()

        for item in COUNTRIES:
            if self.active_continent != "all" and item["continent"] != self.active_continent:
                continue
            if query:
                haystack = _normalize(
                    f"{item['name_pl']} {item['name_en']} {item['cap_pl']} {item['cap_en']}"
                )
                if query not in haystack:
                    continue
            self.filtered_countries.append(item)

        for row_id in self.tree.get_children():
            self.tree.delete(row_id)

        name_key = "name_pl" if self.lang == "pl" else "name_en"
        cap_key = "cap_pl" if self.lang == "pl" else "cap_en"
        for idx, item in enumerate(self.filtered_countries):
            self.tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(item[name_key], item[cap_key]),
            )

        if self.filtered_countries:
            first_idx = 0
            self.tree.selection_set(str(first_idx))
            self.tree.focus(str(first_idx))
            self.selected_country = self.filtered_countries[first_idx]
        else:
            self.selected_country = None

        self._update_map_pins()
        if not self.quiz_mode:
            self._render_detail_panel()

    def _on_tree_select(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        first_idx = 0
        idx = int(sel[first_idx])
        if 0 <= idx < len(self.filtered_countries):
            self.selected_country = self.filtered_countries[idx]
            self._update_map_pins()
            if not self.quiz_mode:
                self._render_detail_panel()

    def _select_country_from_map(self, country: dict) -> None:
        if self.quiz_mode:
            return
        if country not in self.filtered_countries:
            self.active_continent = "all"
            self.search_var.set("")
            self._refresh_continent_buttons()
            self._apply_filters()

        if country in self.filtered_countries:
            idx = self.filtered_countries.index(country)
            iid = str(idx)
            self.tree.selection_set(iid)
            self.tree.see(iid)
            self.selected_country = country
            self._update_map_pins()
            self._render_detail_panel()

    def _render_detail_panel(self) -> None:
        for w in self.detail_card.winfo_children():
            w.destroy()

        if not isinstance(self.selected_country, dict):
            tk.Label(
                self.detail_card,
                text=self.t("Brak pasujących państw.", "No matching countries found."),
                bg="#fffdf9",
                fg="#475569",
                font=("TkDefaultFont", 10, "bold"),
            ).pack(expand=True)
            return

        c = self.selected_country
        name = c["name_pl"] if self.lang == "pl" else c["name_en"]
        cap = c["cap_pl"] if self.lang == "pl" else c["cap_en"]
        cont_name = CONTINENT_MAP[c["continent"]][self.lang]
        curr = c["currency_pl"] if self.lang == "pl" else c["currency_en"]
        lang_str = c["lang_pl"] if self.lang == "pl" else c["lang_en"]
        tip = c["tip_pl"] if self.lang == "pl" else c["tip_en"]
        tz_str = _format_utc_offset(c["utc_offset"])
        local_t = _local_time_for_offset(c["utc_offset"])

        hdr = tk.Frame(self.detail_card, bg="#fffdf9")
        hdr.pack(fill="x", pady=(0, 4))

        tk.Label(
            hdr,
            text=f"{name}  —  {cap}",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 12, "bold"),
            anchor="w",
        ).pack(side="left")

        tk.Label(
            hdr,
            text=f"{cont_name.upper()} • {c['id']}",
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=7,
            pady=2,
        ).pack(side="right")

        grid = tk.Frame(self.detail_card, bg="#f8f5ee", padx=10, pady=8)
        grid.pack(fill="x", pady=(0, 6))

        facts = [
            (self.t("Język:", "Language:"), lang_str),
            (self.t("Waluta:", "Currency:"), curr),
            (self.t("Kierunkowy / Alarm:", "Phone / Emergency:"), f"{c['phone']}  |  {c['emergency']}"),
            (self.t("Strefa / Czas lokalny:", "Timezone / Local time:"), f"{tz_str}  •  {local_t}"),
            (self.t("Współrzędne stolicy:", "Capital coordinates:"), f"{c['lat']:.2f}°, {c['lon']:.2f}°"),
        ]
        for r_idx, (k_txt, v_txt) in enumerate(facts):
            tk.Label(
                grid, text=k_txt, bg="#f8f5ee", fg="#475569",
                font=("TkDefaultFont", 8, "bold"), anchor="w", width=22,
            ).grid(row=r_idx, column=0, sticky="w", pady=1)
            tk.Label(
                grid, text=v_txt, bg="#f8f5ee", fg="#141e30",
                font=("Consolas", 8), anchor="w",
            ).grid(row=r_idx, column=1, sticky="w", pady=1)

        tip_box = tk.Frame(
            self.detail_card,
            bg="#eef6f0",
            highlightbackground="#b7dcc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        tip_box.pack(fill="both", expand=True)

        tk.Label(
            tip_box,
            text=self.t("PORADA PRAKTYCZNA:", "PRACTICAL TIP:"),
            bg="#eef6f0",
            fg="#166534",
            font=("Consolas", 8, "bold"),
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            tip_box,
            text=tip,
            bg="#eef6f0",
            fg="#1e293b",
            font=("TkDefaultFont", 9),
            wraplength=505,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

    def _toggle_quiz_mode(self) -> None:
        self.quiz_mode = not self.quiz_mode
        if self.quiz_mode:
            self.quiz_score = 0
            self.quiz_total = 0
            self.btn_quiz_toggle.configure(
                text=self.t("Powrót do poradnika", "Back to Guide"),
                bg="#b45309",
            )
            self._next_quiz_question()
        else:
            self.btn_quiz_toggle.configure(
                text=self.t("Quiz ze stolic — Sprawdź się!", "Capital Quiz — Test Yourself!"),
                bg="#2b5b44",
            )
            self._render_detail_panel()

    def _next_quiz_question(self) -> None:
        for w in self.detail_card.winfo_children():
            w.destroy()

        target = random.choice(COUNTRIES)
        self.quiz_target = target
        self.selected_country = target
        self._update_map_pins()

        others = [c for c in COUNTRIES if c["id"] != target["id"]]
        options = [target] + random.sample(others, 3)
        random.shuffle(options)

        name_key = "name_pl" if self.lang == "pl" else "name_en"
        cap_key = "cap_pl" if self.lang == "pl" else "cap_en"

        top = tk.Frame(self.detail_card, bg="#fffdf9")
        top.pack(fill="x", pady=(0, 8))

        tk.Label(
            top,
            text=self.t(
                f"Jaka jest stolica państwa: {target[name_key]}?",
                f"What is the capital of: {target[name_key]}?",
            ),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 11, "bold"),
            anchor="w",
        ).pack(side="left")

        tk.Label(
            top,
            text=f"{self.t('Wynik', 'Score')}: {self.quiz_score}/{self.quiz_total}",
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 9, "bold"),
            padx=8,
            pady=2,
        ).pack(side="right")

        feedback_var = tk.StringVar(value=self.t("Wybierz poprawną odpowiedź:", "Choose the correct answer:"))
        feedback_lbl = tk.Label(
            self.detail_card,
            textvariable=feedback_var,
            bg="#fffdf9",
            fg="#475569",
            font=("TkDefaultFont", 9),
            anchor="w",
        )
        feedback_lbl.pack(fill="x", pady=(0, 8))

        btn_grid = tk.Frame(self.detail_card, bg="#fffdf9")
        btn_grid.pack(fill="x")
        ans_buttons: list[tk.Button] = []

        def check_answer(chosen: dict, clicked_btn: tk.Button) -> None:
            for b in ans_buttons:
                b.configure(state="disabled")
            self.quiz_total += 1
            if chosen["id"] == target["id"]:
                self.quiz_score += 1
                clicked_btn.configure(bg="#166534", fg="#ffffff", disabledforeground="#ffffff")
                feedback_lbl.configure(fg="#166534")
                feedback_var.set(self.t("Brawo! Poprawna odpowiedź.", "Correct!"))
            else:
                clicked_btn.configure(bg="#991b1b", fg="#ffffff", disabledforeground="#ffffff")
                feedback_lbl.configure(fg="#991b1b")
                feedback_var.set(
                    self.t(
                        f"Błąd. Poprawna stolica to: {target[cap_key]}.",
                        f"Incorrect. The capital is: {target[cap_key]}.",
                    )
                )
            self.win.after(1100, self._next_quiz_question)

        for idx, opt in enumerate(options):
            r, c = divmod(idx, 2)
            b = tk.Button(
                btn_grid,
                text=opt[cap_key],
                bg="#f8f5ee",
                fg="#141e30",
                font=("TkDefaultFont", 10, "bold"),
                pady=8,
                cursor="hand2",
            )
            b.configure(command=lambda o=opt, btn=b: check_answer(o, btn))
            b.grid(row=r, column=c, sticky="ew", padx=4, pady=4)
            btn_grid.columnconfigure(c, weight=1)
            ans_buttons.append(b)

    def _animate(self) -> None:
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return
            self.anim_phase += 0.08
            r = 24.0 + 1.8 * math.sin(self.anim_phase)
            self.hero_canvas.coords(self.banner_ring, 46 - r, 39 - r, 46 + r, 39 + r)
            self.win.after(55, self._animate)
        except tk.TclError:
            self.running = False


def open_guide_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera mapę świata oraz poradnik państw i stolic w wersji polskiej."""
    app = SaksWorldMapGuide(parent, lang="pl")
    if parent is None:
        app.win.mainloop()


def open_guide_en(parent: tk.Misc | None = None) -> None:
    """Opens the World Map and Countries & Capitals guide in English."""
    app = SaksWorldMapGuide(parent, lang="en")
    if parent is None:
        app.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    app = SaksWorldMapGuide(parent=None, lang=lang)
    app.win.mainloop()


if __name__ == "__main__":
    main()