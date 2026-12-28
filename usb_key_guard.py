#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SAKS Beta (System Autostart Kajotte Studio) - Background USB Key Guard
# Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# PL: Niezależny proces działający w tle (bez okna konsoli) monitorujący obecność klucza USB.
#     Pliki blokady i logu JSON przechowywane są w katalogu data/.
#     Przy braku klucza wyświetla okno z odliczaniem i powtarza blokadę ekranu co 10 s.
# EN: Standalone headless background watcher verifying USB key presence outside SAKS Beta.
#     Lock and JSON log files are stored in data/.
#     When the key is missing, shows a visible countdown and repeats screen lock every 10 s.
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
Licencja / License: GNU General Public License v3.0 (GPLv3)
"""

from __future__ import annotations

from datetime import datetime
import json
import os
import platform
import shutil
import subprocess # nosec B404
import sys
import time
from pathlib import Path

# PL: Gwarantuje poprawny import usb_key_setup nawet przy starcie z innego katalogu (np. System32).
# EN: Ensures usb_key_setup resolves correctly even when launched from another working directory.
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from usb_key_setup import CONFIG_FILE, load_config, verify_usb_key

DATA_DIR = SCRIPT_DIR / "data"
LOG_FILE = DATA_DIR / "usb_key_guard.json"
LOCK_FILE = DATA_DIR / "usb_key_guard.lock"
MAX_LOG_ENTRIES = 500

# PL: Domyślne czasy ochronne (zapobiegają fałszywym alarmom przy starcie i wybudzeniu).
# EN: Default safety timings (prevent false alarms during boot and wake-from-sleep).
DEFAULT_POLL_INTERVAL_SEC = 5.0
DEFAULT_STARTUP_GRACE_SEC = 20.0
DEFAULT_WAKE_GRACE_SEC = 30.0
DEFAULT_MISS_THRESHOLD = 3
DEFAULT_RELOCK_COUNTDOWN_SEC = 10
DEFAULT_SHUTDOWN_DELAY_SEC = 60

# PL: Zabezpieczenie przed otwieraniem migającego okna konsoli przy wywołaniach podprocesów Windows.
# EN: Prevents flashing console windows when spawning helper commands on Windows.
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# PL: Teksty okna odliczania (PL / EN) dobierane na podstawie language w saks_config.json.
# EN: Countdown window strings (PL / EN) selected from language in saks_config.json.
POPUP_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Brak klucza USB",
        "header": "NIE WYKRYTO KLUCZA USB",
        "lock_desc": "Podłącz klucz USB, aby kontynuować.\nBlokada ekranu za:",
        "shutdown_desc": "Podłącz klucz USB, aby anulować.\nWyłączenie komputera rozpocznie się za:",
        "hint": "Okno zamknie się automatycznie po wykryciu klucza.",
    },
    "en": {
        "title": "SAKS Beta — USB Key Missing",
        "header": "USB KEY NOT DETECTED",
        "lock_desc": "Plug in your USB key to continue.\nScreen lock in:",
        "shutdown_desc": "Plug in your USB key to cancel.\nSystem shutdown will start in:",
        "hint": "This window closes automatically once the key is detected.",
    },
}


class JsonGuardLogger:
    """
    PL: Prosty logger zapisujący zdarzenia jako poprawny JSON (atomowo, z limitem wpisów).
        Bezpieczny dla pythonw.exe (brak sys.stdout) i czytelny dla rejestru SAKS Beta.
    EN: Minimal logger writing valid JSON atomically with an entry cap.
        Safe under pythonw.exe (no sys.stdout) and directly readable by SAKS Beta registry.
    """

    def __init__(self, log_path: Path, max_entries: int = MAX_LOG_ENTRIES) -> None:
        self.log_path = log_path
        self.max_entries = max(10, max_entries)

    def _load_entries(self) -> list[dict]:
        if not self.log_path.is_file():
            return []
        try:
            data = json.loads(self.log_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), list):
                return [item for item in data["entries"] if isinstance(item, dict)]
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            return []
        return []

    def _log(self, level: str, message: str, *args: object) -> None:
        text = message
        if args:
            try:
                text = message % args
            except (TypeError, ValueError):
                text = f"{message} {args}"

        now_iso = datetime.now().isoformat(timespec="seconds")
        entries = self._load_entries()
        entries.append(
            {
                "timestamp": now_iso,
                "level": level,
                "message": text,
            }
        )
        if len(entries) > self.max_entries:
            entries = entries[-self.max_entries:]

        payload = {
            "module": "usb_key_guard",
            "updated_at": now_iso,
            "entries": entries,
        }

        tmp_path = self.log_path.with_suffix(self.log_path.suffix + ".tmp")
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path.write_text(
                json.dumps(payload, indent=4, ensure_ascii=False),
                encoding="utf-8",
            )
            os.replace(tmp_path, self.log_path)
        except OSError:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    def info(self, message: str, *args: object) -> None:
        self._log("INFO", message, *args)

    def warning(self, message: str, *args: object) -> None:
        self._log("WARNING", message, *args)

    def error(self, message: str, *args: object) -> None:
        self._log("ERROR", message, *args)

    def critical(self, message: str, *args: object) -> None:
        self._log("CRITICAL", message, *args)


class SingleInstanceLock:
    """
    PL: Plikowa blokada pojedynczej instancji (bez portów sieciowych i alertów firewalla).
        Pliku .lock nie usuwamy przy zwykłym wyjściu, aby uniknąć wyścigu przy restarcie;
        usuwa go dopiero procedura odinstalowania po zwolnieniu blokady.
    EN: File-based single-instance lock (no network sockets, no firewall prompts).
        The .lock file is kept on normal exit to avoid restart races and removed on uninstall.
    """

    def __init__(self, lock_path: Path) -> None:
        self.lock_path = lock_path
        self._fh = None

    def acquire(self) -> bool:
        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(self.lock_path, "a+", encoding="utf-8")
            self._fh.seek(0)
            if platform.system() == "Windows":
                import msvcrt

                msvcrt.locking(self._fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            self._fh.seek(0)
            self._fh.truncate()
            self._fh.write(str(os.getpid()))
            self._fh.flush()
            return True
        except OSError:
            self.release()
            return False

    def release(self) -> None:
        if self._fh is not None:
            try:
                self._fh.close()
            except OSError:
                pass
            self._fh = None


def _run_silent(cmd: list[str]) -> bool:
    """
    PL: Uruchamia polecenie systemowe bez okna konsoli i bez przerywania działania strażnika.
    EN: Runs a system command silently without crashing the guard on failure.
    """
    try:
        kwargs: dict = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "check": False,
        }
        if platform.system() == "Windows":
            kwargs["creationflags"] = CREATE_NO_WINDOW
        result = subprocess.run(cmd, **kwargs) # nosec B603
        return result.returncode == 0
    except OSError:
        return False


def _trigger_missing_key_action(action: str, shutdown_delay_sec: int, logger: JsonGuardLogger) -> None:
    """
    PL: Wykonuje skonfigurowaną reakcję po potwierdzonym braku klucza USB.
    EN: Executes the configured action after confirmed USB key removal.
    """
    system = platform.system()

    if action == "log_only":
        logger.warning("Brak klucza USB (tryb log_only) / USB key missing (log_only mode).")
        return

    if action == "lock":
        if system == "Windows":
            _run_silent(["rundll32.exe", "user32.dll,LockWorkStation"])
        elif system == "Linux":
            if shutil.which("loginctl"):
                _run_silent(["loginctl", "lock-session"])
            elif shutil.which("xdg-screensaver"):
                _run_silent(["xdg-screensaver", "lock"])
            else:
                logger.error("Brak narzędzia do blokady ekranu / No screen-lock tool found.")
        elif system == "Darwin":
            _run_silent(["pmset", "displaysleepnow"])
        return

    if action == "shutdown":
        safe_delay = max(30, shutdown_delay_sec)
        logger.critical(
            "Brak klucza USB — inicjuję wyłączenie (%ss) / USB key missing — scheduling shutdown (%ss).",
            safe_delay,
            safe_delay,
        )
        if system == "Windows":
            msg = "SAKS: Brak klucza USB / USB key missing. Anuluj: shutdown /a"
            _run_silent(["shutdown", "/s", "/t", str(safe_delay), "/c", msg])
        elif system == "Linux":
            if shutil.which("systemctl"):
                _run_silent(["systemctl", "poweroff"])
            elif shutil.which("shutdown"):
                _run_silent(["shutdown", "-h", "+1"])
        elif system == "Darwin":
            _run_silent(["osascript", "-e", 'tell app "System Events" to shut down'])


def _cancel_pending_shutdown(logger: JsonGuardLogger) -> None:
    """
    PL: Na Windows anuluje oczekujące wyłączenie, jeśli klucz USB wrócił w trakcie odliczania.
    EN: On Windows, cancels a pending shutdown if the USB key is reinserted during countdown.
    """
    if platform.system() == "Windows":
        if _run_silent(["shutdown", "/a"]):
            logger.info("Klucz USB wrócił — anulowano wyłączenie / USB key returned — shutdown cancelled.")


def _read_guard_settings(config_path: Path) -> tuple[bool, str, float, int, int, int, str]:
    """
    PL: Zwraca: (aktywny, akcja, interwał_s, próg_błędów, opóźnienie_shutdown_s, odliczanie_s, język).
    EN: Returns: (active, action, poll_interval_sec, miss_threshold, shutdown_delay_sec, relock_sec, lang).
    """
    config = load_config(config_path)
    lang = str(config.get("language", "pl")).strip().lower()
    if lang not in ("pl", "en"):
        lang = "pl"

    usb_cfg = config.get("usb_key")
    if not isinstance(usb_cfg, dict):
        return (
            False,
            "lock",
            DEFAULT_POLL_INTERVAL_SEC,
            DEFAULT_MISS_THRESHOLD,
            DEFAULT_SHUTDOWN_DELAY_SEC,
            DEFAULT_RELOCK_COUNTDOWN_SEC,
            lang,
        )

    active = bool(usb_cfg.get("enabled")) and bool(usb_cfg.get("guard_enabled", False))
    action = str(usb_cfg.get("guard_action", "lock")).strip().lower()
    if action not in ("log_only", "lock", "shutdown"):
        action = "lock"

    try:
        poll_interval = max(2.0, float(usb_cfg.get("guard_poll_sec", DEFAULT_POLL_INTERVAL_SEC)))
    except (TypeError, ValueError):
        poll_interval = DEFAULT_POLL_INTERVAL_SEC

    try:
        miss_threshold = max(1, int(usb_cfg.get("guard_miss_threshold", DEFAULT_MISS_THRESHOLD)))
    except (TypeError, ValueError):
        miss_threshold = DEFAULT_MISS_THRESHOLD

    try:
        shutdown_delay = max(30, int(usb_cfg.get("guard_shutdown_delay_sec", DEFAULT_SHUTDOWN_DELAY_SEC)))
    except (TypeError, ValueError):
        shutdown_delay = DEFAULT_SHUTDOWN_DELAY_SEC

    try:
        relock_sec = max(5, int(usb_cfg.get("guard_relock_sec", DEFAULT_RELOCK_COUNTDOWN_SEC)))
    except (TypeError, ValueError):
        relock_sec = DEFAULT_RELOCK_COUNTDOWN_SEC

    return active, action, poll_interval, miss_threshold, shutdown_delay, relock_sec, lang


def _headless_countdown(seconds: int, config_path: Path) -> str:
    """
    PL: Awaryjne odliczanie bez GUI (np. na Linux bez zainstalowanego python3-tk).
    EN: Fallback countdown without GUI (e.g., Linux without python3-tk installed).
    """
    remaining = max(1, seconds)
    last_wall = time.time()

    while remaining > 0:
        time.sleep(1.0)
        now_wall = time.time()
        delta_wall = now_wall - last_wall
        last_wall = now_wall

        if delta_wall > 15.0:
            return "wake"
        if not _read_guard_settings(config_path)[0]:
            return "disabled"
        if verify_usb_key(retries=1, delay_sec=0.0, config_path=config_path):
            return "restored"

        remaining -= 1

    return "timeout"


def _show_countdown_window(seconds: int, action: str, lang: str, config_path: Path) -> str:
    """
    PL: Wyświetla widoczne okno odliczania na wierzchu ekranu (tkinter).
        Zwraca jeden ze stanów: 'restored', 'timeout', 'disabled' lub 'wake'.
    EN: Displays a visible always-on-top countdown window (tkinter).
        Returns one of: 'restored', 'timeout', 'disabled', or 'wake'.
    """
    try:
        import tkinter as tk
    except ImportError:
        return _headless_countdown(seconds, config_path)

    texts = POPUP_TEXTS.get(lang, POPUP_TEXTS["pl"])
    desc_text = texts["shutdown_desc"] if action == "shutdown" else texts["lock_desc"]
    remaining = [max(1, int(seconds))]
    last_wall = [time.time()]
    outcome = ["timeout"]

    try:
        root = tk.Tk()
    except tk.TclError:
        return _headless_countdown(seconds, config_path)

    root.title(texts["title"])
    root.configure(bg="#1b1f24")
    root.resizable(False, False)
    # PL: Brak możliwości zamknięcia okna przyciskiem X podczas odliczania.
    # EN: Prevents dismissing the warning popup with the close (X) button.
    root.protocol("WM_DELETE_WINDOW", lambda: None)

    try:
        root.attributes("-topmost", True)
    except tk.TclError:
        pass

    width, height = 460, 220
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    pos_x = max(0, (screen_w - width) // 2)
    pos_y = max(0, (screen_h - height) // 3)
    root.geometry(f"{width}x{height}+{pos_x}+{pos_y}")

    # PL: Pasek ostrzegawczy na górze okna.
    # EN: Top warning accent bar.
    tk.Frame(root, bg="#d93025", height=6).pack(fill="x")

    tk.Label(
        root,
        text=texts["header"],
        bg="#1b1f24",
        fg="#ff6b6b",
        font=("Segoe UI", 13, "bold"),
    ).pack(pady=(16, 6))

    tk.Label(
        root,
        text=desc_text,
        bg="#1b1f24",
        fg="#e6edf3",
        font=("Segoe UI", 10),
        justify="center",
    ).pack(pady=(0, 6))

    timer_var = tk.StringVar(value=f"{remaining[0]} s")
    tk.Label(
        root,
        textvariable=timer_var,
        bg="#1b1f24",
        fg="#ff4d4d",
        font=("Segoe UI", 28, "bold"),
    ).pack(pady=(0, 8))

    tk.Label(
        root,
        text=texts["hint"],
        bg="#1b1f24",
        fg="#8b949e",
        font=("Segoe UI", 9),
    ).pack(pady=(0, 10))

    def close_with(status: str) -> None:
        outcome[0] = status
        try:
            root.destroy()
        except tk.TclError:
            pass

    def tick() -> None:
        now_wall = time.time()
        delta_wall = now_wall - last_wall[0]
        last_wall[0] = now_wall

        if delta_wall > 15.0:
            close_with("wake")
            return
        if not _read_guard_settings(config_path)[0]:
            close_with("disabled")
            return
        if verify_usb_key(retries=1, delay_sec=0.0, config_path=config_path):
            close_with("restored")
            return

        remaining[0] -= 1
        if remaining[0] <= 0:
            close_with("timeout")
            return

        timer_var.set(f"{remaining[0]} s")
        root.after(1000, tick)

    try:
        root.lift()
        root.focus_force()
    except tk.TclError:
        pass

    root.after(1000, tick)
    try:
        root.mainloop()
    except tk.TclError:
        return _headless_countdown(remaining[0], config_path)

    return outcome[0]


def run_guard(config_path: Path = CONFIG_FILE) -> int:
    """
    PL: Główna pętla niewidocznego strażnika klucza USB z widocznym odliczaniem przy braku klucza.
    EN: Main loop of the background USB key guard with visible countdown when the key is missing.
    """
    logger = JsonGuardLogger(LOG_FILE)
    lock = SingleInstanceLock(LOCK_FILE)
    if not lock.acquire():
        return 0

    try:
        active, action, poll_interval, miss_threshold, shutdown_delay, relock_sec, lang = _read_guard_settings(
            config_path
        )
        if not active:
            return 0

        logger.info(
            "Start strażnika USB (akcja=%s, interwał=%.1fs, próg=%d, odliczanie=%ds) / Guard started.",
            action,
            poll_interval,
            miss_threshold,
            relock_sec,
        )

        grace_until = time.time() + DEFAULT_STARTUP_GRACE_SEC
        last_wall = time.time()
        missed_count = 0
        shutdown_sent = False
        log_only_reported = False

        while True:
            active, action, poll_interval, miss_threshold, shutdown_delay, relock_sec, lang = _read_guard_settings(
                config_path
            )
            if not active:
                logger.info("Konfiguracja wyłączyła strażnika — zatrzymuję / Guard disabled — stopping.")
                return 0

            now_wall = time.time()
            delta_wall = now_wall - last_wall
            last_wall = now_wall

            if delta_wall < 0:
                grace_until = 0.0
            elif delta_wall > poll_interval + 15.0:
                missed_count = 0
                shutdown_sent = False
                log_only_reported = False
                grace_until = now_wall + DEFAULT_WAKE_GRACE_SEC
                logger.info(
                    "Wykryto wybudzenie (skok %.1fs) — okres ochronny %ss / Wake detected — grace %ss.",
                    delta_wall,
                    DEFAULT_WAKE_GRACE_SEC,
                    DEFAULT_WAKE_GRACE_SEC,
                )

            if now_wall < grace_until:
                time.sleep(poll_interval)
                continue

            if verify_usb_key(retries=1, delay_sec=0.0, config_path=config_path):
                if shutdown_sent and action == "shutdown":
                    _cancel_pending_shutdown(logger)
                if missed_count > 0 or shutdown_sent or log_only_reported:
                    logger.info("Klucz USB wykryty — stan OK / USB key detected — status OK.")
                missed_count = 0
                shutdown_sent = False
                log_only_reported = False
                time.sleep(poll_interval)
                continue

            # PL: Po osiągnięciu progu nie spamujemy już wpisami typu "próba 4/3 ... 57/3".
            # EN: Once threshold is reached, do not spam "4/3 ... 57/3" warning lines.
            if missed_count < miss_threshold:
                missed_count += 1
                logger.warning(
                    "Nie wykryto klucza USB (próba %d/%d) / USB key missing (%d/%d).",
                    missed_count,
                    miss_threshold,
                    missed_count,
                    miss_threshold,
                )

            if missed_count < miss_threshold:
                time.sleep(poll_interval)
                continue

            if action == "log_only":
                if not log_only_reported:
                    _trigger_missing_key_action(action, shutdown_delay, logger)
                    log_only_reported = True
                time.sleep(poll_interval)
                continue

            if action == "shutdown":
                if shutdown_sent:
                    time.sleep(poll_interval)
                    continue
                logger.warning(
                    "Brak klucza USB — ostrzeżenie przed wyłączeniem (%ds) / Pre-shutdown warning (%ds).",
                    relock_sec,
                    relock_sec,
                )
                status = _show_countdown_window(relock_sec, "shutdown", lang, config_path)
                if status == "disabled":
                    logger.info("Konfiguracja wyłączyła strażnika — zatrzymuję / Guard disabled — stopping.")
                    return 0
                if status == "wake":
                    missed_count = 0
                    grace_until = time.time() + DEFAULT_WAKE_GRACE_SEC
                    last_wall = time.time()
                    continue
                if status == "restored" or verify_usb_key(retries=1, delay_sec=0.0, config_path=config_path):
                    logger.info("Klucz USB wykryty — anulowano wyłączenie / USB key returned — cancelled.")
                    missed_count = 0
                    continue
                _trigger_missing_key_action("shutdown", shutdown_delay, logger)
                shutdown_sent = True
                last_wall = time.time()
                continue

            # PL: Tryb 'lock' — pętla z widocznym odliczaniem co 10 s aż do podłączenia klucza.
            # EN: 'lock' mode — repeats visible 10 s countdown and screen lock until key returns.
            logger.warning(
                "Brak klucza USB — uruchamiam odliczanie blokady (%ds) / Starting lock countdown (%ds).",
                relock_sec,
                relock_sec,
            )
            lock_cycle = 0
            while True:
                status = _show_countdown_window(relock_sec, "lock", lang, config_path)
                if status == "disabled":
                    logger.info("Konfiguracja wyłączyła strażnika — zatrzymuję / Guard disabled — stopping.")
                    return 0
                if status == "wake":
                    missed_count = 0
                    grace_until = time.time() + DEFAULT_WAKE_GRACE_SEC
                    last_wall = time.time()
                    logger.info(
                        "Wykryto wybudzenie podczas odliczania — okres ochronny %ss / Wake during countdown.",
                        DEFAULT_WAKE_GRACE_SEC,
                    )
                    break
                if status == "restored" or verify_usb_key(retries=1, delay_sec=0.0, config_path=config_path):
                    logger.info("Klucz USB wykryty — anulowano odliczanie / USB key detected — status OK.")
                    missed_count = 0
                    last_wall = time.time()
                    break

                lock_cycle += 1
                # PL: Logujemy pierwszy cykl oraz zbiorczo co 6. cykl (~1 min), bez zaśmiecania JSON.
                # EN: Log the first lock cycle and every 6th cycle (~1 min) to keep JSON clean.
                if lock_cycle == 1 or lock_cycle % 6 == 0:
                    logger.warning(
                        "Brak klucza USB — blokada ekranu (cykl #%d) / Screen lock triggered (cycle #%d).",
                        lock_cycle,
                        lock_cycle,
                    )
                _trigger_missing_key_action("lock", shutdown_delay, logger)
                # PL: Krótka pauza dla Windows na dokończenie przejścia do ekranu blokady.
                # EN: Short pause so Windows finishes transitioning to the lock screen.
                time.sleep(0.5)
                last_wall = time.time()

    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(run_guard())