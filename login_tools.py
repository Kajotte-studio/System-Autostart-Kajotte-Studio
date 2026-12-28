#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł Narzędzia / Tools Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import hmac
import importlib.util
import json
import os
from pathlib import Path
import platform
import plistlib
import queue
import re
import shutil
import stat
import subprocess # nosec B404
import sys
import threading
import tkinter as tk
from tkinter import messagebox

from version_data import SHORT_NAME, APP_VERSION

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        SHORT_NAME,
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = Path(__file__).resolve().parent / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(_login.parent)) # nosec B603
        else:
            messagebox.showerror(
                SHORT_NAME,
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

BASE_DIR = Path(__file__).resolve().parent
PACKAGE_NAME = "kajotte-studio-tools"

# Import pomocników strażnika USB z usb_key_setup.py (GPLv3)
try:
    from usb_key_setup import (
        AUTOSTART_NAME as GUARD_AUTOSTART_NAME,
        CONFIG_FILE as GUARD_CONFIG_FILE,
        GUARD_LOCK_PATH,
        GUARD_LOG_PATH,
        GUARD_SCRIPT_PATH,
        KEY_FILENAME as GUARD_KEY_FILENAME,
        LINUX_DESKTOP_FILE as GUARD_LINUX_DESKTOP_FILE,
        MAC_PLIST_FILE as GUARD_MAC_PLIST_FILE,
        cleanup_guard_files,
        get_candidate_roots,
        get_guard_wait_timeout,
        hash_token,
        install_guard_autostart,
        load_config as load_guard_config,
        save_config as save_guard_config,
        start_guard_background,
        uninstall_guard_autostart,
    )
    USB_GUARD_HELPERS_AVAILABLE = True
except ImportError:
    GUARD_AUTOSTART_NAME = "SAKS_USB_Key_Guard"
    GUARD_CONFIG_FILE = BASE_DIR / "data" / "config" / "saks_config.json"
    GUARD_LOCK_PATH = BASE_DIR / "data" / "usb_key_guard.lock"
    GUARD_LOG_PATH = BASE_DIR / "data" / "usb_key_guard.json"
    GUARD_SCRIPT_PATH = BASE_DIR / "usb_key_guard.py"
    GUARD_KEY_FILENAME = ".saks_key"
    GUARD_LINUX_DESKTOP_FILE = Path.home() / ".config" / "autostart" / "saks-usb-guard.desktop"
    GUARD_MAC_PLIST_FILE = Path.home() / "Library" / "LaunchAgents" / "com.kajotte.saks.usbguard.plist"
    get_candidate_roots = lambda: []  # type: ignore[assignment]
    hash_token = lambda _token: ""  # type: ignore[assignment]
    USB_GUARD_HELPERS_AVAILABLE = False

_LEGACY_LOG_RE = re.compile(r"^usb_key_guard\.log\.\d+$")

# Stałe wymiary okien / Fixed window dimensions
WINDOW_WIDTH = 660
WINDOW_HEIGHT = 550
INFO_WIDTH = 640
INFO_HEIGHT = 600
GUARD_INFO_WIDTH = 640
GUARD_INFO_HEIGHT = 480

# Paleta kolorów (Obsidian Slate) / Color palette
PALETTE = {
    "bg_main": "#11151c",
    "bg_panel": "#181e29",
    "bg_editor": "#0c0f14",
    "bg_btn": "#202736",
    "bg_btn_hover": "#283246",
    "bg_danger_hover": "#311d26",
    "bg_warn_hover": "#2f281d",
    "border": "#2a3344",
    "accent": "#38bdf8",
    "accent_soft": "#1e3a5f",
    "warn": "#fbbf24",
    "warn_soft": "#3b2f18",
    "danger": "#f87171",
    "danger_soft": "#3f1d24",
    "text_primary": "#e6edf3",
    "text_muted": "#8b949e",
}

TOOLS_PL = [
    ("Usuń rejestr", "remove_autostart.py"),
    ("Dodaj rejestr", "system_autostart.py"),
]

TOOLS_EN = [
    ("Remove register", "remove_autostart.py"),
    ("Add register", "system_autostart.py"),
]

UI_TEXTS = {
    "pl": {
        "title": f"{SHORT_NAME} {APP_VERSION} — Narzędzia systemowe",
        "badge": "NARZĘDZIA",
        "missing_prefix": "Brak modułu",
        "tool_subtitles": {
            "remove_autostart.py": "Usuwa wpis autostartu z systemu",
            "system_autostart.py": f"Konfiguruje autostart {SHORT_NAME} {APP_VERSION}",
        },
        "del_log_label": "Usuń log",
        "del_log_sub": "Czyści plik autostart_log.json",
        "del_log_missing": "Plik autostart_log.json nie istnieje w katalogu głównym.",
        "del_log_confirm": "Czy na pewno usunąć plik autostart_log.json z katalogu głównego?",
        "del_log_ok": "Plik autostart_log.json został usunięty.",
        "del_log_err": "Nie udało się usunąć pliku autostart_log.json",
        "sys_info_label": "Dane systemowe",
        "sys_info_sub": "Statystyki plików i środowisko",
        "sys_info_title": f"{SHORT_NAME} {APP_VERSION} — Dane systemowe",
        "copy_label": "Kopiuj raport",
        "copy_ok": "Raport skopiowany do schowka.",
        "status_yes": "istnieje",
        "status_no": "brak",
        "pkg_installed": "zainstalowany",
        "pkg_missing": "brak",
        "sys_info_body": (
            "Katalog główny:\n{base_dir}\n\n"
            "--- Stan faktyczny (z __pycache__ i .pyc) ---\n"
            "Wszystkie pliki:                 {all_files}\n"
            "Katalogi (razem):                {all_dirs}\n"
            "Rozmiar całkowity:               {all_size} ({all_bytes} B)\n\n"
            "--- Bez __pycache__ i .pyc (robocze) ---\n"
            "Pliki robocze:                   {work_files}\n"
            "  • Moduły Python (.py):         {py_files}\n"
            "  • Dane / config (.json/.txt):  {data_files}\n"
            "  • Grafika (.jpg/.png/.ico):    {image_summary}\n"
            "  • Pozostałe pliki:             {other_files}\n"
            "Katalogi robocze:                {work_dirs}\n"
            "Rozmiar bez .pyc / __pycache__:  {work_size} ({work_bytes} B)\n\n"
            "--- Pamięć podręczna Pythona ---\n"
            "Katalogi __pycache__:            {cache_dirs}\n"
            "Pliki cache (.pyc / inne):       {cache_files} ({cache_size})\n\n"
            "--- Dysk i komponenty ---\n"
            "Dysk ({disk_root}): {disk_free} wolne / {disk_total} łącznie\n"
            "autostart_log.json:              {log_status}\n"
            "Katalog data:                    {data_status}\n"
            "Pakiet tools:                    {pkg_status}\n\n"
            "--- Środowisko ---\n"
            "System operacyjny:               {os_info} ({os_arch})\n"
            "Interpreter Python:              {py_version}\n"
            "Ścieżka Pythona:                 {py_exec}"
        ),
        "reset_label": "Usuń język",
        "reset_sub": "Resetuje folder data i wybór języka",
        "reset_confirm": (
            "Czy na pewno usunąć ustawienia języka (katalog data) "
            "i wrócić do ustawień początkowych?"
        ),
        "delete_error_prefix": "Nie udało się usunąć katalogu data",
        "uninstall_label": "Odinstaluj pakiet",
        "uninstall_sub": f"Usuwa {PACKAGE_NAME} przez pip",
        "uninstall_confirm": (
            f"Czy na pewno odinstalować pakiet '{PACKAGE_NAME}'?\n"
            "Po usunięciu panel logowania zostanie zamknięty."
        ),
        "uninstall_ok": (
            f"Pakiet '{PACKAGE_NAME}' został pomyślnie odinstalowany.\n"
            "Nastąpi zamknięcie programu."
        ),
        "uninstall_err": f"Nie udało się odinstalować pakietu '{PACKAGE_NAME}'",
        "guard_check_label": "Sprawdź strażnika",
        "guard_check_sub": "Stan, autostart i log JSON strażnika",
        "guard_add_label": "Dodaj strażnika",
        "guard_add_sub": "Włącza strażnika USB i dodaje do autostartu",
        "guard_remove_label": "Usuń strażnika",
        "guard_remove_sub": "Usuwa strażnika z autostartu i pliki z data",
        "guard_purge_label": "Wyczyść strażnika",
        "guard_purge_sub": "Wymaga USB — usuwa klucz i wpisy",
        "guard_info_title": f"{SHORT_NAME} {APP_VERSION} — Stan strażnika USB",
        "guard_refresh_label": "Odśwież",
        "guard_helpers_missing": (
            "Brak aktualnego modułu usb_key_setup.py (wymaganego do obsługi strażnika USB)."
        ),
        "guard_script_missing": "Nie znaleziono pliku usb_key_guard.py w katalogu głównym:",
        "guard_no_key": (
            "Nie znaleziono skonfigurowanego klucza USB (token_hash) w data/config/saks_config.json.\n\n"
            "Najpierw skonfiguruj pendrive jako klucz w setup.py (lub usb_key_setup.py), "
            "a dopiero potem dodaj strażnika do autostartu."
        ),
        "guard_add_confirm": (
            "Czy włączyć strażnika USB (akcja: {action}), dodać go do autostartu systemu "
            "i uruchomić w tle?\n\n"
            "Upewnij się, że skonfigurowany pendrive z plikiem .saks_key jest podłączony."
        ),
        "guard_add_ok": (
            "Strażnik USB został włączony, dodany do autostartu i uruchomiony w tle.\n"
            "Akcja przy braku klucza: {action}."
        ),
        "guard_add_partial": "Konfiguracja zapisana, ale wystąpiły ostrzeżenia:\n{details}",
        "guard_add_autostart_err": "• Nie udało się dodać wpisu do autostartu systemu.",
        "guard_add_start_err": "• Nie udało się uruchomić procesu teraz (wystartuje po zalogowaniu do systemu).",
        "guard_cfg_save_err": "Nie udało się zapisać pliku data/config/saks_config.json",
        "guard_remove_confirm": (
            "Czy usunąć strażnika USB z autostartu systemu, zatrzymać proces w tle "
            "oraz usunąć pliki data/usb_key_guard.lock i data/usb_key_guard.json?\n\n"
            "Konfiguracja samego klucza USB (token_hash) zostanie zachowana."
        ),
        "guard_remove_busy": "Usuwanie strażnika już trwa — poczekaj chwilę.",
        "guard_op_busy": "Inna operacja na strażniku już trwa — poczekaj chwilę.",
        "guard_remove_ok": (
            "Strażnik USB został usunięty z autostartu, wyłączony w konfiguracji, "
            "a pliki z katalogu data/ zostały wyczyszczone."
        ),
        "guard_remove_partial": "Część operacji wymaga uwagi:\n{details}",
        "guard_remove_autostart_err": "• Nie udało się usunąć wpisu autostartu z systemu.",
        "guard_remove_files_err": (
            "• Nie udało się usunąć plików data/usb_key_guard.lock / .json "
            "(sprawdź, czy proces zakończył działanie)."
        ),
        "guard_remove_cfg_err": "• Nie udało się zapisać guard_enabled=false w data/config/saks_config.json",
        "guard_purge_none": "  • (brak wykrytych starych plików)",
        "guard_purge_invalid_name": (
            "Nieprawidłowa nazwa pliku klucza (key_filename) w data/config/saks_config.json — "
            "operacja została przerwana ze względów bezpieczeństwa."
        ),
        "guard_purge_missing_usb": (
            "Nie wykryto podłączonego pendrive'a z pasującym plikiem klucza '{filename}'.\n\n"
            "Podłącz skonfigurowany nośnik USB i spróbuj ponownie. "
            "Żadne pliki ani wpisy nie zostały usunięte."
        ),
        "guard_purge_confirm": (
            "Czy całkowicie wyczyścić obecność strażnika USB?\n\n"
            "Zostaną usunięte:\n"
            "• Plik(i) klucza na USB:\n{keys}\n"
            "• Wpis strażnika w autostarcie systemu\n"
            "• data/usb_key_guard.lock, data/usb_key_guard.json (oraz .tmp)\n"
            "• Sekcja \"usb_key\" w data/config/saks_config.json\n"
            "• Dodatkowe / stare pliki:\n{legacy}\n\n"
            "Pliki źródłowe (.py) oraz pozostałe ustawienia SAKS (np. language) zostaną zachowane."
        ),
        "guard_purge_confirm_no_token": (
            "W data/config/saks_config.json brakuje token_hash, więc SAKS nie może zweryfikować "
            "ani bezpiecznie usunąć pliku klucza z pendrive'a.\n\n"
            "Czy usunąć tylko lokalne pozostałości strażnika (autostart, pliki z data/, "
            "sekcję \"usb_key\" w konfiguracji oraz stare pliki):\n{legacy}\n\n"
            "Żaden plik na nośnikach USB nie zostanie dotknięty."
        ),
        "guard_purge_ok_with_usb": (
            "Obecność strażnika USB została całkowicie wyczyszczona.\n\n"
            "Usunięte pliki klucza na USB:\n{keys}\n\n"
            "Wyczyszczono również wpis autostartu, logi/blokady oraz sekcję \"usb_key\" "
            "w data/config/saks_config.json. Pliki źródłowe (.py) i język pozostały bez zmian."
        ),
        "guard_purge_ok_local_only": (
            "Lokalne pozostałości strażnika zostały wyczyszczone (autostart, logi/blokady "
            "oraz sekcja \"usb_key\"). Nośniki USB nie były modyfikowane."
        ),
        "guard_purge_partial": "Pełne czyszczenie zakończyło się z ostrzeżeniami:\n{details}",
        "guard_purge_autostart_err": "• Nie udało się usunąć wpisu autostartu z systemu.",
        "guard_purge_files_err": (
            "• Nie udało się usunąć plików data/usb_key_guard.lock / .json "
            "(sprawdź, czy proces zakończył działanie)."
        ),
        "guard_purge_lock_busy_usb_kept": (
            "• Nie usunięto pliku klucza z USB ani sekcji \"usb_key\", aby nie wywołać "
            "przypadkowej blokady — najpierw zakończ proces pythonw.exe i ponów próbę."
        ),
        "guard_purge_usb_err": "• Nie udało się usunąć pliku klucza {path}: {err}",
        "guard_purge_usb_changed": (
            "• Plik {path} zniknął, został odłączony lub zmienił zawartość przed usunięciem."
        ),
        "guard_purge_legacy_err": "• Nie udało się usunąć pliku {path}: {err}",
        "guard_purge_cfg_err": "• Nie udało się zaktualizować data/config/saks_config.json: {err}",
        "guard_purge_cfg_kept": (
            "• Zachowano token_hash w data/config/saks_config.json (przy wyłączonym strażniku), "
            "aby umożliwić ponowienie czyszczenia po naprawieniu dostępu do USB."
        ),
        "guard_state_enabled": "włączony",
        "guard_state_disabled": "wyłączony",
        "guard_state_configured": "skonfigurowany",
        "guard_state_running": "działa",
        "guard_state_stopped": "zatrzymany",
        "guard_state_unknown": "nie udało się sprawdzić",
        "guard_state_installed": "dodany",
        "guard_state_missing": "brak",
        "guard_state_err": "błąd odczytu",
        "guard_action_names": {
            "lock": "lock (blokada ekranu)",
            "log_only": "log_only (tylko log JSON)",
            "shutdown": "shutdown (wyłączenie)",
        },
        "guard_report_body": (
            "--- Pliki i konfiguracja ---\n"
            "usb_key_guard.py:                {script_status}\n"
            "usb_key_setup.py (helpery):      {helpers_status}\n"
            "saks_config.json:                {config_status}\n"
            "Klucz USB (enabled):             {usb_enabled}\n"
            "Token hash:                      {token_status}\n"
            "Strażnik (guard_enabled):        {guard_enabled}\n"
            "Akcja (guard_action):            {guard_action}\n"
            "Interwał / próg / odliczanie:    {timings}\n\n"
            "--- Autostart i proces ---\n"
            "Wpis autostartu:                 {autostart_status}\n"
            "Cel autostartu:                  {autostart_target}\n"
            "Proces w tle (.lock):            {process_status}\n\n"
            "--- Rejestr JSON i pozostałości ---\n"
            "data/usb_key_guard.json:         {log_status}\n"
            "Ostatni wpis:                    {last_entry}\n"
            "Stare pliki w katalogu głównym:  {legacy_status}\n\n"
            "--- Podsumowanie ---\n"
            "{summary}"
        ),
        "guard_sum_ok_active": "Strażnik jest poprawnie skonfigurowany, dodany do autostartu i działa w tle.",
        "guard_sum_ok_inactive": "Strażnik jest wyłączony i nie znajduje się w autostarcie.",
        "guard_sum_path_mismatch": "UWAGA: Wpis autostartu wskazuje inny katalog niż bieżący — kliknij 'Dodaj strażnika', aby go zaktualizować.",
        "guard_sum_mismatch_on": "UWAGA: Strażnik jest włączony w konfiguracji, ale brakuje wpisu autostartu lub proces nie działa.",
        "guard_sum_mismatch_off": "UWAGA: Wpis autostartu lub proces nadal istnieje mimo wyłączonego strażnika — użyj 'Usuń strażnika'.",
        "guard_sum_no_token": "UWAGA: Brak token_hash klucza USB — skonfiguruj pendrive przez setup.py.",
        "guard_sum_legacy": "UWAGA: W katalogu głównym zostały stare pliki (usb_key_guard.log / .lock) — możesz je usunąć ręcznie.",
        "close_label": "Zamknij",
    },
    "en": {
        "title": f"{SHORT_NAME} {APP_VERSION} — System tools",
        "badge": "TOOLS",
        "missing_prefix": "Missing module",
        "tool_subtitles": {
            "remove_autostart.py": "Removes system autostart entry",
            "system_autostart.py": f"Configures {SHORT_NAME} {APP_VERSION} autostart",
        },
        "del_log_label": "Delete log",
        "del_log_sub": "Removes autostart_log.json file",
        "del_log_missing": "File autostart_log.json does not exist in the root directory.",
        "del_log_confirm": "Are you sure you want to delete autostart_log.json from the root directory?",
        "del_log_ok": "File autostart_log.json has been deleted.",
        "del_log_err": "Failed to delete autostart_log.json",
        "sys_info_label": "System info",
        "sys_info_sub": "File statistics and environment",
        "sys_info_title": f"{SHORT_NAME} {APP_VERSION} — System information",
        "copy_label": "Copy report",
        "copy_ok": "Report copied to clipboard.",
        "status_yes": "present",
        "status_no": "missing",
        "pkg_installed": "installed",
        "pkg_missing": "missing",
        "sys_info_body": (
            "Root directory:\n{base_dir}\n\n"
            "--- Actual state (with __pycache__ & .pyc) ---\n"
            "Total files:                     {all_files}\n"
            "Directories (total):             {all_dirs}\n"
            "Total size:                      {all_size} ({all_bytes} B)\n\n"
            "--- Excluding __pycache__ & .pyc (working) ---\n"
            "Working files:                   {work_files}\n"
            "  • Python modules (.py):        {py_files}\n"
            "  • Data / config (.json/.txt):  {data_files}\n"
            "  • Images (.jpg/.png/.ico):     {image_summary}\n"
            "  • Other files:                 {other_files}\n"
            "Working directories:             {work_dirs}\n"
            "Size without .pyc / __pycache__: {work_size} ({work_bytes} B)\n\n"
            "--- Python cache ---\n"
            "__pycache__ directories:         {cache_dirs}\n"
            "Cache files (.pyc / other):      {cache_files} ({cache_size})\n\n"
            "--- Disk & components ---\n"
            "Disk ({disk_root}): {disk_free} free / {disk_total} total\n"
            "autostart_log.json:              {log_status}\n"
            "data directory:                  {data_status}\n"
            "tools package:                   {pkg_status}\n\n"
            "--- Environment ---\n"
            "Operating system:                {os_info} ({os_arch})\n"
            "Python interpreter:              {py_version}\n"
            "Python path:                     {py_exec}"
        ),
        "reset_label": "Reset language",
        "reset_sub": "Clears data folder and language choice",
        "reset_confirm": (
            "Are you sure you want to delete language settings (data folder) "
            "and return to initial settings?"
        ),
        "delete_error_prefix": "Failed to delete the data folder",
        "uninstall_label": "Uninstall package",
        "uninstall_sub": f"Removes {PACKAGE_NAME} via pip",
        "uninstall_confirm": (
            f"Are you sure you want to uninstall '{PACKAGE_NAME}'?\n"
            "The login panel will close afterward."
        ),
        "uninstall_ok": (
            f"Package '{PACKAGE_NAME}' has been uninstalled.\n"
            "The application will now close."
        ),
        "uninstall_err": f"Failed to uninstall '{PACKAGE_NAME}'",
        "guard_check_label": "Check guard",
        "guard_check_sub": "Status, autostart & JSON log",
        "guard_add_label": "Add guard",
        "guard_add_sub": "Enables USB guard and adds it to autostart",
        "guard_remove_label": "Remove guard",
        "guard_remove_sub": "Removes guard from autostart and data files",
        "guard_purge_label": "Purge guard",
        "guard_purge_sub": "Requires USB — removes key & entries",
        "guard_info_title": f"{SHORT_NAME} {APP_VERSION} — USB guard status",
        "guard_refresh_label": "Refresh",
        "guard_helpers_missing": (
            "Up-to-date usb_key_setup.py module is missing (required to manage the USB guard)."
        ),
        "guard_script_missing": "File usb_key_guard.py was not found in the root directory:",
        "guard_no_key": (
            "No configured USB key (token_hash) found in data/config/saks_config.json.\n\n"
            "Configure a USB drive first via setup.py (or usb_key_setup.py) before adding the guard to autostart."
        ),
        "guard_add_confirm": (
            "Enable the USB guard (action: {action}), register it in user autostart, "
            "and start it in the background?\n\n"
            "Make sure your configured USB drive with .saks_key is plugged in."
        ),
        "guard_add_ok": (
            "USB guard has been enabled, added to autostart, and started in the background.\n"
            "Missing-key action: {action}."
        ),
        "guard_add_partial": "Configuration saved, but warnings occurred:\n{details}",
        "guard_add_autostart_err": "• Failed to register the autostart entry.",
        "guard_add_start_err": "• Could not start the background process now (it will start at next OS login).",
        "guard_cfg_save_err": "Failed to save data/config/saks_config.json",
        "guard_remove_confirm": (
            "Remove the USB guard from user autostart, stop the background process, "
            "and delete data/usb_key_guard.lock and data/usb_key_guard.json?\n\n"
            "Your USB key configuration (token_hash) will be preserved."
        ),
        "guard_remove_busy": "Guard removal is already in progress — please wait.",
        "guard_op_busy": "Another guard operation is already in progress — please wait.",
        "guard_remove_ok": (
            "USB guard has been removed from autostart, disabled in config, "
            "and its files in data/ have been cleaned up."
        ),
        "guard_remove_partial": "Some steps need attention:\n{details}",
        "guard_remove_autostart_err": "• Failed to remove the autostart entry.",
        "guard_remove_files_err": (
            "• Could not delete data/usb_key_guard.lock / .json "
            "(check whether the background process has exited)."
        ),
        "guard_remove_cfg_err": "• Failed to set guard_enabled=false in data/config/saks_config.json",
        "guard_purge_none": "  • (no legacy files detected)",
        "guard_purge_invalid_name": (
            "Invalid key_filename in data/config/saks_config.json — "
            "operation aborted for safety."
        ),
        "guard_purge_missing_usb": (
            "No connected USB drive containing a matching key file '{filename}' was detected.\n\n"
            "Plug in your configured USB drive and try again. "
            "No files or entries have been deleted."
        ),
        "guard_purge_confirm": (
            "Completely remove all traces of the USB guard?\n\n"
            "The following will be deleted:\n"
            "• USB key file(s):\n{keys}\n"
            "• Guard autostart entry\n"
            "• data/usb_key_guard.lock, data/usb_key_guard.json (and .tmp)\n"
            "• \"usb_key\" section in data/config/saks_config.json\n"
            "• Additional / legacy files:\n{legacy}\n\n"
            "Source files (.py) and other SAKS settings (e.g., language) will be preserved."
        ),
        "guard_purge_confirm_no_token": (
            "No token_hash exists in data/config/saks_config.json, so SAKS cannot verify "
            "or safely delete a key file from any USB drive.\n\n"
            "Clean up local guard leftovers only (autostart, data/ files, "
            "\"usb_key\" config section, and legacy files):\n{legacy}\n\n"
            "No files on USB drives will be modified."
        ),
        "guard_purge_ok_with_usb": (
            "All traces of the USB guard have been removed.\n\n"
            "Deleted USB key file(s):\n{keys}\n\n"
            "Autostart entry, logs/locks, and the \"usb_key\" section in "
            "data/config/saks_config.json were cleared. Source files (.py) and language remain intact."
        ),
        "guard_purge_ok_local_only": (
            "Local guard leftovers have been cleared (autostart, logs/locks, "
            "and \"usb_key\" section). No USB drives were modified."
        ),
        "guard_purge_partial": "Full cleanup finished with warnings:\n{details}",
        "guard_purge_autostart_err": "• Failed to remove the autostart entry.",
        "guard_purge_files_err": (
            "• Could not delete data/usb_key_guard.lock / .json "
            "(check whether the background process has exited)."
        ),
        "guard_purge_lock_busy_usb_kept": (
            "• USB key file and \"usb_key\" config were kept to avoid triggering a lock — "
            "terminate the running pythonw.exe process first and retry."
        ),
        "guard_purge_usb_err": "• Failed to delete USB key file {path}: {err}",
        "guard_purge_usb_changed": (
            "• File {path} disappeared, was unplugged, or changed before deletion."
        ),
        "guard_purge_legacy_err": "• Failed to delete file {path}: {err}",
        "guard_purge_cfg_err": "• Failed to update data/config/saks_config.json: {err}",
        "guard_purge_cfg_kept": (
            "• token_hash was kept in data/config/saks_config.json (guard disabled) "
            "so you can retry cleanup once USB access is restored."
        ),
        "guard_state_enabled": "enabled",
        "guard_state_disabled": "disabled",
        "guard_state_configured": "configured",
        "guard_state_running": "running",
        "guard_state_stopped": "stopped",
        "guard_state_unknown": "unable to verify",
        "guard_state_installed": "installed",
        "guard_state_missing": "missing",
        "guard_state_err": "read error",
        "guard_action_names": {
            "lock": "lock (screen lock)",
            "log_only": "log_only (JSON log only)",
            "shutdown": "shutdown (power off)",
        },
        "guard_report_body": (
            "--- Files and configuration ---\n"
            "usb_key_guard.py:                {script_status}\n"
            "usb_key_setup.py (helpers):      {helpers_status}\n"
            "saks_config.json:                {config_status}\n"
            "USB key (enabled):               {usb_enabled}\n"
            "Token hash:                      {token_status}\n"
            "Guard (guard_enabled):           {guard_enabled}\n"
            "Action (guard_action):           {guard_action}\n"
            "Interval / threshold / timer:    {timings}\n\n"
            "--- Autostart and process ---\n"
            "Autostart entry:                 {autostart_status}\n"
            "Autostart target:                {autostart_target}\n"
            "Background process (.lock):      {process_status}\n\n"
            "--- JSON log and leftovers ---\n"
            "data/usb_key_guard.json:         {log_status}\n"
            "Last entry:                      {last_entry}\n"
            "Legacy files in root directory:  {legacy_status}\n\n"
            "--- Summary ---\n"
            "{summary}"
        ),
        "guard_sum_ok_active": "Guard is properly configured, registered in autostart, and running in the background.",
        "guard_sum_ok_inactive": "Guard is disabled and not registered in autostart.",
        "guard_sum_path_mismatch": "WARNING: Autostart points to a different directory — click 'Add guard' to update it.",
        "guard_sum_mismatch_on": "WARNING: Guard is enabled in config, but autostart entry is missing or the process is stopped.",
        "guard_sum_mismatch_off": "WARNING: Autostart entry or process is still active while guard is disabled — use 'Remove guard'.",
        "guard_sum_no_token": "WARNING: Missing USB key token_hash — configure a USB drive via setup.py.",
        "guard_sum_legacy": "WARNING: Legacy files remain in root directory (usb_key_guard.log / .lock) — you can delete them manually.",
        "close_label": "Close",
    },
}


def _format_size(size_bytes: int) -> str:
    """Formatuje rozmiar w bajtach na czytelną jednostkę."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.2f} KB"
    if size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    return f"{size_bytes / (1024 ** 3):.2f} GB"


def _collect_system_stats(t: dict[str, object]) -> dict[str, str | int]:
    """Oblicza statystyki plików (z __pycache__/.pyc oraz bez nich), dysku i środowiska."""
    all_files = 0
    work_files = 0
    py_files = 0
    data_files = 0
    image_files = 0
    other_files = 0

    all_dirs = 0
    work_dirs = 0
    cache_dirs = 0
    cache_files = 0

    all_bytes = 0
    work_bytes = 0
    cache_bytes = 0
    image_bytes = 0

    data_exts = {".json", ".txt", ".ini", ".cfg", ".md"}
    image_exts = {
        ".jpg",
        ".jpeg",
        ".png",
        ".ico",
        ".gif",
        ".bmp",
        ".webp",
        ".svg",
        ".tif",
        ".tiff",
        ".avif",
        ".icns",
    }
    image_ext_counts: dict[str, int] = {}

    for item in BASE_DIR.rglob("*"):
        in_cache_dir = "__pycache__" in item.parts
        if item.is_dir():
            all_dirs += 1
            if in_cache_dir:
                cache_dirs += 1
            else:
                work_dirs += 1
        elif item.is_file():
            all_files += 1
            try:
                size = item.stat().st_size
            except OSError:
                size = 0
            all_bytes += size

            is_pyc = item.suffix.lower() == ".pyc"
            if in_cache_dir or is_pyc:
                cache_files += 1
                cache_bytes += size
            else:
                work_files += 1
                work_bytes += size
                ext = item.suffix.lower()
                if ext == ".py":
                    py_files += 1
                elif ext in data_exts:
                    data_files += 1
                elif ext in image_exts:
                    image_files += 1
                    image_bytes += size
                    image_ext_counts[ext] = image_ext_counts.get(ext, 0) + 1
                else:
                    other_files += 1

    if image_files:
        breakdown = ", ".join(
            f"{ext}: {count}"
            for ext, count in sorted(
                image_ext_counts.items(),
                key=lambda pair: (-pair[1], pair[0]),
            )
        )
        image_summary = f"{image_files} ({_format_size(image_bytes)} — {breakdown})"
    else:
        image_summary = "0"

    try:
        disk = shutil.disk_usage(BASE_DIR)
        disk_free = _format_size(disk.free)
        disk_total = _format_size(disk.total)
    except OSError:
        disk_free = "N/A"
        disk_total = "N/A"

    log_exists = (BASE_DIR / "autostart_log.json").exists()
    data_exists = (BASE_DIR / "data").is_dir()
    try:
        pkg_found = importlib.util.find_spec("kajotte_tools") is not None
    except Exception:
        pkg_found = False

    return {
        "base_dir": str(BASE_DIR),
        "all_files": all_files,
        "work_files": work_files,
        "py_files": py_files,
        "data_files": data_files,
        "image_files": image_files,
        "image_summary": image_summary,
        "other_files": other_files,
        "all_dirs": all_dirs,
        "work_dirs": work_dirs,
        "cache_dirs": cache_dirs,
        "cache_files": cache_files,
        "cache_size": _format_size(cache_bytes),
        "all_bytes": all_bytes,
        "all_size": _format_size(all_bytes),
        "work_bytes": work_bytes,
        "work_size": _format_size(work_bytes),
        "disk_root": BASE_DIR.anchor or str(BASE_DIR),
        "disk_free": disk_free,
        "disk_total": disk_total,
        "log_status": str(t["status_yes"]) if log_exists else str(t["status_no"]),
        "data_status": str(t["status_yes"]) if data_exists else str(t["status_no"]),
        "pkg_status": str(t["pkg_installed"]) if pkg_found else str(t["pkg_missing"]),
        "os_info": f"{platform.system()} {platform.release()}",
        "os_arch": platform.machine(),
        "py_version": platform.python_version(),
        "py_exec": sys.executable,
    }


def _read_guard_config_safe() -> dict:
    """Bezpiecznie wczytuje saks_config.json (z wykorzystaniem helpera lub bezpośrednio)."""
    if USB_GUARD_HELPERS_AVAILABLE:
        return load_guard_config(GUARD_CONFIG_FILE)
    if not GUARD_CONFIG_FILE.is_file():
        return {}
    try:
        data = json.loads(GUARD_CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return {}


def _normalize_guard_settings(usb_cfg: dict) -> dict:
    """Zachowuje istniejącą akcję i czasy strażnika z bezpiecznymi wartościami domyślnymi."""
    action = str(usb_cfg.get("guard_action", "lock")).strip().lower()
    if action not in ("lock", "log_only", "shutdown"):
        action = "lock"

    def _safe_float(key: str, default: float, min_val: float) -> float:
        raw = usb_cfg.get(key, default)
        if isinstance(raw, bool):
            return default
        try:
            return max(min_val, float(raw))
        except (TypeError, ValueError):
            return default

    def _safe_int(key: str, default: int, min_val: int) -> int:
        raw = usb_cfg.get(key, default)
        if isinstance(raw, bool):
            return default
        try:
            return max(min_val, int(raw))
        except (TypeError, ValueError):
            return default

    return {
        "guard_action": action,
        "guard_poll_sec": _safe_float("guard_poll_sec", 5.0, 2.0),
        "guard_miss_threshold": _safe_int("guard_miss_threshold", 3, 1),
        "guard_shutdown_delay_sec": _safe_int("guard_shutdown_delay_sec", 60, 30),
        "guard_relock_sec": _safe_int("guard_relock_sec", 10, 5),
    }


def _validate_key_filename(raw_name: object) -> str | None:
    """Sprawdza, czy nazwa pliku klucza jest bezpieczną pojedynczą nazwą pliku."""
    if (
        not isinstance(raw_name, str)
        or not raw_name
        or raw_name in (".", "..")
        or "/" in raw_name
        or "\\" in raw_name
        or Path(raw_name).name != raw_name
    ):
        return None
    return raw_name


def _verify_single_key_file(candidate: Path, expected_hash: str) -> bool:
    """Weryfikuje pojedynczy plik klucza USB względem skrótu SHA-256."""
    try:
        if candidate.is_symlink() or not candidate.is_file():
            return False
        with candidate.open("r", encoding="utf-8") as fh:
            raw = fh.read(129)
        if len(raw) > 128:
            return False
        token = raw.strip()
        if not token:
            return False
        return hmac.compare_digest(hash_token(token), expected_hash)
    except (OSError, UnicodeDecodeError):
        return False


def _find_matching_usb_keys(expected_hash: str, key_filename: str) -> list[Path]:
    """Zwraca unikalną listę podłączonych plików klucza USB pasujących do token_hash."""
    matches: list[Path] = []
    seen: set[Path] = set()
    for root in get_candidate_roots():
        candidate = root / key_filename
        if _verify_single_key_file(candidate, expected_hash):
            try:
                resolved = candidate.resolve()
            except OSError:
                resolved = candidate
            if resolved not in seen:
                seen.add(resolved)
                matches.append(candidate)
    return matches


def _prepare_file_for_delete(path: Path) -> None:
    """Zdejmuje atrybuty ukrycia i tylko-do-odczytu przed usunięciem pliku."""
    if platform.system() == "Windows":
        try:
            import ctypes

            file_attr_readonly = 0x01
            file_attr_hidden = 0x02
            file_attr_normal = 0x80
            invalid_file_attrs = 0xFFFFFFFF

            kernel32 = ctypes.windll.kernel32
            kernel32.GetFileAttributesW.argtypes = [ctypes.c_wchar_p]
            kernel32.GetFileAttributesW.restype = ctypes.c_uint32
            kernel32.SetFileAttributesW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32]
            kernel32.SetFileAttributesW.restype = ctypes.c_int

            current = kernel32.GetFileAttributesW(str(path))
            if current != invalid_file_attrs:
                new_attr = current & ~(file_attr_hidden | file_attr_readonly)
                if new_attr == 0:
                    new_attr = file_attr_normal
                kernel32.SetFileAttributesW(str(path), new_attr)
        except (AttributeError, OSError):
            pass
    try:
        if not path.is_symlink():
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    except OSError:
        pass


def _find_legacy_guard_files() -> list[Path]:
    """Wyszukuje stare / dodatkowe pliki logów i blokady strażnika w katalogu głównym i data/."""
    found: list[Path] = []
    seen: set[Path] = set()

    def _add_if_present(path: Path) -> None:
        try:
            if path.is_file() or path.is_symlink():
                key = path.resolve(strict=False)
                if key not in seen:
                    seen.add(key)
                    found.append(path)
        except OSError:
            pass

    data_dir = BASE_DIR / "data"
    exact_candidates = (
        BASE_DIR / "usb_key_guard.log",
        BASE_DIR / "usb_key_guard.lock",
        BASE_DIR / "usb_key_guard.json",
        BASE_DIR / "usb_key_guard.json.tmp",
        data_dir / "usb_key_guard.log",
    )
    for candidate in exact_candidates:
        _add_if_present(candidate)

    for folder in (BASE_DIR, data_dir):
        try:
            if folder.is_dir():
                for child in folder.iterdir():
                    if _LEGACY_LOG_RE.match(child.name):
                        _add_if_present(child)
        except OSError:
            pass

    return found


def _get_guard_autostart_info() -> tuple[str, str]:
    """Zwraca (stan, cel): stan ∈ {'installed', 'missing', 'error'}."""
    system = platform.system()
    try:
        if system == "Windows":
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
                try:
                    value, _regtype = winreg.QueryValueEx(key, GUARD_AUTOSTART_NAME)
                    return "installed", str(value)
                except FileNotFoundError:
                    return "missing", ""

        if system == "Linux":
            if not GUARD_LINUX_DESKTOP_FILE.is_file():
                return "missing", ""
            exec_line = str(GUARD_LINUX_DESKTOP_FILE)
            for line in GUARD_LINUX_DESKTOP_FILE.read_text(encoding="utf-8").splitlines():
                if line.startswith("Exec="):
                    exec_line = line[5:].strip()
                    break
            return "installed", exec_line

        if system == "Darwin":
            if not GUARD_MAC_PLIST_FILE.is_file():
                return "missing", ""
            data = plistlib.loads(GUARD_MAC_PLIST_FILE.read_bytes())
            args = data.get("ProgramArguments", []) if isinstance(data, dict) else []
            target = " ".join(str(a) for a in args) if args else str(GUARD_MAC_PLIST_FILE)
            return "installed", target
    except (OSError, ValueError, UnicodeDecodeError):
        return "error", ""

    return "missing", ""


def _autostart_matches_current_dir(entry_value: str) -> bool:
    """Sprawdza, czy wpis autostartu wskazuje na bieżący plik usb_key_guard.py."""
    if not entry_value:
        return False
    expected = str(GUARD_SCRIPT_PATH.resolve())
    if platform.system() == "Windows":
        return os.path.normcase(expected) in os.path.normcase(entry_value)
    unescaped = (
        entry_value.replace("%%", "%")
        .replace('\\"', '"')
        .replace("\\\\", "\\")
    )
    return expected in entry_value or expected in unescaped


def _check_guard_process(lock_path: Path) -> tuple[bool | None, str | None]:
    """
    Sprawdza, czy usb_key_guard.py aktualnie trzyma blokadę pliku .lock.
    Zwraca (stan, pid): True=działa, False=zatrzymany, None=nie udało się sprawdzić.
    """
    if not lock_path.is_file():
        return False, None

    try:
        fh = open(lock_path, "r+", encoding="utf-8")
    except FileNotFoundError:
        return False, None
    except OSError:
        return None, None

    with fh:
        try:
            fh.seek(0)
            if platform.system() == "Windows":
                import msvcrt

                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                return False, None

            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            return False, None
        except OSError:
            pid_text: str | None = None
            if platform.system() != "Windows":
                try:
                    fh.seek(0)
                    raw_pid = fh.read(32).strip()
                    if raw_pid.isdigit():
                        pid_text = raw_pid
                except OSError:
                    pid_text = None
            return True, pid_text


def _collect_guard_report(t: dict[str, object]) -> str:
    """Buduje tekstowy raport diagnostyczny stanu strażnika USB."""
    script_ok = GUARD_SCRIPT_PATH.is_file()
    cfg_exists = GUARD_CONFIG_FILE.is_file()
    config = _read_guard_config_safe()
    usb_cfg = config.get("usb_key") if isinstance(config.get("usb_key"), dict) else {}

    usb_enabled = bool(usb_cfg.get("enabled", False))
    token_hash = usb_cfg.get("token_hash", "")
    token_ok = isinstance(token_hash, str) and bool(token_hash.strip())
    guard_enabled = bool(usb_cfg.get("guard_enabled", False))
    settings = _normalize_guard_settings(usb_cfg)
    action_code = str(settings["guard_action"])
    action_names: dict[str, str] = t["guard_action_names"]  # type: ignore[assignment]
    action_label = action_names.get(action_code, action_code)
    timings_text = (
        f"{settings['guard_poll_sec']:.1f} s / "
        f"{settings['guard_miss_threshold']} / "
        f"{settings['guard_relock_sec']} s"
    )

    autostart_state, autostart_target = _get_guard_autostart_info()
    autostart_map = {
        "installed": str(t["guard_state_installed"]),
        "missing": str(t["guard_state_missing"]),
        "error": str(t["guard_state_err"]),
    }
    autostart_status = autostart_map.get(autostart_state, str(t["guard_state_missing"]))
    path_matches = (
        _autostart_matches_current_dir(autostart_target)
        if autostart_state == "installed"
        else True
    )

    running, pid = _check_guard_process(GUARD_LOCK_PATH)
    if running is True:
        process_status = f"{t['guard_state_running']} (PID: {pid})" if pid else str(t["guard_state_running"])
    elif running is False:
        process_status = str(t["guard_state_stopped"])
    else:
        process_status = str(t["guard_state_unknown"])

    log_status = str(t["status_no"])
    last_entry = "-"
    if GUARD_LOG_PATH.is_file():
        try:
            log_data = json.loads(GUARD_LOG_PATH.read_text(encoding="utf-8"))
            entries = log_data.get("entries", []) if isinstance(log_data, dict) else []
            if isinstance(entries, list):
                size_str = _format_size(GUARD_LOG_PATH.stat().st_size)
                log_status = f"{t['status_yes']} ({len(entries)} / {size_str})"
                if entries and isinstance(entries[-1], dict):
                    le = entries[-1]
                    last_entry = (
                        f"{le.get('timestamp', '?')} "
                        f"[{le.get('level', '?')}] {le.get('message', '')}"
                    )
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            log_status = f"{t['status_yes']} ({t['guard_state_err']})"

    legacy_found = _find_legacy_guard_files()
    legacy_labels: list[str] = []
    for item in legacy_found:
        try:
            legacy_labels.append(str(item.relative_to(BASE_DIR)))
        except ValueError:
            legacy_labels.append(item.name)
    legacy_status = ", ".join(legacy_labels) if legacy_labels else str(t["status_no"])

    summary_lines: list[str] = []
    if autostart_state == "installed" and not path_matches:
        summary_lines.append(str(t["guard_sum_path_mismatch"]))
    if guard_enabled and not token_ok:
        summary_lines.append(str(t["guard_sum_no_token"]))
    if guard_enabled and usb_enabled:
        if autostart_state == "installed" and path_matches and running is True:
            summary_lines.append(str(t["guard_sum_ok_active"]))
        elif autostart_state != "installed" or running is False:
            summary_lines.append(str(t["guard_sum_mismatch_on"]))
    else:
        if autostart_state == "installed" or running is True:
            summary_lines.append(str(t["guard_sum_mismatch_off"]))
        else:
            summary_lines.append(str(t["guard_sum_ok_inactive"]))
    if legacy_found:
        summary_lines.append(str(t["guard_sum_legacy"]))

    return str(t["guard_report_body"]).format(
        script_status=str(t["status_yes"]) if script_ok else str(t["status_no"]),
        helpers_status=str(t["status_yes"]) if USB_GUARD_HELPERS_AVAILABLE else str(t["status_no"]),
        config_status=str(t["status_yes"]) if cfg_exists else str(t["status_no"]),
        usb_enabled=str(t["guard_state_enabled"]) if usb_enabled else str(t["guard_state_disabled"]),
        token_status=str(t["guard_state_configured"]) if token_ok else str(t["status_no"]),
        guard_enabled=str(t["guard_state_enabled"]) if guard_enabled else str(t["guard_state_disabled"]),
        guard_action=action_label,
        timings=timings_text,
        autostart_status=autostart_status,
        autostart_target=autostart_target or "-",
        process_status=process_status,
        log_status=log_status,
        last_entry=last_entry,
        legacy_status=legacy_status,
        summary="\n".join(summary_lines),
    )


def _center_window(
    win: tk.Toplevel, parent: tk.Misc, width: int, height: int
) -> None:
    """Ustawia stały rozmiar okna i centruje je względem okna nadrzędnego lub ekranu."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()

    if parent.winfo_ismapped():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        pos_x = px + (pw - width) // 2
        pos_y = py + (ph - height) // 2
    else:
        pos_x = (screen_w - width) // 2
        pos_y = (screen_h - height) // 2

    pos_x = max(0, min(pos_x, screen_w - width))
    pos_y = max(0, min(pos_y, screen_h - height))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _is_descendant(widget: tk.Misc | None, ancestor: tk.Misc | None) -> bool:
    """Sprawdza, czy dany widżet znajduje się wewnątrz wskazanego kontenera."""
    if ancestor is None:
        return False
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = getattr(current, "master", None)
    return False


def _create_action_button(
    parent_frame: tk.Misc, text: str, command: object, primary: bool = False
) -> tk.Button:
    """Tworzy stylizowany przycisk dolnego paska akcji."""
    base_bg = PALETTE["accent_soft"] if primary else PALETTE["bg_btn"]
    hover_bg = "#254975" if primary else PALETTE["bg_btn_hover"]
    fg_color = PALETTE["accent"] if primary else PALETTE["text_primary"]
    border_color = PALETTE["accent"] if primary else PALETTE["border"]

    btn = tk.Button(
        parent_frame,
        text=text,
        width=18,
        font=("Segoe UI", 9, "bold"),
        bg=base_bg,
        fg=fg_color,
        activebackground=hover_bg,
        activeforeground=fg_color,
        relief="flat",
        bd=0,
        pady=7,
        cursor="hand2",
        highlightbackground=border_color,
        highlightthickness=1,
        command=command,
    )
    btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=base_bg))
    return btn


def _launch_tool(
    relative_path: str,
    lang: str,
    parent: tk.Misc,
    missing_prefix: str,
) -> None:
    target = BASE_DIR / relative_path
    if not target.exists():
        messagebox.showerror(
            SHORT_NAME,
            f"{missing_prefix}:\n{target}",
            parent=parent,
        )
        return

    subprocess.Popen(
        [sys.executable, str(target), lang],
        cwd=str(target.parent),
        env=os.environ.copy(),
    ) # nosec B603


def _delete_autostart_log(win: tk.Toplevel, t: dict[str, object]) -> None:
    """Usuwa plik autostart_log.json z katalogu głównego."""
    log_path = BASE_DIR / "autostart_log.json"
    if not log_path.exists():
        messagebox.showinfo(SHORT_NAME, str(t["del_log_missing"]), parent=win)
        return

    if not messagebox.askyesno(SHORT_NAME, str(t["del_log_confirm"]), parent=win):
        return

    try:
        log_path.unlink()
        messagebox.showinfo(SHORT_NAME, str(t["del_log_ok"]), parent=win)
    except OSError as err:
        messagebox.showerror(SHORT_NAME, f"{t['del_log_err']}:\n{err}", parent=win)


def _show_guard_status(win: tk.Toplevel, t: dict[str, object]) -> None:
    """Wyświetla okno diagnostyczne stanu strażnika USB z odświeżaniem i kopiowaniem."""
    current_report = [_collect_guard_report(t)]

    info_win = tk.Toplevel(win)
    info_win.title(str(t["guard_info_title"]))
    info_win.configure(bg=PALETTE["bg_main"])
    info_win.resizable(True, True)
    info_win.minsize(540, 360)
    info_win.transient(win)
    _center_window(info_win, win, GUARD_INFO_WIDTH, GUARD_INFO_HEIGHT)
    info_win.bind("<Escape>", lambda _e: info_win.destroy())

    container = tk.Frame(info_win, bg=PALETTE["bg_main"], padx=18, pady=16)
    container.pack(fill="both", expand=True)

    tk.Label(
        container,
        text=str(t["guard_info_title"]),
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=("Segoe UI", 11, "bold"),
        anchor="w",
    ).pack(fill="x")

    tk.Frame(container, bg=PALETTE["accent"], height=2).pack(fill="x", pady=(8, 12))

    bottom_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    bottom_bar.pack(side="bottom", fill="x", pady=(12, 0))

    btn_wrap = tk.Frame(bottom_bar, bg=PALETTE["bg_main"])
    btn_wrap.pack()

    card = tk.Frame(
        container,
        bg=PALETTE["bg_editor"],
        padx=10,
        pady=8,
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    card.pack(fill="both", expand=True)

    scrollbar = tk.Scrollbar(card, orient="vertical")
    scrollbar.pack(side="right", fill="y")

    text_widget = tk.Text(
        card,
        bg=PALETTE["bg_editor"],
        fg=PALETTE["text_primary"],
        selectbackground=PALETTE["accent_soft"],
        selectforeground=PALETTE["text_primary"],
        insertbackground=PALETTE["accent"],
        font=("Consolas", 9),
        wrap="word",
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=6,
        pady=4,
        yscrollcommand=scrollbar.set,
    )
    text_widget.pack(side="left", fill="both", expand=True)
    scrollbar.configure(command=text_widget.yview)

    def render_report() -> None:
        current_report[0] = _collect_guard_report(t)
        text_widget.configure(state="normal")
        text_widget.delete("1.0", "end")
        text_widget.insert("1.0", current_report[0])
        text_widget.configure(state="disabled")

    def copy_report() -> None:
        info_win.clipboard_clear()
        info_win.clipboard_append(current_report[0])
        info_win.update()
        messagebox.showinfo(SHORT_NAME, str(t["copy_ok"]), parent=info_win)

    _create_action_button(
        btn_wrap, str(t["guard_refresh_label"]), command=render_report, primary=False
    ).pack(side="left", padx=(0, 8))
    _create_action_button(
        btn_wrap, str(t["copy_label"]), command=copy_report, primary=False
    ).pack(side="left", padx=(0, 8))
    _create_action_button(
        btn_wrap, str(t["close_label"]), command=info_win.destroy, primary=True
    ).pack(side="left")

    render_report()
    text_widget.focus_set()


def _add_guard_autostart(
    win: tk.Toplevel,
    t: dict[str, object],
    busy_state: dict[str, bool],
) -> None:
    """Włącza strażnika USB w konfiguracji, dodaje do autostartu i uruchamia w tle."""
    if busy_state.get("guard_op"):
        messagebox.showinfo(SHORT_NAME, str(t["guard_op_busy"]), parent=win)
        return

    if not USB_GUARD_HELPERS_AVAILABLE:
        messagebox.showerror(SHORT_NAME, str(t["guard_helpers_missing"]), parent=win)
        return

    if not GUARD_SCRIPT_PATH.is_file():
        messagebox.showerror(
            SHORT_NAME,
            f"{t['guard_script_missing']}\n{GUARD_SCRIPT_PATH}",
            parent=win,
        )
        return

    config = load_guard_config(GUARD_CONFIG_FILE)
    usb_cfg = config.get("usb_key")
    token_hash = usb_cfg.get("token_hash", "") if isinstance(usb_cfg, dict) else ""
    if not isinstance(usb_cfg, dict) or not isinstance(token_hash, str) or not token_hash.strip():
        messagebox.showwarning(SHORT_NAME, str(t["guard_no_key"]), parent=win)
        return

    settings = _normalize_guard_settings(usb_cfg)
    action_code = str(settings["guard_action"])
    action_names: dict[str, str] = t["guard_action_names"]  # type: ignore[assignment]
    action_label = action_names.get(action_code, action_code)

    if not messagebox.askyesno(
        SHORT_NAME,
        str(t["guard_add_confirm"]).format(action=action_label),
        parent=win,
    ):
        return

    updated_usb = dict(usb_cfg)
    updated_usb["enabled"] = True
    updated_usb["guard_enabled"] = True
    updated_usb.update(settings)
    config["usb_key"] = updated_usb

    try:
        save_guard_config(config, GUARD_CONFIG_FILE)
    except OSError as err:
        messagebox.showerror(SHORT_NAME, f"{t['guard_cfg_save_err']}:\n{err}", parent=win)
        return

    warnings: list[str] = []
    if not install_guard_autostart(GUARD_SCRIPT_PATH):
        warnings.append(str(t["guard_add_autostart_err"]))
    if not start_guard_background(GUARD_SCRIPT_PATH):
        warnings.append(str(t["guard_add_start_err"]))

    if warnings:
        messagebox.showwarning(
            SHORT_NAME,
            str(t["guard_add_partial"]).format(details="\n".join(warnings)),
            parent=win,
        )
    else:
        messagebox.showinfo(
            SHORT_NAME,
            str(t["guard_add_ok"]).format(action=action_label),
            parent=win,
        )


def _remove_guard_autostart(
    win: tk.Toplevel,
    parent: tk.Misc,
    t: dict[str, object],
    busy_state: dict[str, bool],
    after_jobs: dict[str, str | None],
) -> None:
    """Usuwa strażnika USB z autostartu, zatrzymuje go i czyści pliki z katalogu data/."""
    if busy_state.get("guard_op"):
        messagebox.showinfo(SHORT_NAME, str(t["guard_remove_busy"]), parent=win)
        return

    if not USB_GUARD_HELPERS_AVAILABLE:
        messagebox.showerror(SHORT_NAME, str(t["guard_helpers_missing"]), parent=win)
        return

    if not messagebox.askyesno(SHORT_NAME, str(t["guard_remove_confirm"]), parent=win):
        return

    busy_state["guard_op"] = True
    try:
        win.configure(cursor="watch")
    except tk.TclError:
        pass

    config = load_guard_config(GUARD_CONFIG_FILE)
    wait_sec = get_guard_wait_timeout(config)
    warnings: list[str] = []

    if isinstance(config.get("usb_key"), dict):
        config["usb_key"]["guard_enabled"] = False
        try:
            save_guard_config(config, GUARD_CONFIG_FILE)
        except OSError as err:
            warnings.append(f"{t['guard_remove_cfg_err']} ({err})")

    if not uninstall_guard_autostart(remove_data=False):
        warnings.append(str(t["guard_remove_autostart_err"]))

    result_queue: queue.Queue[bool] = queue.Queue(maxsize=1)

    def worker() -> None:
        files_ok = cleanup_guard_files(wait_timeout_sec=wait_sec)
        result_queue.put(files_ok)

    threading.Thread(target=worker, daemon=True).start()

    def poll_cleanup() -> None:
        try:
            files_ok = result_queue.get_nowait()
        except queue.Empty:
            if win.winfo_exists():
                after_jobs["guard_cleanup"] = win.after(150, poll_cleanup)
            else:
                busy_state["guard_op"] = False
            return

        after_jobs["guard_cleanup"] = None
        busy_state["guard_op"] = False

        if not files_ok:
            warnings.append(str(t["guard_remove_files_err"]))

        dialog_parent: tk.Misc | None = None
        if win.winfo_exists():
            try:
                win.configure(cursor="")
            except tk.TclError:
                pass
            dialog_parent = win
        elif parent.winfo_exists():
            dialog_parent = parent

        if dialog_parent is None:
            return

        if warnings:
            messagebox.showwarning(
                SHORT_NAME,
                str(t["guard_remove_partial"]).format(details="\n".join(warnings)),
                parent=dialog_parent,
            )
        else:
            messagebox.showinfo(SHORT_NAME, str(t["guard_remove_ok"]), parent=dialog_parent)

    after_jobs["guard_cleanup"] = win.after(150, poll_cleanup)


def _purge_guard_completely(
    win: tk.Toplevel,
    parent: tk.Misc,
    t: dict[str, object],
    busy_state: dict[str, bool],
    after_jobs: dict[str, str | None],
) -> None:
    """
    Całkowicie usuwa obecność strażnika USB: weryfikuje i kasuje plik klucza na USB,
    usuwa autostart, blokady/logi (bieżące i stare) oraz sekcję 'usb_key' z konfiguracji.
    """
    if busy_state.get("guard_op"):
        messagebox.showinfo(SHORT_NAME, str(t["guard_op_busy"]), parent=win)
        return

    if not USB_GUARD_HELPERS_AVAILABLE:
        messagebox.showerror(SHORT_NAME, str(t["guard_helpers_missing"]), parent=win)
        return

    config = load_guard_config(GUARD_CONFIG_FILE)
    usb_cfg = config.get("usb_key") if isinstance(config.get("usb_key"), dict) else {}
    raw_token_hash = usb_cfg.get("token_hash", "")
    expected_hash = raw_token_hash.strip() if isinstance(raw_token_hash, str) else ""
    has_token = bool(expected_hash)

    legacy_files = _find_legacy_guard_files()
    legacy_list_text = (
        "\n".join(f"  • {p}" for p in legacy_files)
        if legacy_files
        else str(t["guard_purge_none"])
    )

    matched_keys: list[Path] = []
    if has_token:
        key_filename = _validate_key_filename(usb_cfg.get("key_filename", GUARD_KEY_FILENAME))
        if key_filename is None:
            messagebox.showerror(SHORT_NAME, str(t["guard_purge_invalid_name"]), parent=win)
            return

        matched_keys = _find_matching_usb_keys(expected_hash, key_filename)
        if not matched_keys:
            messagebox.showwarning(
                SHORT_NAME,
                str(t["guard_purge_missing_usb"]).format(filename=key_filename),
                parent=win,
            )
            return

        keys_list_text = "\n".join(f"  • {p}" for p in matched_keys)
        confirm_msg = str(t["guard_purge_confirm"]).format(
            keys=keys_list_text,
            legacy=legacy_list_text,
        )
    else:
        keys_list_text = ""
        confirm_msg = str(t["guard_purge_confirm_no_token"]).format(legacy=legacy_list_text)

    if not messagebox.askyesno(SHORT_NAME, confirm_msg, parent=win, icon="warning"):
        return

    busy_state["guard_op"] = True
    try:
        win.configure(cursor="watch")
    except tk.TclError:
        pass

    wait_sec = get_guard_wait_timeout(config)
    warnings: list[str] = []

    # 1. Najpierw wyłączamy strażnika w konfiguracji, aby bezpiecznie zakończył pętlę
    #    i nie wyświetlił okienka blokady ekranu podczas usuwania pliku z USB.
    if isinstance(config.get("usb_key"), dict):
        config["usb_key"]["enabled"] = False
        config["usb_key"]["guard_enabled"] = False
        try:
            save_guard_config(config, GUARD_CONFIG_FILE)
        except OSError as err:
            warnings.append(str(t["guard_purge_cfg_err"]).format(err=err))

    # 2. Usuwamy wpis autostartu z systemu.
    if not uninstall_guard_autostart(remove_data=False):
        warnings.append(str(t["guard_purge_autostart_err"]))

    result_queue: queue.Queue[tuple[list[str], list[Path]]] = queue.Queue(maxsize=1)

    def worker() -> None:
        worker_warnings: list[str] = []
        deleted_usb_paths: list[Path] = []

        # 3. Czekamy na zwolnienie blokady i usuwamy data/usb_key_guard.lock / .json / .tmp.
        files_ok = cleanup_guard_files(wait_timeout_sec=wait_sec)
        if not files_ok:
            worker_warnings.append(str(t["guard_purge_files_err"]))

        usb_delete_failed = False
        # 4. Usuwamy plik(i) klucza z USB dopiero po zatrzymaniu procesu strażnika.
        if has_token:
            if not files_ok:
                usb_delete_failed = True
                worker_warnings.append(str(t["guard_purge_lock_busy_usb_kept"]))
            else:
                for key_path in matched_keys:
                    if not _verify_single_key_file(key_path, expected_hash):
                        usb_delete_failed = True
                        worker_warnings.append(
                            str(t["guard_purge_usb_changed"]).format(path=key_path)
                        )
                        continue
                    try:
                        _prepare_file_for_delete(key_path)
                        key_path.unlink()
                        deleted_usb_paths.append(key_path)
                    except OSError as err:
                        usb_delete_failed = True
                        worker_warnings.append(
                            str(t["guard_purge_usb_err"]).format(path=key_path, err=err)
                        )

        # 5. Usuwamy stare/dodatkowe pliki logów i blokad strażnika.
        for extra_path in _find_legacy_guard_files():
            if not files_ok and extra_path.name == "usb_key_guard.lock":
                continue
            try:
                _prepare_file_for_delete(extra_path)
                extra_path.unlink(missing_ok=True)
            except OSError as err:
                worker_warnings.append(
                    str(t["guard_purge_legacy_err"]).format(path=extra_path, err=err)
                )

        # 6. Usuwamy sekcję "usb_key" z saks_config.json tylko gdy USB i blokada są wyczyszczone.
        if files_ok and not usb_delete_failed:
            if GUARD_CONFIG_FILE.is_file():
                fresh_cfg = load_guard_config(GUARD_CONFIG_FILE)
                if "usb_key" in fresh_cfg:
                    fresh_cfg.pop("usb_key", None)
                    try:
                        save_guard_config(fresh_cfg, GUARD_CONFIG_FILE)
                    except OSError as err:
                        worker_warnings.append(
                            str(t["guard_purge_cfg_err"]).format(err=err)
                        )
        elif has_token and usb_delete_failed:
            worker_warnings.append(str(t["guard_purge_cfg_kept"]))

        result_queue.put((worker_warnings, deleted_usb_paths))

    threading.Thread(target=worker, daemon=True).start()

    def poll_purge() -> None:
        try:
            worker_warnings, deleted_usb_paths = result_queue.get_nowait()
        except queue.Empty:
            if win.winfo_exists():
                after_jobs["guard_purge"] = win.after(150, poll_purge)
            else:
                busy_state["guard_op"] = False
            return

        after_jobs["guard_purge"] = None
        busy_state["guard_op"] = False
        warnings.extend(worker_warnings)

        dialog_parent: tk.Misc | None = None
        if win.winfo_exists():
            try:
                win.configure(cursor="")
            except tk.TclError:
                pass
            dialog_parent = win
        elif parent.winfo_exists():
            dialog_parent = parent

        if dialog_parent is None:
            return

        if warnings:
            messagebox.showwarning(
                SHORT_NAME,
                str(t["guard_purge_partial"]).format(details="\n".join(warnings)),
                parent=dialog_parent,
            )
        elif has_token:
            deleted_text = "\n".join(f"  • {p}" for p in deleted_usb_paths)
            messagebox.showinfo(
                SHORT_NAME,
                str(t["guard_purge_ok_with_usb"]).format(keys=deleted_text),
                parent=dialog_parent,
            )
        else:
            messagebox.showinfo(
                SHORT_NAME,
                str(t["guard_purge_ok_local_only"]),
                parent=dialog_parent,
            )

    after_jobs["guard_purge"] = win.after(150, poll_purge)


def _show_system_info(win: tk.Toplevel, t: dict[str, object]) -> None:
    """Wyświetla rozbudowane okno z danymi systemowymi i przewijanym raportem."""
    stats = _collect_system_stats(t)
    report_text = str(t["sys_info_body"]).format(**stats)

    info_win = tk.Toplevel(win)
    info_win.title(str(t["sys_info_title"]))
    info_win.configure(bg=PALETTE["bg_main"])
    info_win.resizable(True, True)
    info_win.minsize(540, 380)
    info_win.transient(win)
    _center_window(info_win, win, INFO_WIDTH, INFO_HEIGHT)
    info_win.bind("<Escape>", lambda _e: info_win.destroy())

    container = tk.Frame(
        info_win,
        bg=PALETTE["bg_main"],
        padx=18,
        pady=16,
    )
    container.pack(fill="both", expand=True)

    tk.Label(
        container,
        text=str(t["sys_info_title"]),
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=("Segoe UI", 11, "bold"),
        anchor="w",
    ).pack(fill="x")

    tk.Frame(container, bg=PALETTE["accent"], height=2).pack(fill="x", pady=(8, 12))

    bottom_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    bottom_bar.pack(side="bottom", fill="x", pady=(12, 0))

    btn_wrap = tk.Frame(bottom_bar, bg=PALETTE["bg_main"])
    btn_wrap.pack()

    def copy_report() -> None:
        info_win.clipboard_clear()
        info_win.clipboard_append(report_text)
        info_win.update()
        messagebox.showinfo(SHORT_NAME, str(t["copy_ok"]), parent=info_win)

    _create_action_button(
        btn_wrap, str(t["copy_label"]), command=copy_report, primary=False
    ).pack(side="left", padx=(0, 8))
    _create_action_button(
        btn_wrap, str(t["close_label"]), command=info_win.destroy, primary=True
    ).pack(side="left")

    card = tk.Frame(
        container,
        bg=PALETTE["bg_editor"],
        padx=10,
        pady=8,
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    card.pack(fill="both", expand=True)

    scrollbar = tk.Scrollbar(card, orient="vertical")
    scrollbar.pack(side="right", fill="y")

    text_widget = tk.Text(
        card,
        bg=PALETTE["bg_editor"],
        fg=PALETTE["text_primary"],
        selectbackground=PALETTE["accent_soft"],
        selectforeground=PALETTE["text_primary"],
        insertbackground=PALETTE["accent"],
        font=("Consolas", 9),
        wrap="word",
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=6,
        pady=4,
        yscrollcommand=scrollbar.set,
    )
    text_widget.pack(side="left", fill="both", expand=True)
    scrollbar.configure(command=text_widget.yview)

    text_widget.insert("1.0", report_text)
    text_widget.configure(state="disabled")

    def on_mousewheel(event: tk.Event) -> str:
        if sys.platform == "darwin":
            units = int(-event.delta)
        else:
            units = int(-event.delta / 120)
            if units == 0:
                units = -1 if event.delta > 0 else 1
        text_widget.yview_scroll(units, "units")
        return "break"

    def on_scroll_up(_event: tk.Event) -> str:
        text_widget.yview_scroll(-1, "units")
        return "break"

    def on_scroll_down(_event: tk.Event) -> str:
        text_widget.yview_scroll(1, "units")
        return "break"

    for target in (info_win, text_widget):
        target.bind("<MouseWheel>", on_mousewheel)
        target.bind("<Button-4>", on_scroll_up)
        target.bind("<Button-5>", on_scroll_down)

    text_widget.focus_set()


def _reset_language(
    parent: tk.Misc,
    win: tk.Toplevel,
    t: dict[str, object],
) -> None:
    """Usuwa katalog data i przywraca ekran wyboru języka w login.py."""
    if not messagebox.askyesno(SHORT_NAME, str(t["reset_confirm"]), parent=win):
        return

    data_dir = BASE_DIR / "data"
    if data_dir.exists() and data_dir.is_dir():
        try:
            shutil.rmtree(data_dir)
        except OSError as err:
            messagebox.showerror(
                SHORT_NAME,
                f"{t['delete_error_prefix']}:\n{err}",
                parent=win,
            )
            return

    login_path = BASE_DIR / "login.py"
    if not login_path.exists():
        messagebox.showerror(
            SHORT_NAME,
            f"{t['missing_prefix']}:\n{login_path}",
            parent=win,
        )
        return

    subprocess.Popen([sys.executable, str(login_path)], cwd=str(BASE_DIR)) # nosec B603
    parent.destroy()


def _uninstall_package(
    parent: tk.Misc,
    win: tk.Toplevel,
    t: dict[str, object],
) -> None:
    """Odinstalowuje kajotte-studio-tools i zamyka panel logowania."""
    if not messagebox.askyesno(SHORT_NAME, str(t["uninstall_confirm"]), parent=win):
        return

    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "uninstall", "-y", PACKAGE_NAME],
            capture_output=True,
            text=True,
            check=False,
            creationflags=creation_flags,
        ) # nosec B603
    except OSError as err:
        messagebox.showerror(SHORT_NAME, f"{t['uninstall_err']}:\n{err}", parent=win)
        return

    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        messagebox.showerror(
            SHORT_NAME,
            f"{t['uninstall_err']}:\n{details}",
            parent=win,
        )
        return

    messagebox.showinfo(SHORT_NAME, str(t["uninstall_ok"]), parent=win)
    parent.destroy()
    sys.exit(0)


def _open_tools_window(
    parent: tk.Misc,
    lang: str,
    tools: list[tuple[str, str]],
) -> None:
    t = UI_TEXTS[lang]

    win = tk.Toplevel(parent)
    win.title(str(t["title"]))
    win.configure(bg=PALETTE["bg_main"])
    win.resizable(False, False)
    win.transient(parent)
    _center_window(win, parent, WINDOW_WIDTH, WINDOW_HEIGHT)
    win.bind("<Escape>", lambda _e: win.destroy())

    after_jobs: dict[str, str | None] = {
        "fade": None,
        "sweep": None,
        "guard_cleanup": None,
        "guard_purge": None,
    }
    busy_state: dict[str, bool] = {"guard_op": False}

    def cancel_job(name: str) -> None:
        job_id = after_jobs.get(name)
        if job_id is not None:
            try:
                win.after_cancel(job_id)
            except tk.TclError:
                pass
            after_jobs[name] = None

    def cancel_all_jobs(event: tk.Event | None = None) -> None:
        if event is not None and event.widget is not win:
            return
        for key in list(after_jobs):
            cancel_job(key)

    win.bind("<Destroy>", cancel_all_jobs, add="+")

    # Płynne pojawianie się okna (fade-in)
    alpha_supported = True
    try:
        win.attributes("-alpha", 0.0)
    except tk.TclError:
        alpha_supported = False

    def animate_fade(step: int = 1) -> None:
        if not alpha_supported or not win.winfo_exists():
            return
        total_steps = 10
        alpha = min(1.0, step / total_steps)
        try:
            win.attributes("-alpha", alpha)
        except tk.TclError:
            return
        if step < total_steps:
            after_jobs["fade"] = win.after(16, lambda: animate_fade(step + 1))

    # Główny kontener o zablokowanej propagacji rozmiaru
    container = tk.Frame(
        win,
        bg=PALETTE["bg_main"],
        padx=18,
        pady=16,
        width=WINDOW_WIDTH,
        height=WINDOW_HEIGHT,
    )
    container.pack(fill="both", expand=True)
    container.pack_propagate(False)

    # Górny pasek tytułowy
    top_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    top_bar.pack(fill="x")

    tk.Label(
        top_bar,
        text=str(t["title"]),
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=("Segoe UI", 12, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        top_bar,
        text=str(t["badge"]),
        bg=PALETTE["bg_panel"],
        fg=PALETTE["accent"],
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=3,
    ).pack(side="right")

    # Animowany pasek akcentu (Canvas)
    accent_canvas = tk.Canvas(
        container,
        height=2,
        bg=PALETTE["border"],
        highlightthickness=0,
        bd=0,
    )
    accent_canvas.pack(fill="x", pady=(8, 14))
    sweep_rect = accent_canvas.create_rectangle(
        0, 0, 0, 2, fill=PALETTE["accent"], outline=""
    )

    def run_accent_sweep(step: int = 0) -> None:
        if not win.winfo_exists():
            return
        if step == 0:
            cancel_job("sweep")

        total_steps = 16
        width = accent_canvas.winfo_width() or (WINDOW_WIDTH - 36)
        progress = min(1.0, step / total_steps)
        eased = 1.0 - (1.0 - progress) ** 3
        bar_len = int(width * 0.35)
        start_x = int((width + bar_len) * eased) - bar_len
        accent_canvas.coords(
            sweep_rect, max(0, start_x), 0, min(width, start_x + bar_len), 2
        )

        if step < total_steps:
            after_jobs["sweep"] = win.after(15, lambda: run_accent_sweep(step + 1))
        else:
            accent_canvas.coords(sweep_rect, 0, 0, width, 2)
            after_jobs["sweep"] = None

    # Dolny pasek zamknięcia (pakowany przed siatką, aby zawsze był widoczny)
    bottom_frame = tk.Frame(container, bg=PALETTE["bg_main"])
    bottom_frame.pack(side="bottom", fill="x", pady=(14, 0))

    close_wrap = tk.Frame(bottom_frame, bg=PALETTE["bg_main"])
    close_wrap.pack()
    _create_action_button(
        close_wrap, str(t["close_label"]), command=win.destroy, primary=False
    ).pack()

    # Siatka kart narzędzi (2 kolumny, równy układ 5x2)
    grid_frame = tk.Frame(container, bg=PALETTE["bg_main"])
    grid_frame.pack(fill="both", expand=True)
    grid_frame.columnconfigure(0, weight=1, uniform="tool_col")
    grid_frame.columnconfigure(1, weight=1, uniform="tool_col")

    tool_subtitles: dict[str, str] = t["tool_subtitles"]  # type: ignore[assignment]
    missing_prefix = str(t["missing_prefix"])

    # (etykieta, podtytuł, ikona, wariant_koloru, komenda, row, col, columnspan)
    cards_spec: list[tuple[str, str, str, str, object, int, int, int]] = []
    for idx, (label, rel_path) in enumerate(tools):
        row, col = divmod(idx, 2)
        tone = "warn" if "remove" in rel_path else "accent"
        icon = "−" if tone == "warn" else "+"
        cards_spec.append(
            (
                label,
                tool_subtitles.get(rel_path, rel_path),
                icon,
                tone,
                lambda p=rel_path: _launch_tool(p, lang, win, missing_prefix),
                row,
                col,
                1,
            )
        )

    cards_spec.extend(
        [
            (
                str(t["del_log_label"]),
                str(t["del_log_sub"]),
                "⌫",
                "warn",
                lambda: _delete_autostart_log(win, t),
                1,
                0,
                1,
            ),
            (
                str(t["sys_info_label"]),
                str(t["sys_info_sub"]),
                "ℹ",
                "accent",
                lambda: _show_system_info(win, t),
                1,
                1,
                1,
            ),
            (
                str(t["reset_label"]),
                str(t["reset_sub"]),
                "↺",
                "warn",
                lambda: _reset_language(parent, win, t),
                2,
                0,
                1,
            ),
            (
                str(t["uninstall_label"]),
                str(t["uninstall_sub"]),
                "✕",
                "danger",
                lambda: _uninstall_package(parent, win, t),
                2,
                1,
                1,
            ),
            (
                str(t["guard_check_label"]),
                str(t["guard_check_sub"]),
                "◆",
                "accent",
                lambda: _show_guard_status(win, t),
                3,
                0,
                1,
            ),
            (
                str(t["guard_purge_label"]),
                str(t["guard_purge_sub"]),
                "⊗",
                "danger",
                lambda: _purge_guard_completely(win, parent, t, busy_state, after_jobs),
                3,
                1,
                1,
            ),
            (
                str(t["guard_add_label"]),
                str(t["guard_add_sub"]),
                "+",
                "accent",
                lambda: _add_guard_autostart(win, t, busy_state),
                4,
                0,
                1,
            ),
            (
                str(t["guard_remove_label"]),
                str(t["guard_remove_sub"]),
                "−",
                "warn",
                lambda: _remove_guard_autostart(win, parent, t, busy_state, after_jobs),
                4,
                1,
                1,
            ),
        ]
    )

    tone_styles = {
        "accent": (PALETTE["accent"], PALETTE["accent_soft"], PALETTE["bg_btn_hover"]),
        "warn": (PALETTE["warn"], PALETTE["warn_soft"], PALETTE["bg_warn_hover"]),
        "danger": (PALETTE["danger"], PALETTE["danger_soft"], PALETTE["bg_danger_hover"]),
    }

    for label, subtitle, icon, tone, cmd, row, col, col_span in cards_spec:
        accent_fg, badge_bg, hover_bg = tone_styles[tone]

        card = tk.Frame(
            grid_frame,
            bg=PALETTE["bg_btn"],
            padx=12,
            pady=11,
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            cursor="hand2",
        )
        card.grid(
            row=row,
            column=col,
            columnspan=col_span,
            sticky="nsew",
            padx=5,
            pady=5,
        )

        badge_lbl = tk.Label(
            card,
            text=icon,
            width=3,
            bg=badge_bg,
            fg=accent_fg,
            font=("Segoe UI", 11, "bold"),
            pady=6,
            cursor="hand2",
        )
        badge_lbl.pack(side="left", padx=(0, 12))

        text_col = tk.Frame(card, bg=PALETTE["bg_btn"], cursor="hand2")
        text_col.pack(side="left", fill="both", expand=True)

        title_lbl = tk.Label(
            text_col,
            text=label,
            bg=PALETTE["bg_btn"],
            fg=PALETTE["text_primary"],
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            cursor="hand2",
        )
        title_lbl.pack(fill="x")

        sub_lbl = tk.Label(
            text_col,
            text=subtitle,
            bg=PALETTE["bg_btn"],
            fg=PALETTE["text_muted"],
            font=("Segoe UI", 8),
            anchor="w",
            cursor="hand2",
        )
        sub_lbl.pack(fill="x", pady=(2, 0))

        def set_card_state(
            hovered: bool,
            c: tk.Frame = card,
            tc: tk.Frame = text_col,
            tl: tk.Label = title_lbl,
            sl: tk.Label = sub_lbl,
            h_bg: str = hover_bg,
            a_fg: str = accent_fg,
        ) -> None:
            if not c.winfo_exists():
                return
            bg = h_bg if hovered else PALETTE["bg_btn"]
            border = a_fg if hovered else PALETTE["border"]
            c.configure(bg=bg, highlightbackground=border)
            tc.configure(bg=bg)
            tl.configure(bg=bg)
            sl.configure(bg=bg)

        def on_leave(
            event: tk.Event,
            c: tk.Frame = card,
            setter: object = set_card_state,
        ) -> None:
            target = c.winfo_containing(event.x_root, event.y_root)
            if _is_descendant(target, c):
                return
            setter(False)  # type: ignore[operator]

        def on_trigger(
            _event: tk.Event,
            action: object = cmd,
        ) -> None:
            run_accent_sweep(0)
            action()  # type: ignore[operator]

        for widget in (card, badge_lbl, text_col, title_lbl, sub_lbl):
            widget.bind("<Enter>", lambda _e, s=set_card_state: s(True))
            widget.bind("<Leave>", on_leave)
            widget.bind("<ButtonRelease-1>", on_trigger)

    animate_fade(1)
    run_accent_sweep(0)


def open_tools_pl(parent: tk.Misc) -> None:
    """Otwiera okno narzędzi dla wersji polskiej."""
    _open_tools_window(parent=parent, lang="pl", tools=TOOLS_PL)


def open_tools_en(parent: tk.Misc) -> None:
    """Opens the tools window for the English version."""
    _open_tools_window(parent=parent, lang="en", tools=TOOLS_EN)