#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł rozrywki: Syndykat 1929 — strategia miejska
Entertainment Module: Syndicate 1929 — City Strategy (PL / EN)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import json
import math
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
SAVE_DIR = BASE_DIR / "data" / "entertainment"
SAVE_PATH = SAVE_DIR / "gangsters_save.json"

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


DISTRICTS: list[dict] = [
    {"id": "docks", "pl": "Doki Portowe", "en": "Harbor Docks", "base_income": 320},
    {"id": "oldtown", "pl": "Stare Miasto", "en": "Old Town", "base_income": 360},
    {"id": "downtown", "pl": "Śródmieście", "en": "Downtown", "base_income": 480},
    {"id": "industrial", "pl": "Dzielnica Przemysłowa", "en": "Industrial Ward", "base_income": 400},
    {"id": "uptown", "pl": "Wzgórza Północne", "en": "North Uptown", "base_income": 540},
]

BUILDING_TYPES: dict[str, dict] = {
    "hq": {
        "pl": "Kwatera Główna",
        "en": "Headquarters",
        "short_pl": "KWATERA",
        "short_en": "HQ",
        "income_mult": 1.4,
        "heat_delta": 0,
    },
    "police": {
        "pl": "Posterunek Policji",
        "en": "Police Precinct",
        "short_pl": "POLICJA",
        "short_en": "PRECINCT",
        "income_mult": 0.0,
        "heat_delta": -2,
    },
    "shop": {
        "pl": "Sklep i Piekarnia",
        "en": "Bakery & Shop",
        "short_pl": "SKLEP",
        "short_en": "SHOP",
        "income_mult": 0.9,
        "heat_delta": 0,
    },
    "warehouse": {
        "pl": "Magazyn Przeładunkowy",
        "en": "Freight Warehouse",
        "short_pl": "MAGAZYN",
        "short_en": "DEPOT",
        "income_mult": 1.2,
        "heat_delta": 1,
    },
    "club": {
        "pl": "Klub Jazzowy (Front)",
        "en": "Jazz Club (Front)",
        "short_pl": "KLUB",
        "short_en": "CLUB",
        "income_mult": 1.75,
        "heat_delta": -1,
    },
    "casino": {
        "pl": "Tajny Salon Gier",
        "en": "Backroom Speakeasy",
        "short_pl": "SALON",
        "short_en": "PARLOR",
        "income_mult": 2.2,
        "heat_delta": 2,
    },
    "office": {
        "pl": "Kancelaria i Biuro",
        "en": "Law & Trade Office",
        "short_pl": "BIURO",
        "short_en": "OFFICE",
        "income_mult": 1.5,
        "heat_delta": -2,
    },
}

INITIAL_CREW: list[dict] = [
    {
        "id": "c1",
        "name": "Witek „Klucznik”",
        "role_pl": "Zastępca / Taktyk",
        "role_en": "Underboss / Tactician",
        "muscle": 5,
        "cunning": 7,
        "influence": 6,
        "upkeep": 260,
        "hire_cost": 0,
        "hired": True,
        "injured_weeks": 0,
        "order": None,
    },
    {
        "id": "c2",
        "name": "Bruno „Kowadło”",
        "role_pl": "Egzekutor",
        "role_en": "Enforcer",
        "muscle": 8,
        "cunning": 4,
        "influence": 3,
        "upkeep": 240,
        "hire_cost": 0,
        "hired": True,
        "injured_weeks": 0,
        "order": None,
    },
    {
        "id": "c3",
        "name": "Helena Vance",
        "role_pl": "Negocjatorka",
        "role_en": "Fixer & Negotiator",
        "muscle": 3,
        "cunning": 6,
        "influence": 8,
        "upkeep": 250,
        "hire_cost": 0,
        "hired": True,
        "injured_weeks": 0,
        "order": None,
    },
    {
        "id": "c4",
        "name": "Marek „Cień”",
        "role_pl": "Zwiadowca",
        "role_en": "Scout & Saboteur",
        "muscle": 5,
        "cunning": 8,
        "influence": 5,
        "upkeep": 280,
        "hire_cost": 950,
        "hired": False,
        "injured_weeks": 0,
        "order": None,
    },
    {
        "id": "c5",
        "name": "Klara Sterling",
        "role_pl": "Księgowa i Prawnik",
        "role_en": "Accountant & Counsel",
        "muscle": 2,
        "cunning": 7,
        "influence": 9,
        "upkeep": 320,
        "hire_cost": 1200,
        "hired": False,
        "injured_weeks": 0,
        "order": None,
    },
]

OWNER_STYLES: dict[str, dict] = {
    "player": {
        "pl": "Twój Syndykat",
        "en": "Your Syndicate",
        "fill": "#143d2b",
        "outline": "#34d399",
        "badge": "#10b981",
    },
    "rival_a": {
        "pl": "Rodzina Moretti",
        "en": "Moretti Family",
        "fill": "#3f1722",
        "outline": "#f87171",
        "badge": "#ef4444",
    },
    "rival_b": {
        "pl": "Czarne Orły",
        "en": "Black Eagles",
        "fill": "#2e1b46",
        "outline": "#c084fc",
        "badge": "#a855f7",
    },
    "police": {
        "pl": "Policja Miejska",
        "en": "City Police",
        "fill": "#172c49",
        "outline": "#38bdf8",
        "badge": "#0ea5e9",
    },
    "neutral": {
        "pl": "Kwartał Niezależny",
        "en": "Independent Block",
        "fill": "#1e293b",
        "outline": "#64748b",
        "badge": "#94a3b8",
    },
}


def _detect_initial_lang() -> str:
    """Wykrywa język uruchomienia z argumentów wiersza poleceń lub zmiennych środowiska."""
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

    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang == "en":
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


class SaksGangstersStrategy:
    """Silnik i interfejs graficzny gry strategicznej inspirowanej Gangsters: Organized Crime."""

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
        self.height = 690
        self.map_w = 576
        self.map_h = 430
        self.cols = 6
        self.rows = 5
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.anim_phase = 0.0
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.selected_block_idx = 0
        self.selected_crew_idx = 0
        self.state: dict = self._create_new_state()

        self.vehicles = [
            {
                "axis": "h" if i % 2 == 0 else "v",
                "lane": i,
                "pos": random.uniform(20, 520),
                "speed": random.uniform(28, 52) * (1 if i % 3 != 0 else -1),
                "color": "#e09f3e" if i % 4 == 0 else "#cbd5e1",
            }
            for i in range(9)
        ]

        self._build_ui()
        self._start_new_campaign(silent=True)
        self._animate()

    def t(self, pl_text: str, en_text: str) -> str:
        """Zwraca tekst w aktywnym języku."""
        return pl_text if self.lang == "pl" else en_text

    def close_window(self) -> None:
        """Bezpiecznie zamyka okno i zatrzymuje pętlę animacji."""
        self.running = False
        self.win.destroy()

    def _create_new_state(self) -> dict:
        """Generuje nową mapę miasta (30 kwartałów) i stan początkowy syndykatu."""
        blocks: list[dict] = []
        pool_types = ["shop", "warehouse", "shop", "club", "office", "casino"]

        for r in range(self.rows):
            district = DISTRICTS[r]
            for c in range(self.cols):
                idx = r * self.cols + c
                b_type = random.choice(pool_types)
                owner = "neutral"
                defense = random.randint(4, 7)
                scouted = False

                # Kwatery startowe i posterunki policji
                if (r, c) == (0, 0):
                    owner = "player"
                    b_type = "hq"
                    defense = 10
                    scouted = True
                elif (r, c) in ((0, 1), (1, 0)):
                    owner = "player"
                    b_type = "shop" if (r, c) == (0, 1) else "warehouse"
                    defense = 6
                    scouted = True
                elif (r, c) == (4, 5):
                    owner = "rival_a"
                    b_type = "hq"
                    defense = 11
                elif (r, c) in ((4, 4), (3, 5)):
                    owner = "rival_a"
                    b_type = "casino" if (r, c) == (4, 4) else "club"
                    defense = 7
                elif (r, c) == (0, 5):
                    owner = "rival_b"
                    b_type = "hq"
                    defense = 11
                elif (r, c) in ((0, 4), (1, 5)):
                    owner = "rival_b"
                    b_type = "warehouse" if (r, c) == (0, 4) else "office"
                    defense = 7
                elif (r, c) in ((2, 2), (3, 1)):
                    owner = "police"
                    b_type = "police"
                    defense = 14
                    scouted = True

                mult = BUILDING_TYPES[b_type]["income_mult"]
                income = int(district["base_income"] * mult)

                blocks.append(
                    {
                        "idx": idx,
                        "row": r,
                        "col": c,
                        "district_id": district["id"],
                        "owner": owner,
                        "type": b_type,
                        "income": income,
                        "defense": defense,
                        "scouted": scouted,
                        "level": 1,
                    }
                )

        crew = [dict(member) for member in INITIAL_CREW]
        return {
            "week": 1,
            "cash": 2400,
            "heat": 12,
            "reputation": 25,
            "blocks": blocks,
            "crew": crew,
            "game_over": False,
            "victory": False,
        }

    def _build_ui(self) -> None:
        """Buduje kompletny interfejs gry strategicznej SAKS."""
        self.win.title(
            self.t(
                "SAKS Beta — Syndykat 1929 (Strategia Miejska)",
                "SAKS Beta — Syndicate 1929 (City Strategy)",
            )
        )

        # --- Górny baner SAKS ---
        self.hero_canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=74,
            bg="#141e30",
            highlightthickness=0,
        )
        self.hero_canvas.pack(side="top", fill="x")
        self.hero_canvas.create_line(0, 72, self.width, 72, fill="#e09f3e", width=2)

        cx, cy = 44, 37
        self.banner_ring = self.hero_canvas.create_oval(
            cx - 24, cy - 24, cx + 24, cy + 24, outline="#38bdf8", width=2
        )
        self.hero_canvas.create_oval(
            cx - 17, cy - 17, cx + 17, cy + 17, fill="#1e2f4d", outline="#e09f3e", width=1.5
        )
        self.hero_canvas.create_rectangle(
            cx - 8, cy - 8, cx + 8, cy + 8, fill="#f4a261", outline="#f8fafc", width=1
        )

        self.banner_title_id = self.hero_canvas.create_text(
            84,
            23,
            text=self.t(
                "SYNDYKAT 1929 — STRATEGIA KONTROLI DZIELNIC",
                "SYNDICATE 1929 — DISTRICT CONTROL STRATEGY",
            ),
            anchor="w",
            fill="#f8fafc",
            font=("TkDefaultFont", 13, "bold"),
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            84,
            48,
            text=self.t(
                "Planuj tygodniowe rozkazy ekipy, rozwijaj legalne fronty i przejmuj miasto kwartał po kwartale",
                "Plan weekly crew orders, expand legal fronts, and take over the city block by block",
            ),
            anchor="w",
            fill="#cbd5e1",
            font=("TkDefaultFont", 9),
        )

        # --- Główny obszar ---
        body = tk.Frame(self.win, bg="#f5f1e8", padx=12, pady=8)
        body.pack(fill="both", expand=True)

        # Pasek zasobów u góry
        top_hud = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=5,
        )
        top_hud.pack(fill="x", pady=(0, 8))

        self.lbl_week = tk.Label(
            top_hud, text="", bg="#141e30", fg="#f8fafc", font=("Consolas", 9, "bold"), padx=8, pady=2
        )
        self.lbl_week.pack(side="left", padx=(0, 12))

        self.lbl_cash = tk.Label(
            top_hud, text="", bg="#e6f4ea", fg="#166534", font=("Consolas", 9, "bold"), padx=8, pady=2
        )
        self.lbl_cash.pack(side="left", padx=(0, 12))

        self.lbl_net = tk.Label(
            top_hud, text="", bg="#eef4fb", fg="#1a4b8c", font=("Consolas", 9, "bold"), padx=8, pady=2
        )
        self.lbl_net.pack(side="left", padx=(0, 12))

        self.lbl_heat = tk.Label(
            top_hud, text="", bg="#fef3c7", fg="#92400e", font=("Consolas", 9, "bold"), padx=8, pady=2
        )
        self.lbl_heat.pack(side="left", padx=(0, 12))

        self.lbl_territory = tk.Label(
            top_hud, text="", bg="#fffdf9", fg="#141e30", font=("Consolas", 9, "bold"), anchor="e"
        )
        self.lbl_territory.pack(side="right")

        # Kontener 2-kolumnowy: Lewa (Mapa + Kronika), Prawa (Inspektor Kwartału + Ekipa + Tura)
        cols_frame = tk.Frame(body, bg="#f5f1e8")
        cols_frame.pack(fill="both", expand=True)

        left_col = tk.Frame(cols_frame, bg="#f5f1e8", width=584)
        left_col.pack(side="left", fill="y", padx=(0, 10))
        left_col.pack_propagate(False)

        map_wrap = tk.Frame(
            left_col,
            bg="#141e30",
            highlightbackground="#2b4c7e",
            highlightthickness=2,
        )
        map_wrap.pack(pady=(0, 8))

        self.map_canvas = tk.Canvas(
            map_wrap,
            width=self.map_w,
            height=self.map_h,
            bg="#0f172a",
            highlightthickness=0,
            cursor="hand2",
        )
        self.map_canvas.pack()
        self.map_canvas.bind("<Button-1>", self._on_map_click)

        # Kronika wydarzeń tygodniowych
        log_card = tk.Frame(
            left_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=8,
            pady=6,
        )
        log_card.pack(fill="both", expand=True)

        self.lbl_log_title = tk.Label(
            log_card,
            text=self.t("RAPORT OPERACYJNY SYNDYKATU", "SYNDICATE OPERATIONS LOG"),
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_log_title.pack(fill="x", pady=(0, 2))

        log_scroll = tk.Scrollbar(log_card)
        log_scroll.pack(side="right", fill="y")

        self.log_text = tk.Text(
            log_card,
            height=6,
            wrap="word",
            bg="#fffdf9",
            fg="#1e293b",
            font=("Consolas", 8),
            relief="flat",
            yscrollcommand=log_scroll.set,
            state="disabled",
        )
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.configure(command=self.log_text.yview)

        self.log_text.tag_configure("head", foreground="#1a4b8c", font=("Consolas", 8, "bold"))
        self.log_text.tag_configure("good", foreground="#166534", font=("Consolas", 8, "bold"))
        self.log_text.tag_configure("bad", foreground="#991b1b", font=("Consolas", 8, "bold"))
        self.log_text.tag_configure("info", foreground="#334155", font=("Consolas", 8))

        # Prawa kolumna: Szczegóły wybranego kwartału + Ekipa + Akcje tury
        right_col = tk.Frame(cols_frame, bg="#f5f1e8")
        right_col.pack(side="left", fill="both", expand=True)

        # Karta wybranego kwartału
        block_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        block_card.pack(fill="x", pady=(0, 8))

        self.lbl_block_title = tk.Label(
            block_card,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 10, "bold"),
            anchor="w",
        )
        self.lbl_block_title.pack(fill="x")

        self.lbl_block_info = tk.Label(
            block_card,
            text="",
            bg="#f8f5ee",
            fg="#1e293b",
            font=("Consolas", 8),
            justify="left",
            anchor="w",
            padx=6,
            pady=5,
        )
        self.lbl_block_info.pack(fill="x", pady=(4, 6))

        # Przyciski rozkazów dla wybranego kwartału
        self.orders_frame = tk.Frame(block_card, bg="#fffdf9")
        self.orders_frame.pack(fill="x")

        self.btn_ord_extort = tk.Button(
            self.orders_frame,
            text="",
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            padx=8,
            pady=3,
            cursor="hand2",
            command=lambda: self._assign_order("extort"),
        )
        self.btn_ord_extort.pack(fill="x", pady=1)

        self.btn_ord_front = tk.Button(
            self.orders_frame,
            text="",
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            padx=8,
            pady=3,
            cursor="hand2",
            command=lambda: self._assign_order("front"),
        )
        self.btn_ord_front.pack(fill="x", pady=1)

        self.btn_ord_takeover = tk.Button(
            self.orders_frame,
            text="",
            bg="#991b1b",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            anchor="w",
            padx=8,
            pady=3,
            cursor="hand2",
            command=lambda: self._assign_order("takeover"),
        )
        self.btn_ord_takeover.pack(fill="x", pady=1)

        row_sub_ord = tk.Frame(self.orders_frame, bg="#fffdf9")
        row_sub_ord.pack(fill="x", pady=(2, 0))

        self.btn_ord_scout = tk.Button(
            row_sub_ord,
            text="",
            bg="#f8f5ee",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=lambda: self._assign_order("scout"),
        )
        self.btn_ord_scout.pack(side="left", expand=True, fill="x", padx=(0, 3))

        self.btn_ord_bribe = tk.Button(
            row_sub_ord,
            text="",
            bg="#fef3c7",
            fg="#92400e",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=lambda: self._assign_order("bribe"),
        )
        self.btn_ord_bribe.pack(side="left", expand=True, fill="x", padx=(3, 0))

        # Karta ekipy poruczników
        crew_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        crew_card.pack(fill="both", expand=True, pady=(0, 8))

        crew_top = tk.Frame(crew_card, bg="#fffdf9")
        crew_top.pack(fill="x", pady=(0, 4))

        self.lbl_crew_title = tk.Label(
            crew_top,
            text=self.t("EKIPA I PORUCZNICY", "CREW & LIEUTENANTS"),
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 8, "bold"),
            anchor="w",
        )
        self.lbl_crew_title.pack(side="left")

        self.btn_clear_order = tk.Button(
            crew_top,
            text=self.t("Cofnij rozkaz", "Clear Order"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 7),
            cursor="hand2",
            command=self._clear_selected_crew_order,
        )
        self.btn_clear_order.pack(side="right")

        self.crew_listbox = tk.Listbox(
            crew_card,
            height=5,
            bg="#f8f5ee",
            fg="#141e30",
            selectbackground="#1a4b8c",
            selectforeground="#ffffff",
            font=("Consolas", 8),
            relief="flat",
            activestyle="none",
        )
        self.crew_listbox.pack(fill="both", expand=True)
        self.crew_listbox.bind("<<ListboxSelect>>", self._on_crew_select)

        self.btn_hire = tk.Button(
            crew_card,
            text="",
            bg="#eef4fb",
            fg="#1a4b8c",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self._hire_selected_crew,
        )
        self.btn_hire.pack(fill="x", pady=(5, 0))

        # Karta sterowania tygodniem i systemem
        turn_card = tk.Frame(
            right_col,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        turn_card.pack(fill="x")

        self.btn_end_week = tk.Button(
            turn_card,
            text="",
            bg="#b45309",
            fg="#ffffff",
            activebackground="#d97706",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 10, "bold"),
            pady=5,
            cursor="hand2",
            command=self._end_week,
        )
        self.btn_end_week.pack(fill="x", pady=(0, 5))

        sys_row1 = tk.Frame(turn_card, bg="#fffdf9")
        sys_row1.pack(fill="x", pady=(0, 4))

        self.btn_save = tk.Button(
            sys_row1,
            text=self.t("Zapisz", "Save"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self.save_game,
        )
        self.btn_save.pack(side="left", expand=True, fill="x", padx=(0, 3))

        self.btn_load = tk.Button(
            sys_row1,
            text=self.t("Wczytaj", "Load"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            cursor="hand2",
            command=self.load_game,
        )
        self.btn_load.pack(side="left", expand=True, fill="x", padx=(3, 0))

        sys_row2 = tk.Frame(turn_card, bg="#fffdf9")
        sys_row2.pack(fill="x")

        self.btn_new = tk.Button(
            sys_row2,
            text=self.t("Nowa kampania", "New Campaign"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self._start_new_campaign,
        )
        self.btn_new.pack(side="left", expand=True, fill="x", padx=(0, 3))

        self.btn_lang = tk.Button(
            sys_row2,
            text="EN" if self.lang == "pl" else "PL",
            width=4,
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            cursor="hand2",
            command=self.toggle_language,
        )
        self.btn_lang.pack(side="left", padx=2)

        self.btn_close = tk.Button(
            sys_row2,
            text=self.t("Zamknij", "Close"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="left", expand=True, fill="x", padx=(3, 0))

    def _log(self, msg: str, tag: str = "info", clear: bool = False) -> None:
        self.log_text.configure(state="normal")
        if clear:
            self.log_text.delete("1.0", tk.END)
        self.log_text.insert(tk.END, msg + "\n", tag)
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")

    def toggle_language(self) -> None:
        """Przełącza język interfejsu (PL <-> EN) w locie."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.win.title(
            self.t(
                "SAKS Beta — Syndykat 1929 (Strategia Miejska)",
                "SAKS Beta — Syndicate 1929 (City Strategy)",
            )
        )
        self.hero_canvas.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "SYNDYKAT 1929 — STRATEGIA KONTROLI DZIELNIC",
                "SYNDICATE 1929 — DISTRICT CONTROL STRATEGY",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Planuj tygodniowe rozkazy ekipy, rozwijaj legalne fronty i przejmuj miasto kwartał po kwartale",
                "Plan weekly crew orders, expand legal fronts, and take over the city block by block",
            ),
        )
        self.lbl_log_title.configure(
            text=self.t("RAPORT OPERACYJNY SYNDYKATU", "SYNDICATE OPERATIONS LOG")
        )
        self.lbl_crew_title.configure(
            text=self.t("EKIPA I PORUCZNICY", "CREW & LIEUTENANTS")
        )
        self.btn_clear_order.configure(text=self.t("Cofnij rozkaz", "Clear Order"))
        self.btn_save.configure(text=self.t("Zapisz", "Save"))
        self.btn_load.configure(text=self.t("Wczytaj", "Load"))
        self.btn_new.configure(text=self.t("Nowa kampania", "New Campaign"))
        self.btn_close.configure(text=self.t("Zamknij", "Close"))
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")
        self._refresh_all_panels()

    def _start_new_campaign(self, silent: bool = False) -> None:
        self.state = self._create_new_state()
        self.selected_block_idx = 0
        self.selected_crew_idx = 0
        self._log(
            self.t(
                "=== TYDZIEŃ 1: NOWE OTWARCIE W PORT-CITY ===",
                "=== WEEK 1: A NEW START IN PORT-CITY ===",
            ),
            "head",
            clear=True,
        )
        self._log(
            self.t(
                "Kontrolujesz 3 kwartały w Dokach. Kliknij kwartał na mapie, wybierz porucznika z listy i przydziel rozkaz przed końcem tygodnia. Cel: przejmij 20 kwartałów lub zgromadź $25 000.",
                "You control 3 blocks in the Docks. Click a city block, select a lieutenant, and assign an order before ending the week. Goal: control 20 blocks or amass $25,000.",
            ),
            "info",
        )
        self._refresh_all_panels()
        if not silent:
            self.map_canvas.focus_set()

    def _calc_weekly_finance(self) -> tuple[int, int, int]:
        """Zwraca (przychody brutto, żołd ekipy, bilans netto)."""
        gross = 0
        for blk in self.state["blocks"]:
            if blk["owner"] == "player":
                gross += int(blk["income"] * (1.0 + (blk["level"] - 1) * 0.35))
        upkeep = sum(c["upkeep"] for c in self.state["crew"] if c["hired"])
        return gross, upkeep, gross - upkeep

    def _refresh_all_panels(self) -> None:
        """Aktualizuje pasek zasobów, kartę kwartału, listę ekipy i przyciski."""
        s = self.state
        gross, upkeep, net = self._calc_weekly_finance()
        player_blocks = sum(1 for b in s["blocks"] if b["owner"] == "player")

        self.lbl_week.configure(
            text=f"{self.t('TYDZIEŃ', 'WEEK')}: {s['week']}"
        )
        self.lbl_cash.configure(
            text=f"{self.t('KASA', 'CASH')}: ${s['cash']:,}"
        )
        sign = "+" if net >= 0 else ""
        self.lbl_net.configure(
            text=f"{self.t('BILANS/TYDZ.', 'NET/WK')}: {sign}${net:,} (+${gross}/-${upkeep})"
        )
        self.lbl_heat.configure(
            text=f"{self.t('POLICJA (HEAT)', 'POLICE HEAT')}: {s['heat']}%"
        )
        if s["heat"] >= 70:
            self.lbl_heat.configure(bg="#fee2e2", fg="#991b1b")
        elif s["heat"] >= 40:
            self.lbl_heat.configure(bg="#fef3c7", fg="#92400e")
        else:
            self.lbl_heat.configure(bg="#e6f4ea", fg="#166534")

        self.lbl_territory.configure(
            text=f"{self.t('KWARTAŁY', 'BLOCKS')}: {player_blocks}/30"
        )

        # Aktualizacja karty wybranego kwartału
        blk = s["blocks"][self.selected_block_idx]
        dist = next(d for d in DISTRICTS if d["id"] == blk["district_id"])
        dist_name = dist["pl"] if self.lang == "pl" else dist["en"]
        b_meta = BUILDING_TYPES[blk["type"]]
        b_name = b_meta["pl"] if self.lang == "pl" else b_meta["en"]
        o_meta = OWNER_STYLES[blk["owner"]]
        o_name = o_meta["pl"] if self.lang == "pl" else o_meta["en"]

        self.lbl_block_title.configure(
            text=f"[{blk['row'] + 1},{blk['col'] + 1}] {b_name} — {dist_name}"
        )

        est_income = int(blk["income"] * (1.0 + (blk["level"] - 1) * 0.35))
        def_str = (
            f"{blk['defense']}/15"
            if blk["scouted"] or blk["owner"] == "player"
            else self.t("? (wymaga zwiadu)", "? (scout needed)")
        )

        if self.lang == "pl":
            info_txt = (
                f"Kontrola: {o_name}\n"
                f"Dochód tyg.: ${est_income}  |  Poziom lokalu: {blk['level']}\n"
                f"Ochrona / Siła: {def_str}"
            )
        else:
            info_txt = (
                f"Control: {o_name}\n"
                f"Weekly Income: ${est_income}  |  Venue Level: {blk['level']}\n"
                f"Guard / Defense: {def_str}"
            )
        self.lbl_block_info.configure(text=info_txt)

        # Opisy przycisków rozkazów
        upgrade_cost = 450 * blk["level"]
        self.btn_ord_extort.configure(
            text=self.t(
                "1. Wymuś haracz / przejmij neutralny ($200)",
                "1. Extort protection / claim neutral ($200)",
            )
        )
        self.btn_ord_front.configure(
            text=self.t(
                f"2. Rozwiń legalny front (+dochód, -Heat) (${upgrade_cost})",
                f"2. Upgrade legal front (+income, -Heat) (${upgrade_cost})",
            )
        )
        self.btn_ord_takeover.configure(
            text=self.t(
                "3. Siłowe przejęcie kwartału rywala ($350)",
                "3. Hostile takeover of rival block ($350)",
            )
        )
        self.btn_ord_scout.configure(
            text=self.t("4. Zwiad / Sabotaż ($100)", "4. Scout / Sabotage ($100)")
        )
        self.btn_ord_bribe.configure(
            text=self.t("5. Opłać patrol (-18% Heat, $300)", "5. Bribe patrol (-18% Heat, $300)")
        )

        # Lista ekipy
        self.crew_listbox.delete(0, tk.END)
        for member in s["crew"]:
            if not member["hired"]:
                status = (
                    f"[{self.t('DO NAJMU', 'FOR HIRE')}: ${member['hire_cost']}]"
                )
            elif member["injured_weeks"] > 0:
                status = (
                    f"[{self.t('RANNY', 'INJURED')}: {member['injured_weeks']} tyg.]"
                    if self.lang == "pl"
                    else f"[INJURED: {member['injured_weeks']}w]"
                )
            elif member["order"] is not None:
                ord_o = member["order"]
                b_target = s["blocks"][ord_o["block_idx"]]
                status = f"-> [{b_target['row'] + 1},{b_target['col'] + 1}] {self._order_short_name(ord_o['type'])}"
            else:
                status = f"[{self.t('GOTOWY', 'READY')}]"

            stats_tag = f"S:{member['muscle']} C:{member['cunning']} I:{member['influence']}"
            self.crew_listbox.insert(tk.END, f"{member['name']} ({stats_tag}) {status}")

        if 0 <= self.selected_crew_idx < len(s["crew"]):
            self.crew_listbox.selection_set(self.selected_crew_idx)
            sel_m = s["crew"][self.selected_crew_idx]
            if not sel_m["hired"]:
                self.btn_hire.configure(
                    state="normal",
                    text=self.t(
                        f"Zatrudnij: {sel_m['name']} (Koszt: ${sel_m['hire_cost']}, Żołd: ${sel_m['upkeep']}/tyg.)",
                        f"Recruit: {sel_m['name']} (Cost: ${sel_m['hire_cost']}, Upkeep: ${sel_m['upkeep']}/wk)",
                    ),
                )
            else:
                role = sel_m["role_pl"] if self.lang == "pl" else sel_m["role_en"]
                self.btn_hire.configure(
                    state="disabled",
                    text=f"{role} — {self.t('Żołd', 'Upkeep')}: ${sel_m['upkeep']}/{self.t('tyg.', 'wk')}",
                )

        self.btn_end_week.configure(
            text=self.t(
                f"ZAKOŃCZ TYDZIEŃ {s['week']} I WYKONAJ ROZKAZY ▶",
                f"END WEEK {s['week']} & EXECUTE ORDERS ▶",
            ),
            state="disabled" if s["game_over"] else "normal",
        )

    def _order_short_name(self, order_type: str) -> str:
        mapping = {
            "extort": ("HARACZ", "EXTORT"),
            "front": ("FRONT", "FRONT"),
            "takeover": ("ATAK", "TAKEOVER"),
            "scout": ("ZWIAD", "SCOUT"),
            "bribe": ("ŁAPÓWKA", "BRIBE"),
        }
        pl_s, en_s = mapping.get(order_type, ("ROZKAZ", "ORDER"))
        return pl_s if self.lang == "pl" else en_s

    def _on_crew_select(self, _event: tk.Event) -> None:
        sel = self.crew_listbox.curselection()
        if sel:
            self.selected_crew_idx = int(sel[0])
            self._refresh_all_panels()

    def _hire_selected_crew(self) -> None:
        if self.state["game_over"]:
            return
        member = self.state["crew"][self.selected_crew_idx]
        if member["hired"]:
            return
        cost = member["hire_cost"]
        if self.state["cash"] < cost:
            self._log(
                self.t(
                    f"[KASA] Za mało środków na zatrudnienie ({member['name']}, koszt ${cost}).",
                    f"[CASH] Not enough funds to hire {member['name']} (${cost}).",
                ),
                "bad",
            )
            return
        self.state["cash"] -= cost
        member["hired"] = True
        self._log(
            self.t(
                f"[REKRUTACJA] {member['name']} dołącza do Twojego syndykatu (-${cost}).",
                f"[RECRUITED] {member['name']} joined your syndicate (-${cost}).",
            ),
            "good",
        )
        self._refresh_all_panels()

    def _clear_selected_crew_order(self) -> None:
        member = self.state["crew"][self.selected_crew_idx]
        if member["order"] is not None:
            refund = member["order"].get("cost", 0)
            self.state["cash"] += refund
            member["order"] = None
            self._log(
                self.t(
                    f"[ROZKAZ] Anulowano przydział dla {member['name']} (zwrot ${refund}).",
                    f"[ORDER] Cancelled assignment for {member['name']} (refunded ${refund}).",
                ),
                "info",
            )
            self._refresh_all_panels()

    def _assign_order(self, order_type: str) -> None:
        """Przydziela wybranemu porucznikowi rozkaz na aktywnym kwartale."""
        s = self.state
        if s["game_over"]:
            return

        member = s["crew"][self.selected_crew_idx]
        if not member["hired"]:
            self._log(
                self.t("[EKIPA] Najpierw zatrudnij wybraną osobę.", "[CREW] Recruit this person first."),
                "bad",
            )
            return
        if member["injured_weeks"] > 0:
            self._log(
                self.t(
                    f"[EKIPA] {member['name']} wraca do zdrowia po obrażeniach.",
                    f"[CREW] {member['name']} is recovering from injuries.",
                ),
                "bad",
            )
            return

        blk = s["blocks"][self.selected_block_idx]

        # Walidacja celu rozkazu
        if order_type == "extort" and blk["owner"] != "neutral":
            self._log(
                self.t(
                    "[CEL] Wymuszenie ochrony dotyczy tylko kwartałów niezależnych.",
                    "[TARGET] Extortion applies only to independent blocks.",
                ),
                "bad",
            )
            return
        if order_type == "front" and blk["owner"] != "player":
            self._log(
                self.t(
                    "[CEL] Legalny front możesz rozwinąć tylko w swoim kwartale.",
                    "[TARGET] Legal fronts can only be upgraded in your own blocks.",
                ),
                "bad",
            )
            return
        if order_type == "takeover" and blk["owner"] not in ("rival_a", "rival_b"):
            self._log(
                self.t(
                    "[CEL] Siłowe przejęcie służy do odbierania kwartałów rywalom.",
                    "[TARGET] Hostile takeover targets rival syndicate blocks.",
                ),
                "bad",
            )
            return
        if order_type == "scout" and blk["owner"] == "player":
            self._log(
                self.t(
                    "[CEL] Własny kwartał jest już w pełni rozpoznany.",
                    "[TARGET] Your own block is already fully scouted.",
                ),
                "bad",
            )
            return

        costs = {
            "extort": 200,
            "front": 450 * blk["level"],
            "takeover": 350,
            "scout": 100,
            "bribe": 300,
        }
        cost = costs[order_type]

        # Zwrot kosztu poprzedniego rozkazu tego porucznika, jeśli istniał
        prev_refund = member["order"]["cost"] if member["order"] else 0
        if s["cash"] + prev_refund < cost:
            self._log(
                self.t(
                    f"[KASA] Brak środków na operację (wymagane ${cost}).",
                    f"[CASH] Insufficient funds for operation (${cost} required).",
                ),
                "bad",
            )
            return

        s["cash"] = s["cash"] + prev_refund - cost
        member["order"] = {
            "type": order_type,
            "block_idx": blk["idx"],
            "cost": cost,
        }
        self._log(
            self.t(
                f"[PLAN] {member['name']} -> {self._order_short_name(order_type)} na [{blk['row'] + 1},{blk['col'] + 1}] (-${cost}).",
                f"[PLAN] {member['name']} -> {self._order_short_name(order_type)} at [{blk['row'] + 1},{blk['col'] + 1}] (-${cost}).",
            ),
            "info",
        )
        self._refresh_all_panels()

    def _end_week(self) -> None:
        """Rozstrzyga wszystkie rozkazy, ruchy rywali, policję i bilans tygodnia."""
        s = self.state
        if s["game_over"]:
            return

        self._log(
            self.t(
                f"\n=== PODSUMOWANIE TYGODNIA {s['week']} ===",
                f"\n=== WEEK {s['week']} RESOLUTION ===",
            ),
            "head",
        )

        # 1. Wykonanie rozkazów ekipy gracza
        for member in s["crew"]:
            if not member["hired"]:
                continue
            if member["injured_weeks"] > 0:
                member["injured_weeks"] -= 1
                continue
            if member["order"] is None:
                continue

            order = member["order"]
            member["order"] = None
            blk = s["blocks"][order["block_idx"]]
            otype = order["type"]

            if otype == "extort":
                if blk["owner"] != "neutral":
                    self._log(
                        self.t(
                            f"• {member['name']}: kwartał [{blk['row'] + 1},{blk['col'] + 1}] zmienił właściciela przed akcją.",
                            f"• {member['name']}: block [{blk['row'] + 1},{blk['col'] + 1}] changed hands beforehand.",
                        ),
                        "info",
                    )
                    continue
                score = member["muscle"] * 6 + member["influence"] * 5 + random.randint(1, 35)
                target = 45 + blk["defense"] * 3
                if score >= target:
                    blk["owner"] = "player"
                    blk["scouted"] = True
                    s["heat"] = min(100, s["heat"] + 4)
                    self._log(
                        self.t(
                            f"• SUKCES ({member['name']}): kwartał [{blk['row'] + 1},{blk['col'] + 1}] płaci teraz ochronę (+${blk['income']}/tyg.).",
                            f"• SUCCESS ({member['name']}): block [{blk['row'] + 1},{blk['col'] + 1}] now pays protection (+${blk['income']}/wk).",
                        ),
                        "good",
                    )
                else:
                    s["heat"] = min(100, s["heat"] + 3)
                    self._log(
                        self.t(
                            f"• PORAŻKA ({member['name']}): właściciele z [{blk['row'] + 1},{blk['col'] + 1}] odmówili płacenia.",
                            f"• FAILED ({member['name']}): owners at [{blk['row'] + 1},{blk['col'] + 1}] refused to pay.",
                        ),
                        "bad",
                    )

            elif otype == "front":
                if blk["owner"] == "player":
                    blk["level"] += 1
                    blk["defense"] = min(15, blk["defense"] + 1)
                    if blk["type"] == "shop":
                        blk["type"] = "club"
                    elif blk["type"] == "warehouse":
                        blk["type"] = "office"
                    s["heat"] = max(0, s["heat"] - 5)
                    self._log(
                        self.t(
                            f"• INWESTYCJA ({member['name']}): rozwinięto legalny front w [{blk['row'] + 1},{blk['col'] + 1}] (Poz. {blk['level']}, -5% Heat).",
                            f"• UPGRADE ({member['name']}): expanded legal front at [{blk['row'] + 1},{blk['col'] + 1}] (Lvl {blk['level']}, -5% Heat).",
                        ),
                        "good",
                    )

            elif otype == "scout":
                blk["scouted"] = True
                if blk["owner"] in ("rival_a", "rival_b") and member["cunning"] >= 6:
                    blk["defense"] = max(2, blk["defense"] - 2)
                    self._log(
                        self.t(
                            f"• ZWIAD I SABOTAŻ ({member['name']}): rozpoznano [{blk['row'] + 1},{blk['col'] + 1}] i osłabiono ochronę (-2).",
                            f"• SCOUT & SABOTAGE ({member['name']}): mapped [{blk['row'] + 1},{blk['col'] + 1}] and weakened guard (-2).",
                        ),
                        "good",
                    )
                else:
                    self._log(
                        self.t(
                            f"• ZWIAD ({member['name']}): zebrano pełne dane o kwartale [{blk['row'] + 1},{blk['col'] + 1}].",
                            f"• SCOUT ({member['name']}): gathered full intelligence on block [{blk['row'] + 1},{blk['col'] + 1}].",
                        ),
                        "info",
                    )

            elif otype == "bribe":
                drop = 12 + member["influence"] * 2
                s["heat"] = max(0, s["heat"] - drop)
                self._log(
                    self.t(
                        f"• UKŁAD ({member['name']}): opłacono patrole i urzędników (-{drop}% Heat).",
                        f"• BRIBE ({member['name']}): paid off patrols and officials (-{drop}% Heat).",
                    ),
                    "good",
                )

            elif otype == "takeover":
                if blk["owner"] not in ("rival_a", "rival_b"):
                    continue
                atk = member["muscle"] * 7 + member["cunning"] * 4 + random.randint(1, 35)
                defn = blk["defense"] * 8 + random.randint(1, 25)
                s["heat"] = min(100, s["heat"] + 10)
                if atk >= defn:
                    prev_owner = OWNER_STYLES[blk["owner"]]["pl" if self.lang == "pl" else "en"]
                    blk["owner"] = "player"
                    blk["scouted"] = True
                    blk["defense"] = max(4, blk["defense"] - 2)
                    self._log(
                        self.t(
                            f"• PRZEJĘCIE ({member['name']}): odbito kwartał [{blk['row'] + 1},{blk['col'] + 1}] z rąk ({prev_owner})!",
                            f"• TAKEOVER ({member['name']}): seized block [{blk['row'] + 1},{blk['col'] + 1}] from {prev_owner}!",
                        ),
                        "good",
                    )
                else:
                    member["injured_weeks"] = 2
                    self._log(
                        self.t(
                            f"• ODPARTY ATAK ({member['name']}): obrona w [{blk['row'] + 1},{blk['col'] + 1}] była zbyt silna (ranny na 2 tyg.).",
                            f"• REPELLED ({member['name']}): defense at [{blk['row'] + 1},{blk['col'] + 1}] held firm (injured for 2 wks).",
                        ),
                        "bad",
                    )

        # 2. Ruch rywali (ekspansja na neutralne kwartały co drugi tydzień)
        if s["week"] % 2 == 0:
            for rival_key in ("rival_a", "rival_b"):
                rival_blocks = [b for b in s["blocks"] if b["owner"] == rival_key]
                if not rival_blocks:
                    continue
                candidates = []
                for rb in rival_blocks:
                    for nb in s["blocks"]:
                        if nb["owner"] == "neutral" and abs(nb["row"] - rb["row"]) + abs(nb["col"] - rb["col"]) == 1:
                            candidates.append(nb)
                if candidates:
                    target_b = random.choice(candidates)
                    target_b["owner"] = rival_key
                    r_name = OWNER_STYLES[rival_key]["pl" if self.lang == "pl" else "en"]
                    self._log(
                        self.t(
                            f"• RYWALE: {r_name} rozszerza wpływy na kwartał [{target_b['row'] + 1},{target_b['col'] + 1}].",
                            f"• RIVALS: {r_name} expanded influence into block [{target_b['row'] + 1},{target_b['col'] + 1}].",
                        ),
                        "info",
                    )

        # 3. Nalot policji przy wysokim Heat
        if s["heat"] >= 65 and random.random() < (s["heat"] - 50) / 100.0:
            fine = min(s["cash"], random.randint(450, 900))
            s["cash"] -= fine
            s["heat"] = max(20, s["heat"] - 22)
            self._log(
                self.t(
                    f"• OBŁAWA POLICYJNA: konfiskata towaru i koszty prawne (-${fine}, Heat spada o 22%).",
                    f"• POLICE RAID: goods seized and legal fees incurred (-${fine}, Heat drops 22%).",
                ),
                "bad",
            )
        else:
            # Naturalne lekkie wygaszanie uwagi policji
            s["heat"] = max(0, s["heat"] - 2)

        # 4. Rozliczenie finansowe tygodnia
        gross, upkeep, net = self._calc_weekly_finance()
        s["cash"] += net
        s["week"] += 1

        self._log(
            self.t(
                f"• FINANSE: Przychód +${gross} | Żołd -${upkeep} | Bilans netto: {'+' if net >= 0 else ''}${net}.",
                f"• LEDGER: Gross +${gross} | Upkeep -${upkeep} | Net balance: {'+' if net >= 0 else ''}${net}.",
            ),
            "good" if net >= 0 else "bad",
        )

        self._check_end_conditions()
        self._refresh_all_panels()

    def _check_end_conditions(self) -> None:
        """Sprawdza warunki zwycięstwa lub przegranej kampanii."""
        s = self.state
        player_blocks = sum(1 for b in s["blocks"] if b["owner"] == "player")
        hq_alive = any(b["owner"] == "player" and b["type"] == "hq" for b in s["blocks"])

        if not hq_alive or player_blocks == 0:
            s["game_over"] = True
            self._log(
                self.t(
                    "\n=== KONIEC KAMPANII: UTRACONO KWATERĘ GŁÓWNĄ ===",
                    "\n=== CAMPAIGN OVER: HEADQUARTERS LOST ===",
                ),
                "bad",
            )
        elif s["cash"] < -1500:
            s["game_over"] = True
            self._log(
                self.t(
                    "\n=== KONIEC KAMPANII: BANKRUCTWO SYNDYKATU ===",
                    "\n=== CAMPAIGN OVER: SYNDICATE BANKRUPTCY ===",
                ),
                "bad",
            )
        elif s["heat"] >= 100:
            s["game_over"] = True
            self._log(
                self.t(
                    "\n=== KONIEC KAMPANII: AKT OSKARŻENIA FEDERALNEGO (100% HEAT) ===",
                    "\n=== CAMPAIGN OVER: FEDERAL INDICTMENT (100% HEAT) ===",
                ),
                "bad",
            )
        elif player_blocks >= 20 or s["cash"] >= 25000:
            s["game_over"] = True
            s["victory"] = True
            self._log(
                self.t(
                    f"\n=== ZWYCIĘSTWO! W tygodniu {s['week']} przejąłeś kontrolę nad Port-City ({player_blocks}/30 kwartałów, ${s['cash']:,})! ===",
                    f"\n=== VICTORY! By Week {s['week']} you seized control of Port-City ({player_blocks}/30 blocks, ${s['cash']:,})! ===",
                ),
                "good",
            )

    def _on_map_click(self, event: tk.Event) -> None:
        """Wybiera kliknięty kwartał na siatce miasta."""
        pad_x = 18
        pad_y = 26
        street = 8
        cell_w = (self.map_w - 2 * pad_x - (self.cols - 1) * street) / self.cols
        cell_h = (self.map_h - pad_y - 16 - (self.rows - 1) * street) / self.rows

        for blk in self.state["blocks"]:
            x0 = pad_x + blk["col"] * (cell_w + street)
            y0 = pad_y + blk["row"] * (cell_h + street)
            if x0 <= event.x <= x0 + cell_w and y0 <= event.y <= y0 + cell_h:
                self.selected_block_idx = blk["idx"]
                self._refresh_all_panels()
                return

    def _render_map(self) -> None:
        """Renderuje siatkę miasta, dzielnice, budynki i ruch uliczny."""
        c = self.map_canvas
        if not c.winfo_exists():
            return
        c.delete("all")

        # Tło rzeki wzdłuż lewej krawędzi (Doki)
        c.create_rectangle(0, 0, 12, self.map_h, fill="#0c2d48", outline="")
        c.create_text(
            self.map_w / 2,
            12,
            text=self.t(
                "PORT-CITY (1929) — KLIKNIJ KWARTAŁ, ABY WYBRAĆ CEL OPERACJI",
                "PORT-CITY (1929) — CLICK ANY BLOCK TO SELECT OPERATION TARGET",
            ),
            fill="#cbd5e1",
            font=("Consolas", 8, "bold"),
        )

        pad_x = 18
        pad_y = 26
        street = 8
        cell_w = (self.map_w - 2 * pad_x - (self.cols - 1) * street) / self.cols
        cell_h = (self.map_h - pad_y - 16 - (self.rows - 1) * street) / self.rows

        # Animowane auta / patrole na ulicach
        for v in self.vehicles:
            if v["axis"] == "h":
                row_lane = (v["lane"] % (self.rows - 1)) + 1
                vy = pad_y + row_lane * (cell_h + street) - street / 2.0
                vx = v["pos"] % self.map_w
                c.create_rectangle(vx - 3, vy - 1.5, vx + 3, vy + 1.5, fill=v["color"], outline="")
            else:
                col_lane = (v["lane"] % (self.cols - 1)) + 1
                vx = pad_x + col_lane * (cell_w + street) - street / 2.0
                vy = 24 + (v["pos"] % (self.map_h - 32))
                c.create_rectangle(vx - 1.5, vy - 3, vx + 1.5, vy + 3, fill=v["color"], outline="")

        # Zbiór kwartałów z zaplanowanymi na ten tydzień rozkazami
        planned_blocks = {
            m["order"]["block_idx"]
            for m in self.state["crew"]
            if m["hired"] and m["order"] is not None
        }

        for blk in self.state["blocks"]:
            x0 = pad_x + blk["col"] * (cell_w + street)
            y0 = pad_y + blk["row"] * (cell_h + street)
            x1 = x0 + cell_w
            y1 = y0 + cell_h

            ostyle = OWNER_STYLES[blk["owner"]]
            is_sel = blk["idx"] == self.selected_block_idx
            border_col = "#f8fafc" if is_sel else ostyle["outline"]
            border_w = 2.6 if is_sel else 1.4

            c.create_rectangle(
                x0, y0, x1, y1,
                fill=ostyle["fill"],
                outline=border_col,
                width=border_w,
            )

            # Górny pasek nagłówka kwartału
            c.create_rectangle(x0 + 2, y0 + 2, x1 - 2, y0 + 15, fill="#0b1120", outline="")
            coord_lbl = f"{blk['row'] + 1},{blk['col'] + 1}"
            c.create_text(x0 + 6, y0 + 8, text=coord_lbl, anchor="w", fill="#94a3b8", font=("Consolas", 7))

            est_inc = int(blk["income"] * (1.0 + (blk["level"] - 1) * 0.35))
            if blk["owner"] != "police":
                c.create_text(
                    x1 - 5, y0 + 8,
                    text=f"${est_inc}",
                    anchor="e",
                    fill="#86efac" if blk["owner"] == "player" else "#cbd5e1",
                    font=("Consolas", 7, "bold"),
                )

            # Etykieta budynku
            b_meta = BUILDING_TYPES[blk["type"]]
            b_short = b_meta["short_pl"] if self.lang == "pl" else b_meta["short_en"]
            c.create_text(
                (x0 + x1) / 2,
                (y0 + y1) / 2 + 2,
                text=b_short,
                fill="#f8fafc",
                font=("Consolas", 8, "bold"),
            )

            # Dolny status (poziom lub znacznik aktywnego rozkazu)
            if blk["idx"] in planned_blocks:
                c.create_text(
                    (x0 + x1) / 2,
                    y1 - 9,
                    text=self.t("★ ROZKAZ", "★ ORDER"),
                    fill="#fde047",
                    font=("Consolas", 7, "bold"),
                )
            elif blk["owner"] == "player":
                c.create_text(
                    (x0 + x1) / 2,
                    y1 - 9,
                    text=f"LVL {blk['level']}",
                    fill="#6ee7b7",
                    font=("Consolas", 7),
                )

    def _animate(self) -> None:
        """Pętla animacji banera SAKS i ruchu pojazdów na mapie."""
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return

            self.anim_phase += 0.08
            r = 23.0 + 1.8 * math.sin(self.anim_phase)
            self.hero_canvas.coords(self.banner_ring, 44 - r, 37 - r, 44 + r, 37 + r)

            for v in self.vehicles:
                v["pos"] = (v["pos"] + v["speed"] * 0.05) % 600.0

            self._render_map()
            self.win.after(50, self._animate)
        except tk.TclError:
            self.running = False

    def save_game(self) -> None:
        """Zapisuje bieżącą kampanię do pliku JSON."""
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            payload = {
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "state": self.state,
            }
            SAVE_PATH.write_text(
                json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
            )
            self._log(
                self.t(
                    f"[ZAPIS] Stan kampanii zapisano ({payload['saved_at']}).",
                    f"[SAVE] Campaign state saved ({payload['saved_at']}).",
                ),
                "good",
            )
        except OSError as err:
            self._log(
                self.t(f"[BŁĄD ZAPISU] {err}", f"[SAVE ERROR] {err}"),
                "bad",
            )

    def load_game(self) -> None:
        """Wczytuje zapisaną kampanię z pliku JSON."""
        if not SAVE_PATH.exists():
            self._log(
                self.t("[BRAK ZAPISU] Nie znaleziono pliku zapisu.", "[NO SAVE] No save file found."),
                "bad",
            )
            return
        try:
            raw = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
            loaded = raw.get("state")
            if not isinstance(loaded, dict) or "blocks" not in loaded or "crew" not in loaded:
                raise ValueError("Invalid save structure")
            self.state = loaded
            self.selected_block_idx = 0
            self.selected_crew_idx = 0
            self._log(
                self.t(
                    f"=== WCZYTANO KAMPANIĘ ({raw.get('saved_at', '')}) ===",
                    f"=== CAMPAIGN LOADED ({raw.get('saved_at', '')}) ===",
                ),
                "head",
                clear=True,
            )
            self._refresh_all_panels()
        except (OSError, ValueError, json.JSONDecodeError) as err:
            self._log(
                self.t(f"[BŁĄD ODCZYTU] {err}", f"[LOAD ERROR] {err}"),
                "bad",
            )


def open_gangsters_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera grę strategiczną Syndykat 1929 w wersji polskiej."""
    game = SaksGangstersStrategy(parent, lang="pl")
    if parent is None:
        game.win.mainloop()


def open_gangsters_en(parent: tk.Misc | None = None) -> None:
    """Opens the Syndicate 1929 strategy game in English."""
    game = SaksGangstersStrategy(parent, lang="en")
    if parent is None:
        game.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    game = SaksGangstersStrategy(parent=None, lang=lang)
    game.win.mainloop()


if __name__ == "__main__":
    main()