#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł diagnostyki środowiska / Environment Check Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)

PL: Sprawdza wersję Pythona (z dynamicznym obliczaniem cyklu wsparcia oraz
    opcjonalnym sprawdzeniem online przez endoflife.date), obecność biblioteki
    tkinter, środowisko wirtualne (venv / Conda), ograniczenie PEP 668
    (EXTERNALLY-MANAGED) oraz obsługuje opcjonalną aktualizację pakietu pip
    wyłącznie po potwierdzeniu przez użytkownika.

EN: Checks the Python version (with dynamic lifecycle calculation and optional
    online verification via endoflife.date), tkinter availability, virtual
    environment (venv / Conda), PEP 668 restriction (EXTERNALLY-MANAGED), and
    handles optional pip upgrades strictly after explicit user confirmation.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime
import importlib
import json
import os
from pathlib import Path
import platform
import queue
import re
import subprocess  # nosec B404
import sys
import sysconfig
import threading
from typing import Any, Callable, Optional
import urllib.error
import urllib.parse
import urllib.request

try:
    import importlib.metadata as importlib_metadata
except ImportError:
    importlib_metadata = None  # type: ignore[assignment]

try:
    import tkinter as tk
    from tkinter import messagebox, ttk

    TK_AVAILABLE = True
except (ImportError, OSError):
    tk = None  # type: ignore[assignment]
    messagebox = None  # type: ignore[assignment]
    ttk = None  # type: ignore[assignment]
    TK_AVAILABLE = False


# Minimalna wersja wymagana przez kod SAKS Beta (stała niezależna od wydań)
# Minimum version required by SAKS Beta code (constant across future releases)
MIN_PYTHON = (3, 11)
MIN_PYTHON_FOR_LATEST_PIP = (3, 10)

# Cykl wydawniczy Pythona 3.x: nowa wersja co rok w październiku, 5 lat wsparcia
# Referencja: Python 3.10 -> wydany 10.2021, EOL 10.2026
# Python 3.x release cycle: annual October release, 5 years of support
# Reference: Python 3.10 -> released Oct 2021, EOL Oct 2026
_REF_MINOR = 10
_REF_RELEASE_YEAR = 2021
_SUPPORT_YEARS = 5

PYPI_PIP_URL = "https://pypi.org/pypi/pip/json"
EOL_API_URL = "https://endoflife.date/api/python.json"
USER_AGENT = "SAKS-Beta-EnvCheck/1.4"
NETWORK_TIMEOUT_SEC = 6
PYTHON_CHECK_TIMEOUT_SEC = 4
PIP_UPGRADE_TIMEOUT_SEC = 120

# Wymiary okna GUI / GUI window dimensions
WINDOW_WIDTH = 760
WINDOW_HEIGHT = 620
MIN_WIDTH = 640
MIN_HEIGHT = 440

# Paleta kolorów (Obsidian Slate) / Color palette (Obsidian Slate)
PALETTE = {
    "bg_main": "#11151c",
    "bg_panel": "#181e29",
    "bg_editor": "#0c0f14",
    "bg_btn": "#202736",
    "bg_btn_hover": "#283246",
    "bg_btn_disabled": "#161b24",
    "border": "#2a3344",
    "accent": "#38bdf8",
    "accent_soft": "#1e3a5f",
    "ok": "#4ade80",
    "warn": "#fbbf24",
    "danger": "#f87171",
    "text_primary": "#e6edf3",
    "text_muted": "#8b949e",
}

# Teksty interfejsu i komunikatów (PL / EN)
# Interface and message strings (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Środowisko i pip",
        "badge": "ŚRODOWISKO",
        "sec_env": "SYSTEM I ŚRODOWISKO",
        "sec_python": "INTERPRETER PYTHON",
        "sec_venv": "IZOLACJA I PEP 668",
        "sec_pip": "MENEDŻER PAKIETÓW PIP",
        "sec_hints": "ZALECENIA",
        "sec_pip_log": "DZIENNIK AKTUALIZACJI PIP",
        "lbl_os": "System operacyjny:",
        "lbl_arch": "Architektura:",
        "lbl_impl": "Implementacja:",
        "lbl_python": "Wersja Pythona:",
        "lbl_py_latest": "Najnowszy Python:",
        "lbl_py_branch": "Poprawka gałęzi:",
        "lbl_py_eol": "Koniec wsparcia:",
        "lbl_exec": "Ścieżka interpretera:",
        "lbl_prefix": "Katalog prefix:",
        "lbl_tkinter": "Biblioteka tkinter:",
        "lbl_venv": "Środowisko wirtualne:",
        "lbl_conda": "Środowisko Conda:",
        "lbl_pep668": "Ograniczenie PEP 668:",
        "lbl_pip": "Wersja pip:",
        "lbl_pip_compat": "Aktualizacja pip:",
        "val_yes": "tak",
        "val_no": "nie",
        "val_ok": "dostępna",
        "val_missing": "niedostępna",
        "val_not_installed": "nie zainstalowano",
        "py_status_recommended": "wersja aktualna i zalecana",
        "py_status_supported": "wersja wspierana; zalecana: Python {rec}+",
        "py_status_eol": (
            "zakończono wsparcie bezpieczeństwa (EOL); "
            "zalecana aktualizacja do {min}+ / {rec}"
        ),
        "py_status_unsupported": "niewspierana (wymagany Python {min}+)",
        "pep668_blocked": "aktywne — {path}",
        "pep668_inactive_venv": "nie dotyczy (aktywne środowisko wirtualne)",
        "pep668_clear": "nieaktywne (brak znacznika EXTERNALLY-MANAGED)",
        "pip_compat_yes": "zgodna z aktywną wersją Pythona",
        "pip_compat_no": (
            "niedostępna (najnowszy pip wymaga Pythona {min_pip}+)"
        ),
        "hint_py_old": (
            "Wymagany jest Python w wersji {min} lub nowszej (zalecana: "
            "{rec}), aby uruchamiać SAKS Beta i bezpiecznie aktualizować "
            "pakiet pip."
        ),
        "hint_py_eol": (
            "Aktywna wersja Pythona ({ver}) osiągnęła koniec wsparcia "
            "(EOL) i nie otrzymuje już poprawek bezpieczeństwa. Zalecana "
            "jest aktualizacja do wersji {min}+ (optymalnie {rec})."
        ),
        "hint_py_patch": (
            "W aktywnej gałęzi dostępna jest nowsza poprawka bezpieczeństwa: "
            "Python {latest} (zainstalowana: {current})."
        ),
        "hint_pep668": (
            "Ten interpreter Python jest zarządzany przez system operacyjny "
            "(PEP 668). Nie zaleca się używania flagi "
            "--break-system-packages. Zalecane jest utworzenie środowiska "
            "wirtualnego:\n"
            "  {venv_cmd}\n"
            "  {act_cmd}"
        ),
        "hint_conda": (
            "Wykryto środowisko Conda. Pakiet pip można również zaktualizować "
            "poleceniem: conda update pip"
        ),
        "hint_tk": (
            "Moduł tkinter jest niedostępny (wymagany do uruchomienia "
            "interfejsu graficznego). Należy zainstalować odpowiedni pakiet "
            "systemowy:\n"
            "  Debian/Ubuntu: sudo apt install python3-tk\n"
            "  Fedora:        sudo dnf install python3-tkinter\n"
            "  Arch Linux:    sudo pacman -S tk"
        ),
        "hint_all_ok": "Środowisko spełnia wymagania techniczne SAKS Beta.",
        "btn_refresh": "Odśwież",
        "btn_check_pip": "Sprawdź online",
        "btn_copy": "Kopiuj raport",
        "btn_close": "Zamknij",
        "copy_ok": "Raport został skopiowany do schowka.",
        "confirm_check_title": "Weryfikacja wersji online",
        "confirm_check_body": (
            "Czy nawiązać połączenie z PyPI (https://pypi.org) oraz "
            "endoflife.date w celu sprawdzenia najnowszych wersji Pythona "
            "i pakietu pip?\n\n"
            "Obecny Python: {py_ver}\n"
            "Obecny pip:    {current}\n\n"
            "W trybie offline test wersji Pythona zostanie automatycznie "
            "pominięty."
        ),
        "checking_pip": (
            "Trwa sprawdzanie najnowszej wersji Pythona i pakietu pip..."
        ),
        "check_failed": (
            "Nie udało się zweryfikować wersji pakietu pip w PyPI:\n{err}"
        ),
        "pip_up_to_date": (
            "Zainstalowana wersja pakietu pip ({current}) jest aktualna."
        ),
        "pip_newer_local": (
            "Zainstalowana wersja pakietu pip ({current}) jest nowsza od "
            "najnowszego wydania stabilnego w PyPI ({latest})."
        ),
        "pip_req_python_incompatible": (
            "Dostępna jest nowsza wersja pakietu pip ({latest}), jednak "
            "wymaga ona Pythona ({req}). Aktywna wersja to {py} — "
            "aktualizacja została pominięta."
        ),
        "pip_update_available": (
            "Dostępna jest aktualizacja pakietu pip:\n\n"
            "  Obecna wersja:   {current}\n"
            "  Najnowsza:       {latest}\n"
            "  Interpreter:     {py_exec}\n\n"
            "Czy wykonać aktualizację teraz?"
        ),
        "upgrading_pip": (
            "Trwa aktualizacja pakietu pip za pomocą '{py_exec} -m pip'..."
        ),
        "upgrade_log_header": "Polecenie: {cmd}",
        "upgrade_ok": "Pakiet pip został zaktualizowany: {old} -> {new}.",
        "upgrade_failed": (
            "Aktualizacja pakietu pip nie powiodła się (można kontynuować bez "
            "aktualizacji):\n{details}"
        ),
        "upgrade_skipped": "Aktualizacja pakietu pip została pominięta.",
        "cli_ask_check": (
            "Czy sprawdzić online najnowsze wersje Pythona i pakietu pip? "
            "[t/N]: "
        ),
        "cli_ask_upgrade": (
            "Czy zaktualizować pakiet pip z wersji {current} do {latest} "
            "w interpreterze '{py_exec}'? [t/N]: "
        ),
        "cli_yes_values": ("t", "tak", "y", "yes"),
        "cli_continue": "Operacja zakończona bez modyfikacji pakietu pip.",
        "cli_aborted": "\nOperacja została przerwana przez użytkownika.",
        "cli_strict_fail": (
            "Błąd: wersja Pythona ({py}) nie spełnia minimalnego "
            "wymagania ({min})."
        ),
        "cli_pip_unavailable": (
            "Pakiet pip nie jest zainstalowany w aktywnym interpreterze — "
            "krok został pominięty."
        ),
        "cli_pep668_skip": (
            "Wykryto ograniczenie PEP 668 (EXTERNALLY-MANAGED) — "
            "pominięto aktualizację systemowego pakietu pip."
        ),
        "cli_py_compat_skip": (
            "Aktywna wersja Pythona ({py}) nie spełnia wymogu najnowszego "
            "pakietu pip ({min_pip}+) — krok został pominięty."
        ),
        "cli_py_online_latest": (
            "Najnowszy stabilny Python (endoflife.date): {latest}"
        ),
        "cli_py_online_eol": (
            "Koniec wsparcia aktywnej gałęzi ({cycle}): {eol}"
        ),
        "cli_py_offline": (
            "Tryb offline: pominięto test najnowszej wersji Pythona."
        ),
        "status_ready": "Gotowe (wykonano wyłącznie diagnostykę lokalną).",
        "status_refreshed": "Odświeżono diagnostykę lokalną ({time}).",
        "status_checking": "Trwa sprawdzanie wersji Pythona i pakietu pip...",
        "status_upgrading": "Trwa aktualizacja pakietu pip...",
        "status_done": "Zakończono.",
        "tk_missing_fallback": (
            "Moduł tkinter jest niedostępny — uruchomiono tryb konsolowy."
        ),
        "gui_fallback": (
            "Środowisko graficzne jest niedostępne — uruchomiono tryb "
            "konsolowy."
        ),
    },
    "en": {
        "title": "SAKS Beta — Environment & pip",
        "badge": "ENVIRONMENT",
        "sec_env": "SYSTEM & ENVIRONMENT",
        "sec_python": "PYTHON INTERPRETER",
        "sec_venv": "ISOLATION & PEP 668",
        "sec_pip": "PIP PACKAGE MANAGER",
        "sec_hints": "RECOMMENDATIONS",
        "sec_pip_log": "PIP UPGRADE LOG",
        "lbl_os": "Operating system:",
        "lbl_arch": "Architecture:",
        "lbl_impl": "Implementation:",
        "lbl_python": "Python version:",
        "lbl_py_latest": "Latest Python:",
        "lbl_py_branch": "Branch patch:",
        "lbl_py_eol": "End of support:",
        "lbl_exec": "Interpreter path:",
        "lbl_prefix": "Prefix directory:",
        "lbl_tkinter": "tkinter library:",
        "lbl_venv": "Virtual environment:",
        "lbl_conda": "Conda environment:",
        "lbl_pep668": "PEP 668 restriction:",
        "lbl_pip": "pip version:",
        "lbl_pip_compat": "pip upgrade:",
        "val_yes": "yes",
        "val_no": "no",
        "val_ok": "available",
        "val_missing": "unavailable",
        "val_not_installed": "not installed",
        "py_status_recommended": "current and recommended",
        "py_status_supported": "supported; recommended: Python {rec}+",
        "py_status_eol": (
            "security support ended (EOL); "
            "upgrade to {min}+ / {rec} recommended"
        ),
        "py_status_unsupported": "unsupported (Python {min}+ required)",
        "pep668_blocked": "active — {path}",
        "pep668_inactive_venv": "not enforced (virtual environment active)",
        "pep668_clear": "inactive (no EXTERNALLY-MANAGED marker)",
        "pip_compat_yes": "compatible with active Python version",
        "pip_compat_no": (
            "unavailable (latest pip requires Python {min_pip}+)"
        ),
        "hint_py_old": (
            "Python {min} or newer is required (recommended: {rec}) to run "
            "SAKS Beta and keep pip securely updated."
        ),
        "hint_py_eol": (
            "The active Python version ({ver}) has reached end-of-life (EOL) "
            "and no longer receives security fixes. Upgrading to version "
            "{min}+ (preferably {rec}) is recommended."
        ),
        "hint_py_patch": (
            "A newer security patch is available for the active branch: "
            "Python {latest} (installed: {current})."
        ),
        "hint_pep668": (
            "This Python interpreter is managed by the operating system "
            "(PEP 668). Using --break-system-packages is not recommended. "
            "Create a virtual environment instead:\n"
            "  {venv_cmd}\n"
            "  {act_cmd}"
        ),
        "hint_conda": (
            "Conda environment detected. pip can also be updated with: "
            "conda update pip"
        ),
        "hint_tk": (
            "The tkinter module is unavailable (required for the graphical "
            "interface). Install the corresponding OS package:\n"
            "  Debian/Ubuntu: sudo apt install python3-tk\n"
            "  Fedora:        sudo dnf install python3-tkinter\n"
            "  Arch Linux:    sudo pacman -S tk"
        ),
        "hint_all_ok": "The environment meets SAKS Beta technical requirements.",
        "btn_refresh": "Refresh",
        "btn_check_pip": "Check online",
        "btn_copy": "Copy report",
        "btn_close": "Close",
        "copy_ok": "Report copied to clipboard.",
        "confirm_check_title": "Online version check",
        "confirm_check_body": (
            "Connect to PyPI (https://pypi.org) and endoflife.date to check "
            "for the latest Python and pip releases?\n\n"
            "Current Python: {py_ver}\n"
            "Current pip:    {current}\n\n"
            "When offline, the Python version check will be skipped "
            "automatically."
        ),
        "checking_pip": (
            "Checking the latest Python and pip releases online..."
        ),
        "check_failed": "Failed to verify the pip version on PyPI:\n{err}",
        "pip_up_to_date": (
            "The installed pip version ({current}) is up to date."
        ),
        "pip_newer_local": (
            "The installed pip version ({current}) is newer than the latest "
            "stable release on PyPI ({latest})."
        ),
        "pip_req_python_incompatible": (
            "A newer release of pip ({latest}) is available, but it requires "
            "Python ({req}). The active version is {py} — upgrade skipped."
        ),
        "pip_update_available": (
            "A pip update is available:\n\n"
            "  Current version: {current}\n"
            "  Latest version:  {latest}\n"
            "  Interpreter:     {py_exec}\n\n"
            "Proceed with the upgrade now?"
        ),
        "upgrading_pip": "Upgrading pip via '{py_exec} -m pip'...",
        "upgrade_log_header": "Command: {cmd}",
        "upgrade_ok": "pip has been upgraded: {old} -> {new}.",
        "upgrade_failed": (
            "pip upgrade failed (execution may continue without updating):\n"
            "{details}"
        ),
        "upgrade_skipped": "pip upgrade skipped.",
        "cli_ask_check": (
            "Check online for the latest Python and pip releases? [y/N]: "
        ),
        "cli_ask_upgrade": (
            "Upgrade pip from {current} to {latest} in interpreter "
            "'{py_exec}'? [y/N]: "
        ),
        "cli_yes_values": ("y", "yes"),
        "cli_continue": "Completed without modifying pip.",
        "cli_aborted": "\nOperation interrupted by user.",
        "cli_strict_fail": (
            "Error: Python version ({py}) does not meet the minimum "
            "requirement ({min})."
        ),
        "cli_pip_unavailable": (
            "pip is not installed in the active interpreter — step skipped."
        ),
        "cli_pep668_skip": (
            "PEP 668 restriction detected (EXTERNALLY-MANAGED) — "
            "global pip upgrade skipped."
        ),
        "cli_py_compat_skip": (
            "Active Python version ({py}) does not meet the requirement for "
            "the latest pip ({min_pip}+) — step skipped."
        ),
        "cli_py_online_latest": (
            "Latest stable Python (endoflife.date): {latest}"
        ),
        "cli_py_online_eol": (
            "End of support for active branch ({cycle}): {eol}"
        ),
        "cli_py_offline": "Offline mode: Python latest-version check skipped.",
        "status_ready": "Ready (local diagnostics completed).",
        "status_refreshed": "Local diagnostics refreshed ({time}).",
        "status_checking": "Checking latest Python and pip versions...",
        "status_upgrading": "Upgrading pip...",
        "status_done": "Completed.",
        "tk_missing_fallback": (
            "tkinter module is unavailable — switching to console mode."
        ),
        "gui_fallback": (
            "Graphical display is unavailable — switching to console mode."
        ),
    },
}


def _normalize_lang(raw: Optional[str]) -> Optional[str]:
    """
    PL: Normalizuje kod języka (pl / en, np. en-US, pl_PL, english).
    EN: Normalizes a language code (pl / en, e.g. en-US, pl_PL, english).
    """
    if not raw:
        return None
    token = raw.strip().lower()
    if token.startswith("en"):
        return "en"
    if token.startswith("pl"):
        return "pl"
    return None


def _resolve_lang(lang_opt: Optional[str], lang_pos: Optional[str]) -> str:
    """
    PL: Wybiera język z flagi --lang/-l, argumentu pozycyjnego lub SAKS_LANG.
    EN: Selects the language from --lang/-l, positional arg, or SAKS_LANG.
    """
    for candidate in (lang_opt, lang_pos, os.environ.get("SAKS_LANG")):
        normalized = _normalize_lang(candidate)
        if normalized:
            return normalized
    return "pl"


@dataclass
class EnvReport:
    """
    PL: Wynik lokalnej diagnostyki środowiska Python.
    EN: Result of local Python environment diagnostics.
    """

    os_info: str
    os_arch: str
    python_impl: str
    python_version: str
    python_tuple: tuple[int, int, int]
    python_status: str  # recommended | supported | eol | unsupported
    python_recommended: str
    python_executable: str
    sys_prefix: str
    sys_base_prefix: str
    is_venv: bool
    is_conda: bool
    pep668_marker: Optional[str]
    pep668_blocked: bool
    tkinter_available: bool
    pip_version: Optional[str]
    python_supports_latest_pip: bool

    @property
    def can_upgrade_pip(self) -> bool:
        """
        PL: Zwraca True, gdy można bezpiecznie zaktualizować pakiet pip.
        EN: Returns True when the environment allows a safe pip upgrade.
        """
        return (
            self.pip_version is not None
            and self.python_supports_latest_pip
            and not self.pep668_blocked
        )


def _fmt_ver(ver: tuple[int, ...]) -> str:
    """
    PL: Formatuje krotkę numeru wersji do postaci tekstowej rozdzielonej kropką.
    EN: Formats a version tuple as a dot-separated string.
    """
    return ".".join(str(part) for part in ver)


def _parse_version(version_str: str) -> tuple[tuple[int, ...], bool]:
    """
    PL: Parsuje ciąg wersji do krotki liczb oraz flagi wydania stabilnego.
    EN: Parses a version string into a numeric tuple and a stable flag.
    """
    match = re.match(r"^\s*v?(\d+(?:\.\d+)*)(.*)$", version_str.strip())
    if not match:
        return (0,), False
    nums = tuple(int(part) for part in match.group(1).split("."))
    tail = match.group(2).strip().lower()
    is_pre = bool(
        re.match(r"^(\.|-|_)?(a|alpha|b|beta|rc|c|pre|preview|\.dev|dev)", tail)
    )
    return nums, not is_pre


def _compare_versions(current: str, latest: str) -> int:
    """
    PL: Porównuje dwie wersje (-1: starsza, 0: równa, 1: nowsza).
    EN: Compares two version strings (-1: older, 0: equal, 1: newer).
    """
    cur_nums, cur_stable = _parse_version(current)
    lat_nums, lat_stable = _parse_version(latest)
    max_len = max(len(cur_nums), len(lat_nums))
    cur_pad = cur_nums + (0,) * (max_len - len(cur_nums))
    lat_pad = lat_nums + (0,) * (max_len - len(lat_nums))

    if cur_pad < lat_pad:
        return -1
    if cur_pad > lat_pad:
        return 1
    if cur_stable == lat_stable:
        return 0
    return 1 if cur_stable else -1


def _is_requires_python_satisfied(
    py_tuple: tuple[int, int, int],
    requires_python: Optional[str],
) -> bool:
    """
    PL: Weryfikuje podstawowe ograniczenia '>=X.Y' i '>X.Y' z metadanych PyPI.
    EN: Validates basic '>=X.Y' and '>X.Y' constraints from PyPI metadata.
    """
    if not requires_python:
        return True
    py_cmp = py_tuple[:2]
    for raw_part in requires_python.split(","):
        part = raw_part.strip()
        match_ge = re.match(r"^>=\s*(\d+)(?:\.(\d+))?", part)
        if match_ge:
            req_major = int(match_ge.group(1))
            req_minor = int(match_ge.group(2) or 0)
            if py_cmp < (req_major, req_minor):
                return False
            continue
        match_gt = re.match(r"^>\s*(\d+)(?:\.(\d+))?", part)
        if match_gt:
            req_major = int(match_gt.group(1))
            req_minor = int(match_gt.group(2) or 0)
            if py_cmp <= (req_major, req_minor):
                return False
    return True


def _get_dynamic_thresholds() -> tuple[tuple[int, int], tuple[int, int]]:
    """
    PL: Wylicza (najwyższa_wersja_EOL, szacowana_najnowsza_wersja) na podstawie
        bieżącej daty i 5-letniego cyklu wsparcia Pythona 3.x.
    EN: Computes (highest_EOL_version, estimated_latest_version) from the
        current date and the 5-year Python 3.x support cycle.
    """
    now = datetime.now()
    latest_release_year = now.year if now.month >= 10 else now.year - 1
    latest_minor = _REF_MINOR + (latest_release_year - _REF_RELEASE_YEAR)
    eol_minor = latest_minor - _SUPPORT_YEARS
    return (3, eol_minor), (3, latest_minor)


def _classify_python(
    py_tuple: tuple[int, int, int],
    online_latest: Optional[str] = None,
    online_cycle: Optional[dict[str, Any]] = None,
) -> tuple[str, str]:
    """
    PL: Klasyfikuje wersję Pythona dynamicznie względem wymagań SAKS, kalendarza
        wydawniczego oraz (gdy dostępne online) danych z endoflife.date.
        Zwraca krotkę: (status, zalecana_wersja).
    EN: Dynamically classifies the Python version against SAKS requirements,
        the release calendar, and (when available online) endoflife.date data.
        Returns a tuple: (status, recommended_version).
    """
    ver_mm = py_tuple[:2]
    eol_ver, est_latest = _get_dynamic_thresholds()
    recommended_str = online_latest if online_latest else _fmt_ver(est_latest)

    if ver_mm < MIN_PYTHON:
        return "unsupported", recommended_str

    if ver_mm[0] > 3:
        return "recommended", recommended_str

    # (PL) Jeśli mamy dane online dla aktywnej gałęzi, mają pierwszeństwo
    # (EN) When online metadata is available for the active branch, prefer it
    if isinstance(online_cycle, dict):
        eol_val = online_cycle.get("eol")
        if eol_val is True:
            return "eol", recommended_str
        if isinstance(eol_val, str) and re.match(
            r"^\d{4}-\d{2}-\d{2}$", eol_val
        ):
            today_str = datetime.now().strftime("%Y-%m-%d")
            if today_str >= eol_val:
                return "eol", recommended_str

    if online_latest:
        lat_nums, _lat_stable = _parse_version(online_latest)
        if len(lat_nums) >= 2:
            if ver_mm >= lat_nums[:2]:
                return "recommended", recommended_str
            if online_cycle is None and ver_mm <= eol_ver:
                return "eol", recommended_str
            return "supported", recommended_str

    if ver_mm <= eol_ver:
        return "eol", recommended_str
    if ver_mm >= est_latest:
        return "recommended", recommended_str
    return "supported", recommended_str


def _detect_pep668() -> tuple[bool, Optional[str]]:
    """
    PL: Wykrywa obecność znacznika EXTERNALLY-MANAGED zgodnie z PEP 668.
    EN: Detects the EXTERNALLY-MANAGED marker according to PEP 668.
    """
    candidates: list[Path] = []
    for key in ("stdlib", "platstdlib"):
        raw = sysconfig.get_path(key)
        if raw:
            marker = Path(raw) / "EXTERNALLY-MANAGED"
            if marker not in candidates:
                candidates.append(marker)

    for marker in candidates:
        try:
            if marker.is_file():
                return True, str(marker)
        except OSError:
            continue
    return False, None


def _no_window_flags() -> int:
    """
    PL: Zwraca flagę ukrycia okna konsoli dla procesów potomnych w Windows.
    EN: Returns the subprocess flag that suppresses console windows on Windows.
    """
    if os.name != "nt":
        return 0
    return int(getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _open_https_json(url: str, timeout: int) -> Any:
    """
    PL: Pobiera dane JSON wyłącznie przez zweryfikowany schemat HTTPS.
    EN: Fetches JSON data strictly over a verified HTTPS scheme.
    """
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError("Unsupported URL scheme: {}".format(url))
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT},
    )
    # (PL) Schemat URL zweryfikowany wyżej (wyłącznie HTTPS).
    # (EN) URL scheme verified above (HTTPS only).
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _detect_pip_version_subprocess() -> Optional[str]:
    """
    PL: Odczytuje wersję pip przez 'sys.executable -m pip --version'.
    EN: Reads the pip version via 'sys.executable -m pip --version'.
    """
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
            creationflags=_no_window_flags(),
        )  # nosec B603
    except (OSError, subprocess.SubprocessError):
        return None

    if result.returncode != 0:
        return None
    match = re.search(r"\bpip\s+([^\s]+)", result.stdout)
    return match.group(1) if match else None


def _detect_pip_version(prefer_subprocess: bool = True) -> Optional[str]:
    """
    PL: Odczytuje wersję pakietu pip dla aktywnego interpretera offline.
        Domyślnie odpytuje proces potomny, aby uniknąć cache importlib.
    EN: Reads the installed pip version for the active interpreter offline.
        Queries a subprocess by default to avoid stale importlib caches.
    """
    if prefer_subprocess:
        version = _detect_pip_version_subprocess()
        if version is not None:
            return version

    if importlib_metadata is not None:
        try:
            importlib.invalidate_caches()
            return importlib_metadata.version("pip")
        except (
            importlib_metadata.PackageNotFoundError,
            OSError,
            ValueError,
        ):
            pass

    if not prefer_subprocess:
        return _detect_pip_version_subprocess()
    return None


def _venv_commands() -> tuple[str, str]:
    """
    PL: Zwraca polecenia utworzenia i aktywacji venv dla bieżącego systemu.
    EN: Returns venv creation and activation commands for the current OS.
    """
    if os.name == "nt":
        return "py -m venv .venv", r".venv\Scripts\activate"
    return "python3 -m venv .venv", "source .venv/bin/activate"


def check_environment() -> EnvReport:
    """
    PL: Wykonuje lokalną diagnostykę Pythona, venv, PEP 668, tkinter oraz pip.
    EN: Runs local diagnostics for Python, venv, PEP 668, tkinter, and pip.
    """
    py_tuple = (
        int(sys.version_info[0]),
        int(sys.version_info[1]),
        int(sys.version_info[2]),
    )
    py_status, py_rec = _classify_python(py_tuple)
    is_venv = (sys.prefix != sys.base_prefix) or hasattr(sys, "real_prefix")
    is_conda = (Path(sys.prefix) / "conda-meta").is_dir()
    marker_found, marker_path = _detect_pep668()
    pep668_blocked = (not is_venv) and marker_found

    return EnvReport(
        os_info="{} {}".format(platform.system(), platform.release()).strip(),
        os_arch=platform.machine() or "unknown",
        python_impl=platform.python_implementation(),
        python_version=platform.python_version(),
        python_tuple=py_tuple,
        python_status=py_status,
        python_recommended=py_rec,
        python_executable=sys.executable,
        sys_prefix=sys.prefix,
        sys_base_prefix=getattr(sys, "base_prefix", sys.prefix),
        is_venv=is_venv,
        is_conda=is_conda,
        pep668_marker=marker_path,
        pep668_blocked=pep668_blocked,
        tkinter_available=TK_AVAILABLE,
        pip_version=_detect_pip_version(prefer_subprocess=True),
        python_supports_latest_pip=(py_tuple[:2] >= MIN_PYTHON_FOR_LATEST_PIP),
    )


def fetch_latest_python_info(
    timeout: int = PYTHON_CHECK_TIMEOUT_SEC,
) -> tuple[Optional[str], Optional[dict[str, Any]], Optional[str]]:
    """
    PL: Pobiera z endoflife.date informację o najnowszym stabilnym wydaniu
        Pythona oraz aktywnej gałęzi (cycle, eol, latest).
        W trybie offline zwraca (None, None, opis_błędu) bez przerywania pracy.
    EN: Fetches the latest stable Python release and active branch lifecycle
        metadata from endoflife.date. Returns (None, None, error) when offline.
    """
    try:
        cycles = _open_https_json(EOL_API_URL, timeout=timeout)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as err:
        return None, None, str(err)

    if not isinstance(cycles, list) or not cycles:
        return None, None, "Invalid endoflife.date response payload."

    today_str = datetime.now().strftime("%Y-%m-%d")
    active_cycle_str = "{}.{}".format(sys.version_info[0], sys.version_info[1])
    current_info: Optional[dict[str, Any]] = None
    latest_overall: Optional[str] = None

    for item in cycles:
        if not isinstance(item, dict):
            continue
        if item.get("cycle") == active_cycle_str:
            current_info = item
        raw_latest = item.get("latest")
        if not isinstance(raw_latest, str) or not raw_latest.strip():
            continue
        candidate = raw_latest.strip()
        _cand_nums, is_stable = _parse_version(candidate)
        if not is_stable:
            continue
        release_date = item.get("releaseDate")
        if (
            isinstance(release_date, str)
            and re.match(r"^\d{4}-\d{2}-\d{2}$", release_date)
            and release_date > today_str
        ):
            continue
        if (
            latest_overall is None
            or _compare_versions(candidate, latest_overall) > 0
        ):
            latest_overall = candidate

    return latest_overall, current_info, None


def fetch_latest_pip_version(
    timeout: int = NETWORK_TIMEOUT_SEC,
) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """
    PL: Pobiera z repozytorium PyPI informację o najnowszej wersji pakietu pip.
        Zwraca krotkę: (latest_version, requires_python, error_message).
    EN: Fetches the latest pip release metadata from PyPI.
        Returns a tuple: (latest_version, requires_python, error_message).
    """
    try:
        payload = _open_https_json(PYPI_PIP_URL, timeout=timeout)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as err:
        return None, None, str(err)

    raw_info = payload.get("info") if isinstance(payload, dict) else None
    info = raw_info if isinstance(raw_info, dict) else {}
    latest = info.get("version")
    requires_python = info.get("requires_python")
    if not isinstance(latest, str) or not latest.strip():
        return None, None, "Invalid PyPI response payload."
    req_py = (
        requires_python.strip() if isinstance(requires_python, str) else None
    )
    return latest.strip(), req_py, None


def upgrade_pip(
    timeout: int = PIP_UPGRADE_TIMEOUT_SEC,
    on_line: Optional[Callable[[str], None]] = None,
) -> tuple[bool, str]:
    """
    PL: Aktualizuje pakiet pip wyłącznie dla aktywnego interpretera i
        opcjonalnie przekazuje kolejne linie wyjścia do callbacku on_line.
    EN: Upgrades pip strictly for the active interpreter and optionally streams
        output lines to the on_line callback.
    """
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "pip"]
    env = os.environ.copy()
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PIP_PROGRESS_BAR"] = "off"
    env["PIP_NO_INPUT"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    lines: list[str] = []
    timed_out = threading.Event()

    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
            creationflags=_no_window_flags(),
        )  # nosec B603
    except OSError as err:
        return False, str(err)

    def _kill_on_timeout() -> None:
        timed_out.set()
        if proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass

    timer = threading.Timer(timeout, _kill_on_timeout)
    timer.daemon = True
    timer.start()
    try:
        if proc.stdout is not None:
            for raw_line in proc.stdout:
                clean_line = raw_line.rstrip("\r\n")
                lines.append(clean_line)
                if on_line is not None:
                    on_line(clean_line)
        returncode = proc.wait()
    except OSError as err:
        return False, str(err)
    finally:
        timer.cancel()
        if proc.stdout is not None:
            proc.stdout.close()

    if timed_out.is_set():
        return False, "Timeout ({} s).".format(timeout)

    output = "\n".join(lines).strip()
    if returncode != 0:
        return False, output or "Exit code {}".format(returncode)
    return True, output


def _build_report_segments(
    report: EnvReport,
    lang: str,
    py_online_latest: Optional[str] = None,
    py_online_cycle: Optional[dict[str, Any]] = None,
) -> list[tuple[str, Optional[str]]]:
    """
    PL: Buduje kolorowane segmenty raportu dla GUI oraz wyjścia tekstowego.
    EN: Builds tagged report segments for the GUI and plain-text output.
    """
    t = UI_TEXTS[lang]
    min_str = _fmt_ver(MIN_PYTHON)
    min_pip_str = _fmt_ver(MIN_PYTHON_FOR_LATEST_PIP)

    py_status, rec_str = _classify_python(
        report.python_tuple,
        online_latest=py_online_latest,
        online_cycle=py_online_cycle,
    )

    py_status_map = {
        "recommended": (t["py_status_recommended"], "ok"),
        "supported": (t["py_status_supported"].format(rec=rec_str), "ok"),
        "eol": (t["py_status_eol"].format(min=min_str, rec=rec_str), "warn"),
        "unsupported": (
            t["py_status_unsupported"].format(min=min_str),
            "danger",
        ),
    }
    py_status_text, py_tag = py_status_map[py_status]

    if report.pep668_blocked:
        pep_text = t["pep668_blocked"].format(path=report.pep668_marker)
        pep_tag = "warn"
    elif report.is_venv and report.pep668_marker:
        pep_text = t["pep668_inactive_venv"]
        pep_tag = "ok"
    else:
        pep_text = t["pep668_clear"]
        pep_tag = "ok"

    pip_text = (
        report.pip_version if report.pip_version else t["val_not_installed"]
    )
    pip_tag = "ok" if report.pip_version else "warn"

    if report.python_supports_latest_pip:
        compat_text = t["pip_compat_yes"]
        compat_tag = "ok"
    else:
        compat_text = t["pip_compat_no"].format(min_pip=min_pip_str)
        compat_tag = "warn"

    seg: list[tuple[str, Optional[str]]] = [
        ("=== {} ===\n".format(t["sec_env"]), "heading"),
        ("{:<24} {}\n".format(t["lbl_os"], report.os_info), "doc"),
        ("{:<24} {}\n".format(t["lbl_arch"], report.os_arch), "doc"),
        ("{:<24} {}\n\n".format(t["lbl_impl"], report.python_impl), "doc"),
        ("=== {} ===\n".format(t["sec_python"]), "heading"),
        (
            "{:<24} {} ({})\n".format(
                t["lbl_python"], report.python_version, py_status_text
            ),
            py_tag,
        ),
    ]

    if py_online_latest:
        seg.append(
            (
                "{:<24} {}\n".format(t["lbl_py_latest"], py_online_latest),
                "muted",
            )
        )
    if isinstance(py_online_cycle, dict):
        branch_latest = py_online_cycle.get("latest")
        if isinstance(branch_latest, str) and branch_latest.strip():
            branch_tag = (
                "ok"
                if _compare_versions(report.python_version, branch_latest) >= 0
                else "warn"
            )
            seg.append(
                (
                    "{:<24} {}\n".format(
                        t["lbl_py_branch"], branch_latest.strip()
                    ),
                    branch_tag,
                )
            )
        eol_val = py_online_cycle.get("eol")
        if isinstance(eol_val, str) and eol_val.strip():
            seg.append(
                (
                    "{:<24} {}\n".format(t["lbl_py_eol"], eol_val.strip()),
                    "muted",
                )
            )

    seg.extend(
        [
            ("{:<24} {}\n".format(t["lbl_exec"], report.python_executable),
             "muted"),
            ("{:<24} {}\n".format(t["lbl_prefix"], report.sys_prefix), "muted"),
            (
                "{:<24} {}\n\n".format(
                    t["lbl_tkinter"],
                    t["val_ok"] if report.tkinter_available else t["val_missing"],
                ),
                "ok" if report.tkinter_available else "warn",
            ),
            ("=== {} ===\n".format(t["sec_venv"]), "heading"),
            (
                "{:<24} {}\n".format(
                    t["lbl_venv"], t["val_yes"] if report.is_venv else t["val_no"]
                ),
                "ok" if report.is_venv else "doc",
            ),
            (
                "{:<24} {}\n".format(
                    t["lbl_conda"],
                    t["val_yes"] if report.is_conda else t["val_no"],
                ),
                "doc",
            ),
            ("{:<24} {}\n\n".format(t["lbl_pep668"], pep_text), pep_tag),
            ("=== {} ===\n".format(t["sec_pip"]), "heading"),
            ("{:<24} {}\n".format(t["lbl_pip"], pip_text), pip_tag),
            (
                "{:<24} {}\n\n".format(t["lbl_pip_compat"], compat_text),
                compat_tag,
            ),
            ("=== {} ===\n".format(t["sec_hints"]), "heading"),
        ]
    )

    hints: list[tuple[str, str]] = []
    if py_status == "unsupported":
        hints.append(
            (t["hint_py_old"].format(min=min_str, rec=rec_str), "danger")
        )
    elif py_status == "eol":
        hints.append(
            (
                t["hint_py_eol"].format(
                    ver=report.python_version,
                    min=min_str,
                    rec=rec_str,
                ),
                "warn",
            )
        )

    if isinstance(py_online_cycle, dict):
        branch_latest = py_online_cycle.get("latest")
        if (
            isinstance(branch_latest, str)
            and _compare_versions(report.python_version, branch_latest) < 0
        ):
            hints.append(
                (
                    t["hint_py_patch"].format(
                        latest=branch_latest.strip(),
                        current=report.python_version,
                    ),
                    "warn",
                )
            )

    if report.pep668_blocked:
        venv_cmd, act_cmd = _venv_commands()
        hints.append(
            (t["hint_pep668"].format(venv_cmd=venv_cmd, act_cmd=act_cmd),
             "warn")
        )
    if report.is_conda:
        hints.append((t["hint_conda"], "muted"))
    if not report.tkinter_available:
        hints.append((t["hint_tk"], "warn"))

    if not hints:
        seg.append(("  • {}\n".format(t["hint_all_ok"]), "ok"))
    else:
        for text, tag in hints:
            seg.append(("  • {}\n\n".format(text), tag))

    return seg


def format_report(
    report: EnvReport,
    lang: str = "pl",
    py_online_latest: Optional[str] = None,
    py_online_cycle: Optional[dict[str, Any]] = None,
) -> str:
    """
    PL: Zwraca raport tekstowy środowiska w wybranym języku.
    EN: Returns the plain-text environment report in the selected language.
    """
    return "".join(
        chunk
        for chunk, _tag in _build_report_segments(
            report,
            lang,
            py_online_latest=py_online_latest,
            py_online_cycle=py_online_cycle,
        )
    ).rstrip()


def _select_fonts() -> tuple[str, str]:
    """
    PL: Dobiera systemowe czcionki interfejsu i monospace dla OS.
    EN: Selects system UI and monospace fonts for Windows, macOS, and Linux.
    """
    if sys.platform == "win32":
        return "Segoe UI", "Consolas"
    if sys.platform == "darwin":
        return "Helvetica", "Menlo"
    return "DejaVu Sans", "DejaVu Sans Mono"


class _FlatButton:
    """
    PL: Wieloplatformowy przycisk ciemnego motywu (Windows, Linux, macOS).
    EN: Cross-platform dark-theme button (Windows, Linux, and macOS).
    """

    def __init__(
        self,
        parent: Any,
        text: str,
        command: Callable[[], None],
        ui_font: str,
        primary: bool = False,
        width: int = 16,
    ) -> None:
        self._command = command
        self._enabled = True
        self._hovered = False

        self._base_bg = PALETTE["accent_soft"] if primary else PALETTE["bg_btn"]
        self._hover_bg = "#254975" if primary else PALETTE["bg_btn_hover"]
        self._fg = PALETTE["accent"] if primary else PALETTE["text_primary"]
        self._border = PALETTE["accent"] if primary else PALETTE["border"]

        self.frame = tk.Frame(
            parent,
            bg=self._base_bg,
            highlightbackground=self._border,
            highlightthickness=1,
            cursor="hand2",
            takefocus=1,
        )
        self.label = tk.Label(
            self.frame,
            text=text,
            width=width,
            bg=self._base_bg,
            fg=self._fg,
            font=(ui_font, 9, "bold"),
            pady=6,
            cursor="hand2",
        )
        self.label.pack(fill="both", expand=True)

        for widget in (self.frame, self.label):
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<ButtonRelease-1>", self._on_release)

        self.frame.bind("<Return>", self._on_key)
        self.frame.bind("<space>", self._on_key)

    def _is_pointer_inside(self, event: Any) -> bool:
        """
        PL: Sprawdza położenie kursora względem przycisku (niezależnie od DPI).
        EN: Checks whether the pointer is within button bounds (DPI-safe).
        """
        if not self.frame.winfo_exists():
            return False
        left = self.frame.winfo_rootx()
        top = self.frame.winfo_rooty()
        right = left + self.frame.winfo_width()
        bottom = top + self.frame.winfo_height()
        return left <= event.x_root <= right and top <= event.y_root <= bottom

    def _apply_colors(self) -> None:
        if not self.frame.winfo_exists():
            return
        if not self._enabled:
            bg = PALETTE["bg_btn_disabled"]
            fg = PALETTE["text_muted"]
            border = PALETTE["border"]
            cursor = "arrow"
        else:
            bg = self._hover_bg if self._hovered else self._base_bg
            fg = self._fg
            border = self._border
            cursor = "hand2"

        self.frame.configure(bg=bg, highlightbackground=border, cursor=cursor)
        self.label.configure(bg=bg, fg=fg, cursor=cursor)

    def _on_enter(self, _event: Any) -> None:
        self._hovered = True
        self._apply_colors()

    def _on_leave(self, event: Any) -> None:
        if self._is_pointer_inside(event):
            return
        self._hovered = False
        self._apply_colors()

    def _on_release(self, event: Any) -> None:
        if not self._enabled:
            return
        if self._is_pointer_inside(event):
            self._command()

    def _on_key(self, _event: Any) -> str:
        if self._enabled:
            self._command()
        return "break"

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._apply_colors()

    def set_text(self, text: str) -> None:
        if self.label.winfo_exists():
            self.label.configure(text=text)

    def pack(self, **kwargs: Any) -> None:
        self.frame.pack(**kwargs)


class _LangSwitcher:
    """
    PL: Tekstowy przełącznik języka PL / EN (bez emoji flag).
    EN: Text-only PL / EN language switcher (without flag emojis).
    """

    def __init__(
        self,
        parent: Any,
        initial_lang: str,
        on_change: Callable[[str], None],
        ui_font: str,
    ) -> None:
        self._lang = initial_lang if initial_lang in ("pl", "en") else "pl"
        self._on_change = on_change
        self._buttons: dict[str, tk.Label] = {}

        self.frame = tk.Frame(
            parent,
            bg=PALETTE["bg_panel"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )

        for code, text in (("pl", "PL"), ("en", "EN")):
            lbl = tk.Label(
                self.frame,
                text=text,
                font=(ui_font, 8, "bold"),
                padx=9,
                pady=3,
                cursor="hand2",
            )
            lbl.pack(side="left")
            lbl.bind("<ButtonRelease-1>", lambda _e, c=code: self._select(c))
            lbl.bind("<Enter>", lambda _e, c=code: self._hover(c, True))
            lbl.bind("<Leave>", lambda _e, c=code: self._hover(c, False))
            self._buttons[code] = lbl

        self._apply_colors()

    def _apply_colors(self) -> None:
        for code, lbl in self._buttons.items():
            if not lbl.winfo_exists():
                continue
            if code == self._lang:
                lbl.configure(bg=PALETTE["accent_soft"], fg=PALETTE["accent"])
            else:
                lbl.configure(bg=PALETTE["bg_panel"], fg=PALETTE["text_muted"])

    def _hover(self, code: str, entered: bool) -> None:
        if code == self._lang:
            return
        lbl = self._buttons.get(code)
        if lbl is not None and lbl.winfo_exists():
            lbl.configure(
                bg=PALETTE["bg_btn_hover"] if entered else PALETTE["bg_panel"],
                fg=(
                    PALETTE["text_primary"]
                    if entered
                    else PALETTE["text_muted"]
                ),
            )

    def _select(self, code: str) -> None:
        if code == self._lang:
            return
        self._lang = code
        self._apply_colors()
        self._on_change(code)

    def pack(self, **kwargs: Any) -> None:
        self.frame.pack(**kwargs)


def _center_window(win: Any, parent: Any, width: int, height: int) -> None:
    """
    PL: Ustawia rozmiar okna i centruje je względem rodzica lub ekranu.
    EN: Sets window dimensions and centers it relative to parent or screen.
    """
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()

    if parent is not None and parent.winfo_ismapped():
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
    win.geometry("{}x{}+{}+{}".format(width, height, pos_x, pos_y))


def _open_gui(parent: Any, lang: str) -> None:
    """
    PL: Buduje i wyświetla okno diagnostyki środowiska w bibliotece tkinter.
    EN: Builds and displays the environment diagnostics window using tkinter.
    """
    initial_lang = _normalize_lang(lang) or "pl"
    ui_font, mono_font = _select_fonts()
    is_root = parent is None

    win = tk.Tk() if is_root else tk.Toplevel(parent)
    win.configure(bg=PALETTE["bg_main"])
    win.resizable(True, True)
    win.minsize(MIN_WIDTH, MIN_HEIGHT)
    if not is_root and parent is not None:
        win.transient(parent)
    _center_window(win, parent, WINDOW_WIDTH, WINDOW_HEIGHT)
    win.bind("<Escape>", lambda _e: win.destroy())

    style = ttk.Style(win)
    if is_root:
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
    style.configure(
        "EnvCheck.Vertical.TScrollbar",
        background=PALETTE["bg_btn"],
        troughcolor=PALETTE["bg_editor"],
        bordercolor=PALETTE["border"],
        arrowcolor=PALETTE["text_muted"],
        relief="flat",
    )

    state: dict[str, Any] = {
        "lang": initial_lang,
        "report": None,
        "report_text": "",
        "busy": False,
        "poll_job": None,
        "status_key": "status_ready",
        "last_refresh_time": None,
        "pip_log_lines": [],
        "pip_log_visible": False,
        "py_online_latest": None,
        "py_online_cycle": None,
    }

    def tr() -> dict[str, Any]:
        return UI_TEXTS[state["lang"]]

    task_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
    status_var = tk.StringVar()

    container = tk.Frame(win, bg=PALETTE["bg_main"], padx=18, pady=15)
    container.pack(fill="both", expand=True)

    # Nagłówek z przełącznikiem języka PL | EN
    # Header with PL | EN language switcher
    header = tk.Frame(container, bg=PALETTE["bg_main"])
    header.pack(fill="x")

    title_lbl = tk.Label(
        header,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=(ui_font, 12, "bold"),
        anchor="w",
    )
    title_lbl.pack(side="left")

    badge_lbl = tk.Label(
        header,
        text="",
        bg=PALETTE["bg_panel"],
        fg=PALETTE["accent"],
        font=(ui_font, 9, "bold"),
        padx=10,
        pady=3,
    )
    badge_lbl.pack(side="right")

    tk.Frame(container, bg=PALETTE["accent"], height=2).pack(
        fill="x", pady=(8, 12)
    )

    # Dolny pasek stanu i przycisków / Bottom status and button bar
    bottom = tk.Frame(container, bg=PALETTE["bg_main"])
    bottom.pack(side="bottom", fill="x", pady=(10, 0))

    tk.Label(
        bottom,
        textvariable=status_var,
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_muted"],
        font=(ui_font, 8),
        anchor="w",
    ).pack(fill="x", pady=(0, 8))

    btn_bar = tk.Frame(bottom, bg=PALETTE["bg_main"])
    btn_bar.pack()

    # Pole wyświetlania raportu / Report display area
    card = tk.Frame(
        container,
        bg=PALETTE["bg_editor"],
        padx=10,
        pady=8,
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    card.pack(fill="both", expand=True)

    scroll = ttk.Scrollbar(
        card,
        orient="vertical",
        style="EnvCheck.Vertical.TScrollbar",
    )
    scroll.pack(side="right", fill="y")

    text_widget = tk.Text(
        card,
        bg=PALETTE["bg_editor"],
        fg=PALETTE["text_primary"],
        selectbackground=PALETTE["accent_soft"],
        selectforeground=PALETTE["text_primary"],
        insertbackground=PALETTE["accent"],
        font=(mono_font, 9),
        wrap="word",
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=6,
        pady=4,
        yscrollcommand=scroll.set,
    )
    text_widget.pack(side="left", fill="both", expand=True)
    scroll.configure(command=text_widget.yview)

    # Konfiguracja stylów tagów tekstowych / Text tag styling configuration
    text_widget.tag_configure(
        "heading",
        foreground=PALETTE["accent"],
        font=(mono_font, 9, "bold"),
    )
    text_widget.tag_configure("doc", foreground=PALETTE["text_primary"])
    text_widget.tag_configure("muted", foreground=PALETTE["text_muted"])
    text_widget.tag_configure("ok", foreground=PALETTE["ok"])
    text_widget.tag_configure("warn", foreground=PALETTE["warn"])
    text_widget.tag_configure("danger", foreground=PALETTE["danger"])
    text_widget.configure(state="disabled")

    # Obsługa przewijania kółkiem myszy / Mouse wheel scrolling handler
    def on_mousewheel(event: Any) -> str:
        if sys.platform == "darwin":
            units = int(-event.delta)
        else:
            units = int(-event.delta / 120)
            if units == 0:
                units = -1 if event.delta > 0 else 1
        text_widget.yview_scroll(units, "units")
        return "break"

    def on_scroll_up(_event: Any) -> str:
        text_widget.yview_scroll(-1, "units")
        return "break"

    def on_scroll_down(_event: Any) -> str:
        text_widget.yview_scroll(1, "units")
        return "break"

    for target in (win, text_widget):
        target.bind("<MouseWheel>", on_mousewheel)
        target.bind("<Button-4>", on_scroll_up)
        target.bind("<Button-5>", on_scroll_down)

    def update_status_text() -> None:
        t = tr()
        key = state["status_key"]
        if key == "status_refreshed" and state["last_refresh_time"]:
            status_var.set(t[key].format(time=state["last_refresh_time"]))
        else:
            status_var.set(t[key])

    def set_busy(busy: bool, status_key: Optional[str] = None) -> None:
        state["busy"] = busy
        refresh_btn.set_enabled(not busy)
        report: Optional[EnvReport] = state["report"]
        can_check = (not busy) and (report is not None)
        check_btn.set_enabled(can_check)
        if status_key is not None:
            state["status_key"] = status_key
            update_status_text()

    def draw_report_view(preserve_scroll: bool = False) -> None:
        report: Optional[EnvReport] = state["report"]
        if report is None:
            return
        t = tr()
        y_first = text_widget.yview()[0] if preserve_scroll else 0.0
        segments = _build_report_segments(
            report,
            state["lang"],
            py_online_latest=state["py_online_latest"],
            py_online_cycle=state["py_online_cycle"],
        )
        if state["pip_log_visible"] and state["pip_log_lines"]:
            segments.append(
                ("\n=== {} ===\n".format(t["sec_pip_log"]), "heading")
            )
            for log_line in state["pip_log_lines"]:
                segments.append(("{}\n".format(log_line), "muted"))

        text_widget.configure(state="normal")
        text_widget.delete("1.0", "end")
        plain: list[str] = []
        for chunk, tag in segments:
            plain.append(chunk)
            if tag:
                text_widget.insert("end", chunk, tag)
            else:
                text_widget.insert("end", chunk)
        text_widget.yview_moveto(y_first)
        text_widget.configure(state="disabled")
        state["report_text"] = "".join(plain).rstrip()

    def append_log_line(line: str) -> None:
        text_widget.configure(state="normal")
        text_widget.insert("end", "{}\n".format(line), "muted")
        text_widget.see("end")
        text_widget.configure(state="disabled")
        if state["report_text"]:
            state["report_text"] += "\n{}".format(line)
        else:
            state["report_text"] = line

    def render_report(
        status_key: Optional[str] = None,
        clear_log: bool = False,
        clear_online: bool = False,
        time_str: Optional[str] = None,
    ) -> None:
        if clear_log:
            state["pip_log_lines"] = []
            state["pip_log_visible"] = False
        if clear_online:
            state["py_online_latest"] = None
            state["py_online_cycle"] = None
        if time_str is not None:
            state["last_refresh_time"] = time_str
        state["report"] = check_environment()
        draw_report_view(preserve_scroll=False)
        set_busy(False, status_key if status_key is not None else "status_ready")

    def on_refresh() -> None:
        if state["busy"]:
            return
        now_str = datetime.now().strftime("%H:%M:%S")
        render_report(
            "status_refreshed",
            clear_log=True,
            clear_online=True,
            time_str=now_str,
        )

    def copy_report() -> None:
        content = str(state["report_text"])
        if not content:
            return
        win.clipboard_clear()
        win.clipboard_append(content)
        win.update()
        messagebox.showinfo("SAKS Beta", tr()["copy_ok"], parent=win)

    def cancel_poll(event: Any = None) -> None:
        if event is not None and event.widget is not win:
            return
        job = state.get("poll_job")
        if job is not None:
            try:
                win.after_cancel(job)
            except tk.TclError:
                pass
            state["poll_job"] = None

    win.bind("<Destroy>", cancel_poll, add="+")

    def poll_queue() -> None:
        if not win.winfo_exists():
            return
        state["poll_job"] = None
        t = tr()

        while True:
            try:
                kind, payload = task_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "pip_log":
                state["pip_log_lines"].append(payload)
                append_log_line(payload)
                continue

            if kind == "check_done":
                pip_result, py_result = payload
                latest, req_py, err = pip_result
                py_latest, py_cycle, _py_err = py_result

                # (PL) W trybie offline zostawiamy wyniki Pythona puste
                # (EN) When offline, silently leave online Python fields empty
                state["py_online_latest"] = py_latest
                state["py_online_cycle"] = py_cycle
                draw_report_view(preserve_scroll=False)

                report: EnvReport = state["report"]
                set_busy(False, "status_done")

                if not report.can_upgrade_pip:
                    continue

                if err:
                    messagebox.showerror(
                        "SAKS Beta",
                        t["check_failed"].format(err=err),
                        parent=win,
                    )
                    continue

                if not _is_requires_python_satisfied(
                    report.python_tuple, req_py
                ):
                    messagebox.showwarning(
                        "SAKS Beta",
                        t["pip_req_python_incompatible"].format(
                            latest=latest,
                            req=req_py,
                            py=report.python_version,
                        ),
                        parent=win,
                    )
                    continue

                cmp_val = _compare_versions(report.pip_version or "0", latest)
                if cmp_val == 0:
                    messagebox.showinfo(
                        "SAKS Beta",
                        t["pip_up_to_date"].format(current=report.pip_version),
                        parent=win,
                    )
                    continue
                if cmp_val > 0:
                    messagebox.showinfo(
                        "SAKS Beta",
                        t["pip_newer_local"].format(
                            current=report.pip_version, latest=latest
                        ),
                        parent=win,
                    )
                    continue

                confirm = messagebox.askyesno(
                    "SAKS Beta",
                    t["pip_update_available"].format(
                        current=report.pip_version,
                        latest=latest,
                        py_exec=report.python_executable,
                    ),
                    parent=win,
                )
                if not win.winfo_exists():
                    return
                if not confirm:
                    state["status_key"] = "upgrade_skipped"
                    update_status_text()
                    continue

                old_pip = report.pip_version
                cmd_str = "{} -m pip install --upgrade pip".format(
                    report.python_executable
                )
                state["pip_log_lines"] = [
                    t["upgrade_log_header"].format(cmd=cmd_str),
                    "",
                ]
                state["pip_log_visible"] = True
                draw_report_view(preserve_scroll=False)
                text_widget.see("end")
                set_busy(True, "status_upgrading")

                def upgrade_worker() -> None:
                    try:
                        ok, output = upgrade_pip(
                            on_line=lambda line: task_queue.put(
                                ("pip_log", line)
                            )
                        )
                    except Exception as exc:
                        ok, output = False, str(exc)
                    task_queue.put(("upgrade_done", (ok, output, old_pip)))

                threading.Thread(target=upgrade_worker, daemon=True).start()
                continue

            if kind == "upgrade_done":
                ok, output, old_pip = payload
                saved_log = list(state["pip_log_lines"])
                if not ok and output and output not in "\n".join(saved_log):
                    saved_log.append(output)
                state["pip_log_lines"] = saved_log
                state["pip_log_visible"] = True
                render_report(
                    "status_done", clear_log=False, clear_online=False
                )
                text_widget.see("end")
                t = tr()
                new_report: EnvReport = state["report"]
                if ok:
                    messagebox.showinfo(
                        "SAKS Beta",
                        t["upgrade_ok"].format(
                            old=old_pip, new=new_report.pip_version or "?"
                        ),
                        parent=win,
                    )
                else:
                    messagebox.showerror(
                        "SAKS Beta",
                        t["upgrade_failed"].format(details=output[:1200]),
                        parent=win,
                    )

        if state["busy"] and win.winfo_exists():
            state["poll_job"] = win.after(80, poll_queue)

    def start_online_check() -> None:
        report: Optional[EnvReport] = state["report"]
        if state["busy"] or report is None:
            return

        t = tr()
        confirm = messagebox.askyesno(
            t["confirm_check_title"],
            t["confirm_check_body"].format(
                py_ver=report.python_version,
                current=report.pip_version or t["val_not_installed"],
            ),
            parent=win,
        )
        if not confirm:
            return

        set_busy(True, "status_checking")

        def check_worker() -> None:
            try:
                py_res = fetch_latest_python_info()
            except Exception as exc:
                py_res = (None, None, str(exc))

            if report.can_upgrade_pip:
                try:
                    pip_res = fetch_latest_pip_version()
                except Exception as exc:
                    pip_res = (None, None, str(exc))
            else:
                pip_res = (None, None, None)

            task_queue.put(("check_done", (pip_res, py_res)))

        threading.Thread(target=check_worker, daemon=True).start()
        state["poll_job"] = win.after(80, poll_queue)

    refresh_btn = _FlatButton(btn_bar, "", on_refresh, ui_font, width=13)
    refresh_btn.pack(side="left", padx=(0, 8))

    check_btn = _FlatButton(
        btn_bar, "", start_online_check, ui_font, width=15
    )
    check_btn.pack(side="left", padx=(0, 8))

    copy_btn = _FlatButton(btn_bar, "", copy_report, ui_font, width=15)
    copy_btn.pack(side="left", padx=(0, 8))

    close_btn = _FlatButton(
        btn_bar,
        "",
        win.destroy,
        ui_font,
        primary=True,
        width=12,
    )
    close_btn.pack(side="left")

    def apply_language(new_lang: str, redraw_report: bool = True) -> None:
        state["lang"] = new_lang
        t = tr()
        win.title(t["title"])
        title_lbl.configure(text=t["title"])
        badge_lbl.configure(text=t["badge"])
        refresh_btn.set_text(t["btn_refresh"])
        check_btn.set_text(t["btn_check_pip"])
        copy_btn.set_text(t["btn_copy"])
        close_btn.set_text(t["btn_close"])
        update_status_text()
        if redraw_report:
            draw_report_view(preserve_scroll=True)

    # Przełącznik języka w nagłówku / Language switcher in header
    lang_switcher = _LangSwitcher(
        header,
        initial_lang=initial_lang,
        on_change=lambda code: apply_language(code, redraw_report=True),
        ui_font=ui_font,
    )
    lang_switcher.pack(side="right", padx=(0, 8))

    win.bind("<F5>", lambda _e: on_refresh())

    apply_language(initial_lang, redraw_report=False)
    render_report()
    text_widget.focus_set()

    if is_root:
        win.mainloop()


def run_cli(
    lang: str = "pl",
    interactive: bool = True,
    strict: bool = False,
) -> int:
    """
    PL: Uruchamia diagnostykę w trybie konsolowym z opcją sprawdzenia online.
    EN: Runs diagnostics in console mode with optional online checks.
    """
    active_lang = _normalize_lang(lang) or "pl"
    t = UI_TEXTS[active_lang]
    report = check_environment()
    print(format_report(report, lang=active_lang))
    print()

    if strict and report.python_status == "unsupported":
        print(
            t["cli_strict_fail"].format(
                py=report.python_version, min=_fmt_ver(MIN_PYTHON)
            )
        )
        return 1

    if not interactive or sys.stdin is None or not sys.stdin.isatty():
        return 0

    yes_vals = t["cli_yes_values"]
    try:
        answer = input(t["cli_ask_check"]).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print(t["cli_aborted"])
        return 0

    if answer not in yes_vals:
        print(t["cli_continue"])
        return 0

    print(t["checking_pip"])
    py_latest, py_cycle, py_err = fetch_latest_python_info()
    if py_err or not py_latest:
        print(t["cli_py_offline"])
    else:
        print(t["cli_py_online_latest"].format(latest=py_latest))
        if isinstance(py_cycle, dict) and isinstance(py_cycle.get("eol"), str):
            print(
                t["cli_py_online_eol"].format(
                    cycle=py_cycle.get("cycle", "?"),
                    eol=py_cycle["eol"],
                )
            )

    if report.pip_version is None:
        print(t["cli_pip_unavailable"])
        return 0
    if report.pep668_blocked:
        print(t["cli_pep668_skip"])
        return 0
    if not report.python_supports_latest_pip:
        print(
            t["cli_py_compat_skip"].format(
                py=report.python_version,
                min_pip=_fmt_ver(MIN_PYTHON_FOR_LATEST_PIP),
            )
        )
        return 0

    latest, req_py, err = fetch_latest_pip_version()
    if err or latest is None:
        print(t["check_failed"].format(err=err or "Unknown error"))
        return 0

    if not _is_requires_python_satisfied(report.python_tuple, req_py):
        print(
            t["pip_req_python_incompatible"].format(
                latest=latest,
                req=req_py,
                py=report.python_version,
            )
        )
        return 0

    cmp_val = _compare_versions(report.pip_version, latest)
    if cmp_val == 0:
        print(t["pip_up_to_date"].format(current=report.pip_version))
        return 0
    if cmp_val > 0:
        print(
            t["pip_newer_local"].format(
                current=report.pip_version, latest=latest
            )
        )
        return 0

    try:
        confirm_up = input(
            t["cli_ask_upgrade"].format(
                current=report.pip_version,
                latest=latest,
                py_exec=report.python_executable,
            )
        ).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print(t["cli_aborted"])
        return 0

    if confirm_up not in yes_vals:
        print(t["upgrade_skipped"])
        return 0

    print(t["upgrading_pip"].format(py_exec=report.python_executable))
    ok, output = upgrade_pip(on_line=print)
    if ok:
        new_ver = _detect_pip_version(prefer_subprocess=True) or "?"
        print(t["upgrade_ok"].format(old=report.pip_version, new=new_ver))
    else:
        print(t["upgrade_failed"].format(details=output))
    return 0


def open_env_check_pl(parent: Any) -> None:
    """
    PL: Otwiera okno diagnostyki środowiska w języku polskim.
    EN: Opens the environment diagnostics window in Polish.
    """
    if not TK_AVAILABLE:
        run_cli(lang="pl", interactive=True)
        return
    _open_gui(parent=parent, lang="pl")


def open_env_check_en(parent: Any) -> None:
    """
    PL: Otwiera okno diagnostyki środowiska w języku angielskim.
    EN: Opens the environment diagnostics window in English.
    """
    if not TK_AVAILABLE:
        run_cli(lang="en", interactive=True)
        return
    _open_gui(parent=parent, lang="en")


def main(argv: Optional[list[str]] = None) -> int:
    """
    PL: Punkt wejścia CLI/GUI obsługujący wybór języka i tryby pracy modułu.
    EN: CLI/GUI entry point handling language selection and module modes.
    """
    parser = argparse.ArgumentParser(
        description="SAKS Beta — environment & pip checker (PL / EN)"
    )
    parser.add_argument(
        "lang_pos",
        nargs="?",
        default=None,
        help="Interface language (pl | en)",
    )
    parser.add_argument(
        "--lang",
        "-l",
        dest="lang_opt",
        default=None,
        help="Interface language flag (pl | en)",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run in terminal mode without GUI",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output local environment report as JSON",
    )
    parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="Skip interactive pip prompts in CLI mode",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return exit code 1 when Python is below minimum version",
    )
    args = parser.parse_args(argv)
    lang = _resolve_lang(args.lang_opt, args.lang_pos)

    if args.json:
        report = check_environment()
        print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
        if args.strict and report.python_status == "unsupported":
            return 1
        return 0

    if args.cli:
        return run_cli(
            lang=lang,
            interactive=not args.no_prompt,
            strict=args.strict,
        )

    if not TK_AVAILABLE:
        print(UI_TEXTS[lang]["tk_missing_fallback"])
        print()
        return run_cli(
            lang=lang,
            interactive=not args.no_prompt,
            strict=args.strict,
        )

    try:
        _open_gui(parent=None, lang=lang)
    except tk.TclError:
        print(UI_TEXTS[lang]["gui_fallback"])
        print()
        return run_cli(
            lang=lang,
            interactive=not args.no_prompt,
            strict=args.strict,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())