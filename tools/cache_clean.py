#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł czyszczenia pamięci podręcznej Pythona / Python Cache Cleaner Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)

PL: Wyszukuje katalogi __pycache__ oraz luźne pliki .pyc/.pyo wyłącznie w obrębie
    katalogu głównego projektu SAKS Beta, wyświetla raport przed i po operacji,
    a każdą operację czyszczenia zapisuje atomowo do pliku dziennika JSON.

EN: Scans for __pycache__ directories and loose .pyc/.pyo files strictly inside
    the SAKS Beta project root, displays a before/after report, and atomically
    appends each cleanup operation to a JSON log file.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import queue
import shutil
import stat
import subprocess # nosec B404
import sys
import threading
from typing import Any, Callable, Optional

try:
    import tkinter as tk
    from tkinter import messagebox, ttk

    TK_AVAILABLE = True
except (ImportError, OSError):
    tk = None  # type: ignore[assignment]
    messagebox = None  # type: ignore[assignment]
    ttk = None  # type: ignore[assignment]
    TK_AVAILABLE = False


# Ścieżki i stałe / Paths and constants
SCRIPT_PATH = Path(__file__).resolve()
BASE_DIR = (
    SCRIPT_PATH.parent.parent
    if SCRIPT_PATH.parent.name.lower() in {"tools", "narzedzia"}
    else SCRIPT_PATH.parent
)
LOGIN_PATH = BASE_DIR / "login.py"
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"
DEFAULT_LOG_PATH = BASE_DIR / "data" / "logs" / "cache_clean_log.json"

CACHE_DIR_NAME = "__pycache__"
CACHE_FILE_SUFFIXES = frozenset({".pyc", ".pyo"})
IGNORED_DIR_NAMES = frozenset({".git", ".hg", ".svn", "node_modules"})
MAX_LOG_ENTRIES = 100
LOG_SCHEMA_VERSION = 1

# Wymiary okna GUI / GUI window dimensions
WINDOW_WIDTH = 780
WINDOW_HEIGHT = 620
MIN_WIDTH = 640
MIN_HEIGHT = 460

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
    "warn_soft": "#3a2e16",
    "danger": "#f87171",
    "text_primary": "#e6edf3",
    "text_muted": "#8b949e",
}

# Teksty interfejsu i komunikatów (PL / EN) / Interface and message strings (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Czyszczenie pamięci podręcznej",
        "badge": "CACHE",
        "session_title": "SAKS Beta — Wymagane logowanie",
        "session_missing_body": (
            "Nie wykryto aktywnego klucza sesji (SAKS_SESSION_KEY).\n"
            "Ten moduł należy uruchamiać przez główny plik startowy login.py.\n\n"
            "Czy uruchomić teraz login.py?"
        ),
        "session_cli_prompt": (
            "Nie wykryto aktywnego klucza sesji (SAKS_SESSION_KEY). "
            "Uruchomić teraz login.py? [t/N]: "
        ),
        "session_cli_error": (
            "Błąd: brak aktywnego klucza sesji (SAKS_SESSION_KEY). "
            "Uruchom moduł przez login.py."
        ),
        "session_login_missing": "Nie znaleziono pliku startowego: {path}",
        "session_launch_error": "Nie udało się uruchomić login.py: {err}",
        "session_cancelled": (
            "Uruchomienie anulowane — wymagane jest uruchomienie przez login.py."
        ),
        "sec_summary": "PODSUMOWANIE PROJEKTU",
        "sec_dirs": "WYKRYTE KATALOGI __pycache__",
        "sec_loose": "LUŹNE PLIKI .pyc / .pyo",
        "sec_skipped": "POMINIĘTE KATALOGI",
        "sec_result": "WYNIK OPERACJI",
        "sec_failed": "BŁĘDY USUWANIA",
        "sec_log": "DZIENNIK OPERACJI JSON",
        "sec_hints": "INFORMACJE",
        "lbl_root": "Katalog główny:",
        "lbl_log_path": "Plik dziennika JSON:",
        "lbl_mode": "Tryb:",
        "lbl_all_files": "Wszystkie pliki:",
        "lbl_all_dirs": "Katalogi (razem):",
        "lbl_all_size": "Rozmiar całkowity:",
        "lbl_work_files": "Pliki robocze:",
        "lbl_work_dirs": "Katalogi robocze:",
        "lbl_work_size": "Rozmiar bez cache:",
        "lbl_cache_dirs": "Katalogi __pycache__:",
        "lbl_cache_files": "Pliki cache (.pyc/.pyo):",
        "lbl_cache_size": "Rozmiar cache:",
        "lbl_cache_share": "Udział w projekcie:",
        "lbl_deleted_dirs": "Usunięte katalogi:",
        "lbl_deleted_files": "Usunięte pliki:",
        "lbl_failed": "Nieudane pozycje:",
        "lbl_freed": "Zwolnione miejsce:",
        "lbl_remaining": "Pozostały cache:",
        "lbl_log_status": "Status zapisu JSON:",
        "lbl_log_entry": "Numer wpisu:",
        "mode_preview": "podgląd (bez usuwania)",
        "mode_clean": "czyszczenie zakończone",
        "mode_dry_run": "testowy (dry-run, bez usuwania)",
        "val_none": "brak",
        "val_files_short": "{files} pl., {size}",
        "val_saved": "zapisano",
        "val_not_saved": "błąd zapisu",
        "val_disabled": "wyłączony (--no-log)",
        "val_not_applicable": "nie dotyczy (tryb podglądu)",
        "hint_rebuild": (
            "Przy kolejnym uruchomieniu lub imporcie modułów Python ponownie "
            "utworzy katalogi __pycache__. Jest to normalne zachowanie interpretera."
        ),
        "hint_clean_empty": (
            "Nie wykryto katalogów __pycache__ ani luźnych plików .pyc/.pyo "
            "w wybranym katalogu głównym."
        ),
        "hint_skipped_note": (
            "Pominięto katalogi VCS, node_modules, dowiązania symboliczne "
            "oraz środowiska wirtualne (pyvenv.cfg)."
        ),
        "hint_failed_note": (
            "Części plików nie udało się usunąć (np. brak uprawnień lub blokada "
            "przez inny proces). Szczegóły znajdują się powyżej i w pliku JSON."
        ),
        "hint_corrupt_log": (
            "Istniejący plik dziennika JSON był uszkodzony — utworzono kopię "
            "zapasową ({backup}) i rozpoczęto nowy dziennik."
        ),
        "btn_scan": "Skanuj",
        "btn_clean": "Usuń cache",
        "btn_copy": "Kopiuj raport",
        "btn_close": "Zamknij",
        "copy_ok": "Raport został skopiowany do schowka.",
        "confirm_clean_title": "Potwierdzenie czyszczenia cache",
        "confirm_clean_body": (
            "Czy usunąć wykrytą pamięć podręczną Pythona z poniższego katalogu?\n\n"
            "  Katalog:          {root}\n"
            "  Katalogi:         {dirs} (__pycache__)\n"
            "  Pliki (łącznie):  {files}\n"
            "  Rozmiar:          {size}\n"
            "  Dziennik JSON:    {log_path}\n\n"
            "Operacji nie można cofnąć (pliki robocze .py i dane pozostaną nietknięte)."
        ),
        "done_title": "Wynik czyszczenia cache",
        "done_ok_body": (
            "Czyszczenie zakończone pomyślnie.\n\n"
            "  Usunięte katalogi: {dirs}\n"
            "  Usunięte pliki:    {files}\n"
            "  Zwolnione miejsce: {size}\n"
            "  Dziennik JSON:     {log_status}"
        ),
        "done_partial_body": (
            "Czyszczenie zakończone z błędami.\n\n"
            "  Usunięte katalogi: {dirs}\n"
            "  Usunięte pliki:    {files}\n"
            "  Nieudane pozycje:  {failed}\n"
            "  Zwolnione miejsce: {size}\n"
            "  Dziennik JSON:     {log_status}"
        ),
        "done_empty_body": "Brak plików cache do usunięcia.",
        "status_ready": "Gotowe (wykonano skanowanie katalogu projektu).",
        "status_scanned": "Odświeżono skanowanie ({time}).",
        "status_cleaning": "Trwa usuwanie __pycache__ i zapisywanie dziennika JSON...",
        "status_done": "Zakończono — zwolniono {size}.",
        "status_no_cache": "Brak katalogów __pycache__ oraz plików .pyc/.pyo do usunięcia.",
        "cli_ask_clean": (
            "Czy usunąć {dirs} kat. __pycache__ ({files} pl., {size}) "
            "z '{root}'? [t/N]: "
        ),
        "cli_yes_values": ("t", "tak", "y", "yes"),
        "cli_skipped": "Operacja anulowana — nic nie zostało usunięte.",
        "cli_aborted": "\nOperacja została przerwana przez użytkownika.",
        "cli_nothing": "Brak plików cache do usunięcia.",
        "cli_cleaning": "Trwa czyszczenie pamięci podręcznej...",
        "cli_log_written": "Zapisano operację w JSON: {path} (wpis #{entry_id}).",
        "cli_log_error": "Nie udało się zapisać dziennika JSON: {err}",
        "tk_missing_fallback": "Moduł tkinter jest niedostępny — uruchomiono tryb konsolowy.",
        "gui_fallback": "Środowisko graficzne jest niedostępne — uruchomiono tryb konsolowy.",
        "err_invalid_root": "Błąd: nieprawidłowy katalog główny: {path}",
    },
    "en": {
        "title": "SAKS Beta — Cache Cleaner",
        "badge": "CACHE",
        "session_title": "SAKS Beta — Login Required",
        "session_missing_body": (
            "No active session key (SAKS_SESSION_KEY) was detected.\n"
            "This module must be launched through the main entry script login.py.\n\n"
            "Do you want to launch login.py now?"
        ),
        "session_cli_prompt": (
            "No active session key (SAKS_SESSION_KEY) detected. "
            "Launch login.py now? [y/N]: "
        ),
        "session_cli_error": (
            "Error: missing active session key (SAKS_SESSION_KEY). "
            "Launch this module via login.py."
        ),
        "session_login_missing": "Main entry file not found: {path}",
        "session_launch_error": "Failed to launch login.py: {err}",
        "session_cancelled": (
            "Launch cancelled — this module must be started via login.py."
        ),
        "sec_summary": "PROJECT SUMMARY",
        "sec_dirs": "DETECTED __pycache__ DIRECTORIES",
        "sec_loose": "LOOSE .pyc / .pyo FILES",
        "sec_skipped": "SKIPPED DIRECTORIES",
        "sec_result": "OPERATION RESULT",
        "sec_failed": "DELETION ERRORS",
        "sec_log": "JSON OPERATION LOG",
        "sec_hints": "NOTES",
        "lbl_root": "Root directory:",
        "lbl_log_path": "JSON log file:",
        "lbl_mode": "Mode:",
        "lbl_all_files": "All files:",
        "lbl_all_dirs": "Directories (total):",
        "lbl_all_size": "Total size:",
        "lbl_work_files": "Working files:",
        "lbl_work_dirs": "Working directories:",
        "lbl_work_size": "Size without cache:",
        "lbl_cache_dirs": "__pycache__ dirs:",
        "lbl_cache_files": "Cache files (.pyc/.pyo):",
        "lbl_cache_size": "Cache size:",
        "lbl_cache_share": "Share of total:",
        "lbl_deleted_dirs": "Deleted dirs:",
        "lbl_deleted_files": "Deleted files:",
        "lbl_failed": "Failed items:",
        "lbl_freed": "Space freed:",
        "lbl_remaining": "Remaining cache:",
        "lbl_log_status": "JSON write status:",
        "lbl_log_entry": "Entry number:",
        "mode_preview": "preview (no deletion)",
        "mode_clean": "cleanup completed",
        "mode_dry_run": "dry-run (no deletion)",
        "val_none": "none",
        "val_files_short": "{files} file(s), {size}",
        "val_saved": "saved",
        "val_not_saved": "write error",
        "val_disabled": "disabled (--no-log)",
        "val_not_applicable": "not applicable (preview mode)",
        "hint_rebuild": (
            "Python will recreate __pycache__ directories the next time modules "
            "are imported or executed. This is normal interpreter behavior."
        ),
        "hint_clean_empty": (
            "No __pycache__ directories or loose .pyc/.pyo files were found "
            "in the selected root directory."
        ),
        "hint_skipped_note": (
            "Skipped VCS folders, node_modules, symlinks/junctions, and "
            "virtual environments (pyvenv.cfg)."
        ),
        "hint_failed_note": (
            "Some items could not be deleted (e.g., permission denied or locked "
            "by another process). Check details above and in the JSON log."
        ),
        "hint_corrupt_log": (
            "The existing JSON log was corrupted — a backup was created "
            "({backup}) and a new log was started."
        ),
        "btn_scan": "Scan",
        "btn_clean": "Clean cache",
        "btn_copy": "Copy report",
        "btn_close": "Close",
        "copy_ok": "Report copied to clipboard.",
        "confirm_clean_title": "Confirm cache cleanup",
        "confirm_clean_body": (
            "Delete the detected Python cache from the directory below?\n\n"
            "  Directory:      {root}\n"
            "  Directories:    {dirs} (__pycache__)\n"
            "  Files (total):  {files}\n"
            "  Size:           {size}\n"
            "  JSON log:       {log_path}\n\n"
            "This action cannot be undone (source .py files and data remain untouched)."
        ),
        "done_title": "Cache cleanup result",
        "done_ok_body": (
            "Cleanup completed successfully.\n\n"
            "  Deleted dirs:  {dirs}\n"
            "  Deleted files: {files}\n"
            "  Space freed:   {size}\n"
            "  JSON log:      {log_status}"
        ),
        "done_partial_body": (
            "Cleanup completed with errors.\n\n"
            "  Deleted dirs:  {dirs}\n"
            "  Deleted files: {files}\n"
            "  Failed items:  {failed}\n"
            "  Space freed:   {size}\n"
            "  JSON log:      {log_status}"
        ),
        "done_empty_body": "No cache files to remove.",
        "status_ready": "Ready (project directory scanned).",
        "status_scanned": "Scan refreshed ({time}).",
        "status_cleaning": "Deleting __pycache__ and saving JSON log...",
        "status_done": "Completed — freed {size}.",
        "status_no_cache": "No __pycache__ directories or .pyc/.pyo files to remove.",
        "cli_ask_clean": (
            "Remove {dirs} __pycache__ dir(s) ({files} file(s), {size}) "
            "from '{root}'? [y/N]: "
        ),
        "cli_yes_values": ("y", "yes"),
        "cli_skipped": "Operation canceled — nothing was deleted.",
        "cli_aborted": "\nOperation interrupted by user.",
        "cli_nothing": "No cache files to remove.",
        "cli_cleaning": "Cleaning Python cache...",
        "cli_log_written": "Operation saved to JSON: {path} (entry #{entry_id}).",
        "cli_log_error": "Failed to write JSON log: {err}",
        "tk_missing_fallback": "tkinter module is unavailable — switching to console mode.",
        "gui_fallback": "Graphical display is unavailable — switching to console mode.",
        "err_invalid_root": "Error: invalid root directory: {path}",
    },
}


def _normalize_lang(raw: Optional[str]) -> Optional[str]:
    """
    PL: Normalizuje kod języka (pl / en).
    EN: Normalizes a language code (pl / en).
    """
    if not raw:
        return None
    token = raw.strip().lower()
    if token.startswith("en"):
        return "en"
    if token.startswith("pl"):
        return "pl"
    return None


def _read_config_lang() -> Optional[str]:
    """
    PL: Próbuje odczytać domyślny język z pliku konfiguracyjnego SAKS Beta.
    EN: Attempts to read the default language from the SAKS Beta config file.
    """
    try:
        if CONFIG_PATH.is_file():
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return _normalize_lang(str(data.get("language", "")))
    except (OSError, ValueError):
        pass
    return None


def _resolve_lang(lang_opt: Optional[str], lang_pos: Optional[str]) -> str:
    """
    PL: Wybiera język na podstawie flagi, argumentu pozycyjnego, SAKS_LANG lub konfiguracji.
    EN: Selects language from flag, positional argument, SAKS_LANG, or config file.
    """
    for candidate in (lang_opt, lang_pos, os.environ.get("SAKS_LANG"), _read_config_lang()):
        normalized = _normalize_lang(candidate)
        if normalized:
            return normalized
    return "pl"


def _has_valid_session_key() -> bool:
    """
    PL: Sprawdza obecność klucza sesji SAKS_SESSION_KEY ustawionego przez login.py.
    EN: Checks whether the SAKS_SESSION_KEY environment variable is set by login.py.
    """
    return bool(os.environ.get("SAKS_SESSION_KEY", "").strip())


def _launch_login(lang: str, wait: bool = False) -> tuple[bool, Optional[str]]:
    """
    PL: Uruchamia główny plik startowy login.py z katalogu głównego projektu.
    EN: Launches the main login.py entry script from the project root directory.
    """
    t = UI_TEXTS[lang]
    if not LOGIN_PATH.is_file():
        return False, t["session_login_missing"].format(path=str(LOGIN_PATH))
    try:
        if wait:
            subprocess.run(
                [sys.executable, str(LOGIN_PATH)],
                cwd=str(BASE_DIR),
                check=False,
            ) # nosec B603
        else:
            subprocess.Popen(
                [sys.executable, str(LOGIN_PATH)],
                cwd=str(BASE_DIR),
            ) # nosec B603
    except OSError as err:
        return False, t["session_launch_error"].format(err=err)
    return True, None


def _verify_session_key(
    lang: str,
    parent: Any = None,
    force_cli: bool = False,
    json_stdout: bool = False,
) -> bool:
    """
    PL: Blokuje uruchomienie modułu bez aktywnego klucza SAKS_SESSION_KEY.
        Przy braku klucza wyświetla komunikat i proponuje uruchomienie login.py.
    EN: Blocks execution without an active SAKS_SESSION_KEY.
        If missing, notifies the user and offers to launch login.py.
    """
    if _has_valid_session_key():
        return True

    active_lang = _normalize_lang(lang) or "pl"
    t = UI_TEXTS[active_lang]

    if json_stdout:
        print(
            json.dumps(
                {
                    "status": "error",
                    "error": "missing_session_key",
                    "message": t["session_cli_error"],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return False

    if TK_AVAILABLE and not force_cli:
        temp_root = None
        dialog_parent = parent
        try:
            if dialog_parent is None:
                temp_root = tk.Tk()
                temp_root.withdraw()
                dialog_parent = temp_root

            if not LOGIN_PATH.is_file():
                messagebox.showerror(
                    t["session_title"],
                    t["session_login_missing"].format(path=str(LOGIN_PATH)),
                    parent=dialog_parent,
                )
                return False

            launch = messagebox.askyesno(
                t["session_title"],
                t["session_missing_body"],
                parent=dialog_parent,
            )
            if launch:
                ok, err = _launch_login(active_lang, wait=False)
                if not ok and err:
                    messagebox.showerror(t["session_title"], err, parent=dialog_parent)
            return False
        except tk.TclError:
            pass
        finally:
            if temp_root is not None:
                try:
                    temp_root.destroy()
                except tk.TclError:
                    pass

    print(t["session_cli_error"])
    if not sys.stdin.isatty():
        return False
    if not LOGIN_PATH.is_file():
        print(t["session_login_missing"].format(path=str(LOGIN_PATH)))
        return False
    try:
        answer = input(t["session_cli_prompt"]).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print(t["cli_aborted"])
        return False

    if answer in t["cli_yes_values"]:
        ok, err = _launch_login(active_lang, wait=True)
        if not ok and err:
            print(err)
    else:
        print(t["session_cancelled"])
    return False


def _format_bytes(num_bytes: int) -> str:
    """
    PL: Formatuje liczbę bajtów w jednostkach binarnych (B / KB / MB / GB).
    EN: Formats a byte count using binary units (B / KB / MB / GB).
    """
    if num_bytes < 1024:
        return "{} B".format(num_bytes)
    if num_bytes < 1024 * 1024:
        return "{:.2f} KB".format(num_bytes / 1024)
    if num_bytes < 1024 * 1024 * 1024:
        return "{:.2f} MB".format(num_bytes / (1024 * 1024))
    return "{:.2f} GB".format(num_bytes / (1024 * 1024 * 1024))


def _is_link_or_junction(path: Path) -> bool:
    """
    PL: Wykrywa dowiązania symboliczne i punkty dowiązania (junction) na Windows.
    EN: Detects symbolic links and Windows directory junctions.
    """
    try:
        if path.is_symlink():
            return True
        is_junction = getattr(os.path, "isjunction", None)
        if callable(is_junction) and is_junction(path):
            return True
        if os.name == "nt":
            st = os.lstat(path)
            reparse_tag = getattr(st, "st_reparse_tag", 0)
            # IO_REPARSE_TAG_MOUNT_POINT (0xA0000003) / IO_REPARSE_TAG_SYMLINK (0xA000000C)
            if reparse_tag in (0xA0000003, 0xA000000C):
                return True
    except OSError:
        return True
    return False


def _is_inside_root(target: Path, root_resolved: Path) -> bool:
    """
    PL: Sprawdza, czy ścieżka leży ściśle wewnątrz katalogu głównego (nigdy poza nim).
    EN: Verifies that a target path resides strictly inside the resolved root directory.
    """
    try:
        resolved = target.resolve(strict=False)
        return resolved != root_resolved and resolved.is_relative_to(root_resolved)
    except (OSError, ValueError):
        return False


def _measure_dir(dir_path: Path) -> tuple[int, int, int]:
    """
    PL: Zlicza (pliki, katalogi_z_samym_sobą, bajty) bez podążania za symlinkami.
    EN: Counts (files, dirs_including_self, bytes) without following symlinks.
    """
    files_count = 0
    dirs_count = 1
    bytes_total = 0

    for current, subdirs, files in os.walk(dir_path, topdown=True, followlinks=False):
        current_path = Path(current)
        safe_subdirs: list[str] = []
        for name in subdirs:
            sub_path = current_path / name
            if _is_link_or_junction(sub_path):
                continue
            safe_subdirs.append(name)
            dirs_count += 1
        subdirs[:] = safe_subdirs

        for fname in files:
            fpath = current_path / fname
            files_count += 1
            try:
                bytes_total += fpath.lstat().st_size
            except OSError:
                pass

    return files_count, dirs_count, bytes_total


@dataclass
class CacheDirEntry:
    """
    PL: Wykryty katalog __pycache__.
    EN: Detected __pycache__ directory.
    """

    rel_path: str
    abs_path: str
    files: int
    dirs: int
    bytes: int


@dataclass
class CacheFileEntry:
    """
    PL: Wykryty luźny plik .pyc lub .pyo poza __pycache__.
    EN: Detected loose .pyc or .pyo file outside __pycache__.
    """

    rel_path: str
    abs_path: str
    bytes: int


@dataclass
class ScanReport:
    """
    PL: Wynik skanowania katalogu głównego projektu.
    EN: Result of scanning the project root directory.
    """

    root_dir: str
    all_files: int
    all_dirs: int
    all_bytes: int
    working_files: int
    working_dirs: int
    working_bytes: int
    cache_dirs: list[CacheDirEntry]
    loose_files: list[CacheFileEntry]
    skipped_dirs: list[str]
    cache_files_total: int
    cache_tree_dirs_total: int
    cache_bytes_total: int
    cache_percent: float

    @property
    def has_cache(self) -> bool:
        return bool(self.cache_dirs or self.loose_files)


@dataclass
class CleanResult:
    """
    PL: Wynik operacji usuwania cache.
    EN: Result of a cache cleanup operation.
    """

    deleted_dirs: list[dict[str, Any]]
    deleted_loose_files: list[dict[str, Any]]
    failed_items: list[dict[str, str]]
    deleted_files_count: int
    freed_bytes: int
    status: str  # ok | partial | empty


@dataclass
class LogSaveResult:
    """
    PL: Wynik zapisu wpisu operacji do pliku dziennika JSON.
    EN: Result of saving an operation entry to the JSON log file.
    """

    enabled: bool
    ok: bool
    log_path: str
    entry_id: Optional[int] = None
    error: Optional[str] = None
    backup_path: Optional[str] = None


def scan_cache(root_dir: Path, include_venv: bool = False) -> ScanReport:
    """
    PL: Skanuje wyłącznie katalog root_dir w poszukiwaniu __pycache__ oraz .pyc/.pyo.
    EN: Scans strictly within root_dir for __pycache__ folders and .pyc/.pyo files.
    """
    root_resolved = root_dir.resolve(strict=True)
    all_files = 0
    all_dirs = 0
    all_bytes = 0
    cache_dirs: list[CacheDirEntry] = []
    loose_files: list[CacheFileEntry] = []
    skipped_dirs: list[str] = []
    cache_tree_dirs_total = 0

    for current, subdirs, files in os.walk(root_resolved, topdown=True, followlinks=False):
        current_path = Path(current)
        next_subdirs: list[str] = []

        for name in sorted(subdirs):
            dpath = current_path / name
            try:
                rel = dpath.relative_to(root_resolved).as_posix()
            except ValueError:
                rel = str(dpath)

            if name == CACHE_DIR_NAME:
                if _is_link_or_junction(dpath) or not _is_inside_root(dpath, root_resolved):
                    skipped_dirs.append(rel)
                    continue
                f_cnt, d_cnt, b_cnt = _measure_dir(dpath)
                all_files += f_cnt
                all_dirs += d_cnt
                all_bytes += b_cnt
                cache_tree_dirs_total += d_cnt
                cache_dirs.append(
                    CacheDirEntry(
                        rel_path=rel,
                        abs_path=str(dpath),
                        files=f_cnt,
                        dirs=d_cnt,
                        bytes=b_cnt,
                    )
                )
                continue

            if name in IGNORED_DIR_NAMES or _is_link_or_junction(dpath):
                skipped_dirs.append(rel)
                continue

            if not include_venv and (dpath / "pyvenv.cfg").is_file():
                skipped_dirs.append(rel)
                continue

            all_dirs += 1
            next_subdirs.append(name)

        subdirs[:] = next_subdirs

        for fname in sorted(files):
            fpath = current_path / fname
            all_files += 1
            size = 0
            try:
                size = fpath.lstat().st_size
            except OSError:
                pass
            all_bytes += size

            if (
                fpath.suffix.lower() in CACHE_FILE_SUFFIXES
                and not _is_link_or_junction(fpath)
                and _is_inside_root(fpath, root_resolved)
            ):
                rel = fpath.relative_to(root_resolved).as_posix()
                loose_files.append(
                    CacheFileEntry(rel_path=rel, abs_path=str(fpath), bytes=size)
                )

    cache_files_total = sum(entry.files for entry in cache_dirs) + len(loose_files)
    cache_bytes_total = sum(entry.bytes for entry in cache_dirs) + sum(
        entry.bytes for entry in loose_files
    )
    working_files = max(0, all_files - cache_files_total)
    working_dirs = max(0, all_dirs - cache_tree_dirs_total)
    working_bytes = max(0, all_bytes - cache_bytes_total)
    cache_percent = (cache_bytes_total / all_bytes * 100.0) if all_bytes > 0 else 0.0

    return ScanReport(
        root_dir=str(root_resolved),
        all_files=all_files,
        all_dirs=all_dirs,
        all_bytes=all_bytes,
        working_files=working_files,
        working_dirs=working_dirs,
        working_bytes=working_bytes,
        cache_dirs=cache_dirs,
        loose_files=loose_files,
        skipped_dirs=skipped_dirs,
        cache_files_total=cache_files_total,
        cache_tree_dirs_total=cache_tree_dirs_total,
        cache_bytes_total=cache_bytes_total,
        cache_percent=round(cache_percent, 2),
    )


def _rmtree_force(path: Path) -> None:
    """
    PL: Usuwa katalog __pycache__, zdejmując atrybut tylko-do-odczytu przy PermissionError.
    EN: Removes a __pycache__ directory, clearing read-only attributes on PermissionError.
    """

    def _handle_readonly(
        func: Callable[[str], Any],
        target_path: str,
        exc: BaseException,
    ) -> None:
        if isinstance(exc, PermissionError):
            try:
                os.chmod(target_path, stat.S_IWRITE | stat.S_IREAD)
                func(target_path)
                return
            except OSError:
                pass
        raise exc

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_handle_readonly)
    else:
        def _onerror(
            func: Callable[[str], Any],
            target_path: str,
            exc_info: Any,
        ) -> None:
            _handle_readonly(func, target_path, exc_info[1])

        shutil.rmtree(path, onerror=_onerror)


def delete_cache(scan: ScanReport) -> CleanResult:
    """
    PL: Usuwa wyłącznie katalogi __pycache__ oraz pliki .pyc/.pyo wykryte w scan_cache().
    EN: Deletes strictly the __pycache__ directories and .pyc/.pyo files found by scan_cache().
    """
    if not scan.has_cache:
        return CleanResult(
            deleted_dirs=[],
            deleted_loose_files=[],
            failed_items=[],
            deleted_files_count=0,
            freed_bytes=0,
            status="empty",
        )

    root_resolved = Path(scan.root_dir).resolve(strict=True)
    deleted_dirs: list[dict[str, Any]] = []
    deleted_loose_files: list[dict[str, Any]] = []
    failed_items: list[dict[str, str]] = []
    deleted_files_count = 0
    freed_bytes = 0

    for entry in scan.cache_dirs:
        target = Path(entry.abs_path)
        if not target.exists():
            continue
        if (
            target.name != CACHE_DIR_NAME
            or _is_link_or_junction(target)
            or not _is_inside_root(target, root_resolved)
        ):
            failed_items.append(
                {
                    "path": entry.rel_path,
                    "type": "dir",
                    "error": "Safety check rejected path.",
                }
            )
            continue
        try:
            _rmtree_force(target)
            deleted_dirs.append(
                {
                    "path": entry.rel_path,
                    "files": entry.files,
                    "bytes": entry.bytes,
                }
            )
            deleted_files_count += entry.files
            freed_bytes += entry.bytes
        except OSError as err:
            failed_items.append(
                {"path": entry.rel_path, "type": "dir", "error": str(err)}
            )

    for fentry in scan.loose_files:
        target = Path(fentry.abs_path)
        if not target.exists():
            continue
        if (
            target.suffix.lower() not in CACHE_FILE_SUFFIXES
            or _is_link_or_junction(target)
            or not _is_inside_root(target, root_resolved)
        ):
            failed_items.append(
                {
                    "path": fentry.rel_path,
                    "type": "file",
                    "error": "Safety check rejected path.",
                }
            )
            continue
        try:
            try:
                target.unlink()
            except PermissionError:
                os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
                target.unlink()
            deleted_loose_files.append(
                {"path": fentry.rel_path, "bytes": fentry.bytes}
            )
            deleted_files_count += 1
            freed_bytes += fentry.bytes
        except OSError as err:
            failed_items.append(
                {"path": fentry.rel_path, "type": "file", "error": str(err)}
            )

    if failed_items:
        status = "partial"
    elif deleted_dirs or deleted_loose_files:
        status = "ok"
    else:
        status = "empty"

    return CleanResult(
        deleted_dirs=deleted_dirs,
        deleted_loose_files=deleted_loose_files,
        failed_items=failed_items,
        deleted_files_count=deleted_files_count,
        freed_bytes=freed_bytes,
        status=status,
    )


def build_operation_payload(
    scan: ScanReport,
    result: Optional[CleanResult],
    lang: str,
    dry_run: bool,
    after_scan: Optional[ScanReport] = None,
) -> dict[str, Any]:
    """
    PL: Tworzy ustrukturyzowany słownik wpisu operacji do zapisu lub wyjścia JSON.
    EN: Builds a structured operation record dictionary for JSON logging or stdout.
    """
    mode = "dry_run" if dry_run else "clean"
    status = "preview" if result is None else result.status

    payload: dict[str, Any] = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": mode,
        "dry_run": dry_run,
        "status": status,
        "language": lang,
        "root_dir": scan.root_dir,
        "python_version": platform.python_version(),
        "platform": "{} {} ({})".format(
            platform.system(), platform.release(), platform.machine() or "unknown"
        ).strip(),
        "before": {
            "all_files": scan.all_files,
            "all_dirs": scan.all_dirs,
            "all_bytes": scan.all_bytes,
            "working_files": scan.working_files,
            "working_dirs": scan.working_dirs,
            "working_bytes": scan.working_bytes,
            "cache_dirs": len(scan.cache_dirs),
            "cache_files": scan.cache_files_total,
            "cache_bytes": scan.cache_bytes_total,
            "cache_percent": scan.cache_percent,
        },
        "skipped_dirs": scan.skipped_dirs,
    }

    if result is None:
        payload["detected_dirs"] = [
            {"path": d.rel_path, "files": d.files, "bytes": d.bytes}
            for d in scan.cache_dirs
        ]
        payload["detected_loose_files"] = [
            {"path": f.rel_path, "bytes": f.bytes} for f in scan.loose_files
        ]
    else:
        payload["result"] = {
            "deleted_dirs_count": len(result.deleted_dirs),
            "deleted_loose_files_count": len(result.deleted_loose_files),
            "deleted_files_total": result.deleted_files_count,
            "failed_count": len(result.failed_items),
            "freed_bytes": result.freed_bytes,
            "freed_human": _format_bytes(result.freed_bytes),
        }
        payload["deleted_dirs"] = result.deleted_dirs
        payload["deleted_loose_files"] = result.deleted_loose_files
        payload["failed_items"] = result.failed_items

    if after_scan is not None:
        payload["after"] = {
            "all_files": after_scan.all_files,
            "all_dirs": after_scan.all_dirs,
            "all_bytes": after_scan.all_bytes,
            "remaining_cache_dirs": len(after_scan.cache_dirs),
            "remaining_cache_files": after_scan.cache_files_total,
            "remaining_cache_bytes": after_scan.cache_bytes_total,
        }

    return payload


def save_json_log(
    log_path: Path,
    operation: dict[str, Any],
    enabled: bool = True,
) -> LogSaveResult:
    """
    PL: Atomowo dopisuje wpis operacji do pliku dziennika JSON (limit MAX_LOG_ENTRIES).
    EN: Atomically appends an operation entry to the JSON log file (capped at MAX_LOG_ENTRIES).
    """
    if not enabled:
        return LogSaveResult(enabled=False, ok=False, log_path=str(log_path))

    backup_path: Optional[str] = None
    doc: dict[str, Any] = {
        "schema_version": LOG_SCHEMA_VERSION,
        "system": "SAKS Beta",
        "module": "tools/cache_clean.py",
        "operations": [],
    }

    if log_path.exists():
        try:
            raw = log_path.read_text(encoding="utf-8")
            if raw.strip():
                loaded = json.loads(raw)
                if isinstance(loaded, dict) and isinstance(loaded.get("operations"), list):
                    doc = loaded
                    doc.setdefault("schema_version", LOG_SCHEMA_VERSION)
                    doc.setdefault("system", "SAKS Beta")
                    doc.setdefault("module", "tools/cache_clean.py")
                else:
                    raise ValueError("Invalid JSON log structure.")
        except (OSError, ValueError):
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            bak = log_path.with_name("{}.{}.bak".format(log_path.name, stamp))
            try:
                shutil.copy2(log_path, bak)
                backup_path = str(bak)
            except OSError:
                pass

    ops: list[Any] = doc["operations"]
    max_id = 0
    for item in ops:
        if isinstance(item, dict):
            item_id = item.get("id")
            if isinstance(item_id, int) and item_id > max_id:
                max_id = item_id

    entry_id = max_id + 1
    entry_with_id = {"id": entry_id, **operation}
    ops.append(entry_with_id)
    if len(ops) > MAX_LOG_ENTRIES:
        doc["operations"] = ops[-MAX_LOG_ENTRIES:]

    tmp_path = log_path.with_name("{}.tmp".format(log_path.name))
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(doc, indent=2, ensure_ascii=False)
        tmp_path.write_text(serialized + "\n", encoding="utf-8")
        os.replace(tmp_path, log_path)
    except OSError as err:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        return LogSaveResult(
            enabled=True,
            ok=False,
            log_path=str(log_path),
            error=str(err),
            backup_path=backup_path,
        )

    return LogSaveResult(
        enabled=True,
        ok=True,
        log_path=str(log_path),
        entry_id=entry_id,
        backup_path=backup_path,
    )


def _build_report_segments(
    scan: ScanReport,
    lang: str,
    log_path: Path,
    clean_result: Optional[CleanResult] = None,
    after_scan: Optional[ScanReport] = None,
    log_result: Optional[LogSaveResult] = None,
    dry_run: bool = False,
) -> list[tuple[str, Optional[str]]]:
    """
    PL: Buduje kolorowane segmenty raportu tekstowego dla GUI oraz trybu CLI.
    EN: Builds tagged text report segments for GUI and CLI output.
    """
    t = UI_TEXTS[lang]
    if clean_result is not None:
        mode_text = t["mode_clean"]
    elif dry_run:
        mode_text = t["mode_dry_run"]
    else:
        mode_text = t["mode_preview"]

    cache_tag = "warn" if scan.has_cache else "ok"

    seg: list[tuple[str, Optional[str]]] = [
        ("{:<24} {}\n".format(t["lbl_root"], scan.root_dir), "muted"),
        ("{:<24} {}\n".format(t["lbl_log_path"], str(log_path)), "muted"),
        ("{:<24} {}\n\n".format(t["lbl_mode"], mode_text), "doc"),
        ("=== {} ===\n".format(t["sec_summary"]), "heading"),
        ("{:<24} {}\n".format(t["lbl_all_files"], scan.all_files), "doc"),
        ("{:<24} {}\n".format(t["lbl_all_dirs"], scan.all_dirs), "doc"),
        (
            "{:<24} {} ({} B)\n".format(
                t["lbl_all_size"], _format_bytes(scan.all_bytes), scan.all_bytes
            ),
            "doc",
        ),
        ("{:<24} {}\n".format(t["lbl_work_files"], scan.working_files), "doc"),
        ("{:<24} {}\n".format(t["lbl_work_dirs"], scan.working_dirs), "doc"),
        (
            "{:<24} {} ({} B)\n".format(
                t["lbl_work_size"], _format_bytes(scan.working_bytes), scan.working_bytes
            ),
            "ok",
        ),
        ("{:<24} {}\n".format(t["lbl_cache_dirs"], len(scan.cache_dirs)), cache_tag),
        ("{:<24} {}\n".format(t["lbl_cache_files"], scan.cache_files_total), cache_tag),
        (
            "{:<24} {} ({} B)\n".format(
                t["lbl_cache_size"],
                _format_bytes(scan.cache_bytes_total),
                scan.cache_bytes_total,
            ),
            cache_tag,
        ),
        ("{:<24} {:.1f}%\n\n".format(t["lbl_cache_share"], scan.cache_percent), cache_tag),
    ]

    seg.append(("=== {} ===\n".format(t["sec_dirs"]), "heading"))
    if not scan.cache_dirs:
        seg.append(("  • {}\n".format(t["val_none"]), "muted"))
    else:
        for entry in scan.cache_dirs:
            info = t["val_files_short"].format(
                files=entry.files, size=_format_bytes(entry.bytes)
            )
            seg.append(("  • {} ({})\n".format(entry.rel_path, info), "warn"))
    seg.append(("\n", None))

    if scan.loose_files:
        seg.append(("=== {} ===\n".format(t["sec_loose"]), "heading"))
        for fentry in scan.loose_files:
            seg.append(
                ("  • {} ({})\n".format(fentry.rel_path, _format_bytes(fentry.bytes)), "warn")
            )
        seg.append(("\n", None))

    if scan.skipped_dirs:
        seg.append(("=== {} ===\n".format(t["sec_skipped"]), "heading"))
        for rel in scan.skipped_dirs:
            seg.append(("  • {}\n".format(rel), "muted"))
        seg.append(("\n", None))

    if clean_result is not None:
        seg.append(("=== {} ===\n".format(t["sec_result"]), "heading"))
        seg.append(
            ("{:<24} {}\n".format(t["lbl_deleted_dirs"], len(clean_result.deleted_dirs)), "ok")
        )
        seg.append(
            ("{:<24} {}\n".format(t["lbl_deleted_files"], clean_result.deleted_files_count), "ok")
        )
        seg.append(
            (
                "{:<24} {}\n".format(
                    t["lbl_failed"], len(clean_result.failed_items)
                ),
                "danger" if clean_result.failed_items else "ok",
            )
        )
        seg.append(
            (
                "{:<24} {} ({} B)\n".format(
                    t["lbl_freed"],
                    _format_bytes(clean_result.freed_bytes),
                    clean_result.freed_bytes,
                ),
                "ok",
            )
        )
        if after_scan is not None:
            rem_tag = "warn" if after_scan.has_cache else "ok"
            seg.append(
                (
                    "{:<24} {} / {} ({})\n".format(
                        t["lbl_remaining"],
                        len(after_scan.cache_dirs),
                        after_scan.cache_files_total,
                        _format_bytes(after_scan.cache_bytes_total),
                    ),
                    rem_tag,
                )
            )
        seg.append(("\n", None))

        if clean_result.failed_items:
            seg.append(("=== {} ===\n".format(t["sec_failed"]), "heading"))
            for item in clean_result.failed_items:
                seg.append(
                    ("  • {} ({}): {}\n".format(item["path"], item["type"], item["error"]), "danger")
                )
            seg.append(("\n", None))

    seg.append(("=== {} ===\n".format(t["sec_log"]), "heading"))
    if log_result is None:
        seg.append(("{:<24} {}\n\n".format(t["lbl_log_status"], t["val_not_applicable"]), "muted"))
    elif not log_result.enabled:
        seg.append(("{:<24} {}\n\n".format(t["lbl_log_status"], t["val_disabled"]), "muted"))
    elif log_result.ok:
        seg.append(("{:<24} {}\n".format(t["lbl_log_status"], t["val_saved"]), "ok"))
        seg.append(("{:<24} #{}\n\n".format(t["lbl_log_entry"], log_result.entry_id), "ok"))
    else:
        seg.append(
            (
                "{:<24} {} ({})\n\n".format(
                    t["lbl_log_status"], t["val_not_saved"], log_result.error or "?"
                ),
                "danger",
            )
        )

    seg.append(("=== {} ===\n".format(t["sec_hints"]), "heading"))
    if not scan.has_cache and clean_result is None:
        seg.append(("  • {}\n".format(t["hint_clean_empty"]), "ok"))
    if clean_result is not None and clean_result.failed_items:
        seg.append(("  • {}\n".format(t["hint_failed_note"]), "warn"))
    if log_result is not None and log_result.backup_path:
        seg.append(
            ("  • {}\n".format(t["hint_corrupt_log"].format(backup=log_result.backup_path)), "warn")
        )
    if scan.skipped_dirs:
        seg.append(("  • {}\n".format(t["hint_skipped_note"]), "muted"))
    seg.append(("  • {}\n".format(t["hint_rebuild"]), "muted"))

    return seg


def format_report(
    scan: ScanReport,
    lang: str,
    log_path: Path,
    clean_result: Optional[CleanResult] = None,
    after_scan: Optional[ScanReport] = None,
    log_result: Optional[LogSaveResult] = None,
    dry_run: bool = False,
) -> str:
    """
    PL: Zwraca tekstowy raport skanowania lub czyszczenia pamięci podręcznej.
    EN: Returns the plain-text scan or cleanup report.
    """
    return "".join(
        chunk
        for chunk, _tag in _build_report_segments(
            scan,
            lang,
            log_path=log_path,
            clean_result=clean_result,
            after_scan=after_scan,
            log_result=log_result,
            dry_run=dry_run,
        )
    ).rstrip()


def _select_fonts() -> tuple[str, str]:
    """
    PL: Dobiera systemowe czcionki interfejsu i monospace dla Windows, macOS i Linux.
    EN: Selects system UI and monospace fonts for Windows, macOS, and Linux.
    """
    if sys.platform == "win32":
        return "Segoe UI", "Consolas"
    if sys.platform == "darwin":
        return "Helvetica", "Menlo"
    return "DejaVu Sans", "DejaVu Sans Mono"


class _FlatButton:
    """
    PL: Wieloplatformowy przycisk ciemnego motywu (spójny w Windows, Linux i macOS).
    EN: Cross-platform dark-theme button (consistent across Windows, Linux, and macOS).
    """

    def __init__(
        self,
        parent: Any,
        text: str,
        command: Callable[[], None],
        ui_font: str,
        primary: bool = False,
        warn: bool = False,
        width: int = 15,
    ) -> None:
        self._command = command
        self._enabled = True
        self._hovered = False

        if primary:
            self._base_bg = PALETTE["accent_soft"]
            self._hover_bg = "#254975"
            self._fg = PALETTE["accent"]
            self._border = PALETTE["accent"]
        elif warn:
            self._base_bg = PALETTE["warn_soft"]
            self._hover_bg = "#4d3c1b"
            self._fg = PALETTE["warn"]
            self._border = PALETTE["warn"]
        else:
            self._base_bg = PALETTE["bg_btn"]
            self._hover_bg = PALETTE["bg_btn_hover"]
            self._fg = PALETTE["text_primary"]
            self._border = PALETTE["border"]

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
                fg=PALETTE["text_primary"] if entered else PALETTE["text_muted"],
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
    PL: Ustawia rozmiar okna i centruje je względem okna nadrzędnego lub ekranu.
    EN: Sets window dimensions and centers it relative to the parent window or screen.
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


def _open_gui(
    parent: Any,
    lang: str,
    root_dir: Path = BASE_DIR,
    log_path: Path = DEFAULT_LOG_PATH,
    save_log: bool = True,
    include_venv: bool = False,
) -> None:
    """
    PL: Buduje i wyświetla okno czyszczenia cache w bibliotece tkinter.
    EN: Builds and displays the cache cleaner window using tkinter.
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
        "CacheClean.Vertical.TScrollbar",
        background=PALETTE["bg_btn"],
        troughcolor=PALETTE["bg_editor"],
        bordercolor=PALETTE["border"],
        arrowcolor=PALETTE["text_muted"],
        relief="flat",
    )

    state: dict[str, Any] = {
        "lang": initial_lang,
        "scan": None,
        "clean_result": None,
        "after_scan": None,
        "log_result": None,
        "report_text": "",
        "busy": False,
        "poll_job": None,
        "status_key": "status_ready",
        "status_arg": None,
    }

    def tr() -> dict[str, Any]:
        return UI_TEXTS[state["lang"]]

    task_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
    status_var = tk.StringVar()

    container = tk.Frame(win, bg=PALETTE["bg_main"], padx=18, pady=15)
    container.pack(fill="both", expand=True)

    # Nagłówek z przełącznikiem języka PL | EN / Header with PL | EN language switcher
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

    tk.Frame(container, bg=PALETTE["accent"], height=2).pack(fill="x", pady=(8, 12))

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
        style="CacheClean.Vertical.TScrollbar",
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

    text_widget.tag_configure("heading", foreground=PALETTE["accent"], font=(mono_font, 9, "bold"))
    text_widget.tag_configure("doc", foreground=PALETTE["text_primary"])
    text_widget.tag_configure("muted", foreground=PALETTE["text_muted"])
    text_widget.tag_configure("ok", foreground=PALETTE["ok"])
    text_widget.tag_configure("warn", foreground=PALETTE["warn"])
    text_widget.tag_configure("danger", foreground=PALETTE["danger"])
    text_widget.configure(state="disabled")

    def on_mousewheel(event: Any) -> str:
        if sys.platform == "darwin":
            units = int(-event.delta)
        else:
            units = int(-event.delta / 120)
            if units == 0:
                units = -1 if event.delta > 0 else 1
        text_widget.yview_scroll(units, "units")
        return "break"

    for target in (win, text_widget):
        target.bind("<MouseWheel>", on_mousewheel)
        target.bind("<Button-4>", lambda _e: (text_widget.yview_scroll(-1, "units"), "break")[1])
        target.bind("<Button-5>", lambda _e: (text_widget.yview_scroll(1, "units"), "break")[1])

    def update_status_text() -> None:
        t = tr()
        key = state["status_key"]
        arg = state["status_arg"]
        if key == "status_scanned" and arg:
            status_var.set(t[key].format(time=arg))
        elif key == "status_done" and arg:
            status_var.set(t[key].format(size=arg))
        else:
            status_var.set(t[key])

    def set_busy(
        busy: bool,
        status_key: Optional[str] = None,
        status_arg: Optional[str] = None,
    ) -> None:
        state["busy"] = busy
        scan_btn.set_enabled(not busy)
        scan: Optional[ScanReport] = state["scan"]
        can_clean = (
            not busy
            and scan is not None
            and scan.has_cache
            and state["clean_result"] is None
        )
        clean_btn.set_enabled(can_clean)
        if status_key is not None:
            state["status_key"] = status_key
            state["status_arg"] = status_arg
            update_status_text()

    def draw_view(preserve_scroll: bool = False) -> None:
        scan: Optional[ScanReport] = state["scan"]
        if scan is None:
            return
        y_first = text_widget.yview()[0] if preserve_scroll else 0.0
        segments = _build_report_segments(
            scan,
            state["lang"],
            log_path=log_path,
            clean_result=state["clean_result"],
            after_scan=state["after_scan"],
            log_result=state["log_result"],
        )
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

    def run_scan(status_key: str = "status_ready", status_arg: Optional[str] = None) -> None:
        if state["busy"]:
            return
        try:
            scan = scan_cache(root_dir, include_venv=include_venv)
        except OSError as err:
            messagebox.showerror(
                "SAKS Beta",
                tr()["err_invalid_root"].format(path="{} ({})".format(root_dir, err)),
                parent=win,
            )
            return

        state["scan"] = scan
        state["clean_result"] = None
        state["after_scan"] = None
        state["log_result"] = None
        draw_view(preserve_scroll=False)
        if not scan.has_cache and status_key == "status_ready":
            set_busy(False, "status_no_cache")
        else:
            set_busy(False, status_key, status_arg)

    def on_scan() -> None:
        if state["busy"]:
            return
        run_scan("status_scanned", datetime.now().strftime("%H:%M:%S"))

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

        while True:
            try:
                kind, payload = task_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "clean_done":
                clean_result, after_scan, log_result = payload
                state["clean_result"] = clean_result
                state["after_scan"] = after_scan
                state["log_result"] = log_result
                draw_view(preserve_scroll=False)
                freed_str = _format_bytes(clean_result.freed_bytes)
                set_busy(False, "status_done", freed_str)

                t = tr()
                if not log_result.enabled:
                    log_status_msg = t["val_disabled"]
                elif log_result.ok:
                    log_status_msg = "{} (#{})".format(t["val_saved"], log_result.entry_id)
                else:
                    log_status_msg = "{}: {}".format(t["val_not_saved"], log_result.error or "?")

                if clean_result.status == "empty":
                    messagebox.showinfo(t["done_title"], t["done_empty_body"], parent=win)
                elif clean_result.failed_items:
                    messagebox.showwarning(
                        t["done_title"],
                        t["done_partial_body"].format(
                            dirs=len(clean_result.deleted_dirs),
                            files=clean_result.deleted_files_count,
                            failed=len(clean_result.failed_items),
                            size=freed_str,
                            log_status=log_status_msg,
                        ),
                        parent=win,
                    )
                else:
                    messagebox.showinfo(
                        t["done_title"],
                        t["done_ok_body"].format(
                            dirs=len(clean_result.deleted_dirs),
                            files=clean_result.deleted_files_count,
                            size=freed_str,
                            log_status=log_status_msg,
                        ),
                        parent=win,
                    )

        if state["busy"] and win.winfo_exists():
            state["poll_job"] = win.after(80, poll_queue)

    def start_clean() -> None:
        scan: Optional[ScanReport] = state["scan"]
        if state["busy"] or scan is None or not scan.has_cache or state["clean_result"] is not None:
            return

        t = tr()
        confirm = messagebox.askyesno(
            t["confirm_clean_title"],
            t["confirm_clean_body"].format(
                root=scan.root_dir,
                dirs=len(scan.cache_dirs),
                files=scan.cache_files_total,
                size=_format_bytes(scan.cache_bytes_total),
                log_path=str(log_path) if save_log else t["val_disabled"],
            ),
            parent=win,
        )
        if not confirm:
            return

        active_lang = state["lang"]
        set_busy(True, "status_cleaning")

        def clean_worker() -> None:
            result = delete_cache(scan)
            try:
                after = scan_cache(root_dir, include_venv=include_venv)
            except OSError:
                after = None
            op_payload = build_operation_payload(
                scan=scan,
                result=result,
                lang=active_lang,
                dry_run=False,
                after_scan=after,
            )
            log_res = save_json_log(log_path, op_payload, enabled=save_log)
            task_queue.put(("clean_done", (result, after, log_res)))

        threading.Thread(target=clean_worker, daemon=True).start()
        state["poll_job"] = win.after(80, poll_queue)

    scan_btn = _FlatButton(btn_bar, "", on_scan, ui_font, width=12)
    scan_btn.pack(side="left", padx=(0, 8))

    clean_btn = _FlatButton(btn_bar, "", start_clean, ui_font, warn=True, width=14)
    clean_btn.pack(side="left", padx=(0, 8))

    copy_btn = _FlatButton(btn_bar, "", copy_report, ui_font, width=15)
    copy_btn.pack(side="left", padx=(0, 8))

    close_btn = _FlatButton(btn_bar, "", win.destroy, ui_font, primary=True, width=12)
    close_btn.pack(side="left")

    def apply_language(new_lang: str, redraw: bool = True) -> None:
        state["lang"] = new_lang
        t = tr()
        win.title(t["title"])
        title_lbl.configure(text=t["title"])
        badge_lbl.configure(text=t["badge"])
        scan_btn.set_text(t["btn_scan"])
        clean_btn.set_text(t["btn_clean"])
        copy_btn.set_text(t["btn_copy"])
        close_btn.set_text(t["btn_close"])
        update_status_text()
        if redraw:
            draw_view(preserve_scroll=True)

    lang_switcher = _LangSwitcher(
        header,
        initial_lang=initial_lang,
        on_change=lambda code: apply_language(code, redraw=True),
        ui_font=ui_font,
    )
    lang_switcher.pack(side="right", padx=(0, 8))

    win.bind("<F5>", lambda _e: on_scan())

    apply_language(initial_lang, redraw=False)
    run_scan()
    text_widget.focus_set()

    if is_root:
        win.mainloop()


def run_cli(
    lang: str = "pl",
    root_dir: Path = BASE_DIR,
    log_path: Path = DEFAULT_LOG_PATH,
    dry_run: bool = False,
    auto_yes: bool = False,
    save_log: bool = True,
    json_stdout: bool = False,
    include_venv: bool = False,
) -> int:
    """
    PL: Uruchamia skanowanie i opcjonalne usuwanie cache w trybie konsolowym.
    EN: Runs cache scanning and optional cleanup in console mode.
    """
    active_lang = _normalize_lang(lang) or "pl"
    t = UI_TEXTS[active_lang]

    try:
        scan = scan_cache(root_dir, include_venv=include_venv)
    except OSError as err:
        print(t["err_invalid_root"].format(path="{} ({})".format(root_dir, err)))
        return 1

    if dry_run or (json_stdout and not auto_yes):
        op_payload = build_operation_payload(
            scan=scan,
            result=None,
            lang=active_lang,
            dry_run=True,
        )
        if json_stdout:
            print(json.dumps(op_payload, indent=2, ensure_ascii=False))
            return 0
        print(
            format_report(
                scan,
                lang=active_lang,
                log_path=log_path,
                dry_run=True,
            )
        )
        return 0

    if not json_stdout:
        print(format_report(scan, lang=active_lang, log_path=log_path))
        print()

    if not scan.has_cache:
        if json_stdout:
            empty_result = delete_cache(scan)
            op_payload = build_operation_payload(
                scan=scan, result=empty_result, lang=active_lang, dry_run=False
            )
            log_res = save_json_log(log_path, op_payload, enabled=save_log)
            op_payload["log_saved"] = log_res.ok
            print(json.dumps(op_payload, indent=2, ensure_ascii=False))
        else:
            print(t["cli_nothing"])
        return 0

    if not auto_yes:
        if not sys.stdin.isatty():
            print(t["cli_skipped"])
            return 0
        try:
            answer = input(
                t["cli_ask_clean"].format(
                    dirs=len(scan.cache_dirs),
                    files=scan.cache_files_total,
                    size=_format_bytes(scan.cache_bytes_total),
                    root=scan.root_dir,
                )
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print(t["cli_aborted"])
            return 0
        if answer not in t["cli_yes_values"]:
            print(t["cli_skipped"])
            return 0

    if not json_stdout:
        print(t["cli_cleaning"])

    clean_result = delete_cache(scan)
    try:
        after_scan = scan_cache(root_dir, include_venv=include_venv)
    except OSError:
        after_scan = None

    op_payload = build_operation_payload(
        scan=scan,
        result=clean_result,
        lang=active_lang,
        dry_run=False,
        after_scan=after_scan,
    )
    log_res = save_json_log(log_path, op_payload, enabled=save_log)

    if json_stdout:
        op_payload["log"] = asdict(log_res)
        print(json.dumps(op_payload, indent=2, ensure_ascii=False))
        return 1 if clean_result.failed_items else 0

    print()
    print(
        format_report(
            scan,
            lang=active_lang,
            log_path=log_path,
            clean_result=clean_result,
            after_scan=after_scan,
            log_result=log_res,
        )
    )
    print()
    if log_res.enabled:
        if log_res.ok:
            print(t["cli_log_written"].format(path=log_res.log_path, entry_id=log_res.entry_id))
        else:
            print(t["cli_log_error"].format(err=log_res.error or "?"))
    return 1 if clean_result.failed_items else 0


def open_cache_clean_pl(parent: Any) -> None:
    """
    PL: Otwiera okno czyszczenia pamięci podręcznej w języku polskim.
    EN: Opens the cache cleaner window in Polish.
    """
    if not _verify_session_key(lang="pl", parent=parent):
        return
    if not TK_AVAILABLE:
        run_cli(lang="pl")
        return
    _open_gui(parent=parent, lang="pl")


def open_cache_clean_en(parent: Any) -> None:
    """
    PL: Otwiera okno czyszczenia pamięci podręcznej w języku angielskim.
    EN: Opens the cache cleaner window in English.
    """
    if not _verify_session_key(lang="en", parent=parent):
        return
    if not TK_AVAILABLE:
        run_cli(lang="en")
        return
    _open_gui(parent=parent, lang="en")


def main(argv: Optional[list[str]] = None) -> int:
    """
    PL: Punkt wejścia CLI/GUI obsługujący wybór języka, ścieżek i trybów pracy.
    EN: CLI/GUI entry point handling language selection, paths, and operating modes.
    """
    parser = argparse.ArgumentParser(
        description="SAKS Beta — Python cache (__pycache__ / .pyc) cleaner (PL / EN)"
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
        "--root",
        default=str(BASE_DIR),
        help="Target project root directory (defaults to parent of tools/)",
    )
    parser.add_argument(
        "--log",
        default=str(DEFAULT_LOG_PATH),
        help="Path to the JSON operation log file",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run in terminal mode without GUI",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan and display report without deleting anything",
    )
    parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip interactive confirmation in CLI mode",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output operation report as JSON (dry-run unless combined with --yes)",
    )
    parser.add_argument(
        "--no-log",
        action="store_true",
        help="Do not write operations to the JSON log file",
    )
    parser.add_argument(
        "--include-venv",
        action="store_true",
        help="Include virtual environments containing pyvenv.cfg",
    )
    args = parser.parse_args(argv)
    lang = _resolve_lang(args.lang_opt, args.lang_pos)
    is_cli_mode = bool(args.cli or args.dry_run or args.json or args.yes)

    if not _verify_session_key(
        lang=lang,
        force_cli=is_cli_mode,
        json_stdout=args.json,
    ):
        return 1

    root_dir = Path(args.root)
    log_path = Path(args.log)
    save_log = not args.no_log

    if is_cli_mode:
        return run_cli(
            lang=lang,
            root_dir=root_dir,
            log_path=log_path,
            dry_run=args.dry_run,
            auto_yes=args.yes,
            save_log=save_log,
            json_stdout=args.json,
            include_venv=args.include_venv,
        )

    if not root_dir.is_dir():
        print(UI_TEXTS[lang]["err_invalid_root"].format(path=root_dir))
        return 1

    if not TK_AVAILABLE:
        print(UI_TEXTS[lang]["tk_missing_fallback"])
        print()
        return run_cli(
            lang=lang,
            root_dir=root_dir,
            log_path=log_path,
            save_log=save_log,
            include_venv=args.include_venv,
        )

    try:
        _open_gui(
            parent=None,
            lang=lang,
            root_dir=root_dir,
            log_path=log_path,
            save_log=save_log,
            include_venv=args.include_venv,
        )
    except tk.TclError:
        print(UI_TEXTS[lang]["gui_fallback"])
        print()
        return run_cli(
            lang=lang,
            root_dir=root_dir,
            log_path=log_path,
            save_log=save_log,
            include_venv=args.include_venv,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())