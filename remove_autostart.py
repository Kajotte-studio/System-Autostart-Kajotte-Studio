#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł / Module: remove_autostart.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import os
import sys
import platform
from pathlib import Path
import subprocess # nosec B404
import tkinter as tk
from tkinter import messagebox

APP_NAME = "SAKS_Beta_Autostart"
MAC_LABEL = "com.kajottestudio.saks.autostart"
LINUX_DESKTOP_FILE = "saks_beta_autostart.desktop"

MESSAGES = {
    "pl": {
        "checking": "[SAKS] Sprawdzanie wpisów autostartu ({os_name})...",
        "not_found": "[INFO] Moduł SAKS Beta nie jest obecnie dodany do autostartu.",
        "found": "[INFO] Znaleziono wpis autostartu SAKS Beta w systemie.",
        "prompt": "Czy na pewno usunąć SAKS Beta z autostartu? [t/n]: ",
        "yes_answers": ("t", "tak", "y", "yes"),
        "cancelled": "[ANULOWANO] Wpis w autostarcie pozostał bez zmian.",
        "success": "[SUKCES] SAKS Beta został usunięty z autostartu systemu.",
        "error": "[BŁĄD] Nie udało się usunąć wpisu z autostartu: {err}",
        "unsupported": "[UWAGA] Nieobsługiwany system operacyjny: {os_name}",
    },
    "en": {
        "checking": "[SAKS] Checking system autostart entries ({os_name})...",
        "not_found": "[INFO] SAKS Beta is not currently registered in system autostart.",
        "found": "[INFO] Found SAKS Beta autostart entry in the system.",
        "prompt": "Are you sure you want to remove SAKS Beta from autostart? [y/n]: ",
        "yes_answers": ("y", "yes", "t", "tak"),
        "cancelled": "[CANCELLED] Autostart entry was not modified.",
        "success": "[SUCCESS] SAKS Beta has been removed from system autostart.",
        "error": "[ERROR] Failed to remove autostart entry: {err}",
        "unsupported": "[WARNING] Unsupported operating system: {os_name}",
    },
}


if not os.environ.get("SAKS_SESSION_KEY"):
    root = tk.Tk()
    root.withdraw()  # Hides the empty helper root window

    if messagebox.askyesno("SAKS Beta", "Do you want to run login.py?"):
        current_dir = Path(__file__).resolve().parent
        # Looks for login.py in the current directory or one level up
        login_path = current_dir / "login.py"
        if not login_path.exists():
            login_path = current_dir.parent / "login.py"

        if login_path.exists():
            subprocess.Popen([sys.executable, str(login_path)], cwd=str(login_path.parent)) # nosec B603
        else:
            messagebox.showerror("SAKS Beta", "Could not find login.py.")

    root.destroy()
    sys.exit()


# --- WINDOWS ---
def _win_exists() -> bool:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except (FileNotFoundError, OSError):
        return False


def _win_disable() -> None:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        try:
            winreg.DeleteValue(key, APP_NAME)
        except FileNotFoundError:
            pass


# --- LINUX (XDG Autostart) ---
def _linux_desktop_path() -> Path:
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    base_dir = Path(xdg_config) if xdg_config else Path.home() / ".config"
    return base_dir / "autostart" / LINUX_DESKTOP_FILE


def _linux_exists() -> bool:
    return _linux_desktop_path().exists()


def _linux_disable() -> None:
    desktop_file = _linux_desktop_path()
    if desktop_file.exists():
        desktop_file.unlink()


# --- macOS (LaunchAgents) ---
def _mac_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{MAC_LABEL}.plist"


def _mac_exists() -> bool:
    return _mac_plist_path().exists()


def _mac_disable() -> None:
    plist_file = _mac_plist_path()
    if plist_file.exists():
        plist_file.unlink()


# --- GŁÓWNY INTERFEJS MODUŁU ---
def is_autostart_registered() -> bool:
    """
    (PL) Sprawdza, czy wpis SAKS Beta istnieje w autostarcie systemu.
    (EN) Checks if the SAKS Beta entry exists in the system startup.
    """
    os_name = platform.system()
    if os_name == "Windows":
        return _win_exists()
    if os_name == "Linux":
        return _linux_exists()
    if os_name == "Darwin":
        return _mac_exists()
    raise RuntimeError(f"Unsupported OS: {os_name}")


def disable_autostart() -> None:
    """
    (PL) Usuwa wpis SAKS Beta z autostartu bieżącego użytkownika.
    (EN) Removes the SAKS Beta entry from the current user's startup.
    """
    os_name = platform.system()
    if os_name == "Windows":
        _win_disable()
    elif os_name == "Linux":
        _linux_disable()
    elif os_name == "Darwin":
        _mac_disable()
    else:
        raise RuntimeError(f"Unsupported OS: {os_name}")


def remove_autostart(lang: str = "pl", confirm: bool = True) -> bool:
    """
    (PL) Sprawdza obecność wpisu SAKS Beta w autostarcie i usuwa go
    po uzyskaniu potwierdzenia od użytkownika.
    (EN) Checks for the presence of the SAKS Beta entry in autostart 
    and removes it after getting confirmation from the user.
    """
    lang_code = lang if lang in MESSAGES else "en"
    t = MESSAGES[lang_code]
    os_name = platform.system()

    print(t["checking"].format(os_name=os_name))

    try:
        if not is_autostart_registered():
            print(t["not_found"])
            return True
    except RuntimeError:
        print(t["unsupported"].format(os_name=os_name))
        return False

    print(t["found"])

    if confirm:
        answer = input(t["prompt"]).strip().lower()
        if answer not in t["yes_answers"]:
            print(t["cancelled"])
            return False

    try:
        disable_autostart()
        print(t["success"])
        return True
    except Exception as exc:
        print(t["error"].format(err=exc))
        return False


if __name__ == "__main__":
    selected_lang = sys.argv[1] if len(sys.argv) > 1 else "pl"
    remove_autostart(lang=selected_lang, confirm=True)