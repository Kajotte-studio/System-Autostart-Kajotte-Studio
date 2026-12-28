#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł czasu (katalog time_tools/): Licznik dni i różnic dat
Time Module (time_tools/): Day and Date Difference Counter (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import os
from pathlib import Path
import sys

# Zapobieganie przesłanianiu standardowego modułu 'calendar' przez time_tools/calendar.py
_SCRIPT_DIR_STR = str(Path(__file__).resolve().parent)
sys.path = [_p for _p in sys.path if os.path.abspath(_p or ".") != _SCRIPT_DIR_STR]

import calendar  # noqa: E402
import _strptime  # noqa: E402,F401 - ładuje parser dat przed ewentualnymi zmianami sys.path
from datetime import date, datetime, timedelta  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import subprocess  # noqa: E402 nosec B404
import tkinter as tk  # noqa: E402
from tkinter import messagebox, ttk  # noqa: E402

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
DATA_DIR = BASE_DIR / "data" / "time_tools"
COUNTERS_FILE = DATA_DIR / "day_counters.json"
SAKS_CONFIG_FILE = BASE_DIR / "data" / "config" / "saks_config.json"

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


WEEKDAYS_PL = (
    "poniedziałek",
    "wtorek",
    "środa",
    "czwartek",
    "piątek",
    "sobota",
    "niedziela",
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


def _parse_date_input(raw: str) -> date:
    """Parsuje datę w formacie RRRR-MM-DD lub DD.MM.RRRR."""
    cleaned = raw.strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    raise ValueError(cleaned)


def _calendar_ymd_diff(d1: date, d2: date) -> tuple[int, int, int]:
    """Oblicza dokładną różnicę kalendarzową (lata, miesiące, dni) między d1 a d2."""
    start, end = (d1, d2) if d1 <= d2 else (d2, d1)

    total_months = (end.year - start.year) * 12 + (end.month - start.month)
    while total_months > 0:
        y_cand = start.year + (start.month - 1 + total_months) // 12
        m_cand = (start.month - 1 + total_months) % 12 + 1
        d_cand = min(start.day, calendar.monthrange(y_cand, m_cand)[1])
        anchor = date(y_cand, m_cand, d_cand)
        if anchor <= end:
            years, months = divmod(total_months, 12)
            return years, months, (end - anchor).days
        total_months -= 1

    return 0, 0, (end - start).days


def _count_workdays_and_weekends(d1: date, d2: date, inclusive: bool = False) -> tuple[int, int]:
    """Zlicza dni robocze (pn-pt) oraz weekendowe (sob-nd) w przedziale dat w czasie O(1)."""
    start, end = (d1, d2) if d1 <= d2 else (d2, d1)
    total_days = (end - start).days + (1 if inclusive else 0)
    if total_days <= 0:
        return 0, 0

    full_weeks, rem_days = divmod(total_days, 7)
    workdays = full_weeks * 5
    weekends = full_weeks * 2

    start_wd = start.weekday()
    for offset in range(rem_days):
        if (start_wd + offset) % 7 < 5:
            workdays += 1
        else:
            weekends += 1

    return workdays, weekends


def _load_saks_install_date() -> date | None:
    """Próbuje odczytać datę konfiguracji systemu SAKS z pliku saks_config.json."""
    if not SAKS_CONFIG_FILE.is_file():
        return None
    try:
        data = json.loads(SAKS_CONFIG_FILE.read_text(encoding="utf-8"))
        raw = str(data.get("created_at", ""))[:10]
        if len(raw) == 10:
            return datetime.strptime(raw, "%Y-%m-%d").date()
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    return None


def _load_saved_counters() -> list[dict]:
    """Wczytuje zapisane liczniki dat z pliku JSON."""
    if not COUNTERS_FILE.is_file():
        return []
    try:
        data = json.loads(COUNTERS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    except (OSError, json.JSONDecodeError):
        pass
    return []


def _save_counters(items: list[dict]) -> None:
    """Zapisuje listę ulubionych liczników atomowo do JSON."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_file = COUNTERS_FILE.with_suffix(".tmp")
    tmp_file.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_file.replace(COUNTERS_FILE)


class SaksDayCounterApp:
    """Interfejs graficzny modułu Licznik dni i różnic dat dla SAKS Beta."""

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.resizable(False, False)
        if not self.is_standalone:
            self.win.transient(parent)
        self.win.configure(bg="#f5f1e8")

        self.width = 760
        self.height = 670
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.anim_phase = 0.0
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        today_str = date.today().strftime("%Y-%m-%d")
        self.start_date_var = tk.StringVar(value=f"{date.today().year}-01-01")
        self.end_mode_var = tk.StringVar(value="today")  # 'today' lub 'custom'
        self.end_date_var = tk.StringVar(value=today_str)
        self.inclusive_var = tk.BooleanVar(value=False)

        self.shift_base_var = tk.StringVar(value=today_str)
        self.shift_days_var = tk.StringVar(value="30")
        self.shift_result_var = tk.StringVar(value="")

        self.label_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="")

        self.saved_counters: list[dict] = _load_saved_counters()
        self.last_summary_text = ""

        self._build_ui()
        self._refresh_saved_table()
        self._calculate_diff()
        self._calculate_shift()
        self._animate_and_tick()

    def t(self, pl_text: str, en_text: str) -> str:
        return pl_text if self.lang == "pl" else en_text

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        for child in self.win.winfo_children():
            child.destroy()
        self._build_ui()
        if self.end_mode_var.get() == "today":
            self.ent_end.configure(state="disabled")
        else:
            self.ent_end.configure(state="normal")
        self._refresh_saved_table()
        self._calculate_diff()
        self._calculate_shift()
        self.status_var.set(
            self.t("Zmieniono język na polski.", "Language switched to English.")
        )

    def close_window(self) -> None:
        self.running = False
        self.win.destroy()

    def _build_ui(self) -> None:
        self.win.title(
            self.t(
                "SAKS Beta — Licznik dni i różnic dat",
                "SAKS Beta — Day Counter & Date Calculator",
            )
        )

        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=82,
            bg="#141e30",
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.create_line(0, 80, self.width, 80, fill="#e09f3e", width=2)

        cx, cy = 46, 41
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 26, cy - 26, cx + 26, cy + 26, outline="#38bdf8", width=2
        )
        self.hero_canvas.create_oval(
            cx - 19, cy - 19, cx + 19, cy + 19, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero_canvas.create_text(
            cx, cy, text="DAYS", fill="#f8fafc", font=("Consolas", 8, "bold")
        )

        self.hero_canvas.create_text(
            88, 25,
            text=self.t(
                "LICZNIK DNI — ODLICZANIE OD DATY I KALKULATOR TERMINÓW",
                "DAY COUNTER — DATE COUNTDOWN & DIFFERENCE CALCULATOR",
            ),
            anchor="w", fill="#f8fafc", font=("TkDefaultFont", 12, "bold"),
        )
        self.hero_canvas.create_text(
            88, 51,
            text=self.t(
                "Oblicz dni od wybranej daty do dziś lub między dowolnymi dwiema datami (zapis ulubionych dat w JSON)",
                "Count days from any date to today or between two dates (with saved favorite dates in JSON)",
            ),
            anchor="w", fill="#cbd5e1", font=("TkDefaultFont", 9),
        )

        # --- Dolny pasek statusu ---
        bottom_bar = tk.Frame(self.win, bg="#f5f1e8", padx=16, pady=7)
        bottom_bar.pack(side="bottom", fill="x")

        tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            bg="#f5f1e8",
            fg="#166534",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        tk.Button(
            bottom_bar,
            text=self.t("Zamknij", "Close"),
            width=14,
            bg="#e7e0d2",
            font=("TkDefaultFont", 9),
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
            cursor="hand2",
            command=self._toggle_language,
        ).pack(side="right", padx=(0, 8))

        # --- Główna zawartość ---
        main = tk.Frame(self.win, bg="#f5f1e8", padx=16, pady=10)
        main.pack(fill="both", expand=True)

        # KARTA 1: Odliczanie dni między datami
        calc_card = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        calc_card.pack(fill="x", pady=(0, 8))

        # Wiersz daty początkowej
        row_start = tk.Frame(calc_card, bg="#fffdf9")
        row_start.pack(fill="x", pady=(0, 6))

        tk.Label(
            row_start,
            text=self.t("Data początkowa:", "Start date:"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            width=17,
            anchor="w",
        ).pack(side="left")

        ent_start = tk.Entry(
            row_start,
            textvariable=self.start_date_var,
            width=13,
            bg="#f8f5ee",
            font=("Consolas", 10, "bold"),
        )
        ent_start.pack(side="left", padx=(0, 8))
        ent_start.bind("<Return>", lambda _e: self._calculate_diff())

        tk.Button(
            row_start,
            text=self.t("Dziś", "Today"),
            bg="#efe9dc",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda: self._set_start_date(date.today()),
        ).pack(side="left", padx=2)

        tk.Button(
            row_start,
            text=self.t("1 stycznia", "Jan 1"),
            bg="#efe9dc",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda: self._set_start_date(date(date.today().year, 1, 1)),
        ).pack(side="left", padx=2)

        saks_date = _load_saks_install_date()
        if saks_date is not None:
            tk.Button(
                row_start,
                text=self.t("Start SAKS", "SAKS Setup"),
                bg="#e8eef7",
                fg="#1a4b8c",
                font=("TkDefaultFont", 8, "bold"),
                cursor="hand2",
                command=lambda d=saks_date: self._set_start_date(d),
            ).pack(side="left", padx=2)

        tk.Label(
            row_start,
            text="(RRRR-MM-DD)",
            bg="#fffdf9",
            fg="#64748b",
            font=("Consolas", 8),
        ).pack(side="right")

        # Wiersz daty końcowej
        row_end = tk.Frame(calc_card, bg="#fffdf9")
        row_end.pack(fill="x", pady=(0, 6))

        tk.Label(
            row_end,
            text=self.t("Data końcowa:", "End date:"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            width=17,
            anchor="w",
        ).pack(side="left")

        tk.Radiobutton(
            row_end,
            text=self.t("Do dzisiaj (na żywo)", "To today (live)"),
            variable=self.end_mode_var,
            value="today",
            bg="#fffdf9",
            font=("TkDefaultFont", 9),
            command=self._on_end_mode_change,
        ).pack(side="left", padx=(0, 10))

        tk.Radiobutton(
            row_end,
            text=self.t("Konkretna data:", "Specific date:"),
            variable=self.end_mode_var,
            value="custom",
            bg="#fffdf9",
            font=("TkDefaultFont", 9),
            command=self._on_end_mode_change,
        ).pack(side="left", padx=(0, 4))

        self.ent_end = tk.Entry(
            row_end,
            textvariable=self.end_date_var,
            width=13,
            bg="#f8f5ee",
            font=("Consolas", 10, "bold"),
            state="disabled",
        )
        self.ent_end.pack(side="left", padx=(0, 8))
        self.ent_end.bind("<Return>", lambda _e: self._calculate_diff())

        # Wiersz opcji i przycisków akcji
        row_opts = tk.Frame(calc_card, bg="#fffdf9")
        row_opts.pack(fill="x", pady=(0, 8))

        tk.Checkbutton(
            row_opts,
            text=self.t("Wlicz dzień końcowy (+1 dzień)", "Include end date (+1 day)"),
            variable=self.inclusive_var,
            bg="#fffdf9",
            font=("TkDefaultFont", 8),
            command=self._calculate_diff,
        ).pack(side="left")

        tk.Button(
            row_opts,
            text=self.t("Kopiuj wynik", "Copy result"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._copy_result,
        ).pack(side="right", padx=(4, 0))

        tk.Button(
            row_opts,
            text=self.t("Zamień daty", "Swap dates"),
            bg="#efe9dc",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._swap_dates,
        ).pack(side="right", padx=4)

        tk.Button(
            row_opts,
            text=self.t("Oblicz", "Calculate"),
            width=11,
            bg="#1a4b8c",
            fg="#ffffff",
            activebackground="#235ea8",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 9, "bold"),
            cursor="hand2",
            command=self._calculate_diff,
        ).pack(side="right", padx=4)

        # Panel wyniku głównego
        res_box = tk.Frame(
            calc_card,
            bg="#f8f5ee",
            highlightbackground="#e2dcd0",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        res_box.pack(fill="x")

        self.big_days_lbl = tk.Label(
            res_box,
            text="0 dni",
            bg="#f8f5ee",
            fg="#141e30",
            font=("Consolas", 18, "bold"),
            anchor="w",
        )
        self.big_days_lbl.pack(fill="x")

        self.direction_lbl = tk.Label(
            res_box,
            text="",
            bg="#f8f5ee",
            fg="#1a4b8c",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        self.direction_lbl.pack(fill="x", pady=(0, 4))

        self.details_lbl = tk.Label(
            res_box,
            text="",
            bg="#f8f5ee",
            fg="#334155",
            font=("Consolas", 9),
            justify="left",
            anchor="w",
        )
        self.details_lbl.pack(fill="x")

        # KARTA 2: Przesunięcie daty (+/- dni)
        shift_card = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        shift_card.pack(fill="x", pady=(0, 8))

        tk.Label(
            shift_card,
            text=self.t("PRZESUNIĘCIE DATY (+/- DNI):", "DATE SHIFT (+/- DAYS):"),
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        shift_row = tk.Frame(shift_card, bg="#fffdf9")
        shift_row.pack(fill="x")

        tk.Label(
            shift_row, text=self.t("Od daty:", "From:"), bg="#fffdf9", font=("TkDefaultFont", 8)
        ).pack(side="left")
        ent_sbase = tk.Entry(
            shift_row, textvariable=self.shift_base_var, width=12, bg="#f8f5ee", font=("Consolas", 9)
        )
        ent_sbase.pack(side="left", padx=(4, 8))
        ent_sbase.bind("<Return>", lambda _e: self._calculate_shift())

        tk.Label(
            shift_row, text=self.t("Dodaj/odejmij dni:", "Add/sub days:"), bg="#fffdf9", font=("TkDefaultFont", 8)
        ).pack(side="left")
        ent_sdays = tk.Entry(
            shift_row, textvariable=self.shift_days_var, width=7, bg="#f8f5ee", font=("Consolas", 9)
        )
        ent_sdays.pack(side="left", padx=(4, 6))
        ent_sdays.bind("<Return>", lambda _e: self._calculate_shift())

        for delta in (-30, 7, 30, 100, 365):
            sign = "+" if delta > 0 else ""
            tk.Button(
                shift_row,
                text=f"{sign}{delta}",
                bg="#efe9dc",
                font=("Consolas", 8),
                cursor="hand2",
                command=lambda d=delta: self._quick_shift(d),
            ).pack(side="left", padx=2)

        tk.Button(
            shift_row,
            text=self.t("Przelicz", "Compute"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self._calculate_shift,
        ).pack(side="right")

        tk.Label(
            shift_card,
            textvariable=self.shift_result_var,
            bg="#fffdf9",
            fg="#166534",
            font=("Consolas", 9, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(5, 0))

        # KARTA 3: Zapisane liczniki / Ulubione daty
        fav_card = tk.Frame(
            main,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        fav_card.pack(fill="both", expand=True)

        fav_top = tk.Frame(fav_card, bg="#fffdf9")
        fav_top.pack(fill="x", pady=(0, 6))

        tk.Label(
            fav_top,
            text=self.t("ZAPISANE DATY I LICZNIKI:", "SAVED DATES & COUNTERS:"),
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
        ).pack(side="left", padx=(0, 8))

        tk.Entry(
            fav_top,
            textvariable=self.label_var,
            width=26,
            bg="#f8f5ee",
            font=("TkDefaultFont", 9),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))

        tk.Button(
            fav_top,
            text=self.t("Zapisz bieżący", "Save current"),
            bg="#b45309",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self._save_current_counter,
        ).pack(side="left", padx=(0, 4))

        tk.Button(
            fav_top,
            text=self.t("Usuń zaznaczony", "Delete selected"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._delete_selected_counter,
        ).pack(side="left")

        table_wrap = tk.Frame(fav_card, bg="#fffdf9")
        table_wrap.pack(fill="both", expand=True)

        style = ttk.Style()
        style.configure("SaksDays.Treeview", rowheight=22, font=("TkDefaultFont", 9))
        style.configure("SaksDays.Treeview.Heading", font=("TkDefaultFont", 8, "bold"))

        self.tree = ttk.Treeview(
            table_wrap,
            columns=("label", "start", "end", "days"),
            show="headings",
            style="SaksDays.Treeview",
            selectmode="browse",
        )
        self.tree.heading("label", text=self.t("Nazwa / opis", "Label"))
        self.tree.heading("start", text=self.t("Od daty", "Start"))
        self.tree.heading("end", text=self.t("Do daty", "Target"))
        self.tree.heading("days", text=self.t("Liczba dni", "Days"))

        self.tree.column("label", width=250, anchor="w")
        self.tree.column("start", width=110, anchor="center")
        self.tree.column("end", width=130, anchor="center")
        self.tree.column("days", width=160, anchor="w")

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self._load_selected_counter)

    def _set_start_date(self, target_date: date) -> None:
        self.start_date_var.set(target_date.strftime("%Y-%m-%d"))
        self._calculate_diff()

    def _on_end_mode_change(self) -> None:
        if self.end_mode_var.get() == "today":
            self.end_date_var.set(date.today().strftime("%Y-%m-%d"))
            self.ent_end.configure(state="disabled")
        else:
            self.ent_end.configure(state="normal")
        self._calculate_diff()

    def _swap_dates(self) -> None:
        s_val = self.start_date_var.get().strip()
        if self.end_mode_var.get() == "today":
            self.end_mode_var.set("custom")
            self.ent_end.configure(state="normal")
            e_val = date.today().strftime("%Y-%m-%d")
        else:
            e_val = self.end_date_var.get().strip()
        self.start_date_var.set(e_val)
        self.end_date_var.set(s_val)
        self._calculate_diff()

    def _calculate_diff(self) -> None:
        try:
            d1 = _parse_date_input(self.start_date_var.get())
        except ValueError:
            self.big_days_lbl.configure(text=self.t("Błędna data początkowa", "Invalid start date"), fg="#991b1b")
            self.direction_lbl.configure(text="")
            self.details_lbl.configure(text=self.t("Użyj formatu RRRR-MM-DD (np. 2026-01-01).", "Use YYYY-MM-DD format (e.g. 2026-01-01)."))
            return

        if self.end_mode_var.get() == "today":
            d2 = date.today()
            self.end_date_var.set(d2.strftime("%Y-%m-%d"))
        else:
            try:
                d2 = _parse_date_input(self.end_date_var.get())
            except ValueError:
                self.big_days_lbl.configure(text=self.t("Błędna data końcowa", "Invalid end date"), fg="#991b1b")
                self.direction_lbl.configure(text="")
                self.details_lbl.configure(text=self.t("Użyj formatu RRRR-MM-DD.", "Use YYYY-MM-DD format."))
                return

        inclusive = self.inclusive_var.get()
        raw_diff = (d2 - d1).days
        abs_days = abs(raw_diff) + (1 if inclusive else 0)

        if raw_diff > 0:
            dir_text = self.t(
                f"Od {d1:%Y-%m-%d} do {d2:%Y-%m-%d} minęło:",
                f"Elapsed from {d1:%Y-%m-%d} to {d2:%Y-%m-%d}:",
            )
            color = "#166534"
        elif raw_diff < 0:
            dir_text = self.t(
                f"Do daty {d1:%Y-%m-%d} (od {d2:%Y-%m-%d}) pozostało:",
                f"Remaining until {d1:%Y-%m-%d} (from {d2:%Y-%m-%d}):",
            )
            color = "#1a4b8c"
        else:
            dir_text = self.t(
                f"Obie daty są takie same ({d1:%Y-%m-%d}).",
                f"Both dates are the same ({d1:%Y-%m-%d}).",
            )
            color = "#b45309"

        y_diff, m_diff, d_diff = _calendar_ymd_diff(d1, d2)
        weeks, rem_days = divmod(abs_days, 7)
        workdays, weekends = _count_workdays_and_weekends(d1, d2, inclusive=inclusive)
        hours = abs_days * 24
        minutes = hours * 60

        day_word = self.t("dzień" if abs_days == 1 else "dni", "day" if abs_days == 1 else "days")
        self.big_days_lbl.configure(text=f"{abs_days:,} {day_word}".replace(",", " "), fg=color)
        self.direction_lbl.configure(text=dir_text, fg=color)

        details = self.t(
            f"Kalendarzowo: {y_diff} lat, {m_diff} mies., {d_diff} dni  |  Tygodnie: {weeks} tyg. + {rem_days} dni\n"
            f"Dni robocze (pn–pt): {workdays}  |  Weekendy (sob–nd): {weekends}  |  Godziny: {hours:,} h ({minutes:,} min)",
            f"Calendar: {y_diff} yrs, {m_diff} mos, {d_diff} days  |  Weeks: {weeks} wks + {rem_days} days\n"
            f"Workdays (Mon–Fri): {workdays}  |  Weekends (Sat–Sun): {weekends}  |  Hours: {hours:,} h ({minutes:,} min)",
        ).replace(",", " ")
        self.details_lbl.configure(text=details)
        self.last_summary_text = f"{dir_text} {abs_days} {day_word} ({y_diff}y {m_diff}m {d_diff}d)"

    def _quick_shift(self, delta: int) -> None:
        self.shift_days_var.set(str(delta))
        self._calculate_shift()

    def _calculate_shift(self) -> None:
        try:
            base_d = _parse_date_input(self.shift_base_var.get())
            delta = int(self.shift_days_var.get().strip())
        except ValueError:
            self.shift_result_var.set(self.t("Podaj poprawną datę (RRRR-MM-DD) i liczbę całkowitą dni.", "Enter a valid date (YYYY-MM-DD) and integer days."))
            return

        res_date = base_d + timedelta(days=delta)
        wd_name = (WEEKDAYS_PL if self.lang == "pl" else WEEKDAYS_EN)[res_date.weekday()]
        day_of_year = res_date.timetuple().tm_yday
        iso_week = res_date.isocalendar()[1]
        self.shift_result_var.set(
            self.t(
                f"Wynik: {res_date:%Y-%m-%d} ({wd_name})  •  Dzień roku: {day_of_year}  •  Tydzień ISO: {iso_week}",
                f"Result: {res_date:%Y-%m-%d} ({wd_name})  •  Day of year: {day_of_year}  •  ISO week: {iso_week}",
            )
        )

    def _copy_result(self) -> None:
        if not self.last_summary_text:
            return
        self.win.clipboard_clear()
        self.win.clipboard_append(self.last_summary_text)
        self.win.update()
        self.status_var.set(self.t("Skopiowano wynik do schowka.", "Result copied to clipboard."))

    def _save_current_counter(self) -> None:
        try:
            d1 = _parse_date_input(self.start_date_var.get())
        except ValueError:
            self.status_var.set(self.t("Popraw datę początkową przed zapisem.", "Fix start date before saving."))
            return

        mode = self.end_mode_var.get()
        end_val = "today" if mode == "today" else self.end_date_var.get().strip()
        if mode != "today":
            try:
                end_val = _parse_date_input(end_val).strftime("%Y-%m-%d")
            except ValueError:
                self.status_var.set(self.t("Popraw datę końcową przed zapisem.", "Fix end date before saving."))
                return

        label = self.label_var.get().strip() or self.t(f"Licznik od {d1:%Y-%m-%d}", f"Counter from {d1:%Y-%m-%d}")
        entry = {
            "label": label,
            "start": d1.strftime("%Y-%m-%d"),
            "end": end_val,
            "inclusive": bool(self.inclusive_var.get()),
        }
        self.saved_counters.append(entry)
        _save_counters(self.saved_counters)
        self.label_var.set("")
        self._refresh_saved_table()
        self.status_var.set(self.t(f"Zapisano licznik: {label}", f"Saved counter: {label}"))

    def _delete_selected_counter(self) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.saved_counters):
            removed = self.saved_counters.pop(idx)
            _save_counters(self.saved_counters)
            self._refresh_saved_table()
            self.status_var.set(self.t(f"Usunięto: {removed.get('label', '')}", f"Deleted: {removed.get('label', '')}"))

    def _load_selected_counter(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.saved_counters):
            item = self.saved_counters[idx]
            self.start_date_var.set(item.get("start", date.today().strftime("%Y-%m-%d")))
            end_val = item.get("end", "today")
            if end_val == "today":
                self.end_mode_var.set("today")
                self.ent_end.configure(state="disabled")
            else:
                self.end_mode_var.set("custom")
                self.ent_end.configure(state="normal")
                self.end_date_var.set(end_val)
            self.inclusive_var.set(bool(item.get("inclusive", False)))
            self._calculate_diff()
            self.status_var.set(self.t(f"Wczytano: {item.get('label', '')}", f"Loaded: {item.get('label', '')}"))

    def _refresh_saved_table(self) -> None:
        for row_id in self.tree.get_children():
            self.tree.delete(row_id)

        today = date.today()
        for idx, item in enumerate(self.saved_counters):
            try:
                d1 = _parse_date_input(str(item.get("start", "")))
                end_raw = str(item.get("end", "today"))
                d2 = today if end_raw == "today" else _parse_date_input(end_raw)
                inc = bool(item.get("inclusive", False))
                diff = (d2 - d1).days
                abs_d = abs(diff) + (1 if inc else 0)
                if diff > 0:
                    days_txt = self.t(f"minęło {abs_d} dni", f"{abs_d} days elapsed")
                elif diff < 0:
                    days_txt = self.t(f"za {abs_d} dni", f"in {abs_d} days")
                else:
                    days_txt = self.t("DZISIAJ", "TODAY")
                end_disp = self.t("Dziś (na żywo)", "Today (live)") if end_raw == "today" else end_raw
            except ValueError:
                end_disp = "?"
                days_txt = "?"

            self.tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(item.get("label", ""), item.get("start", ""), end_disp, days_txt),
            )

    def _animate_and_tick(self) -> None:
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return
            self.anim_phase += 0.08
            r = 25.0 + 1.8 * math.sin(self.anim_phase)
            self.hero_canvas.coords(self.banner_ring, 46 - r, 41 - r, 46 + r, 41 + r)
            self.win.after(60, self._animate_and_tick)
        except tk.TclError:
            self.running = False


def open_day_counter_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera moduł Licznik dni i różnic dat w wersji polskiej."""
    app = SaksDayCounterApp(parent, lang="pl")
    if parent is None:
        app.win.mainloop()


def open_day_counter_en(parent: tk.Misc | None = None) -> None:
    """Opens the Day Counter & Date Calculator module in English."""
    app = SaksDayCounterApp(parent, lang="en")
    if parent is None:
        app.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    app = SaksDayCounterApp(parent=None, lang=lang)
    app.win.mainloop()


if __name__ == "__main__":
    main()