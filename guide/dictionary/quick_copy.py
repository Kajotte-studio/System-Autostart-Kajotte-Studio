#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł słownika: Szybkie kopiowanie słów (PL / EN)
Dictionary Module: Quick Word Copy (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import json
import math
import os
from pathlib import Path
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

MODULE_TITLE_PL = "Szybkie kopiowanie słów (PL / EN)"
MODULE_TITLE_EN = "Quick Word Copy (PL / EN)"
MODULE_DESC_PL = "Kopiowanie pojedynczych słów (miesiące, dni, liczby, IT i inne) do schowka po polsku lub angielsku."
MODULE_DESC_EN = "Copy individual Polish or English words (months, weekdays, numbers, IT, and more) to the clipboard."

SCRIPT_DIR = Path(__file__).resolve().parent
if (SCRIPT_DIR.parent.parent / "login.py").exists():
    BASE_DIR = SCRIPT_DIR.parent.parent
elif (SCRIPT_DIR.parent / "login.py").exists():
    BASE_DIR = SCRIPT_DIR.parent
else:
    BASE_DIR = SCRIPT_DIR

SAVE_DIR = BASE_DIR / "data" / "guide"
CUSTOM_WORDS_PATH = SAVE_DIR / "custom_quick_copy.json"

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login_candidates = (
            SCRIPT_DIR / "login.py",
            SCRIPT_DIR.parent / "login.py",
            SCRIPT_DIR.parent.parent / "login.py",
        )
        _login = next((p for p in _login_candidates if p.exists()), None)

        if _login is not None:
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


def _apply_case(text: str, mode: str) -> str:
    """Przekształca wielkość liter przed wyświetleniem i skopiowaniem."""
    if mode == "lower":
        return text.lower()
    if mode == "upper":
        return text.upper()
    if mode == "title":
        return text[:1].upper() + text[1:].lower() if text else ""
    return text


CATEGORIES: list[dict[str, str]] = [
    {"id": "all", "pl": "Wszystkie działy", "en": "All categories"},
    {"id": "months", "pl": "Miesiące", "en": "Months"},
    {"id": "weekdays", "pl": "Dni tygodnia", "en": "Weekdays"},
    {"id": "time", "pl": "Pory roku i czas", "en": "Seasons & time"},
    {"id": "numbers", "pl": "Liczebniki", "en": "Numbers"},
    {"id": "colors", "pl": "Kierunki i kolory", "en": "Directions & colors"},
    {"id": "general", "pl": "Słownik ogólny", "en": "General vocabulary"},
    {"id": "it", "pl": "IT, kod i sieć", "en": "IT, coding & web"},
    {"id": "verbs", "pl": "Czasowniki niereg.", "en": "Irregular verbs"},
    {"id": "custom", "pl": "Własne słowa", "en": "Custom words"},
]

CASE_MODES: list[tuple[str, str, str]] = [
    ("orig", "Jak w bazie", "As listed"),
    ("lower", "małe litery", "lowercase"),
    ("title", "Pierwsza wielka", "Capitalized"),
    ("upper", "WIELKIE LITERY", "UPPERCASE"),
]

MONTHS_DATA: list[tuple[int, str, str, str, str]] = [
    (1, "styczeń", "stycznia", "January", "Jan."),
    (2, "luty", "lutego", "February", "Feb."),
    (3, "marzec", "marca", "March", "Mar."),
    (4, "kwiecień", "kwietnia", "April", "Apr."),
    (5, "maj", "maja", "May", "May"),
    (6, "czerwiec", "czerwca", "June", "Jun."),
    (7, "lipiec", "lipca", "July", "Jul."),
    (8, "sierpień", "sierpnia", "August", "Aug."),
    (9, "wrzesień", "września", "September", "Sep."),
    (10, "październik", "października", "October", "Oct."),
    (11, "listopad", "listopada", "November", "Nov."),
    (12, "grudzień", "grudnia", "December", "Dec."),
]

WEEKDAYS_DATA: list[tuple[int, str, str, str]] = [
    (1, "poniedziałek", "Monday", "Mon."),
    (2, "wtorek", "Tuesday", "Tue."),
    (3, "środa", "Wednesday", "Wed."),
    (4, "czwartek", "Thursday", "Thu."),
    (5, "piątek", "Friday", "Fri."),
    (6, "sobota", "Saturday", "Sat."),
    (7, "niedziela", "Sunday", "Sun."),
]


def _build_builtin_words() -> list[dict[str, Any]]:
    """Buduje bazę pojedynczych słów i krótkich form do szybkiego kopiowania."""
    items: list[dict[str, Any]] = []

    # 1. Miesiące (mianownik + dopełniacz PL, pełna nazwa + skrót EN)
    for num, pl_nom, pl_gen, en_full, en_abbr in MONTHS_DATA:
        en_forms = [en_full] if en_abbr == en_full else [en_full, en_abbr]
        items.append(
            {
                "cat": "months",
                "badge": f"{num:02d}",
                "pl": [pl_nom, pl_gen],
                "en": en_forms,
            }
        )

    # 2. Dni tygodnia
    for num, pl_day, en_day, en_abbr in WEEKDAYS_DATA:
        items.append(
            {
                "cat": "weekdays",
                "badge": f"D{num}",
                "pl": [pl_day],
                "en": [en_day, en_abbr],
            }
        )

    # 3. Pory roku i określenia czasu
    time_pairs: list[tuple[list[str], list[str]]] = [
        (["wiosna"], ["spring"]),
        (["lato"], ["summer"]),
        (["jesień"], ["autumn", "fall"]),
        (["zima"], ["winter"]),
        (["dzisiaj", "dziś"], ["today"]),
        (["jutro"], ["tomorrow"]),
        (["wczoraj"], ["yesterday"]),
        (["tydzień"], ["week"]),
        (["miesiąc"], ["month"]),
        (["rok"], ["year"]),
        (["dekada"], ["decade"]),
        (["wiek"], ["century"]),
        (["godzina"], ["hour"]),
        (["minuta"], ["minute"]),
        (["sekunda"], ["second"]),
        (["rano"], ["morning"]),
        (["południe"], ["noon"]),
        (["wieczór"], ["evening"]),
        (["północ"], ["midnight"]),
        (["noc"], ["night"]),
        (["świt"], ["dawn"]),
        (["zmierzch"], ["dusk"]),
    ]
    for pl_list, en_list in time_pairs:
        items.append({"cat": "time", "badge": "", "pl": pl_list, "en": en_list})

    # 4. Liczebniki
    number_pairs: list[tuple[str, list[str], list[str]]] = [
        ("0", ["zero"], ["zero"]),
        ("1", ["jeden"], ["one"]),
        ("2", ["dwa"], ["two"]),
        ("3", ["trzy"], ["three"]),
        ("4", ["cztery"], ["four"]),
        ("5", ["pięć"], ["five"]),
        ("6", ["sześć"], ["six"]),
        ("7", ["siedem"], ["seven"]),
        ("8", ["osiem"], ["eight"]),
        ("9", ["dziewięć"], ["nine"]),
        ("10", ["dziesięć"], ["ten"]),
        ("11", ["jedenaście"], ["eleven"]),
        ("12", ["dwanaście"], ["twelve"]),
        ("13", ["trzynaście"], ["thirteen"]),
        ("14", ["czternaście"], ["fourteen"]),
        ("15", ["piętnaście"], ["fifteen"]),
        ("16", ["szesnaście"], ["sixteen"]),
        ("17", ["siedemnaście"], ["seventeen"]),
        ("18", ["osiemnaście"], ["eighteen"]),
        ("19", ["dziewiętnaście"], ["nineteen"]),
        ("20", ["dwadzieścia"], ["twenty"]),
        ("30", ["trzydzieści"], ["thirty"]),
        ("40", ["czterdzieści"], ["forty"]),
        ("50", ["pięćdziesiąt"], ["fifty"]),
        ("60", ["sześćdziesiąt"], ["sixty"]),
        ("70", ["siedemdziesiąt"], ["seventy"]),
        ("80", ["osiemdziesiąt"], ["eighty"]),
        ("90", ["dziewięćdziesiąt"], ["ninety"]),
        ("100", ["sto"], ["hundred"]),
        ("1k", ["tysiąc"], ["thousand"]),
        ("1M", ["milion"], ["million"]),
        ("1.", ["pierwszy"], ["first"]),
        ("2.", ["drugi"], ["second"]),
        ("3.", ["trzeci"], ["third"]),
    ]
    for badge, pl_list, en_list in number_pairs:
        items.append({"cat": "numbers", "badge": badge, "pl": pl_list, "en": en_list})

    # 5. Kierunki i kolory
    colors_pairs: list[tuple[list[str], list[str]]] = [
        (["północ"], ["north"]),
        (["południe"], ["south"]),
        (["wschód"], ["east"]),
        (["zachód"], ["west"]),
        (["biały"], ["white"]),
        (["czarny"], ["black"]),
        (["czerwony"], ["red"]),
        (["zielony"], ["green"]),
        (["niebieski"], ["blue"]),
        (["żółty"], ["yellow"]),
        (["szary"], ["gray", "grey"]),
        (["pomarańczowy"], ["orange"]),
        (["fioletowy"], ["purple"]),
        (["brązowy"], ["brown"]),
    ]
    for pl_list, en_list in colors_pairs:
        items.append({"cat": "colors", "badge": "", "pl": pl_list, "en": en_list})

    # 6. Słownik ogólny
    general_pairs: list[tuple[list[str], list[str]]] = [
        (["wiedza"], ["knowledge"]),
        (["prostota"], ["simplicity"]),
        (["równowaga"], ["balance"]),
        (["harmonia"], ["harmony"]),
        (["ciekawość"], ["curiosity"]),
        (["cierpliwość"], ["patience"]),
        (["rozwiązanie"], ["solution"]),
        (["cel"], ["goal", "purpose"]),
        (["środowisko"], ["environment"]),
        (["podróż"], ["journey"]),
        (["cisza"], ["silence"]),
        (["światło"], ["light"]),
        (["cień"], ["shadow"]),
        (["pogoda"], ["weather"]),
        (["chmura"], ["cloud"]),
        (["niebo"], ["sky"]),
        (["woda"], ["water"]),
        (["powietrze"], ["air"]),
        (["dom"], ["house"]),
        (["mieszkanie"], ["apartment"]),
        (["książka"], ["book"]),
        (["notatnik"], ["notebook"]),
        (["narzędzie"], ["tool"]),
        (["urządzenie"], ["device"]),
        (["most"], ["bridge"]),
        (["droga"], ["road"]),
        (["niezawodny"], ["reliable"]),
        (["dokładny"], ["accurate", "precise"]),
        (["niezależny"], ["independent"]),
        (["poprawiać"], ["improve"]),
        (["obserwować"], ["observe"]),
        (["odkrywać"], ["discover"]),
        (["chronić"], ["protect"]),
    ]
    for pl_list, en_list in general_pairs:
        items.append({"cat": "general", "badge": "", "pl": pl_list, "en": en_list})

    # 7. IT, kod i sieć
    it_pairs: list[tuple[list[str], list[str]]] = [
        (["kod"], ["code"]),
        (["zmienna"], ["variable"]),
        (["stała"], ["constant"]),
        (["funkcja"], ["function"]),
        (["metoda"], ["method"]),
        (["pętla"], ["loop"]),
        (["warunek"], ["condition"]),
        (["ciąg"], ["string"]),
        (["liczba"], ["integer"]),
        (["lista"], ["list"]),
        (["słownik"], ["dictionary"]),
        (["plik"], ["file"]),
        (["katalog", "folder"], ["directory", "folder"]),
        (["ścieżka"], ["path"]),
        (["szyfrowanie"], ["encryption"]),
        (["skrót"], ["hash"]),
        (["zapora"], ["firewall"]),
        (["uprawnienie"], ["permission"]),
        (["dostęp"], ["access"]),
        (["kopia"], ["backup"]),
        (["przywracanie"], ["restore"]),
        (["przepustowość"], ["bandwidth"]),
        (["opóźnienie"], ["latency"]),
        (["serwer"], ["server"]),
        (["klient"], ["client"]),
        (["terminal"], ["terminal"]),
        (["zależność"], ["dependency"]),
        (["błąd"], ["bug", "error"]),
        (["moduł"], ["module"]),
        (["skrypt"], ["script"]),
        (["hasło"], ["password"]),
    ]
    for pl_list, en_list in it_pairs:
        items.append({"cat": "it", "badge": "", "pl": pl_list, "en": en_list})

    # 8. Czasowniki nieregularne (każda forma jako osobny przycisk)
    verbs_pairs: list[tuple[list[str], list[str]]] = [
        (["być"], ["be", "was", "were", "been"]),
        (["zaczynać"], ["begin", "began", "begun"]),
        (["budować"], ["build", "built"]),
        (["wybierać"], ["choose", "chose", "chosen"]),
        (["znajdować"], ["find", "found"]),
        (["dawać"], ["give", "gave", "given"]),
        (["iść"], ["go", "went", "gone"]),
        (["trzymać"], ["keep", "kept"]),
        (["wiedzieć", "znać"], ["know", "knew", "known"]),
        (["uczyć"], ["learn", "learnt", "learned"]),
        (["robić"], ["make", "made"]),
        (["czytać"], ["read"]),
        (["uruchamiać", "biegać"], ["run", "ran"]),
        (["widzieć"], ["see", "saw", "seen"]),
        (["brać"], ["take", "took", "taken"]),
        (["rozumieć"], ["understand", "understood"]),
        (["pisać"], ["write", "wrote", "written"]),
    ]
    for pl_list, en_list in verbs_pairs:
        items.append({"cat": "verbs", "badge": "V", "pl": pl_list, "en": en_list})

    return items


def _detect_initial_lang() -> str:
    """Wykrywa język uruchomienia z argumentów wiersza poleceń lub zmiennej SAKS_LANG."""
    args = [arg.strip().lower() for arg in sys.argv[1:]]
    for idx, arg in enumerate(args):
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            val = arg.split("=", 1)[1]
            return "en" if val == "en" else "pl"
        if arg in ("--lang", "-l") and idx + 1 < len(args):
            return "en" if args[idx + 1] == "en" else "pl"

    return "en" if os.environ.get("SAKS_LANG", "").strip().lower() == "en" else "pl"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    """Centruje okno na aktywnym ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


class SaksQuickCopyWords:
    """Moduł szybkiego kopiowania pojedynczych słów PL / EN do schowka."""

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
        self.height = 700
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.anim_phase = 0.0
        self._search_after_id: str | None = None
        self._wheel_bound = False
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.builtin_words = _build_builtin_words()
        self.custom_words = self._load_custom_words()
        self.filtered_words: list[dict[str, Any]] = []
        self.active_cat_id = "months"
        self.case_mode = "orig"

        self.last_copied_text = ""
        self.last_copied_lang = ""
        self.recent_history: list[tuple[str, str]] = []

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_args: self._schedule_render())

        self.case_var = tk.StringVar()

        self._build_ui()
        self._update_static_labels()
        self._render_word_rows()
        self._animate()

    def t(self, pl_text: str, en_text: str) -> str:
        """Zwraca napis w aktywnym języku interfejsu."""
        return pl_text if self.lang == "pl" else en_text

    def close_window(self) -> None:
        """Bezpiecznie zatrzymuje timery i zamyka okno."""
        self.running = False
        self._unbind_mousewheel()
        if self._search_after_id is not None:
            try:
                self.win.after_cancel(self._search_after_id)
            except tk.TclError:
                pass
            self._search_after_id = None
        self.win.destroy()

    def _load_custom_words(self) -> list[dict[str, Any]]:
        """Wczytuje własne zestawy słów z pliku JSON."""
        if not CUSTOM_WORDS_PATH.exists():
            return []
        try:
            raw = json.loads(CUSTOM_WORDS_PATH.read_text(encoding="utf-8"))
            if not isinstance(raw, list):
                return []
            loaded: list[dict[str, Any]] = []
            for entry in raw:
                if not isinstance(entry, dict):
                    continue
                pl_vals = [str(x).strip() for x in entry.get("pl", []) if str(x).strip()]
                en_vals = [str(x).strip() for x in entry.get("en", []) if str(x).strip()]
                if pl_vals and en_vals:
                    loaded.append(
                        {
                            "cat": "custom",
                            "badge": "*",
                            "pl": pl_vals,
                            "en": en_vals,
                        }
                    )
            return loaded
        except (OSError, ValueError, json.JSONDecodeError):
            return []

    def _save_custom_words(self) -> None:
        """Zapisuje własne zestawy słów do pliku JSON."""
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            payload = [{"pl": item["pl"], "en": item["en"]} for item in self.custom_words]
            CUSTOM_WORDS_PATH.write_text(
                json.dumps(payload, indent=4, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as err:
            messagebox.showerror(
                "SAKS Beta",
                self.t(f"Błąd zapisu pliku słów: {err}", f"Word list save error: {err}"),
                parent=self.win,
            )

    def _format_live_date_banner(self) -> str:
        """Zwraca bieżącą datę w obu językach."""
        now = datetime.now()
        _, _pl_nom, pl_gen, en_full, _en_abbr = MONTHS_DATA[now.month - 1]
        _, pl_day, en_day, _en_day_abbr = WEEKDAYS_DATA[now.weekday()]
        if self.lang == "pl":
            return f"Dzisiaj: {pl_day}, {now.day} {pl_gen} {now.year}  |  EN: {en_day}, {en_full} {now.day}, {now.year}"
        return f"Today: {en_day}, {en_full} {now.day}, {now.year}  |  PL: {pl_day}, {now.day} {pl_gen} {now.year}"

    def _build_ui(self) -> None:
        """Buduje interfejs graficzny modułu."""
        # --- Baner górny SAKS ---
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
            cx, cy, text="COPY", fill="#f8fafc", font=("Consolas", 8, "bold")
        )

        self.banner_title_id = self.hero_canvas.create_text(
            88, 21, text="", anchor="w", fill="#f8fafc", font=("TkDefaultFont", 13, "bold")
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            88, 43, text="", anchor="w", fill="#cbd5e1", font=("TkDefaultFont", 9)
        )
        self.banner_date_id = self.hero_canvas.create_text(
            88, 63, text="", anchor="w", fill="#86efac", font=("Consolas", 8, "bold")
        )

        # --- Główny kontener ---
        main_frame = tk.Frame(self.win, bg="#f5f1e8", padx=12, pady=8)
        main_frame.pack(fill="both", expand=True)

        # Pasek wyszukiwania i opcji wielkości liter
        search_card = tk.Frame(
            main_frame,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        search_card.pack(fill="x", pady=(0, 8))

        self.lbl_search = tk.Label(
            search_card, bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 9, "bold")
        )
        self.lbl_search.pack(side="left", padx=(0, 6))

        self.search_entry = tk.Entry(
            search_card,
            textvariable=self.search_var,
            width=24,
            bg="#f8f5ee",
            fg="#141e30",
            font=("TkDefaultFont", 10),
        )
        self.search_entry.pack(side="left", padx=(0, 6))
        self.search_entry.focus_set()

        self.btn_clear_search = tk.Button(
            search_card,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=lambda: self.search_var.set(""),
        )
        self.btn_clear_search.pack(side="left", padx=(0, 12))

        self.lbl_case = tk.Label(
            search_card, bg="#fffdf9", fg="#141e30", font=("TkDefaultFont", 8, "bold")
        )
        self.lbl_case.pack(side="left", padx=(0, 5))

        self.case_combo = ttk.Combobox(
            search_card,
            textvariable=self.case_var,
            state="readonly",
            width=15,
            font=("TkDefaultFont", 8),
        )
        self.case_combo.pack(side="left", padx=(0, 12))
        self.case_combo.bind("<<ComboboxSelected>>", self._on_case_changed)

        self.btn_add_word = tk.Button(
            search_card,
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._open_add_word_dialog,
        )
        self.btn_add_word.pack(side="left")

        self.lbl_count = tk.Label(
            search_card,
            text="",
            bg="#eef4fb",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=8,
            pady=2,
        )
        self.lbl_count.pack(side="right")

        # Dwukolumnowy obszar roboczy
        content_frame = tk.Frame(main_frame, bg="#f5f1e8")
        content_frame.pack(fill="both", expand=True)

        # Lewa kolumna: Kategorie + Ostatnio skopiowane
        left_col = tk.Frame(
            content_frame,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            width=225,
            padx=8,
            pady=8,
        )
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        self.lbl_cats = tk.Label(
            left_col,
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_cats.pack(fill="x", pady=(0, 4))

        self.cat_buttons: dict[str, tk.Button] = {}
        for cat in CATEGORIES:
            cid = cat["id"]
            btn = tk.Button(
                left_col,
                text="",
                bg="#f8f5ee",
                fg="#141e30",
                activebackground="#e8eef7",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
                padx=8,
                pady=2,
                relief="flat",
                cursor="hand2",
                command=lambda c=cid: self._select_category(c),
            )
            btn.pack(fill="x", pady=1)
            self.cat_buttons[cid] = btn

        # Ostatnio skopiowane słowa (szybkie ponowne kopiowanie)
        recent_box = tk.Frame(
            left_col,
            bg="#f8f5ee",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=6,
            pady=6,
        )
        recent_box.pack(side="bottom", fill="x", pady=(8, 0))

        self.lbl_recent_title = tk.Label(
            recent_box,
            bg="#f8f5ee",
            fg="#141e30",
            font=("Consolas", 7, "bold"),
            anchor="w",
        )
        self.lbl_recent_title.pack(fill="x", pady=(0, 4))

        self.recent_items_frame = tk.Frame(recent_box, bg="#f8f5ee")
        self.recent_items_frame.pack(fill="x")

        # Prawa kolumna: Pasek szybkich akcji + Przewijana siatka przycisków + Status schowka
        right_col = tk.Frame(content_frame, bg="#f5f1e8")
        right_col.pack(side="left", fill="both", expand=True)

        quick_bar = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=5,
        )
        quick_bar.pack(fill="x", pady=(0, 6))

        self.lbl_hint = tk.Label(
            quick_bar,
            bg="#fffdf9",
            fg="#334155",
            font=("TkDefaultFont", 8),
            anchor="w",
        )
        self.lbl_hint.pack(side="left", fill="x", expand=True)

        self.btn_copy_all_en = tk.Button(
            quick_bar,
            bg="#e6f2ec",
            fg="#1f4e3a",
            activebackground="#cfe6db",
            font=("TkDefaultFont", 8, "bold"),
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: self._copy_category_column("en"),
        )
        self.btn_copy_all_en.pack(side="right", padx=(4, 0))

        self.btn_copy_all_pl = tk.Button(
            quick_bar,
            bg="#e8eef7",
            fg="#1a4b8c",
            activebackground="#d4e1f3",
            font=("TkDefaultFont", 8, "bold"),
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: self._copy_category_column("pl"),
        )
        self.btn_copy_all_pl.pack(side="right")

        # Przewijana karta listy słów
        list_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=4,
            pady=4,
        )
        list_card.pack(fill="both", expand=True, pady=(0, 8))

        self.rows_header = tk.Frame(list_card, bg="#ede7da", padx=6, pady=4)
        self.rows_header.pack(fill="x")
        self.rows_header.columnconfigure(1, weight=1, uniform="cols")
        self.rows_header.columnconfigure(3, weight=1, uniform="cols")

        tk.Label(
            self.rows_header, text="#", width=4, bg="#ede7da", fg="#475569", font=("Consolas", 8, "bold")
        ).grid(row=0, column=0, sticky="w")
        self.lbl_col_pl = tk.Label(
            self.rows_header, bg="#ede7da", fg="#1a4b8c", font=("TkDefaultFont", 8, "bold"), anchor="w"
        )
        self.lbl_col_pl.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        tk.Label(
            self.rows_header, text="⇄", width=3, bg="#ede7da", fg="#64748b", font=("TkDefaultFont", 8, "bold")
        ).grid(row=0, column=2)
        self.lbl_col_en = tk.Label(
            self.rows_header, bg="#ede7da", fg="#1f4e3a", font=("TkDefaultFont", 8, "bold"), anchor="w"
        )
        self.lbl_col_en.grid(row=0, column=3, sticky="ew", padx=(4, 0))
        tk.Label(self.rows_header, text="", width=3, bg="#ede7da").grid(row=0, column=4)

        canvas_wrap = tk.Frame(list_card, bg="#fffdf9")
        canvas_wrap.pack(fill="both", expand=True)

        self.rows_canvas = tk.Canvas(
            canvas_wrap,
            bg="#fffdf9",
            highlightthickness=0,
        )
        self.rows_scroll = ttk.Scrollbar(
            canvas_wrap, orient="vertical", command=self.rows_canvas.yview
        )
        self.rows_canvas.configure(yscrollcommand=self.rows_scroll.set)

        self.rows_frame = tk.Frame(self.rows_canvas, bg="#fffdf9")
        self.rows_window_id = self.rows_canvas.create_window(
            (0, 0), window=self.rows_frame, anchor="nw"
        )

        self.rows_frame.bind(
            "<Configure>",
            lambda _e: self.rows_canvas.configure(scrollregion=self.rows_canvas.bbox("all")),
        )
        self.rows_canvas.bind(
            "<Configure>",
            lambda e: self.rows_canvas.itemconfigure(self.rows_window_id, width=e.width),
        )
        self.rows_canvas.bind("<Enter>", lambda _e: self._bind_mousewheel())
        self.rows_canvas.bind("<Leave>", lambda _e: self._unbind_mousewheel())

        self.rows_canvas.pack(side="left", fill="both", expand=True)
        self.rows_scroll.pack(side="right", fill="y")

        # Karta podglądu ostatnio skopiowanego słowa
        clip_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        clip_card.pack(fill="x", pady=(0, 8))

        self.lbl_clip_head = tk.Label(
            clip_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 10, "bold"),
            anchor="w",
        )
        self.lbl_clip_head.pack(fill="x")

        self.lbl_clip_meta = tk.Label(
            clip_card,
            text="",
            bg="#f8f5ee",
            fg="#334155",
            font=("Consolas", 8),
            anchor="w",
            padx=8,
            pady=4,
        )
        self.lbl_clip_meta.pack(fill="x", pady=(4, 0))

        # Dolny pasek narzędziowy
        bottom_bar = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        bottom_bar.pack(fill="x")

        self.btn_recopy = tk.Button(
            bottom_bar,
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            state="disabled",
            command=self._recopy_last,
        )
        self.btn_recopy.pack(side="left", padx=(0, 6))

        self.btn_clear_clip = tk.Button(
            bottom_bar,
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self._clear_clipboard,
        )
        self.btn_clear_clip.pack(side="left")

        self.btn_close = tk.Button(
            bottom_bar,
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            padx=12,
            pady=2,
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="right", padx=(6, 0))

        self.btn_lang = tk.Button(
            bottom_bar,
            text="EN",
            width=4,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            pady=2,
            cursor="hand2",
            command=self.toggle_language,
        )
        self.btn_lang.pack(side="right")

    def _bind_mousewheel(self) -> None:
        if self._wheel_bound:
            return
        self.rows_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.rows_canvas.bind_all("<Button-4>", self._on_mousewheel_linux)
        self.rows_canvas.bind_all("<Button-5>", self._on_mousewheel_linux)
        self._wheel_bound = True

    def _unbind_mousewheel(self) -> None:
        if not self._wheel_bound:
            return
        try:
            self.rows_canvas.unbind_all("<MouseWheel>")
            self.rows_canvas.unbind_all("<Button-4>")
            self.rows_canvas.unbind_all("<Button-5>")
        except tk.TclError:
            pass
        self._wheel_bound = False

    def _on_mousewheel(self, event: tk.Event) -> None:
        if not self.running:
            return
        try:
            step = -1 if event.delta > 0 else 1
            self.rows_canvas.yview_scroll(step, "units")
        except tk.TclError:
            pass

    def _on_mousewheel_linux(self, event: tk.Event) -> None:
        if not self.running:
            return
        try:
            step = -1 if event.num == 4 else 1
            self.rows_canvas.yview_scroll(step, "units")
        except tk.TclError:
            pass

    def _update_static_labels(self) -> None:
        """Odświeża napisy interfejsu dla aktywnego języka."""
        self.win.title(
            self.t(
                "SAKS Beta — Szybkie kopiowanie słów (PL / EN)",
                "SAKS Beta — Quick Word Copy (PL / EN)",
            )
        )
        self.hero_canvas.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "SZYBKIE KOPIOWANIE SŁÓW DO SCHOWKA (PL / EN)",
                "QUICK SINGLE-WORD CLIPBOARD COPY (PL / EN)",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Kliknij dowolne polskie lub angielskie słowo, aby natychmiast skopiować je do schowka",
                "Click any Polish or English word to copy it straight to the clipboard",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_date_id,
            text=self._format_live_date_banner(),
        )
        self.lbl_search.configure(text=self.t("Szukaj:", "Search:"))
        self.btn_clear_search.configure(text=self.t("Wyczyść", "Clear"))
        self.lbl_case.configure(text=self.t("Litery:", "Case:"))
        self.btn_add_word.configure(text=self.t("+ Dodaj słowo", "+ Add Word"))
        self.lbl_cats.configure(text=self.t("KATEGORIE", "CATEGORIES"))
        self.lbl_recent_title.configure(text=self.t("OSTATNIO SKOPIOWANE", "RECENTLY COPIED"))
        self.lbl_hint.configure(
            text=self.t(
                "Jedno kliknięcie = jedno słowo w schowku",
                "One click = one word copied",
            )
        )
        self.btn_copy_all_pl.configure(text=self.t("Lista PL (↵)", "PL list (↵)"))
        self.btn_copy_all_en.configure(text=self.t("Lista EN (↵)", "EN list (↵)"))
        self.lbl_col_pl.configure(text=self.t("Polski (kliknij, aby skopiować)", "Polish (click to copy)"))
        self.lbl_col_en.configure(text=self.t("Angielski (kliknij, aby skopiować)", "English (click to copy)"))
        self.btn_recopy.configure(text=self.t("Kopiuj ponownie", "Copy again"))
        self.btn_clear_clip.configure(text=self.t("Wyczyść schowek", "Clear clipboard"))
        self.btn_close.configure(text=self.t("Zamknij", "Close"))
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")

        case_labels = [pl_lbl if self.lang == "pl" else en_lbl for _, pl_lbl, en_lbl in CASE_MODES]
        self.case_combo.configure(values=case_labels)
        active_idx = next(
            (i for i, (cid, _, _) in enumerate(CASE_MODES) if cid == self.case_mode), 0
        )
        self.case_combo.current(active_idx)

        for cat in CATEGORIES:
            cid = cat["id"]
            is_active = cid == self.active_cat_id
            label = cat["pl"] if self.lang == "pl" else cat["en"]
            self.cat_buttons[cid].configure(
                text=label,
                bg="#1a4b8c" if is_active else "#f8f5ee",
                fg="#ffffff" if is_active else "#141e30",
            )

        self._render_recent_history()
        self._refresh_clip_card()

    def _refresh_clip_card(self) -> None:
        """Odświeża kartę ostatnio skopiowanego wpisu."""
        if not self.last_copied_text:
            self.btn_recopy.configure(state="disabled")
            self.lbl_clip_head.configure(
                text=self.t("Gotowy do kopiowania.", "Ready to copy."),
                fg="#141e30",
            )
            self.lbl_clip_meta.configure(
                text=self.t(
                    "Wybierz kategorię po lewej stronie (np. Miesiące) i kliknij polskie lub angielskie słowo.",
                    "Pick a category on the left (e.g., Months) and click a Polish or English word.",
                )
            )
            return

        self.btn_recopy.configure(state="normal")
        preview = self.last_copied_text.replace("\n", " | ")
        if len(preview) > 70:
            preview = preview[:67] + "..."
        self.lbl_clip_head.configure(
            text=f"{self.t('Skopiowano', 'Copied')} [{self.last_copied_lang}]:  {preview}",
            fg="#1f4e3a",
        )
        char_count = len(self.last_copied_text)
        stamp = datetime.now().strftime("%H:%M:%S")
        self.lbl_clip_meta.configure(
            text=f"{self.t('Znaki', 'Characters')}: {char_count}  |  {self.t('Czas', 'Time')}: {stamp}"
        )

    def _on_case_changed(self, _event: tk.Event) -> None:
        """Zmienia tryb wielkości liter i odświeża przyciski słów."""
        idx = self.case_combo.current()
        if 0 <= idx < len(CASE_MODES):
            self.case_mode = CASE_MODES[idx][0]
            self._render_word_rows()

    def toggle_language(self) -> None:
        """Przełącza język interfejsu (PL <-> EN)."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self._update_static_labels()
        self._render_word_rows()

    def _select_category(self, cat_id: str) -> None:
        """Przełącza aktywną kategorię."""
        self.active_cat_id = cat_id
        self._update_static_labels()
        self._render_word_rows()

    def _schedule_render(self) -> None:
        """Lekkie opóźnienie odświeżania podczas szybkiego wpisywania w wyszukiwarce."""
        if self._search_after_id is not None:
            try:
                self.win.after_cancel(self._search_after_id)
            except tk.TclError:
                pass
        self._search_after_id = self.win.after(90, self._render_word_rows)

    def _all_entries(self) -> list[dict[str, Any]]:
        return self.builtin_words + self.custom_words

    def _render_word_rows(self) -> None:
        """Renderuje wiersze z klikalnymi przyciskami pojedynczych słów."""
        self._search_after_id = None
        if not self.running:
            return

        query = _normalize(self.search_var.get())
        self.filtered_words.clear()

        for item in self._all_entries():
            if self.active_cat_id != "all" and item["cat"] != self.active_cat_id:
                continue
            if query:
                haystack = _normalize(" ".join(item["pl"] + item["en"]))
                if query not in haystack:
                    continue
            self.filtered_words.append(item)

        for child in self.rows_frame.winfo_children():
            child.destroy()

        total = len(self.filtered_words)
        self.lbl_count.configure(text=f"{self.t('Pozycje', 'Items')}: {total}")

        has_items = total > 0
        self.btn_copy_all_pl.configure(state="normal" if has_items else "disabled")
        self.btn_copy_all_en.configure(state="normal" if has_items else "disabled")

        if not has_items:
            empty_txt = self.t(
                "Brak słów pasujących do filtra. Wyczyść wyszukiwanie lub dodaj własne słowo.",
                "No words match your filter. Clear the search or add a custom word.",
            )
            tk.Label(
                self.rows_frame,
                text=empty_txt,
                bg="#fffdf9",
                fg="#64748b",
                font=("TkDefaultFont", 9),
                pady=26,
            ).pack(fill="x")
            self.rows_canvas.yview_moveto(0)
            return

        for idx, item in enumerate(self.filtered_words):
            row_bg = "#fffdf9" if idx % 2 == 0 else "#f8f5ee"
            row = tk.Frame(self.rows_frame, bg=row_bg, padx=6, pady=4)
            row.pack(fill="x")
            row.columnconfigure(1, weight=1, uniform="cols")
            row.columnconfigure(3, weight=1, uniform="cols")

            badge_text = item.get("badge") or f"{idx + 1}"
            tk.Label(
                row,
                text=badge_text,
                width=4,
                bg=row_bg,
                fg="#64748b",
                font=("Consolas", 8, "bold"),
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            # Przyciski PL
            pl_wrap = tk.Frame(row, bg=row_bg)
            pl_wrap.grid(row=0, column=1, sticky="ew", padx=(4, 0))
            for w_idx, raw_word in enumerate(item["pl"]):
                shown = _apply_case(raw_word, self.case_mode)
                bg_col = "#e8eef7" if w_idx == 0 else "#f1f5f9"
                fg_col = "#1a4b8c" if w_idx == 0 else "#334155"
                btn = tk.Button(
                    pl_wrap,
                    text=shown,
                    bg=bg_col,
                    fg=fg_col,
                    activebackground="#cbdcf2",
                    activeforeground="#0f2d59",
                    font=("TkDefaultFont", 9, "bold" if w_idx == 0 else "normal"),
                    relief="flat",
                    padx=9,
                    pady=2,
                    cursor="hand2",
                )
                btn.configure(
                    command=lambda w=shown, b=btn, c=bg_col, f=fg_col: self._copy_word(
                        w, "PL", b, c, f
                    )
                )
                btn.pack(side="left", padx=(0, 5))

            tk.Label(
                row,
                text="⇄",
                width=3,
                bg=row_bg,
                fg="#94a3b8",
                font=("TkDefaultFont", 8),
            ).grid(row=0, column=2)

            # Przyciski EN
            en_wrap = tk.Frame(row, bg=row_bg)
            en_wrap.grid(row=0, column=3, sticky="ew", padx=(4, 0))
            for w_idx, raw_word in enumerate(item["en"]):
                shown = _apply_case(raw_word, self.case_mode)
                bg_col = "#e6f2ec" if w_idx == 0 else "#f0f7f3"
                fg_col = "#1f4e3a" if w_idx == 0 else "#334155"
                btn = tk.Button(
                    en_wrap,
                    text=shown,
                    bg=bg_col,
                    fg=fg_col,
                    activebackground="#c7e4d5",
                    activeforeground="#103424",
                    font=("TkDefaultFont", 9, "bold" if w_idx == 0 else "normal"),
                    relief="flat",
                    padx=9,
                    pady=2,
                    cursor="hand2",
                )
                btn.configure(
                    command=lambda w=shown, b=btn, c=bg_col, f=fg_col: self._copy_word(
                        w, "EN", b, c, f
                    )
                )
                btn.pack(side="left", padx=(0, 5))

            # Usuwanie wyłącznie dla własnych słów
            if item["cat"] == "custom":
                del_btn = tk.Button(
                    row,
                    text="×",
                    width=2,
                    bg="#fee2e2",
                    fg="#991b1b",
                    activebackground="#fecaca",
                    font=("TkDefaultFont", 9, "bold"),
                    relief="flat",
                    cursor="hand2",
                    command=lambda it=item: self._delete_custom_word(it),
                )
                del_btn.grid(row=0, column=4, sticky="e")
            else:
                tk.Label(row, text="", width=3, bg=row_bg).grid(row=0, column=4)

            tk.Frame(self.rows_frame, height=1, bg="#ebe5d9").pack(fill="x")

        self.rows_canvas.yview_moveto(0)

    def _copy_to_system_clipboard(self, text: str) -> None:
        """Bezpiecznie zapisuje tekst do schowka systemowego."""
        self.win.clipboard_clear()
        self.win.clipboard_append(text)
        self.win.update_idletasks()

    def _copy_word(
        self,
        word: str,
        lang_tag: str,
        button: tk.Button | None = None,
        orig_bg: str = "",
        orig_fg: str = "",
    ) -> None:
        """Kopiuje pojedyncze słowo do schowka i zapisuje je w historii."""
        self._copy_to_system_clipboard(word)
        self.last_copied_text = word
        self.last_copied_lang = lang_tag

        pair = (word, lang_tag)
        if pair in self.recent_history:
            self.recent_history.remove(pair)
        self.recent_history.insert(0, pair)
        self.recent_history = self.recent_history[:6]

        self._render_recent_history()
        self._refresh_clip_card()

        if button is not None:
            try:
                if button.winfo_exists():
                    button.configure(bg="#15803d", fg="#ffffff")
                    self.win.after(
                        320,
                        lambda b=button, ob=orig_bg, of=orig_fg: self._restore_btn(b, ob, of),
                    )
            except tk.TclError:
                pass

    def _restore_btn(self, button: tk.Button, orig_bg: str, orig_fg: str) -> None:
        if not self.running:
            return
        try:
            if button.winfo_exists():
                button.configure(bg=orig_bg, fg=orig_fg)
        except tk.TclError:
            pass

    def _copy_category_column(self, col_lang: str) -> None:
        """Kopiuje wszystkie główne słowa aktywnego widoku (po jednym w linii)."""
        if not self.filtered_words:
            return
        words = [_apply_case(item[col_lang][0], self.case_mode) for item in self.filtered_words]
        payload = "\n".join(words)
        self._copy_to_system_clipboard(payload)
        self.last_copied_text = payload
        self.last_copied_lang = f"{col_lang.upper()} ({len(words)})"
        self._refresh_clip_card()

    def _recopy_last(self) -> None:
        if not self.last_copied_text:
            return
        self._copy_to_system_clipboard(self.last_copied_text)
        self._refresh_clip_card()

    def _clear_clipboard(self) -> None:
        self.win.clipboard_clear()
        self.win.update_idletasks()
        self.last_copied_text = ""
        self.last_copied_lang = ""
        self._refresh_clip_card()
        self.lbl_clip_meta.configure(
            text=self.t("Schowek systemowy został wyczyszczony.", "System clipboard has been cleared.")
        )

    def _render_recent_history(self) -> None:
        """Aktualizuje listę ostatnich skopiowanych słów w lewej kolumnie."""
        for child in self.recent_items_frame.winfo_children():
            child.destroy()

        if not self.recent_history:
            tk.Label(
                self.recent_items_frame,
                text=self.t("(brak)", "(empty)"),
                bg="#f8f5ee",
                fg="#64748b",
                font=("Consolas", 7),
                anchor="w",
            ).pack(fill="x")
            return

        for word, lang_tag in self.recent_history:
            tag_bg = "#e8eef7" if lang_tag == "PL" else "#e6f2ec"
            tag_fg = "#1a4b8c" if lang_tag == "PL" else "#1f4e3a"
            btn = tk.Button(
                self.recent_items_frame,
                text=f"[{lang_tag}] {word}",
                bg=tag_bg,
                fg=tag_fg,
                font=("Consolas", 7, "bold"),
                anchor="w",
                relief="flat",
                padx=6,
                pady=1,
                cursor="hand2",
            )
            btn.configure(
                command=lambda w=word, l=lang_tag, b=btn, ob=tag_bg, of=tag_fg: self._copy_word(
                    w, l, b, ob, of
                )
            )
            btn.pack(fill="x", pady=1)

    def _open_add_word_dialog(self) -> None:
        """Otwiera okno dodawania własnego słowa do modułu."""
        dlg = tk.Toplevel(self.win)
        dlg.title(self.t("Dodaj własne słowo", "Add custom word"))
        dlg.resizable(False, False)
        dlg.transient(self.win)
        dlg.grab_set()
        dlg.configure(bg="#f5f1e8")
        _fit_and_center(dlg, 430, 260)

        card = tk.Frame(
            dlg,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        card.pack(fill="both", expand=True, padx=10, pady=10)

        pl1_var = tk.StringVar()
        pl2_var = tk.StringVar()
        en1_var = tk.StringVar()
        en2_var = tk.StringVar()

        fields = [
            (self.t("Słowo polskie (PL)*:", "Polish word (PL)*:"), pl1_var),
            (self.t("2. forma PL (opcjonalnie):", "2nd PL form (optional):"), pl2_var),
            (self.t("Słowo angielskie (EN)*:", "English word (EN)*:"), en1_var),
            (self.t("2. forma / skrót EN (opc.):", "2nd EN form / abbr (opt.):"), en2_var),
        ]

        for idx, (label_txt, var) in enumerate(fields):
            tk.Label(
                card,
                text=label_txt,
                bg="#fffdf9",
                fg="#141e30",
                font=("TkDefaultFont", 8, "bold"),
                anchor="w",
            ).grid(row=idx, column=0, sticky="w", pady=4)
            ent = tk.Entry(card, textvariable=var, width=28, bg="#f8f5ee", font=("TkDefaultFont", 9))
            ent.grid(row=idx, column=1, sticky="ew", padx=(8, 0), pady=4)
            if idx == 0:
                ent.focus_set()

        card.columnconfigure(1, weight=1)

        def save_word() -> None:
            pl1 = pl1_var.get().strip()
            pl2 = pl2_var.get().strip()
            en1 = en1_var.get().strip()
            en2 = en2_var.get().strip()
            if not pl1 or not en1:
                messagebox.showwarning(
                    "SAKS Beta",
                    self.t(
                        "Uzupełnij oba wymagane pola (PL oraz EN).",
                        "Please fill in both required fields (PL and EN).",
                    ),
                    parent=dlg,
                )
                return

            pl_list = [pl1, pl2] if pl2 else [pl1]
            en_list = [en1, en2] if en2 else [en1]
            self.custom_words.append(
                {
                    "cat": "custom",
                    "badge": "*",
                    "pl": pl_list,
                    "en": en_list,
                }
            )
            self._save_custom_words()
            dlg.destroy()
            self._select_category("custom")

        btn_row = tk.Frame(card, bg="#fffdf9")
        btn_row.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(12, 0))

        tk.Button(
            btn_row,
            text=self.t("Anuluj", "Cancel"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            padx=10,
            cursor="hand2",
            command=dlg.destroy,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            btn_row,
            text=self.t("Zapisz", "Save"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=12,
            cursor="hand2",
            command=save_word,
        ).pack(side="left")

    def _delete_custom_word(self, item: dict[str, Any]) -> None:
        """Usuwa wybrany własny wpis."""
        if item in self.custom_words:
            self.custom_words.remove(item)
            self._save_custom_words()
            self._render_word_rows()

    def _animate(self) -> None:
        """Subtelna animacja pierścienia w nagłówku SAKS."""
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


def open_module_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera moduł szybkiego kopiowania słów w języku polskim."""
    app = SaksQuickCopyWords(parent, lang="pl")
    if parent is None:
        app.win.mainloop()


def open_module_en(parent: tk.Misc | None = None) -> None:
    """Opens the quick word copy module in English."""
    app = SaksQuickCopyWords(parent, lang="en")
    if parent is None:
        app.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    app = SaksQuickCopyWords(parent=None, lang=lang)
    app.win.mainloop()


if __name__ == "__main__":
    main()