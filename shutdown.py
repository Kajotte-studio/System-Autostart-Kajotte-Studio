#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł wyłączania urządzenia / Device Shutdown Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = Path(__file__).resolve().parent / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

BASE_DIR = Path(__file__).resolve().parent
SHUTDOWN_LOG_PATH = BASE_DIR / "data" / "login" / "shutdown_log.json"
MAX_LOG_ENTRIES = 50


def _write_shutdown_log(lang: str, status: str, details: str = "") -> None:
    """Zapisuje zdarzenie wyłączenia urządzenia do data/login/shutdown_log.json."""
    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "module": "SDC",
        "lang": lang,
        "os": f"{platform.system()} {platform.release()}",
        "status": status,
    }
    if details:
        entry["details"] = details

    entries: list[dict[str, str]] = []
    try:
        SHUTDOWN_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        if SHUTDOWN_LOG_PATH.exists():
            raw = json.loads(SHUTDOWN_LOG_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                entries = raw
            elif isinstance(raw, dict) and isinstance(raw.get("history"), list):
                entries = raw["history"]

        entries.append(entry)
        entries = entries[-MAX_LOG_ENTRIES:]

        payload = {
            "total_shutdowns": len(entries),
            "last_shutdown": entry["timestamp"],
            "history": entries,
        }
        serialized = json.dumps(payload, indent=4, ensure_ascii=False)

        with SHUTDOWN_LOG_PATH.open("w", encoding="utf-8") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
    except (OSError, ValueError, json.JSONDecodeError):
        pass


def _run_command(cmd: list[str]) -> tuple[bool, str]:
    """Uruchamia polecenie systemowe bez otwierania dodatkowego okna konsoli."""
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            creationflags=creation_flags,
        ) # nosec B603
        if result.returncode == 0:
            return True, ""
        details = (result.stderr or result.stdout).strip()
        return False, details or f"Kod wyjścia / Exit code: {result.returncode}"
    except OSError as err:
        return False, str(err)


def _execute_os_shutdown() -> tuple[bool, str]:
    """Wykonuje natywne wyłączenie systemu na Windows, Linux lub macOS."""
    if os.name == "nt":
        return _run_command(["shutdown", "/s", "/t", "0"])

    if sys.platform == "darwin":
        if shutil.which("osascript"):
            ok, _err = _run_command(
                ["osascript", "-e", 'tell application "System Events" to shut down']
            )
            if ok:
                return True, ""
        if shutil.which("shutdown"):
            return _run_command(["shutdown", "-h", "now"])
        return False, "osascript / shutdown"

    if shutil.which("systemctl"):
        ok, _err = _run_command(["systemctl", "poweroff"])
        if ok:
            return True, ""

    if shutil.which("shutdown"):
        return _run_command(["shutdown", "-h", "now"])

    if shutil.which("poweroff"):
        return _run_command(["poweroff"])

    return False, "systemctl / shutdown / poweroff"


def _confirm_and_shutdown(
    parent: tk.Misc,
    lang: str,
    confirm_msg: str,
    terminal_msg: str,
    error_prefix: str,
) -> None:
    if not messagebox.askyesno(
        "SAKS Beta",
        confirm_msg,
        icon="warning",
        parent=parent,
    ):
        return

    print(f"\n  [SDC] {terminal_msg}")
    ok, details = _execute_os_shutdown()

    if not ok:
        _write_shutdown_log(lang=lang, status="error", details=details)
        messagebox.showerror(
            "SAKS Beta",
            f"{error_prefix}:\n{details}",
            parent=parent,
        )
        return

    _write_shutdown_log(lang=lang, status="initiated")
    parent.destroy()


def shutdown_device_pl(parent: tk.Misc) -> None:
    """Potwierdza i wyłącza urządzenie dla wersji polskiej."""
    _confirm_and_shutdown(
        parent=parent,
        lang="pl",
        confirm_msg="Czy na pewno chcesz wyłączyć komputer?",
        terminal_msg="Zamykanie SAKS Beta i wyłączanie urządzenia...",
        error_prefix="Nie udało się wyłączyć urządzenia",
    )


def shutdown_device_en(parent: tk.Misc) -> None:
    """Confirms and shuts down the device for the English version."""
    _confirm_and_shutdown(
        parent=parent,
        lang="en",
        confirm_msg="Are you sure you want to shut down the computer?",
        terminal_msg="Closing SAKS Beta and shutting down the device...",
        error_prefix="Failed to shut down the device",
    )