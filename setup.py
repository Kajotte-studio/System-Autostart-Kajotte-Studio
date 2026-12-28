#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł konfiguracyjny / Configuration Module: setup.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from datetime import datetime
import getpass
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import plistlib
import secrets
import shlex
import shutil
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

from version_data import SYSTEM_NAME, SETUP_VERSION, COPYRIGHT_YEARS, SITE_URL
from system_autostart import setup_autostart
from desktop_shortcut import create_desktop_shortcut

# (PL) Próba bezpośredniego importu z pakietu kajotte-studio-tools
# (EN) Attempt to directly import from the kajotte-studio-tools package
try:
    from kajotte_tools import Colors, Tokens
except ImportError:
    Colors, Tokens = None, None

# (PL) Opcjonalny import modułu konfiguracji klucza USB (GPLv3)
# (EN) Optional import of the USB key configuration module (GPLv3)
try:
    from usb_key_setup import (
        KEY_FILENAME,
        _set_windows_hidden,
        diagnose_write_error,
        get_candidate_drive_info,
        hash_token,
        load_config,
        save_config,
    )
    USB_SETUP_AVAILABLE = True
except ImportError:
    USB_SETUP_AVAILABLE = False


BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "data" / "config"
LOGIN_DATA_DIR = BASE_DIR / "data" / "login"
CONFIG_PATH = CONFIG_DIR / "saks_config.json"
STATS_PATH = LOGIN_DATA_DIR / "session_stats.json"

GUARD_SCRIPT_PATH = BASE_DIR / "usb_key_guard.py"
USB_AUTOSTART_NAME = "SAKS_USB_Key_Guard"
LINUX_USB_DESKTOP_FILE = Path.home() / ".config" / "autostart" / "saks-usb-guard.desktop"
MAC_USB_PLIST_FILE = Path.home() / "Library" / "LaunchAgents" / "com.kajotte.saks.usbguard.plist"

RESERVED_USERNAMES = {"??", "reset"}

TEXTS = {
    "pl": {
        "header": f"{SYSTEM_NAME} — Konfigurator systemu ({SETUP_VERSION})",
        "dep_missing": f"[{SYSTEM_NAME} {SETUP_VERSION}] Wymagany pakiet 'kajotte-studio-tools' nie jest zainstalowany.",
        "dep_manual": "Zainstaluj go ręcznie poleceniem: pip install kajotte-studio-tools",
        "dep_ask": "Czy zainstalować pakiet 'kajotte-studio-tools' teraz automatycznie? (t/n): ",
        "dep_installing": "Instalowanie pakietu 'kajotte-studio-tools'...",
        "dep_ok": "[OK] Pakiet 'kajotte-studio-tools' został pomyślnie zainstalowany.",
        "dep_fail": "[BŁĄD] Instalacja nie powiodła się. Zainstaluj pakiet ręcznie.",
        "dep_abort": "Przerwano konfigurację. Zainstaluj wymagany pakiet i uruchom ponownie setup.py.",
        "exists_warn": "[UWAGA] Wykryto istniejący plik konfiguracyjny:",
        "exists_ask": "Czy nadpisać obecną konfigurację i utworzyć nowe konto? (t/n): ",
        "exists_keep": "Zachowano istniejącą konfigurację.",
        "step_dirs": "[1/3] Weryfikacja i tworzenie struktury katalogów...",
        "dirs_ok": "[OK] Struktura katalogów jest gotowa.",
        "dirs_err": "[BŁĄD] Nie można utworzyć katalogów systemowych:",
        "step_account": f"[2/3] Konfiguracja konta administratora {SYSTEM_NAME}:",
        "user_prompt": "Podaj nazwę użytkownika: ",
        "user_empty": "[BŁĄD] Nazwa użytkownika nie może być pusta.",
        "user_short": "[BŁĄD] Nazwa użytkownika musi mieć co najmniej 2 znaki.",
        "user_reserved": "[BŁĄD] Nazwy '??' oraz 'reset' są zarezerwowane przez system.",
        "pass_prompt": "Podaj hasło (znaki są ukryte): ",
        "pass_confirm": "Powtórz hasło: ",
        "pass_empty": "[BŁĄD] Hasło nie może być puste.",
        "pass_mismatch": "[BŁĄD] Podane hasła nie są identyczne. Spróbuj ponownie.",
        "step_save": "[3/3] Zapisywanie konfiguracji systemu...",
        "save_ok": "[OK] Konfiguracja zapisana pomyślnie w:",
        "save_err": "[BŁĄD] Nie udało się zapisać pliku konfiguracyjnego:",
        "launch_ask": "Czy uruchomić teraz panel logowania (login_pl.py)? (t/n): ",
        "launching": "Uruchamianie login_pl.py...",
        "missing_login": "[BŁĄD] Nie znaleziono pliku login_pl.py w katalogu systemu.",
        "interrupted": "\nPrzerwano działanie konfiguratora przez użytkownika.",
        "exit_prompt": "\nNaciśnij ENTER, aby zakończyć działanie programu.",
        "usb_step": "[+] Konfiguracja fizycznego klucza USB (opcjonalnie):",
        "usb_reconfig_ask": "Czy chcesz skonfigurować lub zmienić ustawienia klucza USB? (t/n): ",
        "usb_module_missing": "[UWAGA] Nie znaleziono modułu usb_key_setup.py — pomijam konfigurację klucza USB.",
        "usb_no_format_1": "Formatowanie nośnika NIE jest wymagane — SAKS zapisze tylko mały plik klucza",
        "usb_no_format_2": "i nie usunie ani nie zmieni Twoich pozostałych plików.",
        "usb_opt_none": "1. Używaj SAKS BEZ klucza USB (zalecane na start)",
        "usb_opt_setup": "2. Skonfiguruj pendrive jako fizyczny klucz USB",
        "usb_choice_prompt": "Wybierz opcję (1/2): ",
        "usb_disabled_ok": "[OK] Zapisano: SAKS będzie działać bez klucza USB (strażnik w tle wyłączony).",
        "usb_invalid_choice": "[BŁĄD] Nieprawidłowy wybór. Pomijam konfigurację klucza USB.",
        "usb_insert_prompt": "Podłącz pendrive, który ma pełnić rolę klucza, i naciśnij ENTER...",
        "usb_no_drives": "[UWAGA] Nie wykryto żadnych zewnętrznych nośników.",
        "usb_no_drives_hint": "Jeśli pendrive jest nowy (niesformatowany), sformatuj go ręcznie w systemie (np. exFAT lub FAT32) i uruchom setup.py ponownie.",
        "usb_detected": "Wykryte nośniki:",
        "usb_size_unknown": "rozmiar nieznany",
        "usb_free": "wolne",
        "usb_type_removable": "wymienny",
        "usb_type_fixed": "stały",
        "usb_type_mounted": "zamontowany",
        "usb_type_unknown": "nieznany",
        "usb_drive_prompt": "Wybierz numer nośnika: ",
        "usb_invalid_drive": "[BŁĄD] Nieprawidłowy numer nośnika. Klucz USB nie został aktywowany.",
        "usb_fixed_note": "[UWAGA] Wybrano dysk stały (np. partycję lub zewnętrzny SSD). Istniejące pliki pozostaną nietknięte.",
        "usb_path_is_dir": "[BŁĄD] Docelowa ścieżka jest katalogiem:",
        "usb_exists_overwrite": "Na nośniku istnieje już plik klucza. Czy go nadpisać? (t/n): ",
        "usb_cancelled": "Anulowano konfigurację klucza USB.",
        "usb_key_created": "[OK] Klucz USB został utworzony:",
        "usb_keep_file_hint": "Nie usuwaj tego pliku z pendrive'a (na Windows ma atrybut pliku ukrytego).",
        "usb_guard_missing": "[UWAGA] Nie znaleziono usb_key_guard.py — klucz będzie sprawdzany tylko przy logowaniu (bez strażnika w tle).",
        "usb_guard_ask": "Czy uruchomić niewidocznego strażnika USB w tle (działa poza SAKS Beta)? (t/n): ",
        "usb_guard_action_title": "Wybierz reakcję strażnika po potwierdzonym braku klucza USB:",
        "usb_guard_act_lock": "1. Zablokuj ekran (zalecane — brak utraty niezapisanej pracy)",
        "usb_guard_act_log": "2. Tylko zapisz zdarzenie w pliku usb_key_guard.log",
        "usb_guard_act_shutdown": "3. Wyłącz komputer z opóźnieniem 60 s (anulowanie na Windows: shutdown /a)",
        "usb_guard_action_prompt": "Wybierz akcję (1/2/3, Enter = 1): ",
        "usb_guard_autostart_ok": "[OK] Strażnik USB dodany do autostartu systemu (tryb niewidoczny).",
        "usb_guard_autostart_err": "[UWAGA] Nie udało się dodać strażnika USB do autostartu.",
        "usb_guard_started": "[OK] Strażnik USB uruchomiony w tle.",
        "usb_guard_start_err": "[UWAGA] Nie udało się uruchomić strażnika USB w tle (wystartuje po kolejnym zalogowaniu do systemu).",
        "usb_guard_disabled": "[OK] Strażnik USB w tle nie został włączony (weryfikacja tylko w SAKS Beta).",
        "usb_cfg_err": "[BŁĄD] Nie udało się zapisać konfiguracji klucza USB:",
        "usb_retry_hint": "Konto SAKS zostało zachowane — możesz ponowić konfigurację USB uruchamiając setup.py ponownie.",
        "usb_cleanup_warn": "[UWAGA] Nie udało się usunąć starego wpisu autostartu strażnika USB.",
    },
    "en": {
        "header": f"{SYSTEM_NAME} — System Setup Wizard (setup {SETUP_VERSION})",
        "dep_missing": f"[{SYSTEM_NAME} {SETUP_VERSION}] The required package 'kajotte-studio-tools' is not installed.",
        "dep_manual": "Install it manually using: pip install kajotte-studio-tools",
        "dep_ask": "Do you want to install 'kajotte-studio-tools' automatically now? (y/n): ",
        "dep_installing": "Installing 'kajotte-studio-tools'...",
        "dep_ok": "[OK] Package 'kajotte-studio-tools' installed successfully.",
        "dep_fail": "[ERROR] Automatic installation failed. Please install the package manually.",
        "dep_abort": "Setup aborted. Install the required package and run setup.py again.",
        "exists_warn": "[WARNING] Existing configuration file detected:",
        "exists_ask": "Do you want to overwrite it and create a new account? (y/n): ",
        "exists_keep": "Existing configuration preserved.",
        "step_dirs": "[1/3] Verifying and creating directory structure...",
        "dirs_ok": "[OK] Directory structure is ready.",
        "dirs_err": "[ERROR] Unable to create system directories:",
        "step_account": f"[2/3] {SYSTEM_NAME} user account setup:",
        "user_prompt": "Enter username: ",
        "user_empty": "[ERROR] Username cannot be empty.",
        "user_short": "[ERROR] Username must be at least 2 characters long.",
        "user_reserved": "[ERROR] Usernames '??' and 'reset' are reserved by the system.",
        "pass_prompt": "Enter password (input is hidden): ",
        "pass_confirm": "Confirm password: ",
        "pass_empty": "[ERROR] Password cannot be empty.",
        "pass_mismatch": "[ERROR] Passwords do not match. Please try again.",
        "step_save": "[3/3] Saving system configuration...",
        "save_ok": "[OK] Configuration saved successfully to:",
        "save_err": "[ERROR] Failed to write configuration file:",
        "launch_ask": "Do you want to launch the login panel (login_en.py) now? (y/n): ",
        "launching": "Launching login_en.py...",
        "missing_login": "[ERROR] File login_en.py was not found in the system directory.",
        "interrupted": "\nSetup interrupted by user.",
        "exit_prompt": "\nPress ENTER to exit the program.",
        "usb_step": "[+] Hardware USB key setup (optional):",
        "usb_reconfig_ask": "Do you want to configure or update USB key settings? (y/n): ",
        "usb_module_missing": "[WARNING] Module usb_key_setup.py not found — skipping USB key setup.",
        "usb_no_format_1": "Formatting is NOT required — SAKS only writes a small key file",
        "usb_no_format_2": "and will not delete or modify your existing files.",
        "usb_opt_none": "1. Use SAKS WITHOUT a USB key (recommended to start)",
        "usb_opt_setup": "2. Configure a USB drive as a hardware key",
        "usb_choice_prompt": "Choose option (1/2): ",
        "usb_disabled_ok": "[OK] Saved: SAKS will run without a USB key (background guard disabled).",
        "usb_invalid_choice": "[ERROR] Invalid choice. Skipping USB key setup.",
        "usb_insert_prompt": "Plug in the USB drive to use as a key, then press ENTER...",
        "usb_no_drives": "[WARNING] No external drives detected.",
        "usb_no_drives_hint": "If the USB drive is brand new (unformatted), format it manually in your OS (e.g. exFAT or FAT32) and run setup.py again.",
        "usb_detected": "Detected drives:",
        "usb_size_unknown": "unknown size",
        "usb_free": "free",
        "usb_type_removable": "removable",
        "usb_type_fixed": "fixed",
        "usb_type_mounted": "mounted",
        "usb_type_unknown": "unknown",
        "usb_drive_prompt": "Select drive number: ",
        "usb_invalid_drive": "[ERROR] Invalid drive number. USB key was not enabled.",
        "usb_fixed_note": "[WARNING] Fixed drive selected (e.g. partition or external SSD). Existing files will not be touched.",
        "usb_path_is_dir": "[ERROR] Target path is a directory:",
        "usb_exists_overwrite": "A key file already exists on this drive. Overwrite it? (y/n): ",
        "usb_cancelled": "USB key setup cancelled.",
        "usb_key_created": "[OK] USB key created:",
        "usb_keep_file_hint": "Do not delete this file from the USB drive (marked hidden on Windows).",
        "usb_guard_missing": "[WARNING] usb_key_guard.py not found — key will only be checked on login (no background guard).",
        "usb_guard_ask": "Enable the silent background USB guard (runs outside SAKS Beta)? (y/n): ",
        "usb_guard_action_title": "Choose guard action after confirmed USB key removal:",
        "usb_guard_act_lock": "1. Lock screen (recommended — avoids losing unsaved work)",
        "usb_guard_act_log": "2. Log event only to usb_key_guard.log",
        "usb_guard_act_shutdown": "3. Shut down computer after 60 s delay (cancel on Windows: shutdown /a)",
        "usb_guard_action_prompt": "Choose action (1/2/3, Enter = 1): ",
        "usb_guard_autostart_ok": "[OK] USB guard registered in user autostart (silent mode).",
        "usb_guard_autostart_err": "[WARNING] Failed to register USB guard in user autostart.",
        "usb_guard_started": "[OK] USB guard started in the background.",
        "usb_guard_start_err": "[WARNING] Could not start USB guard now (it will launch at next OS login).",
        "usb_guard_disabled": "[OK] Background USB guard not enabled (verification inside SAKS Beta only).",
        "usb_cfg_err": "[ERROR] Failed to save USB key configuration:",
        "usb_retry_hint": "Your SAKS account was kept — run setup.py again anytime to retry USB setup.",
        "usb_cleanup_warn": "[WARNING] Could not remove previous USB guard autostart entry.",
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

def colorize(text: str, color_attr: str) -> str:
    """
    (PL) Formatuje tekst z wykorzystaniem kajotte_tools (Colors).
    (EN) Formatting text using kajotte_tools (Colors).
    """
    if Colors is None:
        return text
    code = getattr(Colors, color_attr, "")
    reset = getattr(Colors, "RESET", getattr(Tokens, "RESET", ""))
    if not code:
        return text
    return f"{code}{text}{reset}"

def enable_ansi_colors() -> None:
    """
    (PL) Włącza obsługę sekwencji ANSI w konsoli Windows.
    (EN) Enables ANSI sequence support in the Windows console.
    """
    if os.name == "nt":
        os.system("") # nosec B605

def clear_terminal() -> None:
    """
    (PL) Czyści okno terminala niezależnie od systemu operacyjnego.
    (EN) Clears the terminal window regardless of the operating system.
    """
    try:
        os.system("cls" if os.name == "nt" else "clear") # nosec B605
    except OSError:
        print("\n" * 40)

def is_yes(answer: str, lang: str) -> bool:
    """
    (PL) Sprawdza odpowiedź potwierdzającą w wybranym języku.
    (EN) Checks the confirming answer in the selected language.
    """
    normalized = answer.strip().lower()
    if lang == "pl":
        return normalized in {"t", "tak", "y", "yes"}
    return normalized in {"y", "yes"}

def select_language() -> str:
    """
    (PL) Pozwala wybrać język konfiguratora i systemu (PL / EN).
    (EN) Allows you to choose the language of the configurator and system (PL / EN).
    """
    sep = "=" * 72
    print(colorize(sep, "CYAN"))
    print(colorize(f"  {SYSTEM_NAME} — Kajotte Studio ({COPYRIGHT_YEARS}) | {SITE_URL}", "GREEN"))
    print(f"  OS: {platform.system()} {platform.release()} | Python: {platform.python_version()}")
    print(colorize(sep, "CYAN"))
    print("\n  Wybierz język / Select language:")
    print("    Polski (PL)")
    print("    English (EN)\n")

    while True:
        choice = input("  ==> ").strip().lower()
        if choice in {"1", "pl", "polski"}:
            return "pl"
        if choice in {"2", "en", "english"}:
            return "en"
        print("  Wpisz 1 (PL) lub 2 (EN) / Enter 1 (PL) or 2 (EN).")

def ensure_kajotte_tools(lang: str) -> bool:
    """
    (PL) Weryfikuje obecność pakietu kajotte-studio-tools i opcjonalnie go instaluje.
    (EN) It checks for the presence of the kajotte-studio-tools package and optionally installs it.
    """
    global Colors, Tokens
    t = TEXTS[lang]

    if Colors is not None and Tokens is not None:
        return True

    try:
        module = importlib.import_module("kajotte_tools")
        Colors = getattr(module, "Colors", None)
        Tokens = getattr(module, "Tokens", None)
        return True
    except ImportError:
        pass

    print(colorize(f"\n  {t['dep_missing']}", "RED"))
    print(f"  {t['dep_manual']}\n")
    choice = input(f"  {t['dep_ask']}")

    if not is_yes(choice, lang):
        print(colorize(f"\n  {t['dep_abort']}", "YELLOW"))
        return False

    print(colorize(f"\n  {t['dep_installing']}\n", "CYAN"))
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "kajotte-studio-tools"],
            check=False,
        ) # nosec B603
    except OSError:
        print(colorize(f"\n  {t['dep_fail']}", "RED"))
        return False

    if result.returncode != 0:
        print(colorize(f"\n  {t['dep_fail']}", "RED"))
        return False

    try:
        importlib.invalidate_caches()
        module = importlib.import_module("kajotte_tools")
        Colors = getattr(module, "Colors", None)
        Tokens = getattr(module, "Tokens", None)
        print(colorize(f"\n  {t['dep_ok']}\n", "GREEN"))
        return True
    except ImportError:
        print(colorize(f"\n  {t['dep_fail']}", "RED"))
        return False

def create_directories(lang: str) -> bool:
    """
    (PL) Tworzy wymaganą strukturę katalogów SAKS Beta.
    (EN) Creates the required SAKS Beta directory structure.
    """
    t = TEXTS[lang]
    print(colorize(f"\n  {t['step_dirs']}", "CYAN"))
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        LOGIN_DATA_DIR.mkdir(parents=True, exist_ok=True)
        print(colorize(f"  {t['dirs_ok']}", "GREEN"))
        return True
    except (PermissionError, OSError) as err:
        print(colorize(f"  {t['dirs_err']} {err}", "RED"))
        return False

def prompt_hidden_password(prompt_text: str) -> str:
    """
    (PL) Bezpiecznie pobiera hasło w terminalu z obsługą środowisk bez pełnego TTY.
    (EN) Safely retrieves a password in the terminal, supporting environments without a full TTY.
    """
    try:
        return getpass.getpass(prompt_text)
    except (EOFError, OSError):
        return input(prompt_text)

def prompt_credentials(lang: str) -> tuple[str, str]:
    """
    (PL) Pobiera i waliduje nazwę użytkownika oraz hasło.
    (EN) It fetches and validates the username and password.
    """
    t = TEXTS[lang]
    print(colorize(f"\n  {t['step_account']}", "CYAN"))

    while True:
        username = input(f"  {t['user_prompt']}").strip()
        if not username:
            print(colorize(f"  {t['user_empty']}", "RED"))
            continue
        if len(username) < 2:
            print(colorize(f"  {t['user_short']}", "RED"))
            continue
        if username.lower() in RESERVED_USERNAMES:
            print(colorize(f"  {t['user_reserved']}", "RED"))
            continue
        break

    while True:
        password = prompt_hidden_password(f"  {t['pass_prompt']}").strip()
        if not password:
            print(colorize(f"  {t['pass_empty']}", "RED"))
            continue
        confirm = prompt_hidden_password(f"  {t['pass_confirm']}").strip()
        if password != confirm:
            print(colorize(f"  {t['pass_mismatch']}", "RED"))
            continue
        break

    return username, password

def hash_password(plain_password: str) -> tuple[str, str]:
    """
    (PL) Tworzy losową sól i skrót PBKDF2-HMAC-SHA256 zgodny z login_pl.py i login_en.py.
    (EN) It generates a random salt and a PBKDF2-HMAC-SHA256 hash compatible with login_pl.py and login_en.py.
    """
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100_000)
    return salt.hex(), derived.hex()

def save_configuration(lang: str, username: str, password: str) -> bool:
    """
    (PL) Zapisuje plik konfiguracyjny saks_config.json oraz inicjuje statystyki sesji.
    (EN) It saves the saks_config.json configuration file and initializes session statistics.
    """
    t = TEXTS[lang]
    print(colorize(f"\n  {t['step_save']}", "CYAN"))

    salt_hex, hash_hex = hash_password(password)
    config_payload = {
        "system": SYSTEM_NAME,
        "version": SETUP_VERSION,
        "language": lang,
        "username": username,
        "salt": salt_hex,
        "password_hash": hash_hex,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "platform": platform.system(),
    }

    try:
        CONFIG_PATH.write_text(json.dumps(config_payload, indent=4, ensure_ascii=False), encoding="utf-8")
        if not STATS_PATH.exists():
            stats_payload = {"total_runs": 0, "last_start": ""}
            STATS_PATH.write_text(json.dumps(stats_payload, indent=4), encoding="utf-8")
        print(colorize(f"  {t['save_ok']} {CONFIG_PATH}", "GREEN"))
        return True
    except (PermissionError, OSError) as err:
        print(colorize(f"  {t['save_err']} {err}", "RED"))
        return False

def _get_silent_python() -> str:
    """
    (PL) Na Windows zwraca pythonw.exe (brak okna konsoli); w przeciwnym razie sys.executable.
    (EN) Returns pythonw.exe on Windows (no console window); otherwise sys.executable.
    """
    exe = Path(sys.executable)
    if platform.system() == "Windows":
        if exe.name.lower() == "python.exe":
            pythonw = exe.with_name("pythonw.exe")
            if pythonw.is_file():
                return str(pythonw)
        found = shutil.which("pythonw")
        if found:
            return found
    return str(exe)

def install_usb_guard_autostart(guard_script: Path) -> bool:
    """
    (PL) Dodaje usb_key_guard.py do autostartu bieżącego użytkownika (tryb niewidoczny, bez admina).
    EN: Registers usb_key_guard.py in current-user autostart (silent, no admin required).
    """
    guard_path = guard_script.resolve()
    if not guard_path.is_file():
        return False

    system = platform.system()
    python_bin = _get_silent_python()

    try:
        if system == "Windows":
            import winreg

            command = f'"{python_bin}" "{guard_path}"'
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                winreg.SetValueEx(key, USB_AUTOSTART_NAME, 0, winreg.REG_SZ, command)
            return True

        if system == "Linux":
            LINUX_USB_DESKTOP_FILE.parent.mkdir(parents=True, exist_ok=True)
            exec_cmd = f"{shlex.quote(python_bin)} {shlex.quote(str(guard_path))}"
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=SAKS USB Key Guard\n"
                "Comment=Background USB key watcher for SAKS Beta\n"
                f"Exec={exec_cmd}\n"
                "Terminal=false\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            LINUX_USB_DESKTOP_FILE.write_text(content, encoding="utf-8")
            return True

        if system == "Darwin":
            MAC_USB_PLIST_FILE.parent.mkdir(parents=True, exist_ok=True)
            plist_data = {
                "Label": "com.kajotte.saks.usbguard",
                "ProgramArguments": [python_bin, str(guard_path)],
                "RunAtLoad": True,
                "KeepAlive": False,
                "WorkingDirectory": str(guard_path.parent),
            }
            MAC_USB_PLIST_FILE.write_bytes(plistlib.dumps(plist_data))
            return True
    except OSError:
        return False

    return False

def uninstall_usb_guard_autostart() -> bool:
    """
    (PL) Usuwa wpis autostartu strażnika USB z bieżącego profilu użytkownika.
    (EN) Removes the USB key guard autostart entry for the current user.
    """
    system = platform.system()
    try:
        if system == "Windows":
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                try:
                    winreg.DeleteValue(key, USB_AUTOSTART_NAME)
                except FileNotFoundError:
                    pass
            return True

        if system == "Linux":
            if LINUX_USB_DESKTOP_FILE.exists():
                LINUX_USB_DESKTOP_FILE.unlink()
            return True

        if system == "Darwin":
            if MAC_USB_PLIST_FILE.exists():
                MAC_USB_PLIST_FILE.unlink()
            return True
    except OSError:
        return False

    return False

def start_usb_guard_background(guard_script: Path) -> bool:
    """
    (PL) Natychmiast uruchamia strażnika w oderwanym procesie w tle (bez blokowania setup.py).
    (EN) Immediately starts the guard as a detached background process without blocking setup.py.
    """
    guard_path = guard_script.resolve()
    if not guard_path.is_file():
        return False

    python_bin = _get_silent_python()
    system = platform.system()

    try:
        if system == "Windows":
            flags = (
                getattr(subprocess, "DETACHED_PROCESS", 0)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                | getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            subprocess.Popen(
                [python_bin, str(guard_path)],
                cwd=str(guard_path.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                close_fds=True,
            ) # nosec B603
        else:
            subprocess.Popen(
                [python_bin, str(guard_path)],
                cwd=str(guard_path.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            ) # nosec B603
        return True
    except OSError:
        return False

def format_drive_size(num_bytes: int | None, lang: str) -> str:
    """
    (PL) Formatuje liczbę bajtów do czytelnego rozmiaru (podstawa 1024).
    (EN) Formats a byte count into a human-readable size string (base 1024).
    """
    if num_bytes is None or num_bytes < 0:
        return TEXTS[lang]["usb_size_unknown"]

    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if value < 1024.0 or unit == "PB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0

    return f"{value:.1f} PB"

def configure_usb_module(lang: str) -> None:
    """
    (PL) Konfiguruje opcjonalny klucz USB oraz niewidocznego strażnika w tle.
         Zawsze dopisuje sekcję 'usb_key' do data/config/saks_config.json bez nadpisywania konta.
    (EN) Configures the optional USB key and silent background guard.
         Always merges the 'usb_key' section into data/config/saks_config.json without overwriting the account.
    """
    t = TEXTS[lang]
    print(colorize(f"\n  {t['usb_step']}", "CYAN"))

    if not USB_SETUP_AVAILABLE:
        print(colorize(f"  {t['usb_module_missing']}", "YELLOW"))
        return

    print(f"  {t['usb_no_format_1']}")
    print(f"  {t['usb_no_format_2']}\n")
    print(f"    {t['usb_opt_none']}")
    print(f"    {t['usb_opt_setup']}\n")

    choice = input(f"  {t['usb_choice_prompt']}").strip()

    if choice == "1":
        config = load_config(CONFIG_PATH)
        config["usb_key"] = {"enabled": False, "guard_enabled": False}
        try:
            save_config(config, CONFIG_PATH)
        except OSError as err:
            print(colorize(f"  {t['usb_cfg_err']} {err}", "RED"))
            return
        if not uninstall_usb_guard_autostart():
            print(colorize(f"  {t['usb_cleanup_warn']}", "YELLOW"))
        print(colorize(f"  {t['usb_disabled_ok']}", "GREEN"))
        return

    if choice != "2":
        print(colorize(f"  {t['usb_invalid_choice']}", "YELLOW"))
        return

    input(f"\n  {t['usb_insert_prompt']}")
    drive_entries = get_candidate_drive_info()

    if not drive_entries:
        print(colorize(f"\n  {t['usb_no_drives']}", "YELLOW"))
        print(f"  {t['usb_no_drives_hint']}")
        print(f"  {t['usb_retry_hint']}")
        return

    type_labels = {
        "removable": t["usb_type_removable"],
        "fixed": t["usb_type_fixed"],
        "mounted": t["usb_type_mounted"],
        "unknown": t["usb_type_unknown"],
    }

    print(colorize(f"\n  {t['usb_detected']}", "CYAN"))
    for idx, entry in enumerate(drive_entries, start=1):
        label = type_labels.get(entry["type_code"], t["usb_type_unknown"])
        total_bytes = entry["total_bytes"]
        if total_bytes is None:
            size_text = t["usb_size_unknown"]
        else:
            free_text = format_drive_size(entry["free_bytes"], lang)
            size_text = f"{format_drive_size(total_bytes, lang)} ({t['usb_free']}: {free_text})"
        print(f"    [{idx}] {entry['path']} — {size_text} [{label}]")

    try:
        selected_idx = int(input(f"\n  {t['usb_drive_prompt']}").strip()) - 1
        if selected_idx < 0:
            raise IndexError
        selected_entry = drive_entries[selected_idx]
    except (ValueError, IndexError):
        print(colorize(f"  {t['usb_invalid_drive']}", "RED"))
        print(f"  {t['usb_retry_hint']}")
        return

    target_root = selected_entry["path"]
    if selected_entry["type_code"] == "fixed":
        print(colorize(f"\n  {t['usb_fixed_note']}", "YELLOW"))

    key_path = target_root / KEY_FILENAME
    try:
        if key_path.is_dir():
            print(colorize(f"  {t['usb_path_is_dir']} {key_path}", "RED"))
            return

        if key_path.exists():
            overwrite_key = input(f"\n  {t['usb_exists_overwrite']}")
            if not is_yes(overwrite_key, lang):
                print(colorize(f"  {t['usb_cancelled']}", "YELLOW"))
                return
            _set_windows_hidden(key_path, hidden=False)
    except OSError as err:
        print(colorize(diagnose_write_error(err, target_root), "RED"))
        print(f"  {t['usb_retry_hint']}")
        return

    token = secrets.token_hex(32)
    try:
        key_path.write_text(token, encoding="utf-8")
        _set_windows_hidden(key_path, hidden=True)
    except OSError as err:
        print(colorize(diagnose_write_error(err, target_root), "RED"))
        print(f"  {t['usb_retry_hint']}")
        return

    print(colorize(f"\n  {t['usb_key_created']} {key_path}", "GREEN"))
    print(f"  {t['usb_keep_file_hint']}")

    guard_enabled = False
    guard_action = "lock"

    if not GUARD_SCRIPT_PATH.is_file():
        print(colorize(f"\n  {t['usb_guard_missing']}", "YELLOW"))
    else:
        ask_guard = input(f"\n  {t['usb_guard_ask']}")
        if is_yes(ask_guard, lang):
            guard_enabled = True
            print(colorize(f"\n  {t['usb_guard_action_title']}", "CYAN"))
            print(f"    {t['usb_guard_act_lock']}")
            print(f"    {t['usb_guard_act_log']}")
            print(f"    {t['usb_guard_act_shutdown']}")
            act_choice = input(f"  {t['usb_guard_action_prompt']}").strip()
            if act_choice == "2":
                guard_action = "log_only"
            elif act_choice == "3":
                guard_action = "shutdown"
            else:
                guard_action = "lock"

    config = load_config(CONFIG_PATH)
    config["usb_key"] = {
        "enabled": True,
        "token_hash": hash_token(token),
        "key_filename": KEY_FILENAME,
        "last_mount": str(target_root),
        "guard_enabled": guard_enabled,
        "guard_action": guard_action,
    }

    try:
        save_config(config, CONFIG_PATH)
    except OSError as err:
        print(colorize(f"  {t['usb_cfg_err']} {err}", "RED"))
        print(f"  {t['usb_retry_hint']}")
        return

    if guard_enabled:
        if install_usb_guard_autostart(GUARD_SCRIPT_PATH):
            print(colorize(f"  {t['usb_guard_autostart_ok']}", "GREEN"))
        else:
            print(colorize(f"  {t['usb_guard_autostart_err']}", "YELLOW"))

        if start_usb_guard_background(GUARD_SCRIPT_PATH):
            print(colorize(f"  {t['usb_guard_started']}", "GREEN"))
        else:
            print(colorize(f"  {t['usb_guard_start_err']}", "YELLOW"))
    else:
        if not uninstall_usb_guard_autostart():
            print(colorize(f"  {t['usb_cleanup_warn']}", "YELLOW"))
        print(colorize(f"  {t['usb_guard_disabled']}", "CYAN"))

def launch_login_module(lang: str) -> None:
    """
    (PL) Uruchamia login_pl.py lub login_en.py na życzenie użytkownika.
    (EN) Runs login_pl.py or login_en.py at the user's request.
    """
    t = TEXTS[lang]
    target_script = BASE_DIR / ("login_pl.py" if lang == "pl" else "login_en.py")

    choice = input(f"\n  {t['launch_ask']}")
    if not is_yes(choice, lang):
        input(t["exit_prompt"])
        return

    if not target_script.exists():
        print(colorize(f"\n  {t['missing_login']}", "RED"))
        input(t["exit_prompt"])
        return

    print(colorize(f"\n  {t['launching']}", "GREEN"))
    try:
        os.execl(sys.executable, sys.executable, str(target_script))
    except OSError:
        subprocess.run([sys.executable, str(target_script)], check=False) # nosec B603

def main() -> None:
    enable_ansi_colors()
    clear_terminal()
    lang = "en"

    try:
        lang = select_language()
        t = TEXTS[lang]

        if not ensure_kajotte_tools(lang):
            input(t["exit_prompt"])
            sys.exit(1)

        clear_terminal()
        sep = "=" * 72
        print(colorize(sep, "CYAN"))
        print(colorize(f"  {t['header']}", "GREEN"))
        print(colorize(sep, "CYAN"))

        if CONFIG_PATH.exists():
            print(colorize(f"\n  {t['exists_warn']} {CONFIG_PATH}", "YELLOW"))
            overwrite = input(f"  {t['exists_ask']}")
            if not is_yes(overwrite, lang):
                print(colorize(f"\n  {t['exists_keep']}", "CYAN"))
                if USB_SETUP_AVAILABLE and is_yes(input(f"\n  {t['usb_reconfig_ask']}"), lang):
                    configure_usb_module(lang)
                setup_autostart(lang=lang)
                create_desktop_shortcut(lang=lang)
                launch_login_module(lang)
                return

        if not create_directories(lang):
            input(t["exit_prompt"])
            sys.exit(1)

        username, password = prompt_credentials(lang)

        if not save_configuration(lang, username, password):
            input(t["exit_prompt"])
            sys.exit(1)

        configure_usb_module(lang)
        setup_autostart(lang=lang)
        create_desktop_shortcut(lang=lang)
        launch_login_module(lang)

    except (KeyboardInterrupt, EOFError):
        print(TEXTS[lang]["interrupted"])
        input(TEXTS[lang]["exit_prompt"])
        sys.exit(1)

if __name__ == "__main__":
    main()