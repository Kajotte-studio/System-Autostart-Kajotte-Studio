#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Game Module: Cyber-Decoder (Mastermind)
Author / Autor: Kajotte Studio (https://kajotte-studio.com)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Gra logiczna polegająca na złamaniu ukrytego szyfru węzłów w ograniczonej
     liczbie prób.
[EN] Logic deduction game about cracking a hidden node cipher within limited
     attempts.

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
DATA_FILE = DATA_DIR / "cyber_decoder_scores.json"

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
BG_ROW_ACTIVE = "#1e293b"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_AMBER = "#d97706"
BTN_NEUTRAL = "#2d3748"
BORDER_COLOR = "#334155"

# Definicja węzłów szyfru (kod + kolor) / Cipher node definitions (code + color)
CIPHER_NODES = [
    {"id": 1, "code": "01", "bg": "#0284c7", "fg": "#ffffff"},
    {"id": 2, "code": "02", "bg": "#16a34a", "fg": "#ffffff"},
    {"id": 3, "code": "03", "bg": "#d97706", "fg": "#ffffff"},
    {"id": 4, "code": "04", "bg": "#dc2626", "fg": "#ffffff"},
    {"id": 5, "code": "05", "bg": "#7c3aed", "fg": "#ffffff"},
    {"id": 6, "code": "06", "bg": "#db2777", "fg": "#ffffff"},
    {"id": 7, "code": "07", "bg": "#0d9488", "fg": "#ffffff"},
    {"id": 8, "code": "08", "bg": "#64748b", "fg": "#ffffff"}
]

# Konfiguracja poziomów trudności / Difficulty level presets
DIFFICULTIES = {
    "standard": {"code_len": 4, "num_nodes": 6, "max_attempts": 10},
    "expert": {"code_len": 5, "num_nodes": 8, "max_attempts": 12}
}

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Cyber-Deszyfrator",
        "subtitle": "Złam ukrytą sekwencję węzłów na podstawie analizy trafień",
        "btn_close": "Zamknij",
        "secret_label": "Szyfr docelowy:",
        "diff_label": "Poziom trudności:",
        "diff_standard": "Standard (4 / 6)",
        "diff_expert": "Ekspert (5 / 8)",
        "btn_new_game": "Nowa gra",
        "board_header": "Dziennik prób deszyfrowania",
        "attempt_prefix": "Próba",
        "input_header": "Panel wprowadzania sekwencji",
        "input_hint": "Kliknij węzły lub użyj klawiszy 1–8, Backspace i Enter",
        "btn_undo": "Cofnij",
        "btn_clear": "Wyczyść",
        "btn_submit": "Deszyfruj",
        "legend_header": "Klucz weryfikacji",
        "legend_exact": "Właściwy węzeł na właściwej pozycji",
        "legend_partial": "Właściwy węzeł na innej pozycji",
        "legend_miss": "Brak węzła w szyfrze",
        "stats_header": "Statystyki i rekordy",
        "stat_played": "Rozegrane gry:",
        "stat_won": "Złamane szyfry:",
        "stat_streak": "Aktualna seria:",
        "stat_best_std": "Rekord Standard:",
        "stat_best_exp": "Rekord Ekspert:",
        "stat_none": "—",
        "attempts_unit": "prób",
        "status_playing": "Wybierz pełną sekwencję węzłów i zatwierdź próbę.",
        "status_won": "Szyfr złamany! Liczba wykorzystanych prób: ",
        "status_lost": "Limit prób wyczerpany. Szyfr został zablokowany.",
        "btn_reset_stats": "Resetuj",
        "confirm_reset_title": "Reset statystyk",
        "confirm_reset_msg": "Czy na pewno wyzerować zapisane wyniki w data/cyber_decoder_scores.json?"
    },
    "en": {
        "title": "SAKS Beta — Cyber-Decoder",
        "subtitle": "Crack the hidden node sequence using hit analysis",
        "btn_close": "Close",
        "secret_label": "Target Cipher:",
        "diff_label": "Difficulty Level:",
        "diff_standard": "Standard (4 / 6)",
        "diff_expert": "Expert (5 / 8)",
        "btn_new_game": "New Game",
        "board_header": "Decryption Attempt Log",
        "attempt_prefix": "Try",
        "input_header": "Sequence Input Panel",
        "input_hint": "Click nodes or use keys 1–8, Backspace, and Enter",
        "btn_undo": "Undo",
        "btn_clear": "Clear",
        "btn_submit": "Decode",
        "legend_header": "Verification Key",
        "legend_exact": "Correct node in exact position",
        "legend_partial": "Correct node in wrong position",
        "legend_miss": "Node not present in cipher",
        "stats_header": "Stats & Records",
        "stat_played": "Games played:",
        "stat_won": "Ciphers cracked:",
        "stat_streak": "Current streak:",
        "stat_best_std": "Best Standard:",
        "stat_best_exp": "Best Expert:",
        "stat_none": "—",
        "attempts_unit": "tries",
        "status_playing": "Select a complete node sequence and submit your attempt.",
        "status_won": "Cipher cracked! Attempts used: ",
        "status_lost": "Attempt limit reached. Cipher locked down.",
        "btn_reset_stats": "Reset",
        "confirm_reset_title": "Reset Statistics",
        "confirm_reset_msg": "Are you sure you want to clear saved scores in data/cyber_decoder_scores.json?"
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
    [PL] Zwraca domyślną strukturę statystyk gry.
    [EN] Returns default game statistics structure.
    """
    return {
        "games_played": 0,
        "games_won": 0,
        "current_streak": 0,
        "best_streak": 0,
        "best_standard": None,
        "best_expert": None
    }


def _load_stats():
    """
    [PL] Wczytuje statystyki gry z katalogu data/cyber_decoder_scores.json.
    [EN] Loads game statistics from data/cyber_decoder_scores.json.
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
    [PL] Zapisuje statystyki gry do systemowego katalogu data/ projektu SAKS Beta.
    [EN] Saves game statistics into the SAKS Beta system data/ directory.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as handle:
        json.dump(stats, handle, ensure_ascii=False, indent=4)


def _evaluate_guess(secret, guess):
    """
    [PL] Oblicza liczbę trafień dokładnych (pozycja + węzeł) oraz częściowych (sam węzeł).
    [EN] Calculates exact hits (position + node) and partial hits (node only).
    """
    exact = 0
    secret_rem = []
    guess_rem = []

    for s_val, g_val in zip(secret, guess):
        if s_val == g_val:
            exact += 1
        else:
            secret_rem.append(s_val)
            guess_rem.append(g_val)

    partial = 0
    for g_val in guess_rem:
        if g_val in secret_rem:
            partial += 1
            secret_rem.remove(g_val)

    return exact, partial


class CyberDecoderApp:
    """
    [PL] Główne okno gry logicznej Cyber-Deszyfrator (Mastermind) dla SAKS Beta.
    [EN] Main window class for the Cyber-Decoder (Mastermind) logic game in SAKS Beta.
    """

    def __init__(self, root, lang="pl"):
        """[PL] Inicjalizuje stan rozgrywki i interfejs. / [EN] Initializes game state and UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"
        self.stats = _load_stats()

        self.difficulty = "standard"
        self.secret_code = []
        self.attempts = []
        self.current_guess = []
        self.game_over = False
        self.game_won = False

        self.node_map = {node["id"]: node for node in CIPHER_NODES}
        self.node_buttons = []

        self._configure_window()
        self._build_ui()
        self._bind_keyboard()
        self._start_new_game()

    def _t(self, key):
        """[PL] Zwraca etykietę z aktywnego słownika języka. / [EN] Returns label from active language dict."""
        return UI_TEXTS[self.lang][key]

    def _configure_window(self):
        """[PL] Ustawia tytuł, wymiary i tło okna. / [EN] Configures window title, size, and background."""
        self.root.title(self._t("title"))
        self.root.geometry("900x740")
        self.root.minsize(820, 680)
        self.root.configure(bg=BG_MAIN)

    def _build_ui(self):
        """[PL] Buduje kompletny układ interfejsu gry. / [EN] Builds complete game UI layout."""
        # Górny pasek nagłówka / Top header bar
        header_frame = tk.Frame(self.root, bg=BG_MAIN)
        header_frame.pack(fill="x", padx=20, pady=(12, 8))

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

        # Pasek szyfru docelowego i wyboru poziomu / Target cipher & difficulty toolbar
        top_bar = tk.Frame(
            self.root,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        top_bar.pack(fill="x", padx=20, pady=(0, 10))

        secret_box = tk.Frame(top_bar, bg=BG_CARD)
        secret_box.pack(side="left", padx=14, pady=8)

        self.lbl_secret_title = tk.Label(
            secret_box,
            text=self._t("secret_label"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_secret_title.pack(side="left", padx=(0, 10))

        self.secret_slots_frame = tk.Frame(secret_box, bg=BG_CARD)
        self.secret_slots_frame.pack(side="left")

        diff_box = tk.Frame(top_bar, bg=BG_CARD)
        diff_box.pack(side="right", padx=14, pady=8)

        self.lbl_diff = tk.Label(
            diff_box,
            text=self._t("diff_label"),
            font=("Segoe UI", 9),
            fg=FG_MUTED,
            bg=BG_CARD
        )
        self.lbl_diff.pack(side="left", padx=(0, 8))

        self.btn_diff_std = tk.Button(
            diff_box,
            text=self._t("diff_standard"),
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self._set_difficulty("standard")
        )
        self.btn_diff_std.pack(side="left", padx=(0, 6))

        self.btn_diff_exp = tk.Button(
            diff_box,
            text=self._t("diff_expert"),
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self._set_difficulty("expert")
        )
        self.btn_diff_exp.pack(side="left", padx=(0, 10))

        self.btn_new = tk.Button(
            diff_box,
            text=self._t("btn_new_game"),
            font=("Segoe UI", 9, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._start_new_game
        )
        self.btn_new.pack(side="left")

        # Główny obszar roboczy: lewa kolumna (historia prób), prawa kolumna (panel sterowania i statystyki)
        # Main workspace: left column (attempt history), right column (input pad & stats)
        workspace = tk.Frame(self.root, bg=BG_MAIN)
        workspace.pack(fill="both", expand=True, padx=20, pady=(0, 14))

        # Lewa karta: dziennik prób / Left card: decryption attempt log
        left_card = tk.Frame(
            workspace,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.lbl_board_header = tk.Label(
            left_card,
            text=self._t("board_header"),
            font=("Segoe UI", 10, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_board_header.pack(fill="x", padx=14, pady=(10, 6))

        board_wrap = tk.Frame(left_card, bg=BG_CARD)
        board_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.canvas = tk.Canvas(board_wrap, bg=BG_PANEL, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(board_wrap, orient="vertical", command=self.canvas.yview)
        self.board_frame = tk.Frame(self.canvas, bg=BG_PANEL)

        self.board_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.board_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width)
        )

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self._bind_mousewheel()

        # Prawa kolumna: panel wprowadzania, legenda, statystyki / Right column: input, legend, stats
        right_col = tk.Frame(workspace, bg=BG_MAIN, width=345)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        # Karta wprowadzania sekwencji / Sequence input card
        input_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        input_card.pack(fill="x", pady=(0, 8))

        self.lbl_input_header = tk.Label(
            input_card,
            text=self._t("input_header"),
            font=("Segoe UI", 10, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_input_header.pack(fill="x", padx=12, pady=(8, 2))

        self.lbl_input_hint = tk.Label(
            input_card,
            text=self._t("input_hint"),
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            anchor="w",
            wraplength=315,
            justify="left"
        )
        self.lbl_input_hint.pack(fill="x", padx=12, pady=(0, 6))

        # Podgląd aktualnie układanej sekwencji / Active guess slots preview
        self.active_slots_frame = tk.Frame(input_card, bg=BG_CARD)
        self.active_slots_frame.pack(pady=(2, 8))

        # Siatka przycisków węzłów / Node keypad grid
        self.keypad_frame = tk.Frame(input_card, bg=BG_CARD)
        self.keypad_frame.pack(padx=12, pady=(0, 8))

        # Przyciski akcji (Cofnij, Wyczyść, Deszyfruj) / Action buttons (Undo, Clear, Decode)
        action_row = tk.Frame(input_card, bg=BG_CARD)
        action_row.pack(fill="x", padx=12, pady=(0, 8))

        self.btn_undo = tk.Button(
            action_row,
            text=self._t("btn_undo"),
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
            command=self._undo_node
        )
        self.btn_undo.pack(side="left", padx=(0, 6))

        self.btn_clear = tk.Button(
            action_row,
            text=self._t("btn_clear"),
            font=("Segoe UI", 8),
            fg=FG_TEXT,
            bg=BTN_NEUTRAL,
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
            command=self._clear_current_guess
        )
        self.btn_clear.pack(side="left", padx=(0, 6))

        self.btn_submit = tk.Button(
            action_row,
            text=self._t("btn_submit"),
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg=BTN_GREEN,
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._submit_guess
        )
        self.btn_submit.pack(side="right", fill="x", expand=True)

        self.lbl_status = tk.Label(
            input_card,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=ACCENT,
            bg=BG_PANEL,
            wraplength=315,
            justify="left",
            padx=10,
            pady=5
        )
        self.lbl_status.pack(fill="x", padx=12, pady=(0, 10))

        # Karta legendy weryfikacji / Verification legend card
        legend_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        legend_card.pack(fill="x", pady=(0, 8))

        self.lbl_legend_header = tk.Label(
            legend_card,
            text=self._t("legend_header"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_legend_header.pack(fill="x", padx=12, pady=(6, 3))

        self.lbl_leg_exact = self._create_legend_row(legend_card, "#22c55e", self._t("legend_exact"))
        self.lbl_leg_partial = self._create_legend_row(legend_card, "#f59e0b", self._t("legend_partial"))
        self.lbl_leg_miss = self._create_legend_row(legend_card, "#334155", self._t("legend_miss"), pad_bottom=7)

        # Karta statystyk i rekordów / Stats and records card
        stats_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        stats_card.pack(fill="x")

        stats_top = tk.Frame(stats_card, bg=BG_CARD)
        stats_top.pack(fill="x", padx=12, pady=(7, 4))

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
        stat_keys = ["stat_played", "stat_won", "stat_streak", "stat_best_std", "stat_best_exp"]
        for idx, key in enumerate(stat_keys):
            is_last = idx == len(stat_keys) - 1
            row = tk.Frame(stats_card, bg=BG_CARD)
            row.pack(fill="x", padx=12, pady=(1, 8 if is_last else 1))
            lbl_name = tk.Label(row, text=self._t(key), font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD)
            lbl_name.pack(side="left")
            lbl_val = tk.Label(row, text="0", font=("Consolas", 8, "bold"), fg=ACCENT, bg=BG_CARD)
            lbl_val.pack(side="right")
            self.stat_labels[key] = (lbl_name, lbl_val)

    def _create_legend_row(self, parent, color, text, pad_bottom=2):
        """[PL] Tworzy wiersz legendy z kolorowym znacznikiem. / [EN] Creates a legend row with colored badge."""
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x", padx=12, pady=(1, pad_bottom))

        dot = tk.Label(row, text="  ", bg=color, width=2, font=("Consolas", 7))
        dot.pack(side="left", padx=(0, 8))

        lbl = tk.Label(row, text=text, font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD, anchor="w")
        lbl.pack(side="left", fill="x")
        return lbl

    def _bind_mousewheel(self):
        """[PL] Obsługuje przewijanie dziennika prób kółkiem myszy. / [EN] Binds mouse wheel scrolling for attempt log."""
        def _on_wheel(event):
            if not self.canvas.winfo_exists():
                return
            if sys.platform == "darwin":
                self.canvas.yview_scroll(int(-1 * event.delta), "units")
            else:
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.canvas.bind_all("<MouseWheel>", _on_wheel)
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units") if self.canvas.winfo_exists() else None)
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units") if self.canvas.winfo_exists() else None)

    def _bind_keyboard(self):
        """[PL] Dodaje skróty klawiszowe 1-8, Backspace oraz Enter. / [EN] Binds keyboard shortcuts 1-8, Backspace, and Enter."""
        def _on_key(event):
            if self.game_over:
                return
            if event.char in ("1", "2", "3", "4", "5", "6", "7", "8"):
                node_id = int(event.char)
                cfg = DIFFICULTIES[self.difficulty]
                if node_id <= cfg["num_nodes"]:
                    self._add_node(node_id)
            elif event.keysym == "BackSpace":
                self._undo_node()
            elif event.keysym == "Return":
                self._submit_guess()

        self.root.bind("<Key>", _on_key)

    def _close_module(self):
        """[PL] Zamyka okno gry. / [EN] Closes the game window."""
        self.root.destroy()

    def _toggle_language(self):
        """[PL] Przełącza język interfejsu między PL i EN bez restartu. / [EN] Switches UI language between PL and EN dynamically."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.lbl_secret_title.config(text=self._t("secret_label"))
        self.lbl_diff.config(text=self._t("diff_label"))
        self.btn_diff_std.config(text=self._t("diff_standard"))
        self.btn_diff_exp.config(text=self._t("diff_expert"))
        self.btn_new.config(text=self._t("btn_new_game"))
        self.lbl_board_header.config(text=self._t("board_header"))
        self.lbl_input_header.config(text=self._t("input_header"))
        self.lbl_input_hint.config(text=self._t("input_hint"))
        self.btn_undo.config(text=self._t("btn_undo"))
        self.btn_clear.config(text=self._t("btn_clear"))
        self.btn_submit.config(text=self._t("btn_submit"))
        self.lbl_legend_header.config(text=self._t("legend_header"))
        self.lbl_leg_exact.config(text=self._t("legend_exact"))
        self.lbl_leg_partial.config(text=self._t("legend_partial"))
        self.lbl_leg_miss.config(text=self._t("legend_miss"))
        self.lbl_stats_header.config(text=self._t("stats_header"))
        self.btn_reset_stats.config(text=self._t("btn_reset_stats"))

        for key, (lbl_name, _) in self.stat_labels.items():
            lbl_name.config(text=self._t(key))

        self._refresh_status()
        self._render_board()
        self._refresh_stats_ui()

    def _set_difficulty(self, level):
        """[PL] Zmienia poziom trudności i rozpoczyna nową rundę. / [EN] Changes difficulty level and starts a new round."""
        if level in DIFFICULTIES:
            self.difficulty = level
            self._start_new_game()

    def _start_new_game(self):
        """[PL] Losuje nowy szyfr i resetuje planszę rozgrywki. / [EN] Generates a new cipher and resets the board."""
        cfg = DIFFICULTIES[self.difficulty]
        available_ids = [n["id"] for n in CIPHER_NODES[:cfg["num_nodes"]]]
        self.secret_code = [random.choice(available_ids) for _ in range(cfg["code_len"])]
        self.attempts = []
        self.current_guess = []
        self.game_over = False
        self.game_won = False

        # Podświetlenie aktywnego przycisku poziomu / Highlight active difficulty button
        if self.difficulty == "standard":
            self.btn_diff_std.config(bg=ACCENT, fg=BG_MAIN)
            self.btn_diff_exp.config(bg=BTN_NEUTRAL, fg=FG_TEXT)
        else:
            self.btn_diff_exp.config(bg=ACCENT, fg=BG_MAIN)
            self.btn_diff_std.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

        self._build_keypad()
        self._render_secret_slots()
        self._render_active_guess()
        self._render_board()
        self._refresh_status()
        self._refresh_stats_ui()

    def _build_keypad(self):
        """[PL] Buduje klawiaturę dostępnych węzłów dla bieżącego poziomu. / [EN] Builds node keypad for current difficulty."""
        for widget in self.keypad_frame.winfo_children():
            widget.destroy()

        cfg = DIFFICULTIES[self.difficulty]
        nodes = CIPHER_NODES[:cfg["num_nodes"]]
        cols = 3 if cfg["num_nodes"] == 6 else 4

        for idx, node in enumerate(nodes):
            btn = tk.Button(
                self.keypad_frame,
                text=node["code"],
                font=("Consolas", 11, "bold"),
                bg=node["bg"],
                fg=node["fg"],
                activebackground=ACCENT,
                activeforeground=BG_MAIN,
                relief="flat",
                width=5,
                pady=5,
                cursor="hand2",
                command=lambda nid=node["id"]: self._add_node(nid)
            )
            btn.grid(row=idx // cols, column=idx % cols, padx=4, pady=3)

    def _render_secret_slots(self):
        """[PL] Rysuje ukryty szyfr lub odkrywa go po zakończeniu gry. / [EN] Renders masked cipher or reveals it on game end."""
        for widget in self.secret_slots_frame.winfo_children():
            widget.destroy()

        for node_id in self.secret_code:
            if self.game_over:
                node = self.node_map[node_id]
                text_val = node["code"]
                bg_val = node["bg"]
                fg_val = node["fg"]
            else:
                text_val = "??"
                bg_val = BG_PANEL
                fg_val = ACCENT

            slot = tk.Label(
                self.secret_slots_frame,
                text=text_val,
                font=("Consolas", 10, "bold"),
                bg=bg_val,
                fg=fg_val,
                width=4,
                pady=3,
                highlightbackground=BORDER_COLOR,
                highlightthickness=1
            )
            slot.pack(side="left", padx=3)

    def _render_active_guess(self):
        """[PL] Odświeża podgląd bieżącej sekwencji wprowadzanej przez gracza. / [EN] Refreshes active sequence preview."""
        for widget in self.active_slots_frame.winfo_children():
            widget.destroy()

        cfg = DIFFICULTIES[self.difficulty]
        for idx in range(cfg["code_len"]):
            if idx < len(self.current_guess):
                node = self.node_map[self.current_guess[idx]]
                text_val = node["code"]
                bg_val = node["bg"]
                fg_val = node["fg"]
            else:
                text_val = "--"
                bg_val = BG_PANEL
                fg_val = FG_MUTED

            slot = tk.Label(
                self.active_slots_frame,
                text=text_val,
                font=("Consolas", 11, "bold"),
                bg=bg_val,
                fg=fg_val,
                width=4,
                pady=4,
                highlightbackground=ACCENT if idx == len(self.current_guess) and not self.game_over else BORDER_COLOR,
                highlightthickness=1
            )
            slot.pack(side="left", padx=4)

        can_submit = (not self.game_over) and (len(self.current_guess) == cfg["code_len"])
        self.btn_submit.config(
            state="normal" if can_submit else "disabled",
            bg=BTN_GREEN if can_submit else BTN_NEUTRAL
        )

    def _add_node(self, node_id):
        """[PL] Dodaje wybrany węzeł do aktualnej próby. / [EN] Appends selected node to current guess."""
        if self.game_over:
            return
        cfg = DIFFICULTIES[self.difficulty]
        if len(self.current_guess) < cfg["code_len"]:
            self.current_guess.append(node_id)
            self._render_active_guess()

    def _undo_node(self):
        """[PL] Usuwa ostatni wprowadzony węzeł z bieżącej sekwencji. / [EN] Removes last node from current sequence."""
        if self.game_over or not self.current_guess:
            return
        self.current_guess.pop()
        self._render_active_guess()

    def _clear_current_guess(self):
        """[PL] Czyści wszystkie pozycje w bieżącej sekwencji. / [EN] Clears all slots in current sequence."""
        if self.game_over:
            return
        self.current_guess = []
        self._render_active_guess()

    def _submit_guess(self):
        """[PL] Zatwierdza próbę, oblicza trafienia i sprawdza warunek wygranej/przegranej. / [EN] Submits guess, evaluates hits, and checks win/loss."""
        cfg = DIFFICULTIES[self.difficulty]
        if self.game_over or len(self.current_guess) != cfg["code_len"]:
            return

        guess_copy = list(self.current_guess)
        exact, partial = _evaluate_guess(self.secret_code, guess_copy)
        self.attempts.append({
            "guess": guess_copy,
            "exact": exact,
            "partial": partial
        })
        self.current_guess = []

        if exact == cfg["code_len"]:
            self.game_over = True
            self.game_won = True
            self._record_game_result(won=True, attempts_used=len(self.attempts))
        elif len(self.attempts) >= cfg["max_attempts"]:
            self.game_over = True
            self.game_won = False
            self._record_game_result(won=False, attempts_used=len(self.attempts))

        self._render_secret_slots()
        self._render_active_guess()
        self._render_board()
        self._refresh_status()
        self._refresh_stats_ui()

        # Automatyczne przewinięcie do najnowszej próby / Auto-scroll to latest attempt
        self.root.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def _record_game_result(self, won, attempts_used):
        """[PL] Aktualizuje i zapisuje wyniki w data/cyber_decoder_scores.json. / [EN] Updates and saves scores in data/cyber_decoder_scores.json."""
        self.stats["games_played"] += 1
        if won:
            self.stats["games_won"] += 1
            self.stats["current_streak"] += 1
            if self.stats["current_streak"] > self.stats["best_streak"]:
                self.stats["best_streak"] = self.stats["current_streak"]

            record_key = "best_standard" if self.difficulty == "standard" else "best_expert"
            prev_best = self.stats.get(record_key)
            if prev_best is None or attempts_used < prev_best:
                self.stats[record_key] = attempts_used
        else:
            self.stats["current_streak"] = 0

        _save_stats(self.stats)

    def _reset_stats(self):
        """[PL] Zeruje zapisane statystyki po potwierdzeniu gracza. / [EN] Resets saved statistics after player confirmation."""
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

    def _refresh_status(self):
        """[PL] Aktualizuje pasek komunikatu stanu gry. / [EN] Updates game status message bar."""
        if not self.game_over:
            self.lbl_status.config(text=self._t("status_playing"), fg=ACCENT)
        elif self.game_won:
            self.lbl_status.config(
                text=f"{self._t('status_won')}{len(self.attempts)}",
                fg="#22c55e"
            )
        else:
            self.lbl_status.config(text=self._t("status_lost"), fg="#f87171")

    def _refresh_stats_ui(self):
        """[PL] Odświeża wartości w karcie statystyk. / [EN] Refreshes values in the statistics card."""
        unit = self._t("attempts_unit")
        none_txt = self._t("stat_none")

        best_std = self.stats.get("best_standard")
        best_exp = self.stats.get("best_expert")

        values = {
            "stat_played": str(self.stats.get("games_played", 0)),
            "stat_won": str(self.stats.get("games_won", 0)),
            "stat_streak": str(self.stats.get("current_streak", 0)),
            "stat_best_std": f"{best_std} {unit}" if best_std is not None else none_txt,
            "stat_best_exp": f"{best_exp} {unit}" if best_exp is not None else none_txt
        }
        for key, val_str in values.items():
            _, lbl_val = self.stat_labels[key]
            lbl_val.config(text=val_str)

    def _render_board(self):
        """[PL] Rysuje wszystkie wiersze prób na planszy. / [EN] Renders all attempt rows on the game board."""
        for widget in self.board_frame.winfo_children():
            widget.destroy()

        cfg = DIFFICULTIES[self.difficulty]
        total_rows = cfg["max_attempts"]

        for row_idx in range(total_rows):
            is_current = (row_idx == len(self.attempts)) and not self.game_over
            row_bg = BG_ROW_ACTIVE if is_current else BG_CARD

            row_frame = tk.Frame(
                self.board_frame,
                bg=row_bg,
                highlightbackground=ACCENT if is_current else BORDER_COLOR,
                highlightthickness=1
            )
            row_frame.pack(fill="x", padx=6, pady=3)

            # Numer próby / Attempt number
            lbl_num = tk.Label(
                row_frame,
                text=f"{self._t('attempt_prefix')} {row_idx + 1:02d}",
                font=("Consolas", 9, "bold"),
                fg=ACCENT if is_current else FG_MUTED,
                bg=row_bg,
                width=10,
                anchor="w"
            )
            lbl_num.pack(side="left", padx=(10, 8), pady=6)

            # Węzły w wierszu / Nodes in row
            nodes_box = tk.Frame(row_frame, bg=row_bg)
            nodes_box.pack(side="left", pady=4)

            if row_idx < len(self.attempts):
                attempt_data = self.attempts[row_idx]
                for node_id in attempt_data["guess"]:
                    node = self.node_map[node_id]
                    tk.Label(
                        nodes_box,
                        text=node["code"],
                        font=("Consolas", 9, "bold"),
                        bg=node["bg"],
                        fg=node["fg"],
                        width=4,
                        pady=3
                    ).pack(side="left", padx=3)
            else:
                for _ in range(cfg["code_len"]):
                    tk.Label(
                        nodes_box,
                        text="··",
                        font=("Consolas", 9),
                        bg=BG_PANEL,
                        fg=FG_MUTED,
                        width=4,
                        pady=3
                    ).pack(side="left", padx=3)

            # Znaczniki trafień po prawej / Verification pegs on the right
            pegs_box = tk.Frame(row_frame, bg=row_bg)
            pegs_box.pack(side="right", padx=10, pady=4)

            if row_idx < len(self.attempts):
                exact = self.attempts[row_idx]["exact"]
                partial = self.attempts[row_idx]["partial"]
                misses = cfg["code_len"] - exact - partial

                peg_colors = (["#22c55e"] * exact) + (["#f59e0b"] * partial) + (["#334155"] * misses)
                for p_col in peg_colors:
                    tk.Label(
                        pegs_box,
                        text=" ",
                        bg=p_col,
                        width=2,
                        font=("Consolas", 8)
                    ).pack(side="left", padx=2)
            else:
                for _ in range(cfg["code_len"]):
                    tk.Label(
                        pegs_box,
                        text=" ",
                        bg=BG_PANEL,
                        width=2,
                        font=("Consolas", 8)
                    ).pack(side="left", padx=2)


def open_game(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu gry po pozytywnej weryfikacji klucza sesji SAKS_SESSION_KEY.
    [EN] Game module entry point after passing SAKS_SESSION_KEY session verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = CyberDecoderApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


# Alias dla spójności wywołań w katalogu tools/ / Alias for consistent invocation in tools/
open_tool = open_game


if __name__ == "__main__":
    if open_game() is None:
        sys.exit(0)