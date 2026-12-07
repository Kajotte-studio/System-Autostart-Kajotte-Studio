#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł konfiguracyjny / Configuration Module: setup.py
Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
"""

from datetime import datetime
import getpass
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

# Próba bezpośredniego importu z pakietu kajotte-studio-tools
try:
    from kajotte_tools import Colors, Tokens
except ImportError:
    Colors, Tokens = None, None

SYSTEM_NAME = "SAKS Beta"
SETUP_VERSION = "setup 1.0.0"
COPYRIGHT_YEARS = "2020"
SITE_URL = "kajotte-studio.com"

BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "data" / "config"
LOGIN_DATA_DIR = BASE_DIR / "data" / "login"
CONFIG_PATH = CONFIG_DIR / "saks_config.json"
STATS_PATH = LOGIN_DATA_DIR / "session_stats.json"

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
    },
}

def colorize(text: str, color_attr: str) -> str:
    """Formatuje tekst z wykorzystaniem kajotte_tools (Colors)."""
    if Colors is None:
        return text
    code = getattr(Colors, color_attr, "")
    reset = getattr(Colors, "RESET", getattr(Tokens, "RESET", ""))
    if not code:
        return text
    return f"{code}{text}{reset}"

def enable_ansi_colors() -> None:
    """Włącza obsługę sekwencji ANSI w konsoli Windows."""
    if os.name == "nt":
        os.system("")

def clear_terminal() -> None:
    """Czyści okno terminala niezależnie od systemu operacyjnego."""
    try:
        os.system("cls" if os.name == "nt" else "clear") # nosec B605
    except OSError:
        print("\n" * 40)

def is_yes(answer: str, lang: str) -> bool:
    """Sprawdza odpowiedź potwierdzającą w wybranym języku."""
    normalized = answer.strip().lower()
    if lang == "pl":
        return normalized in {"t", "tak", "y", "yes"}
    return normalized in {"y", "yes"}

def select_language() -> str:
    """Pozwala wybrać język konfiguratora i systemu (PL / EN)."""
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
    """Weryfikuje obecność pakietu kajotte-studio-tools i opcjonalnie go instaluje."""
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
        )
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
    """Tworzy wymaganą strukturę katalogów SAKS Beta."""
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
    """Bezpiecznie pobiera hasło w terminalu z obsługą środowisk bez pełnego TTY."""
    try:
        return getpass.getpass(prompt_text)
    except (EOFError, OSError):
        return input(prompt_text)

def prompt_credentials(lang: str) -> tuple[str, str]:
    """Pobiera i waliduje nazwę użytkownika oraz hasło."""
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
    """Tworzy losową sól i skrót PBKDF2-HMAC-SHA256 zgodny z login_pl.py i login_en.py."""
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100_000)
    return salt.hex(), derived.hex()

def save_configuration(lang: str, username: str, password: str) -> bool:
    """Zapisuje plik konfiguracyjny saks_config.json oraz inicjuje statystyki sesji."""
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

def launch_login_module(lang: str) -> None:
    """Uruchamia login_pl.py lub login_en.py na życzenie użytkownika."""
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
        subprocess.run([sys.executable, str(target_script)], check=False)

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
                launch_login_module(lang)
                return

        if not create_directories(lang):
            input(t["exit_prompt"])
            sys.exit(1)

        username, password = prompt_credentials(lang)

        if not save_configuration(lang, username, password):
            input(t["exit_prompt"])
            sys.exit(1)

        launch_login_module(lang)

    except (KeyboardInterrupt, EOFError):
        print(TEXTS[lang]["interrupted"])
        input(TEXTS[lang]["exit_prompt"])
        sys.exit(1)

if __name__ == "__main__":
    main()
