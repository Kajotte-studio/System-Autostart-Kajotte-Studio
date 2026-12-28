#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Game Module: Obsidian Miner (Minesweeper)
Author / Autor: Kajotte Studio (https://kajotte-studio.com)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Minimalistyczna gra logiczna Saper z wektorową planszą Canvas, trzema
     poziomami trudności, zapisem rekordów w data/ i weryfikacją SAKS_SESSION_KEY.
[EN] Minimalist Minesweeper logic game with a vector Canvas board, three
     difficulty levels, record tracking in data/, and SAKS_SESSION_KEY guard.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import argparse
import json
import os
from pathlib import Path
import random
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox


# Systemowe ścieżki zapisu danych / System data storage paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "minesweeper_scores.json"

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
TILE_HIDDEN = "#243042"
TILE_HIDDEN_HOVER = "#2e3d54"
TILE_REVEALED = "#131923"
TILE_DETONATED = "#dc2626"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BORDER_COLOR = "#334155"

# Kolory cyfr sąsiedztwa (1-8) / Neighbor count number colors (1-8)
NUMBER_COLORS = {
    1: "#38bdf8",
    2: "#4ade80",
    3: "#f87171",
    4: "#a78bfa",
    5: "#fbbf24",
    6: "#2dd4bf",
    7: "#f472b6",
    8: "#cbd5e1"
}

# Konfiguracja poziomów trudności / Difficulty presets
DIFFICULTIES = {
    "easy": {"rows": 9, "cols": 9, "mines": 10, "cell_size": 36},
    "medium": {"rows": 14, "cols": 14, "mines": 30, "cell_size": 28},
    "expert": {"rows": 16, "cols": 22, "mines": 65, "cell_size": 24}
}

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Saper Obsidian",
        "subtitle": "Odkryj wszystkie bezpieczne pola, oznaczając miny flagami",
        "btn_close": "Zamknij",
        "mines_left": "Pozostałe miny:",
        "timer_label": "Czas:",
        "btn_new_game": "Nowa gra",
        "diff_header": "Poziom trudności",
        "diff_easy": "Łatwy (9×9 / 10)",
        "diff_medium": "Średni (14×14 / 30)",
        "diff_expert": "Ekspert (16×22 / 65)",
        "controls_header": "Sterowanie",
        "ctrl_left": "Lewy przycisk — odkryj pole (lub sąsiadów cyfry)",
        "ctrl_right": "Prawy przycisk — postaw lub zdejmij flagę",
        "ctrl_safe": "Pierwsze kliknięcie jest zawsze bezpieczne",
        "stats_header": "Statystyki i rekordy",
        "stat_played": "Rozegrane gry:",
        "stat_won": "Wygrane plansze:",
        "stat_best_easy": "Rekord Łatwy:",
        "stat_best_medium": "Rekord Średni:",
        "stat_best_expert": "Rekord Ekspert:",
        "stat_none": "—",
        "btn_reset_stats": "Resetuj",
        "status_ready": "Kliknij dowolne pole na planszy, aby rozpocząć.",
        "status_playing": "Skanowanie pola w toku... Oznaczaj podejrzane sektory.",
        "status_won": "Plansza oczyszczona! Czas końcowy: ",
        "status_lost": "Detonacja miny! Kliknij Nowa gra, aby spróbować ponownie.",
        "confirm_reset_title": "Reset statystyk",
        "confirm_reset_msg": "Czy na pewno wyzerować zapisane wyniki w data/minesweeper_scores.json?"
    },
    "en": {
        "title": "SAKS Beta — Obsidian Miner",
        "subtitle": "Reveal all safe tiles while marking hidden mines with flags",
        "btn_close": "Close",
        "mines_left": "Mines left:",
        "timer_label": "Time:",
        "btn_new_game": "New Game",
        "diff_header": "Difficulty Level",
        "diff_easy": "Easy (9×9 / 10)",
        "diff_medium": "Medium (14×14 / 30)",
        "diff_expert": "Expert (16×22 / 65)",
        "controls_header": "Controls",
        "ctrl_left": "Left click — reveal tile (or chord around number)",
        "ctrl_right": "Right click — place or remove flag",
        "ctrl_safe": "Your first click is always guaranteed safe",
        "stats_header": "Stats & Records",
        "stat_played": "Games played:",
        "stat_won": "Boards cleared:",
        "stat_best_easy": "Best Easy:",
        "stat_best_medium": "Best Medium:",
        "stat_best_expert": "Best Expert:",
        "stat_none": "—",
        "btn_reset_stats": "Reset",
        "status_ready": "Click any tile on the board to begin.",
        "status_playing": "Scanning field... Flag suspected mine sectors.",
        "status_won": "Board cleared! Final time: ",
        "status_lost": "Mine detonated! Click New Game to try again.",
        "confirm_reset_title": "Reset Statistics",
        "confirm_reset_msg": "Are you sure you want to clear saved scores in data/minesweeper_scores.json?"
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
                Path(__file__).resolve().parent / "login.py"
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


def _default_stats():
    """
    [PL] Zwraca domyślną strukturę statystyk i rekordów czasowych.
    [EN] Returns default statistics and best-time records structure.
    """
    return {
        "games_played": 0,
        "games_won": 0,
        "best_easy": None,
        "best_medium": None,
        "best_expert": None
    }


def _load_stats():
    """
    [PL] Wczytuje wyniki z systemowego pliku data/minesweeper_scores.json.
    [EN] Loads scores from the system file data/minesweeper_scores.json.
    """
    stats = _default_stats()
    if not DATA_FILE.exists():
        return stats
    try:
        with DATA_FILE.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if isinstance(loaded, dict):
            for key in stats:
                if key in loaded:
                    stats[key] = loaded[key]
    except (OSError, json.JSONDecodeError):
        pass
    return stats


def _save_stats(stats):
    """
    [PL] Zapisuje statystyki i rekordy w katalogu data/ projektu SAKS Beta.
    [EN] Saves statistics and records into the SAKS Beta data/ directory.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as handle:
        json.dump(stats, handle, ensure_ascii=False, indent=4)


class ObsidianMinerApp:
    """
    [PL] Główne okno gry Saper Obsidian dla systemu SAKS Beta.
    [EN] Main window class for the Obsidian Miner game in SAKS Beta.
    """

    def __init__(self, root, lang="pl"):
        """[PL] Inicjalizuje stan gry i interfejs graficzny. / [EN] Initializes game state and GUI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"
        self.stats = _load_stats()

        self.difficulty = "easy"
        self.rows = 9
        self.cols = 9
        self.total_mines = 10
        self.cell_size = 36

        self.mines = set()
        self.revealed = set()
        self.flagged = set()
        self.adjacent = {}
        self.detonated_cell = None
        self.hover_cell = None

        self.first_click = True
        self.game_over = False
        self.game_won = False
        self.elapsed_seconds = 0
        self.timer_job = None

        self.var_mines_left = tk.StringVar(value="010")
        self.var_timer = tk.StringVar(value="000 s")

        self._configure_window()
        self._build_ui()
        self._start_new_game()

    def _t(self, key):
        """[PL] Zwraca etykietę z aktywnego słownika języka. / [EN] Returns label from active language dict."""
        return UI_TEXTS[self.lang][key]

    def _configure_window(self):
        """[PL] Ustawia tytuł, wymiary i tło głównego okna. / [EN] Configures main window title, size, and background."""
        self.root.title(self._t("title"))
        self.root.geometry("930x660")
        self.root.minsize(850, 600)
        self.root.configure(bg=BG_MAIN)
        self.root.protocol("WM_DELETE_WINDOW", self._close_module)

    def _build_ui(self):
        """[PL] Tworzy układ nagłówka, paska liczników, płótna planszy i panelu bocznego. / [EN] Builds header, HUD bar, board canvas, and sidebar."""
        # Górny nagłówek / Top header
        header_frame = tk.Frame(self.root, bg=BG_MAIN)
        header_frame.pack(fill="x", padx=20, pady=(14, 8))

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
            command=self._close_module
        )
        self.btn_close.pack(side="left")

        # Pasek liczników min, czasu i przycisku nowej gry / HUD bar for mines, timer, and new game button
        hud_bar = tk.Frame(
            self.root,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        hud_bar.pack(fill="x", padx=20, pady=(0, 12))

        mines_box = tk.Frame(hud_bar, bg=BG_CARD)
        mines_box.pack(side="left", padx=16, pady=8)

        self.lbl_mines_title = tk.Label(
            mines_box,
            text=self._t("mines_left"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_mines_title.pack(side="left", padx=(0, 8))

        tk.Label(
            mines_box,
            textvariable=self.var_mines_left,
            font=("Consolas", 12, "bold"),
            fg="#f87171",
            bg=BG_PANEL,
            padx=10,
            pady=3
        ).pack(side="left")

        timer_box = tk.Frame(hud_bar, bg=BG_CARD)
        timer_box.pack(side="left", padx=20, pady=8)

        self.lbl_timer_title = tk.Label(
            timer_box,
            text=self._t("timer_label"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_timer_title.pack(side="left", padx=(0, 8))

        tk.Label(
            timer_box,
            textvariable=self.var_timer,
            font=("Consolas", 12, "bold"),
            fg=ACCENT,
            bg=BG_PANEL,
            padx=10,
            pady=3
        ).pack(side="left")

        self.btn_new_game = tk.Button(
            hud_bar,
            text=self._t("btn_new_game"),
            font=("Segoe UI", 9, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            relief="flat",
            padx=14,
            pady=5,
            cursor="hand2",
            command=self._start_new_game
        )
        self.btn_new_game.pack(side="right", padx=16, pady=8)

        # Główny obszar roboczy / Main workspace
        workspace = tk.Frame(self.root, bg=BG_MAIN)
        workspace.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # Lewa karta: wyśrodkowane płótno planszy / Left card: centered board canvas
        board_card = tk.Frame(
            workspace,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        board_card.pack(side="left", fill="both", expand=True, padx=(0, 12))

        board_center = tk.Frame(board_card, bg=BG_CARD)
        board_center.pack(expand=True)

        self.canvas = tk.Canvas(
            board_center,
            bg=BG_PANEL,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            cursor="hand2"
        )
        self.canvas.pack(padx=12, pady=12)

        self.canvas.bind("<Button-1>", self._on_left_click)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<Button-2>", self._on_right_click)
        self.canvas.bind("<Control-Button-1>", self._on_right_click)
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<Leave>", self._on_mouse_leave)

        # Prawa kolumna boczna / Right sidebar column
        right_col = tk.Frame(workspace, bg=BG_MAIN, width=310)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        # Karta wyboru poziomu trudności / Difficulty selection card
        diff_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        diff_card.pack(fill="x", pady=(0, 10))

        self.lbl_diff_header = tk.Label(
            diff_card,
            text=self._t("diff_header"),
            font=("Segoe UI", 10, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_diff_header.pack(fill="x", padx=12, pady=(10, 6))

        self.diff_buttons = {}
        diff_keys = [("easy", "diff_easy"), ("medium", "diff_medium"), ("expert", "diff_expert")]
        for idx, (level, text_key) in enumerate(diff_keys):
            btn = tk.Button(
                diff_card,
                text=self._t(text_key),
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                anchor="w",
                padx=12,
                pady=6,
                cursor="hand2",
                command=lambda lvl=level: self._set_difficulty(lvl)
            )
            btn.pack(fill="x", padx=12, pady=(2, 10 if idx == len(diff_keys) - 1 else 3))
            self.diff_buttons[level] = (btn, text_key)

        # Karta statusu i sterowania / Status & controls card
        info_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        info_card.pack(fill="x", pady=(0, 10))

        self.lbl_status = tk.Label(
            info_card,
            text="",
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT,
            bg=BG_PANEL,
            wraplength=275,
            justify="left",
            padx=10,
            pady=8
        )
        self.lbl_status.pack(fill="x", padx=12, pady=(10, 8))

        self.lbl_controls_header = tk.Label(
            info_card,
            text=self._t("controls_header"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_controls_header.pack(fill="x", padx=12, pady=(2, 4))

        self.lbl_ctrl_left = tk.Label(
            info_card,
            text=f"• {self._t('ctrl_left')}",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            wraplength=280,
            justify="left",
            anchor="w"
        )
        self.lbl_ctrl_left.pack(fill="x", padx=12, pady=1)

        self.lbl_ctrl_right = tk.Label(
            info_card,
            text=f"• {self._t('ctrl_right')}",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            wraplength=280,
            justify="left",
            anchor="w"
        )
        self.lbl_ctrl_right.pack(fill="x", padx=12, pady=1)

        self.lbl_ctrl_safe = tk.Label(
            info_card,
            text=f"• {self._t('ctrl_safe')}",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            wraplength=280,
            justify="left",
            anchor="w"
        )
        self.lbl_ctrl_safe.pack(fill="x", padx=12, pady=(1, 10))

        # Karta statystyk i rekordów czasowych / Stats and best-time records card
        stats_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        stats_card.pack(fill="x")

        stats_top = tk.Frame(stats_card, bg=BG_CARD)
        stats_top.pack(fill="x", padx=12, pady=(10, 6))

        self.lbl_stats_header = tk.Label(
            stats_top,
            text=self._t("stats_header"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_stats_header.pack(side="left")

        self.btn_reset_stats = tk.Button(
            stats_top,
            text=self._t("btn_reset_stats"),
            font=("Segoe UI", 7, "bold"),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._reset_stats
        )
        self.btn_reset_stats.pack(side="right")

        self.stat_labels = {}
        stat_keys = ["stat_played", "stat_won", "stat_best_easy", "stat_best_medium", "stat_best_expert"]
        for idx, key in enumerate(stat_keys):
            row = tk.Frame(stats_card, bg=BG_CARD)
            row.pack(fill="x", padx=12, pady=(2, 10 if idx == len(stat_keys) - 1 else 2))
            lbl_name = tk.Label(row, text=self._t(key), font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD)
            lbl_name.pack(side="left")
            lbl_val = tk.Label(row, text="0", font=("Consolas", 8, "bold"), fg=ACCENT, bg=BG_CARD)
            lbl_val.pack(side="right")
            self.stat_labels[key] = (lbl_name, lbl_val)

    def _close_module(self):
        """[PL] Zatrzymuje licznik czasu i zamyka okno modułu. / [EN] Stops timer and closes module window."""
        self._stop_timer()
        self.root.destroy()

    def _toggle_language(self):
        """[PL] Przełącza język interfejsu między PL i EN bez restartu. / [EN] Switches UI language between PL and EN dynamically."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.lbl_mines_title.config(text=self._t("mines_left"))
        self.lbl_timer_title.config(text=self._t("timer_label"))
        self.btn_new_game.config(text=self._t("btn_new_game"))
        self.lbl_diff_header.config(text=self._t("diff_header"))
        self.lbl_controls_header.config(text=self._t("controls_header"))
        self.lbl_ctrl_left.config(text=f"• {self._t('ctrl_left')}")
        self.lbl_ctrl_right.config(text=f"• {self._t('ctrl_right')}")
        self.lbl_ctrl_safe.config(text=f"• {self._t('ctrl_safe')}")
        self.lbl_stats_header.config(text=self._t("stats_header"))
        self.btn_reset_stats.config(text=self._t("btn_reset_stats"))

        for _, (btn, text_key) in self.diff_buttons.items():
            btn.config(text=self._t(text_key))

        for key, (lbl_name, _) in self.stat_labels.items():
            lbl_name.config(text=self._t(key))

        self._refresh_status()
        self._refresh_stats_ui()

    def _set_difficulty(self, level):
        """[PL] Ustawia wybrany poziom trudności i uruchamia nową planszę. / [EN] Sets chosen difficulty and starts a new board."""
        if level in DIFFICULTIES:
            self.difficulty = level
            self._start_new_game()

    def _stop_timer(self):
        """[PL] Anuluje zaplanowane tyknięcie zegara. / [EN] Cancels scheduled timer callback."""
        if self.timer_job is not None:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None

    def _tick_timer(self):
        """[PL] Zwiększa licznik czasu gry co 1 sekundę. / [EN] Increments game elapsed timer every 1 second."""
        if self.game_over or self.first_click or not self.root.winfo_exists():
            self.timer_job = None
            return
        self.elapsed_seconds = min(self.elapsed_seconds + 1, 999)
        self.var_timer.set(f"{self.elapsed_seconds:03d} s")
        self.timer_job = self.root.after(1000, self._tick_timer)

    def _start_new_game(self):
        """[PL] Resetuje stan planszy dla bieżącego poziomu trudności. / [EN] Resets board state for the active difficulty."""
        self._stop_timer()

        cfg = DIFFICULTIES[self.difficulty]
        self.rows = cfg["rows"]
        self.cols = cfg["cols"]
        self.total_mines = cfg["mines"]
        self.cell_size = cfg["cell_size"]

        self.mines = set()
        self.revealed = set()
        self.flagged = set()
        self.adjacent = {}
        self.detonated_cell = None
        self.hover_cell = None

        self.first_click = True
        self.game_over = False
        self.game_won = False
        self.elapsed_seconds = 0

        self.var_timer.set("000 s")
        self._update_mines_counter()

        # Aktualizacja stylu przycisków trudności / Update difficulty button styles
        for lvl, (btn, _) in self.diff_buttons.items():
            if lvl == self.difficulty:
                btn.config(bg=ACCENT, fg=BG_MAIN)
            else:
                btn.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

        canvas_w = self.cols * self.cell_size
        canvas_h = self.rows * self.cell_size
        self.canvas.config(width=canvas_w, height=canvas_h)

        self._render_board()
        self._refresh_status()
        self._refresh_stats_ui()

    def _get_neighbors(self, row, col):
        """[PL] Zwraca listę sąsiednich pól w granicach planszy. / [EN] Returns valid neighbor coordinates on the board."""
        neighbors = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    neighbors.append((nr, nc))
        return neighbors

    def _generate_mines(self, safe_row, safe_col):
        """
        [PL] Rozmieszcza miny losowo, gwarantując bezpieczeństwo pierwszego kliknięcia
             oraz jego bezpośredniego otoczenia.
        [EN] Randomly places mines while guaranteeing safety for the first clicked
             cell and its immediate neighbors.
        """
        safe_zone = {(safe_row, safe_col)} | set(self._get_neighbors(safe_row, safe_col))
        all_cells = [(r, c) for r in range(self.rows) for c in range(self.cols)]
        candidates = [cell for cell in all_cells if cell not in safe_zone]

        if len(candidates) < self.total_mines:
            candidates = [cell for cell in all_cells if cell != (safe_row, safe_col)]

        self.mines = set(random.sample(candidates, self.total_mines))
        self.adjacent = {}

        for r in range(self.rows):
            for c in range(self.cols):
                if (r, c) not in self.mines:
                    count = sum(1 for nb in self._get_neighbors(r, c) if nb in self.mines)
                    self.adjacent[(r, c)] = count

    def _cell_from_event(self, event):
        """[PL] Przelicza współrzędne kursora na indeksy (wiersz, kolumna). / [EN] Converts mouse coordinates to (row, col)."""
        col = event.x // self.cell_size
        row = event.y // self.cell_size
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return row, col
        return None

    def _on_mouse_move(self, event):
        """[PL] Podświetla zakryte pole pod kursorem myszy. / [EN] Highlights hidden tile under mouse cursor."""
        if self.game_over:
            return
        cell = self._cell_from_event(event)
        if cell != self.hover_cell:
            self.hover_cell = cell
            self._render_board()

    def _on_mouse_leave(self, _event):
        """[PL] Usuwa podświetlenie po opuszczeniu planszy przez kursor. / [EN] Clears hover highlight when cursor leaves canvas."""
        if self.hover_cell is not None:
            self.hover_cell = None
            self._render_board()

    def _on_left_click(self, event):
        """[PL] Obsługuje odkrycie pola lub szybkie odkrycie sąsiadów cyfry. / [EN] Handles tile reveal or chording around a revealed number."""
        if self.game_over:
            return
        cell = self._cell_from_event(event)
        if cell is None:
            return

        row, col = cell
        if (row, col) in self.flagged:
            return

        if self.first_click:
            self.first_click = False
            self._generate_mines(row, col)
            self._refresh_status()
            self.timer_job = self.root.after(1000, self._tick_timer)

        if (row, col) in self.revealed:
            self._chord_reveal(row, col)
        else:
            self._reveal_cell(row, col)

        self._render_board()

    def _on_right_click(self, event):
        """[PL] Stawia lub zdejmuje flagę na zakrytym polu. / [EN] Toggles flag marker on a hidden tile."""
        if self.game_over:
            return
        cell = self._cell_from_event(event)
        if cell is None or cell in self.revealed:
            return

        if cell in self.flagged:
            self.flagged.remove(cell)
        else:
            self.flagged.add(cell)

        self._update_mines_counter()
        self._render_board()

    def _chord_reveal(self, row, col):
        """
        [PL] Odkrywa sąsiednie nieoznaczone pola, gdy liczba flag wokół cyfry
             zgadza się z liczbą sąsiednich min.
        [EN] Reveals unflagged neighbors when adjacent flag count matches the tile's number.
        """
        needed = self.adjacent.get((row, col), 0)
        if needed <= 0:
            return
        neighbors = self._get_neighbors(row, col)
        flag_count = sum(1 for nb in neighbors if nb in self.flagged)
        if flag_count == needed:
            for nr, nc in neighbors:
                if (nr, nc) not in self.flagged and (nr, nc) not in self.revealed:
                    self._reveal_cell(nr, nc)
                    if self.game_over:
                        break

    def _reveal_cell(self, start_row, start_col):
        """
        [PL] Odkrywa pole oraz kaskadowo puste obszary (algorytm iteracyjny).
        [EN] Reveals a tile and flood-fills empty regions iteratively.
        """
        if (start_row, start_col) in self.mines:
            self.detonated_cell = (start_row, start_col)
            self._finish_game(won=False)
            return

        stack = [(start_row, start_col)]
        while stack:
            r, c = stack.pop()
            if (r, c) in self.revealed or (r, c) in self.flagged:
                continue
            self.revealed.add((r, c))

            if self.adjacent.get((r, c), 0) == 0:
                for nr, nc in self._get_neighbors(r, c):
                    if (nr, nc) not in self.revealed and (nr, nc) not in self.flagged and (nr, nc) not in self.mines:
                        stack.append((nr, nc))

        total_safe = (self.rows * self.cols) - self.total_mines
        if len(self.revealed) >= total_safe:
            self._finish_game(won=True)

    def _finish_game(self, won):
        """[PL] Kończy rozgrywkę, zatrzymuje czas i zapisuje wynik w data/. / [EN] Ends game, stops timer, and saves score to data/."""
        self.game_over = True
        self.game_won = won
        self.hover_cell = None
        self._stop_timer()

        if won:
            self.flagged = set(self.mines)
            self._update_mines_counter()

        self.stats["games_played"] += 1
        if won:
            self.stats["games_won"] += 1
            best_key = f"best_{self.difficulty}"
            prev_best = self.stats.get(best_key)
            if prev_best is None or self.elapsed_seconds < prev_best:
                self.stats[best_key] = self.elapsed_seconds

        _save_stats(self.stats)
        self._refresh_status()
        self._refresh_stats_ui()

    def _reset_stats(self):
        """[PL] Zeruje zapisane rekordy po potwierdzeniu gracza. / [EN] Resets saved records after player confirmation."""
        confirmed = messagebox.askyesno(
            self._t("confirm_reset_title"),
            self._t("confirm_reset_msg"),
            parent=self.root
        )
        if not confirmed:
            return
        self.stats = _default_stats()
        _save_stats(self.stats)
        self._refresh_stats_ui()

    def _update_mines_counter(self):
        """[PL] Aktualizuje licznik pozostałych nieoznaczonych min. / [EN] Updates counter of remaining unflagged mines."""
        remaining = self.total_mines - len(self.flagged)
        self.var_mines_left.set(f"{remaining:03d}")

    def _refresh_status(self):
        """[PL] Aktualizuje pasek komunikatu o stanie gry. / [EN] Updates game status banner."""
        if self.first_click and not self.game_over:
            self.lbl_status.config(text=self._t("status_ready"), fg=ACCENT)
        elif not self.game_over:
            self.lbl_status.config(text=self._t("status_playing"), fg=ACCENT)
        elif self.game_won:
            self.lbl_status.config(
                text=f"{self._t('status_won')}{self.elapsed_seconds} s",
                fg="#4ade80"
            )
        else:
            self.lbl_status.config(text=self._t("status_lost"), fg="#f87171")

    def _refresh_stats_ui(self):
        """[PL] Odświeża wyświetlane statystyki i rekordy czasowe. / [EN] Refreshes displayed stats and best times."""
        none_txt = self._t("stat_none")
        best_easy = self.stats.get("best_easy")
        best_med = self.stats.get("best_medium")
        best_exp = self.stats.get("best_expert")

        values = {
            "stat_played": str(self.stats.get("games_played", 0)),
            "stat_won": str(self.stats.get("games_won", 0)),
            "stat_best_easy": f"{best_easy} s" if best_easy is not None else none_txt,
            "stat_best_medium": f"{best_med} s" if best_med is not None else none_txt,
            "stat_best_expert": f"{best_exp} s" if best_exp is not None else none_txt
        }
        for key, val_str in values.items():
            _, lbl_val = self.stat_labels[key]
            lbl_val.config(text=val_str)

    def _draw_flag(self, x0, y0, size):
        """[PL] Rysuje wektorową ikonę flagi na polu Canvas. / [EN] Draws a vector flag icon on the Canvas tile."""
        cx = x0 + size * 0.42
        top_y = y0 + size * 0.22
        bot_y = y0 + size * 0.78
        mid_y = y0 + size * 0.50

        # Maszt flagi / Flagpole
        self.canvas.create_line(cx, top_y, cx, bot_y, fill="#e2e8f0", width=2)
        self.canvas.create_line(cx - size * 0.14, bot_y, cx + size * 0.16, bot_y, fill="#e2e8f0", width=2)
        # Chorągiewka / Pennant
        self.canvas.create_polygon(
            cx, top_y,
            x0 + size * 0.76, (top_y + mid_y) / 2,
            cx, mid_y,
            fill="#ef4444",
            outline=""
        )

    def _draw_mine(self, x0, y0, size):
        """[PL] Rysuje wektorową ikonę miny na polu Canvas. / [EN] Draws a vector mine icon on the Canvas tile."""
        cx = x0 + size / 2
        cy = y0 + size / 2
        r = size * 0.22
        spike = size * 0.34

        self.canvas.create_line(cx - spike, cy, cx + spike, cy, fill="#e2e8f0", width=2)
        self.canvas.create_line(cx, cy - spike, cx, cy + spike, fill="#e2e8f0", width=2)
        diag = spike * 0.72
        self.canvas.create_line(cx - diag, cy - diag, cx + diag, cy + diag, fill="#e2e8f0", width=2)
        self.canvas.create_line(cx - diag, cy + diag, cx + diag, cy - diag, fill="#e2e8f0", width=2)
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#0f172a", outline="#f8fafc", width=1.5)

    def _render_board(self):
        """[PL] Renderuje całą planszę Sapera na komponencie Canvas. / [EN] Renders the entire Minesweeper board on Canvas."""
        self.canvas.delete("all")
        s = self.cell_size
        font_size = max(9, int(s * 0.44))

        for r in range(self.rows):
            for c in range(self.cols):
                x0 = c * s
                y0 = r * s
                x1 = x0 + s
                y1 = y0 + s
                cell = (r, c)

                if cell in self.revealed:
                    self.canvas.create_rectangle(
                        x0, y0, x1, y1,
                        fill=TILE_REVEALED,
                        outline="#1e293b",
                        width=1
                    )
                    count = self.adjacent.get(cell, 0)
                    if count > 0:
                        self.canvas.create_text(
                            x0 + s / 2,
                            y0 + s / 2,
                            text=str(count),
                            font=("Consolas", font_size, "bold"),
                            fill=NUMBER_COLORS.get(count, FG_TEXT)
                        )
                elif self.game_over and cell in self.mines:
                    bg_mine = TILE_DETONATED if cell == self.detonated_cell else TILE_REVEALED
                    self.canvas.create_rectangle(
                        x0, y0, x1, y1,
                        fill=bg_mine,
                        outline="#1e293b",
                        width=1
                    )
                    self._draw_mine(x0, y0, s)
                else:
                    is_hover = (cell == self.hover_cell) and not self.game_over
                    fill_col = TILE_HIDDEN_HOVER if is_hover else TILE_HIDDEN
                    self.canvas.create_rectangle(
                        x0 + 1, y0 + 1, x1 - 1, y1 - 1,
                        fill=fill_col,
                        outline=BORDER_COLOR,
                        width=1
                    )
                    if cell in self.flagged:
                        self._draw_flag(x0, y0, s)
                        # Błędna flaga po przegranej / Wrong flag indicator on game loss
                        if self.game_over and not self.game_won and cell not in self.mines:
                            self.canvas.create_line(
                                x0 + 4, y0 + 4, x1 - 4, y1 - 4,
                                fill="#f87171", width=2
                            )
                            self.canvas.create_line(
                                x0 + 4, y1 - 4, x1 - 4, y0 + 4,
                                fill="#f87171", width=2
                            )


def open_game(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu gry po pozytywnej weryfikacji klucza sesji SAKS_SESSION_KEY.
    [EN] Game module entry point after passing SAKS_SESSION_KEY session verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = ObsidianMinerApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


# Alias dla spójności wywołań w katalogu tools/ / Alias for consistent invocation in tools/
open_tool = open_game


if __name__ == "__main__":
    if open_game() is None:
        sys.exit(0)