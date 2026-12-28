#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Główny moduł startowy / Main Entry Launcher: login.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import importlib.util
import json
import os
from pathlib import Path
import secrets
import subprocess # nosec B404
import sys
from types import ModuleType
from typing import Optional

from version_data import SYSTEM_NAME

os.environ["SAKS_SESSION_KEY"] = secrets.token_hex(16)
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"
SETUP_PATH = BASE_DIR / "setup.py"
ENV_CHECK_PATH = BASE_DIR / "tools" / "env_check.py"
PIP_CHECK_TIMEOUT_SEC = 8


def uruchom_jezyk(plik_skryptu: str) -> None:
    # (PL) Przekazujemy środowisko z ustawionym już kluczem do procesu potomnego
    # (EN) We pass the environment with the key for the child process already set
    subprocess.Popen([sys.executable, plik_skryptu], env=os.environ.copy()) # nosec B603


def prompt_and_launch_setup(reason_pl: str, reason_en: str) -> None:
    """
    (PL) Informuje o konieczności konfiguracji i uruchamia setup.py po potwierdzeniu.
    (EN) It informs about the need for configuration and runs setup.py after confirmation.
    """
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
            subprocess.run([sys.executable, str(SETUP_PATH)], check=False) # nosec B603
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
    """
    (PL) Odczytuje wybrany język systemu z pliku konfiguracyjnego.
    (EN) It reads the selected system language from the configuration file.
    """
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


def _load_env_check() -> Optional[ModuleType]:
    """
    (PL) Ładuje moduł narzedzia/env_check.py bez modyfikacji sys.path.
    (EN) Loads narzedzia/env_check.py without modifying sys.path.
    """
    if not ENV_CHECK_PATH.is_file():
        print(f"[{SYSTEM_NAME}] Brak pliku / File not found: {ENV_CHECK_PATH}")
        return None

    module_name = "_saks_env_check"
    spec = importlib.util.spec_from_file_location(module_name, str(ENV_CHECK_PATH))
    if spec is None or spec.loader is None:
        print(
            f"[{SYSTEM_NAME}] Nie udało się utworzyć specyfikacji modułu / "
            f"Failed to create module spec."
        )
        return None

    module = importlib.util.module_from_spec(spec)
    # (PL) Rejestracja w sys.modules jest wymagana dla @dataclass z postponed annotations
    # (EN) Registration in sys.modules is required for @dataclass with postponed annotations
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as err:
        sys.modules.pop(module_name, None)
        print(
            f"[{SYSTEM_NAME}] Błąd ładowania env_check.py / "
            f"Failed to load env_check.py: {err}"
        )
        return None
    return module


def detect_outdated_pip(lang: str) -> Optional[tuple[str, str]]:
    """
    (PL) Zwraca krotkę (obecna_wersja, najnowsza_wersja), gdy dostępna jest aktualizacja pip.
         Przy braku sieci, błędzie modułu lub ograniczeniu PEP 668 zwraca None.
    (EN) Returns (current_version, latest_version) when a pip update is available.
         Returns None when offline, on module error, or under PEP 668 restrictions.
    """
    env_mod = _load_env_check()
    if env_mod is None:
        return None

    try:
        report = env_mod.check_environment()
        if not report.pip_version:
            print(
                f"[{SYSTEM_NAME}] Nie wykryto pip / pip not detected "
                f"(interpreter: {report.python_executable})"
            )
            return None

        if not report.can_upgrade_pip:
            print(
                f"[{SYSTEM_NAME}] Pominięto aktualizację pip / pip upgrade skipped "
                f"(Python: {report.python_version}, PEP 668: {report.pep668_blocked}, "
                f"supports_latest_pip: {report.python_supports_latest_pip})"
            )
            return None

        if lang == "pl":
            print(f"[{SYSTEM_NAME}] Sprawdzanie aktualności pakietu pip...")
        else:
            print(f"[{SYSTEM_NAME}] Checking pip version...")

        latest, req_py, err = env_mod.fetch_latest_pip_version(
            timeout=PIP_CHECK_TIMEOUT_SEC
        )
        if err or not latest:
            print(f"[{SYSTEM_NAME}] Błąd sprawdzania PyPI / PyPI check failed: {err}")
            return None

        if not env_mod._is_requires_python_satisfied(report.python_tuple, req_py):
            print(
                f"[{SYSTEM_NAME}] Najnowszy pip ({latest}) wymaga Pythona ({req_py}), "
                f"aktywny: {report.python_version} / "
                f"Latest pip ({latest}) requires Python ({req_py}), "
                f"active: {report.python_version}"
            )
            return None

        cmp_val = env_mod._compare_versions(report.pip_version, latest)
        if cmp_val < 0:
            return report.pip_version, latest

        print(
            f"[{SYSTEM_NAME}] pip jest aktualny / pip is up to date "
            f"({report.pip_version}, PyPI: {latest}, interpreter: {report.python_executable})"
        )
    except Exception as err:
        print(f"[{SYSTEM_NAME}] Błąd diagnostyki pip / pip diagnostic error: {err}")
        return None

    return None


def main() -> None:
    try:
        lang = resolve_language()

        outdated_pip = detect_outdated_pip(lang)
        if outdated_pip is not None:
            current_pip, latest_pip = outdated_pip
            if lang == "pl":
                print(
                    f"\n[{SYSTEM_NAME}] Wykryto nieaktualną wersję pakietu pip "
                    f"({current_pip} -> {latest_pip}). Uruchamianie modułu env_check.py..."
                )
            else:
                print(
                    f"\n[{SYSTEM_NAME}] Outdated pip version detected "
                    f"({current_pip} -> {latest_pip}). Launching env_check.py..."
                )

            child_env = os.environ.copy()
            child_env["SAKS_LANG"] = lang
            result = subprocess.run(
                [sys.executable, str(ENV_CHECK_PATH), lang],
                env=child_env,
                check=False,
            ) # nosec B603
            sys.exit(result.returncode)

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

        subprocess.run([sys.executable, str(target_script), *sys.argv[1:]], check=False) # nosec B603

    except (KeyboardInterrupt, EOFError):
        print(f"\n[{SYSTEM_NAME}] Przerwano działanie / Execution interrupted.")
        sys.exit(1)
    except OSError as err:
        print(f"\n[{SYSTEM_NAME}] Błąd uruchamiania modułu / Module launch error: {err}")
        input("\nNaciśnij ENTER, aby zakończyć / Press ENTER to exit: ")
        sys.exit(1)


if __name__ == "__main__":
    main()