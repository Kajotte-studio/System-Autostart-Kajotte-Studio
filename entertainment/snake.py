#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Game Module: Snake
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Zręcznościowa gra Wąż na płótnie Canvas z dwoma trybami rozgrywki
     (Klasyczny oraz Tunel z przeszkodami).
[EN] Arcade Snake game on Canvas with two gameplay modes (Classic and
     Tunnel with obstacles).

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
DATA_FILE = DATA_DIR / "snake_scores.json"

# Wymiary siatki planszy / Board grid dimensions
GRID_COLS = 24
GRID_ROWS = 24
CELL_SIZE = 22

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
GRID_LINE = "#151d29"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
SNAKE_HEAD = "#38bdf8"
SNAKE_BODY = "#0284c7"
SNAKE_OUTLINE = "#0f172a"
FOOD_COLOR = "#22c55e"
BONUS_COLOR = "#f59e0b"
OBSTACLE_BG = "#2d3748"
OBSTACLE_CORE = "#ef4444"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BORDER_COLOR = "#334155"

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Cyber-Wąż",
        "subtitle": "Zbieraj pakiety danych, zwiększaj długość i unikaj kolizji",
        "btn_close": "Zamknij",
        "score_label": "Wynik:",
        "length_label": "Długość:",
        "mode_header": "Tryb rozgrywki",
        "mode_classic": "Klasyczny (ściany)",
        "mode_tunnel": "Tunel + przeszkody",
        "btn_start": "Start / Wznów",
        "btn_pause": "Pauza",
        "btn_new": "Nowa gra",
        "controls_header": "Sterowanie i punkty",
        "ctrl_move": "Strzałki lub WASD — zmiana kierunku",
        "ctrl_pause": "Spacja lub P — pauza / wznowienie",
        "ctrl_points": "Zielony węzeł: +10 pkt | Złoty bonus: +30 pkt",
        "stats_header": "Statystyki i rekordy",
        "stat_played": "Rozegrane gry:",
        "stat_nodes": "Zebrane węzły:",
        "stat_best_classic": "Rekord Klasyczny:",
        "stat_best_tunnel": "Rekord Tunel:",
        "btn_reset_stats": "Resetuj",
        "status_ready": "Naciśnij Start lub klawisz kierunku, aby ruszyć.",
        "status_playing": "Połączenie aktywne... Zbieraj kolejne węzły.",
        "status_paused": "Gra wstrzymana (Spacja / P, aby wznowić).",
        "status_gameover": "Przerwanie połączenia! Wynik końcowy: ",
        "confirm_reset_title": "Reset statystyk",
        "confirm_reset_msg": "Czy na pewno wyzerować zapisane wyniki w data/snake_scores.json?"
    },
    "en": {
        "title": "SAKS Beta — Cyber-Snake",
        "subtitle": "Collect data nodes, grow your length, and avoid collisions",
        "btn_close": "Close",
        "score_label": "Score:",
        "length_label": "Length:",
        "mode_header": "Gameplay Mode",
        "mode_classic": "Classic (walls)",
        "mode_tunnel": "Tunnel + obstacles",
        "btn_start": "Start / Resume",
        "btn_pause": "Pause",
        "btn_new": "New Game",
        "controls_header": "Controls & Scoring",
        "ctrl_move": "Arrow keys or WASD — steer direction",
        "ctrl_pause": "Space or P — pause / resume",
        "ctrl_points": "Green node: +10 pts | Gold bonus: +30 pts",
        "stats_header": "Stats & Records",
        "stat_played": "Games played:",
        "stat_nodes": "Nodes collected:",
        "stat_best_classic": "Best Classic:",
        "stat_best_tunnel": "Best Tunnel:",
        "btn_reset_stats": "Reset",
        "status_ready": "Press Start or a direction key to launch.",
        "status_playing": "Link active... Collect incoming data nodes.",
        "status_paused": "Game paused (Space / P to resume).",
        "status_gameover": "Link terminated! Final score: ",
        "confirm_reset_title": "Reset Statistics",
        "confirm_reset_msg": "Are you sure you want to clear saved scores in data/snake_scores.json?"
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
    [PL] Zwraca domyślną strukturę statystyk i rekordów gry.
    [EN] Returns default game statistics and high-score structure.
    """
    return {
        "games_played": 0,
        "total_nodes": 0,
        "best_classic": 0,
        "best_tunnel": 0
    }


def _load_stats():
    """
    [PL] Wczytuje wyniki z systemowego pliku data/snake_scores.json.
    [EN] Loads scores from the system file data/snake_scores.json.
    """
    stats = _default_stats()
    if not DATA_FILE.exists():
        return stats
    try:
        with DATA_FILE.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if isinstance(loaded, dict):
            for key in stats:
                if key in loaded and isinstance(loaded[key], int):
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


class CyberSnakeApp:
    """
    [PL] Główne okno gry Cyber-Wąż dla systemu SAKS Beta.
    [EN] Main window class for the Cyber-Snake game in SAKS Beta.
    """

    def __init__(self, root, lang="pl"):
        """[PL] Inicjalizuje stan gry i interfejs. / [EN] Initializes game state and UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"
        self.stats = _load_stats()

        self.mode = "classic"
        self.snake = []
        self.direction = (1, 0)
        self.dir_queue = []
        self.obstacles = set()
        self.food = None
        self.bonus_food = None
        self.bonus_ticks = 0

        self.score = 0
        self.nodes_eaten = 0
        self.state = "ready"  # ready | playing | paused | gameover
        self.loop_job = None

        self.var_score = tk.StringVar(value="0")
        self.var_length = tk.StringVar(value="3")

        self._configure_window()
        self._build_ui()
        self._bind_keyboard()
        self._reset_game()

    def _t(self, key):
        """[PL] Zwraca etykietę z aktywnego słownika języka. / [EN] Returns label from active language dict."""
        return UI_TEXTS[self.lang][key]

    def _configure_window(self):
        """[PL] Ustawia tytuł, wymiary i tło okna. / [EN] Configures window title, size, and background."""
        self.root.title(self._t("title"))
        self.root.geometry("900x660")
        self.root.minsize(840, 620)
        self.root.configure(bg=BG_MAIN)
        self.root.protocol("WM_DELETE_WINDOW", self._close_module)

    def _build_ui(self):
        """[PL] Buduje nagłówek, płótno gry i panel boczny. / [EN] Builds header, game canvas, and sidebar."""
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
            command=self._close_module
        )
        self.btn_close.pack(side="left")

        # Główny obszar roboczy / Main workspace
        workspace = tk.Frame(self.root, bg=BG_MAIN)
        workspace.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # Lewa karta: płótno planszy / Left card: board canvas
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
            width=GRID_COLS * CELL_SIZE,
            height=GRID_ROWS * CELL_SIZE,
            bg=BG_PANEL,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        self.canvas.pack(padx=12, pady=12)

        # Prawa kolumna boczna / Right sidebar column
        right_col = tk.Frame(workspace, bg=BG_MAIN, width=310)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        # Karta bieżącego wyniku i statusu / Current score & status card
        hud_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        hud_card.pack(fill="x", pady=(0, 8))

        counters_row = tk.Frame(hud_card, bg=BG_CARD)
        counters_row.pack(fill="x", padx=12, pady=(10, 8))

        score_box = tk.Frame(counters_row, bg=BG_PANEL, padx=10, pady=6)
        score_box.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.lbl_score_title = tk.Label(
            score_box,
            text=self._t("score_label"),
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_PANEL
        )
        self.lbl_score_title.pack(anchor="w")

        tk.Label(
            score_box,
            textvariable=self.var_score,
            font=("Consolas", 13, "bold"),
            fg=ACCENT,
            bg=BG_PANEL
        ).pack(anchor="w")

        len_box = tk.Frame(counters_row, bg=BG_PANEL, padx=10, pady=6)
        len_box.pack(side="right", fill="x", expand=True, padx=(6, 0))

        self.lbl_length_title = tk.Label(
            len_box,
            text=self._t("length_label"),
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_PANEL
        )
        self.lbl_length_title.pack(anchor="w")

        tk.Label(
            len_box,
            textvariable=self.var_length,
            font=("Consolas", 13, "bold"),
            fg="#4ade80",
            bg=BG_PANEL
        ).pack(anchor="w")

        self.lbl_status = tk.Label(
            hud_card,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=ACCENT,
            bg=BG_PANEL,
            wraplength=275,
            justify="left",
            padx=10,
            pady=6
        )
        self.lbl_status.pack(fill="x", padx=12, pady=(0, 10))

        # Karta wyboru trybu i przycisków akcji / Mode & action buttons card
        mode_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        mode_card.pack(fill="x", pady=(0, 8))

        self.lbl_mode_header = tk.Label(
            mode_card,
            text=self._t("mode_header"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_mode_header.pack(fill="x", padx=12, pady=(8, 6))

        mode_btn_row = tk.Frame(mode_card, bg=BG_CARD)
        mode_btn_row.pack(fill="x", padx=12, pady=(0, 8))

        self.btn_mode_classic = tk.Button(
            mode_btn_row,
            text=self._t("mode_classic"),
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=lambda: self._set_mode("classic")
        )
        self.btn_mode_classic.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.btn_mode_tunnel = tk.Button(
            mode_btn_row,
            text=self._t("mode_tunnel"),
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=lambda: self._set_mode("tunnel")
        )
        self.btn_mode_tunnel.pack(side="right", fill="x", expand=True, padx=(4, 0))

        game_ctrl_row = tk.Frame(mode_card, bg=BG_CARD)
        game_ctrl_row.pack(fill="x", padx=12, pady=(0, 10))

        self.btn_start_pause = tk.Button(
            game_ctrl_row,
            text=self._t("btn_start"),
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg=BTN_GREEN,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            command=self._toggle_start_pause
        )
        self.btn_start_pause.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.btn_new = tk.Button(
            game_ctrl_row,
            text=self._t("btn_new"),
            font=("Segoe UI", 9, "bold"),
            fg=BG_MAIN,
            bg=ACCENT,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            command=self._reset_game
        )
        self.btn_new.pack(side="right", fill="x", expand=True, padx=(4, 0))

        # Karta sterowania / Controls card
        ctrl_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        ctrl_card.pack(fill="x", pady=(0, 8))

        self.lbl_controls_header = tk.Label(
            ctrl_card,
            text=self._t("controls_header"),
            font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_controls_header.pack(fill="x", padx=12, pady=(8, 4))

        self.lbl_ctrl_move = tk.Label(
            ctrl_card,
            text=f"• {self._t('ctrl_move')}",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_ctrl_move.pack(fill="x", padx=12, pady=1)

        self.lbl_ctrl_pause = tk.Label(
            ctrl_card,
            text=f"• {self._t('ctrl_pause')}",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_ctrl_pause.pack(fill="x", padx=12, pady=1)

        self.lbl_ctrl_points = tk.Label(
            ctrl_card,
            text=f"• {self._t('ctrl_points')}",
            font=("Segoe UI", 8),
            fg=FG_MUTED,
            bg=BG_CARD,
            anchor="w"
        )
        self.lbl_ctrl_points.pack(fill="x", padx=12, pady=(1, 8))

        # Karta statystyk i rekordów / Stats and records card
        stats_card = tk.Frame(
            right_col,
            bg=BG_CARD,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1
        )
        stats_card.pack(fill="x")

        stats_top = tk.Frame(stats_card, bg=BG_CARD)
        stats_top.pack(fill="x", padx=12, pady=(8, 4))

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
        stat_keys = ["stat_played", "stat_nodes", "stat_best_classic", "stat_best_tunnel"]
        for idx, key in enumerate(stat_keys):
            row = tk.Frame(stats_card, bg=BG_CARD)
            row.pack(fill="x", padx=12, pady=(1, 8 if idx == len(stat_keys) - 1 else 1))
            lbl_name = tk.Label(row, text=self._t(key), font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD)
            lbl_name.pack(side="left")
            lbl_val = tk.Label(row, text="0", font=("Consolas", 8, "bold"), fg=ACCENT, bg=BG_CARD)
            lbl_val.pack(side="right")
            self.stat_labels[key] = (lbl_name, lbl_val)

    def _bind_keyboard(self):
        """[PL] Obsługuje klawisze strzałek, WASD oraz pauzę. / [EN] Binds arrow keys, WASD, and pause shortcuts."""
        key_dirs = {
            "Up": (0, -1), "w": (0, -1), "W": (0, -1),
            "Down": (0, 1), "s": (0, 1), "S": (0, 1),
            "Left": (-1, 0), "a": (-1, 0), "A": (-1, 0),
            "Right": (1, 0), "d": (1, 0), "D": (1, 0)
        }

        def _on_key(event):
            if event.keysym in ("space", "p", "P"):
                if self.state in ("playing", "paused"):
                    self._toggle_start_pause()
                elif self.state == "ready":
                    self._start_loop()
                return

            if event.keysym in key_dirs:
                new_dir = key_dirs[event.keysym]
                self._queue_direction(new_dir)
                if self.state == "ready":
                    self._start_loop()

        self.root.bind("<Key>", _on_key)

    def _queue_direction(self, new_dir):
        """
        [PL] Dodaje nowy kierunek do kolejki, blokując zawrócenie o 180 stopni.
        [EN] Queues a new direction while preventing 180-degree self-reversals.
        """
        if self.state == "gameover" or len(self.dir_queue) >= 2:
            return
        ref_dir = self.dir_queue[-1] if self.dir_queue else self.direction
        if (new_dir[0] + ref_dir[0] == 0) and (new_dir[1] + ref_dir[1] == 0):
            return
        if new_dir != ref_dir:
            self.dir_queue.append(new_dir)

    def _close_module(self):
        """[PL] Zatrzymuje pętlę gry i zamyka okno. / [EN] Stops game loop and closes window."""
        self._stop_loop()
        self.root.destroy()

    def _toggle_language(self):
        """[PL] Przełącza język interfejsu między PL i EN bez restartu. / [EN] Switches UI language between PL and EN dynamically."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.lbl_score_title.config(text=self._t("score_label"))
        self.lbl_length_title.config(text=self._t("length_label"))
        self.lbl_mode_header.config(text=self._t("mode_header"))
        self.btn_mode_classic.config(text=self._t("mode_classic"))
        self.btn_mode_tunnel.config(text=self._t("mode_tunnel"))
        self.btn_new.config(text=self._t("btn_new"))
        self.lbl_controls_header.config(text=self._t("controls_header"))
        self.lbl_ctrl_move.config(text=f"• {self._t('ctrl_move')}")
        self.lbl_ctrl_pause.config(text=f"• {self._t('ctrl_pause')}")
        self.lbl_ctrl_points.config(text=f"• {self._t('ctrl_points')}")
        self.lbl_stats_header.config(text=self._t("stats_header"))
        self.btn_reset_stats.config(text=self._t("btn_reset_stats"))

        for key, (lbl_name, _) in self.stat_labels.items():
            lbl_name.config(text=self._t(key))

        self._refresh_controls_ui()
        self._refresh_status()

    def _set_mode(self, mode):
        """[PL] Zmienia tryb rozgrywki i uruchamia nową planszę. / [EN] Changes gameplay mode and resets board."""
        if mode in ("classic", "tunnel"):
            self.mode = mode
            self._reset_game()

    def _stop_loop(self):
        """[PL] Anuluje zaplanowaną klatkę ruchu. / [EN] Cancels scheduled movement tick."""
        if self.loop_job is not None:
            try:
                self.root.after_cancel(self.loop_job)
            except Exception:
                pass
            self.loop_job = None

    def _current_delay_ms(self):
        """
        [PL] Oblicza odstęp między ruchami w ms (tempo rośnie wraz z wynikiem).
        [EN] Calculates movement interval in ms (speed increases with score).
        """
        speedup = (self.score // 30) * 4
        return max(65, 130 - speedup)

    def _reset_game(self):
        """[PL] Przygotowuje nową rundę na środku planszy. / [EN] Initializes a new round in the center of the board."""
        self._stop_loop()

        mid_x = GRID_COLS // 2
        mid_y = GRID_ROWS // 2
        self.snake = [(mid_x, mid_y), (mid_x - 1, mid_y), (mid_x - 2, mid_y)]
        self.direction = (1, 0)
        self.dir_queue = []
        self.obstacles = set()
        self.bonus_food = None
        self.bonus_ticks = 0

        self.score = 0
        self.nodes_eaten = 0
        self.state = "ready"

        if self.mode == "tunnel":
            self._generate_obstacles()

        self._spawn_food()
        self.var_score.set("0")
        self.var_length.set(str(len(self.snake)))

        # Styl przycisków trybu / Mode button highlighting
        if self.mode == "classic":
            self.btn_mode_classic.config(bg=ACCENT, fg=BG_MAIN)
            self.btn_mode_tunnel.config(bg=BTN_NEUTRAL, fg=FG_TEXT)
        else:
            self.btn_mode_tunnel.config(bg=ACCENT, fg=BG_MAIN)
            self.btn_mode_classic.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

        self._refresh_controls_ui()
        self._refresh_status()
        self._refresh_stats_ui()
        self._render_board()

    def _generate_obstacles(self):
        """
        [PL] Generuje losowe przeszkody dla trybu Tunel z zachowaniem bezpiecznej strefy startowej.
        [EN] Generates random obstacles for Tunnel mode while keeping the starting lane safe.
        """
        mid_y = GRID_ROWS // 2
        safe_cells = set(self.snake) | {(x, mid_y) for x in range(GRID_COLS)}
        candidates = [
            (x, y)
            for x in range(1, GRID_COLS - 1)
            for y in range(1, GRID_ROWS - 1)
            if (x, y) not in safe_cells
        ]
        self.obstacles = set(random.sample(candidates, min(14, len(candidates))))

    def _free_cells(self):
        """[PL] Zwraca listę wolnych pól na planszy. / [EN] Returns list of unoccupied board coordinates."""
        occupied = set(self.snake) | self.obstacles
        if self.food is not None:
            occupied.add(self.food)
        if self.bonus_food is not None:
            occupied.add(self.bonus_food)
        return [(x, y) for x in range(GRID_COLS) for y in range(GRID_ROWS) if (x, y) not in occupied]

    def _spawn_food(self):
        """[PL] Umieszcza standardowy węzeł danych na losowym wolnym polu. / [EN] Places standard data node on a random free tile."""
        free = self._free_cells()
        self.food = random.choice(free) if free else None

    def _spawn_bonus(self):
        """[PL] Umieszcza tymczasowy złoty bonus na planszy. / [EN] Places a timed gold bonus item on the board."""
        free = self._free_cells()
        if free:
            self.bonus_food = random.choice(free)
            self.bonus_ticks = 45

    def _toggle_start_pause(self):
        """[PL] Uruchamia, wstrzymuje lub wznawia rozgrywkę. / [EN] Starts, pauses, or resumes gameplay."""
        if self.state == "gameover":
            self._reset_game()
            self._start_loop()
        elif self.state in ("ready", "paused"):
            self._start_loop()
        elif self.state == "playing":
            self.state = "paused"
            self._stop_loop()
            self._refresh_controls_ui()
            self._refresh_status()

    def _start_loop(self):
        """[PL] Rozpoczyna pętlę ruchu węża. / [EN] Starts the snake movement tick loop."""
        self.state = "playing"
        self._refresh_controls_ui()
        self._refresh_status()
        self._stop_loop()
        self.loop_job = self.root.after(self._current_delay_ms(), self._step)

    def _step(self):
        """[PL] Wykonuje pojedynczy krok symulacji i sprawdza kolizje. / [EN] Executes a single simulation tick and collision check."""
        if self.state != "playing" or not self.root.winfo_exists():
            return

        if self.dir_queue:
            self.direction = self.dir_queue.pop(0)

        head_x, head_y = self.snake[0]
        next_x = head_x + self.direction[0]
        next_y = head_y + self.direction[1]

        if self.mode == "classic":
            if not (0 <= next_x < GRID_COLS and 0 <= next_y < GRID_ROWS):
                self._end_game()
                return
        else:
            next_x %= GRID_COLS
            next_y %= GRID_ROWS

        new_head = (next_x, next_y)
        will_grow = (new_head == self.food) or (new_head == self.bonus_food)
        body_to_check = self.snake if will_grow else self.snake[:-1]

        if new_head in body_to_check or new_head in self.obstacles:
            self._end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 10
            self.nodes_eaten += 1
            self._spawn_food()
            if self.bonus_food is None and self.nodes_eaten % 5 == 0:
                self._spawn_bonus()
        elif new_head == self.bonus_food:
            self.score += 30
            self.nodes_eaten += 1
            self.bonus_food = None
            self.bonus_ticks = 0
        else:
            self.snake.pop()

        if self.bonus_food is not None:
            self.bonus_ticks -= 1
            if self.bonus_ticks <= 0:
                self.bonus_food = None

        self.var_score.set(str(self.score))
        self.var_length.set(str(len(self.snake)))
        self._render_board()

        self.loop_job = self.root.after(self._current_delay_ms(), self._step)

    def _end_game(self):
        """[PL] Kończy grę po kolizji i zapisuje rekordy w data/snake_scores.json. / [EN] Ends game on collision and saves scores to data/snake_scores.json."""
        self.state = "gameover"
        self._stop_loop()

        self.stats["games_played"] += 1
        self.stats["total_nodes"] += self.nodes_eaten

        record_key = "best_classic" if self.mode == "classic" else "best_tunnel"
        if self.score > self.stats.get(record_key, 0):
            self.stats[record_key] = self.score

        _save_stats(self.stats)
        self._refresh_controls_ui()
        self._refresh_status()
        self._refresh_stats_ui()
        self._render_board()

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

    def _refresh_controls_ui(self):
        """[PL] Aktualizuje etykietę i kolor przycisku Start / Pauza. / [EN] Updates Start / Pause button label and color."""
        if self.state == "playing":
            self.btn_start_pause.config(text=self._t("btn_pause"), bg="#d97706")
        else:
            self.btn_start_pause.config(text=self._t("btn_start"), bg=BTN_GREEN)

    def _refresh_status(self):
        """[PL] Aktualizuje pasek komunikatu stanu gry. / [EN] Updates game status banner."""
        if self.state == "ready":
            self.lbl_status.config(text=self._t("status_ready"), fg=ACCENT)
        elif self.state == "playing":
            self.lbl_status.config(text=self._t("status_playing"), fg="#4ade80")
        elif self.state == "paused":
            self.lbl_status.config(text=self._t("status_paused"), fg="#fbbf24")
        else:
            self.lbl_status.config(text=f"{self._t('status_gameover')}{self.score}", fg="#f87171")

    def _refresh_stats_ui(self):
        """[PL] Odświeża wartości w karcie statystyk. / [EN] Refreshes values in the statistics card."""
        values = {
            "stat_played": str(self.stats.get("games_played", 0)),
            "stat_nodes": str(self.stats.get("total_nodes", 0)),
            "stat_best_classic": str(self.stats.get("best_classic", 0)),
            "stat_best_tunnel": str(self.stats.get("best_tunnel", 0))
        }
        for key, val_str in values.items():
            _, lbl_val = self.stat_labels[key]
            lbl_val.config(text=val_str)

    def _render_board(self):
        """[PL] Renderuje siatkę, przeszkody, pakiety danych oraz segmenty węża. / [EN] Renders grid, obstacles, data nodes, and snake segments."""
        self.canvas.delete("all")
        s = CELL_SIZE
        w = GRID_COLS * s
        h = GRID_ROWS * s

        # Subtelna siatka tła / Subtle background grid
        for col in range(1, GRID_COLS):
            self.canvas.create_line(col * s, 0, col * s, h, fill=GRID_LINE)
        for row in range(1, GRID_ROWS):
            self.canvas.create_line(0, row * s, w, row * s, fill=GRID_LINE)

        # Przeszkody w trybie Tunel / Obstacles in Tunnel mode
        for ox, oy in self.obstacles:
            x0, y0 = ox * s + 1, oy * s + 1
            x1, y1 = (ox + 1) * s - 1, (oy + 1) * s - 1
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=OBSTACLE_BG, outline=BORDER_COLOR)
            self.canvas.create_rectangle(x0 + 5, y0 + 5, x1 - 5, y1 - 5, fill=OBSTACLE_CORE, outline="")

        # Standardowy węzeł danych / Standard data node
        if self.food is not None:
            fx, fy = self.food
            self.canvas.create_oval(
                fx * s + 3, fy * s + 3,
                (fx + 1) * s - 3, (fy + 1) * s - 3,
                fill=FOOD_COLOR,
                outline="#bbf7d0",
                width=1
            )

        # Bonusowy pakiet energii / Timed bonus energy node
        if self.bonus_food is not None:
            bx, by = self.bonus_food
            cx, cy = bx * s + s / 2, by * s + s / 2
            r = s * 0.40
            self.canvas.create_polygon(
                cx, cy - r,
                cx + r, cy,
                cx, cy + r,
                cx - r, cy,
                fill=BONUS_COLOR,
                outline="#fef08a",
                width=1
            )

        # Segmenty węża / Snake segments
        for idx in range(len(self.snake) - 1, -1, -1):
            sx, sy = self.snake[idx]
            x0, y0 = sx * s + 1, sy * s + 1
            x1, y1 = (sx + 1) * s - 1, (sy + 1) * s - 1

            if idx == 0:
                head_col = "#f87171" if self.state == "gameover" else SNAKE_HEAD
                self.canvas.create_rectangle(x0, y0, x1, y1, fill=head_col, outline=SNAKE_OUTLINE, width=1)
                # Oczy / kierunek głowy / Directional head visor dots
                dx, dy = self.direction
                cx, cy = sx * s + s / 2, sy * s + s / 2
                if dx != 0:
                    ex = cx + dx * 4
                    self.canvas.create_oval(ex - 2, cy - 5, ex + 2, cy - 2, fill="#0f172a", outline="")
                    self.canvas.create_oval(ex - 2, cy + 2, ex + 2, cy + 5, fill="#0f172a", outline="")
                else:
                    ey = cy + dy * 4
                    self.canvas.create_oval(cx - 5, ey - 2, cx - 2, ey + 2, fill="#0f172a", outline="")
                    self.canvas.create_oval(cx + 2, ey - 2, cx + 5, ey + 2, fill="#0f172a", outline="")
            else:
                self.canvas.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill=SNAKE_BODY, outline=SNAKE_OUTLINE, width=1)


def open_game(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu gry po pozytywnej weryfikacji klucza sesji SAKS_SESSION_KEY.
    [EN] Game module entry point after passing SAKS_SESSION_KEY session verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = CyberSnakeApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


# Alias dla spójności wywołań w katalogu tools/ / Alias for consistent invocation in tools/
open_tool = open_game


if __name__ == "__main__":
    if open_game() is None:
        sys.exit(0)