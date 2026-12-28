#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł rozrywki: Asteroids — gra zręcznościowa
Entertainment Module: Asteroids — Arcade Game (PL / EN)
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
import time
import tkinter as tk
from tkinter import messagebox

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent if (SCRIPT_DIR.parent / "login.py").exists() else SCRIPT_DIR
SAVE_DIR = BASE_DIR / "data" / "entertainment"
SCORE_PATH = SAVE_DIR / "asteroids_scores.json"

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


ASTEROID_TIERS: dict[int, dict] = {
    3: {"radius": 42.0, "speed_min": 42.0, "speed_max": 85.0, "points": 20, "color": "#cbd5e1"},
    2: {"radius": 24.0, "speed_min": 75.0, "speed_max": 135.0, "points": 50, "color": "#94a3b8"},
    1: {"radius": 13.0, "speed_min": 115.0, "speed_max": 190.0, "points": 100, "color": "#f4a261"},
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


class SaksAsteroidsGame:
    """Silnik i interfejs graficzny gry wektorowej Asteroids dla SAKS Beta."""

    def __init__(self, parent: tk.Misc | None = None, lang: str = "pl") -> None:
        self.parent = parent
        self.lang = "en" if lang.lower() == "en" else "pl"
        self.is_standalone = parent is None

        self.win: tk.Tk | tk.Toplevel = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.win.resizable(False, False)
        if not self.is_standalone:
            self.win.transient(parent)
        self.win.configure(bg="#f5f1e8")

        self.width = 860
        self.height = 668
        self.arena_w = 836
        self.arena_h = 472
        _fit_and_center(self.win, self.width, self.height)

        self.running = True
        self.win.protocol("WM_DELETE_WINDOW", self.close_window)

        self.high_score = self._load_high_score()
        self.score = 0
        self.wave = 1
        self.lives = 3
        self.next_extra_life = 5000

        self.game_state = "menu"  # "menu", "playing", "paused", "gameover"
        self.pressed_keys: set[str] = set()
        self.last_frame_time = time.perf_counter()
        self.anim_phase = 0.0

        # Stan statku gracza
        self.ship: dict = {
            "x": self.arena_w / 2.0,
            "y": self.arena_h / 2.0,
            "vx": 0.0,
            "vy": 0.0,
            "angle": -math.pi / 2.0,
            "radius": 11.0,
            "invuln": 0.0,
            "thrusting": False,
            "alive": True,
            "respawn_timer": 0.0,
        }
        self.fire_cooldown = 0.0
        self.hyperspace_cooldown = 0.0
        self.wave_clear_timer = 0.0
        self.ufo_spawn_timer = 14.0

        # Obiekty w przestrzeni
        self.asteroids: list[dict] = []
        self.bullets: list[dict] = []
        self.particles: list[dict] = []
        self.popups: list[dict] = []
        self.ufo: dict | None = None

        self.stars = [
            (
                random.uniform(8, self.arena_w - 8),
                random.uniform(8, self.arena_h - 8),
                random.choice((1.0, 1.4, 1.8)),
                random.uniform(0.0, 6.28),
            )
            for _ in range(55)
        ]

        self._build_ui()
        self._bind_controls()
        self._spawn_demo_asteroids()
        self._update_hud()
        self._game_loop()

    def t(self, pl_text: str, en_text: str) -> str:
        """Zwraca napis w aktywnym języku."""
        return pl_text if self.lang == "pl" else en_text

    def _load_high_score(self) -> int:
        """Wczytuje najlepszy zapisany wynik z katalogu data/entertainment."""
        if not SCORE_PATH.exists():
            return 0
        try:
            data = json.loads(SCORE_PATH.read_text(encoding="utf-8"))
            return max(0, int(data.get("high_score", 0)))
        except (OSError, ValueError, json.JSONDecodeError):
            return 0

    def _save_high_score(self) -> None:
        """Zapisuje rekordowy wynik do pliku JSON."""
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            payload = {
                "high_score": self.high_score,
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }
            SCORE_PATH.write_text(
                json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
            )
        except OSError:
            pass

    def close_window(self) -> None:
        """Bezpiecznie zatrzymuje pętlę gry i zamyka okno."""
        self.running = False
        self.win.destroy()

    def _build_ui(self) -> None:
        """Buduje górny baner SAKS, pasek HUD, pole gry oraz panel sterowania."""
        self.win.title(
            self.t(
                "SAKS Beta — Asteroids (Rozrywka)",
                "SAKS Beta — Asteroids (Entertainment)",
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
        self.hero_canvas.create_polygon(
            cx, cy - 11, cx + 8, cy + 8, cx, cy + 4, cx - 8, cy + 8,
            fill="#f4a261", outline="#f8fafc", width=1,
        )

        self.banner_title_id = self.hero_canvas.create_text(
            84,
            23,
            text=self.t(
                "ASTEROIDS — WEKTOROWA GRA ZRĘCZNOŚCIOWA",
                "ASTEROIDS — VECTOR ARCADE GAME",
            ),
            anchor="w",
            fill="#f8fafc",
            font=("TkDefaultFont", 13, "bold"),
        )
        self.banner_sub_id = self.hero_canvas.create_text(
            84,
            48,
            text=self.t(
                "Oczyść sektor orbitalny, unikaj kolizji i bij rekordy punktowe SAKS",
                "Clear the orbital sector, avoid collisions, and set new SAKS high scores",
            ),
            anchor="w",
            fill="#cbd5e1",
            font=("TkDefaultFont", 9),
        )

        # --- Główny kontener ---
        body = tk.Frame(self.win, bg="#f5f1e8", padx=12, pady=8)
        body.pack(fill="both", expand=True)

        # Pasek HUD
        hud_bar = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=5,
        )
        hud_bar.pack(fill="x", pady=(0, 6))

        self.lbl_score = tk.Label(
            hud_bar,
            text="",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 10, "bold"),
            anchor="w",
        )
        self.lbl_score.pack(side="left", padx=(0, 16))

        self.lbl_high = tk.Label(
            hud_bar,
            text="",
            bg="#eef4fb",
            fg="#1a4b8c",
            font=("Consolas", 9, "bold"),
            padx=8,
            pady=1,
        )
        self.lbl_high.pack(side="left", padx=(0, 16))

        self.lbl_wave = tk.Label(
            hud_bar,
            text="",
            bg="#fef3c7",
            fg="#92400e",
            font=("Consolas", 9, "bold"),
            padx=8,
            pady=1,
        )
        self.lbl_wave.pack(side="left", padx=(0, 16))

        self.lbl_hyper = tk.Label(
            hud_bar,
            text="",
            bg="#e6f4ea",
            fg="#166534",
            font=("Consolas", 9, "bold"),
            padx=8,
            pady=1,
        )
        self.lbl_hyper.pack(side="left")

        self.lbl_lives = tk.Label(
            hud_bar,
            text="",
            bg="#fffdf9",
            fg="#991b1b",
            font=("Consolas", 10, "bold"),
            anchor="e",
        )
        self.lbl_lives.pack(side="right")

        # Pole gry Canvas
        arena_frame = tk.Frame(
            body,
            bg="#141e30",
            highlightbackground="#2b4c7e",
            highlightthickness=2,
        )
        arena_frame.pack()

        self.canvas = tk.Canvas(
            arena_frame,
            width=self.arena_w,
            height=self.arena_h,
            bg="#0b1120",
            highlightthickness=0,
        )
        self.canvas.pack()

        # Dolny pasek przycisków i legendy sterowania
        ctrl_bar = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        ctrl_bar.pack(fill="x", pady=(6, 0))

        self.btn_start = tk.Button(
            ctrl_bar,
            text=self.t("Nowa gra (Enter)", "New Game (Enter)"),
            bg="#2b5b44",
            fg="#ffffff",
            activebackground="#357054",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self.start_new_game,
        )
        self.btn_start.pack(side="left", padx=(0, 6))

        self.btn_pause = tk.Button(
            ctrl_bar,
            text=self.t("Pauza (P)", "Pause (P)"),
            bg="#1a4b8c",
            fg="#ffffff",
            activebackground="#235ea8",
            activeforeground="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self.toggle_pause,
        )
        self.btn_pause.pack(side="left", padx=(0, 10))

        self.lbl_controls = tk.Label(
            ctrl_bar,
            text=self.t(
                "Sterowanie: ←/→ lub A/D obrót • ↑/W ciąg • Spacja strzał • Shift/H skok",
                "Controls: ←/→ or A/D turn • ↑/W thrust • Space fire • Shift/H hyperspace",
            ),
            bg="#fffdf9",
            fg="#475569",
            font=("Consolas", 8),
            anchor="w",
        )
        self.lbl_controls.pack(side="left", fill="x", expand=True)

        self.btn_close = tk.Button(
            ctrl_bar,
            text=self.t("Zamknij", "Close"),
            bg="#e7e0d2",
            font=("TkDefaultFont", 8),
            padx=10,
            pady=2,
            cursor="hand2",
            command=self.close_window,
        )
        self.btn_close.pack(side="right", padx=(6, 0))

        self.btn_lang = tk.Button(
            ctrl_bar,
            text="EN" if self.lang == "pl" else "PL",
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            width=4,
            pady=2,
            cursor="hand2",
            command=self.toggle_language,
        )
        self.btn_lang.pack(side="right")

    def _bind_controls(self) -> None:
        self.win.bind("<KeyPress>", self._on_key_press)
        self.win.bind("<KeyRelease>", self._on_key_release)
        self.win.bind("<FocusOut>", lambda _e: self.pressed_keys.clear())

    def _normalize_key(self, event: tk.Event) -> str:
        sym = str(getattr(event, "keysym", "")).lower()
        code = int(getattr(event, "keycode", 0))
        if sym in ("left", "a") or code == 65:
            return "left"
        if sym in ("right", "d") or code == 68:
            return "right"
        if sym in ("up", "w") or code == 87:
            return "up"
        if sym == "space" or code == 32:
            return "space"
        if sym in ("shift_l", "shift_r", "h") or code in (16, 72):
            return "hyper"
        if sym == "p" or code == 80:
            return "pause"
        if sym in ("return", "kp_enter") or code == 13:
            return "enter"
        if sym == "escape" or code == 27:
            return "escape"
        return sym

    def _on_key_press(self, event: tk.Event) -> None:
        key = self._normalize_key(event)
        if key == "pause":
            self.toggle_pause()
            return
        if key == "enter" and self.game_state in ("menu", "gameover"):
            self.start_new_game()
            return
        if key == "hyper" and self.game_state == "playing":
            self._trigger_hyperspace()
            return
        self.pressed_keys.add(key)

    def _on_key_release(self, event: tk.Event) -> None:
        key = self._normalize_key(event)
        self.pressed_keys.discard(key)

    def toggle_language(self) -> None:
        """Przełącza język interfejsu (PL <-> EN) w locie."""
        self.lang = "en" if self.lang == "pl" else "pl"
        self.win.title(
            self.t(
                "SAKS Beta — Asteroids (Rozrywka)",
                "SAKS Beta — Asteroids (Entertainment)",
            )
        )
        self.hero_canvas.itemconfigure(
            self.banner_title_id,
            text=self.t(
                "ASTEROIDS — WEKTOROWA GRA ZRĘCZNOŚCIOWA",
                "ASTEROIDS — VECTOR ARCADE GAME",
            ),
        )
        self.hero_canvas.itemconfigure(
            self.banner_sub_id,
            text=self.t(
                "Oczyść sektor orbitalny, unikaj kolizji i bij rekordy punktowe SAKS",
                "Clear the orbital sector, avoid collisions, and set new SAKS high scores",
            ),
        )
        self.btn_start.configure(text=self.t("Nowa gra (Enter)", "New Game (Enter)"))
        self.btn_pause.configure(text=self.t("Pauza (P)", "Pause (P)"))
        self.btn_close.configure(text=self.t("Zamknij", "Close"))
        self.btn_lang.configure(text="EN" if self.lang == "pl" else "PL")
        self.lbl_controls.configure(
            text=self.t(
                "Sterowanie: ←/→ lub A/D obrót • ↑/W ciąg • Spacja strzał • Shift/H skok",
                "Controls: ←/→ or A/D turn • ↑/W thrust • Space fire • Shift/H hyperspace",
            )
        )
        self._update_hud()

    def toggle_pause(self) -> None:
        """Wstrzymuje lub wznawia aktywną rozgrywkę."""
        if self.game_state == "playing":
            self.game_state = "paused"
            self.pressed_keys.clear()
        elif self.game_state == "paused":
            self.game_state = "playing"
            self.last_frame_time = time.perf_counter()

    def _make_asteroid(
        self,
        tier: int,
        x: float | None = None,
        y: float | None = None,
        avoid_center: bool = False,
    ) -> dict:
        """Tworzy asteroidę z proceduralnym wielokątem wektorowym."""
        spec = ASTEROID_TIERS[tier]
        radius = spec["radius"]

        if x is None or y is None:
            while True:
                px = random.uniform(0.0, float(self.arena_w))
                py = random.uniform(0.0, float(self.arena_h))
                if not avoid_center:
                    break
                dist = math.hypot(px - self.arena_w / 2.0, py - self.arena_h / 2.0)
                if dist > 150.0:
                    break
        else:
            px, py = x, y

        angle = random.uniform(0.0, 2.0 * math.pi)
        wave_mult = 1.0 + min(0.65, (self.wave - 1) * 0.08)
        speed = random.uniform(spec["speed_min"], spec["speed_max"]) * wave_mult

        num_verts = random.randint(10, 14)
        shape: list[tuple[float, float]] = []
        for i in range(num_verts):
            theta = (2.0 * math.pi * i) / num_verts
            jitter = random.uniform(0.74, 1.18)
            shape.append((theta, radius * jitter))

        return {
            "tier": tier,
            "x": px,
            "y": py,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "radius": radius,
            "rot": random.uniform(0.0, 2.0 * math.pi),
            "rot_speed": random.uniform(-1.9, 1.9),
            "shape": shape,
            "color": spec["color"],
        }

    def _spawn_demo_asteroids(self) -> None:
        """Tworzy asteroidy tła na ekranie powitalnym."""
        self.asteroids.clear()
        for _ in range(6):
            self.asteroids.append(self._make_asteroid(random.choice((3, 3, 2))))

    def _spawn_wave(self, wave_num: int) -> None:
        """Generuje kolejną falę asteroid z bezpieczną strefą wokół środka."""
        self.asteroids.clear()
        count = min(10, 3 + wave_num)
        for _ in range(count):
            self.asteroids.append(self._make_asteroid(3, avoid_center=True))
        self.ufo = None
        self.ufo_spawn_timer = max(8.0, 16.0 - wave_num * 0.8)

    def start_new_game(self) -> None:
        """Resetuje parametry rozgrywki i uruchamia 1. falę."""
        self.score = 0
        self.wave = 1
        self.lives = 3
        self.next_extra_life = 5000
        self.game_state = "playing"
        self.pressed_keys.clear()
        self.bullets.clear()
        self.particles.clear()
        self.popups.clear()
        self.ufo = None
        self.fire_cooldown = 0.0
        self.hyperspace_cooldown = 0.0
        self.wave_clear_timer = 0.0

        self._reset_ship(invuln_duration=2.6)
        self._spawn_wave(1)
        self._update_hud()
        self.canvas.focus_set()

    def _reset_ship(self, invuln_duration: float = 2.5) -> None:
        self.ship.update(
            {
                "x": self.arena_w / 2.0,
                "y": self.arena_h / 2.0,
                "vx": 0.0,
                "vy": 0.0,
                "angle": -math.pi / 2.0,
                "invuln": invuln_duration,
                "thrusting": False,
                "alive": True,
                "respawn_timer": 0.0,
            }
        )

    def _add_score(self, pts: int, x: float | None = None, y: float | None = None) -> None:
        self.score += pts
        if self.score > self.high_score:
            self.high_score = self.score
            self._save_high_score()

        if self.score >= self.next_extra_life:
            self.lives = min(6, self.lives + 1)
            self.next_extra_life += 5000
            if x is not None and y is not None:
                self.popups.append(
                    {
                        "x": x,
                        "y": y - 16,
                        "text": self.t("+1 ŻYCIE!", "+1 LIFE!"),
                        "color": "#22c55e",
                        "life": 1.3,
                    }
                )

        if x is not None and y is not None:
            self.popups.append(
                {
                    "x": x,
                    "y": y,
                    "text": f"+{pts}",
                    "color": "#f8fafc",
                    "life": 0.85,
                }
            )

    def _spawn_explosion(self, x: float, y: float, color: str, count: int = 14) -> None:
        for _ in range(count):
            ang = random.uniform(0.0, 2.0 * math.pi)
            spd = random.uniform(35.0, 175.0)
            life = random.uniform(0.35, 0.85)
            self.particles.append(
                {
                    "x": x,
                    "y": y,
                    "vx": math.cos(ang) * spd,
                    "vy": math.sin(ang) * spd,
                    "life": life,
                    "max_life": life,
                    "color": color,
                }
            )

    def _fire_bullet(self) -> None:
        if len(self.bullets) >= 6 or self.fire_cooldown > 0.0:
            return
        ang = self.ship["angle"]
        nose_x = self.ship["x"] + math.cos(ang) * 15.0
        nose_y = self.ship["y"] + math.sin(ang) * 15.0
        bullet_speed = 520.0
        self.bullets.append(
            {
                "x": nose_x,
                "y": nose_y,
                "vx": self.ship["vx"] * 0.25 + math.cos(ang) * bullet_speed,
                "vy": self.ship["vy"] * 0.25 + math.sin(ang) * bullet_speed,
                "life": 1.15,
                "from_ufo": False,
            }
        )
        self.fire_cooldown = 0.17

    def _trigger_hyperspace(self) -> None:
        if not self.ship["alive"] or self.hyperspace_cooldown > 0.0:
            return
        self._spawn_explosion(self.ship["x"], self.ship["y"], "#38bdf8", count=12)

        for _ in range(25):
            nx = random.uniform(50.0, self.arena_w - 50.0)
            ny = random.uniform(50.0, self.arena_h - 50.0)
            if all(math.hypot(nx - a["x"], ny - a["y"]) > a["radius"] + 55.0 for a in self.asteroids):
                break
        self.ship["x"] = nx
        self.ship["y"] = ny
        self.ship["vx"] *= 0.2
        self.ship["vy"] *= 0.2
        self.ship["invuln"] = max(self.ship["invuln"], 1.1)
        self.hyperspace_cooldown = 4.5
        self._spawn_explosion(nx, ny, "#38bdf8", count=12)

    def _spawn_ufo(self) -> None:
        from_left = random.choice((True, False))
        vx = random.uniform(110.0, 150.0) * (1 if from_left else -1)
        self.ufo = {
            "x": 0.0 if from_left else float(self.arena_w),
            "y": random.uniform(55.0, self.arena_h - 55.0),
            "vx": vx,
            "vy": random.uniform(-35.0, 35.0),
            "radius": 16.0,
            "fire_timer": 1.6,
            "dir_timer": 2.0,
        }

    def _destroy_ship(self) -> None:
        if not self.ship["alive"] or self.ship["invuln"] > 0.0:
            return
        self.ship["alive"] = False
        self.ship["thrusting"] = False
        self.lives -= 1
        self._spawn_explosion(self.ship["x"], self.ship["y"], "#f4a261", count=26)

        if self.lives <= 0:
            self.lives = 0
            self.game_state = "gameover"
            self.pressed_keys.clear()
        else:
            self.ship["respawn_timer"] = 1.6

    def _update_physics(self, dt: float) -> None:
        """Aktualizuje ruch obiektów, kolizje oraz stan fal."""
        # Aktualizacja dryfu tła także w menu i po zakończeniu gry
        for ast in self.asteroids:
            ast["x"] = (ast["x"] + ast["vx"] * dt) % self.arena_w
            ast["y"] = (ast["y"] + ast["vy"] * dt) % self.arena_h
            ast["rot"] += ast["rot_speed"] * dt

        for p in self.particles[:]:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["life"] -= dt
            if p["life"] <= 0.0:
                self.particles.remove(p)

        for pop in self.popups[:]:
            pop["y"] -= 24.0 * dt
            pop["life"] -= dt
            if pop["life"] <= 0.0:
                self.popups.remove(pop)

        if self.game_state != "playing":
            return

        # Odliczanie czasu odnowienia
        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        self.hyperspace_cooldown = max(0.0, self.hyperspace_cooldown - dt)

        # Obsługa odradzania statku
        if not self.ship["alive"]:
            self.ship["respawn_timer"] -= dt
            if self.ship["respawn_timer"] <= 0.0:
                self._reset_ship(invuln_duration=2.8)
        else:
            if self.ship["invuln"] > 0.0:
                self.ship["invuln"] = max(0.0, self.ship["invuln"] - dt)

            turn_speed = 4.4
            if "left" in self.pressed_keys:
                self.ship["angle"] -= turn_speed * dt
            if "right" in self.pressed_keys:
                self.ship["angle"] += turn_speed * dt

            if "up" in self.pressed_keys:
                self.ship["thrusting"] = True
                thrust = 310.0
                self.ship["vx"] += math.cos(self.ship["angle"]) * thrust * dt
                self.ship["vy"] += math.sin(self.ship["angle"]) * thrust * dt
                if random.random() < 0.45:
                    exhaust_ang = self.ship["angle"] + math.pi + random.uniform(-0.35, 0.35)
                    self.particles.append(
                        {
                            "x": self.ship["x"] - math.cos(self.ship["angle"]) * 11.0,
                            "y": self.ship["y"] - math.sin(self.ship["angle"]) * 11.0,
                            "vx": self.ship["vx"] * 0.2 + math.cos(exhaust_ang) * 90.0,
                            "vy": self.ship["vy"] * 0.2 + math.sin(exhaust_ang) * 90.0,
                            "life": 0.22,
                            "max_life": 0.22,
                            "color": "#e09f3e",
                        }
                    )
            else:
                self.ship["thrusting"] = False

            if "space" in self.pressed_keys:
                self._fire_bullet()

            # Lekkie tłumienie i limit prędkości maksymalnej
            drag = math.pow(0.68, dt)
            self.ship["vx"] *= drag
            self.ship["vy"] *= drag
            speed = math.hypot(self.ship["vx"], self.ship["vy"])
            max_speed = 360.0
            if speed > max_speed:
                scale = max_speed / speed
                self.ship["vx"] *= scale
                self.ship["vy"] *= scale

            self.ship["x"] = (self.ship["x"] + self.ship["vx"] * dt) % self.arena_w
            self.ship["y"] = (self.ship["y"] + self.ship["vy"] * dt) % self.arena_h

        # Pociski
        for b in self.bullets[:]:
            b["x"] = (b["x"] + b["vx"] * dt) % self.arena_w
            b["y"] = (b["y"] + b["vy"] * dt) % self.arena_h
            b["life"] -= dt
            if b["life"] <= 0.0:
                self.bullets.remove(b)

        # Sonda UFO (od 2. fali)
        if self.wave >= 2 and self.ufo is None:
            self.ufo_spawn_timer -= dt
            if self.ufo_spawn_timer <= 0.0:
                self._spawn_ufo()

        if self.ufo is not None:
            u = self.ufo
            u["x"] += u["vx"] * dt
            u["y"] = (u["y"] + u["vy"] * dt) % self.arena_h
            u["dir_timer"] -= dt
            if u["dir_timer"] <= 0.0:
                u["vy"] = random.uniform(-55.0, 55.0)
                u["dir_timer"] = random.uniform(1.4, 2.6)

            u["fire_timer"] -= dt
            if u["fire_timer"] <= 0.0 and self.ship["alive"]:
                aim = math.atan2(self.ship["y"] - u["y"], self.ship["x"] - u["x"]) + random.uniform(-0.28, 0.28)
                self.bullets.append(
                    {
                        "x": u["x"],
                        "y": u["y"],
                        "vx": math.cos(aim) * 260.0,
                        "vy": math.sin(aim) * 260.0,
                        "life": 1.4,
                        "from_ufo": True,
                    }
                )
                u["fire_timer"] = max(1.1, 2.2 - self.wave * 0.1)

            if u["x"] < -30.0 or u["x"] > self.arena_w + 30.0:
                self.ufo = None
                self.ufo_spawn_timer = random.uniform(12.0, 18.0)

        # Kolizje pocisków z asteroidami i UFO
        new_asteroids: list[dict] = []
        for b in self.bullets[:]:
            if b.get("from_ufo"):
                if self.ship["alive"] and math.hypot(b["x"] - self.ship["x"], b["y"] - self.ship["y"]) <= self.ship["radius"] + 3.0:
                    if b in self.bullets:
                        self.bullets.remove(b)
                    self._destroy_ship()
                continue

            hit_registered = False
            for ast in self.asteroids[:]:
                if math.hypot(b["x"] - ast["x"], b["y"] - ast["y"]) <= ast["radius"] * 0.9 + 3.0:
                    if b in self.bullets:
                        self.bullets.remove(b)
                    self.asteroids.remove(ast)
                    tier = ast["tier"]
                    pts = ASTEROID_TIERS[tier]["points"]
                    self._add_score(pts, ast["x"], ast["y"])
                    self._spawn_explosion(ast["x"], ast["y"], ast["color"], count=8 + tier * 4)

                    if tier > 1:
                        for _ in range(2):
                            new_asteroids.append(self._make_asteroid(tier - 1, ast["x"], ast["y"]))
                    hit_registered = True
                    break

            if not hit_registered and self.ufo is not None:
                if math.hypot(b["x"] - self.ufo["x"], b["y"] - self.ufo["y"]) <= self.ufo["radius"] + 4.0:
                    if b in self.bullets:
                        self.bullets.remove(b)
                    ux, uy = self.ufo["x"], self.ufo["y"]
                    self.ufo = None
                    self.ufo_spawn_timer = random.uniform(14.0, 20.0)
                    self._add_score(250, ux, uy)
                    self._spawn_explosion(ux, uy, "#38bdf8", count=20)

        self.asteroids.extend(new_asteroids)

        # Kolizje statku z asteroidami lub UFO
        if self.ship["alive"] and self.ship["invuln"] <= 0.0:
            for ast in self.asteroids:
                if math.hypot(self.ship["x"] - ast["x"], self.ship["y"] - ast["y"]) <= self.ship["radius"] + ast["radius"] * 0.82:
                    self._destroy_ship()
                    break

            if self.ship["alive"] and self.ufo is not None:
                if math.hypot(self.ship["x"] - self.ufo["x"], self.ship["y"] - self.ufo["y"]) <= self.ship["radius"] + self.ufo["radius"]:
                    self._destroy_ship()

        # Następna fala po oczyszczeniu sektora
        if not self.asteroids and self.ufo is None:
            self.wave_clear_timer += dt
            if self.wave_clear_timer >= 1.2:
                self.wave_clear_timer = 0.0
                self.wave += 1
                self.ship["invuln"] = max(self.ship["invuln"], 2.0)
                self._spawn_wave(self.wave)

    def _update_hud(self) -> None:
        """Odświeża napisy na pasku wyników."""
        self.lbl_score.configure(
            text=f"{self.t('WYNIK', 'SCORE')}: {self.score:06d}"
        )
        self.lbl_high.configure(
            text=f"{self.t('REKORD', 'BEST')}: {self.high_score:06d}"
        )
        self.lbl_wave.configure(
            text=f"{self.t('FALA', 'WAVE')}: {self.wave}"
        )

        if self.hyperspace_cooldown <= 0.0:
            hyper_txt = self.t("SKOK: GOTOWY", "JUMP: READY")
            self.lbl_hyper.configure(text=hyper_txt, bg="#e6f4ea", fg="#166534")
        else:
            hyper_txt = f"{self.t('SKOK', 'JUMP')}: {self.hyperspace_cooldown:.1f}s"
            self.lbl_hyper.configure(text=hyper_txt, bg="#f1f5f9", fg="#64748b")

        ships_icons = "▲ " * self.lives if self.lives > 0 else "0"
        self.lbl_lives.configure(
            text=f"{self.t('STATKI', 'SHIPS')}: {ships_icons.strip()}"
        )

    def _render_scene(self) -> None:
        """Renderuje wszystkie obiekty wektorowe i nakładki na Canvas."""
        c = self.canvas
        if not c.winfo_exists():
            return
        c.delete("all")

        # Gwiazdy w tle
        for sx, sy, sr, shift in self.stars:
            bright = math.sin(self.anim_phase * 1.8 + shift)
            col = "#cbd5e1" if bright > 0.35 else ("#64748b" if bright > -0.4 else "#334155")
            c.create_oval(sx - sr, sy - sr, sx + sr, sy + sr, fill=col, outline="")

        # Asteroidy
        for ast in self.asteroids:
            pts: list[float] = []
            for theta, r in ast["shape"]:
                ang = theta + ast["rot"]
                pts.extend((ast["x"] + math.cos(ang) * r, ast["y"] + math.sin(ang) * r))
            c.create_polygon(pts, fill="#162033", outline=ast["color"], width=1.8)

        # Sonda UFO
        if self.ufo is not None:
            ux, uy = self.ufo["x"], self.ufo["y"]
            c.create_oval(ux - 16, uy - 6, ux + 16, uy + 6, fill="#1e2f4d", outline="#38bdf8", width=1.8)
            c.create_arc(ux - 9, uy - 12, ux + 9, uy + 2, start=0, extent=180, outline="#e09f3e", width=1.6, style=tk.ARC)
            c.create_line(ux - 10, uy, ux + 10, uy, fill="#f4a261", width=1.4)

        # Pociski
        for b in self.bullets:
            col = "#ef4444" if b.get("from_ufo") else "#38bdf8"
            c.create_oval(b["x"] - 2.6, b["y"] - 2.6, b["x"] + 2.6, b["y"] + 2.6, fill=col, outline="#f8fafc", width=0.6)

        # Statek gracza
        if self.game_state in ("playing", "paused") and self.ship["alive"]:
            blink_hide = self.ship["invuln"] > 0.0 and int(self.ship["invuln"] * 12) % 2 == 1
            if not blink_hide:
                sx, sy, ang = self.ship["x"], self.ship["y"], self.ship["angle"]
                nose = (sx + math.cos(ang) * 15.0, sy + math.sin(ang) * 15.0)
                left_wing = (sx + math.cos(ang + 2.45) * 13.0, sy + math.sin(ang + 2.45) * 13.0)
                rear = (sx + math.cos(ang + math.pi) * 6.5, sy + math.sin(ang + math.pi) * 6.5)
                right_wing = (sx + math.cos(ang - 2.45) * 13.0, sy + math.sin(ang - 2.45) * 13.0)

                if self.ship["thrusting"] and self.game_state == "playing":
                    flame_len = random.uniform(13.0, 20.0)
                    flame_tip = (sx + math.cos(ang + math.pi) * flame_len, sy + math.sin(ang + math.pi) * flame_len)
                    f_l = (sx + math.cos(ang + 2.75) * 8.0, sy + math.sin(ang + 2.75) * 8.0)
                    f_r = (sx + math.cos(ang - 2.75) * 8.0, sy + math.sin(ang - 2.75) * 8.0)
                    c.create_polygon(
                        f_l[0], f_l[1], flame_tip[0], flame_tip[1], f_r[0], f_r[1],
                        fill="#f4a261", outline="#fef08a", width=1
                    )

                c.create_polygon(
                    nose[0], nose[1],
                    left_wing[0], left_wing[1],
                    rear[0], rear[1],
                    right_wing[0], right_wing[1],
                    fill="#1e2f4d",
                    outline="#f8fafc",
                    width=1.8,
                )

                if self.ship["invuln"] > 0.0:
                    c.create_oval(sx - 19, sy - 19, sx + 19, sy + 19, outline="#38bdf8", width=1.2, dash=(3, 3))

        # Cząsteczki wybuchów i ciągu
        for p in self.particles:
            r = 2.4 * (p["life"] / p["max_life"])
            c.create_oval(p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r, fill=p["color"], outline="")

        # Komunikaty punktów
        for pop in self.popups:
            c.create_text(
                pop["x"],
                pop["y"],
                text=pop["text"],
                fill=pop["color"],
                font=("Consolas", 9, "bold"),
            )

        # Nakładki stanów gry
        mid_x, mid_y = self.arena_w / 2.0, self.arena_h / 2.0
        if self.game_state == "menu":
            c.create_rectangle(
                mid_x - 235, mid_y - 88, mid_x + 235, mid_y + 88,
                fill="#141e30", outline="#e09f3e", width=2
            )
            c.create_text(
                mid_x, mid_y - 46,
                text="SAKS ASTEROIDS",
                fill="#f8fafc",
                font=("Consolas", 20, "bold"),
            )
            c.create_text(
                mid_x, mid_y - 10,
                text=self.t(
                    "Rozbijaj asteroidy, unikaj zderzeń i zdobywaj dodatkowe statki co 5000 pkt.",
                    "Shatter asteroids, evade impacts, and earn extra ships every 5000 pts.",
                ),
                fill="#cbd5e1",
                font=("TkDefaultFont", 9),
            )
            c.create_text(
                mid_x, mid_y + 34,
                text=self.t(
                    "Naciśnij ENTER lub kliknij „Nowa gra”, aby wystartować",
                    "Press ENTER or click 'New Game' to launch",
                ),
                fill="#86efac",
                font=("Consolas", 10, "bold"),
            )

        elif self.game_state == "paused":
            c.create_rectangle(
                mid_x - 165, mid_y - 45, mid_x + 165, mid_y + 45,
                fill="#141e30", outline="#38bdf8", width=2
            )
            c.create_text(
                mid_x, mid_y - 10,
                text=self.t("PAUZA", "PAUSED"),
                fill="#f8fafc",
                font=("Consolas", 18, "bold"),
            )
            c.create_text(
                mid_x, mid_y + 20,
                text=self.t("Naciśnij P, aby wznowić", "Press P to resume"),
                fill="#cbd5e1",
                font=("TkDefaultFont", 9),
            )

        elif self.game_state == "gameover":
            c.create_rectangle(
                mid_x - 220, mid_y - 82, mid_x + 220, mid_y + 82,
                fill="#141e30", outline="#ef4444", width=2
            )
            c.create_text(
                mid_x, mid_y - 44,
                text=self.t("KONIEC MISJI", "MISSION OVER"),
                fill="#f87171",
                font=("Consolas", 19, "bold"),
            )
            c.create_text(
                mid_x, mid_y - 8,
                text=f"{self.t('Wynik końcowy', 'Final Score')}: {self.score}   |   {self.t('Rekord', 'High Score')}: {self.high_score}",
                fill="#f8fafc",
                font=("Consolas", 10, "bold"),
            )
            c.create_text(
                mid_x, mid_y + 34,
                text=self.t(
                    "Naciśnij ENTER lub „Nowa gra”, aby zagrać ponownie",
                    "Press ENTER or 'New Game' to play again",
                ),
                fill="#86efac",
                font=("Consolas", 9, "bold"),
            )

    def _game_loop(self) -> None:
        """Główna pętla klatek gry (~60 FPS)."""
        if not self.running:
            return
        try:
            if not self.win.winfo_exists():
                return

            now = time.perf_counter()
            dt = min(0.05, max(0.001, now - self.last_frame_time))
            self.last_frame_time = now
            self.anim_phase += dt

            r = 23.0 + 1.8 * math.sin(self.anim_phase * 2.2)
            self.hero_canvas.coords(self.banner_ring, 44 - r, 37 - r, 44 + r, 37 + r)

            self._update_physics(dt)
            self._update_hud()
            self._render_scene()

            self.win.after(16, self._game_loop)
        except tk.TclError:
            self.running = False


def open_asteroids_pl(parent: tk.Misc | None = None) -> None:
    """Otwiera grę Asteroids w wersji polskiej."""
    game = SaksAsteroidsGame(parent, lang="pl")
    if parent is None:
        game.win.mainloop()


def open_asteroids_en(parent: tk.Misc | None = None) -> None:
    """Opens the Asteroids game in English."""
    game = SaksAsteroidsGame(parent, lang="en")
    if parent is None:
        game.win.mainloop()


def main() -> None:
    lang = _detect_initial_lang()
    game = SaksAsteroidsGame(parent=None, lang=lang)
    game.win.mainloop()


if __name__ == "__main__":
    main()