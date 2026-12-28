#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł czasu, stref czasowych i wyłączania / Time & Timezone Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime, timedelta, timezone
import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser

from version_data import SHORT_NAME, APP_VERSION, SITE_URL

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:
    ZoneInfo = None  # type: ignore[assignment]
    ZoneInfoNotFoundError = Exception  # type: ignore[assignment,misc]

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        SHORT_NAME,
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = Path(__file__).resolve().parent / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

try:
    from shutdown import _execute_os_shutdown, _write_shutdown_log
except ImportError:
    _execute_os_shutdown = None  # type: ignore[assignment]
    _write_shutdown_log = None  # type: ignore[assignment]

BASE_DIR = Path(__file__).resolve().parent
AUTO_TIME_DIR = BASE_DIR / "time_tools"

SUN_CALC_URL_PL = f"{SITE_URL}/photo_sun_pl.html"
SUN_CALC_URL_EN = f"{SITE_URL}/photo_sun_en.html"

WEEKDAYS_PL = (
    "poniedziałek",
    "wtorek",
    "środa",
    "czwartek",
    "piątek",
    "sobota",
    "niedziela",
)
MONTHS_PL = (
    "stycznia",
    "lutego",
    "marca",
    "kwietnia",
    "maja",
    "czerwca",
    "lipca",
    "sierpnia",
    "września",
    "października",
    "listopada",
    "grudnia",
)

WEEKDAYS_EN = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
MONTHS_EN = (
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

# (Etykieta PL, Etykieta EN, strefa IANA, zapasowy offset UTC w godzinach)
TIMEZONE_PRESETS: list[tuple[str, str, str, float]] = [
    ("Pago Pago (SST)", "Pago Pago (SST)", "Pacific/Pago_Pago", -11.0),
    ("Honolulu (HST)", "Honolulu (HST)", "Pacific/Honolulu", -10.0),
    ("Anchorage (AKST/AKDT)", "Anchorage (AKST/AKDT)", "America/Anchorage", -9.0),
    ("Los Angeles (PST/PDT)", "Los Angeles (PST/PDT)", "America/Los_Angeles", -8.0),
    ("Denver (MST/MDT)", "Denver (MST/MDT)", "America/Denver", -7.0),
    ("Chicago (CST/CDT)", "Chicago (CST/CDT)", "America/Chicago", -6.0),
    ("Nowy Jork (EST/EDT)", "New York (EST/EDT)", "America/New_York", -5.0),
    ("Halifax (AST/ADT)", "Halifax (AST/ADT)", "America/Halifax", -4.0),
    ("St. John’s (NST/NDT)", "St. John’s (NST/NDT)", "America/St_Johns", -3.5),
    ("São Paulo (BRT)", "São Paulo (BRT)", "America/Sao_Paulo", -3.0),
    ("Azory (AZOT/AZOST)", "Azores (AZOT/AZOST)", "Atlantic/Azores", -1.0),
    ("UTC (Czas uniwersalny)", "UTC (Universal Time)", "UTC", 0.0),
    ("Londyn (GMT/BST)", "London (GMT/BST)", "Europe/London", 0.0),
    ("Warszawa (CET/CEST)", "Warsaw (CET/CEST)", "Europe/Warsaw", 1.0),
    ("Ateny (EET/EEST)", "Athens (EET/EEST)", "Europe/Athens", 2.0),
    ("Stambuł (TRT)", "Istanbul (TRT)", "Europe/Istanbul", 3.0),
    ("Teheran (IRST)", "Tehran (IRST)", "Asia/Tehran", 3.5),
    ("Dubaj (GST)", "Dubai (GST)", "Asia/Dubai", 4.0),
    ("Kabul (AFT)", "Kabul (AFT)", "Asia/Kabul", 4.5),
    ("Karaczi (PKT)", "Karachi (PKT)", "Asia/Karachi", 5.0),
    ("Nowe Delhi (IST)", "New Delhi (IST)", "Asia/Kolkata", 5.5),
    ("Katmandu (NPT)", "Kathmandu (NPT)", "Asia/Kathmandu", 5.75),
    ("Dhaka (BST)", "Dhaka (BST)", "Asia/Dhaka", 6.0),
    ("Rangun (MMT)", "Yangon (MMT)", "Asia/Yangon", 6.5),
    ("Bangkok (ICT)", "Bangkok (ICT)", "Asia/Bangkok", 7.0),
    ("Singapur (SGT)", "Singapore (SGT)", "Asia/Singapore", 8.0),
    ("Tokio (JST)", "Tokyo (JST)", "Asia/Tokyo", 9.0),
    ("Adelaide (ACST/ACDT)", "Adelaide (ACST/ACDT)", "Australia/Adelaide", 9.5),
    ("Sydney (AEST/AEDT)", "Sydney (AEST/AEDT)", "Australia/Sydney", 10.0),
    ("Numea (NCT)", "Noumea (NCT)", "Pacific/Noumea", 11.0),
    ("Auckland (NZST/NZDT)", "Auckland (NZST/NZDT)", "Pacific/Auckland", 12.0),
    ("Nukuʻalofa (TOT)", "Nukuʻalofa (TOT)", "Pacific/Tongatapu", 13.0),
    ("Kiritimati (LINT)", "Kiritimati (LINT)", "Pacific/Kiritimati", 14.0),
]

# ==============================================================================
# LISTA LOKALNYCH MODUŁÓW CZASU
# Katalog nosi nazwę time_tools/, aby nie kolidować ze standardowym modułem time.
# ==============================================================================
TIME_MODULES_PL: list[tuple[str, str, str]] = [
    (
        "Kalendarz",
        "Profesjonalny kalendarz astronomiczny i terminarz",
        "time_tools/calendar.py",
    ),
    (
        "Licznik dni i terminów",
        "Odliczanie dni od wybranej daty do dziś lub między datami, dni robocze i zapis w JSON",
        "time_tools/day_counter.py",
    ),
    (
        "Dzień słoneczny i kalendarz",
        "Obliczenia równania czasu, długości dnia oraz różnic między datami",
        "time_tools/solar_day.py",
    ),
]

TIME_MODULES_EN: list[tuple[str, str, str]] = [
    (
        "Calendar",
        "Astronomical Calendar & Notes",
        "time_tools/calendar.py",
    ),
    (
        "Day & Date Counter",
        "Count days from any date to today or between dates, workdays, and saved JSON counters",
        "time_tools/day_counter.py",
    ),
    (
        "Solar Day & Date Calculator",
        "Equation of time, day length, and date difference calculations",
        "time_tools/solar_day.py",
    ),
]

# ==============================================================================
# KATEGORIE DLA WIDOKU POGRUPOWANEGO
# Dopisuj tutaj nazwy plików z time_tools/ — nowe skrypty trafią do "custom"
# ==============================================================================
TIME_CATEGORIES_PL: list[tuple[str, str]] = [
    ("calendar", "Kalendarz i terminy"),
    ("solar", "Astronomia i czas słoneczny"),
    ("custom", "Inne / własne (auto)"),
]

TIME_CATEGORIES_EN: list[tuple[str, str]] = [
    ("calendar", "Calendar & Dates"),
    ("solar", "Astronomy & Solar Time"),
    ("custom", "Other / Custom (auto)"),
]

TIME_CATEGORY_MAP: dict[str, str] = {
    # Kalendarz i terminy
    "calendar.py": "calendar",
    "day_counter.py": "calendar",
    # Astronomia i czas słoneczny
    "solar_day.py": "solar",
}


def _get_zone_now(iana_name: str, fallback_hours: float) -> datetime:
    """Zwraca bieżący czas w wybranej strefie z bezpiecznym przejściem na offset UTC."""
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo(iana_name))
        except (ZoneInfoNotFoundError, KeyError, ValueError):
            pass
    tz_fallback = timezone(timedelta(hours=fallback_hours))
    return datetime.now(tz_fallback)


def _format_utc_offset(dt_obj: datetime) -> str:
    """Formatuje przesunięcie względem UTC (np. UTC+01:00)."""
    offset = dt_obj.utcoffset()
    if offset is None:
        return "UTC"
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    abs_min = abs(total_minutes)
    hours, minutes = divmod(abs_min, 60)
    if minutes == 0:
        return f"UTC{sign}{hours}"
    return f"UTC{sign}{hours}:{minutes:02d}"


def _collect_time_modules(
    configured: list[tuple[str, str, str]],
    auto_desc: str,
) -> list[tuple[str, str, Path, bool]]:
    """Łączy listę zdefiniowaną w pliku z opcjonalnymi skryptami z folderu time_tools/."""
    items: list[tuple[str, str, Path, bool]] = []
    registered_paths: set[Path] = set()

    for title, desc, rel_path in configured:
        target = (BASE_DIR / rel_path).resolve()
        registered_paths.add(target)
        items.append((title, desc, target, target.is_file()))

    if AUTO_TIME_DIR.is_dir():
        for script in sorted(AUTO_TIME_DIR.glob("*.py")):
            if script.name.startswith("_"):
                continue
            resolved = script.resolve()
            if resolved in registered_paths:
                continue
            pretty_name = script.stem.replace("_", " ").capitalize()
            items.append((pretty_name, auto_desc, resolved, True))

    return items


def _group_time_modules(
    modules: list[tuple[str, str, Path, bool]],
    categories: list[tuple[str, str]],
    category_map: dict[str, str],
) -> list[tuple[str, str, list[tuple[str, str, Path, bool]]]]:
    """Grupuje moduły według zdefiniowanej kolejności kategorii i pomija puste sekcje."""
    buckets: dict[str, list[tuple[str, str, Path, bool]]] = {key: [] for key, _ in categories}
    fallback_key = "custom" if "custom" in buckets else categories[-1][0]

    for item in modules:
        target_path = item[2]
        cat_key = category_map.get(target_path.name, fallback_key)
        if cat_key not in buckets:
            cat_key = fallback_key
        buckets[cat_key].append(item)

    return [
        (key, label, buckets[key])
        for key, label in categories
        if buckets[key]
    ]


def _center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _is_descendant(widget: tk.Misc | None, ancestor: tk.Misc | None) -> bool:
    """Sprawdza, czy dany widżet znajduje się wewnątrz wskazanego kontenera."""
    if ancestor is None:
        return False
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = getattr(current, "master", None)
    return False


def _open_time_window(
    parent: tk.Misc,
    lang: str,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    local_time_heading: str,
    day_of_year_label: str,
    week_label: str,
    tz_heading: str,
    shutdown_heading: str,
    shutdown_note: str,
    hours_label: str,
    mins_label: str,
    start_btn_label: str,
    cancel_btn_label: str,
    countdown_idle_text: str,
    countdown_active_prefix: str,
    countdown_cancelled_msg: str,
    countdown_invalid_msg: str,
    shutdown_error_prefix: str,
    sun_badge: str,
    sun_title: str,
    sun_desc: str,
    sun_url: str,
    open_web_label: str,
    copy_web_label: str,
    hide_web_label: str,
    show_web_label: str,
    list_heading: str,
    list_hint: str,
    view_list_label: str,
    view_cat_label: str,
    expand_all_label: str,
    collapse_all_label: str,
    categories: list[tuple[str, str]],
    auto_desc: str,
    ready_badge: str,
    missing_badge: str,
    run_btn_label: str,
    close_btn_label: str,
    opened_web_prefix: str,
    copied_web_prefix: str,
    launched_mod_prefix: str,
    missing_mod_prefix: str,
    error_prefix: str,
) -> None:
    active_lang = "en" if lang.strip().lower().startswith("en") else "pl"

    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width, height = 600, 675
    _center_toplevel(win, width, height)

    anim_state = {"phase": 0.0, "chars": 0, "running": True}
    countdown_state = {"active": False, "remaining": 0}
    view_state = {"show_web": True}

    def stop_and_close() -> None:
        anim_state["running"] = False
        countdown_state["active"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_and_close)

    # --- Górny baner z zegarem analogowym i łukiem Słońca ---
    hero_height = 122
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(side="top", fill="x")

    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)

    # Łuk wędrówki Słońca po prawej stronie banera
    arc_x0, arc_y0, arc_x1, arc_y1 = 418, 24, 582, 134
    horizon_y = 84
    canvas.create_line(412, horizon_y, 588, horizon_y, fill="#2b4c7e", width=1.2)
    canvas.create_arc(
        arc_x0,
        arc_y0,
        arc_x1,
        arc_y1,
        start=15,
        extent=150,
        style=tk.ARC,
        outline="#3b5984",
        width=1.5,
        dash=(3, 3),
    )
    sun_glow = canvas.create_oval(494, 20, 506, 32, outline="#f4a261", width=1.2)
    sun_disc = canvas.create_oval(496, 22, 504, 30, fill="#fbbf24", outline="")

    # Lewa odznaka: tarcza zegara analogowego
    cx, cy = 76, 61
    pulse_ring = canvas.create_oval(
        cx - 41, cy - 41, cx + 41, cy + 41, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 35,
        cy - 35,
        cx + 35,
        cy + 35,
        start=0,
        extent=115,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.5,
    )
    arc_inner = canvas.create_arc(
        cx - 29,
        cy - 29,
        cx + 29,
        cy + 29,
        start=180,
        extent=105,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    canvas.create_oval(
        cx - 23,
        cy - 23,
        cx + 23,
        cy + 23,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )

    # Znaczniki godzinowe 12, 3, 6, 9
    for deg in (0, 90, 180, 270):
        rad = math.radians(deg)
        x_in = cx + 17 * math.sin(rad)
        y_in = cy - 17 * math.cos(rad)
        x_out = cx + 20 * math.sin(rad)
        y_out = cy - 20 * math.cos(rad)
        canvas.create_line(x_in, y_in, x_out, y_out, fill="#93c5fd", width=1.5)

    hand_hour = canvas.create_line(cx, cy, cx, cy - 10, fill="#f8fafc", width=2.4, capstyle=tk.ROUND)
    hand_min = canvas.create_line(cx, cy, cx + 14, cy, fill="#38bdf8", width=1.8, capstyle=tk.ROUND)
    hand_sec = canvas.create_line(cx, cy, cx, cy - 17, fill="#f4a261", width=1.2)
    canvas.create_oval(cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5, fill="#f4a261", outline="")

    # Teksty banera
    canvas.create_text(
        142,
        28,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        142,
        54,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(142, 84, 150, 92, fill="#22c55e", outline="")
    canvas.create_text(
        158,
        88,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna ---
    body = tk.Frame(win, bg="#f5f1e8", padx=18, pady=10)
    body.pack(fill="both", expand=True)

    # Dolny pasek pakowany jako pierwszy, aby przycisk Zamknij był zawsze widoczny
    bottom_bar = tk.Frame(body, bg="#f5f1e8")
    bottom_bar.pack(side="bottom", fill="x", pady=(6, 0))

    status_var = tk.StringVar(value="")
    status_lbl = tk.Label(
        bottom_bar,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 9),
        anchor="w",
    )
    status_lbl.pack(fill="x", pady=(0, 5))

    tk.Button(
        bottom_bar,
        text=close_btn_label,
        width=18,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=stop_and_close,
    ).pack()

    # ==========================================================================
    # KARTA 1: ZEGAR LOKALNY, DATA ORAZ STREFY CZASOWE
    # ==========================================================================
    clock_card = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=8,
    )
    clock_card.pack(side="top", fill="x", pady=(0, 7))

    left_clock = tk.Frame(clock_card, bg="#fffdf9")
    left_clock.pack(side="left", fill="both", expand=True)

    tk.Label(
        left_clock,
        text=local_time_heading,
        bg="#fffdf9",
        fg="#64748b",
        font=("Consolas", 8, "bold"),
        anchor="w",
    ).pack(fill="x")

    local_time_var = tk.StringVar(value="00:00:00")
    tk.Label(
        left_clock,
        textvariable=local_time_var,
        bg="#fffdf9",
        fg="#141e30",
        font=("Consolas", 20, "bold"),
        anchor="w",
    ).pack(fill="x")

    local_date_var = tk.StringVar(value="")
    tk.Label(
        left_clock,
        textvariable=local_date_var,
        bg="#fffdf9",
        fg="#334155",
        font=("TkDefaultFont", 9),
        anchor="w",
    ).pack(fill="x")

    local_meta_var = tk.StringVar(value="")
    tk.Label(
        left_clock,
        textvariable=local_meta_var,
        bg="#fffdf9",
        fg="#1a4b8c",
        font=("Consolas", 8),
        anchor="w",
    ).pack(fill="x", pady=(2, 0))

    # Prawa kolumna karty: narzędzie stref czasowych
    tk.Frame(clock_card, bg="#e2dcd0", width=1).pack(side="left", fill="y", padx=12)

    right_tz = tk.Frame(clock_card, bg="#fffdf9", width=235)
    right_tz.pack(side="right", fill="y")
    right_tz.pack_propagate(False)

    tk.Label(
        right_tz,
        text=tz_heading,
        bg="#fffdf9",
        fg="#64748b",
        font=("Consolas", 8, "bold"),
        anchor="w",
    ).pack(fill="x")

    tz_labels = [p[0] if active_lang == "pl" else p[1] for p in TIMEZONE_PRESETS]
    tz_map = {
        (p[0] if active_lang == "pl" else p[1]): (p[2], p[3]) for p in TIMEZONE_PRESETS
    }
    selected_tz_var = tk.StringVar(value=tz_labels[0])

    tz_menu = tk.OptionMenu(right_tz, selected_tz_var, *tz_labels)
    tz_menu.configure(
        bg="#f2ede2",
        fg="#141e30",
        activebackground="#e7e0d2",
        font=("TkDefaultFont", 8),
        highlightthickness=0,
        anchor="w",
    )
    tz_menu["menu"].configure(font=("TkDefaultFont", 8))
    tz_menu.pack(fill="x", pady=(3, 4))

    tz_time_var = tk.StringVar(value="00:00:00")
    tk.Label(
        right_tz,
        textvariable=tz_time_var,
        bg="#fffdf9",
        fg="#1a4b8c",
        font=("Consolas", 14, "bold"),
        anchor="w",
    ).pack(fill="x")

    tz_info_var = tk.StringVar(value="")
    tk.Label(
        right_tz,
        textvariable=tz_info_var,
        bg="#fffdf9",
        fg="#475569",
        font=("Consolas", 8),
        anchor="w",
    ).pack(fill="x")

    # ==========================================================================
    # KARTA 2: ODLICZANIE DO WYŁĄCZENIA URZĄDZENIA (BEZ PROCESÓW W TLE)
    # ==========================================================================
    shutdown_card = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=8,
    )
    shutdown_card.pack(side="top", fill="x", pady=(0, 7))

    sd_top = tk.Frame(shutdown_card, bg="#fffdf9")
    sd_top.pack(fill="x")

    tk.Label(
        sd_top,
        text=shutdown_heading,
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    ).pack(side="left")

    countdown_display_var = tk.StringVar(value=countdown_idle_text)
    countdown_lbl = tk.Label(
        sd_top,
        textvariable=countdown_display_var,
        bg="#f2ede2",
        fg="#475569",
        font=("Consolas", 9, "bold"),
        padx=8,
        pady=1,
    )
    countdown_lbl.pack(side="right")

    tk.Label(
        shutdown_card,
        text=shutdown_note,
        bg="#fffdf9",
        fg="#64748b",
        font=("TkDefaultFont", 8),
        anchor="w",
    ).pack(fill="x", pady=(2, 5))

    sd_controls = tk.Frame(shutdown_card, bg="#fffdf9")
    sd_controls.pack(fill="x")

    hours_var = tk.StringVar(value="0")
    mins_var = tk.StringVar(value="30")

    tk.Label(sd_controls, text=hours_label, bg="#fffdf9", font=("TkDefaultFont", 8)).pack(side="left")
    spin_h = tk.Spinbox(
        sd_controls, from_=0, to=23, width=3, textvariable=hours_var, font=("Consolas", 9)
    )
    spin_h.pack(side="left", padx=(3, 8))

    tk.Label(sd_controls, text=mins_label, bg="#fffdf9", font=("TkDefaultFont", 8)).pack(side="left")
    spin_m = tk.Spinbox(
        sd_controls, from_=0, to=59, width=3, textvariable=mins_var, font=("Consolas", 9)
    )
    spin_m.pack(side="left", padx=(3, 10))

    def set_preset(preset_minutes: int) -> None:
        if countdown_state["active"]:
            return
        h, m = divmod(preset_minutes, 60)
        hours_var.set(str(h))
        mins_var.set(str(m))

    for preset_m in (15, 30, 60):
        tk.Button(
            sd_controls,
            text=f"{preset_m}m",
            width=4,
            bg="#f2ede2",
            font=("Consolas", 8),
            command=lambda pm=preset_m: set_preset(pm),
        ).pack(side="left", padx=2)

    def _format_hms(total_sec: int) -> str:
        hrs, rem = divmod(max(0, total_sec), 3600)
        mins, secs = divmod(rem, 60)
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"

    def _trigger_scheduled_shutdown() -> None:
        countdown_state["active"] = False
        if _execute_os_shutdown is None:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{shutdown_error_prefix}: shutdown.py")
            return

        ok, details = _execute_os_shutdown()
        if not ok:
            if _write_shutdown_log is not None:
                _write_shutdown_log(lang=active_lang, status="error", details=details)
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{shutdown_error_prefix}: {details}")
            return

        if _write_shutdown_log is not None:
            _write_shutdown_log(lang=active_lang, status="scheduled_countdown")
        stop_and_close()

    def _tick_countdown() -> None:
        if not countdown_state["active"]:
            return
        try:
            if not win.winfo_exists():
                countdown_state["active"] = False
                return
        except tk.TclError:
            countdown_state["active"] = False
            return

        rem = countdown_state["remaining"]
        if rem <= 0:
            _trigger_scheduled_shutdown()
            return

        countdown_display_var.set(f"{countdown_active_prefix}: {_format_hms(rem)}")
        countdown_state["remaining"] = rem - 1
        win.after(1000, _tick_countdown)

    def start_countdown() -> None:
        if countdown_state["active"]:
            return
        try:
            hrs = int(hours_var.get())
            mins = int(mins_var.get())
        except ValueError:
            status_lbl.configure(fg="#b45309")
            status_var.set(countdown_invalid_msg)
            return

        total_seconds = hrs * 3600 + mins * 60
        if total_seconds <= 0:
            status_lbl.configure(fg="#b45309")
            status_var.set(countdown_invalid_msg)
            return

        countdown_state["active"] = True
        countdown_state["remaining"] = total_seconds
        countdown_lbl.configure(bg="#fee2e2", fg="#991b1b")
        spin_h.configure(state="disabled")
        spin_m.configure(state="disabled")
        btn_sd_start.configure(state="disabled")
        btn_sd_cancel.configure(state="normal")
        status_lbl.configure(fg="#991b1b")
        status_var.set(f"{countdown_active_prefix}: {_format_hms(total_seconds)}")
        _tick_countdown()

    def cancel_countdown() -> None:
        if not countdown_state["active"]:
            return
        countdown_state["active"] = False
        countdown_state["remaining"] = 0
        countdown_display_var.set(countdown_idle_text)
        countdown_lbl.configure(bg="#f2ede2", fg="#475569")
        spin_h.configure(state="normal")
        spin_m.configure(state="normal")
        btn_sd_start.configure(state="normal")
        btn_sd_cancel.configure(state="disabled")
        status_lbl.configure(fg="darkgreen")
        status_var.set(countdown_cancelled_msg)

    btn_sd_cancel = tk.Button(
        sd_controls,
        text=cancel_btn_label,
        width=8,
        bg="#e7e0d2",
        state="disabled",
        font=("TkDefaultFont", 8),
        command=cancel_countdown,
    )
    btn_sd_cancel.pack(side="right", padx=(4, 0))

    btn_sd_start = tk.Button(
        sd_controls,
        text=start_btn_label,
        width=8,
        bg="#b91c1c",
        fg="#ffffff",
        activebackground="#991b1b",
        activeforeground="#ffffff",
        cursor="hand2",
        font=("TkDefaultFont", 8, "bold"),
        command=start_countdown,
    )
    btn_sd_start.pack(side="right", padx=(6, 0))

    # ==========================================================================
    # KARTA 3: KALKULATOR WSCHODU I ZACHODU SŁOŃCA ONLINE
    # ==========================================================================
    def handle_open_web(target_url: str) -> None:
        try:
            webbrowser.open(target_url, new=2)
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{opened_web_prefix}: {target_url}")
        except webbrowser.Error as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy_web(target_url: str) -> None:
        win.clipboard_clear()
        win.clipboard_append(target_url)
        win.update()
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{copied_web_prefix}: {target_url}")

    # Kontener na karty zasobów online (chowany/pokazywany przyciskiem zmiany widoku)
    web_cards_container = tk.Frame(body, bg="#f5f1e8")
    web_cards_container.pack(side="top", fill="x")

    sun_card = tk.Frame(
        web_cards_container,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=7,
    )
    sun_card.pack(side="top", fill="x", pady=(0, 7))

    sun_top = tk.Frame(sun_card, bg="#fffdf9")
    sun_top.pack(fill="x")

    tk.Label(
        sun_top,
        text=sun_title,
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        sun_top,
        text=sun_badge,
        bg="#fef3c7",
        fg="#92400e",
        font=("Consolas", 8, "bold"),
        padx=6,
        pady=1,
    ).pack(side="right")

    tk.Label(
        sun_card,
        text=sun_desc,
        bg="#fffdf9",
        fg="#334155",
        font=("TkDefaultFont", 8),
        anchor="w",
    ).pack(fill="x", pady=(1, 3))

    sun_actions = tk.Frame(sun_card, bg="#fffdf9")
    sun_actions.pack(fill="x")

    sun_link = tk.Label(
        sun_actions,
        text=sun_url,
        bg="#fffdf9",
        fg="#475569",
        font=("Consolas", 8),
        anchor="w",
    )
    sun_link.pack(side="left")

    tk.Button(
        sun_actions,
        text=copy_web_label,
        width=9,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        command=lambda: handle_copy_web(sun_url),
    ).pack(side="right")

    btn_sun = tk.Button(
        sun_actions,
        text=open_web_label,
        width=10,
        bg="#b45309",
        fg="#ffffff",
        activebackground="#d97706",
        activeforeground="#ffffff",
        cursor="hand2",
        font=("TkDefaultFont", 8, "bold"),
        command=lambda: handle_open_web(sun_url),
    )
    btn_sun.pack(side="right", padx=(8, 4))
    btn_sun.bind("<Enter>", lambda _e: btn_sun.configure(bg="#d97706"))
    btn_sun.bind("<Leave>", lambda _e: btn_sun.configure(bg="#b45309"))

    # ==========================================================================
    # SEKCJA 4: LOKALNE NARZĘDZIA CZASU W PYTHONIE (time_tools/) — 2 WIDOKI
    # ==========================================================================
    def handle_run_module(mod_title: str, target: Path) -> None:
        if not target.is_file():
            status_lbl.configure(fg="#b45309")
            status_var.set(f"{missing_mod_prefix}: {target.name}")
            return

        child_env = os.environ.copy()
        child_env["SAKS_LANG"] = active_lang

        try:
            subprocess.Popen(
                [sys.executable, str(target), "--lang", active_lang],
                cwd=str(target.parent),
                env=child_env,
            ) # nosec B603
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{launched_mod_prefix}: {mod_title} ({target.name})")
        except OSError as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    configured_list = TIME_MODULES_PL if active_lang == "pl" else TIME_MODULES_EN
    modules = _collect_time_modules(configured_list, auto_desc)
    grouped_modules = _group_time_modules(modules, categories, TIME_CATEGORY_MAP)

    list_view_state = {"mode": "flat"}  # "flat" | "grouped"
    expanded_cats: set[str] = set()     # np. {"calendar"}, żeby otworzyć sekcję na starcie

    list_header = tk.Frame(body, bg="#f5f1e8")
    list_header.pack(side="top", fill="x", pady=(2, 4))

    tk.Label(
        list_header,
        text=list_heading,
        bg="#f5f1e8",
        fg="#141e30",
        font=("TkDefaultFont", 10, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        list_header,
        text=f"({len(modules)})",
        bg="#f5f1e8",
        fg="#64748b",
        font=("Consolas", 8),
        anchor="w",
    ).pack(side="left", padx=(6, 0))

    def toggle_web_cards() -> None:
        if view_state["show_web"]:
            web_cards_container.pack_forget()
            view_state["show_web"] = False
            toggle_btn.configure(
                text=show_web_label,
                bg="#1a4b8c",
                fg="#ffffff",
                activebackground="#235ea8",
                activeforeground="#ffffff",
            )
        else:
            web_cards_container.pack(side="top", fill="x", before=list_header)
            view_state["show_web"] = True
            toggle_btn.configure(
                text=hide_web_label,
                bg="#e7e0d2",
                fg="#141e30",
                activebackground="#dbd2c0",
                activeforeground="#141e30",
            )
        list_canvas.yview_moveto(0)

    toggle_btn = tk.Button(
        list_header,
        text=hide_web_label,
        bg="#e7e0d2",
        fg="#141e30",
        activebackground="#dbd2c0",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8, "bold"),
        cursor="hand2",
        padx=8,
        pady=1,
        command=toggle_web_cards,
    )
    toggle_btn.pack(side="right")

    # Pasek przełączania widoku: Lista (płaska) / Kategorie (zwijane sekcje)
    view_bar = tk.Frame(body, bg="#f5f1e8")
    view_bar.pack(side="top", fill="x", pady=(0, 5))

    list_mode_buttons: dict[str, tk.Button] = {}

    hint_lbl = tk.Label(
        view_bar,
        text=list_hint,
        bg="#f5f1e8",
        fg="#64748b",
        font=("Consolas", 8),
        anchor="e",
    )

    expand_all_btn = tk.Button(
        view_bar,
        text=expand_all_label,
        bg="#e7e0d2",
        fg="#141e30",
        activebackground="#dbd2c0",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        padx=8,
        pady=1,
    )

    list_wrapper = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
    )
    list_wrapper.pack(side="top", fill="both", expand=True)

    list_canvas = tk.Canvas(
        list_wrapper,
        bg="#fffdf9",
        height=115,
        highlightthickness=0,
    )
    list_scrollbar = tk.Scrollbar(
        list_wrapper, orient="vertical", command=list_canvas.yview
    )
    list_inner = tk.Frame(list_canvas, bg="#fffdf9")

    list_inner.bind(
        "<Configure>",
        lambda _e: list_canvas.configure(scrollregion=list_canvas.bbox("all")),
    )
    inner_window = list_canvas.create_window((0, 0), window=list_inner, anchor="nw")
    list_canvas.bind(
        "<Configure>",
        lambda e: list_canvas.itemconfigure(inner_window, width=e.width),
    )
    list_canvas.configure(yscrollcommand=list_scrollbar.set)

    list_canvas.pack(side="left", fill="both", expand=True)
    list_scrollbar.pack(side="right", fill="y")

    def _on_mousewheel(event: tk.Event) -> str | None:
        if not list_canvas.winfo_exists():
            return None
        if list_canvas.yview() == (0.0, 1.0):
            return "break"
        if getattr(event, "num", None) == 4:
            list_canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            list_canvas.yview_scroll(1, "units")
        else:
            delta = getattr(event, "delta", 0)
            if delta > 0:
                list_canvas.yview_scroll(-max(1, int(delta / 120)), "units")
            elif delta < 0:
                list_canvas.yview_scroll(max(1, int(-delta / 120)), "units")
        return "break"

    def _bind_scroll_recursive(widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", _on_mousewheel, add="+")
        widget.bind("<Button-4>", _on_mousewheel, add="+")
        widget.bind("<Button-5>", _on_mousewheel, add="+")
        for child in widget.winfo_children():
            _bind_scroll_recursive(child)

    _bind_scroll_recursive(list_wrapper)

    def _set_surfaces_bg(
        hovered: bool,
        surfaces: tuple[tk.Misc, ...],
        base: str,
        hov: str,
    ) -> None:
        bg_val = hov if hovered else base
        for w in surfaces:
            if w.winfo_exists():
                w.configure(bg=bg_val)

    def _on_surfaces_leave(
        event: tk.Event,
        container: tk.Frame,
        surfaces: tuple[tk.Misc, ...],
        base: str,
        hov: str,
    ) -> None:
        if not container.winfo_exists():
            return
        under = container.winfo_containing(event.x_root, event.y_root)
        if _is_descendant(under, container):
            return
        _set_surfaces_bg(False, surfaces, base, hov)

    def _build_time_row(
        idx: int,
        mod_title: str,
        mod_desc: str,
        target_path: Path,
        exists: bool,
        pad_left: int = 12,
    ) -> None:
        row_bg = "#fffdf9" if idx % 2 == 0 else "#f7f3ea"
        hover_bg = "#efe9dc"

        row = tk.Frame(list_inner, bg=row_bg, padx=0, pady=8)
        row.pack(fill="x")

        inner_row = tk.Frame(row, bg=row_bg)
        inner_row.pack(fill="x", padx=(pad_left, 12))

        run_btn = tk.Button(
            inner_row,
            text=run_btn_label,
            width=10,
            bg="#2b5b44" if exists else "#e2dcd0",
            fg="#ffffff" if exists else "#475569",
            activebackground="#357054",
            activeforeground="#ffffff",
            cursor="hand2" if exists else "arrow",
            font=("TkDefaultFont", 9, "bold" if exists else "normal"),
            command=lambda t=mod_title, p=target_path: handle_run_module(t, p),
        )
        run_btn.pack(side="right", padx=(12, 0), anchor="center")

        info_col = tk.Frame(inner_row, bg=row_bg)
        info_col.pack(side="left", fill="both", expand=True)

        title_line = tk.Frame(info_col, bg=row_bg)
        title_line.pack(fill="x")

        title_lbl = tk.Label(
            title_line,
            text=mod_title,
            bg=row_bg,
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        title_lbl.pack(side="left")

        badge_bg = "#dcfce7" if exists else "#fef3c7"
        badge_fg = "#166534" if exists else "#92400e"
        tk.Label(
            title_line,
            text=ready_badge if exists else missing_badge,
            bg=badge_bg,
            fg=badge_fg,
            font=("Consolas", 7, "bold"),
            padx=5,
            pady=0,
        ).pack(side="left", padx=(8, 0))

        tk.Label(
            title_line,
            text=target_path.name,
            bg="#ece6d8",
            fg="#475569",
            font=("Consolas", 7),
            padx=5,
            pady=0,
        ).pack(side="left", padx=(5, 0))

        desc_lbl = tk.Label(
            info_col,
            text=mod_desc,
            bg=row_bg,
            fg="#334155",
            font=("TkDefaultFont", 8),
            justify="left",
            wraplength=410,
            anchor="nw",
        )
        desc_lbl.pack(fill="x", pady=(4, 0))

        last_wrap = {"w": 410}

        def _sync_wrap(
            event: tk.Event,
            lbl: tk.Label = desc_lbl,
            state: dict[str, int] = last_wrap,
        ) -> None:
            target_w = max(200, event.width - 4)
            if abs(target_w - state["w"]) > 2 and lbl.winfo_exists():
                state["w"] = target_w
                lbl.configure(wraplength=target_w)

        info_col.bind("<Configure>", _sync_wrap)

        row_surfaces = (row, inner_row, info_col, title_line, title_lbl, desc_lbl)
        for surf in row_surfaces:
            surf.bind(
                "<Enter>",
                lambda _e, s=row_surfaces, b=row_bg, h=hover_bg: _set_surfaces_bg(True, s, b, h),
            )
            surf.bind(
                "<Leave>",
                lambda e, c=row, s=row_surfaces, b=row_bg, h=hover_bg: _on_surfaces_leave(e, c, s, b, h),
            )

    def _all_expanded() -> bool:
        return bool(grouped_modules) and all(k in expanded_cats for k, _, _ in grouped_modules)

    def _sync_expand_all_btn() -> None:
        expand_all_btn.configure(
            text=collapse_all_label if _all_expanded() else expand_all_label
        )

    def _refresh_scrollregion(reset_scroll: bool) -> None:
        if not list_canvas.winfo_exists() or not list_inner.winfo_exists():
            return
        list_inner.update_idletasks()
        bbox = list_canvas.bbox("all")
        list_canvas.configure(scrollregion=bbox if bbox else (0, 0, 0, 0))
        if reset_scroll or (bbox and (bbox[3] - bbox[1]) <= list_canvas.winfo_height()):
            list_canvas.yview_moveto(0)

    def _render_time_list(reset_scroll: bool = False) -> None:
        if not list_inner.winfo_exists():
            return
        for child in list_inner.winfo_children():
            child.destroy()

        if list_view_state["mode"] == "flat":
            for idx, (mod_title, mod_desc, target_path, exists) in enumerate(modules):
                _build_time_row(idx, mod_title, mod_desc, target_path, exists, pad_left=12)
                if idx < len(modules) - 1:
                    tk.Frame(list_inner, bg="#e5dec9", height=1).pack(fill="x")
        else:
            for g_idx, (cat_key, cat_label, cat_items) in enumerate(grouped_modules):
                is_open = cat_key in expanded_cats
                ready_cnt = sum(1 for item in cat_items if item[3])
                count_text = (
                    str(ready_cnt) if ready_cnt == len(cat_items) else f"{ready_cnt}/{len(cat_items)}"
                )

                hdr_bg = "#e4dcc9" if is_open else "#ede6d6"
                hdr_hover = "#dbd1ba"
                accent_bg = "#1a4b8c" if is_open else "#c8beaa"

                hdr = tk.Frame(list_inner, bg=hdr_bg, cursor="hand2")
                hdr.pack(fill="x")

                accent_bar = tk.Frame(hdr, bg=accent_bg, width=4, cursor="hand2")
                accent_bar.pack(side="left", fill="y")

                hdr_content = tk.Frame(hdr, bg=hdr_bg, padx=10, pady=5, cursor="hand2")
                hdr_content.pack(side="left", fill="x", expand=True)

                arrow_lbl = tk.Label(
                    hdr_content,
                    text="▼" if is_open else "▶",
                    bg=hdr_bg,
                    fg="#141e30",
                    font=("TkDefaultFont", 8, "bold"),
                    width=2,
                    cursor="hand2",
                )
                arrow_lbl.pack(side="left")

                cat_lbl = tk.Label(
                    hdr_content,
                    text=cat_label,
                    bg=hdr_bg,
                    fg="#141e30",
                    font=("TkDefaultFont", 9, "bold"),
                    anchor="w",
                    cursor="hand2",
                )
                cat_lbl.pack(side="left", padx=(2, 0))

                count_badge = tk.Label(
                    hdr_content,
                    text=count_text,
                    bg="#141e30" if is_open else "#d8cfb9",
                    fg="#ffffff" if is_open else "#334155",
                    font=("Consolas", 8, "bold"),
                    padx=6,
                    pady=0,
                    cursor="hand2",
                )
                count_badge.pack(side="right")

                hdr_surfaces = (hdr, hdr_content, arrow_lbl, cat_lbl)
                for surf in hdr_surfaces:
                    surf.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))
                    surf.bind(
                        "<Enter>",
                        lambda _e, s=hdr_surfaces, b=hdr_bg, h=hdr_hover: _set_surfaces_bg(True, s, b, h),
                    )
                    surf.bind(
                        "<Leave>",
                        lambda e, c=hdr, s=hdr_surfaces, b=hdr_bg, h=hdr_hover: _on_surfaces_leave(e, c, s, b, h),
                    )
                accent_bar.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))
                count_badge.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))

                if is_open:
                    tk.Frame(list_inner, bg="#d6cfc2", height=1).pack(fill="x")
                    for idx, (mod_title, mod_desc, target_path, exists) in enumerate(cat_items):
                        _build_time_row(idx, mod_title, mod_desc, target_path, exists, pad_left=20)
                        if idx < len(cat_items) - 1:
                            tk.Frame(list_inner, bg="#e5dec9", height=1).pack(fill="x")

                if g_idx < len(grouped_modules) - 1:
                    tk.Frame(list_inner, bg="#d6cfc2", height=1).pack(fill="x")

            _sync_expand_all_btn()

        for child in list_inner.winfo_children():
            _bind_scroll_recursive(child)

        _refresh_scrollregion(reset_scroll)

    def toggle_category(cat_key: str) -> None:
        if cat_key in expanded_cats:
            expanded_cats.remove(cat_key)
        else:
            expanded_cats.add(cat_key)
        _render_time_list(reset_scroll=False)

    def toggle_expand_all() -> None:
        if _all_expanded():
            expanded_cats.clear()
        else:
            expanded_cats.update(k for k, _, _ in grouped_modules)
        _render_time_list(reset_scroll=False)

    expand_all_btn.configure(command=toggle_expand_all)

    def select_list_mode(new_mode: str) -> None:
        list_view_state["mode"] = new_mode
        for key, btn in list_mode_buttons.items():
            if key == new_mode:
                btn.configure(bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 8, "bold"))
            else:
                btn.configure(bg="#f2ede2", fg="#141e30", font=("TkDefaultFont", 8))

        if new_mode == "grouped":
            hint_lbl.pack_forget()
            expand_all_btn.pack(side="right")
            _sync_expand_all_btn()
        else:
            expand_all_btn.pack_forget()
            hint_lbl.pack(side="right")

        _render_time_list(reset_scroll=True)

    for v_key, v_label in (("flat", view_list_label), ("grouped", view_cat_label)):
        v_btn = tk.Button(
            view_bar,
            text=v_label,
            bg="#f2ede2",
            fg="#141e30",
            cursor="hand2",
            font=("TkDefaultFont", 8),
            padx=10,
            pady=1,
            command=lambda k=v_key: select_list_mode(k),
        )
        v_btn.pack(side="left", padx=(0, 5))
        list_mode_buttons[v_key] = v_btn

    select_list_mode("flat")

    # --- Pętla animacji i zegara na żywo ---
    def update_clock_and_anim() -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            now = datetime.now().astimezone()
            local_time_var.set(now.strftime("%H:%M:%S"))

            if active_lang == "pl":
                weekday_name = WEEKDAYS_PL[now.weekday()]
                month_name = MONTHS_PL[now.month - 1]
                local_date_var.set(f"{weekday_name}, {now.day} {month_name} {now.year}")
            else:
                weekday_name = WEEKDAYS_EN[now.weekday()]
                month_name = MONTHS_EN[now.month - 1]
                local_date_var.set(f"{weekday_name}, {month_name} {now.day}, {now.year}")

            day_num = now.timetuple().tm_yday
            iso_week = now.isocalendar()[1]
            local_meta_var.set(
                f"{day_of_year_label}: {day_num}  |  {week_label}: {iso_week}  |  {_format_utc_offset(now)}"
            )

            # Aktualizacja wybranej strefy czasowej
            tz_choice = selected_tz_var.get()
            iana_name, fallback_offset = tz_map.get(tz_choice, ("UTC", 0.0))
            zone_dt = _get_zone_now(iana_name, fallback_offset)
            tz_time_var.set(zone_dt.strftime("%H:%M:%S"))
            tz_info_var.set(
                f"{zone_dt.strftime('%Y-%m-%d')}  ({_format_utc_offset(zone_dt)})"
            )

            # Wskazówki zegara analogowego w banerze
            sec_val = now.second + now.microsecond / 1_000_000.0
            min_val = now.minute + sec_val / 60.0
            hour_val = (now.hour % 12) + min_val / 60.0

            ang_sec = math.radians(sec_val * 6.0)
            ang_min = math.radians(min_val * 6.0)
            ang_hour = math.radians(hour_val * 30.0)

            canvas.coords(
                hand_hour,
                cx,
                cy,
                cx + 10.5 * math.sin(ang_hour),
                cy - 10.5 * math.cos(ang_hour),
            )
            canvas.coords(
                hand_min,
                cx,
                cy,
                cx + 15.0 * math.sin(ang_min),
                cy - 15.0 * math.cos(ang_min),
            )
            canvas.coords(
                hand_sec,
                cx,
                cy,
                cx + 17.5 * math.sin(ang_sec),
                cy - 17.5 * math.cos(ang_sec),
            )

            # Animacja orbitalna i łuk Słońca
            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            pulse_r = 40 + 2.6 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )
            canvas.itemconfigure(arc_outer, start=(phase * 42) % 360)
            canvas.itemconfigure(arc_inner, start=(-phase * 56) % 360)

            sun_angle = math.radians(15 + ((phase * 18) % 150))
            sx = 500 + 82 * math.cos(sun_angle)
            sy = 79 - 55 * math.sin(sun_angle)
            canvas.coords(sun_disc, sx - 4, sy - 4, sx + 4, sy + 4)
            canvas.coords(sun_glow, sx - 6.5, sy - 6.5, sx + 6.5, sy + 6.5)

            dot_color = "#22c55e" if math.sin(phase * 1.6) > -0.3 else "#15803d"
            canvas.itemconfigure(status_dot, fill=dot_color)

            if anim_state["chars"] < len(banner_subtitle):
                anim_state["chars"] += 2
                canvas.itemconfigure(
                    subtitle_item, text=banner_subtitle[: anim_state["chars"]]
                )

            win.after(33, update_clock_and_anim)
        except tk.TclError:
            anim_state["running"] = False

    update_clock_and_anim()


def open_time_pl(parent: tk.Misc) -> None:
    """Otwiera okno modułu Czas dla wersji polskiej."""
    _open_time_window(
        parent=parent,
        lang="pl",
        title=f"{SHORT_NAME} {APP_VERSION} — Czas i strefy czasowe",
        banner_title="MODUŁ CZASU KAJOTTE STUDIO",
        banner_subtitle="Zegar, strefy czasowe, pozycja Słońca i odliczanie do wyłączenia",
        badge_status="CZAS • ZEGAR, STREFY I HARMONOGRAM",
        local_time_heading="CZAS LOKALNY SYSTEMU",
        day_of_year_label="Dzień roku",
        week_label="Tydzień",
        tz_heading="STREFY CZASOWE ŚWIATA",
        shutdown_heading="Odliczanie do wyłączenia urządzenia (SDC)",
        shutdown_note="Działa bez procesów w tle — zamknięcie tego okna natychmiast przerywa odliczanie.",
        hours_label="Godz:",
        mins_label="Min:",
        start_btn_label="Start",
        cancel_btn_label="Anuluj",
        countdown_idle_text="Nieaktywne",
        countdown_active_prefix="Wyłączenie za",
        countdown_cancelled_msg="Anulowano odliczanie do wyłączenia urządzenia.",
        countdown_invalid_msg="Podaj poprawny czas odliczania (większy od 0).",
        shutdown_error_prefix="Nie udało się wyłączyć urządzenia",
        sun_badge="ASTRONOMIA I FOTOGRAFIA",
        sun_title="Kalkulator wschodu i zachodu Słońca",
        sun_desc="Dokładne godziny wschodu, zachodu, zmierzchu cywilnego i złotej godziny online.",
        sun_url=SUN_CALC_URL_PL,
        open_web_label="Otwórz",
        copy_web_label="Kopiuj",
        hide_web_label="Ukryj online",
        show_web_label="Pokaż online",
        list_heading="Lokalne narzędzia czasu (Python):",
        list_hint="folder: time_tools",
        view_list_label="Lista",
        view_cat_label="Kategorie",
        expand_all_label="Rozwiń wszystkie",
        collapse_all_label="Zwiń wszystkie",
        categories=TIME_CATEGORIES_PL,
        auto_desc="Dodatkowy moduł czasu wykryty automatycznie w katalogu time_tools/",
        ready_badge="GOTOWY",
        missing_badge="BRAK PLIKU",
        run_btn_label="Uruchom",
        close_btn_label="Zamknij",
        opened_web_prefix="Otwarto w przeglądarce",
        copied_web_prefix="Skopiowano adres",
        launched_mod_prefix="Uruchomiono moduł",
        missing_mod_prefix="Nie znaleziono pliku modułu",
        error_prefix="Błąd",
    )


def open_time_en(parent: tk.Misc) -> None:
    """Opens the Time & Timezones module window for the English version."""
    _open_time_window(
        parent=parent,
        lang="en",
        title=f"{SHORT_NAME} {APP_VERSION} — Time & Timezones",
        banner_title="KAJOTTE STUDIO TIME MODULE",
        banner_subtitle="Live clock, world timezones, solar calculator, and shutdown timer",
        badge_status="TIME • CLOCK, ZONES & TIMER",
        local_time_heading="LOCAL SYSTEM TIME",
        day_of_year_label="Day of year",
        week_label="Week",
        tz_heading="WORLD TIME ZONES",
        shutdown_heading="Device Shutdown Countdown (SDC)",
        shutdown_note="Runs with zero background processes — closing this window cancels the countdown.",
        hours_label="Hrs:",
        mins_label="Min:",
        start_btn_label="Start",
        cancel_btn_label="Cancel",
        countdown_idle_text="Inactive",
        countdown_active_prefix="Shutdown in",
        countdown_cancelled_msg="Device shutdown countdown cancelled.",
        countdown_invalid_msg="Enter a valid countdown duration (greater than 0).",
        shutdown_error_prefix="Failed to shut down the device",
        sun_badge="ASTRONOMY & PHOTOGRAPHY",
        sun_title="Sunrise & Sunset Calculator",
        sun_desc="Accurate sunrise, sunset, civil twilight, and golden hour times online.",
        sun_url=SUN_CALC_URL_EN,
        open_web_label="Open",
        copy_web_label="Copy",
        hide_web_label="Hide online",
        show_web_label="Show online",
        list_heading="Local Python time utilities:",
        list_hint="folder: time_tools",
        view_list_label="List",
        view_cat_label="Categories",
        expand_all_label="Expand all",
        collapse_all_label="Collapse all",
        categories=TIME_CATEGORIES_EN,
        auto_desc="Additional time utility auto-detected in time_tools/ directory",
        ready_badge="READY",
        missing_badge="MISSING FILE",
        run_btn_label="Run",
        close_btn_label="Close",
        opened_web_prefix="Opened in browser",
        copied_web_prefix="Copied URL",
        launched_mod_prefix="Launched module",
        missing_mod_prefix="Module file not found",
        error_prefix="Error",
    )