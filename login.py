#!/usr/bin/env python3
"""
SAKS Beta 1.0 - System Autostart Kajotte Studio (GNU GPLv3)
Główny moduł startowy / Main Entry Launcher: login.py
Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
"""

import json
import os
from pathlib import Path
import subprocess
import sys

SYSTEM_NAME = "SAKS Beta 1.0"
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"
SETUP_PATH = BASE_DIR / "setup.py"


def prompt_and_launch_setup(reason_pl: str, reason_en: str) -> None:
    """Informuje o konieczności konfiguracji i uruchamia setup.py po potwierdzeniu."""
    print(f"\n[{SYSTEM_NAME}] {reason_pl}")
    print(f"[{SYSTEM_NAME}] {reason_en}")

    if not SETUP_PATH.is_file():
        print(f"\n[{SYSTEM_NAME}] Nie znaleziono pliku instalatora: setup.py")
        print(f"[{SYSTEM_NAME}] Setup file not found: setup.py")
        input("\nNaciśnij ENTER, aby zakończyć / Press ENTER to exit: ")
        sys.exit(1)

    choice = input(
        "\nCzy uruchomić teraz konfigurator setup.py? (t/n) / "
        "Do you want to launch setup.py now? (y/n): "
    ).strip().lower()

    if choice in {"t", "tak", "y", "yes"}:
        print(f"\n[{SYSTEM_NAME}] Uruchamianie setup.py... / Launching setup.py...\n")
        try:
            subprocess.run([sys.executable, str(SETUP_PATH)], check=False)
            sys.exit(0)
        except OSError as err:
            print(f"\n[{SYSTEM_NAME}] Błąd uruchamiania setup.py / Failed to launch setup.py: {err}")
            input("\nNaciśnij ENTER, aby zakończyć / Press ENTER to exit: ")
            sys.exit(1)

    print("\nKonfiguracja jest wymagana przed uruchomieniem systemu.")
    print("System setup is required before launching the application.")
    input("\nNaciśnij ENTER, aby zakończyć / Press ENTER to exit: ")
    sys.exit(0)


def resolve_language() -> str:
    """Odczytuje wybrany język systemu z pliku konfiguracyjnego."""
    try:
        raw_data = CONFIG_PATH.read_text(encoding="utf-8")
        config = json.loads(raw_data)
    except FileNotFoundError:
        prompt_and_launch_setup(
            "System nie został jeszcze skonfigurowany (brak pliku saks_config.json).",
            "System has not been configured yet (missing saks_config.json).",
        )
    except (PermissionError, OSError, json.JSONDecodeError) as err:
        prompt_and_launch_setup(
            f"Nie udało się odczytać konfiguracji ({err}).",
            f"Failed to read configuration ({err}).",
        )

    lang = str(config.get("language", "")).strip().lower()
    if lang not in {"pl", "en"}:
        prompt_and_launch_setup(
            "Nie wybrano poprawnej wersji językowej (PL/EN).",
            "No valid language version (PL/EN) was selected.",
        )

    return lang


def main() -> None:
    try:
        lang = resolve_language()

        if lang == "pl":
            target_script = BASE_DIR / "login_pl.py"
            if not target_script.is_file():
                print(f"\n[{SYSTEM_NAME}] Nie znaleziono pliku modułu: login_pl.py")
                input("\nNaciśnij ENTER, aby zakończyć działanie programu.")
                sys.exit(1)
        else:
            target_script = BASE_DIR / "login_en.py"
            if not target_script.is_file():
                print(f"\n[{SYSTEM_NAME}] Module file not found: login_en.py")
                input("\nPress ENTER to exit the program.")
                sys.exit(1)

        subprocess.run([sys.executable, str(target_script), *sys.argv[1:]], check=False)

    except (KeyboardInterrupt, EOFError):
        print(f"\n[{SYSTEM_NAME}] Przerwano działanie / Execution interrupted.")
        sys.exit(1)
    except OSError as err:
        print(f"\n[{SYSTEM_NAME}] Błąd uruchamiania modułu / Module launch error: {err}")
        input("\nNaciśnij ENTER, aby zakończyć / Press ENTER to exit: ")
        sys.exit(1)


if __name__ == "__main__":
    main()