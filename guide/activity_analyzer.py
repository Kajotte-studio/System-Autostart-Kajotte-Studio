#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł poradnika (katalog guide/): Analizator aktywności fizycznej i kalorii
Guide Module (guide/): Physical Activity & Calorie Analyzer (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import csv
from datetime import date, datetime, timedelta
import json
import math
import os
from pathlib import Path
import shutil
import subprocess  # nosec B404
import sys
import textwrap
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import uuid

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "activity_log.json"

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR_AV = TOOLS_DIR.parent

if str(BASE_DIR_AV) not in sys.path:
    sys.path.insert(0, str(BASE_DIR_AV))

from version_data import APP_VERSION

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
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent))  # nosec B603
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


def _wrap_cell(text: str, width: int) -> str:
    """Zawija tekst komórki Treeview do kilku linii bez ucinania."""
    return textwrap.fill(text.strip(), width=width)


def _short_display_path(path: Path) -> str:
    """Zwraca krótką ścieżkę względną do katalogu projektu, aby nie ucinała etykiet UI."""
    try:
        return path.relative_to(BASE_DIR).as_posix()
    except ValueError:
        parts = path.parts
        if len(parts) > 2:
            return f".../{'/'.join(parts[-2:])}"
        return str(path)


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


def _fit_and_center(win: tk.Wm, width: int, height: int) -> tuple[int, int]:
    """Dopasowuje rozmiar okna do ekranu i centruje je."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    fit_w = min(width, max(940, screen_w - 40))
    fit_h = min(height, max(650, screen_h - 60))
    pos_x = max(0, (screen_w // 2) - (fit_w // 2))
    pos_y = max(0, (screen_h // 2) - (fit_h // 2))
    win.geometry(f"{fit_w}x{fit_h}+{pos_x}+{pos_y}")
    return fit_w, fit_h


# --- Paleta SAKS Beta ---
BG_MAIN = "#f5f1e8"
BG_CARD = "#fffdf9"
BG_SOFT = "#f8f5ee"
BG_ALT = "#efe9dc"
BORDER = "#d6cfc2"
NAVY = "#141e30"
NAVY_SOFT = "#1e2f4d"
ACCENT = "#e09f3e"
CYAN = "#38bdf8"
TEXT_DARK = "#141e30"
TEXT_MUTED = "#475569"
GREEN_BTN = "#2b5b44"
GREEN_BTN_HOVER = "#357054"

CATEGORIES: list[dict[str, str]] = [
    {"id": "cardio", "pl": "Cardio", "en": "Cardio", "color": "#1d4ed8"},
    {"id": "strength", "pl": "Siła / kalistenika", "en": "Strength / Calisthenics", "color": "#2b5b44"},
    {"id": "sport", "pl": "Sport", "en": "Sports", "color": "#b45309"},
    {"id": "other", "pl": "Inne / mobilność", "en": "Other / Mobility", "color": "#64748b"},
]
CATEGORY_MAP: dict[str, dict[str, str]] = {c["id"]: c for c in CATEGORIES}

INTENSITIES: dict[str, dict[str, str]] = {
    "light": {"pl": "Lekka", "en": "Light"},
    "moderate": {"pl": "Umiarkowana", "en": "Moderate"},
    "high": {"pl": "Wysoka", "en": "High"},
}

ACTIVITY_FACTORS: list[tuple[str, float, str, str]] = [
    ("sedentary", 1.2, "Siedzący (brak ćwiczeń)", "Sedentary (little or no exercise)"),
    ("light", 1.375, "Lekka (1–3 dni/tydz.)", "Light (1–3 days/week)"),
    ("moderate", 1.55, "Umiarkowana (3–5 dni/tydz.)", "Moderate (3–5 days/week)"),
    ("active", 1.725, "Wysoka (6–7 dni/tydz.)", "High (6–7 days/week)"),
    ("very_active", 1.9, "Bardzo wysoka (praca fizyczna + sport)", "Very high (physical job + training)"),
]
ACTIVITY_FACTOR_MAP: dict[str, float] = {item[0]: item[1] for item in ACTIVITY_FACTORS}

# Kompletna baza aktywności (bez rozdrabniania na pojedyncze mięśnie)
EXERCISES: list[dict] = [
    # CARDIO
    {
        "id": "cycling", "category": "cardio", "pl": "Rower", "en": "Cycling",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (4.0, 6.8, 9.5), "rest_h": 24,
        "break_pl": "Nawodnienie co 20–30 min; powyżej 90 min przerwa 5 min.",
        "break_en": "Hydrate every 20–30 min; 5 min break over 90 min.",
        "tip_pl": "Przy wolnej jeździe (np. 3 h i 20 km) moduł automatycznie obniża MET na podstawie średniej prędkości. Pamiętaj o rozluźnieniu nadgarstków i karku.",
        "tip_en": "For leisurely rides, MET scales automatically based on average speed. Relax your wrists and neck on longer rides.",
    },
    {
        "id": "walking", "category": "cardio", "pl": "Spacer / marsz", "en": "Walking",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (2.8, 3.8, 4.8), "rest_h": 12,
        "break_pl": "Krótka przerwa co 60 min przy dystansie > 10 km.",
        "break_en": "Short break every 60 min when covering > 10 km.",
        "tip_pl": "Dłuższe marsze (12–20 km) mocno obciążają stopy i stawy skokowe. Wygodne buty z amortyzacją i dzień lżejszej aktywności chronią przed przeciążeniem.",
        "tip_en": "Long walks (12–20 km) tax your feet and ankles. Supportive shoes and a lighter day after big distances prevent overload.",
    },
    {
        "id": "running", "category": "cardio", "pl": "Bieganie / trucht", "en": "Running / Jogging",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (7.0, 9.8, 12.0), "rest_h": 48,
        "break_pl": "Rozgrzewka 5–8 min; po mocnym biegu 1 dzień lżejszy.",
        "break_en": "5–8 min warm-up; take an easy day after hard runs.",
        "tip_pl": "Nie zwiększaj tygodniowego dystansu biegowego o więcej niż ok. 10%. Nagłe skoki obciążenia to najczęstsza przyczyna bólu kolan i piszczeli.",
        "tip_en": "Avoid increasing weekly running volume by more than ~10%. Sudden spikes commonly cause knee or shin pain.",
    },
    {
        "id": "swimming", "category": "cardio", "pl": "Pływanie", "en": "Swimming",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (5.8, 7.5, 9.8), "rest_h": 24,
        "break_pl": "Przerwa 30–60 s co 2–4 długości; uzupełniaj wodę.",
        "break_en": "Rest 30–60 s every 2–4 laps; stay hydrated.",
        "tip_pl": "Świetna aktywność odciążająca stawy i kręgosłup. W polu notatki możesz wpisać styl (kraul, żabka, grzbiet) lub liczbę basenów.",
        "tip_en": "Great low-impact conditioning for joints and spine. Use the note field for stroke type or lap count.",
    },
    {
        "id": "hiking", "category": "cardio", "pl": "Wędrówka / trekking", "en": "Hiking / Trekking",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (5.0, 6.5, 8.0), "rest_h": 24,
        "break_pl": "Przerwa 5–10 min co 60–90 min marszu.",
        "break_en": "Rest 5–10 min every 60–90 min of hiking.",
        "tip_pl": "Przy podejściach lub marszu z plecakiem wybierz umiarkowaną albo wysoką intensywność, aby dokładniej oszacować wydatek energetyczny.",
        "tip_en": "Select moderate or high intensity for steep climbs or hiking with a backpack.",
    },
    {
        "id": "cardio_machine", "category": "cardio", "pl": "Rower stacj. / orbitrek / wioślarz", "en": "Stationary Bike / Elliptical / Rower",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (4.8, 7.0, 9.5), "rest_h": 24,
        "break_pl": "Woda co 15–20 min; przy interwałach 1–2 min schłodzenia.",
        "break_en": "Drink water every 15–20 min; cool down 1–2 min after intervals.",
        "tip_pl": "Stałe warunki w pomieszczeniu ułatwiają porównywanie wyników z tygodnia na tydzień. Wpisz dystans z licznika urządzenia, jeśli go pokazuje.",
        "tip_en": "Controlled indoor conditions make week-to-week comparison easy. Enter console distance if available.",
    },
    {
        "id": "jump_rope", "category": "cardio", "pl": "Skakanka", "en": "Jump Rope",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": False,
        "uses_weight": False, "met": (8.0, 10.5, 12.3), "rest_h": 48,
        "break_pl": "Interwały 1–2 min skakania / 30–60 s przerwy.",
        "break_en": "1–2 min jumping intervals with 30–60 s rest.",
        "tip_pl": "Bardzo intensywny wysiłek dla łydek i ścięgna Achillesa. Zacznij od krótkich sesji (5–10 min) na sprężystym podłożu.",
        "tip_en": "High load for calves and Achilles tendons. Start with short sessions (5–10 min) on a forgiving surface.",
    },
    # SIŁA / KALISTENIKA (połączone i przejrzyste)
    {
        "id": "strength_full", "category": "strength",
        "pl": "Siłownia / wolne ciężary", "en": "Gym / Free Weights",
        "modes": ["session", "sets"], "default_mode": "session",
        "supports_distance": False, "uses_weight": True, "is_timed": False,
        "met": (3.5, 5.0, 6.5), "active_met": 5.8, "sec_per_rep": 3.0, "rest_sec": 90, "rest_h": 48,
        "break_pl": "60–120 s między seriami; 48 h przerwy dla tej samej partii.",
        "break_en": "60–120 s between sets; 48 h recovery per muscle group.",
        "tip_pl": "Obejmuje cały trening na siłowni oraz ćwiczenia z hantlami, sztangą czy kettlebell. Wpisz notatkę (np. „FBW”, „góra”, „nogi”). W razie bólu stawów/ścięgien obniż ciężar.",
        "tip_en": "Covers full gym workouts, dumbbells, barbells, and kettlebells. Add a note (e.g. 'Full body', 'Upper', 'Legs'). Reduce load if joints or tendons ache.",
    },
    {
        "id": "calisthenics", "category": "strength",
        "pl": "Kalistenika (pompki, przysiady, drążek)", "en": "Calisthenics (Push-ups, Squats, Pull-ups)",
        "modes": ["sets", "session"], "default_mode": "sets",
        "supports_distance": False, "uses_weight": True, "is_timed": False,
        "met": (4.0, 6.0, 8.0), "active_met": 7.0, "sec_per_rep": 2.4, "rest_sec": 60, "rest_h": 48,
        "break_pl": "60–90 s przerwy między seriami; unikaj codziennych maksimów.",
        "break_en": "60–90 s between sets; avoid daily max-effort sets.",
        "tip_pl": "Jedna pozycja na pompki, przysiady, podciąganie, wykroki i dipy. W trybie „Serie × powt.” ciężar możesz zostawić na 0 kg lub wpisać dodatkowe obciążenie; w notatce dopisz ćwiczenie.",
        "tip_en": "Single entry for push-ups, squats, pull-ups, lunges, and dips. Leave weight at 0 kg for bodyweight or add external load; list exercises in the note field.",
    },
    {
        "id": "core_iso", "category": "strength",
        "pl": "Core / deska (plank) / stabilizacja", "en": "Core / Plank / Stability",
        "modes": ["timed_sets", "session"], "default_mode": "timed_sets",
        "supports_distance": False, "uses_weight": False, "is_timed": True,
        "met": (2.8, 3.8, 5.0), "active_met": 4.2, "sec_per_rep": 1.0, "rest_sec": 45, "rest_h": 24,
        "break_pl": "30–60 s przerwy między seriami; nie wstrzymuj oddechu.",
        "break_en": "30–60 s rest between sets; breathe steadily throughout.",
        "tip_pl": "W trybie serii wpisujesz czas pojedynczego powtórzenia w sekundach (np. 3 serie × 60 s). Dbaj o neutralne ustawienie kręgosłupa lędźwiowego.",
        "tip_en": "In sets mode, enter hold duration in seconds (e.g. 3 sets × 60 s). Keep a neutral lower back without sagging.",
    },
    {
        "id": "hiit_circuit", "category": "strength",
        "pl": "Trening obwodowy / HIIT", "en": "Circuit Training / HIIT",
        "modes": ["session"], "default_mode": "session",
        "supports_distance": False, "uses_weight": False,
        "met": (6.0, 8.0, 10.5), "rest_h": 48,
        "break_pl": "Maks. 2–3 razy w tygodniu; 48 h regeneracji po sesji.",
        "break_en": "Max 2–3 times weekly; allow 48 h recovery afterward.",
        "tip_pl": "Bardzo wysokie obciążenie dla układu nerwowego i krążenia. Zostaw sobie minimum 5 min schłodzenia po zakończeniu obwodu.",
        "tip_en": "High load for both cardiovascular and nervous systems. Include at least a 5-minute cool-down.",
    },
    # SPORT
    {
        "id": "football", "category": "sport", "pl": "Piłka nożna", "en": "Football / Soccer",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (6.0, 7.5, 9.5), "rest_h": 48,
        "break_pl": "Przerwy na wodę co 20–30 min; rozciągnij łydki i dwugłowe.",
        "break_en": "Hydration every 20–30 min; stretch calves and hamstrings.",
        "tip_pl": "Dynamiczne zwroty i sprinty zwiększają ryzyko kontuzji bez rozgrzewki. Poświęć 10 min na rozruch stawów przed grą.",
        "tip_en": "Quick cuts and sprints require a proper 10-minute joint and muscle warm-up before play.",
    },
    {
        "id": "basketball_volleyball", "category": "sport",
        "pl": "Koszykówka / siatkówka", "en": "Basketball / Volleyball",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": False,
        "uses_weight": False, "met": (4.5, 6.5, 8.0), "rest_h": 24,
        "break_pl": "Nawodnienie między setami/kwartami.",
        "break_en": "Hydrate between sets or quarters.",
        "tip_pl": "Częste wyskoki obciążają kolana i kostki — ląduj miękko na całych stopach i dbaj o stabilizację stawu skokowego.",
        "tip_en": "Frequent jumping taxes knees and ankles — land softly and keep ankle stability drills in your routine.",
    },
    {
        "id": "racket_sports", "category": "sport",
        "pl": "Tenis / squash / badminton", "en": "Tennis / Squash / Badminton",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": False,
        "uses_weight": False, "met": (5.0, 7.0, 9.0), "rest_h": 24,
        "break_pl": "Krótka przerwa co 15–20 min; rozluźniaj przedramię.",
        "break_en": "Short break every 15–20 min; relax your forearm.",
        "tip_pl": "Sporty rakietowe mocno angażują łokieć i nadgarstek dominującej ręki — zwróć uwagę na rozgrzewkę obręczy barkowej.",
        "tip_en": "Racket sports load the dominant elbow and wrist — warm up your shoulders and forearms thoroughly.",
    },
    {
        "id": "combat_sports", "category": "sport",
        "pl": "Sporty walki / boks", "en": "Combat Sports / Boxing",
        "modes": ["session"], "default_mode": "session",
        "supports_distance": False, "uses_weight": False,
        "met": (6.0, 8.5, 10.5), "rest_h": 48,
        "break_pl": "Rundy 2–3 min / 60 s przerwy; uzupełniaj elektrolity.",
        "break_en": "2–3 min rounds with 60 s rest; replace electrolytes.",
        "tip_pl": "Wyjątkowo duży wydatek energetyczny i potliwość. Uzupełniaj płyny już w trakcie treningu i nie pomijaj rozluźniania barków.",
        "tip_en": "Very high energy expenditure and sweat loss. Hydrate during rounds and loosen your shoulders afterward.",
    },
    {
        "id": "skating_ski", "category": "sport",
        "pl": "Rolki / łyżwy / narty", "en": "Skating / Skiing",
        "modes": ["cardio"], "default_mode": "cardio", "supports_distance": True,
        "uses_weight": False, "met": (5.0, 7.0, 9.0), "rest_h": 24,
        "break_pl": "Odpoczynek co 45–60 min; kontroluj zmęczenie ud.",
        "break_en": "Rest every 45–60 min; monitor thigh fatigue.",
        "tip_pl": "Większość urazów na stoku i rolkach pojawia się pod koniec jazdy, gdy mięśnie nóg są zmęczone — nie ignoruj sygnałów zmęczenia.",
        "tip_en": "Most skating and skiing injuries happen late in the session when legs fatigue — stop before form breaks down.",
    },
    # INNE / MOBILNOŚĆ
    {
        "id": "yoga_mobility", "category": "other",
        "pl": "Joga / stretching / mobilność", "en": "Yoga / Stretching / Mobility",
        "modes": ["session"], "default_mode": "session",
        "supports_distance": False, "uses_weight": False,
        "met": (2.3, 3.0, 4.0), "rest_h": 0,
        "break_pl": "Idealne jako dzień aktywnej regeneracji.",
        "break_en": "Ideal for an active recovery day.",
        "tip_pl": "Świetne uzupełnienie dla roweru i siłowni. Rozciągaj się do lekkiego napięcia — nigdy do ostrego bólu.",
        "tip_en": "Excellent complement to cycling and lifting. Stretch to mild tension, never sharp pain.",
    },
    {
        "id": "stairs", "category": "other", "pl": "Wchodzenie po schodach", "en": "Stair Climbing",
        "modes": ["session"], "default_mode": "session",
        "supports_distance": False, "uses_weight": False,
        "met": (4.5, 6.5, 8.8), "rest_h": 24,
        "break_pl": "Spokojny oddech; uważaj przy schodzeniu na kolana.",
        "break_en": "Steady breathing; protect knees while descending.",
        "tip_pl": "Krótki, ale wymagający bodziec dla ud i pośladków. Świetny trening bez wychodzenia z domu lub jako urozmaicenie spaceru.",
        "tip_en": "Compact yet demanding workout for quads and glutes. Great add-on to walking.",
    },
    {
        "id": "dancing", "category": "other", "pl": "Taniec", "en": "Dancing",
        "modes": ["session"], "default_mode": "session",
        "supports_distance": False, "uses_weight": False,
        "met": (3.5, 5.0, 7.0), "rest_h": 12,
        "break_pl": "Przerwa na wodę co 30 min.",
        "break_en": "Water break every 30 min.",
        "tip_pl": "Poprawia koordynację, równowagę i kondycję przy niskim odczuwalnym stresie treningowym.",
        "tip_en": "Improves coordination, balance, and aerobic fitness with low perceived monotony.",
    },
    {
        "id": "manual_work", "category": "other",
        "pl": "Praca fizyczna / ogród / remont", "en": "Manual Labor / Gardening / DIY",
        "modes": ["session"], "default_mode": "session",
        "supports_distance": False, "uses_weight": False,
        "met": (3.0, 4.2, 5.8), "rest_h": 12,
        "break_pl": "Przerwa 10 min co 60–90 min; dbaj o postawę pleców.",
        "break_en": "10 min break every 60–90 min; watch your back posture.",
        "tip_pl": "Kilka godzin malowania, noszenia czy pracy w ogrodzie to realny wysiłek — warto uwzględnić go w dziennym bilansie, zanim dołożysz ciężki trening.",
        "tip_en": "Hours of painting, carrying, or gardening count as real load — factor it in before adding heavy training.",
    },
]

EXERCISE_MAP: dict[str, dict] = {ex["id"]: ex for ex in EXERCISES}

# Kompatybilność wsteczna ze starszymi wpisami w data/activity_log.json
LEGACY_ID_MAP: dict[str, tuple[str, str]] = {
    "pushups": ("calisthenics", "Pompki"),
    "squats": ("calisthenics", "Przysiady"),
    "heel_raises": ("calisthenics", "Wspięcia na palce"),
    "dumbbell_biceps": ("strength_full", "Hantle — biceps"),
    "dumbbell_triceps": ("strength_full", "Hantle — triceps"),
    "dumbbell_shoulders": ("strength_full", "Hantle — barki"),
}


def _default_profile() -> dict:
    return {
        "weight_kg": 75.0,
        "height_cm": 178.0,
        "age": 35,
        "sex": "m",
        "activity_level": "moderate",
        "daily_kcal_goal": 450,
        "weekly_days_goal": 4,
    }


def _default_data() -> dict:
    return {
        "schema_version": 2,
        "user_profile": _default_profile(),
        "workouts": [],
    }


def _normalize_workout_record(raw_w: dict) -> dict:
    """Ujednolica starsze i nowe rekordy treningów w pliku JSON."""
    w = dict(raw_w)
    if not w.get("id"):
        w["id"] = uuid.uuid4().hex[:10]

    ex_id = str(w.get("exercise_id", "cycling"))
    note = str(w.get("note", "")).strip()
    if ex_id in LEGACY_ID_MAP:
        mapped_id, legacy_label = LEGACY_ID_MAP[ex_id]
        w["exercise_id"] = mapped_id
        if not note:
            note = legacy_label
        w["note"] = note
        ex_id = mapped_id

    ex = EXERCISE_MAP.get(ex_id)
    if not w.get("category"):
        w["category"] = ex["category"] if ex else ("cardio" if w.get("kind") == "cardio" else "strength")

    if not w.get("mode"):
        if w.get("kind") == "cardio":
            w["mode"] = "cardio"
        elif w.get("sets"):
            w["mode"] = "sets"
        else:
            w["mode"] = "session"

    w.setdefault("time", "")
    w.setdefault("duration_min", 0.0)
    w.setdefault("distance_km", 0.0)
    w.setdefault("avg_speed_kmh", 0.0)
    w.setdefault("sets", 0)
    w.setdefault("reps", 0)
    w.setdefault("weight_kg", 0.0)
    w.setdefault("volume_kg", 0.0)
    w.setdefault("intensity", "moderate")
    w.setdefault("rpe", 5)
    w.setdefault("met", 0.0)
    w.setdefault("kcal", 0.0)
    w.setdefault("note", note)

    if float(w["duration_min"] or 0.0) <= 0 and int(w["sets"] or 0) > 0 and int(w["reps"] or 0) > 0:
        sec_rep = ex.get("sec_per_rep", 2.6) if ex else 2.6
        rest_s = ex.get("rest_sec", 60) if ex else 60
        total_s = int(w["sets"]) * int(w["reps"]) * sec_rep + max(0, int(w["sets"]) - 1) * rest_s
        w["duration_min"] = round(max(1.0, total_s / 60.0), 1)

    return w


def _load_data() -> dict:
    """Wczytuje plik JSON z katalogu data/ lub zwraca domyślną strukturę v2."""
    if not DATA_FILE.exists():
        return _default_data()
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return _default_data()
        profile = _default_profile()
        if isinstance(raw.get("user_profile"), dict):
            profile.update(raw["user_profile"])
        workouts_raw = raw.get("workouts", [])
        workouts = (
            [_normalize_workout_record(w) for w in workouts_raw if isinstance(w, dict)]
            if isinstance(workouts_raw, list)
            else []
        )
        workouts.sort(key=lambda item: (item.get("date", ""), item.get("time", "")), reverse=True)
        return {
            "schema_version": 2,
            "user_profile": profile,
            "workouts": workouts,
        }
    except (OSError, json.JSONDecodeError):
        return _default_data()


def _save_data(data: dict) -> bool:
    """Zapisuje historię i profil do data/activity_log.json."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        data["schema_version"] = 2
        DATA_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except OSError:
        return False


def _intensity_index(intensity: str) -> int:
    if intensity == "light":
        return 0
    if intensity == "high":
        return 2
    return 1


def _speed_based_met(ex_id: str, avg_speed_kmh: float) -> float | None:
    """Zwraca MET wyznaczony z prędkości (jeśli aktywność wspiera taką skalę)."""
    if avg_speed_kmh <= 0:
        return None
    if ex_id == "cycling":
        if avg_speed_kmh < 10.0:
            return 3.5
        if avg_speed_kmh < 13.0:
            return 4.0
        if avg_speed_kmh < 16.0:
            return 5.8
        if avg_speed_kmh < 19.0:
            return 6.8
        if avg_speed_kmh < 22.0:
            return 8.0
        if avg_speed_kmh < 26.0:
            return 10.0
        return 12.0
    if ex_id == "walking":
        if avg_speed_kmh < 3.5:
            return 2.8
        if avg_speed_kmh < 4.5:
            return 3.5
        if avg_speed_kmh < 5.5:
            return 4.3
        if avg_speed_kmh < 6.5:
            return 5.0
        return 6.0
    if ex_id == "running":
        if avg_speed_kmh < 7.0:
            return 6.0
        if avg_speed_kmh < 8.5:
            return 8.3
        if avg_speed_kmh < 10.0:
            return 9.8
        if avg_speed_kmh < 12.0:
            return 11.5
        return 13.5
    return None


def _compute_metrics(
    ex: dict,
    mode: str,
    user_weight_kg: float,
    intensity: str,
    duration_min: float = 0.0,
    distance_km: float = 0.0,
    sets: int = 0,
    reps: int = 0,
    load_kg: float = 0.0,
) -> dict:
    """Zwraca komplet wyliczeń dla podglądu na żywo i zapisu."""
    idx = _intensity_index(intensity)
    met_tuple = ex.get("met", (4.0, 5.5, 7.0))
    intensity_met = float(met_tuple[idx])
    res = {
        "kcal": 0.0,
        "met": intensity_met,
        "kcal_per_h": 0.0,
        "duration_min": 0.0,
        "distance_km": 0.0,
        "avg_speed_kmh": 0.0,
        "pace_str": "—",
        "volume_kg": 0.0,
        "sets": 0,
        "reps": 0,
        "weight_kg": 0.0,
    }

    if mode in ("cardio", "session"):
        dur = max(0.0, duration_min)
        dist = max(0.0, distance_km) if ex.get("supports_distance") else 0.0
        hours = dur / 60.0
        avg_spd = (dist / hours) if (hours > 0 and dist > 0) else 0.0
        speed_met = _speed_based_met(ex["id"], avg_spd) if mode == "cardio" else None
        met = speed_met if speed_met is not None else intensity_met
        kcal = met * user_weight_kg * hours
        kcal_per_h = met * user_weight_kg if hours > 0 else 0.0
        pace = "—"
        if dist > 0 and dur > 0:
            pace_min = dur / dist
            p_m = int(pace_min)
            p_s = int(round((pace_min - p_m) * 60))
            if p_s == 60:
                p_m += 1
                p_s = 0
            pace = f"{p_m}:{p_s:02d} min/km"
        res.update({
            "kcal": round(kcal, 1),
            "met": round(met, 2),
            "kcal_per_h": round(kcal_per_h, 0),
            "duration_min": round(dur, 1),
            "distance_km": round(dist, 2),
            "avg_speed_kmh": round(avg_spd, 2),
            "pace_str": pace,
        })
    else:
        s_cnt = max(0, sets)
        r_cnt = max(0, reps)
        w_val = max(0.0, load_kg) if ex.get("uses_weight") else 0.0
        sec_per_rep = float(ex.get("sec_per_rep", 2.5))
        rest_sec = float(ex.get("rest_sec", 60))
        active_met_base = float(ex.get("active_met", 6.0))
        int_mult = (0.85, 1.0, 1.18)[idx]
        active_s = s_cnt * r_cnt * sec_per_rep
        rest_s = max(0, s_cnt - 1) * rest_sec
        total_min = (active_s + rest_s) / 60.0 if (s_cnt > 0 and r_cnt > 0) else 0.0
        load_factor = 1.0 + min(0.55, (w_val / max(user_weight_kg, 40.0)) * 0.65)
        active_met = active_met_base * int_mult * load_factor
        kcal = ((active_s / 3600.0) * active_met + (rest_s / 3600.0) * 1.8) * user_weight_kg
        avg_met = (kcal / (user_weight_kg * (total_min / 60.0))) if (total_min > 0 and user_weight_kg > 0) else intensity_met
        kcal_per_h = avg_met * user_weight_kg if total_min > 0 else 0.0
        volume = float(s_cnt * r_cnt) * w_val if (ex.get("uses_weight") and not ex.get("is_timed")) else 0.0
        res.update({
            "kcal": round(kcal, 1),
            "met": round(avg_met, 2),
            "kcal_per_h": round(kcal_per_h, 0),
            "duration_min": round(total_min, 1),
            "volume_kg": round(volume, 1),
            "sets": s_cnt,
            "reps": r_cnt,
            "weight_kg": round(w_val, 2),
        })

    return res


def _parse_date(date_str: str) -> date | None:
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _calc_bmi_bmr_tdee(profile: dict) -> dict:
    """Oblicza BMI, BMR (Mifflin-St Jeor) oraz TDEE na podstawie profilu."""
    w = max(20.0, float(profile.get("weight_kg", 75.0)))
    h = max(100.0, float(profile.get("height_cm", 178.0)))
    age = max(10, int(profile.get("age", 35)))
    sex = str(profile.get("sex", "m")).lower()
    act_key = str(profile.get("activity_level", "moderate"))
    factor = ACTIVITY_FACTOR_MAP.get(act_key, 1.55)

    h_m = h / 100.0
    bmi = w / (h_m * h_m)
    bmr = 10.0 * w + 6.25 * h - 5.0 * age + (5.0 if sex == "m" else -161.0)
    tdee = bmr * factor
    return {
        "bmi": round(bmi, 1),
        "bmr": round(bmr),
        "tdee": round(tdee),
    }


class SaksActivityAnalyzer:
    """Rozbudowany moduł Analizatora aktywności fizycznej dla SAKS Beta."""

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.configure(bg=BG_MAIN)
        if not self.is_standalone:
            self.win.transient(parent)

        self.win_w, self.win_h = _fit_and_center(self.win, 1120, 770)
        self.win.minsize(960, 660)

        self.running = True
        self.anim_phase = 0.0
        self.preview_ready = False
        self._last_goal_val = 0.0
        self._last_goal_target = 450.0
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)
        self.win.bind("<Escape>", lambda _e: self.close_window())

        self.data = _load_data()
        prof = self.data["user_profile"]

        # Stan formularza i nawigacji
        self.active_tab_idx = 0
        self.selected_cat = "cardio"
        self.selected_ex_id = "cycling"
        self.selected_mode = "cardio"
        self.editing_id: str | None = None

        self.hist_sort_col = "date"
        self.hist_sort_desc = True
        self.filtered_history: list[dict] = []

        # Zmienne Tk (zachowywane przy zmianie języka)
        self.weight_var = tk.StringVar(value=str(prof.get("weight_kg", 75.0)))
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.time_var = tk.StringVar(value=datetime.now().strftime("%H:%M"))
        self.duration_var = tk.StringVar(value="60")
        self.distance_var = tk.StringVar(value="10")
        self.sets_var = tk.StringVar(value="3")
        self.reps_var = tk.StringVar(value="40")
        self.load_kg_var = tk.StringVar(value="0")
        self.intensity_var = tk.StringVar(value="moderate")
        self.rpe_var = tk.IntVar(value=5)
        self.note_var = tk.StringVar(value="")

        # Zmienne filtrów historii
        self.hist_search_var = tk.StringVar(value="")
        self.hist_cat_var = tk.StringVar(value="all")
        self.hist_range_var = tk.StringVar(value="30")

        # Zmienne profilu
        self.prof_weight_var = tk.StringVar(value=str(prof.get("weight_kg", 75.0)))
        self.prof_height_var = tk.StringVar(value=str(prof.get("height_cm", 178.0)))
        self.prof_age_var = tk.StringVar(value=str(prof.get("age", 35)))
        self.prof_sex_var = tk.StringVar(value=str(prof.get("sex", "m")))
        self.prof_act_var = tk.StringVar(value=str(prof.get("activity_level", "moderate")))
        self.prof_kcal_goal_var = tk.StringVar(value=str(prof.get("daily_kcal_goal", 450)))
        self.prof_days_goal_var = tk.StringVar(value=str(prof.get("weekly_days_goal", 4)))

        self.status_var = tk.StringVar(value="")

        # Reakcja na żywo
        for var in (
            self.weight_var, self.date_var, self.duration_var, self.distance_var,
            self.sets_var, self.reps_var, self.load_kg_var, self.intensity_var,
            self.rpe_var,
        ):
            var.trace_add("write", lambda *_args: self._update_live_preview())
        self.hist_search_var.trace_add("write", lambda *_args: self._refresh_history_tab())

        self._setup_styles()
        self._build_ui()
        self.preview_ready = True
        self._refresh_category_controls()
        self._rebuild_dynamic_fields()
        self._refresh_all()
        self._animate()

    def t(self, pl_text: str, en_text: str) -> str:
        return pl_text if self.lang == "pl" else en_text

    def _fmt_num(self, value: float, decimals: int = 0) -> str:
        formatted = f"{value:,.{decimals}f}"
        if self.lang == "pl":
            return formatted.replace(",", " ").replace(".", ",")
        return formatted

    def _setup_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Saks.TNotebook", background=BG_MAIN, borderwidth=0)
        style.configure(
            "Saks.TNotebook.Tab",
            background=BG_ALT,
            foreground=TEXT_DARK,
            padding=(14, 7),
            font=("TkDefaultFont", 9, "bold"),
            borderwidth=0,
        )
        style.map(
            "Saks.TNotebook.Tab",
            background=[("selected", BG_CARD), ("active", "#e4dccb")],
            foreground=[("selected", NAVY)],
        )

        for style_name, row_h in (("Saks.Treeview", 24), ("SaksRef.Treeview", 38)):
            style.configure(
                style_name,
                background=BG_CARD,
                fieldbackground=BG_CARD,
                foreground=TEXT_DARK,
                rowheight=row_h,
                borderwidth=0,
                font=("TkDefaultFont", 8),
            )
            style.configure(
                f"{style_name}.Heading",
                background="#e8e1d3",
                foreground=NAVY,
                font=("TkDefaultFont", 8, "bold"),
                relief="flat",
                padding=(4, 5),
            )
            style.map(
                style_name,
                background=[("selected", "#dbeafe")],
                foreground=[("selected", NAVY)],
            )
            style.map(f"{style_name}.Heading", background=[("active", "#dcd3c2")])

        style.configure("TCombobox", fieldbackground=BG_SOFT, background=BG_ALT)

    def _toggle_language(self) -> None:
        if hasattr(self, "notebook"):
            self.active_tab_idx = self.notebook.index(self.notebook.select())
        self.preview_ready = False
        self.lang = "en" if self.lang == "pl" else "pl"

        for child in self.win.winfo_children():
            child.destroy()

        self._build_ui()
        self.preview_ready = True
        self._refresh_category_controls()
        self._rebuild_dynamic_fields()
        self._refresh_all()
        self.notebook.select(self.active_tab_idx)
        self.status_var.set(
            self.t("Zmieniono język na polski.", "Language switched to English.")
        )

    def close_window(self) -> None:
        self.running = False
        self.win.destroy()

    def _build_ui(self) -> None:
        self.win.title(
            self.t(
                "SAKS Beta — Analizator aktywności fizycznej i kalorii",
                "SAKS Beta — Physical Activity & Calorie Analyzer",
            )
        )

        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            height=76,
            bg=NAVY,
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.bind("<Configure>", lambda _e: self._draw_hero_bg())

        self.hero_line = self.hero_canvas.create_line(0, 74, self.win_w, 74, fill=ACCENT, width=2)
        cx, cy = 44, 38
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 24, cy - 24, cx + 24, cy + 24, outline=CYAN, width=2
        )
        self.hero_canvas.create_oval(
            cx - 17, cy - 17, cx + 17, cy + 17, fill=NAVY_SOFT, outline=ACCENT, width=1.5
        )
        self.hero_canvas.create_text(
            cx, cy, text="FIT", fill="#f8fafc", font=("Consolas", 8, "bold")
        )
        self.hero_canvas.create_text(
            84, 24,
            text=self.t(
                "ANALIZATOR AKTYWNOŚCI FIZYCZNEJ — KALORIE, TABELE I REGENERACJA",
                "PHYSICAL ACTIVITY ANALYZER — CALORIES, TABLES & RECOVERY",
            ),
            anchor="w", fill="#f8fafc", font=("TkDefaultFont", 12, "bold"),
        )
        self.hero_canvas.create_text(
            84, 49,
            text=self.t(
                f"Lokalny zapis: data/activity_log.json  •  Wartości orientacyjne (standard MET)  •  SAKS Beta {APP_VERSION}  •",
                f"Local storage: data/activity_log.json  •  Estimated values (MET standard)  •  SAKS Beta {APP_VERSION}  •",
            ),
            anchor="w", fill="#cbd5e1", font=("TkDefaultFont", 9),
        )
        self.pulse_line = self.hero_canvas.create_line(0, 0, 1, 0, fill=CYAN, width=1.5)

        # --- Dolny pasek statusu ---
        bottom_bar = tk.Frame(self.win, bg=BG_MAIN, padx=14, pady=7)
        bottom_bar.pack(side="bottom", fill="x")
        tk.Frame(self.win, bg=BORDER, height=1).pack(side="bottom", fill="x")

        tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg=BG_MAIN,
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        tk.Button(
            bottom_bar,
            text=self.t("Zamknij", "Close"),
            width=13,
            bg="#e7e0d2",
            fg=TEXT_DARK,
            font=("TkDefaultFont", 9),
            relief="flat",
            padx=6,
            pady=3,
            cursor="hand2",
            command=self.close_window,
        ).pack(side="right")

        tk.Button(
            bottom_bar,
            text=self.t("EN (English)", "PL (Polski)"),
            width=12,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("TkDefaultFont", 9, "bold"),
            relief="flat",
            padx=6,
            pady=3,
            cursor="hand2",
            command=self._toggle_language,
        ).pack(side="right", padx=(0, 8))

        # --- Zakładki Notebook ---
        body = tk.Frame(self.win, bg=BG_MAIN, padx=12, pady=8)
        body.pack(fill="both", expand=True)

        self.notebook = ttk.Notebook(body, style="Saks.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        self.tab_entry = tk.Frame(self.notebook, bg=BG_MAIN, pady=8)
        self.tab_history = tk.Frame(self.notebook, bg=BG_MAIN, pady=8)
        self.tab_analytics = tk.Frame(self.notebook, bg=BG_MAIN, pady=8)
        self.tab_profile = tk.Frame(self.notebook, bg=BG_MAIN, pady=8)

        self.notebook.add(self.tab_entry, text=self.t("  Nowy trening i podgląd  ", "  New Workout & Preview  "))
        self.notebook.add(self.tab_history, text=self.t("  Dziennik i tabele  ", "  Workout Log & Tables  "))
        self.notebook.add(self.tab_analytics, text=self.t("  Analiza i wykresy  ", "  Analytics & Charts  "))
        self.notebook.add(self.tab_profile, text=self.t("  Profil, poradnik i dane  ", "  Profile, Guide & Data  "))

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self._build_entry_tab()
        self._build_history_tab()
        self._build_analytics_tab()
        self._build_profile_tab()

    def _draw_hero_bg(self) -> None:
        w = max(400, self.hero_canvas.winfo_width())
        self.hero_canvas.coords(self.hero_line, 0, 74, w, 74)
        self._draw_pulse_wave()

    def _draw_pulse_wave(self) -> None:
        w = self.hero_canvas.winfo_width()
        if w < 700:
            self.hero_canvas.coords(self.pulse_line, -10, -10, -9, -9)
            return
        start_x = w - 210
        pts: list[float] = []
        for i in range(48):
            x = start_x + i * 4
            phase = (i * 0.25) - self.anim_phase * 0.9
            s = math.sin(phase)
            spike = 0.0
            m = phase % (math.pi * 2.0)
            if 2.6 < m < 2.95:
                spike = -14.0
            elif 2.95 <= m < 3.2:
                spike = 11.0
            y = 38.0 + s * 2.5 + spike
            pts.extend([x, y])
        self.hero_canvas.coords(self.pulse_line, *pts)

    # =========================================================================
    # ZAKŁADKA 1: NOWY TRENING I PODGLĄD NA ŻYWO
    # =========================================================================
    def _build_entry_tab(self) -> None:
        left_card = tk.Frame(
            self.tab_entry,
            bg=BG_CARD,
            highlightbackground=BORDER,
            highlightthickness=1,
            width=440,
            padx=14,
            pady=10,
        )
        left_card.pack(side="left", fill="y", padx=(0, 10))
        left_card.pack_propagate(False)

        hdr = tk.Frame(left_card, bg=BG_CARD)
        hdr.pack(fill="x", pady=(0, 6))
        self.form_title_lbl = tk.Label(
            hdr,
            text=self.t("Wprowadź dane treningu", "Log Workout Details"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 11, "bold"),
        )
        self.form_title_lbl.pack(side="left")

        self.edit_badge = tk.Label(
            hdr, text="", bg="#fef3c7", fg="#92400e",
            font=("Consolas", 8, "bold"), padx=6, pady=1,
        )

        # Szybki pasek: waga, data, godzina
        top_grid = tk.Frame(left_card, bg=BG_SOFT, padx=8, pady=6)
        top_grid.pack(fill="x", pady=(0, 8))

        tk.Label(top_grid, text=self.t("Waga (kg)", "Weight (kg)"), bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 7, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(top_grid, text=self.t("Data (RRRR-MM-DD)", "Date (YYYY-MM-DD)"), bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 7, "bold")).grid(row=0, column=1, sticky="w", padx=10)
        tk.Label(top_grid, text=self.t("Godzina", "Time"), bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 7, "bold")).grid(row=0, column=2, sticky="w")

        tk.Entry(top_grid, textvariable=self.weight_var, width=9, font=("Consolas", 9), relief="solid", bd=1).grid(row=1, column=0, sticky="w", pady=(2, 0))
        tk.Entry(top_grid, textvariable=self.date_var, width=13, font=("Consolas", 9), relief="solid", bd=1).grid(row=1, column=1, sticky="w", padx=10, pady=(2, 0))
        tk.Entry(top_grid, textvariable=self.time_var, width=8, font=("Consolas", 9), relief="solid", bd=1).grid(row=1, column=2, sticky="w", pady=(2, 0))

        # Kategorie (4 przyciski)
        tk.Label(
            left_card,
            text=self.t("1. Kategoria treningu", "1. Activity Category"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 3))

        cat_row = tk.Frame(left_card, bg=BG_CARD)
        cat_row.pack(fill="x", pady=(0, 8))
        self.cat_buttons: dict[str, tk.Button] = {}
        for idx, cat in enumerate(CATEGORIES):
            cid = cat["id"]
            b = tk.Button(
                cat_row,
                text=cat[self.lang],
                font=("TkDefaultFont", 8, "bold"),
                relief="flat",
                padx=4,
                pady=5,
                cursor="hand2",
                command=lambda x=cid: self._select_category(x),
            )
            b.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 3, 0))
            cat_row.columnconfigure(idx, weight=1)
            self.cat_buttons[cid] = b

        # Wybór aktywności
        tk.Label(
            left_card,
            text=self.t("2. Aktywność / dyscyplina", "2. Activity / Discipline"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 2))

        self.ex_combo = ttk.Combobox(left_card, state="readonly", font=("TkDefaultFont", 9))
        self.ex_combo.pack(fill="x", pady=(0, 6))
        self.ex_combo.bind("<<ComboboxSelected>>", self._on_exercise_selected)

        # Przełącznik trybu (np. sesja vs serie dla siły/kalisteniki)
        self.mode_bar = tk.Frame(left_card, bg=BG_CARD)
        self.mode_bar.pack(fill="x", pady=(0, 6))

        # Dynamiczne pola pomiarowe
        self.fields_frame = tk.Frame(left_card, bg=BG_SOFT, padx=10, pady=8)
        self.fields_frame.pack(fill="x", pady=(0, 8))

        # Intensywność + RPE
        meta_box = tk.Frame(left_card, bg=BG_CARD)
        meta_box.pack(fill="x", pady=(0, 6))

        tk.Label(
            meta_box,
            text=self.t("3. Intensywność", "3. Intensity"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 2))

        int_row = tk.Frame(meta_box, bg=BG_CARD)
        int_row.grid(row=1, column=0, sticky="w")
        self.int_buttons: dict[str, tk.Button] = {}
        for i_idx, key in enumerate(("light", "moderate", "high")):
            lbl = INTENSITIES[key][self.lang]
            btn = tk.Button(
                int_row, text=lbl, font=("TkDefaultFont", 8),
                relief="flat", padx=8, pady=3, cursor="hand2",
                command=lambda k=key: self._set_intensity(k),
            )
            btn.grid(row=0, column=i_idx, padx=(0, 4))
            self.int_buttons[key] = btn

        tk.Label(
            meta_box,
            text=self.t("Zmęczenie RPE (1–10)", "Effort RPE (1–10)"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold"),
        ).grid(row=0, column=1, sticky="w", padx=(14, 0), pady=(0, 2))

        rpe_frame = tk.Frame(meta_box, bg=BG_CARD)
        rpe_frame.grid(row=1, column=1, sticky="w", padx=(14, 0))
        tk.Scale(
            rpe_frame, from_=1, to=10, orient="horizontal",
            variable=self.rpe_var, length=112, showvalue=False,
            bg=BG_CARD, highlightthickness=0, troughcolor=BG_ALT,
        ).pack(side="left")
        self.rpe_badge = tk.Label(
            rpe_frame, text="5/10", width=4, bg=BG_SOFT,
            fg=TEXT_DARK, font=("Consolas", 8, "bold"),
        )
        self.rpe_badge.pack(side="left", padx=(4, 0))

        # Notatka
        tk.Label(
            left_card,
            text=self.t("Notatka (np. ćwiczenia, trasa, samopoczucie)", "Note (e.g. exercises, route, how you felt)"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(2, 2))
        tk.Entry(left_card, textvariable=self.note_var, font=("TkDefaultFont", 9), relief="solid", bd=1).pack(fill="x", pady=(0, 10))

        # Przyciski zapisu
        btn_row = tk.Frame(left_card, bg=BG_CARD)
        btn_row.pack(fill="x", pady=(2, 0))
        self.btn_save = tk.Button(
            btn_row,
            text=self.t("+ Zapisz trening", "+ Save Workout"),
            bg=GREEN_BTN, fg="#ffffff",
            activebackground=GREEN_BTN_HOVER, activeforeground="#ffffff",
            font=("TkDefaultFont", 9, "bold"), relief="flat", pady=7,
            cursor="hand2", command=self._save_workout,
        )
        self.btn_save.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_reset_form = tk.Button(
            btn_row,
            text=self.t("Reset", "Reset"),
            bg=BG_ALT, fg=TEXT_DARK,
            font=("TkDefaultFont", 9), relief="flat", padx=12, pady=7,
            cursor="hand2", command=self._cancel_or_reset_form,
        )
        self.btn_reset_form.pack(side="right")

        # --- PRAWA KOLUMNA ---
        right_col = tk.Frame(self.tab_entry, bg=BG_MAIN)
        right_col.pack(side="left", fill="both", expand=True)

        # Karta: podgląd kalkulacji na żywo (równe kafelki KPI z jednostkami)
        preview_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, padx=14, pady=10,
        )
        preview_card.pack(fill="x", pady=(0, 8))

        p_hdr = tk.Frame(preview_card, bg=BG_CARD)
        p_hdr.pack(fill="x", pady=(0, 7))
        tk.Label(
            p_hdr,
            text=self.t("PODGLĄD KALKULACJI NA ŻYWO", "LIVE CALCULATION PREVIEW"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"),
        ).pack(side="left")
        self.preview_sub_lbl = tk.Label(
            p_hdr, text="", bg="#e8eef7", fg="#1a4b8c",
            font=("Consolas", 8, "bold"), padx=7, pady=2,
        )
        self.preview_sub_lbl.pack(side="right")

        kpi_grid = tk.Frame(preview_card, bg=BG_CARD)
        kpi_grid.pack(fill="x", pady=(0, 6))
        self.prev_kpis: dict[str, tuple[tk.Label, tk.Label, tk.Label]] = {}
        kpi_defs = [
            ("kcal", self.t("Szac. kalorie", "Est. Calories"), "kcal", "#1d4ed8"),
            ("met", self.t("Współcz. MET", "MET Factor"), "MET", NAVY),
            ("time", self.t("Czas wysiłku", "Duration"), "min", GREEN_BTN),
            ("extra", self.t("Tempo spalania", "Burn Rate"), "kcal/h", "#b45309"),
        ]
        for idx, (k, title_txt, unit_txt, accent_col) in enumerate(kpi_defs):
            box = tk.Frame(
                kpi_grid, bg=BG_SOFT,
                highlightbackground=BORDER, highlightthickness=1,
            )
            box.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 6, 0))
            kpi_grid.columnconfigure(idx, weight=1, uniform="kpi")

            tk.Frame(box, bg=accent_col, height=3).pack(fill="x")
            inner = tk.Frame(box, bg=BG_SOFT, padx=9, pady=6)
            inner.pack(fill="both", expand=True)

            t_lbl = tk.Label(
                inner, text=title_txt, bg=BG_SOFT, fg=TEXT_MUTED,
                font=("TkDefaultFont", 7, "bold"), anchor="w",
            )
            t_lbl.pack(fill="x")

            val_row = tk.Frame(inner, bg=BG_SOFT)
            val_row.pack(fill="x", pady=(2, 0))
            v_lbl = tk.Label(
                val_row, text="—", bg=BG_SOFT, fg=TEXT_DARK if k != "kcal" else accent_col,
                font=("TkDefaultFont", 13, "bold"), anchor="w",
            )
            v_lbl.pack(side="left")
            u_lbl = tk.Label(
                val_row, text=unit_txt, bg=BG_SOFT, fg=TEXT_MUTED,
                font=("TkDefaultFont", 8, "bold"), anchor="sw",
            )
            u_lbl.pack(side="left", padx=(4, 0), pady=(3, 0))

            self.prev_kpis[k] = (v_lbl, u_lbl, t_lbl)

        # Subtelna linia ostrzeżenia dla nietypowych danych (np. marsz 10 km/h, 180 min siłowni)
        self.preview_warn_lbl = tk.Label(
            preview_card, text="", bg="#fefce8", fg="#854d0e",
            highlightbackground="#fde047", highlightthickness=1,
            font=("TkDefaultFont", 8), anchor="w", padx=8, pady=3,
            wraplength=580, justify="left",
        )

        # Pasek dziennego celu po dodaniu tego wpisu
        self.goal_lbl = tk.Label(
            preview_card, text="", bg=BG_CARD, fg=TEXT_MUTED,
            font=("TkDefaultFont", 8), anchor="w",
        )
        self.goal_lbl.pack(fill="x", pady=(4, 3))
        self.goal_bar_canvas = tk.Canvas(
            preview_card, height=16, bg=BG_CARD, highlightthickness=0,
        )
        self.goal_bar_canvas.pack(fill="x")
        self.goal_bar_canvas.bind(
            "<Configure>",
            lambda _e: self._draw_goal_bar(self._last_goal_val, self._last_goal_target),
        )

        # Karta: ostrzeżenie i zalecane przerwy
        self.alert_box = tk.Frame(
            right_col, bg="#eef6f0", highlightbackground="#b7dcc2",
            highlightthickness=1, padx=12, pady=8,
        )
        self.alert_box.pack(fill="x", pady=(0, 8))
        self.alert_title = tk.Label(
            self.alert_box, text="", bg="#eef6f0", fg="#166534",
            font=("Consolas", 8, "bold"), anchor="w",
        )
        self.alert_title.pack(fill="x")
        self.alert_msg = tk.Label(
            self.alert_box, text="", bg="#eef6f0", fg="#1e293b",
            font=("TkDefaultFont", 8), wraplength=590, justify="left", anchor="w",
        )
        self.alert_msg.pack(fill="x", pady=(2, 0))

        # Karta: porada techniczna
        tip_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, padx=12, pady=8,
        )
        tip_card.pack(fill="x", pady=(0, 8))
        tk.Label(
            tip_card,
            text=self.t("PORADA TECHNICZNA I BEZPIECZEŃSTWO", "TECHNIQUE & SAFETY GUIDE"),
            bg=BG_CARD, fg=GREEN_BTN, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x")
        self.tip_label = tk.Label(
            tip_card, text="", bg=BG_CARD, fg=TEXT_DARK,
            font=("TkDefaultFont", 8), wraplength=590, justify="left", anchor="w",
        )
        self.tip_label.pack(fill="x", pady=(3, 0))

        # Tabela ostatnich 5 wpisów
        recent_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, padx=10, pady=8,
        )
        recent_card.pack(fill="both", expand=True)

        r_hdr = tk.Frame(recent_card, bg=BG_CARD)
        r_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(
            r_hdr,
            text=self.t("OSTATNIE 5 WPISÓW", "LAST 5 WORKOUTS"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"),
        ).pack(side="left")
        tk.Button(
            r_hdr,
            text=self.t("Otwórz pełną tabelę →", "Open full log →"),
            bg=BG_SOFT, fg="#1a4b8c", font=("TkDefaultFont", 7, "bold"),
            relief="flat", padx=6, pady=1, cursor="hand2",
            command=lambda: self.notebook.select(1),
        ).pack(side="right")

        self.recent_tree = ttk.Treeview(
            recent_card,
            columns=("date", "activity", "params", "kcal"),
            show="headings",
            style="Saks.Treeview",
            height=5,
        )
        self.recent_tree.heading("date", text=self.t("Data", "Date"))
        self.recent_tree.heading("activity", text=self.t("Aktywność", "Activity"))
        self.recent_tree.heading("params", text=self.t("Parametry", "Parameters"))
        self.recent_tree.heading("kcal", text="kcal")
        self.recent_tree.column("date", width=84, anchor="center")
        self.recent_tree.column("activity", width=185, anchor="w")
        self.recent_tree.column("params", width=215, anchor="w")
        self.recent_tree.column("kcal", width=68, anchor="e")
        self.recent_tree.tag_configure("odd", background="#faf7f0")
        self.recent_tree.tag_configure("even", background=BG_CARD)
        self.recent_tree.pack(fill="both", expand=True)

    # =========================================================================
    # ZAKŁADKA 2: DZIENNIK I TABELE
    # =========================================================================
    def _build_history_tab(self) -> None:
        filter_bar = tk.Frame(
            self.tab_history, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, padx=10, pady=8,
        )
        filter_bar.pack(fill="x", pady=(0, 8))

        tk.Label(filter_bar, text=self.t("Szukaj:", "Search:"), bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=(0, 4))
        tk.Entry(filter_bar, textvariable=self.hist_search_var, width=22, font=("TkDefaultFont", 9), relief="solid", bd=1).pack(side="left", padx=(0, 12))

        tk.Label(filter_bar, text=self.t("Kategoria:", "Category:"), bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=(0, 4))
        cat_choices = [("all", self.t("Wszystkie", "All"))] + [(c["id"], c[self.lang]) for c in CATEGORIES]
        self.hist_cat_map = {label: cid for cid, label in cat_choices}
        self.hist_cat_combo = ttk.Combobox(filter_bar, state="readonly", values=[lbl for _id, lbl in cat_choices], width=18, font=("TkDefaultFont", 8))
        cur_cat_lbl = next((lbl for cid, lbl in cat_choices if cid == self.hist_cat_var.get()), cat_choices[0][1])
        self.hist_cat_combo.set(cur_cat_lbl)
        self.hist_cat_combo.pack(side="left", padx=(0, 12))
        self.hist_cat_combo.bind("<<ComboboxSelected>>", self._on_hist_filter_changed)

        tk.Label(filter_bar, text=self.t("Zakres:", "Range:"), bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 8, "bold")).pack(side="left", padx=(0, 4))
        range_choices = [
            ("7", self.t("Ostatnie 7 dni", "Last 7 days")),
            ("30", self.t("Ostatnie 30 dni", "Last 30 days")),
            ("90", self.t("Ostatnie 90 dni", "Last 90 days")),
            ("all", self.t("Wszystko", "All time")),
        ]
        self.hist_range_map = {lbl: val for val, lbl in range_choices}
        self.hist_range_combo = ttk.Combobox(filter_bar, state="readonly", values=[lbl for _v, lbl in range_choices], width=15, font=("TkDefaultFont", 8))
        cur_r_lbl = next((lbl for v, lbl in range_choices if v == self.hist_range_var.get()), range_choices[1][1])
        self.hist_range_combo.set(cur_r_lbl)
        self.hist_range_combo.pack(side="left", padx=(0, 10))
        self.hist_range_combo.bind("<<ComboboxSelected>>", self._on_hist_filter_changed)

        tk.Button(
            filter_bar, text=self.t("Wyczyść filtry", "Clear filters"),
            bg=BG_ALT, fg=TEXT_DARK, font=("TkDefaultFont", 8), relief="flat",
            padx=8, pady=3, cursor="hand2", command=self._reset_history_filters,
        ).pack(side="left")

        tk.Button(
            filter_bar, text=self.t("Eksportuj CSV", "Export CSV"),
            bg="#e8eef7", fg="#1a4b8c", font=("TkDefaultFont", 8, "bold"), relief="flat",
            padx=10, pady=3, cursor="hand2", command=self._export_csv,
        ).pack(side="right")

        # Tabela główna (grid z dwoma paskami przewijania)
        tbl_card = tk.Frame(
            self.tab_history, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, padx=8, pady=8,
        )
        tbl_card.pack(fill="both", expand=True, pady=(0, 8))
        tbl_card.rowconfigure(0, weight=1)
        tbl_card.columnconfigure(0, weight=1)

        cols = [
            ("date", self.t("Data", "Date"), 86, "center"),
            ("category", self.t("Kategoria", "Category"), 122, "w"),
            ("activity", self.t("Aktywność", "Activity"), 175, "w"),
            ("params", self.t("Parametry", "Parameters"), 155, "w"),
            ("duration", self.t("Czas (min)", "Time (min)"), 76, "e"),
            ("dist_vol", self.t("Dystans / obj.", "Dist. / Vol."), 98, "e"),
            ("rpe", self.t("Int. / RPE", "Int. / RPE"), 88, "center"),
            ("kcal", "kcal", 68, "e"),
            ("note", self.t("Notatka", "Note"), 175, "w"),
        ]
        self.hist_tree = ttk.Treeview(
            tbl_card,
            columns=[c[0] for c in cols],
            show="headings",
            style="Saks.Treeview",
            selectmode="browse",
        )
        for col_id, col_text, col_w, col_anchor in cols:
            self.hist_tree.heading(
                col_id, text=col_text,
                command=lambda cid=col_id: self._sort_history_by(cid),
            )
            self.hist_tree.column(col_id, width=col_w, anchor=col_anchor, minwidth=54)

        self.hist_tree.tag_configure("odd", background="#faf7f0")
        self.hist_tree.tag_configure("even", background=BG_CARD)

        y_scroll = ttk.Scrollbar(tbl_card, orient="vertical", command=self.hist_tree.yview)
        x_scroll = ttk.Scrollbar(tbl_card, orient="horizontal", command=self.hist_tree.xview)
        self.hist_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.hist_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.hist_tree.bind("<Double-1>", lambda _e: self._show_workout_details())

        # Podsumowanie i przyciski akcji
        bottom_card = tk.Frame(
            self.tab_history, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, padx=10, pady=8,
        )
        bottom_card.pack(fill="x")

        self.hist_summary_lbl = tk.Label(
            bottom_card, text="", bg=BG_CARD, fg=NAVY,
            font=("Consolas", 8, "bold"), anchor="w",
        )
        self.hist_summary_lbl.pack(side="left", fill="x", expand=True)

        actions = [
            (self.t("Szczegóły", "Details"), BG_SOFT, TEXT_DARK, self._show_workout_details),
            (self.t("Edytuj w formularzu", "Edit in form"), "#fef3c7", "#92400e", self._edit_selected_workout),
            (self.t("Duplikuj", "Duplicate"), "#e8eef7", "#1a4b8c", self._duplicate_selected_workout),
            (self.t("Usuń zaznaczony", "Delete selected"), "#fef2f2", "#991b1b", self._delete_selected_workout),
        ]
        for txt, bg_c, fg_c, cmd in actions:
            tk.Button(
                bottom_card, text=txt, bg=bg_c, fg=fg_c,
                font=("TkDefaultFont", 8, "bold"), relief="flat",
                padx=9, pady=4, cursor="hand2", command=cmd,
            ).pack(side="left", padx=(6, 0))

    # =========================================================================
    # ZAKŁADKA 3: ANALIZA I WYKRESY
    # =========================================================================
    def _build_analytics_tab(self) -> None:
        kpi_wrap = tk.Frame(self.tab_analytics, bg=BG_MAIN)
        kpi_wrap.pack(fill="x", pady=(0, 8))

        self.an_kpis: dict[str, tk.Label] = {}
        defs = [
            ("kcal_today", self.t("Dziś (kcal)", "Today (kcal)"), "#1d4ed8"),
            ("kcal_7d", self.t("7 dni (kcal)", "7 days (kcal)"), NAVY),
            ("kcal_30d", self.t("30 dni (kcal)", "30 days (kcal)"), GREEN_BTN),
            ("streak", self.t("Ciąg dni", "Active Streak"), "#b45309"),
            ("time_7d", self.t("Czas 7d (min)", "7d Time (min)"), "#475569"),
            ("vol_7d", self.t("Objętość 7d (kg)", "7d Volume (kg)"), GREEN_BTN),
        ]
        for idx, (k, lbl_txt, fg_c) in enumerate(defs):
            card = tk.Frame(kpi_wrap, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=7)
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 6, 0))
            kpi_wrap.columnconfigure(idx, weight=1, uniform="an_kpi")
            tk.Label(card, text=lbl_txt, bg=BG_CARD, fg=TEXT_MUTED, font=("TkDefaultFont", 7, "bold")).pack(anchor="w")
            val_lbl = tk.Label(card, text="0", bg=BG_CARD, fg=fg_c, font=("TkDefaultFont", 13, "bold"))
            val_lbl.pack(anchor="w")
            self.an_kpis[k] = val_lbl

        charts_row = tk.Frame(self.tab_analytics, bg=BG_MAIN)
        charts_row.pack(fill="both", expand=True, pady=(0, 8))
        charts_row.columnconfigure(0, weight=3)
        charts_row.columnconfigure(1, weight=2)
        charts_row.rowconfigure(0, weight=1)

        c1_card = tk.Frame(charts_row, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        c1_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(
            c1_card,
            text=self.t("SPALONE KALORIE — OSTATNIE 14 DNI (linia = cel dzienny)", "CALORIES BURNED — LAST 14 DAYS (line = daily goal)"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.bar_canvas = tk.Canvas(c1_card, bg=BG_CARD, height=205, highlightthickness=0)
        self.bar_canvas.pack(fill="both", expand=True)
        self.bar_canvas.bind("<Configure>", lambda _e: self._draw_14d_chart())

        c2_card = tk.Frame(charts_row, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        c2_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(
            c2_card,
            text=self.t("UDZIAŁ KATEGORII (OSTATNIE 30 DNI)", "CATEGORY BREAKDOWN (LAST 30 DAYS)"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.cat_canvas = tk.Canvas(c2_card, bg=BG_CARD, height=205, highlightthickness=0)
        self.cat_canvas.pack(fill="both", expand=True)
        self.cat_canvas.bind("<Configure>", lambda _e: self._draw_category_chart())

        bottom_row = tk.Frame(self.tab_analytics, bg=BG_MAIN)
        bottom_row.pack(fill="x")
        bottom_row.columnconfigure(0, weight=3)
        bottom_row.columnconfigure(1, weight=2)

        w_card = tk.Frame(bottom_row, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        w_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(
            w_card,
            text=self.t("PODSUMOWANIE TYGODNIOWE (OSTATNIE 4 TYGODNIE)", "WEEKLY SUMMARY (LAST 4 WEEKS)"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))

        w_cols = [
            ("week", self.t("Tydzień", "Week"), 122, "center"),
            ("count", self.t("Sesje", "Sessions"), 56, "center"),
            ("time", self.t("Czas (min)", "Time (min)"), 74, "e"),
            ("dist", self.t("Dyst. (km)", "Dist. (km)"), 72, "e"),
            ("vol", self.t("Obj. (kg)", "Vol. (kg)"), 72, "e"),
            ("kcal", "kcal", 68, "e"),
            ("delta", self.t("Zmiana", "Trend"), 68, "e"),
        ]
        self.weekly_tree = ttk.Treeview(
            w_card, columns=[c[0] for c in w_cols], show="headings",
            style="Saks.Treeview", height=4,
        )
        for cid, txt, cw, anch in w_cols:
            self.weekly_tree.heading(cid, text=txt)
            self.weekly_tree.column(cid, width=cw, anchor=anch)
        self.weekly_tree.tag_configure("odd", background="#faf7f0")
        self.weekly_tree.tag_configure("even", background=BG_CARD)
        self.weekly_tree.pack(fill="x")

        pr_card = tk.Frame(bottom_row, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        pr_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(
            pr_card,
            text=self.t("REKORDY I BILANS", "PERSONAL RECORDS & INSIGHTS"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.pr_tree = ttk.Treeview(
            pr_card, columns=("metric", "value"), show="headings",
            style="Saks.Treeview", height=4,
        )
        self.pr_tree.heading("metric", text=self.t("Wskaźnik", "Metric"))
        self.pr_tree.heading("value", text=self.t("Wynik", "Value"))
        self.pr_tree.column("metric", width=185, anchor="w")
        self.pr_tree.column("value", width=160, anchor="e")
        self.pr_tree.tag_configure("odd", background="#faf7f0")
        self.pr_tree.tag_configure("even", background=BG_CARD)
        self.pr_tree.pack(fill="x")

    # =========================================================================
    # ZAKŁADKA 4: PROFIL, PORADNIK MET I DANE
    # =========================================================================
    def _build_profile_tab(self) -> None:
        left = tk.Frame(
            self.tab_profile, bg=BG_CARD, highlightbackground=BORDER,
            highlightthickness=1, width=335, padx=12, pady=10,
        )
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        tk.Label(
            left, text=self.t("Profil i cele treningowe", "Profile & Training Goals"),
            bg=BG_CARD, fg=TEXT_DARK, font=("TkDefaultFont", 10, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 8))

        p_grid = tk.Frame(left, bg=BG_SOFT, padx=10, pady=8)
        p_grid.pack(fill="x", pady=(0, 8))

        fields = [
            (self.t("Waga (kg):", "Weight (kg):"), self.prof_weight_var),
            (self.t("Wzrost (cm):", "Height (cm):"), self.prof_height_var),
            (self.t("Wiek (lata):", "Age (years):"), self.prof_age_var),
            (self.t("Cel dzienny (kcal):", "Daily goal (kcal):"), self.prof_kcal_goal_var),
            (self.t("Cel dni / tydzień:", "Goal days / week:"), self.prof_days_goal_var),
        ]
        for r_i, (lbl_txt, var) in enumerate(fields):
            tk.Label(p_grid, text=lbl_txt, bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold")).grid(row=r_i, column=0, sticky="w", pady=4)
            tk.Entry(p_grid, textvariable=var, width=12, font=("Consolas", 9), relief="solid", bd=1).grid(row=r_i, column=1, sticky="w", padx=10)

        tk.Label(p_grid, text=self.t("Płeć (wzór BMR):", "Sex (BMR formula):"), bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold")).grid(row=5, column=0, sticky="w", pady=4)
        sex_row = tk.Frame(p_grid, bg=BG_SOFT)
        sex_row.grid(row=5, column=1, sticky="w", padx=8)
        tk.Radiobutton(sex_row, text=self.t("M", "M"), value="m", variable=self.prof_sex_var, bg=BG_SOFT, font=("TkDefaultFont", 8)).pack(side="left")
        tk.Radiobutton(sex_row, text=self.t("K", "F"), value="f", variable=self.prof_sex_var, bg=BG_SOFT, font=("TkDefaultFont", 8)).pack(side="left", padx=(6, 0))

        tk.Label(p_grid, text=self.t("Aktywność bazowa:", "Baseline activity:"), bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold")).grid(row=6, column=0, columnspan=2, sticky="w", pady=(6, 2))
        act_labels = [item[2] if self.lang == "pl" else item[3] for item in ACTIVITY_FACTORS]
        self.prof_act_map = {
            (item[2] if self.lang == "pl" else item[3]): item[0]
            for item in ACTIVITY_FACTORS
        }
        self.prof_act_combo = ttk.Combobox(p_grid, state="readonly", values=act_labels, font=("TkDefaultFont", 8))
        cur_act = next(
            (item[2] if self.lang == "pl" else item[3] for item in ACTIVITY_FACTORS if item[0] == self.prof_act_var.get()),
            act_labels[2],
        )
        self.prof_act_combo.set(cur_act)
        self.prof_act_combo.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        p_grid.columnconfigure(1, weight=1)

        tk.Button(
            left, text=self.t("Zapisz profil i przelicz", "Save Profile & Recalculate"),
            bg=GREEN_BTN, fg="#ffffff", font=("TkDefaultFont", 9, "bold"),
            relief="flat", pady=6, cursor="hand2", command=self._save_profile,
        ).pack(fill="x", pady=(0, 10))

        self.bio_card = tk.Frame(left, bg="#eef6f0", highlightbackground="#b7dcc2", highlightthickness=1, padx=10, pady=8)
        self.bio_card.pack(fill="x", pady=(0, 8))
        tk.Label(
            self.bio_card,
            text=self.t("WSKAŹNIKI ORIENTACYJNE (BMI / BMR / TDEE)", "ESTIMATED METRICS (BMI / BMR / TDEE)"),
            bg="#eef6f0", fg="#166534", font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 3))
        self.bio_lbl = tk.Label(
            self.bio_card, text="", bg="#eef6f0", fg=TEXT_DARK,
            font=("Consolas", 9), justify="left", anchor="w",
        )
        self.bio_lbl.pack(fill="x")

        tk.Label(
            left,
            text=self.t(
                "Uwaga: BMI, BMR (wzór Mifflina-St Jeora) oraz MET mają charakter edukacyjny i szacunkowy — nie zastępują konsultacji lekarskiej ani trenerskiej.",
                "Note: BMI, BMR (Mifflin-St Jeor), and MET are educational estimates — they do not replace medical or coaching advice.",
            ),
            bg=BG_CARD, fg=TEXT_MUTED, font=("TkDefaultFont", 7),
            wraplength=305, justify="left", anchor="w",
        ).pack(fill="x")

        # Prawa strona: tabela referencyjna MET (wieloliniowa!) + pełny podgląd + dane JSON
        right = tk.Frame(self.tab_profile, bg=BG_MAIN)
        right.pack(side="left", fill="both", expand=True)

        ref_card = tk.Frame(right, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        ref_card.pack(fill="both", expand=True, pady=(0, 8))
        tk.Label(
            ref_card,
            text=self.t("TABELA REFERENCYJNA MET I PRZERW (20 AKTYWNOŚCI)", "MET & REST REFERENCE TABLE (20 ACTIVITIES)"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))

        ref_wrap = tk.Frame(ref_card, bg=BG_CARD)
        ref_wrap.pack(fill="both", expand=True)
        ref_wrap.rowconfigure(0, weight=1)
        ref_wrap.columnconfigure(0, weight=1)

        ref_cols = [
            ("name", self.t("Aktywność", "Activity"), 185, 145, "w", False),
            ("cat", self.t("Kategoria", "Category"), 105, 92, "w", False),
            ("met", "MET (L/U/W)", 82, 74, "center", False),
            ("rest", self.t("Zalecana przerwa", "Recommended Break"), 310, 240, "w", True),
        ]
        self.ref_tree = ttk.Treeview(
            ref_wrap,
            columns=[c[0] for c in ref_cols],
            show="headings",
            style="SaksRef.Treeview",
            selectmode="browse",
        )
        for cid, txt, cw, mw, anch, do_stretch in ref_cols:
            self.ref_tree.heading(cid, text=txt)
            self.ref_tree.column(cid, width=cw, minwidth=mw, anchor=anch, stretch=do_stretch)
        self.ref_tree.tag_configure("odd", background="#faf7f0")
        self.ref_tree.tag_configure("even", background=BG_CARD)

        for idx, ex in enumerate(EXERCISES):
            m = ex["met"]
            break_txt = ex["break_pl" if self.lang == "pl" else "break_en"]
            self.ref_tree.insert(
                "", tk.END, iid=ex["id"],
                tags=("odd" if idx % 2 else "even",),
                values=(
                    _wrap_cell(ex[self.lang], 26),
                    CATEGORY_MAP[ex["category"]][self.lang],
                    f"{m[0]:.1f} / {m[1]:.1f} / {m[2]:.1f}",
                    _wrap_cell(break_txt, 40),
                ),
            )

        ref_y = ttk.Scrollbar(ref_wrap, orient="vertical", command=self.ref_tree.yview)
        ref_x = ttk.Scrollbar(ref_wrap, orient="horizontal", command=self.ref_tree.xview)
        self.ref_tree.configure(yscrollcommand=ref_y.set, xscrollcommand=ref_x.set)
        self.ref_tree.grid(row=0, column=0, sticky="nsew")
        ref_y.grid(row=0, column=1, sticky="ns")
        ref_x.grid(row=1, column=0, sticky="ew")
        self.ref_tree.bind("<<TreeviewSelect>>", self._on_ref_row_select)

        # Podgląd pełnej porady dla wybranego wiersza tabeli
        ref_detail_box = tk.Frame(
            ref_card, bg=BG_SOFT, highlightbackground=BORDER,
            highlightthickness=1, padx=9, pady=6,
        )
        ref_detail_box.pack(fill="x", pady=(6, 0))
        self.ref_detail_lbl = tk.Label(
            ref_detail_box, text="", bg=BG_SOFT, fg=TEXT_DARK,
            font=("TkDefaultFont", 8), wraplength=690, justify="left", anchor="w",
        )
        self.ref_detail_lbl.pack(fill="x")

        if EXERCISES:
            self.ref_tree.selection_set(EXERCISES[0]["id"])
            self._on_ref_row_select()

        # Zarządzanie danymi
        data_card = tk.Frame(right, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        data_card.pack(fill="x")
        tk.Label(
            data_card,
            text=self.t("DANE LOKALNE I EKSPORT (data/activity_log.json)", "LOCAL DATA & EXPORT (data/activity_log.json)"),
            bg=BG_CARD, fg=NAVY, font=("Consolas", 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 3))

        self.data_info_lbl = tk.Label(
            data_card, text="", bg=BG_CARD, fg=TEXT_MUTED,
            font=("Consolas", 8), anchor="w", justify="left", wraplength=700,
        )
        self.data_info_lbl.pack(fill="x", pady=(0, 6))

        btn_strip = tk.Frame(data_card, bg=BG_CARD)
        btn_strip.pack(fill="x")
        d_btns = [
            (self.t("Eksportuj CSV", "Export CSV"), "#e8eef7", "#1a4b8c", self._export_csv),
            (self.t("Raport Markdown", "Markdown Report"), "#eef6f0", "#166534", self._export_markdown),
            (self.t("Kopia JSON", "Backup JSON"), BG_ALT, TEXT_DARK, self._export_json_backup),
            (self.t("Otwórz folder data/", "Open data/ Folder"), BG_ALT, TEXT_DARK, self._open_data_folder),
            (self.t("Wczytaj ponownie", "Reload File"), BG_SOFT, TEXT_DARK, self._reload_from_disk),
        ]
        for txt, bg_c, fg_c, cmd in d_btns:
            tk.Button(
                btn_strip, text=txt, bg=bg_c, fg=fg_c,
                font=("TkDefaultFont", 8, "bold"), relief="flat",
                padx=8, pady=5, cursor="hand2", command=cmd,
            ).pack(side="left", padx=(0, 6))

    def _on_ref_row_select(self, _event: tk.Event | None = None) -> None:
        if not hasattr(self, "ref_tree") or not hasattr(self, "ref_detail_lbl"):
            return
        sel = self.ref_tree.selection()
        if not sel:
            return
        ex = EXERCISE_MAP.get(sel[0])
        if not ex:
            return
        break_txt = ex["break_pl" if self.lang == "pl" else "break_en"]
        tip_txt = ex["tip_pl" if self.lang == "pl" else "tip_en"]
        self.ref_detail_lbl.configure(
            text=self.t(
                f"{ex['pl']} — Zalecana przerwa: {break_txt}\nPorada: {tip_txt}",
                f"{ex['en']} — Recommended break: {break_txt}\nTip: {tip_txt}",
            )
        )

    # =========================================================================
    # LOGIKA FORMULARZA I PODGLĄDU NA ŻYWO
    # =========================================================================
    def _select_category(self, cat_id: str) -> None:
        self.selected_cat = cat_id
        ex_list = [e for e in EXERCISES if e["category"] == cat_id]
        if ex_list:
            self.selected_ex_id = ex_list[0]["id"]
            self.selected_mode = ex_list[0]["default_mode"]
        self._refresh_category_controls()
        self._rebuild_dynamic_fields()
        self._update_live_preview()

    def _refresh_category_controls(self) -> None:
        for cat in CATEGORIES:
            cid = cat["id"]
            btn = self.cat_buttons[cid]
            active = cid == self.selected_cat
            btn.configure(
                bg=cat["color"] if active else BG_ALT,
                fg="#ffffff" if active else TEXT_DARK,
            )

        ex_list = [e for e in EXERCISES if e["category"] == self.selected_cat]
        self.ex_combo.configure(values=[e[self.lang] for e in ex_list])
        cur_idx = next((i for i, e in enumerate(ex_list) if e["id"] == self.selected_ex_id), 0)
        if ex_list:
            self.ex_combo.current(cur_idx)
            self.selected_ex_id = ex_list[cur_idx]["id"]

        cur_int = self.intensity_var.get()
        int_colors = {"light": "#0284c7", "moderate": GREEN_BTN, "high": "#b91c1c"}
        for key, btn in self.int_buttons.items():
            active = key == cur_int
            btn.configure(
                bg=int_colors[key] if active else BG_ALT,
                fg="#ffffff" if active else TEXT_DARK,
            )

    def _on_exercise_selected(self, _event: tk.Event) -> None:
        ex_list = [e for e in EXERCISES if e["category"] == self.selected_cat]
        idx = self.ex_combo.current()
        if 0 <= idx < len(ex_list):
            self.selected_ex_id = ex_list[idx]["id"]
            self.selected_mode = ex_list[idx]["default_mode"]
            self._rebuild_dynamic_fields()
            self._update_live_preview()

    def _set_mode(self, mode: str) -> None:
        self.selected_mode = mode
        self._rebuild_dynamic_fields()
        self._update_live_preview()

    def _set_intensity(self, intensity: str) -> None:
        self.intensity_var.set(intensity)
        self._refresh_category_controls()
        self._update_live_preview()

    def _rebuild_dynamic_fields(self) -> None:
        for w in self.mode_bar.winfo_children():
            w.destroy()
        for w in self.fields_frame.winfo_children():
            w.destroy()

        ex = EXERCISE_MAP.get(self.selected_ex_id, EXERCISES[0])
        modes = ex.get("modes", ["session"])
        if self.selected_mode not in modes:
            self.selected_mode = modes[0]

        mode_names = {
            "cardio": self.t("Czas i dystans", "Time & Distance"),
            "session": self.t("Sesja (czas)", "Session (time)"),
            "sets": self.t("Serie × powt.", "Sets × Reps"),
            "timed_sets": self.t("Serie × sekundy", "Sets × Seconds"),
        }
        if len(modes) > 1:
            tk.Label(
                self.mode_bar, text=self.t("Tryb:", "Mode:"),
                bg=BG_CARD, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold"),
            ).pack(side="left", padx=(0, 6))
            for m in modes:
                active = m == self.selected_mode
                tk.Button(
                    self.mode_bar, text=mode_names[m],
                    bg=NAVY if active else BG_ALT,
                    fg="#ffffff" if active else TEXT_DARK,
                    font=("TkDefaultFont", 8, "bold" if active else "normal"),
                    relief="flat", padx=8, pady=2, cursor="hand2",
                    command=lambda md=m: self._set_mode(md),
                ).pack(side="left", padx=(0, 4))

        tip_key = "tip_pl" if self.lang == "pl" else "tip_en"
        self.tip_label.configure(text=ex[tip_key])

        if self.selected_mode in ("cardio", "session"):
            tk.Label(
                self.fields_frame, text=self.t("Czas trwania (min):", "Duration (min):"),
                bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold"),
            ).grid(row=0, column=0, sticky="w", pady=4)
            tk.Entry(
                self.fields_frame, textvariable=self.duration_var, width=12,
                font=("Consolas", 9), relief="solid", bd=1,
            ).grid(row=0, column=1, sticky="w", padx=10)

            if ex.get("supports_distance"):
                tk.Label(
                    self.fields_frame, text=self.t("Dystans (km, opcj.):", "Distance (km, opt.):"),
                    bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold"),
                ).grid(row=1, column=0, sticky="w", pady=4)
                tk.Entry(
                    self.fields_frame, textvariable=self.distance_var, width=12,
                    font=("Consolas", 9), relief="solid", bd=1,
                ).grid(row=1, column=1, sticky="w", padx=10)
        else:
            tk.Label(
                self.fields_frame, text=self.t("Liczba serii:", "Sets:"),
                bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold"),
            ).grid(row=0, column=0, sticky="w", pady=3)
            tk.Entry(
                self.fields_frame, textvariable=self.sets_var, width=12,
                font=("Consolas", 9), relief="solid", bd=1,
            ).grid(row=0, column=1, sticky="w", padx=10)

            rep_lbl = (
                self.t("Czas serii (sekundy):", "Hold per set (sec):")
                if ex.get("is_timed")
                else self.t("Powtórzenia w serii:", "Reps per set:")
            )
            tk.Label(
                self.fields_frame, text=rep_lbl,
                bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold"),
            ).grid(row=1, column=0, sticky="w", pady=3)
            tk.Entry(
                self.fields_frame, textvariable=self.reps_var, width=12,
                font=("Consolas", 9), relief="solid", bd=1,
            ).grid(row=1, column=1, sticky="w", padx=10)

            if ex.get("uses_weight"):
                tk.Label(
                    self.fields_frame, text=self.t("Obciążenie (kg, 0=ciało):", "Load (kg, 0=bodywt):"),
                    bg=BG_SOFT, fg=TEXT_MUTED, font=("TkDefaultFont", 8, "bold"),
                ).grid(row=2, column=0, sticky="w", pady=3)
                tk.Entry(
                    self.fields_frame, textvariable=self.load_kg_var, width=12,
                    font=("Consolas", 9), relief="solid", bd=1,
                ).grid(row=2, column=1, sticky="w", padx=10)

    def _parse_float(self, val: str, default: float | None = None) -> float | None:
        raw = val.strip().replace(",", ".")
        if not raw:
            return default
        try:
            num = float(raw)
            return num if num >= 0 else None
        except ValueError:
            return None

    def _current_form_metrics(self) -> tuple[dict, float] | tuple[None, float]:
        weight = self._parse_float(self.weight_var.get())
        if weight is None or weight < 20 or weight > 300:
            return None, 0.0
        ex = EXERCISE_MAP.get(self.selected_ex_id, EXERCISES[0])
        dur = self._parse_float(self.duration_var.get(), 0.0) or 0.0
        dist = self._parse_float(self.distance_var.get(), 0.0) or 0.0
        sets_f = self._parse_float(self.sets_var.get(), 0.0) or 0.0
        reps_f = self._parse_float(self.reps_var.get(), 0.0) or 0.0
        load_f = self._parse_float(self.load_kg_var.get(), 0.0) or 0.0

        metrics = _compute_metrics(
            ex=ex,
            mode=self.selected_mode,
            user_weight_kg=weight,
            intensity=self.intensity_var.get(),
            duration_min=dur,
            distance_km=dist,
            sets=int(round(sets_f)),
            reps=int(round(reps_f)),
            load_kg=load_f,
        )
        return metrics, weight

    def _update_live_preview(self) -> None:
        if not self.preview_ready:
            return
        try:
            rpe_val = self.rpe_var.get()
            self.rpe_badge.configure(text=f"{rpe_val}/10")

            metrics, _weight = self._current_form_metrics()
            ex = EXERCISE_MAP.get(self.selected_ex_id, EXERCISES[0])
            self.preview_sub_lbl.configure(text=ex[self.lang])

            if metrics is None:
                for v_lbl, _u_lbl, _t_lbl in self.prev_kpis.values():
                    v_lbl.configure(text="—")
                self.preview_warn_lbl.pack_forget()
                return

            # 1. Szac. kalorie (z prefiksem ~ i jednostką kcal)
            kcal_lbl, kcal_unit, _ = self.prev_kpis["kcal"]
            kcal_val = metrics["kcal"]
            kcal_lbl.configure(text=f"~{self._fmt_num(kcal_val)}" if kcal_val > 0 else "0")
            kcal_unit.configure(text="kcal")

            # 2. MET
            met_lbl, met_unit, _ = self.prev_kpis["met"]
            met_lbl.configure(text=self._fmt_num(metrics["met"], 1))
            met_unit.configure(text="MET")

            # 3. Czas
            time_lbl, time_unit, _ = self.prev_kpis["time"]
            time_lbl.configure(text=self._fmt_num(metrics["duration_min"]))
            time_unit.configure(text="min")

            # 4. Dynamiczny 4. kafelek (koniec z "Prędkość / objętość: Umiarkowana")
            ext_lbl, ext_unit, ext_title = self.prev_kpis["extra"]
            if self.selected_mode in ("cardio", "session"):
                if metrics["avg_speed_kmh"] > 0:
                    ext_title.configure(text=self.t("Śr. prędkość", "Avg Speed"))
                    ext_lbl.configure(text=self._fmt_num(metrics["avg_speed_kmh"], 1))
                    ext_unit.configure(text="km/h")
                else:
                    ext_title.configure(text=self.t("Tempo spalania", "Burn Rate"))
                    ext_lbl.configure(text=self._fmt_num(metrics["kcal_per_h"]))
                    ext_unit.configure(text="kcal/h")
            else:
                if metrics["volume_kg"] > 0:
                    ext_title.configure(text=self.t("Objętość", "Volume"))
                    ext_lbl.configure(text=self._fmt_num(metrics["volume_kg"]))
                    ext_unit.configure(text="kg")
                elif ex.get("is_timed"):
                    ext_title.configure(text=self.t("Łączny czas", "Total Hold"))
                    ext_lbl.configure(text=self._fmt_num(metrics["sets"] * metrics["reps"]))
                    ext_unit.configure(text="s")
                else:
                    ext_title.configure(text=self.t("Łącznie", "Total"))
                    ext_lbl.configure(text=self._fmt_num(metrics["sets"] * metrics["reps"]))
                    ext_unit.configure(text=self.t("powt.", "reps"))

            # Ostrzeżenie dla nietypowych wpisów
            sanity_msg = ""
            if ex["id"] == "walking" and metrics["avg_speed_kmh"] >= 7.5:
                sanity_msg = self.t(
                    f"Uwaga: {self._fmt_num(metrics['avg_speed_kmh'], 1)} km/h to tempo biegu, nie spaceru — sprawdź czas/dystans lub wybierz „Bieganie / trucht”.",
                    f"Heads up: {self._fmt_num(metrics['avg_speed_kmh'], 1)} km/h is a running pace, not walking — check values or switch to 'Running / Jogging'.",
                )
            elif ex["id"] == "cycling" and metrics["avg_speed_kmh"] >= 45.0:
                sanity_msg = self.t(
                    f"Uwaga: {self._fmt_num(metrics['avg_speed_kmh'], 1)} km/h to bardzo wysoka średnia prędkość — upewnij się, że czas i dystans są poprawne.",
                    f"Heads up: {self._fmt_num(metrics['avg_speed_kmh'], 1)} km/h is very high average speed — double-check duration and distance.",
                )
            elif ex["category"] == "strength" and self.selected_mode == "session" and metrics["duration_min"] > 120:
                sanity_msg = self.t(
                    f"Uwaga: ustawiono aż {self._fmt_num(metrics['duration_min'])} min treningu siłowego (wartość pozostała z poprzedniej aktywności?).",
                    f"Note: {self._fmt_num(metrics['duration_min'])} min is very long for strength training (left over from a previous activity?).",
                )

            if sanity_msg:
                self.preview_warn_lbl.configure(text=sanity_msg)
                self.preview_warn_lbl.pack(fill="x", pady=(2, 2), before=self.goal_lbl)
            else:
                self.preview_warn_lbl.pack_forget()

            # Pasek postępu dziennego celu
            goal = max(100, int(self.data["user_profile"].get("daily_kcal_goal", 450)))
            target_date = self.date_var.get().strip()
            existing_kcal = sum(
                float(w.get("kcal", 0.0))
                for w in self.data["workouts"]
                if w.get("date") == target_date and w.get("id") != self.editing_id
            )
            projected = existing_kcal + kcal_val
            pct = (projected / goal) * 100.0
            self.goal_lbl.configure(
                text=self.t(
                    f"Bilans ({target_date}): {self._fmt_num(projected)} / {self._fmt_num(goal)} kcal celu ({pct:.0f}%)  •  już zapisane: {self._fmt_num(existing_kcal)} kcal",
                    f"Daily total ({target_date}): {self._fmt_num(projected)} / {self._fmt_num(goal)} kcal goal ({pct:.0f}%)  •  saved: {self._fmt_num(existing_kcal)} kcal",
                )
            )
            self._last_goal_val = projected
            self._last_goal_target = float(goal)
            self._draw_goal_bar(projected, float(goal))
            self._update_recovery_banner(projected_extra=metrics, target_date=target_date, rpe=rpe_val)
        except tk.TclError:
            pass

    def _draw_goal_bar(self, value: float, goal: float) -> None:
        c = self.goal_bar_canvas
        c.delete("all")
        w = max(200, c.winfo_width())
        h = 16
        c.create_rectangle(0, 2, w - 1, h - 2, fill=BG_ALT, outline=BORDER)
        if value <= 0 or goal <= 0:
            return

        if value <= goal:
            ratio = value / goal
            c.create_rectangle(1, 3, max(2, int((w - 2) * ratio)), h - 3, fill="#2563eb", outline="")
        else:
            # Gdy przekroczono cel: zielony do 100% + pomarańcz/czerwień na nadwyżkę
            goal_x = max(24, int((w - 2) * (goal / value)))
            c.create_rectangle(1, 3, goal_x, h - 3, fill="#16a34a", outline="")
            excess_col = "#ef4444" if value > goal * 2.0 else "#f59e0b"
            c.create_rectangle(goal_x, 3, w - 2, h - 3, fill=excess_col, outline="")
            c.create_line(goal_x, 1, goal_x, h - 1, fill=NAVY, width=1.6)
            lbl_txt = "100%"
            c.create_text(
                min(w - 22, max(22, goal_x)), h / 2,
                text=lbl_txt, fill="#ffffff", font=("Consolas", 6, "bold"),
            )

    def _update_recovery_banner(
        self,
        projected_extra: dict | None = None,
        target_date: str | None = None,
        rpe: int | None = None,
    ) -> None:
        today_dt = datetime.now().date()
        today_str = today_dt.strftime("%Y-%m-%d")
        goal = max(100, int(self.data["user_profile"].get("daily_kcal_goal", 450)))

        day_kcal = 0.0
        day_min = 0.0
        day_sets = 0
        rpes_today: list[int] = []
        dates_set: set[str] = set()
        curr_7d = 0.0
        prev_7d = 0.0

        for w in self.data["workouts"]:
            d_str = w.get("date", "")
            if w.get("id") == self.editing_id:
                continue
            dates_set.add(d_str)
            kc = float(w.get("kcal", 0.0))
            if d_str == today_str:
                day_kcal += kc
                day_min += float(w.get("duration_min", 0.0))
                day_sets += int(w.get("sets", 0))
                rpes_today.append(int(w.get("rpe", 5)))
            dt = _parse_date(d_str)
            if dt is not None:
                diff = (today_dt - dt).days
                if 0 <= diff <= 6:
                    curr_7d += kc
                elif 7 <= diff <= 13:
                    prev_7d += kc

        if projected_extra and target_date == today_str and float(projected_extra.get("kcal", 0)) > 0:
            day_kcal += float(projected_extra["kcal"])
            day_min += float(projected_extra["duration_min"])
            day_sets += int(projected_extra["sets"])
            if rpe is not None:
                rpes_today.append(rpe)
            dates_set.add(today_str)

        streak = self._calc_streak(dates_set, today_dt)
        avg_rpe = (sum(rpes_today) / len(rpes_today)) if rpes_today else 0.0
        ex = EXERCISE_MAP.get(self.selected_ex_id, EXERCISES[0])
        break_tip = ex["break_pl" if self.lang == "pl" else "break_en"]

        level = "ok"
        if day_min >= 150 or day_kcal >= max(950, goal * 2.1) or day_sets >= 16 or avg_rpe >= 8.5:
            level = "high"
            title = self.t("WYSOKIE OBCIĄŻENIE — ZALECANA PRZERWA!", "HIGH LOAD — TAKE A RECOVERY BREAK!")
            msg = self.t(
                f"Łącznie dziś: {self._fmt_num(day_kcal)} kcal, {self._fmt_num(day_min)} min (śr. RPE {avg_rpe:.1f}). Zrób przerwę, uzupełnij płyny i elektrolity oraz zaplanuj lżejszy dzień lub odpoczynek jutro. ({break_tip})",
                f"Today total: {self._fmt_num(day_kcal)} kcal, {self._fmt_num(day_min)} min (avg RPE {avg_rpe:.1f}). Rest well, hydrate with electrolytes, and take a lighter/rest day tomorrow. ({break_tip})",
            )
        elif streak >= 4 or (prev_7d >= 600 and curr_7d > prev_7d * 1.3):
            level = "warn"
            title = self.t("UWAGA NA PRZETRENOWANIE — ZAPLANUJ ODPOCZYNEK", "OVERTRAINING WATCH — PLAN RECOVERY")
            if streak >= 4:
                msg = self.t(
                    f"Seria bez przerwy: {streak} dni z rzędu. Wprowadź przynajmniej 1 dzień wolny lub lekką mobilność, aby ścięgna i stawy mogły się zregenerować. ({break_tip})",
                    f"Current streak: {streak} consecutive days. Schedule at least 1 rest or mobility day so tendons and joints can adapt. ({break_tip})",
                )
            else:
                spike_pct = ((curr_7d - prev_7d) / prev_7d) * 100.0
                msg = self.t(
                    f"Obciążenie w ostatnich 7 dniach wzrosło o +{spike_pct:.0f}% względem poprzedniego tygodnia. Warto zrobić spokojniejszy dzień. ({break_tip})",
                    f"Last 7-day load jumped +{spike_pct:.0f}% vs the prior week. Consider taking an easier recovery day. ({break_tip})",
                )
        else:
            title = self.t("STATUS REGENERACJI: W NORMIE", "RECOVERY STATUS: BALANCED")
            msg = self.t(
                f"Obciążenie jest bezpieczne (seria: {streak} dni). Dla wybranej aktywności: {break_tip}",
                f"Training load looks balanced (streak: {streak} days). For this activity: {break_tip}",
            )

        palette = {
            "ok": ("#eef6f0", "#b7dcc2", "#166534"),
            "warn": ("#fefce8", "#fde047", "#854d0e"),
            "high": ("#fef2f2", "#fecaca", "#991b1b"),
        }
        bg_c, border_c, fg_c = palette[level]
        self.alert_box.configure(bg=bg_c, highlightbackground=border_c)
        self.alert_title.configure(text=title, bg=bg_c, fg=fg_c)
        self.alert_msg.configure(text=msg, bg=bg_c)

    def _calc_streak(self, dates_set: set[str], today_dt: date) -> int:
        streak = 0
        for offset in range(60):
            d_str = (today_dt - timedelta(days=offset)).strftime("%Y-%m-%d")
            if d_str in dates_set:
                streak += 1
            elif offset == 0:
                continue
            else:
                break
        return streak

    def _save_workout(self) -> None:
        metrics, weight = self._current_form_metrics()
        if metrics is None:
            messagebox.showwarning(
                "SAKS Beta",
                self.t("Podaj prawidłową wagę (20–300 kg).", "Enter a valid weight (20–300 kg)."),
            )
            return

        date_str = self.date_var.get().strip()
        if _parse_date(date_str) is None:
            messagebox.showwarning(
                "SAKS Beta",
                self.t("Podaj datę w formacie RRRR-MM-DD.", "Enter the date in YYYY-MM-DD format."),
            )
            return

        if self.selected_mode in ("cardio", "session"):
            if metrics["duration_min"] <= 0:
                messagebox.showwarning(
                    "SAKS Beta",
                    self.t("Podaj czas trwania większy od 0 min.", "Enter a duration greater than 0 min."),
                )
                return
        else:
            if metrics["sets"] < 1 or metrics["reps"] < 1:
                messagebox.showwarning(
                    "SAKS Beta",
                    self.t("Podaj liczbę serii i powtórzeń/sekund (≥ 1).", "Enter valid sets and reps/seconds (≥ 1)."),
                )
                return

        ex = EXERCISE_MAP[self.selected_ex_id]
        record = {
            "id": self.editing_id if self.editing_id else uuid.uuid4().hex[:10],
            "date": date_str,
            "time": self.time_var.get().strip() or datetime.now().strftime("%H:%M"),
            "category": ex["category"],
            "exercise_id": ex["id"],
            "kind": "cardio" if ex["category"] == "cardio" else "strength",
            "mode": self.selected_mode,
            "duration_min": metrics["duration_min"],
            "distance_km": metrics["distance_km"],
            "avg_speed_kmh": metrics["avg_speed_kmh"],
            "sets": metrics["sets"],
            "reps": metrics["reps"],
            "weight_kg": metrics["weight_kg"],
            "volume_kg": metrics["volume_kg"],
            "intensity": self.intensity_var.get(),
            "rpe": int(self.rpe_var.get()),
            "met": metrics["met"],
            "kcal": metrics["kcal"],
            "note": self.note_var.get().strip(),
        }

        if self.editing_id:
            for i, item in enumerate(self.data["workouts"]):
                if item.get("id") == self.editing_id:
                    self.data["workouts"][i] = record
                    break
            action_msg = self.t(
                f"Zaktualizowano trening ({record['kcal']:.0f} kcal).",
                f"Updated workout ({record['kcal']:.0f} kcal).",
            )
            self.editing_id = None
            self.form_title_lbl.configure(text=self.t("Wprowadź dane treningu", "Log Workout Details"))
            self.edit_badge.pack_forget()
            self.btn_save.configure(text=self.t("+ Zapisz trening", "+ Save Workout"), bg=GREEN_BTN)
            self.btn_reset_form.configure(text=self.t("Reset", "Reset"))
        else:
            self.data["workouts"].insert(0, record)
            action_msg = self.t(
                f"Zapisano trening ({record['kcal']:.0f} kcal) w data/activity_log.json",
                f"Saved workout ({record['kcal']:.0f} kcal) to data/activity_log.json",
            )

        self.data["workouts"].sort(key=lambda item: (item.get("date", ""), item.get("time", "")), reverse=True)
        self.data["user_profile"]["weight_kg"] = round(weight, 1)
        self.prof_weight_var.set(str(round(weight, 1)))

        if _save_data(self.data):
            self.status_var.set(action_msg)
        else:
            self.status_var.set(
                self.t("Błąd zapisu pliku data/activity_log.json.", "Failed to write data/activity_log.json.")
            )

        self._refresh_all()

    def _cancel_or_reset_form(self) -> None:
        self.editing_id = None
        self.form_title_lbl.configure(text=self.t("Wprowadź dane treningu", "Log Workout Details"))
        self.edit_badge.pack_forget()
        self.btn_save.configure(text=self.t("+ Zapisz trening", "+ Save Workout"), bg=GREEN_BTN)
        self.btn_reset_form.configure(text=self.t("Reset", "Reset"))
        self.date_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.time_var.set(datetime.now().strftime("%H:%M"))
        self.duration_var.set("60")
        self.distance_var.set("10")
        self.note_var.set("")
        self.intensity_var.set("moderate")
        self.rpe_var.set(5)
        self._refresh_category_controls()
        self._update_live_preview()

    # =========================================================================
    # DZIENNIK, FILTRY, SORTOWANIE, AKCJE
    # =========================================================================
    def _format_params(self, w: dict) -> str:
        mode = w.get("mode", "session")
        ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
        if mode in ("cardio", "session"):
            dur = float(w.get("duration_min", 0.0))
            dist = float(w.get("distance_km", 0.0))
            spd = float(w.get("avg_speed_kmh", 0.0))
            if dist > 0:
                return f"{dur:.0f} min • {dist:.1f} km ({spd:.1f} km/h)"
            return f"{dur:.0f} min"
        s_cnt = int(w.get("sets", 0))
        r_cnt = int(w.get("reps", 0))
        wt = float(w.get("weight_kg", 0.0))
        unit = " s" if (ex and ex.get("is_timed")) else ""
        if wt > 0:
            return f"{s_cnt}×{r_cnt}{unit} @ {wt:g} kg"
        return f"{s_cnt}×{r_cnt}{unit}"

    def _on_hist_filter_changed(self, _event: tk.Event) -> None:
        cat_lbl = self.hist_cat_combo.get()
        if cat_lbl in self.hist_cat_map:
            self.hist_cat_var.set(self.hist_cat_map[cat_lbl])
        rng_lbl = self.hist_range_combo.get()
        if rng_lbl in self.hist_range_map:
            self.hist_range_var.set(self.hist_range_map[rng_lbl])
        self._refresh_history_tab()

    def _reset_history_filters(self) -> None:
        self.hist_search_var.set("")
        self.hist_cat_var.set("all")
        self.hist_range_var.set("all")
        self.hist_cat_combo.current(0)
        self.hist_range_combo.current(3)
        self._refresh_history_tab()

    def _sort_history_by(self, col_id: str) -> None:
        if self.hist_sort_col == col_id:
            self.hist_sort_desc = not self.hist_sort_desc
        else:
            self.hist_sort_col = col_id
            self.hist_sort_desc = col_id in ("date", "duration", "kcal", "rpe", "dist_vol")
        self._refresh_history_tab()

    def _refresh_history_tab(self) -> None:
        if not hasattr(self, "hist_tree"):
            return
        for row_id in self.hist_tree.get_children():
            self.hist_tree.delete(row_id)

        query = _normalize(self.hist_search_var.get())
        cat_f = self.hist_cat_var.get()
        rng_f = self.hist_range_var.get()
        today_dt = datetime.now().date()
        cutoff = None
        if rng_f != "all":
            try:
                cutoff = today_dt - timedelta(days=int(rng_f) - 1)
            except ValueError:
                cutoff = None

        rows: list[dict] = []
        for w in self.data["workouts"]:
            if cat_f != "all" and w.get("category") != cat_f:
                continue
            if cutoff is not None:
                dt = _parse_date(w.get("date", ""))
                if dt is None or dt < cutoff:
                    continue
            ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
            ex_name = ex[self.lang] if ex else w.get("exercise_id", "")
            if query:
                hay = _normalize(f"{ex_name} {w.get('note', '')} {w.get('date', '')}")
                if query not in hay:
                    continue
            rows.append(w)

        def sort_key(item: dict):
            col = self.hist_sort_col
            if col == "date":
                return (item.get("date", ""), item.get("time", ""))
            if col == "category":
                return CATEGORY_MAP.get(item.get("category", ""), {}).get(self.lang, "")
            if col == "activity":
                ex_o = EXERCISE_MAP.get(item.get("exercise_id", ""))
                return ex_o[self.lang] if ex_o else ""
            if col == "duration":
                return float(item.get("duration_min", 0.0))
            if col == "dist_vol":
                return max(float(item.get("distance_km", 0.0)), float(item.get("volume_kg", 0.0)))
            if col == "rpe":
                return int(item.get("rpe", 5))
            if col == "kcal":
                return float(item.get("kcal", 0.0))
            if col == "note":
                return item.get("note", "").lower()
            return item.get("date", "")

        rows.sort(key=sort_key, reverse=self.hist_sort_desc)
        self.filtered_history = rows

        tot_kcal = 0.0
        tot_min = 0.0
        tot_dist = 0.0
        tot_vol = 0.0
        rpes: list[int] = []

        for idx, w in enumerate(rows):
            ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
            ex_name = ex[self.lang] if ex else w.get("exercise_id", "")
            cat_name = CATEGORY_MAP.get(w.get("category", "other"), CATEGORY_MAP["other"])[self.lang]
            dist = float(w.get("distance_km", 0.0))
            vol = float(w.get("volume_kg", 0.0))
            dv_str = f"{dist:.1f} km" if dist > 0 else (f"{vol:.0f} kg" if vol > 0 else "—")
            int_short = INTENSITIES.get(w.get("intensity", "moderate"), INTENSITIES["moderate"])[self.lang][:3]
            rpe_str = f"{int_short}. / {w.get('rpe', 5)}"
            kcal = float(w.get("kcal", 0.0))
            dur = float(w.get("duration_min", 0.0))

            self.hist_tree.insert(
                "", tk.END, iid=w["id"],
                tags=("odd" if idx % 2 else "even",),
                values=(
                    w.get("date", ""),
                    cat_name,
                    ex_name,
                    self._format_params(w),
                    f"{dur:.0f}",
                    dv_str,
                    rpe_str,
                    f"{kcal:.0f}",
                    w.get("note", ""),
                ),
            )
            tot_kcal += kcal
            tot_min += dur
            tot_dist += dist
            tot_vol += vol
            rpes.append(int(w.get("rpe", 5)))

        avg_rpe = (sum(rpes) / len(rpes)) if rpes else 0.0
        self.hist_summary_lbl.configure(
            text=self.t(
                f"Wpisów: {len(rows)}  |  Czas: {self._fmt_num(tot_min)} min  |  Dyst.: {tot_dist:.1f} km  |  Obj.: {self._fmt_num(tot_vol)} kg  |  kcal: {self._fmt_num(tot_kcal)}  |  Śr. RPE: {avg_rpe:.1f}",
                f"Entries: {len(rows)}  |  Time: {self._fmt_num(tot_min)} min  |  Dist.: {tot_dist:.1f} km  |  Vol.: {self._fmt_num(tot_vol)} kg  |  kcal: {self._fmt_num(tot_kcal)}  |  Avg RPE: {avg_rpe:.1f}",
            )
        )

    def _find_selected_history_workout(self) -> dict | None:
        sel = self.hist_tree.selection()
        if not sel:
            return None
        wid = sel[0]
        return next((w for w in self.data["workouts"] if w.get("id") == wid), None)

    def _show_workout_details(self) -> None:
        w = self._find_selected_history_workout()
        if not w:
            return
        ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
        ex_name = ex[self.lang] if ex else w.get("exercise_id", "")
        cat_name = CATEGORY_MAP.get(w.get("category", "other"), CATEGORY_MAP["other"])[self.lang]
        int_label = INTENSITIES.get(w.get("intensity", "moderate"), INTENSITIES["moderate"])[self.lang]
        lines = [
            f"{self.t('Data', 'Date')}: {w.get('date')} {w.get('time', '')}",
            f"{self.t('Kategoria', 'Category')}: {cat_name}",
            f"{self.t('Aktywność', 'Activity')}: {ex_name}",
            f"{self.t('Parametry', 'Parameters')}: {self._format_params(w)}",
            f"{self.t('Czas', 'Duration')}: {w.get('duration_min', 0):.1f} min",
            f"{self.t('Współczynnik MET', 'MET Factor')}: {w.get('met', 0):.2f}",
            f"{self.t('Intensywność / RPE', 'Intensity / RPE')}: {int_label} ({w.get('rpe', 5)}/10)",
            f"{self.t('Kalorie (szac.)', 'Calories (est.)')}: {w.get('kcal', 0):.1f} kcal",
        ]
        if float(w.get("volume_kg", 0)) > 0:
            lines.append(f"{self.t('Objętość treningowa', 'Training Volume')}: {w.get('volume_kg', 0):.1f} kg")
        if w.get("note"):
            lines.append(f"{self.t('Notatka', 'Note')}: {w.get('note')}")
        messagebox.showinfo(self.t("Szczegóły treningu", "Workout Details"), "\n".join(lines))

    def _edit_selected_workout(self) -> None:
        w = self._find_selected_history_workout()
        if not w:
            return
        self.editing_id = w["id"]
        self.selected_cat = w.get("category", "cardio")
        self.selected_ex_id = w.get("exercise_id", "cycling")
        self.selected_mode = w.get("mode", "session")
        self.date_var.set(w.get("date", datetime.now().strftime("%Y-%m-%d")))
        self.time_var.set(w.get("time", ""))
        self.duration_var.set(str(w.get("duration_min", 0)))
        self.distance_var.set(str(w.get("distance_km", 0)))
        self.sets_var.set(str(w.get("sets", 3)))
        self.reps_var.set(str(w.get("reps", 12)))
        self.load_kg_var.set(str(w.get("weight_kg", 0)))
        self.intensity_var.set(w.get("intensity", "moderate"))
        self.rpe_var.set(int(w.get("rpe", 5)))
        self.note_var.set(w.get("note", ""))

        self.form_title_lbl.configure(text=self.t("Edycja wpisu treningowego", "Edit Workout Entry"))
        self.edit_badge.configure(text=self.t("TRYB EDYCJI", "EDIT MODE"))
        self.edit_badge.pack(side="right")
        self.btn_save.configure(text=self.t("Zapisz zmiany", "Save Changes"), bg="#b45309")
        self.btn_reset_form.configure(text=self.t("Anuluj", "Cancel"))

        self._refresh_category_controls()
        self._rebuild_dynamic_fields()
        self._update_live_preview()
        self.notebook.select(0)

    def _duplicate_selected_workout(self) -> None:
        w = self._find_selected_history_workout()
        if not w:
            return
        copy_w = dict(w)
        copy_w["id"] = uuid.uuid4().hex[:10]
        copy_w["date"] = datetime.now().strftime("%Y-%m-%d")
        copy_w["time"] = datetime.now().strftime("%H:%M")
        self.data["workouts"].insert(0, copy_w)
        self.data["workouts"].sort(key=lambda item: (item.get("date", ""), item.get("time", "")), reverse=True)
        _save_data(self.data)
        self._refresh_all()
        self.status_var.set(
            self.t("Zduplikowano trening na dzisiejszą datę.", "Duplicated workout to today's date.")
        )

    def _delete_selected_workout(self) -> None:
        w = self._find_selected_history_workout()
        if not w:
            return
        if not messagebox.askyesno(
            "SAKS Beta",
            self.t("Usunąć zaznaczony trening z historii?", "Delete the selected workout from history?"),
        ):
            return
        self.data["workouts"] = [item for item in self.data["workouts"] if item.get("id") != w["id"]]
        if self.editing_id == w["id"]:
            self._cancel_or_reset_form()
        _save_data(self.data)
        self._refresh_all()
        self.status_var.set(self.t("Usunięto wpis z historii.", "Workout removed from history."))

    # =========================================================================
    # ANALIZA, TABELE TYGODNIOWE I WYKRESY CANVAS
    # =========================================================================
    def _on_tab_changed(self, _event: tk.Event) -> None:
        idx = self.notebook.index(self.notebook.select())
        self.active_tab_idx = idx
        if idx == 2:
            self._draw_14d_chart()
            self._draw_category_chart()

    def _refresh_all(self) -> None:
        self._refresh_recent_table()
        self._refresh_history_tab()
        self._refresh_analytics_tab()
        self._refresh_profile_metrics()
        self._update_live_preview()

    def _refresh_recent_table(self) -> None:
        for rid in self.recent_tree.get_children():
            self.recent_tree.delete(rid)
        for idx, w in enumerate(self.data["workouts"][:5]):
            ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
            ex_name = ex[self.lang] if ex else w.get("exercise_id", "")
            self.recent_tree.insert(
                "", tk.END,
                tags=("odd" if idx % 2 else "even",),
                values=(
                    w.get("date", ""),
                    ex_name,
                    self._format_params(w),
                    f"{float(w.get('kcal', 0.0)):.0f}",
                ),
            )

    def _refresh_analytics_tab(self) -> None:
        today_dt = datetime.now().date()
        today_str = today_dt.strftime("%Y-%m-%d")
        cut_7 = today_dt - timedelta(days=6)
        cut_30 = today_dt - timedelta(days=29)

        kcal_today = 0.0
        kcal_7d = 0.0
        kcal_30d = 0.0
        time_7d = 0.0
        vol_7d = 0.0
        dates_set: set[str] = set()
        day_kcal_map: dict[str, float] = {}
        ex_counts: dict[str, int] = {}
        max_dist = 0.0
        max_vol = 0.0
        total_dur_all = 0.0

        for w in self.data["workouts"]:
            d_str = w.get("date", "")
            dates_set.add(d_str)
            kc = float(w.get("kcal", 0.0))
            dur = float(w.get("duration_min", 0.0))
            dist = float(w.get("distance_km", 0.0))
            vol = float(w.get("volume_kg", 0.0))
            day_kcal_map[d_str] = day_kcal_map.get(d_str, 0.0) + kc
            ex_id = w.get("exercise_id", "")
            ex_counts[ex_id] = ex_counts.get(ex_id, 0) + 1
            max_dist = max(max_dist, dist)
            max_vol = max(max_vol, vol)
            total_dur_all += dur

            dt = _parse_date(d_str)
            if dt is None:
                continue
            if d_str == today_str:
                kcal_today += kc
            if cut_7 <= dt <= today_dt:
                kcal_7d += kc
                time_7d += dur
                vol_7d += vol
            if cut_30 <= dt <= today_dt:
                kcal_30d += kc

        streak = self._calc_streak(dates_set, today_dt)
        self.an_kpis["kcal_today"].configure(text=self._fmt_num(kcal_today))
        self.an_kpis["kcal_7d"].configure(text=self._fmt_num(kcal_7d))
        self.an_kpis["kcal_30d"].configure(text=self._fmt_num(kcal_30d))
        self.an_kpis["streak"].configure(text=self.t(f"{streak} dni", f"{streak} d"))
        self.an_kpis["time_7d"].configure(text=self._fmt_num(time_7d))
        self.an_kpis["vol_7d"].configure(text=self._fmt_num(vol_7d))

        for rid in self.weekly_tree.get_children():
            self.weekly_tree.delete(rid)

        weeks_data: list[dict] = []
        for w_idx in range(4):
            w_end = today_dt - timedelta(days=w_idx * 7)
            w_start = w_end - timedelta(days=6)
            cnt = 0
            t_min = 0.0
            d_km = 0.0
            v_kg = 0.0
            kc_sum = 0.0
            for item in self.data["workouts"]:
                dt = _parse_date(item.get("date", ""))
                if dt is not None and w_start <= dt <= w_end:
                    cnt += 1
                    t_min += float(item.get("duration_min", 0.0))
                    d_km += float(item.get("distance_km", 0.0))
                    v_kg += float(item.get("volume_kg", 0.0))
                    kc_sum += float(item.get("kcal", 0.0))
            weeks_data.append({
                "label": f"{w_start.strftime('%d.%m')}–{w_end.strftime('%d.%m')}",
                "count": cnt, "time": t_min, "dist": d_km, "vol": v_kg, "kcal": kc_sum,
            })

        for idx, wd in enumerate(weeks_data):
            if idx + 1 < len(weeks_data) and weeks_data[idx + 1]["kcal"] > 0:
                prev_k = weeks_data[idx + 1]["kcal"]
                diff_pct = ((wd["kcal"] - prev_k) / prev_k) * 100.0
                delta_str = f"{diff_pct:+.0f}%"
            else:
                delta_str = "—"
            self.weekly_tree.insert(
                "", tk.END,
                tags=("odd" if idx % 2 else "even",),
                values=(
                    wd["label"],
                    wd["count"],
                    f"{wd['time']:.0f}",
                    f"{wd['dist']:.1f}",
                    f"{wd['vol']:.0f}",
                    f"{wd['kcal']:.0f}",
                    delta_str,
                ),
            )

        for rid in self.pr_tree.get_children():
            self.pr_tree.delete(rid)

        best_day_kcal = max(day_kcal_map.values(), default=0.0)
        best_day_str = max(day_kcal_map, key=day_kcal_map.get) if day_kcal_map else "—"
        top_ex_id = max(ex_counts, key=ex_counts.get) if ex_counts else ""
        top_ex_name = EXERCISE_MAP[top_ex_id][self.lang] if top_ex_id in EXERCISE_MAP else "—"
        avg_dur = (total_dur_all / len(self.data["workouts"])) if self.data["workouts"] else 0.0

        pr_rows = [
            (self.t("Najlepszy dzień (kcal)", "Best day (kcal)"), f"{self._fmt_num(best_day_kcal)} ({best_day_str})" if day_kcal_map else "—"),
            (self.t("Najdłuższy dystans", "Longest distance"), f"{max_dist:.1f} km" if max_dist > 0 else "—"),
            (self.t("Maks. objętość sesji", "Peak session volume"), f"{self._fmt_num(max_vol)} kg" if max_vol > 0 else "—"),
            (self.t("Najczęstsza aktywność", "Top activity"), top_ex_name[:22]),
            (self.t("Śr. czas treningu", "Avg session time"), f"{avg_dur:.0f} min" if self.data["workouts"] else "—"),
        ]
        for idx, (m_txt, v_txt) in enumerate(pr_rows):
            self.pr_tree.insert("", tk.END, tags=("odd" if idx % 2 else "even",), values=(m_txt, v_txt))

        self._draw_14d_chart()
        self._draw_category_chart()

    def _draw_14d_chart(self) -> None:
        c = self.bar_canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 120 or h < 80:
            return

        today_dt = datetime.now().date()
        goal = max(100.0, float(self.data["user_profile"].get("daily_kcal_goal", 450)))
        days: list[tuple[date, float]] = []
        for i in range(13, -1, -1):
            d = today_dt - timedelta(days=i)
            d_str = d.strftime("%Y-%m-%d")
            tot = sum(float(item.get("kcal", 0.0)) for item in self.data["workouts"] if item.get("date") == d_str)
            days.append((d, tot))

        pad_l, pad_r, pad_t, pad_b = 46, 14, 18, 28
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b
        max_val = max(goal * 1.2, max((v for _d, v in days), default=0.0) * 1.15, 200.0)

        for step in (0.0, 0.5, 1.0):
            y = pad_t + plot_h * (1.0 - step)
            val = max_val * step
            c.create_line(pad_l, y, w - pad_r, y, fill="#ece6da")
            c.create_text(pad_l - 6, y, text=f"{val:.0f}", anchor="e", fill=TEXT_MUTED, font=("Consolas", 7))

        slot_w = plot_w / 14.0
        bar_w = max(8.0, min(28.0, slot_w * 0.62))
        for idx, (dt, val) in enumerate(days):
            cx = pad_l + idx * slot_w + slot_w / 2.0
            bh = (val / max_val) * plot_h
            x1 = cx - bar_w / 2.0
            x2 = cx + bar_w / 2.0
            y2 = pad_t + plot_h
            y1 = y2 - bh

            if val <= 0:
                col = "#e5dfd3"
                y1 = y2 - 2
            elif val > goal * 2.1:
                col = "#dc2626"
            elif val >= goal:
                col = "#16a34a"
            else:
                col = "#2563eb"
            c.create_rectangle(x1, y1, x2, y2, fill=col, outline="")
            if val > 0:
                c.create_text(cx, y1 - 7, text=f"{val:.0f}", fill=TEXT_DARK, font=("Consolas", 7))
            c.create_text(cx, y2 + 11, text=dt.strftime("%d.%m"), fill=TEXT_MUTED, font=("Consolas", 6))

        gy = pad_t + plot_h * (1.0 - (goal / max_val))
        c.create_line(pad_l, gy, w - pad_r, gy, fill=ACCENT, width=1.6, dash=(5, 3))
        c.create_text(w - pad_r, gy - 7, text=f"cel {goal:.0f}" if self.lang == "pl" else f"goal {goal:.0f}", anchor="e", fill="#b45309", font=("Consolas", 7, "bold"))

    def _draw_category_chart(self) -> None:
        c = self.cat_canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 120 or h < 80:
            return

        today_dt = datetime.now().date()
        cut_30 = today_dt - timedelta(days=29)
        cat_kcal: dict[str, float] = {cat["id"]: 0.0 for cat in CATEGORIES}
        cat_time: dict[str, float] = {cat["id"]: 0.0 for cat in CATEGORIES}
        total_kcal = 0.0

        for item in self.data["workouts"]:
            dt = _parse_date(item.get("date", ""))
            if dt is None or dt < cut_30:
                continue
            cid = item.get("category", "other")
            if cid not in cat_kcal:
                cid = "other"
            kc = float(item.get("kcal", 0.0))
            cat_kcal[cid] += kc
            cat_time[cid] += float(item.get("duration_min", 0.0))
            total_kcal += kc

        if total_kcal <= 0:
            c.create_text(
                w / 2.0, h / 2.0,
                text=self.t("Brak danych z ostatnich 30 dni.", "No data from the last 30 days."),
                fill=TEXT_MUTED, font=("TkDefaultFont", 9),
            )
            return

        row_h = max(34, int((h - 24) / len(CATEGORIES)))
        pad_x = 14
        bar_max_w = max(60, w - 2 * pad_x)
        for idx, cat in enumerate(CATEGORIES):
            cid = cat["id"]
            kc = cat_kcal[cid]
            pct = (kc / total_kcal) * 100.0
            y = 14 + idx * row_h
            c.create_text(
                pad_x, y, text=f"{cat[self.lang]}  ({cat_time[cid]:.0f} min)",
                anchor="nw", fill=TEXT_DARK, font=("TkDefaultFont", 8, "bold"),
            )
            c.create_text(
                w - pad_x, y, text=f"{kc:.0f} kcal • {pct:.0f}%",
                anchor="ne", fill=TEXT_MUTED, font=("Consolas", 8),
            )
            by = y + 17
            c.create_rectangle(pad_x, by, pad_x + bar_max_w, by + 11, fill=BG_ALT, outline="")
            fill_w = bar_max_w * (pct / 100.0)
            if fill_w > 0:
                c.create_rectangle(pad_x, by, pad_x + fill_w, by + 11, fill=cat["color"], outline="")

    # =========================================================================
    # PROFIL, BMI/BMR/TDEE I EKSPORT
    # =========================================================================
    def _save_profile(self) -> None:
        w = self._parse_float(self.prof_weight_var.get())
        h = self._parse_float(self.prof_height_var.get())
        age_f = self._parse_float(self.prof_age_var.get())
        goal_f = self._parse_float(self.prof_kcal_goal_var.get())
        days_f = self._parse_float(self.prof_days_goal_var.get())

        if not (w and 20 <= w <= 300 and h and 100 <= h <= 240 and age_f and 10 <= age_f <= 110):
            messagebox.showwarning(
                "SAKS Beta",
                self.t("Sprawdź wagę (20–300), wzrost (100–240) i wiek (10–110).", "Check weight (20–300), height (100–240), and age (10–110)."),
            )
            return

        act_lbl = self.prof_act_combo.get()
        act_key = self.prof_act_map.get(act_lbl, "moderate")
        self.prof_act_var.set(act_key)

        self.data["user_profile"] = {
            "weight_kg": round(w, 1),
            "height_cm": round(h, 1),
            "age": int(round(age_f)),
            "sex": self.prof_sex_var.get(),
            "activity_level": act_key,
            "daily_kcal_goal": int(round(goal_f)) if goal_f and goal_f >= 50 else 450,
            "weekly_days_goal": max(1, min(7, int(round(days_f)) if days_f else 4)),
        }
        self.weight_var.set(str(round(w, 1)))
        _save_data(self.data)
        self._refresh_all()
        self.status_var.set(self.t("Zapisano profil użytkownika.", "User profile saved."))

    def _refresh_profile_metrics(self) -> None:
        m = _calc_bmi_bmr_tdee(self.data["user_profile"])
        bmi = m["bmi"]
        if bmi < 18.5:
            cat_txt = self.t("niedowaga", "underweight")
        elif bmi < 25.0:
            cat_txt = self.t("norma", "normal")
        elif bmi < 30.0:
            cat_txt = self.t("nadwaga", "overweight")
        else:
            cat_txt = self.t("otyłość", "obesity")

        self.bio_lbl.configure(
            text=self.t(
                f"BMI : {bmi:.1f} ({cat_txt})\nBMR : {m['bmr']} kcal / dzień (spoczynek)\nTDEE: {m['tdee']} kcal / dzień (z aktywnością)",
                f"BMI : {bmi:.1f} ({cat_txt})\nBMR : {m['bmr']} kcal / day (resting)\nTDEE: {m['tdee']} kcal / day (with activity)",
            )
        )

        size_kb = (DATA_FILE.stat().st_size / 1024.0) if DATA_FILE.exists() else 0.0
        short_path = _short_display_path(DATA_FILE)
        self.data_info_lbl.configure(
            text=self.t(
                f"Plik: {short_path}  |  Wpisów: {len(self.data['workouts'])}  |  Rozmiar: {size_kb:.1f} KB",
                f"File: {short_path}  |  Entries: {len(self.data['workouts'])}  |  Size: {size_kb:.1f} KB",
            )
        )
        self._on_ref_row_select()

    def _export_csv(self) -> None:
        path = filedialog.asksaveasfilename(
            title=self.t("Eksportuj dziennik do CSV", "Export Log to CSV"),
            defaultextension=".csv",
            initialfile="saks_activity_log.csv",
            filetypes=[("CSV", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return
        rows = self.filtered_history if self.filtered_history else self.data["workouts"]
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow([
                    "date", "time", "category", "activity", "mode",
                    "duration_min", "distance_km", "avg_speed_kmh",
                    "sets", "reps", "weight_kg", "volume_kg",
                    "intensity", "rpe", "met", "kcal", "note",
                ])
                for w in rows:
                    ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
                    writer.writerow([
                        w.get("date", ""), w.get("time", ""), w.get("category", ""),
                        ex[self.lang] if ex else w.get("exercise_id", ""),
                        w.get("mode", ""), w.get("duration_min", 0),
                        w.get("distance_km", 0), w.get("avg_speed_kmh", 0),
                        w.get("sets", 0), w.get("reps", 0),
                        w.get("weight_kg", 0), w.get("volume_kg", 0),
                        w.get("intensity", ""), w.get("rpe", 5),
                        w.get("met", 0), w.get("kcal", 0), w.get("note", ""),
                    ])
            self.status_var.set(self.t(f"Wyeksportowano CSV: {path}", f"Exported CSV: {path}"))
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err))

    def _export_markdown(self) -> None:
        path = filedialog.asksaveasfilename(
            title=self.t("Eksportuj raport Markdown", "Export Markdown Report"),
            defaultextension=".md",
            initialfile="saks_activity_report.md",
            filetypes=[("Markdown", "*.md"), ("All files", "*.*")],
        )
        if not path:
            return
        tot_kcal = sum(float(w.get("kcal", 0.0)) for w in self.data["workouts"])
        tot_min = sum(float(w.get("duration_min", 0.0)) for w in self.data["workouts"])
        lines = [
            f"# {self.t('Raport aktywności fizycznej (SAKS Beta)', 'Physical Activity Report (SAKS Beta)')}",
            "",
            f"- {self.t('Data wygenerowania', 'Generated')}: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"- {self.t('Liczba wpisów', 'Entries')}: {len(self.data['workouts'])}",
            f"- {self.t('Łączny czas', 'Total duration')}: {tot_min:.0f} min",
            f"- {self.t('Łączne kalorie (szac.)', 'Total calories (est.)')}: {tot_kcal:.0f} kcal",
            "",
            f"| {self.t('Data', 'Date')} | {self.t('Aktywność', 'Activity')} | {self.t('Parametry', 'Parameters')} | kcal | RPE | {self.t('Notatka', 'Note')} |",
            "| :--- | :--- | :--- | ---: | :---: | :--- |",
        ]
        for w in self.data["workouts"]:
            ex = EXERCISE_MAP.get(w.get("exercise_id", ""))
            name = ex[self.lang] if ex else w.get("exercise_id", "")
            note = str(w.get("note", "")).replace("|", "/")
            lines.append(
                f"| {w.get('date', '')} | {name} | {self._format_params(w)} | {float(w.get('kcal', 0)):.0f} | {w.get('rpe', 5)} | {note} |"
            )
        try:
            Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.status_var.set(self.t(f"Wyeksportowano raport: {path}", f"Exported report: {path}"))
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err))

    def _export_json_backup(self) -> None:
        path = filedialog.asksaveasfilename(
            title=self.t("Zapisz kopię zapasową JSON", "Save JSON Backup"),
            defaultextension=".json",
            initialfile=f"activity_backup_{datetime.now().strftime('%Y%m%d')}.json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            Path(path).write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.status_var.set(self.t(f"Zapisano kopię: {path}", f"Backup saved: {path}"))
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err))

    def _open_data_folder(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(DATA_DIR))  # nosec B606
            elif sys.platform == "darwin":
                opener = shutil.which("open")
                if opener:
                    subprocess.Popen([opener, str(DATA_DIR)])  # nosec B603
            else:
                opener = shutil.which("xdg-open")
                if opener:
                    subprocess.Popen([opener, str(DATA_DIR)])  # nosec B603
            self.status_var.set(str(DATA_DIR))
        except OSError as err:
            self.status_var.set(str(err))

    def _reload_from_disk(self) -> None:
        self.data = _load_data()
        prof = self.data["user_profile"]
        self.weight_var.set(str(prof.get("weight_kg", 75.0)))
        self.prof_weight_var.set(str(prof.get("weight_kg", 75.0)))
        self.prof_height_var.set(str(prof.get("height_cm", 178.0)))
        self.prof_age_var.set(str(prof.get("age", 35)))
        self.prof_sex_var.set(str(prof.get("sex", "m")))
        self.prof_kcal_goal_var.set(str(prof.get("daily_kcal_goal", 450)))
        self.prof_days_goal_var.set(str(prof.get("weekly_days_goal", 4)))
        self._refresh_all()
        self.status_var.set(self.t("Wczytano dane z dysku.", "Reloaded data from disk."))

    def _animate(self) -> None:
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return
            self.anim_phase += 0.08
            r = 23.0 + 1.8 * math.sin(self.anim_phase)
            self.hero_canvas.coords(self.banner_ring, 44 - r, 38 - r, 44 + r, 38 + r)
            self._draw_pulse_wave()
            self.win.after(60, self._animate)
        except tk.TclError:
            self.running = False


def open_guide_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera analizator aktywności fizycznej w wersji polskiej."""
    app = SaksActivityAnalyzer(parent, lang="pl")
    if parent is None:
        app.win.mainloop()


def open_guide_en(parent: tk.Misc | None = None) -> None:
    """Opens the Physical Activity Analyzer in English."""
    app = SaksActivityAnalyzer(parent, lang="en")
    if parent is None:
        app.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    app = SaksActivityAnalyzer(parent=None, lang=lang)
    app.win.mainloop()


if __name__ == "__main__":
    main()