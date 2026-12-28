#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł / Module: system_autostart.py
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

from version_data import SHORT_NAME, APP_VERSION

APP_NAME = "SAKS_Beta_Autostart"
MAC_LABEL = "com.kajottestudio.saks.autostart"
LINUX_DESKTOP_FILE = "saks_beta_autostart.desktop"
DEFAULT_TARGET = "autostart.py"

MESSAGES = {
    "pl": {
        "checking": "[SAKS] Sprawdzanie konfiguracji autostartu ({os_name})...",
        "already_ok": "[OK] Moduł autostart.py jest już poprawnie dodany do autostartu systemu.",
        "missing": "[INFO] Moduł autostart.py nie jest jeszcze skonfigurowany w autostarcie systemu.",
        "target_info": "       Plik docelowy: {target}",
        "prompt": "Czy dodać moduł do autostartu teraz? [t/n]: ",
        "yes_answers": ("t", "tak", "y", "yes"),
        "cancelled": "[ANULOWANO] Autostart nie został zmieniony.",
        "success": "[SUKCES] Moduł autostart.py został poprawnie dodany do autostartu.",
        "error": "[BŁĄD] Nie udało się skonfigurować autostartu: {err}",
        "unsupported": "[UWAGA] Nieobsługiwany system operacyjny: {os_name}",
    },
    "en": {
        "checking": "[SAKS] Checking system autostart configuration ({os_name})...",
        "already_ok": "[OK] The autostart.py module is already properly configured in system autostart.",
        "missing": "[INFO] The autostart.py module is not yet configured in system autostart.",
        "target_info": "       Target file: {target}",
        "prompt": "Do you want to add the module to autostart now? [y/n]: ",
        "yes_answers": ("y", "yes", "t", "tak"),
        "cancelled": "[CANCELLED] Autostart was not modified.",
        "success": "[SUCCESS] The autostart.py module has been successfully added to autostart.",
        "error": "[ERROR] Failed to configure autostart: {err}",
        "unsupported": "[WARNING] Unsupported operating system: {os_name}",
    },
}


if not os.environ.get("SAKS_SESSION_KEY"):
    root = tk.Tk()
    root.withdraw()  # Hides the empty helper root window

    if messagebox.askyesno(SHORT_NAME, "Do you want to run login.py?"):
        current_dir = Path(__file__).resolve().parent
        # Looks for login.py in the current directory or one level up
        login_path = current_dir / "login.py"
        if not login_path.exists():
            login_path = current_dir.parent / "login.py"

        if login_path.exists():
            subprocess.Popen([sys.executable, str(login_path)], cwd=str(login_path.parent)) # nosec B603
        else:
            messagebox.showerror(SHORT_NAME, "Could not find login.py.")

    root.destroy()
    sys.exit()


def get_python_executable(silent_win: bool = True) -> str:
    """
    (PL) Zwraca ścieżkę do interpretera Pythona (na Windows preferuje pythonw.exe dla pracy w tle).
    (EN) Returns the path to the Python interpreter (on Windows it prefers pythonw.exe for background work).
    """
    exe = Path(sys.executable)
    if platform.system() == "Windows" and silent_win:
        pythonw = exe.with_name("pythonw.exe")
        if pythonw.exists():
            return str(pythonw)
    return str(exe)


# --- WINDOWS ---
def _win_expected_command(target_script: Path, silent_win: bool = True) -> str:
    python_exe = get_python_executable(silent_win=silent_win)
    return f'"{python_exe}" "{target_script}"'


def _win_is_enabled(target_script: Path, silent_win: bool = True) -> bool:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    expected = _win_expected_command(target_script, silent_win=silent_win)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
            return value == expected
    except (FileNotFoundError, OSError):
        return False


def _win_enable(target_script: Path, silent_win: bool = True) -> None:
    import winreg

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    command = _win_expected_command(target_script, silent_win=silent_win)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)


# --- LINUX (XDG Autostart) ---
def _linux_desktop_path() -> Path:
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    base_dir = Path(xdg_config) if xdg_config else Path.home() / ".config"
    return base_dir / "autostart" / LINUX_DESKTOP_FILE


def _linux_desktop_content(target_script: Path) -> str:
    python_exe = get_python_executable(silent_win=False)
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=SAKS Beta - Autostart Logger\n"
        "Comment=System Autostart Kajotte Studio\n"
        f'Exec="{python_exe}" "{target_script}"\n'
        f"Path={target_script.parent}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )


def _linux_is_enabled(target_script: Path) -> bool:
    desktop_file = _linux_desktop_path()
    if not desktop_file.exists():
        return False
    return desktop_file.read_text(encoding="utf-8") == _linux_desktop_content(target_script)


def _linux_enable(target_script: Path) -> None:
    desktop_file = _linux_desktop_path()
    desktop_file.parent.mkdir(parents=True, exist_ok=True)
    desktop_file.write_text(_linux_desktop_content(target_script), encoding="utf-8")


# --- macOS (LaunchAgents) ---
def _mac_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{MAC_LABEL}.plist"


def _mac_plist_content(target_script: Path) -> str:
    python_exe = get_python_executable(silent_win=False)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{MAC_LABEL}</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python_exe}</string>
        <string>{target_script}</string>
    </array>
    <key>WorkingDirectory</key>
    <string>{target_script.parent}</string>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
"""


def _mac_is_enabled(target_script: Path) -> bool:
    plist_file = _mac_plist_path()
    if not plist_file.exists():
        return False
    return plist_file.read_text(encoding="utf-8") == _mac_plist_content(target_script)


def _mac_enable(target_script: Path) -> None:
    plist_file = _mac_plist_path()
    plist_file.parent.mkdir(parents=True, exist_ok=True)
    plist_file.write_text(_mac_plist_content(target_script), encoding="utf-8")


# --- GŁÓWNY INTERFEJS MODUŁU ---
def is_autostart_enabled(target_script: Path, silent_win: bool = True) -> bool:
    """
    (PL) Sprawdza, czy wskazany skrypt jest poprawnie zarejestrowany w autostarcie.
    (EN) Checks if the specified script is correctly registered in startup.
    """
    os_name = platform.system()
    if os_name == "Windows":
        return _win_is_enabled(target_script, silent_win=silent_win)
    if os_name == "Linux":
        return _linux_is_enabled(target_script)
    if os_name == "Darwin":
        return _mac_is_enabled(target_script)
    raise RuntimeError(f"Unsupported OS: {os_name}")


def enable_autostart(target_script: Path, silent_win: bool = True) -> None:
    """
    (PL) Dodaje wskazany skrypt do autostartu bieżącego użytkownika.
    (EN) Adds the specified script to the current user's startup.
    """
    os_name = platform.system()
    if os_name == "Windows":
        _win_enable(target_script, silent_win=silent_win)
    elif os_name == "Linux":
        _linux_enable(target_script)
    elif os_name == "Darwin":
        _mac_enable(target_script)
    else:
        raise RuntimeError(f"Unsupported OS: {os_name}")


def setup_autostart(
    target_filename: str = DEFAULT_TARGET,
    lang: str = "pl",
    silent_win: bool = True,
) -> bool:
    """
    (PL) Sprawdza autostart dla wskazanego modułu i w razie braku dodaje go
    po uzyskaniu potwierdzenia od użytkownika.
    (EN) It checks the autostart for the specified module and, 
    if it's missing, adds it after getting confirmation from the user.
    """
    lang_code = lang if lang in MESSAGES else "en"
    t = MESSAGES[lang_code]
    os_name = platform.system()

    base_dir = Path(__file__).resolve().parent
    target_script = (base_dir / target_filename).resolve()

    if not target_script.exists():
        print(t["error"].format(err=f"File not found: {target_script}"))
        return False

    print(t["checking"].format(os_name=os_name))

    try:
        if is_autostart_enabled(target_script, silent_win=silent_win):
            print(t["already_ok"])
            return True
    except RuntimeError:
        print(t["unsupported"].format(os_name=os_name))
        return False

    print(t["missing"])
    print(t["target_info"].format(target=target_script))

    answer = input(t["prompt"]).strip().lower()
    if answer not in t["yes_answers"]:
        print(t["cancelled"])
        return False

    try:
        enable_autostart(target_script, silent_win=silent_win)
        print(t["success"])
        return True
    except Exception as exc:
        print(t["error"].format(err=exc))
        return False


if __name__ == "__main__":
    selected_lang = sys.argv[1] if len(sys.argv) > 1 else "pl"
    target_file = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_TARGET
    setup_autostart(target_filename=target_file, lang=selected_lang, silent_win=True)