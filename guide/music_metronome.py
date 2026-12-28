#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PL: Metronom studyjny, trener tempa, kalkulator delay/LFO i launcher modułów z katalogu music/ dla SAKS Beta.
EN: Studio Metronome, Tempo Trainer, Delay/LFO Calculator, and music/ Modules Launcher for SAKS Beta.
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import ast
import csv
import io
import json
import math
import os
import shutil
import struct
import subprocess # nosec B404
import sys
import tempfile
import threading
import time
import tkinter as tk
import wave
from collections import Counter
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

if sys.platform == "win32":
    import winsound


CURRENT_DIR = Path(__file__).resolve().parent
SUBDIR_NAME = CURRENT_DIR.name
BASE_DIR = CURRENT_DIR.parent
MUSIC_DIR = CURRENT_DIR / "music"
DATA_DIR = BASE_DIR / "data" / "music"
MEMORY_FILE = DATA_DIR / "metronome_memory.json"
CSV_EXPORT_FILE = DATA_DIR / "practice_log_export.csv"

if sys.platform == "win32":
    UI_FONT = "Segoe UI"
elif sys.platform == "darwin":
    UI_FONT = "Helvetica Neue"
else:
    UI_FONT = "DejaVu Sans"


def verify_saks_session() -> None:
    """Blokuje uruchomienie poza główną sesją SAKS Beta (wymaga SAKS_SESSION_KEY)."""
    if os.environ.get("SAKS_SESSION_KEY"):
        return

    guard_root = tk.Tk()
    guard_root.withdraw()

    launch_login = messagebox.askyesno(
        "SAKS Beta — Brak autoryzacji sesji / Unauthorized Session",
        "Ten moduł należy do systemu SAKS Beta (GPLv3) i wymaga aktywnej sesji z login.py.\n"
        "This module requires an active SAKS Beta session started via login.py.\n\n"
        "Czy uruchomić teraz główny panel logowania (login.py)?\n"
        "Do you want to launch login.py now?",
    )

    if launch_login:
        login_script = BASE_DIR / "login.py"
        if login_script.is_file():
            subprocess.Popen(
                [sys.executable, str(login_script)],
                cwd=str(BASE_DIR),
            ) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta — Błąd / Error",
                f"Nie odnaleziono pliku / File not found:\n{login_script}",
            )

    guard_root.destroy()
    sys.exit(0)


TRANSLATIONS = {
    "pl": {
        "window_title": "SAKS Beta (GPLv3) — Metronom studyjny i moduły muzyczne",
        "header": "Metronom studyjny i moduły muzyczne",
        "subtitle": f"Generator rytmu (BPM), trener tempa, kalkulator delay / LFO oraz centrum modułów {SUBDIR_NAME}/music/.",
        "tab_metronome": "Metronom i moduły",
        "tab_delay": "Kalkulator delay / LFO",
        "tab_stats": "Statystyki i pamięć",
        "beat_hint": "Kliknij diodę taktu, aby zmienić: akcent (żółty) → zwykły (niebieski) → cisza (ciemny)",
        "tempo_label": "Tempo (BPM):",
        "meter_label": "Metrum:",
        "subdiv_label": "Podział:",
        "tap_btn": "Tap tempo (T)",
        "presets_label": "Presety:",
        "save_preset_btn": "+ Zapisz BPM",
        "ramp_enable": "Trener tempa (auto-ramp):",
        "ramp_from": "Start:",
        "ramp_to": "Cel:",
        "ramp_step": "Krok BPM:",
        "ramp_bars": "Co taktów:",
        "ramp_idle": "Nieaktywny",
        "ramp_progress": "Takt {cur}/{total} (cel: {target} BPM)",
        "ramp_done": "Osiągnięto cel: {target} BPM",
        "start_btn": "Start",
        "stop_btn": "Stop",
        "reset_btn": "Przywróć domyślne",
        "reset_confirm": "Przywrócić ustawienia startowe metronomu (120 BPM, 4/4, podział 1/4, domyślne presety i akcenty)?\n\nHistoria sesji w statystykach pozostanie bez zmian.",
        "reset_done": "Przywrócono ustawienia startowe (120 BPM, 4/4, podział 1/4)",
        "close_btn": "Zamknij",
        "status_stopped": "Zatrzymany | Pamięć: data/music/metronome_memory.json",
        "status_playing": "Gra: {bpm} BPM | Metrum: {meter} | Podział: {subdiv}",
        "status_tap": "Tap tempo: ustawiono {bpm} BPM ({taps} uderzeń)",
        "memory_saved": "Zapisano {bpm} BPM ({meter}, {subdiv}) w pamięci JSON",
        "modules_section": f"Wykryte moduły muzyczne ({SUBDIR_NAME}/music/*.py)",
        "refresh_btn": "Odśwież listę",
        "launch_btn": "Uruchom",
        "no_modules": f"Nie znaleziono plików *.py w katalogu {SUBDIR_NAME}/music/.",
        "default_desc": "Moduł muzyczny SAKS Beta (GPLv3).",
        "delay_header": "Przelicznik czasu (ms) i częstotliwości LFO (Hz) dla aktualnego tempa",
        "delay_hint": "Pomaga ustawić czas echa/pogłosu (ms) lub szybkość modulacji LFO (Hz) w programach DAW. Kliknij przycisk ms lub Hz, aby skopiować wynik do schowka (Ctrl+V).",
        "delay_clip_label": "Schowek systemowy (Ctrl+V):",
        "delay_clip_empty": "Kliknij dowolną wartość ms lub Hz w tabeli poniżej, aby ją skopiować...",
        "delay_copied": "{val}   ({note} — {mod})",
        "col_note": "Wartość nutowa",
        "col_straight": "Prosta (1x)",
        "col_dotted": "Z kropką (1.5x)",
        "col_triplet": "Triola (2/3x)",
        "mod_straight": "prosta",
        "mod_dotted": "z kropką",
        "mod_triplet": "triola",
        "stats_sessions": "Liczba sesji",
        "stats_time": "Łączny czas",
        "stats_fav_bpm": "Najczęstsze BPM",
        "stats_last_date": "Ostatnia sesja",
        "stats_log_title": "Historia sesji ćwiczeń (data/music/metronome_memory.json)",
        "stats_empty": "Brak zapisanych sesji. Uruchom metronom na minimum 1 sekundę, aby zapisać wpis.",
        "export_csv_btn": "Eksportuj CSV",
        "clear_history_btn": "Wyczyść historię",
        "clear_confirm": "Czy na pewno wyczyścić historię ćwiczeń w metronome_memory.json?",
        "csv_exported": "Wyeksportowano historię do: data/music/practice_log_export.csv",
        "shortcuts_hint": "Skróty: Spacja = start/stop | T = tap tempo | ↑/↓ = ±1 BPM (Shift ±5) | Esc = zamknij",
        "error_title": "SAKS Beta — Błąd",
        "error_bpm": "Wpisz poprawną wartość tempa z zakresu 30–240 BPM.",
        "error_ramp": "Sprawdź parametry trenera tempa (zakres 30–240 BPM, krok 1–30, takty 1–64).",
        "lang_btn": "EN",
    },
    "en": {
        "window_title": "SAKS Beta (GPLv3) — Studio Metronome & Music Modules",
        "header": "Studio Metronome & Music Modules",
        "subtitle": f"Rhythm generator (BPM), tempo trainer, Delay / LFO calculator, and {SUBDIR_NAME}/music/ modules hub.",
        "tab_metronome": "Metronome & Modules",
        "tab_delay": "Delay / LFO Calculator",
        "tab_stats": "Stats & Memory",
        "beat_hint": "Click a beat pad to cycle: Accent (amber) → Normal (blue) → Mute (dark)",
        "tempo_label": "Tempo (BPM):",
        "meter_label": "Meter:",
        "subdiv_label": "Subdivision:",
        "tap_btn": "Tap Tempo (T)",
        "presets_label": "Presets:",
        "save_preset_btn": "+ Save BPM",
        "ramp_enable": "Tempo Trainer (Auto-Ramp):",
        "ramp_from": "Start:",
        "ramp_to": "Target:",
        "ramp_step": "Step BPM:",
        "ramp_bars": "Every bars:",
        "ramp_idle": "Inactive",
        "ramp_progress": "Bar {cur}/{total} (Target: {target} BPM)",
        "ramp_done": "Target reached: {target} BPM",
        "start_btn": "Start",
        "stop_btn": "Stop",
        "reset_btn": "Reset Defaults",
        "reset_confirm": "Restore default metronome settings (120 BPM, 4/4, 1/4 subdivision, default presets and accents)?\n\nYour practice session history will remain intact.",
        "reset_done": "Default settings restored (120 BPM, 4/4, 1/4 subdivision)",
        "close_btn": "Close",
        "status_stopped": "Stopped | Memory: data/music/metronome_memory.json",
        "status_playing": "Playing: {bpm} BPM | Meter: {meter} | Subdiv: {subdiv}",
        "status_tap": "Tap Tempo: set to {bpm} BPM ({taps} taps)",
        "memory_saved": "Saved {bpm} BPM ({meter}, {subdiv}) to JSON memory",
        "modules_section": f"Detected music modules ({SUBDIR_NAME}/music/*.py)",
        "refresh_btn": "Refresh list",
        "launch_btn": "Launch",
        "no_modules": f"No *.py module files found in {SUBDIR_NAME}/music/ directory.",
        "default_desc": "SAKS Beta music module (GPLv3).",
        "delay_header": "Delay time (ms) and LFO rate (Hz) calculator for current tempo",
        "delay_hint": "Helps set echo/reverb delay times (ms) or LFO modulation rates (Hz) in DAWs. Click any ms or Hz button to copy it to the system clipboard (Ctrl+V).",
        "delay_clip_label": "System clipboard (Ctrl+V):",
        "delay_clip_empty": "Click any ms or Hz value in the table below to copy it...",
        "delay_copied": "{val}   ({note} — {mod})",
        "col_note": "Note value",
        "col_straight": "Straight (1x)",
        "col_dotted": "Dotted (1.5x)",
        "col_triplet": "Triplet (2/3x)",
        "mod_straight": "straight",
        "mod_dotted": "dotted",
        "mod_triplet": "triplet",
        "stats_sessions": "Total sessions",
        "stats_time": "Total practice",
        "stats_fav_bpm": "Top BPM",
        "stats_last_date": "Last session",
        "stats_log_title": "Practice session history (data/music/metronome_memory.json)",
        "stats_empty": "No recorded sessions yet. Run the metronome for at least 1 second to log a session.",
        "export_csv_btn": "Export CSV",
        "clear_history_btn": "Clear history",
        "clear_confirm": "Are you sure you want to clear practice history in metronome_memory.json?",
        "csv_exported": "Exported history to: data/music/practice_log_export.csv",
        "shortcuts_hint": "Shortcuts: Space = Start/Stop | T = Tap Tempo | ↑/↓ = ±1 BPM (Shift ±5) | Esc = Close",
        "error_title": "SAKS Beta — Error",
        "error_bpm": "Enter a valid tempo between 30 and 240 BPM.",
        "error_ramp": "Check Tempo Trainer values (30–240 BPM, step 1–30, bars 1–64).",
        "lang_btn": "PL",
    },
}

METERS = {
    "4/4": 4,
    "3/4": 3,
    "2/4": 2,
    "6/8": 6,
    "5/4": 5,
    "7/8": 7,
}

SUBDIVISIONS = {
    "1/4": 1,
    "1/8": 2,
    "1/8T": 3,
    "1/16": 4,
}

DEFAULT_PRESETS = [60, 80, 90, 100, 120, 140, 160]

NOTE_DIVISIONS = [
    ("1/1", 4.0),
    ("1/2", 2.0),
    ("1/4", 1.0),
    ("1/8", 0.5),
    ("1/16", 0.25),
    ("1/32", 0.125),
]


class MetronomeMemoryManager:
    """Zarządza atomowym zapisem i odczytem pamięci JSON modułu w katalogu data/music/."""

    def __init__(self, memory_path: Path) -> None:
        self.memory_path = memory_path
        self.data = self._load()

    def _default_payload(self) -> dict:
        return {
            "module": "music_metronome",
            "license": "GPLv3",
            "last_bpm": 120,
            "last_meter": "4/4",
            "last_subdivision": "1/4",
            "presets": list(DEFAULT_PRESETS),
            "total_sessions": 0,
            "total_practice_sec": 0.0,
            "practice_log": [],
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def _load(self) -> dict:
        if not self.memory_path.is_file():
            payload = self._default_payload()
            self._save_payload(payload)
            return payload

        try:
            raw = json.loads(self.memory_path.read_text(encoding="utf-8"))
            payload = self._default_payload()
            if isinstance(raw, dict):
                payload["last_bpm"] = max(30, min(240, int(raw.get("last_bpm", 120))))
                meter = str(raw.get("last_meter", "4/4"))
                payload["last_meter"] = meter if meter in METERS else "4/4"
                subdiv = str(raw.get("last_subdivision", "1/4"))
                payload["last_subdivision"] = subdiv if subdiv in SUBDIVISIONS else "1/4"

                saved_presets = raw.get("presets", DEFAULT_PRESETS)
                if isinstance(saved_presets, list):
                    valid_presets = sorted(
                        {int(p) for p in saved_presets if isinstance(p, int) and 30 <= p <= 240}
                    )
                    if valid_presets:
                        payload["presets"] = valid_presets

                payload["total_sessions"] = int(raw.get("total_sessions", 0))
                payload["total_practice_sec"] = float(raw.get("total_practice_sec", 0.0))
                if isinstance(raw.get("practice_log"), list):
                    payload["practice_log"] = raw["practice_log"][-200:]
            return payload
        except Exception:
            return self._default_payload()

    def _save_payload(self, payload: dict) -> None:
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        payload["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tmp_path = self.memory_path.with_suffix(".json.tmp")
        tmp_path.write_text(
            json.dumps(payload, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp_path.replace(self.memory_path)

    def update_settings(
        self,
        bpm: int,
        meter: str,
        subdivision: str,
        add_preset: bool = False,
    ) -> None:
        self.data["last_bpm"] = bpm
        self.data["last_meter"] = meter
        self.data["last_subdivision"] = subdivision
        if add_preset and bpm not in self.data["presets"]:
            self.data["presets"] = sorted(self.data["presets"] + [bpm])
        self._save_payload(self.data)

    def reset_defaults(self) -> None:
        self.data["last_bpm"] = 120
        self.data["last_meter"] = "4/4"
        self.data["last_subdivision"] = "1/4"
        self.data["presets"] = list(DEFAULT_PRESETS)
        self._save_payload(self.data)

    def record_practice_session(
        self,
        bpm: int,
        meter: str,
        subdivision: str,
        duration_sec: float,
    ) -> None:
        if duration_sec < 1.0:
            return
        now = datetime.now()
        rounded_dur = round(duration_sec, 1)
        entry = {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "bpm": bpm,
            "meter": meter,
            "subdivision": subdivision,
            "duration_sec": rounded_dur,
        }
        self.data["last_bpm"] = bpm
        self.data["last_meter"] = meter
        self.data["last_subdivision"] = subdivision
        self.data["total_sessions"] = int(self.data.get("total_sessions", 0)) + 1
        self.data["total_practice_sec"] = round(
            float(self.data.get("total_practice_sec", 0.0)) + rounded_dur, 1
        )
        log_list = self.data.setdefault("practice_log", [])
        log_list.append(entry)
        self.data["practice_log"] = log_list[-200:]
        self._save_payload(self.data)

    def clear_history(self) -> None:
        self.data["total_sessions"] = 0
        self.data["total_practice_sec"] = 0.0
        self.data["practice_log"] = []
        self._save_payload(self.data)

    def export_csv(self, target_path: Path) -> None:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with target_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["date", "time", "bpm", "meter", "subdivision", "duration_sec"])
            for item in self.data.get("practice_log", []):
                writer.writerow(
                    [
                        item.get("date", ""),
                        item.get("time", ""),
                        item.get("bpm", ""),
                        item.get("meter", ""),
                        item.get("subdivision", "1/4"),
                        item.get("duration_sec", 0),
                    ]
                )


def synthesize_click_wav(
    freq: float,
    duration_ms: int = 35,
    volume: float = 0.75,
    sample_rate: int = 44100,
) -> bytes:
    """Generuje krótki impuls dźwiękowy WAV w pamięci RAM bez zewnętrznych zależności."""
    total_samples = int(sample_rate * (duration_ms / 1000.0))
    attack_samples = max(1, int(sample_rate * 0.002))
    frames = bytearray()

    for i in range(total_samples):
        t = i / sample_rate
        envelope = math.exp(-t * 85.0)
        if i < attack_samples:
            envelope *= i / attack_samples
        sample = math.sin(2.0 * math.pi * freq * t) * volume * envelope
        pcm_val = max(-32767, min(32767, int(sample * 32767)))
        frames.extend(struct.pack("<h", pcm_val))

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(bytes(frames))

    return buffer.getvalue()


class ClickAudioEngine:
    """Wieloplatformowy silnik odtwarzania akcentów, uderzeń głównych i podziałów."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.sounds_wav = {
            "accent": synthesize_click_wav(freq=1050.0, duration_ms=42, volume=0.88),
            "regular": synthesize_click_wav(freq=780.0, duration_ms=34, volume=0.68),
            "subdiv": synthesize_click_wav(freq=560.0, duration_ms=22, volume=0.42),
        }
        self.unix_player = None
        self.unix_paths = {}

        if sys.platform != "win32":
            for candidate in ("afplay", "pw-play", "paplay", "aplay"):
                found = shutil.which(candidate)
                if found:
                    self.unix_player = found
                    break

            if self.unix_player:
                tmp_dir = Path(tempfile.gettempdir())
                for kind, wav_bytes in self.sounds_wav.items():
                    file_path = tmp_dir / f"saks_metronome_{kind}.wav"
                    file_path.write_bytes(wav_bytes)
                    self.unix_paths[kind] = file_path

    def play(self, kind: str = "regular") -> None:
        wav_data = self.sounds_wav.get(kind, self.sounds_wav["regular"])

        if sys.platform == "win32":
            winsound.PlaySound(wav_data, winsound.SND_MEMORY)
            return

        if self.unix_player and kind in self.unix_paths:
            subprocess.Popen(
                [self.unix_player, str(self.unix_paths[kind])],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ) # nosec B603
            return

        if kind != "subdiv":
            self.root.after(0, self.root.bell)


def parse_module_docstring(script_path: Path) -> dict:
    """Statycznie odczytuje opis PL/EN z docstringa pliku Python bez uruchamiania kodu."""
    try:
        source = script_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(script_path))
        doc = ast.get_docstring(tree) or ""
    except Exception:
        doc = ""

    pl_desc = ""
    en_desc = ""
    fallback_lines = []

    for raw_line in doc.splitlines():
        line = raw_line.strip()
        if not line or line.lower().startswith(("license:", "copyright")):
            continue
        if line.startswith("PL:"):
            pl_desc = line[3:].strip()
        elif line.startswith("EN:"):
            en_desc = line[3:].strip()
        else:
            fallback_lines.append(line)

    fallback = fallback_lines[0] if fallback_lines else ""
    return {
        "pl": pl_desc or fallback,
        "en": en_desc or fallback,
    }


def discover_music_modules(current_file: Path, lang: str = "pl") -> list:
    """Wykrywa wszystkie moduły *.py w podkatalogu music/ (<główny_katalog>/<podkatalog>/music/)."""
    if not MUSIC_DIR.is_dir():
        return []

    current_resolved = current_file.resolve()
    modules = []

    for script_path in sorted(MUSIC_DIR.glob("*.py")):
        if script_path.name.startswith("_"):
            continue
        if script_path.resolve() == current_resolved:
            continue

        clean_stem = script_path.stem.removeprefix("music_")
        raw_name = clean_stem.replace("_", " ").strip() or script_path.stem
        title = raw_name.title() if lang == "en" else raw_name.capitalize()
        descriptions = parse_module_docstring(script_path)
        modules.append(
            {
                "path": script_path,
                "filename": f"music/{script_path.name}",
                "title": title,
                "descriptions": descriptions,
            }
        )

    return modules


class MusicMetronomeApp:
    def __init__(self, root: tk.Tk, initial_lang: str = "pl") -> None:
        self.root = root
        self.lang = initial_lang if initial_lang in TRANSLATIONS else "pl"
        self.memory = MetronomeMemoryManager(MEMORY_FILE)
        self.audio = ClickAudioEngine(root)

        self.active_tab = "metronome"
        self.is_playing = False
        self.session_started_at = None
        self.stop_event = threading.Event()
        self.worker_thread = None
        self.tap_timestamps = []

        saved_bpm = self.memory.data["last_bpm"]
        saved_meter = self.memory.data["last_meter"]
        saved_subdiv = self.memory.data["last_subdivision"]

        self.bpm_var = tk.IntVar(value=saved_bpm)
        self.bpm_entry_var = tk.StringVar(value=str(saved_bpm))
        self.meter_var = tk.StringVar(value=saved_meter)
        self.subdiv_var = tk.StringVar(value=saved_subdiv)

        # Zmienne trenera tempa (auto-ramp)
        self.ramp_enabled_var = tk.BooleanVar(value=False)
        self.ramp_start_var = tk.StringVar(value=str(max(30, saved_bpm - 20)))
        self.ramp_target_var = tk.StringVar(value=str(min(240, saved_bpm + 20)))
        self.ramp_step_var = tk.StringVar(value="5")
        self.ramp_bars_var = tk.StringVar(value="4")

        # Zmienna widocznego schowka w kalkulatorze delay / LFO
        self.clipboard_preview_var = tk.StringVar(value="")
        self.has_copied_delay = False

        # Stany miar taktu: 2 = akcent, 1 = zwykły, 0 = cisza
        self.beat_states = []
        self.beat_indicators = []
        self._init_beat_states()

        self._setup_window()
        self._build_ui()
        self._bind_shortcuts()
        self._refresh_modules_list()
        self._refresh_delay_table()
        self._refresh_stats_view()
        self._switch_tab("metronome")
        self._apply_language()

    def _init_beat_states(self) -> None:
        beats = METERS.get(self.meter_var.get(), 4)
        self.beat_states = [2 if i == 0 else 1 for i in range(beats)]

    def _setup_window(self) -> None:
        self.root.geometry("860x700")
        self.root.resizable(False, False)
        self.root.configure(bg="#0f172a")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        # 1. Górny pasek tytułu i przełącznika języka
        top_bar = tk.Frame(self.root, bg="#0f172a")
        top_bar.pack(side="top", fill="x", padx=20, pady=(12, 4))

        title_box = tk.Frame(top_bar, bg="#0f172a")
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_header = tk.Label(
            title_box,
            font=(UI_FONT, 15, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
            anchor="w",
        )
        self.lbl_header.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box,
            font=(UI_FONT, 9),
            fg="#94a3b8",
            bg="#0f172a",
            anchor="w",
        )
        self.lbl_subtitle.pack(fill="x", pady=(1, 0))

        self.btn_lang = tk.Button(
            top_bar,
            command=self._toggle_language,
            font=(UI_FONT, 9, "bold"),
            fg="#0f172a",
            bg="#38bdf8",
            activebackground="#7dd3fc",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
        )
        self.btn_lang.pack(side="right", anchor="n")

        # 2. Pasek zakładek
        tabs_bar = tk.Frame(self.root, bg="#0f172a")
        tabs_bar.pack(side="top", fill="x", padx=20, pady=(2, 6))

        self.tab_buttons = {}
        for tab_key in ("metronome", "delay", "stats"):
            btn = tk.Button(
                tabs_bar,
                command=lambda k=tab_key: self._switch_tab(k),
                font=(UI_FONT, 9, "bold"),
                relief="flat",
                padx=14,
                pady=5,
                cursor="hand2",
            )
            btn.pack(side="left", padx=(0, 6))
            self.tab_buttons[tab_key] = btn

        # 3. Dolny pasek przypięty na dole okna (zawsze widoczny, nigdy nie ucinany)
        bottom_bar = tk.Frame(self.root, bg="#0f172a")
        bottom_bar.pack(side="bottom", fill="x", padx=20, pady=(6, 12))

        self.btn_reset = tk.Button(
            bottom_bar,
            command=self._on_reset_defaults,
            font=(UI_FONT, 9, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.btn_reset.pack(side="left")

        self.lbl_shortcuts = tk.Label(
            bottom_bar,
            font=(UI_FONT, 8),
            fg="#64748b",
            bg="#0f172a",
            anchor="center",
        )
        self.lbl_shortcuts.pack(side="left", fill="x", expand=True, padx=8)

        self.btn_close = tk.Button(
            bottom_bar,
            command=self._on_close,
            font=(UI_FONT, 9, "bold"),
            fg="#f8fafc",
            bg="#334155",
            activebackground="#ef4444",
            activeforeground="#ffffff",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
        )
        self.btn_close.pack(side="right")

        # 4. Kontener centralny na zakładki
        self.content_area = tk.Frame(self.root, bg="#0f172a")
        self.content_area.pack(side="top", fill="both", expand=True, padx=20, pady=2)

        self.tab_frames = {
            "metronome": tk.Frame(self.content_area, bg="#0f172a"),
            "delay": tk.Frame(self.content_area, bg="#0f172a"),
            "stats": tk.Frame(self.content_area, bg="#0f172a"),
        }

        self._build_metronome_tab(self.tab_frames["metronome"])
        self._build_delay_tab(self.tab_frames["delay"])
        self._build_stats_tab(self.tab_frames["stats"])

    def _build_metronome_tab(self, parent: tk.Frame) -> None:
        metro_card = tk.Frame(
            parent,
            bg="#1e293b",
            highlightbackground="#334155",
            highlightthickness=1,
        )
        metro_card.pack(fill="x", pady=(0, 6))

        # Klikalne diody LED miar taktu
        self.beats_frame = tk.Frame(metro_card, bg="#1e293b")
        self.beats_frame.pack(pady=(10, 3))
        self._rebuild_beat_leds()

        self.lbl_beat_hint = tk.Label(
            metro_card,
            font=(UI_FONT, 8),
            fg="#94a3b8",
            bg="#1e293b",
        )
        self.lbl_beat_hint.pack(pady=(0, 6))

        # Wiersz główny: BPM, suwak, Tap tempo, Metrum, Podział
        controls_row = tk.Frame(metro_card, bg="#1e293b")
        controls_row.pack(fill="x", padx=16, pady=3)

        self.lbl_tempo = tk.Label(
            controls_row,
            font=(UI_FONT, 10, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
        )
        self.lbl_tempo.pack(side="left")

        self.entry_bpm = tk.Entry(
            controls_row,
            textvariable=self.bpm_entry_var,
            width=4,
            font=(UI_FONT, 11, "bold"),
            justify="center",
            fg="#f8fafc",
            bg="#0f172a",
            insertbackground="#f8fafc",
            relief="flat",
        )
        self.entry_bpm.pack(side="left", padx=(6, 8), ipady=2)
        self.entry_bpm.bind("<Return>", self._on_bpm_entry_commit)
        self.entry_bpm.bind("<FocusOut>", self._on_bpm_entry_commit)

        self.scale_bpm = tk.Scale(
            controls_row,
            from_=30,
            to=240,
            orient="horizontal",
            variable=self.bpm_var,
            command=self._on_slider_change,
            showvalue=False,
            bg="#1e293b",
            fg="#38bdf8",
            troughcolor="#0f172a",
            highlightthickness=0,
            activebackground="#38bdf8",
        )
        self.scale_bpm.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_tap = tk.Button(
            controls_row,
            command=self._on_tap_tempo,
            font=(UI_FONT, 9, "bold"),
            fg="#0f172a",
            bg="#38bdf8",
            activebackground="#7dd3fc",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.btn_tap.pack(side="left", padx=(0, 12))

        self.lbl_meter = tk.Label(
            controls_row,
            font=(UI_FONT, 9, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
        )
        self.lbl_meter.pack(side="left", padx=(0, 4))

        self.meter_menu = tk.OptionMenu(
            controls_row,
            self.meter_var,
            *METERS.keys(),
            command=lambda _: self._on_meter_change(),
        )
        self._style_option_menu(self.meter_menu)
        self.meter_menu.pack(side="left", padx=(0, 10))

        self.lbl_subdiv = tk.Label(
            controls_row,
            font=(UI_FONT, 9, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
        )
        self.lbl_subdiv.pack(side="left", padx=(0, 4))

        self.subdiv_menu = tk.OptionMenu(
            controls_row,
            self.subdiv_var,
            *SUBDIVISIONS.keys(),
            command=lambda _: self._on_subdiv_change(),
        )
        self._style_option_menu(self.subdiv_menu)
        self.subdiv_menu.pack(side="left")

        # Wiersz presetów
        presets_row = tk.Frame(metro_card, bg="#1e293b")
        presets_row.pack(fill="x", padx=16, pady=(5, 5))

        self.lbl_presets = tk.Label(
            presets_row,
            font=(UI_FONT, 9),
            fg="#94a3b8",
            bg="#1e293b",
        )
        self.lbl_presets.pack(side="left", padx=(0, 8))

        self.presets_buttons_frame = tk.Frame(presets_row, bg="#1e293b")
        self.presets_buttons_frame.pack(side="left", fill="x", expand=True)
        self._rebuild_preset_buttons()

        self.btn_save_preset = tk.Button(
            presets_row,
            command=self._save_current_to_memory,
            font=(UI_FONT, 9, "bold"),
            fg="#0f172a",
            bg="#f59e0b",
            activebackground="#fbbf24",
            relief="flat",
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self.btn_save_preset.pack(side="right")

        # Pasek trenera tempa (auto-ramp)
        ramp_row = tk.Frame(metro_card, bg="#162032")
        ramp_row.pack(fill="x", padx=16, pady=(2, 6))

        self.chk_ramp = tk.Checkbutton(
            ramp_row,
            variable=self.ramp_enabled_var,
            command=self._on_ramp_toggle,
            font=(UI_FONT, 9, "bold"),
            fg="#38bdf8",
            bg="#162032",
            selectcolor="#0f172a",
            activebackground="#162032",
            activeforeground="#7dd3fc",
            cursor="hand2",
        )
        self.chk_ramp.pack(side="left", padx=(6, 8), pady=3)

        self.lbl_ramp_from = tk.Label(ramp_row, font=(UI_FONT, 8), fg="#cbd5e1", bg="#162032")
        self.lbl_ramp_from.pack(side="left")
        self.entry_ramp_from = self._make_small_entry(ramp_row, self.ramp_start_var)
        self.entry_ramp_from.pack(side="left", padx=(3, 8), pady=3)

        self.lbl_ramp_to = tk.Label(ramp_row, font=(UI_FONT, 8), fg="#cbd5e1", bg="#162032")
        self.lbl_ramp_to.pack(side="left")
        self.entry_ramp_to = self._make_small_entry(ramp_row, self.ramp_target_var)
        self.entry_ramp_to.pack(side="left", padx=(3, 8), pady=3)

        self.lbl_ramp_step = tk.Label(ramp_row, font=(UI_FONT, 8), fg="#cbd5e1", bg="#162032")
        self.lbl_ramp_step.pack(side="left")
        self.entry_ramp_step = self._make_small_entry(ramp_row, self.ramp_step_var, width=3)
        self.entry_ramp_step.pack(side="left", padx=(3, 8), pady=3)

        self.lbl_ramp_bars = tk.Label(ramp_row, font=(UI_FONT, 8), fg="#cbd5e1", bg="#162032")
        self.lbl_ramp_bars.pack(side="left")
        self.entry_ramp_bars = self._make_small_entry(ramp_row, self.ramp_bars_var, width=3)
        self.entry_ramp_bars.pack(side="left", padx=(3, 10), pady=3)

        self.lbl_ramp_status = tk.Label(
            ramp_row,
            font=(UI_FONT, 8, "bold"),
            fg="#94a3b8",
            bg="#162032",
        )
        self.lbl_ramp_status.pack(side="right", padx=8)

        # Przycisk Start / Stop i status
        action_row = tk.Frame(metro_card, bg="#1e293b")
        action_row.pack(fill="x", padx=16, pady=(2, 10))

        self.btn_toggle = tk.Button(
            action_row,
            command=self._toggle_playback,
            font=(UI_FONT, 10, "bold"),
            fg="#0f172a",
            bg="#22c55e",
            activebackground="#4ade80",
            relief="flat",
            width=14,
            pady=5,
            cursor="hand2",
        )
        self.btn_toggle.pack(side="left")

        self.lbl_status = tk.Label(
            action_row,
            font=(UI_FONT, 9, "bold"),
            fg="#94a3b8",
            bg="#1e293b",
        )
        self.lbl_status.pack(side="left", padx=14)

        # Sekcja wykrytych modułów muzycznych (<podkatalog>/music/*.py)
        modules_header = tk.Frame(parent, bg="#0f172a")
        modules_header.pack(fill="x", pady=(2, 4))

        self.lbl_modules_section = tk.Label(
            modules_header,
            font=(UI_FONT, 10, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        )
        self.lbl_modules_section.pack(side="left")

        self.btn_refresh = tk.Button(
            modules_header,
            command=self._refresh_modules_list,
            font=(UI_FONT, 8, "bold"),
            fg="#e2e8f0",
            bg="#1e293b",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_refresh.pack(side="right")

        list_wrapper = tk.Frame(parent, bg="#0f172a")
        list_wrapper.pack(fill="both", expand=True)

        self.modules_canvas = tk.Canvas(list_wrapper, bg="#0f172a", highlightthickness=0)
        scrollbar = tk.Scrollbar(list_wrapper, orient="vertical", command=self.modules_canvas.yview)
        self.modules_container = tk.Frame(self.modules_canvas, bg="#0f172a")

        self.modules_container.bind(
            "<Configure>",
            lambda e: self.modules_canvas.configure(scrollregion=self.modules_canvas.bbox("all")),
        )
        self.modules_window = self.modules_canvas.create_window(
            (0, 0), window=self.modules_container, anchor="nw"
        )
        self.modules_canvas.bind(
            "<Configure>",
            lambda e: self.modules_canvas.itemconfig(self.modules_window, width=e.width),
        )
        self.modules_canvas.configure(yscrollcommand=scrollbar.set)
        self._bind_mousewheel(self.modules_canvas)

        self.modules_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_delay_tab(self, parent: tk.Frame) -> None:
        card = tk.Frame(
            parent,
            bg="#1e293b",
            highlightbackground="#334155",
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True, pady=2)

        top = tk.Frame(card, bg="#1e293b")
        top.pack(fill="x", padx=18, pady=(12, 4))

        self.lbl_delay_header = tk.Label(
            top,
            font=(UI_FONT, 11, "bold"),
            fg="#f8fafc",
            bg="#1e293b",
            anchor="w",
        )
        self.lbl_delay_header.pack(side="left")

        self.lbl_delay_bpm_badge = tk.Label(
            top,
            font=(UI_FONT, 10, "bold"),
            fg="#0f172a",
            bg="#38bdf8",
            padx=10,
            pady=2,
        )
        self.lbl_delay_bpm_badge.pack(side="right")

        self.lbl_delay_hint = tk.Label(
            card,
            font=(UI_FONT, 8),
            fg="#94a3b8",
            bg="#1e293b",
            anchor="w",
            wraplength=780,
            justify="left",
        )
        self.lbl_delay_hint.pack(fill="x", padx=18, pady=(0, 8))

        # Widoczny podgląd schowka systemowego
        clip_bar = tk.Frame(
            card,
            bg="#0f172a",
            highlightbackground="#38bdf8",
            highlightthickness=1,
        )
        clip_bar.pack(fill="x", padx=18, pady=(0, 8))

        self.lbl_delay_clip_title = tk.Label(
            clip_bar,
            font=(UI_FONT, 9, "bold"),
            fg="#38bdf8",
            bg="#0f172a",
            padx=10,
            pady=6,
        )
        self.lbl_delay_clip_title.pack(side="left")

        self.entry_clip_preview = tk.Entry(
            clip_bar,
            textvariable=self.clipboard_preview_var,
            font=(UI_FONT, 9, "bold"),
            fg="#4ade80",
            bg="#0f172a",
            readonlybackground="#0f172a",
            relief="flat",
            state="readonly",
        )
        self.entry_clip_preview.pack(side="left", fill="x", expand=True, padx=(0, 10), pady=6)

        self.delay_table_frame = tk.Frame(card, bg="#1e293b")
        self.delay_table_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))

    def _build_stats_tab(self, parent: tk.Frame) -> None:
        cards_row = tk.Frame(parent, bg="#0f172a")
        cards_row.pack(fill="x", pady=(2, 8))

        self.stat_labels = {}
        self.stat_title_labels = {}
        for key in ("sessions", "time", "fav_bpm", "last_date"):
            box = tk.Frame(
                cards_row,
                bg="#1e293b",
                highlightbackground="#334155",
                highlightthickness=1,
            )
            box.pack(side="left", fill="x", expand=True, padx=4)

            t_lbl = tk.Label(
                box,
                font=(UI_FONT, 8, "bold"),
                fg="#94a3b8",
                bg="#1e293b",
            )
            t_lbl.pack(pady=(8, 2))
            self.stat_title_labels[key] = t_lbl

            v_lbl = tk.Label(
                box,
                text="—",
                font=(UI_FONT, 13, "bold"),
                fg="#38bdf8",
                bg="#1e293b",
            )
            v_lbl.pack(pady=(0, 8))
            self.stat_labels[key] = v_lbl

        header_row = tk.Frame(parent, bg="#0f172a")
        header_row.pack(fill="x", pady=(2, 6))

        self.lbl_stats_log_title = tk.Label(
            header_row,
            font=(UI_FONT, 10, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        )
        self.lbl_stats_log_title.pack(side="left")

        self.btn_clear_history = tk.Button(
            header_row,
            command=self._clear_history,
            font=(UI_FONT, 8, "bold"),
            fg="#f8fafc",
            bg="#7f1d1d",
            activebackground="#991b1b",
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_clear_history.pack(side="right", padx=(6, 0))

        self.btn_export_csv = tk.Button(
            header_row,
            command=self._export_csv,
            font=(UI_FONT, 8, "bold"),
            fg="#0f172a",
            bg="#22c55e",
            activebackground="#4ade80",
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_export_csv.pack(side="right")

        log_wrapper = tk.Frame(
            parent,
            bg="#1e293b",
            highlightbackground="#334155",
            highlightthickness=1,
        )
        log_wrapper.pack(fill="both", expand=True)

        self.stats_canvas = tk.Canvas(log_wrapper, bg="#1e293b", highlightthickness=0)
        scrollbar = tk.Scrollbar(log_wrapper, orient="vertical", command=self.stats_canvas.yview)
        self.stats_log_container = tk.Frame(self.stats_canvas, bg="#1e293b")

        self.stats_log_container.bind(
            "<Configure>",
            lambda e: self.stats_canvas.configure(scrollregion=self.stats_canvas.bbox("all")),
        )
        self.stats_window = self.stats_canvas.create_window(
            (0, 0), window=self.stats_log_container, anchor="nw"
        )
        self.stats_canvas.bind(
            "<Configure>",
            lambda e: self.stats_canvas.itemconfig(self.stats_window, width=e.width),
        )
        self.stats_canvas.configure(yscrollcommand=scrollbar.set)
        self._bind_mousewheel(self.stats_canvas)

        self.stats_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _style_option_menu(self, menu_widget: tk.OptionMenu) -> None:
        menu_widget.config(
            font=(UI_FONT, 9, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
            activebackground="#334155",
            activeforeground="#f8fafc",
            relief="flat",
            highlightthickness=0,
        )
        menu_widget["menu"].config(bg="#0f172a", fg="#f8fafc")

    def _make_small_entry(self, parent: tk.Frame, var: tk.StringVar, width: int = 4) -> tk.Entry:
        return tk.Entry(
            parent,
            textvariable=var,
            width=width,
            font=(UI_FONT, 9, "bold"),
            justify="center",
            fg="#f8fafc",
            bg="#0f172a",
            insertbackground="#f8fafc",
            relief="flat",
        )

    def _bind_mousewheel(self, canvas: tk.Canvas) -> None:
        def _on_wheel(event) -> None:
            if sys.platform == "darwin":
                canvas.yview_scroll(int(-1 * event.delta), "units")
            else:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<Enter>", lambda _: canvas.bind_all("<MouseWheel>", _on_wheel))
        canvas.bind("<Leave>", lambda _: canvas.unbind_all("<MouseWheel>"))
        canvas.bind("<Button-4>", lambda _: canvas.yview_scroll(-1, "units"))
        canvas.bind("<Button-5>", lambda _: canvas.yview_scroll(1, "units"))

    def _bind_shortcuts(self) -> None:
        self.root.bind("<space>", self._handle_space_key)
        self.root.bind("<t>", self._handle_tap_key)
        self.root.bind("<T>", self._handle_tap_key)
        self.root.bind("<Up>", lambda e: self._nudge_bpm(1, e))
        self.root.bind("<Down>", lambda e: self._nudge_bpm(-1, e))
        self.root.bind("<Shift-Up>", lambda e: self._nudge_bpm(5, e))
        self.root.bind("<Shift-Down>", lambda e: self._nudge_bpm(-5, e))
        self.root.bind("<Escape>", lambda _: self._on_close())

    def _handle_space_key(self, event) -> None:
        if isinstance(event.widget, tk.Entry):
            return
        self._toggle_playback()

    def _handle_tap_key(self, event) -> None:
        if isinstance(event.widget, tk.Entry):
            return
        self._on_tap_tempo()

    def _nudge_bpm(self, delta: int, event) -> None:
        if isinstance(event.widget, tk.Entry):
            return
        new_bpm = max(30, min(240, self.bpm_var.get() + delta))
        self._set_bpm(new_bpm, persist=True)

    def _switch_tab(self, tab_key: str) -> None:
        self.active_tab = tab_key
        for key, frame in self.tab_frames.items():
            if key == tab_key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()

        for key, btn in self.tab_buttons.items():
            if key == tab_key:
                btn.config(bg="#38bdf8", fg="#0f172a")
            else:
                btn.config(bg="#1e293b", fg="#cbd5e1")

        if tab_key == "delay":
            self._refresh_delay_table()
        elif tab_key == "stats":
            self._refresh_stats_view()

    def _rebuild_preset_buttons(self) -> None:
        for widget in self.presets_buttons_frame.winfo_children():
            widget.destroy()

        for preset in self.memory.data.get("presets", DEFAULT_PRESETS):
            btn = tk.Button(
                self.presets_buttons_frame,
                text=str(preset),
                command=lambda val=preset: self._set_bpm(val, persist=True),
                font=(UI_FONT, 8, "bold"),
                fg="#e2e8f0",
                bg="#334155",
                activebackground="#475569",
                activeforeground="#ffffff",
                relief="flat",
                padx=7,
                pady=2,
                cursor="hand2",
            )
            btn.pack(side="left", padx=2)

    def _rebuild_beat_leds(self) -> None:
        for widget in self.beats_frame.winfo_children():
            widget.destroy()
        self.beat_indicators.clear()

        beats = METERS.get(self.meter_var.get(), 4)
        if len(self.beat_states) != beats:
            self._init_beat_states()

        for idx in range(beats):
            led = tk.Label(
                self.beats_frame,
                text=str(idx + 1),
                width=4,
                height=2,
                font=(UI_FONT, 11, "bold"),
                relief="flat",
                cursor="hand2",
            )
            led.pack(side="left", padx=5)
            led.bind("<Button-1>", lambda _e, i=idx: self._cycle_beat_state(i))
            self.beat_indicators.append(led)

        self._render_idle_leds()

    def _cycle_beat_state(self, idx: int) -> None:
        if 0 <= idx < len(self.beat_states):
            current = self.beat_states[idx]
            self.beat_states[idx] = 1 if current == 2 else (0 if current == 1 else 2)
            if not self.is_playing:
                self._render_idle_leds()

    def _idle_style_for_state(self, state: int) -> tuple:
        if state == 2:
            return ("#451a03", "#fbbf24")
        if state == 1:
            return ("#0f172a", "#94a3b8")
        return ("#0b1120", "#334155")

    def _active_style_for_state(self, state: int) -> tuple:
        if state == 2:
            return ("#f59e0b", "#0f172a")
        if state == 1:
            return ("#38bdf8", "#0f172a")
        return ("#1e293b", "#64748b")

    def _render_idle_leds(self) -> None:
        for idx, led in enumerate(self.beat_indicators):
            state = self.beat_states[idx] if idx < len(self.beat_states) else 1
            bg_c, fg_c = self._idle_style_for_state(state)
            led.config(bg=bg_c, fg=fg_c)

    def _highlight_beat(self, active_idx: int) -> None:
        if not self.is_playing:
            return
        for idx, led in enumerate(self.beat_indicators):
            state = self.beat_states[idx] if idx < len(self.beat_states) else 1
            if idx == active_idx:
                bg_c, fg_c = self._active_style_for_state(state)
            else:
                bg_c, fg_c = self._idle_style_for_state(state)
            led.config(bg=bg_c, fg=fg_c)

    def _on_slider_change(self, val: str) -> None:
        bpm = int(float(val))
        self.bpm_entry_var.set(str(bpm))
        self._update_status_text()
        if self.active_tab == "delay":
            self._refresh_delay_table()

    def _on_bpm_entry_commit(self, _event=None) -> None:
        tr = TRANSLATIONS[self.lang]
        try:
            bpm = int(self.bpm_entry_var.get().strip())
            if not (30 <= bpm <= 240):
                raise ValueError
            self._set_bpm(bpm, persist=True)
        except ValueError:
            self.bpm_entry_var.set(str(self.bpm_var.get()))
            messagebox.showwarning(tr["error_title"], tr["error_bpm"])

    def _set_bpm(self, bpm: int, persist: bool = False) -> None:
        clamped = max(30, min(240, int(bpm)))
        self.bpm_var.set(clamped)
        self.bpm_entry_var.set(str(clamped))
        if persist:
            self.memory.update_settings(
                clamped, self.meter_var.get(), self.subdiv_var.get(), add_preset=False
            )
        self._update_status_text()
        if self.active_tab == "delay":
            self._refresh_delay_table()

    def _on_tap_tempo(self) -> None:
        now = time.perf_counter()
        if self.tap_timestamps and (now - self.tap_timestamps[-1]) > 2.5:
            self.tap_timestamps.clear()

        self.tap_timestamps.append(now)
        if len(self.tap_timestamps) > 8:
            self.tap_timestamps = self.tap_timestamps[-8:]

        if len(self.tap_timestamps) >= 2:
            intervals = [
                self.tap_timestamps[i] - self.tap_timestamps[i - 1]
                for i in range(1, len(self.tap_timestamps))
            ]
            avg_interval = sum(intervals) / len(intervals)
            if avg_interval > 0:
                tapped_bpm = round(60.0 / avg_interval)
                self._set_bpm(tapped_bpm, persist=True)
                tr = TRANSLATIONS[self.lang]
                self.lbl_status.config(
                    text=tr["status_tap"].format(
                        bpm=self.bpm_var.get(), taps=len(self.tap_timestamps)
                    ),
                    fg="#38bdf8",
                )

    def _save_current_to_memory(self) -> None:
        self._on_bpm_entry_commit()
        bpm = self.bpm_var.get()
        meter = self.meter_var.get()
        subdiv = self.subdiv_var.get()
        self.memory.update_settings(bpm, meter, subdiv, add_preset=True)
        self._rebuild_preset_buttons()
        tr = TRANSLATIONS[self.lang]
        self.lbl_status.config(
            text=tr["memory_saved"].format(bpm=bpm, meter=meter, subdiv=subdiv),
            fg="#fbbf24",
        )

    def _on_meter_change(self) -> None:
        self._init_beat_states()
        self._rebuild_beat_leds()
        self.memory.update_settings(
            self.bpm_var.get(), self.meter_var.get(), self.subdiv_var.get(), add_preset=False
        )
        self._update_status_text()

    def _on_subdiv_change(self) -> None:
        self.memory.update_settings(
            self.bpm_var.get(), self.meter_var.get(), self.subdiv_var.get(), add_preset=False
        )
        self._update_status_text()

    def _on_ramp_toggle(self) -> None:
        self._update_ramp_label()

    def _parse_ramp_params(self) -> tuple:
        start_bpm = int(self.ramp_start_var.get().strip())
        target_bpm = int(self.ramp_target_var.get().strip())
        step_bpm = int(self.ramp_step_var.get().strip())
        every_bars = int(self.ramp_bars_var.get().strip())
        if not (30 <= start_bpm <= 240 and 30 <= target_bpm <= 240):
            raise ValueError
        if not (1 <= step_bpm <= 30 and 1 <= every_bars <= 64):
            raise ValueError
        return start_bpm, target_bpm, step_bpm, every_bars

    def _update_ramp_label(self, custom_text: str = "") -> None:
        tr = TRANSLATIONS[self.lang]
        if custom_text:
            self.lbl_ramp_status.config(text=custom_text, fg="#fbbf24")
        elif self.ramp_enabled_var.get():
            self.lbl_ramp_status.config(
                text=tr["ramp_progress"].format(
                    cur=1,
                    total=self.ramp_bars_var.get(),
                    target=self.ramp_target_var.get(),
                ),
                fg="#38bdf8",
            )
        else:
            self.lbl_ramp_status.config(text=tr["ramp_idle"], fg="#94a3b8")

    def _toggle_playback(self) -> None:
        if self.is_playing:
            self._stop_metronome()
        else:
            self._start_metronome()

    def _start_metronome(self) -> None:
        self._on_bpm_entry_commit()
        tr = TRANSLATIONS[self.lang]

        if self.ramp_enabled_var.get():
            try:
                start_bpm, target_bpm, _step, every_bars = self._parse_ramp_params()
                self._set_bpm(start_bpm, persist=False)
                self._update_ramp_label(
                    tr["ramp_progress"].format(cur=1, total=every_bars, target=target_bpm)
                )
            except ValueError:
                messagebox.showwarning(tr["error_title"], tr["error_ramp"])
                return

        self.is_playing = True
        self.session_started_at = time.perf_counter()
        self.stop_event.clear()
        self._apply_language()

        self.worker_thread = threading.Thread(target=self._metronome_loop, daemon=True)
        self.worker_thread.start()

    def _stop_metronome(self) -> None:
        if self.is_playing and self.session_started_at is not None:
            elapsed = time.perf_counter() - self.session_started_at
            self.memory.record_practice_session(
                self.bpm_var.get(),
                self.meter_var.get(),
                self.subdiv_var.get(),
                elapsed,
            )
            self._refresh_stats_view()
        self.is_playing = False
        self.session_started_at = None
        self.stop_event.set()
        self._render_idle_leds()
        self._update_ramp_label()
        self._apply_language()

    def _metronome_loop(self) -> None:
        tick_in_bar = 0
        bars_elapsed_in_step = 0
        next_tick = time.perf_counter()

        while not self.stop_event.is_set():
            bpm = max(30, min(240, self.bpm_var.get()))
            beats_per_bar = METERS.get(self.meter_var.get(), 4)
            subdiv_factor = SUBDIVISIONS.get(self.subdiv_var.get(), 1)
            ticks_per_bar = beats_per_bar * subdiv_factor

            if tick_in_bar >= ticks_per_bar:
                tick_in_bar = 0

            is_main_beat = (tick_in_bar % subdiv_factor) == 0
            beat_idx = tick_in_bar // subdiv_factor
            beat_state = self.beat_states[beat_idx] if beat_idx < len(self.beat_states) else 1

            if is_main_beat:
                self.root.after(0, self._highlight_beat, beat_idx)
                if beat_state == 2:
                    self.audio.play("accent")
                elif beat_state == 1:
                    self.audio.play("regular")
            else:
                if beat_state != 0:
                    self.audio.play("subdiv")

            tick_in_bar += 1

            if tick_in_bar >= ticks_per_bar:
                tick_in_bar = 0
                if self.ramp_enabled_var.get():
                    try:
                        _start, target_bpm, step_bpm, every_bars = self._parse_ramp_params()
                        bars_elapsed_in_step += 1
                        if bars_elapsed_in_step >= every_bars:
                            bars_elapsed_in_step = 0
                            if bpm < target_bpm:
                                next_bpm = min(target_bpm, bpm + step_bpm)
                                self.root.after(0, self._set_bpm, next_bpm, False)
                            elif bpm > target_bpm:
                                next_bpm = max(target_bpm, bpm - step_bpm)
                                self.root.after(0, self._set_bpm, next_bpm, False)

                        tr = TRANSLATIONS[self.lang]
                        current_after = self.bpm_var.get()
                        if current_after == target_bpm:
                            msg = tr["ramp_done"].format(target=target_bpm)
                        else:
                            msg = tr["ramp_progress"].format(
                                cur=bars_elapsed_in_step + 1,
                                total=every_bars,
                                target=target_bpm,
                            )
                        self.root.after(0, self._update_ramp_label, msg)
                    except ValueError:
                        pass

            tick_interval = (60.0 / bpm) / subdiv_factor
            next_tick += tick_interval

            now = time.perf_counter()
            if next_tick < now - 0.25:
                next_tick = now

            sleep_for = next_tick - now
            if sleep_for > 0:
                self.stop_event.wait(sleep_for)

    def _on_reset_defaults(self) -> None:
        tr = TRANSLATIONS[self.lang]
        if not messagebox.askyesno(tr["window_title"], tr["reset_confirm"]):
            return

        if self.is_playing:
            self._stop_metronome()

        self.memory.reset_defaults()
        self.tap_timestamps.clear()

        self.bpm_var.set(120)
        self.bpm_entry_var.set("120")
        self.meter_var.set("4/4")
        self.subdiv_var.set("1/4")

        self.ramp_enabled_var.set(False)
        self.ramp_start_var.set("100")
        self.ramp_target_var.set("140")
        self.ramp_step_var.set("5")
        self.ramp_bars_var.set("4")

        self._init_beat_states()
        self._rebuild_beat_leds()
        self._rebuild_preset_buttons()
        self._update_ramp_label()
        self._refresh_delay_table()

        self.lbl_status.config(text=tr["reset_done"], fg="#38bdf8")

    def _refresh_modules_list(self) -> None:
        for widget in self.modules_container.winfo_children():
            widget.destroy()

        tr = TRANSLATIONS[self.lang]
        modules = discover_music_modules(Path(__file__), lang=self.lang)

        if not modules:
            empty_lbl = tk.Label(
                self.modules_container,
                text=tr["no_modules"],
                font=(UI_FONT, 9),
                fg="#94a3b8",
                bg="#0f172a",
                pady=10,
            )
            empty_lbl.pack(anchor="w")
            return

        for mod in modules:
            card = tk.Frame(
                self.modules_container,
                bg="#1e293b",
                highlightbackground="#334155",
                highlightthickness=1,
            )
            card.pack(fill="x", pady=4)

            info_col = tk.Frame(card, bg="#1e293b")
            info_col.pack(side="left", fill="both", expand=True, padx=12, pady=7)

            title_lbl = tk.Label(
                info_col,
                text=f"{mod['title']}  ({mod['filename']})",
                font=(UI_FONT, 10, "bold"),
                fg="#f8fafc",
                bg="#1e293b",
                anchor="w",
            )
            title_lbl.pack(fill="x")

            desc_text = mod["descriptions"].get(self.lang) or tr["default_desc"]
            desc_lbl = tk.Label(
                info_col,
                text=desc_text,
                font=(UI_FONT, 8),
                fg="#cbd5e1",
                bg="#1e293b",
                anchor="w",
                wraplength=600,
                justify="left",
            )
            desc_lbl.pack(fill="x", pady=(2, 0))

            launch_btn = tk.Button(
                card,
                text=tr["launch_btn"],
                command=lambda p=mod["path"]: self._launch_module(p),
                font=(UI_FONT, 9, "bold"),
                fg="#0f172a",
                bg="#38bdf8",
                activebackground="#7dd3fc",
                relief="flat",
                padx=14,
                pady=5,
                cursor="hand2",
            )
            launch_btn.pack(side="right", padx=12, pady=7)

    def _launch_module(self, script_path: Path) -> None:
        try:
            session_env = os.environ.copy()
            subprocess.Popen(
                [sys.executable, str(script_path), "--lang", self.lang],
                cwd=str(script_path.parent),
                env=session_env,
            ) # nosec B603
        except Exception as exc:
            tr = TRANSLATIONS[self.lang]
            messagebox.showerror(tr["error_title"], f"{script_path.name}: {exc}")

    def _refresh_delay_table(self) -> None:
        for widget in self.delay_table_frame.winfo_children():
            widget.destroy()

        tr = TRANSLATIONS[self.lang]
        bpm = max(30, min(240, self.bpm_var.get()))
        self.lbl_delay_bpm_badge.config(text=f"{bpm} BPM")
        quarter_ms = 60000.0 / bpm

        if not self.has_copied_delay:
            self.clipboard_preview_var.set(tr["delay_clip_empty"])

        headers = [tr["col_note"], tr["col_straight"], tr["col_dotted"], tr["col_triplet"]]
        for col_idx, h_text in enumerate(headers):
            hdr = tk.Label(
                self.delay_table_frame,
                text=h_text,
                font=(UI_FONT, 9, "bold"),
                fg="#38bdf8",
                bg="#0f172a",
                pady=7,
            )
            hdr.grid(row=0, column=col_idx, sticky="nsew", padx=2, pady=2)
            self.delay_table_frame.grid_columnconfigure(
                col_idx, weight=(1 if col_idx == 0 else 2)
            )

        mod_names = [tr["mod_straight"], tr["mod_dotted"], tr["mod_triplet"]]

        for row_idx, (note_name, factor) in enumerate(NOTE_DIVISIONS, start=1):
            base_ms = quarter_ms * factor
            variants = [
                base_ms,
                base_ms * 1.5,
                base_ms * (2 / 3),
            ]

            note_lbl = tk.Label(
                self.delay_table_frame,
                text=note_name,
                font=(UI_FONT, 10, "bold"),
                fg="#f8fafc",
                bg="#162032",
                pady=6,
            )
            note_lbl.grid(row=row_idx, column=0, sticky="nsew", padx=2, pady=2)

            for col_idx, ms_val in enumerate(variants, start=1):
                hz_val = 1000.0 / ms_val if ms_val > 0 else 0.0
                mod_label = mod_names[col_idx - 1]
                ms_str = f"{ms_val:.1f} ms"
                hz_str = f"{hz_val:.2f} Hz"

                cell_box = tk.Frame(self.delay_table_frame, bg="#0f172a")
                cell_box.grid(row=row_idx, column=col_idx, sticky="nsew", padx=2, pady=2)

                btn_ms = tk.Button(
                    cell_box,
                    text=ms_str,
                    command=lambda v=ms_str, n=note_name, m=mod_label: self._copy_delay_value(v, n, m),
                    font=(UI_FONT, 8, "bold"),
                    fg="#e2e8f0",
                    bg="#162032",
                    activebackground="#38bdf8",
                    activeforeground="#0f172a",
                    relief="flat",
                    pady=5,
                    cursor="hand2",
                )
                btn_ms.pack(side="left", fill="both", expand=True, padx=(3, 2), pady=3)

                btn_hz = tk.Button(
                    cell_box,
                    text=hz_str,
                    command=lambda v=hz_str, n=note_name, m=mod_label: self._copy_delay_value(v, n, m),
                    font=(UI_FONT, 8),
                    fg="#94a3b8",
                    bg="#162032",
                    activebackground="#f59e0b",
                    activeforeground="#0f172a",
                    relief="flat",
                    pady=5,
                    cursor="hand2",
                )
                btn_hz.pack(side="left", fill="both", expand=True, padx=(2, 3), pady=3)

    def _copy_delay_value(self, value_str: str, note_name: str, mod_label: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(value_str)
        self.root.update_idletasks()
        self.has_copied_delay = True
        tr = TRANSLATIONS[self.lang]
        self.clipboard_preview_var.set(
            tr["delay_copied"].format(val=value_str, note=note_name, mod=mod_label)
        )

    def _refresh_stats_view(self) -> None:
        tr = TRANSLATIONS[self.lang]
        data = self.memory.data
        log_entries = data.get("practice_log", [])

        total_sessions = int(data.get("total_sessions", 0))
        total_sec = float(data.get("total_practice_sec", 0.0))
        mins = int(total_sec // 60)
        secs = int(total_sec % 60)
        time_str = f"{mins}m {secs:02d}s"

        if log_entries:
            bpm_counts = Counter(item.get("bpm", 120) for item in log_entries)
            fav_bpm = f"{bpm_counts.most_common(1)[0][0]} BPM"
            last_date = log_entries[-1].get("date", "—")
        else:
            fav_bpm = "—"
            last_date = "—"

        self.stat_labels["sessions"].config(text=str(total_sessions))
        self.stat_labels["time"].config(text=time_str)
        self.stat_labels["fav_bpm"].config(text=fav_bpm)
        self.stat_labels["last_date"].config(text=last_date)

        for widget in self.stats_log_container.winfo_children():
            widget.destroy()

        if not log_entries:
            empty_lbl = tk.Label(
                self.stats_log_container,
                text=tr["stats_empty"],
                font=(UI_FONT, 9),
                fg="#94a3b8",
                bg="#1e293b",
                pady=16,
                padx=14,
            )
            empty_lbl.pack(anchor="w")
            return

        for item in reversed(log_entries[-50:]):
            row = tk.Frame(self.stats_log_container, bg="#0f172a")
            row.pack(fill="x", padx=8, pady=3)

            line_text = (
                f"{item.get('date', '')}  {item.get('time', '')}   |   "
                f"{item.get('bpm', 0)} BPM   |   "
                f"{item.get('meter', '4/4')} ({item.get('subdivision', '1/4')})   |   "
                f"{item.get('duration_sec', 0)} s"
            )
            lbl = tk.Label(
                row,
                text=line_text,
                font=(UI_FONT, 9),
                fg="#e2e8f0",
                bg="#0f172a",
                anchor="w",
                padx=10,
                pady=5,
            )
            lbl.pack(fill="x")

    def _export_csv(self) -> None:
        self.memory.export_csv(CSV_EXPORT_FILE)
        tr = TRANSLATIONS[self.lang]
        messagebox.showinfo(tr["window_title"], tr["csv_exported"])

    def _clear_history(self) -> None:
        tr = TRANSLATIONS[self.lang]
        if messagebox.askyesno(tr["window_title"], tr["clear_confirm"]):
            self.memory.clear_history()
            self._refresh_stats_view()

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self.has_copied_delay = False
        self._apply_language()
        self._refresh_modules_list()
        self._refresh_delay_table()
        self._refresh_stats_view()

    def _update_status_text(self) -> None:
        tr = TRANSLATIONS[self.lang]
        if self.is_playing:
            self.lbl_status.config(
                text=tr["status_playing"].format(
                    bpm=self.bpm_var.get(),
                    meter=self.meter_var.get(),
                    subdiv=self.subdiv_var.get(),
                ),
                fg="#4ade80",
            )
        else:
            self.lbl_status.config(text=tr["status_stopped"], fg="#94a3b8")

    def _apply_language(self) -> None:
        tr = TRANSLATIONS[self.lang]
        self.root.title(tr["window_title"])
        self.lbl_header.config(text=tr["header"])
        self.lbl_subtitle.config(text=tr["subtitle"])
        self.btn_lang.config(text=tr["lang_btn"])

        self.tab_buttons["metronome"].config(text=tr["tab_metronome"])
        self.tab_buttons["delay"].config(text=tr["tab_delay"])
        self.tab_buttons["stats"].config(text=tr["tab_stats"])

        self.lbl_beat_hint.config(text=tr["beat_hint"])
        self.lbl_tempo.config(text=tr["tempo_label"])
        self.lbl_meter.config(text=tr["meter_label"])
        self.lbl_subdiv.config(text=tr["subdiv_label"])
        self.btn_tap.config(text=tr["tap_btn"])
        self.lbl_presets.config(text=tr["presets_label"])
        self.btn_save_preset.config(text=tr["save_preset_btn"])

        self.chk_ramp.config(text=tr["ramp_enable"])
        self.lbl_ramp_from.config(text=tr["ramp_from"])
        self.lbl_ramp_to.config(text=tr["ramp_to"])
        self.lbl_ramp_step.config(text=tr["ramp_step"])
        self.lbl_ramp_bars.config(text=tr["ramp_bars"])
        if not self.is_playing:
            self._update_ramp_label()

        self.lbl_modules_section.config(text=tr["modules_section"])
        self.btn_refresh.config(text=tr["refresh_btn"])

        self.lbl_delay_header.config(text=tr["delay_header"])
        self.lbl_delay_hint.config(text=tr["delay_hint"])
        self.lbl_delay_clip_title.config(text=tr["delay_clip_label"])

        self.stat_title_labels["sessions"].config(text=tr["stats_sessions"])
        self.stat_title_labels["time"].config(text=tr["stats_time"])
        self.stat_title_labels["fav_bpm"].config(text=tr["stats_fav_bpm"])
        self.stat_title_labels["last_date"].config(text=tr["stats_last_date"])
        self.lbl_stats_log_title.config(text=tr["stats_log_title"])
        self.btn_export_csv.config(text=tr["export_csv_btn"])
        self.btn_clear_history.config(text=tr["clear_history_btn"])

        self.btn_reset.config(text=tr["reset_btn"])
        self.lbl_shortcuts.config(text=tr["shortcuts_hint"])
        self.btn_close.config(text=tr["close_btn"])

        if self.is_playing:
            self.btn_toggle.config(text=tr["stop_btn"], bg="#ef4444", activebackground="#f87171")
        else:
            self.btn_toggle.config(text=tr["start_btn"], bg="#22c55e", activebackground="#4ade80")

        self._update_status_text()

    def _on_close(self) -> None:
        if self.is_playing and self.session_started_at is not None:
            elapsed = time.perf_counter() - self.session_started_at
            self.memory.record_practice_session(
                self.bpm_var.get(),
                self.meter_var.get(),
                self.subdiv_var.get(),
                elapsed,
            )
        else:
            self.memory.update_settings(
                self.bpm_var.get(),
                self.meter_var.get(),
                self.subdiv_var.get(),
                add_preset=False,
            )
        self.stop_event.set()
        self.root.destroy()


def main() -> None:
    verify_saks_session()

    initial_lang = "pl"
    if "--lang" in sys.argv:
        idx = sys.argv.index("--lang")
        if idx + 1 < len(sys.argv) and sys.argv[idx + 1].lower() in ("pl", "en"):
            initial_lang = sys.argv[idx + 1].lower()

    root = tk.Tk()
    MusicMetronomeApp(root, initial_lang=initial_lang)
    root.mainloop()


if __name__ == "__main__":
    main()