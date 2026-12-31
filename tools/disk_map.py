#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Module: Disk Usage Map
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)

[PL] Mapa zajętości dysku (100% offline, wyłącznie do odczytu, biblioteka
     standardowa Pythona): szybki skaner folderów i pendrive'ów z podwójnym
     wykresem kołowym (pierścieniowym), mapą bloków (treemap), listą
     największych plików oraz podziałem na kategorie. Nie usuwa ani nie
     modyfikuje żadnych plików.
[EN] Disk Usage Map (100% offline, strictly read-only, Python standard library
     only): fast folder and USB drive scanner with a double-ring donut chart,
     block map (treemap), largest files list, and category breakdown. Never
     modifies or deletes any files.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import argparse
from datetime import datetime
import heapq
import math
import os
from pathlib import Path
import shutil
import stat as stat_mod
import string
import subprocess # nosec B404
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, font as tkfont, ttk


_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "data").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

# Paleta kolorów Obsidian Slate / Obsidian Slate color palette
BG_MAIN = "#11151c"
BG_CARD = "#1a202c"
BG_PANEL = "#0d1117"
BG_INPUT = "#141b26"
FG_TEXT = "#e2e8f0"
FG_MUTED = "#94a3b8"
ACCENT = "#38bdf8"
BTN_GREEN = "#16a34a"
BTN_RED = "#dc2626"
BTN_NEUTRAL = "#2d3748"
BTN_NEUTRAL_HOVER = "#3b475c"
BORDER_COLOR = "#334155"
STATUS_OK = "#4ade80"
STATUS_ERR = "#f87171"
STATUS_WARN = "#fbbf24"
STATUS_INFO = "#93c5fd"
ROW_ALT = "#141a24"
ROW_SEL = "#1e3a5f"

# Kolory zewnętrznego pierścienia (cały nośnik / cały skan)
OUTER_CUR_COLOR = "#38bdf8"
OUTER_USED_COLOR = "#334155"
OUTER_FREE_COLOR = "#15803d"

# Stałe skanera i wizualizacji / Scanner & visualization constants
TOP_FILES_PER_DIR = 60
GLOBAL_TOP_LIMIT = 200
SUBTREE_TOP_LIMIT = 150
MAX_TREEMAP_ITEMS = 120
MIN_TREEMAP_SHARE = 0.0005
MAX_DONUT_SLICES = 10
FILE_ATTR_REPARSE_POINT = 0x0400
LINUX_VIRTUAL_DIRS = {"/proc", "/sys", "/dev", "/run"}

# Kategorie plików: (klucz, kolor pliku, kolor folderu, rozszerzenia)
CATEGORIES = (
    (
        "video", "#be123c", "#9f1239",
        frozenset({
            ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv",
            ".m4v", ".mpg", ".mpeg", ".mts", ".m2ts", ".ts", ".3gp", ".vob",
        }),
    ),
    (
        "image", "#0284c7", "#0369a1",
        frozenset({
            ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg",
            ".tif", ".tiff", ".raw", ".dng", ".pef", ".cr2", ".nef", ".arw",
            ".heic", ".ico", ".psd", ".cpt", ".cdr", ".xcf",
        }),
    ),
    (
        "audio", "#16a34a", "#15803d",
        frozenset({
            ".mp3", ".wav", ".flac", ".ogg", ".aac", ".m4a", ".wma",
            ".opus", ".aiff", ".mid", ".midi", ".ape",
        }),
    ),
    (
        "archive", "#d97706", "#b45309",
        frozenset({
            ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".zst",
            ".iso", ".img", ".dmg", ".cab", ".whl", ".tgz",
        }),
    ),
    (
        "document", "#7c3aed", "#6d28d9",
        frozenset({
            ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
            ".odt", ".ods", ".odp", ".txt", ".md", ".csv", ".json", ".xml",
            ".html", ".htm", ".rtf", ".epub", ".log", ".tex",
        }),
    ),
    (
        "program", "#0d9488", "#0f766e",
        frozenset({
            ".exe", ".msi", ".dll", ".sys", ".bin", ".dat", ".deb", ".rpm",
            ".app", ".apk", ".so", ".pyd", ".pyc", ".pak", ".vdi", ".vmdk",
            ".vhdx", ".drv", ".ocx",
        }),
    ),
    (
        "code", "#4f46e5", "#4338ca",
        frozenset({
            ".py", ".pyw", ".js", ".mjs", ".ts", ".jsx", ".tsx", ".php",
            ".css", ".scss", ".c", ".cpp", ".cc", ".h", ".hpp", ".java",
            ".cs", ".go", ".rs", ".sh", ".bat", ".cmd", ".ps1", ".sql",
            ".yaml", ".yml", ".ini", ".cfg", ".toml", ".htaccess",
        }),
    ),
    ("other", "#64748b", "#475569", frozenset()),
)

NUM_CATS = len(CATEGORIES)
EXT_TO_CAT: dict[str, int] = {}
for _cat_idx, (_ck, _fc, _dc, _exts) in enumerate(CATEGORIES):
    for _ext in _exts:
        EXT_TO_CAT[_ext] = _cat_idx
OTHER_CAT_IDX = NUM_CATS - 1

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": "SAKS Beta — Mapa zajętości dysku",
        "subtitle": "Skaner wyłącznie do odczytu z wykresem kołowym, mapą bloków i listą największych plików (offline)",
        "btn_close": "Zamknij",
        "lbl_drives": "Dyski:",
        "btn_home": "Folder domowy",
        "lbl_path": "Ścieżka:",
        "btn_browse": "Przeglądaj…",
        "btn_scan": "Skanuj",
        "btn_stop": "Zatrzymaj",
        "btn_up": "↑ W górę",
        "btn_open_dir": "Otwórz folder",
        "btn_copy_path": "Kopiuj ścieżkę",
        "btn_copy_report": "Kopiuj raport",
        "view_ring": "Kołowy",
        "view_blocks": "Bloki",
        "kpi_scanned": "Przeskanowano",
        "kpi_files": "Pliki",
        "kpi_dirs": "Foldery",
        "kpi_free": "Wolne na nośniku",
        "kpi_skipped": "pominięte: {n}",
        "tab_items": "Elementy",
        "tab_largest": "Największe pliki",
        "tab_cats": "Kategorie",
        "col_name": "Nazwa",
        "col_size": "Rozmiar",
        "col_pct": "Udział",
        "col_file": "Plik",
        "col_folder": "Folder",
        "cat_video": "Wideo",
        "cat_image": "Obrazy",
        "cat_audio": "Audio",
        "cat_archive": "Archiwa",
        "cat_document": "Dokumenty",
        "cat_program": "Programy",
        "cat_code": "Kod",
        "cat_other": "Inne",
        "lbl_other_files": "[Pozostałe małe pliki: {n}]",
        "lbl_other_items": "[Pozostałe elementy: {n}]",
        "lbl_other_short": "Pozostałe ({n})",
        "ring_items_hdr": "Zawartość folderu",
        "ring_drive_hdr": "Udział w całym nośniku",
        "ring_scan_hdr": "Udział w całym skanie",
        "ring_cur_folder": "Ten folder",
        "ring_other_used": "Reszta zajęta",
        "ring_other_scan": "Reszta skanu",
        "ring_free": "Wolne miejsce",
        "ring_of_drive": "{pct:.1f}% dysku",
        "ring_of_scan": "{pct:.1f}% skanu",
        "disk_bar_idle": "Wybierz dysk lub folder i kliknij „Skanuj” (tryb wyłącznie do odczytu)",
        "disk_bar_fmt": "Nośnik: zajęte {used} / {total}  •  wolne {free}  •  bieżący widok: {view} ({pct:.1f}%)",
        "disk_bar_no_usage": "Bieżący widok: {view} (brak informacji o pojemności woluminu)",
        "hover_default_ring": "Najedź na pierścień lub legendę • Kliknij folder, aby wejść głębiej • PPM: opcje",
        "hover_default_blocks": "Najedź na blok, aby zobaczyć szczegóły • Kliknij folder, aby wejść głębiej • PPM: opcje",
        "hover_fmt": "{kind}: {path}  •  {size}  •  {pct_view:.1f}% widoku ({pct_root:.1f}% skanu){extra}",
        "hover_outer_fmt": "{label}: {size}  •  {pct:.1f}% {scope}",
        "scope_drive": "całego nośnika",
        "scope_scan": "całego skanu",
        "hover_dir": "Folder",
        "hover_file": "Plik",
        "hover_group": "Grupa",
        "hover_files_extra": "  •  {n} plików",
        "canvas_empty": "Wybierz dysk lub folder i kliknij „Skanuj”.\n\nSkaner działa wyłącznie do odczytu — nie usuwa ani nie zmienia plików.",
        "canvas_scanning": "Skanowanie w toku…\n\nPrzeskanowano: {size} ({files} plików, {dirs} folderów)\nMożesz kliknąć „Zatrzymaj”, aby zobaczyć wyniki częściowe.",
        "canvas_zero": "Folder jest pusty lub brak uprawnień do odczytu plików.",
        "ctx_enter": "Wejdź do folderu",
        "ctx_open_sys": "Otwórz folder w systemie",
        "ctx_copy": "Kopiuj pełną ścieżkę",
        "status_ready": "Gotowy • Tryb wyłącznie do odczytu • Backspace cofa w górę, Esc zamyka okno",
        "status_scanning": "Skanowanie: {files} plików • {size} • {path}",
        "status_done": "Gotowe w {sec:.1f} s • {files} plików • {dirs} folderów • {size}",
        "status_done_skip": "Gotowe w {sec:.1f} s • {files} plików • {size} (pominięto bez dostępu: {skip})",
        "status_stopped": "Zatrzymano po {sec:.1f} s — wyniki częściowe: {files} plików • {size}",
        "status_bad_path": "Podana ścieżka nie istnieje lub nie jest folderem.",
        "status_copied_path": "Skopiowano ścieżkę do schowka.",
        "status_copied_report": "Skopiowano raport zajętości dysku do schowka.",
        "status_open_err": "Nie udało się otworzyć folderu: {err}",
        "rep_title": "SAKS Beta — Raport zajętości dysku",
        "rep_root": "Ścieżka skanu",
        "rep_view": "Bieżący widok",
        "rep_date": "Data",
        "rep_cats": "Podział na kategorie",
        "rep_top": "Największe pliki",
        "rep_files_word": "pl.",
    },
    "en": {
        "title": "SAKS Beta — Disk Usage Map",
        "subtitle": "Read-only scanner with donut chart, block map, and largest files list (offline)",
        "btn_close": "Close",
        "lbl_drives": "Drives:",
        "btn_home": "Home Folder",
        "lbl_path": "Path:",
        "btn_browse": "Browse…",
        "btn_scan": "Scan",
        "btn_stop": "Stop",
        "btn_up": "↑ Up",
        "btn_open_dir": "Open Folder",
        "btn_copy_path": "Copy Path",
        "btn_copy_report": "Copy Report",
        "view_ring": "Ring",
        "view_blocks": "Blocks",
        "kpi_scanned": "Scanned Size",
        "kpi_files": "Files",
        "kpi_dirs": "Folders",
        "kpi_free": "Free on Drive",
        "kpi_skipped": "skipped: {n}",
        "tab_items": "Items",
        "tab_largest": "Largest Files",
        "tab_cats": "Categories",
        "col_name": "Name",
        "col_size": "Size",
        "col_pct": "Share",
        "col_file": "File",
        "col_folder": "Folder",
        "cat_video": "Video",
        "cat_image": "Images",
        "cat_audio": "Audio",
        "cat_archive": "Archives",
        "cat_document": "Documents",
        "cat_program": "Programs",
        "cat_code": "Code",
        "cat_other": "Other",
        "lbl_other_files": "[Other small files: {n}]",
        "lbl_other_items": "[Other items: {n}]",
        "lbl_other_short": "Other ({n})",
        "ring_items_hdr": "Folder Contents",
        "ring_drive_hdr": "Share of Entire Drive",
        "ring_scan_hdr": "Share of Full Scan",
        "ring_cur_folder": "This Folder",
        "ring_other_used": "Other Used",
        "ring_other_scan": "Other Scanned",
        "ring_free": "Free Space",
        "ring_of_drive": "{pct:.1f}% of drive",
        "ring_of_scan": "{pct:.1f}% of scan",
        "disk_bar_idle": "Select a drive or folder and click \"Scan\" (strictly read-only)",
        "disk_bar_fmt": "Volume: used {used} / {total}  •  free {free}  •  current view: {view} ({pct:.1f}%)",
        "disk_bar_no_usage": "Current view: {view} (volume capacity unavailable)",
        "hover_default_ring": "Hover the ring or legend • Click a folder to zoom in • Right-click: options",
        "hover_default_blocks": "Hover a block for details • Click a folder to zoom in • Right-click: options",
        "hover_fmt": "{kind}: {path}  •  {size}  •  {pct_view:.1f}% of view ({pct_root:.1f}% of scan){extra}",
        "hover_outer_fmt": "{label}: {size}  •  {pct:.1f}% {scope}",
        "scope_drive": "of drive",
        "scope_scan": "of full scan",
        "hover_dir": "Folder",
        "hover_file": "File",
        "hover_group": "Group",
        "hover_files_extra": "  •  {n} files",
        "canvas_empty": "Select a drive or folder and click \"Scan\".\n\nThis scanner is strictly read-only — it never modifies or deletes files.",
        "canvas_scanning": "Scanning in progress…\n\nScanned: {size} ({files} files, {dirs} folders)\nClick \"Stop\" anytime to inspect partial results.",
        "canvas_zero": "This folder is empty or cannot be read with current permissions.",
        "ctx_enter": "Zoom into folder",
        "ctx_open_sys": "Open folder in system",
        "ctx_copy": "Copy full path",
        "status_ready": "Ready • Read-only mode • Press Backspace to go up, Esc to close",
        "status_scanning": "Scanning: {files} files • {size} • {path}",
        "status_done": "Done in {sec:.1f} s • {files} files • {dirs} folders • {size}",
        "status_done_skip": "Done in {sec:.1f} s • {files} files • {size} (skipped inaccessible: {skip})",
        "status_stopped": "Stopped after {sec:.1f} s — partial results: {files} files • {size}",
        "status_bad_path": "The specified path does not exist or is not a folder.",
        "status_copied_path": "Path copied to clipboard.",
        "status_copied_report": "Disk usage report copied to clipboard.",
        "status_open_err": "Could not open folder: {err}",
        "rep_title": "SAKS Beta — Disk Usage Report",
        "rep_root": "Scan root",
        "rep_view": "Current view",
        "rep_date": "Date",
        "rep_cats": "Category breakdown",
        "rep_top": "Largest files",
        "rep_files_word": "files",
    },
}


def _resolve_lang(explicit_lang=None):
    """
    [PL] Ustala język interfejsu z argumentu funkcji, CLI (--lang) lub zmiennej SAKS_LANG.
    [EN] Resolves UI language from function argument, CLI (--lang), or SAKS_LANG env variable.
    """
    if explicit_lang in ("pl", "en"):
        return explicit_lang

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", default=None)
    args, _ = parser.parse_known_args()

    candidate = (args.lang or os.environ.get("SAKS_LANG") or "pl").strip().lower()
    return "en" if candidate.startswith("en") else "pl"


def _verify_session(parent=None):
    """
    [PL] Strażnik sesji: sprawdza obecność SAKS_SESSION_KEY i pyta o uruchomienie login.py.
    [EN] Session guard: checks for SAKS_SESSION_KEY and prompts to launch login.py.
    """
    if os.environ.get("SAKS_SESSION_KEY", "").strip():
        return True

    from tkinter import messagebox

    temp_root = None
    if parent is None:
        temp_root = tk.Tk()
        temp_root.withdraw()

    try:
        launch_login = messagebox.askyesno(
            "SAKS Beta — Login",
            "Wymagany jest login (login.py). Czy uruchomić teraz?\n\n"
            "Login (login.py) is required. Launch now?",
            parent=parent or temp_root,
        )
        if launch_login:
            login_candidates = [BASE_DIR / "login.py", _SCRIPT_DIR / "login.py"]
            login_script = next((p for p in login_candidates if p.is_file()), None)
            if login_script is not None:
                subprocess.Popen(
                    [sys.executable, str(login_script)],
                    cwd=str(login_script.parent),
                ) # nosec B603
            else:
                messagebox.showerror(
                    "SAKS Beta — Login",
                    "Nie znaleziono pliku login.py.\nlogin.py file not found.",
                    parent=parent or temp_root,
                )
    finally:
        if temp_root is not None:
            temp_root.destroy()

    return False


# --- Funkcje pomocnicze (formatowanie, dyski, kategorie) ---


def _format_bytes(size_bytes: int) -> str:
    """[PL] Formatuje rozmiar w jednostkach binarnych (KB/MB/GB/TB). / [EN] Formats byte size (KB/MB/GB/TB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    val = float(size_bytes)
    for unit in ("KB", "MB", "GB", "TB", "PB"):
        val /= 1024.0
        if val < 1024.0 or unit == "PB":
            if val >= 100.0:
                return f"{val:.0f} {unit}"
            if val >= 10.0:
                return f"{val:.1f} {unit}"
            return f"{val:.2f} {unit}"
    return f"{size_bytes} B"


def _format_int(value: int) -> str:
    """[PL] Formatuje liczbę całkowitą ze spacjami jako separatorem tysięcy. / [EN] Formats integer with spaces."""
    return f"{value:,}".replace(",", " ")


def _classify_ext(filename: str) -> int:
    """[PL] Przypisuje indeks kategorii na podstawie rozszerzenia pliku. / [EN] Maps file extension to category index."""
    dot = filename.rfind(".")
    if dot <= 0:
        return OTHER_CAT_IDX
    ext = filename[dot:].lower()
    return EXT_TO_CAT.get(ext, OTHER_CAT_IDX)


def _normalize_dir_path(raw: str) -> str:
    """[PL] Normalizuje ścieżkę katalogu (obsługuje np. 'C:' na Windowsie). / [EN] Normalizes directory path."""
    cleaned = raw.strip().strip('"').strip("'")
    if not cleaned:
        return ""
    if os.name == "nt" and len(cleaned) == 2 and cleaned[1] == ":" and cleaned[0].isalpha():
        cleaned += "\\"
    return os.path.normpath(os.path.abspath(cleaned))


def _detect_drives() -> list[tuple[str, str]]:
    """
    [PL] Wykrywa dostępne dyski/punkty montowania bez zewnętrznych bibliotek (działa w Python 3.10+).
    [EN] Detects available drives/mount points using stdlib only (Python 3.10+ compatible).
    """
    drives: list[tuple[str, str]] = []

    if os.name == "nt":
        letters: list[str] = []
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            bitmask = kernel32.GetLogicalDrives()
            for idx, ch in enumerate(string.ascii_uppercase):
                if bitmask & (1 << idx):
                    root = f"{ch}:\\"
                    dtype = kernel32.GetDriveTypeW(root)
                    if dtype in (2, 3, 4, 6):
                        letters.append(root)
        except Exception:
            for ch in string.ascii_uppercase[2:]:
                root = f"{ch}:\\"
                if os.path.exists(root):
                    letters.append(root)

        for root in letters:
            try:
                du = shutil.disk_usage(root)
                pct = int(round((du.used / du.total) * 100)) if du.total > 0 else 0
                label = f"{root[:2]} ({pct}%)"
            except OSError:
                continue
            drives.append((label, root))
    else:
        seen: set[str] = set()
        candidates = ["/"]
        for base in ("/Volumes", "/mnt"):
            if os.path.isdir(base):
                try:
                    for entry in sorted(os.scandir(base), key=lambda e: e.name.lower()):
                        if entry.is_dir(follow_symlinks=False):
                            candidates.append(entry.path)
                except OSError:
                    pass
        media_base = "/media"
        if os.path.isdir(media_base):
            try:
                for entry in sorted(os.scandir(media_base), key=lambda e: e.name.lower()):
                    if entry.is_dir(follow_symlinks=False):
                        candidates.append(entry.path)
                        try:
                            for sub in sorted(os.scandir(entry.path), key=lambda e: e.name.lower()):
                                if sub.is_dir(follow_symlinks=False):
                                    candidates.append(sub.path)
                        except OSError:
                            pass
            except OSError:
                pass

        for path in candidates:
            norm = os.path.normpath(path)
            if norm in seen:
                continue
            seen.add(norm)
            try:
                du = shutil.disk_usage(norm)
                pct = int(round((du.used / du.total) * 100)) if du.total > 0 else 0
                name = "/" if norm == "/" else os.path.basename(norm)
                if len(name) > 12:
                    name = name[:11] + "…"
                drives.append((f"{name} ({pct}%)", norm))
            except OSError:
                continue

    return drives[:8]


def _open_folder_in_system(path: str) -> None:
    """[PL] Otwiera folder w systemowym menedżerze plików (nigdy nie uruchamia plików). / [EN] Opens folder in OS file manager."""
    target = path if os.path.isdir(path) else os.path.dirname(path)
    if not target or not os.path.isdir(target):
        raise FileNotFoundError(target or path)

    if os.name == "nt":
        os.startfile(target)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", target]) # nosec B603
    else:
        subprocess.Popen(["xdg-open", target]) # nosec B603


# --- Struktura drzewa i algorytm squarified treemap ---


class DirNode:
    """
    [PL] Kompaktowy węzeł folderu (__slots__ ogranicza zużycie pamięci przy dużych dyskach).
    [EN] Compact directory node (__slots__ keeps memory usage low on large drives).
    """
    __slots__ = (
        "name", "path", "size", "files_count", "dirs_count",
        "subdirs", "top_files", "other_files_size", "other_files_count",
        "cat_sizes", "cat_counts",
    )

    def __init__(self, name: str, path: str):
        self.name = name
        self.path = path
        self.size = 0
        self.files_count = 0
        self.dirs_count = 0
        self.subdirs: list[DirNode] = []
        self.top_files: list[tuple[int, str, str, int]] = []
        self.other_files_size = 0
        self.other_files_count = 0
        self.cat_sizes = [0] * NUM_CATS
        self.cat_counts = [0] * NUM_CATS

    def dominant_cat_idx(self) -> int:
        best_idx = OTHER_CAT_IDX
        best_val = -1
        for i in range(NUM_CATS):
            val = self.cat_sizes[i]
            if val > best_val:
                best_val = val
                best_idx = i
        return best_idx if best_val > 0 else OTHER_CAT_IDX


def _trim_top_files(node: DirNode, limit: int = TOP_FILES_PER_DIR) -> None:
    """[PL] Zachowuje największe pliki bezpośrednie i sumuje resztę. / [EN] Keeps largest direct files, rolls up the rest."""
    if len(node.top_files) <= limit:
        return
    node.top_files.sort(key=lambda item: item[0], reverse=True)
    overflow = node.top_files[limit:]
    node.top_files = node.top_files[:limit]
    node.other_files_count += len(overflow)
    for item in overflow:
        node.other_files_size += item[0]


def _scan_directory_tree(root_path: str, stop_event: threading.Event, progress_cb) -> tuple[DirNode, list[tuple[int, str, str, int]], int, bool]:
    """
    [PL] Iteracyjnie skanuje drzewo katalogów wyłącznie do odczytu (bez rekurencji).
    [EN] Iteratively scans a directory tree in read-only mode (no recursion).
    """
    is_win = os.name == "nt"
    is_posix_root = (not is_win) and (os.path.normpath(root_path) == "/")
    try:
        root_dev = os.stat(root_path, follow_symlinks=False).st_dev
    except OSError:
        root_dev = None

    root_name = root_path if (os.path.dirname(root_path) == root_path) else os.path.basename(root_path)
    root_node = DirNode(name=root_name or root_path, path=root_path)
    stack: list[DirNode] = [root_node]
    order: list[DirNode] = []

    global_heap: list[tuple[int, int, str, str, int]] = []
    heap_seq = 0
    total_bytes = 0
    total_files = 0
    total_dirs = 0
    skipped = 0
    stopped = False
    last_report = time.monotonic()

    while stack:
        if stop_event.is_set():
            stopped = True
            break

        node = stack.pop()
        order.append(node)

        now = time.monotonic()
        if now - last_report >= 0.12:
            progress_cb(total_bytes, total_files, total_dirs, skipped, node.path)
            last_report = now

        try:
            scandir_it = os.scandir(node.path)
        except OSError:
            skipped += 1
            continue

        with scandir_it:
            entry_tick = 0
            while True:
                entry_tick += 1
                if entry_tick >= 200:
                    entry_tick = 0
                    if stop_event.is_set():
                        stopped = True
                        break
                    now = time.monotonic()
                    if now - last_report >= 0.12:
                        progress_cb(total_bytes, total_files, total_dirs, skipped, node.path)
                        last_report = now

                try:
                    entry = next(scandir_it)
                except StopIteration:
                    break
                except OSError:
                    skipped += 1
                    continue

                try:
                    if entry.is_symlink():
                        continue
                    st = entry.stat(follow_symlinks=False)
                except OSError:
                    skipped += 1
                    continue

                mode = st.st_mode
                if stat_mod.S_ISDIR(mode):
                    if is_win and (getattr(st, "st_file_attributes", 0) & FILE_ATTR_REPARSE_POINT):
                        continue
                    if is_posix_root:
                        norm_e = os.path.normpath(entry.path)
                        if norm_e in LINUX_VIRTUAL_DIRS:
                            continue
                        if root_dev is not None and st.st_dev != root_dev:
                            continue
                    child = DirNode(name=entry.name, path=entry.path)
                    node.subdirs.append(child)
                    node.dirs_count += 1
                    total_dirs += 1
                    stack.append(child)
                elif stat_mod.S_ISREG(mode):
                    fsize = st.st_size
                    cat_idx = _classify_ext(entry.name)
                    node.size += fsize
                    node.files_count += 1
                    node.cat_sizes[cat_idx] += fsize
                    node.cat_counts[cat_idx] += 1
                    node.top_files.append((fsize, entry.name, entry.path, cat_idx))
                    if len(node.top_files) > TOP_FILES_PER_DIR * 2:
                        _trim_top_files(node)

                    total_bytes += fsize
                    total_files += 1

                    if fsize > 0:
                        heap_seq += 1
                        if len(global_heap) < GLOBAL_TOP_LIMIT:
                            heapq.heappush(global_heap, (fsize, heap_seq, entry.name, entry.path, cat_idx))
                        elif fsize > global_heap[0][0]:
                            heapq.heapreplace(global_heap, (fsize, heap_seq, entry.name, entry.path, cat_idx))

        if stopped:
            break

    for node in reversed(order):
        _trim_top_files(node)
        node.top_files.sort(key=lambda item: item[0], reverse=True)
        for child in node.subdirs:
            node.size += child.size
            node.files_count += child.files_count
            node.dirs_count += child.dirs_count
            for i in range(NUM_CATS):
                node.cat_sizes[i] += child.cat_sizes[i]
                node.cat_counts[i] += child.cat_counts[i]
        if node.subdirs:
            node.subdirs.sort(key=lambda n: n.size, reverse=True)

    global_top = sorted(
        ((sz, nm, pt, ci) for sz, _sq, nm, pt, ci in global_heap),
        key=lambda item: item[0],
        reverse=True,
    )
    progress_cb(total_bytes, total_files, total_dirs, skipped, root_path)
    return root_node, global_top, skipped, stopped


def _collect_subtree_top_files(root_node: DirNode, limit: int = SUBTREE_TOP_LIMIT) -> list[tuple[int, str, str, int]]:
    """[PL] Zbiera największe pliki w wybranym poddrzewie (iteracyjnie). / [EN] Collects top files in subtree."""
    heap: list[tuple[int, int, str, str, int]] = []
    seq = 0
    stack = [root_node]
    while stack:
        node = stack.pop()
        for fsize, fname, fpath, cat_idx in node.top_files:
            if fsize <= 0:
                continue
            seq += 1
            if len(heap) < limit:
                heapq.heappush(heap, (fsize, seq, fname, fpath, cat_idx))
            elif fsize > heap[0][0]:
                heapq.heapreplace(heap, (fsize, seq, fname, fpath, cat_idx))
        stack.extend(node.subdirs)

    return sorted(((sz, nm, pt, ci) for sz, _sq, nm, pt, ci in heap), key=lambda item: item[0], reverse=True)


def _worst_aspect_ratio(row_areas: list[float], side_len: float) -> float:
    if not row_areas or side_len <= 0.0:
        return float("inf")
    s = sum(row_areas)
    s2 = s * s
    side2 = side_len * side_len
    rmax = max(row_areas)
    rmin = min(row_areas)
    if rmin <= 0.0 or s2 <= 0.0:
        return float("inf")
    return max((side2 * rmax) / s2, s2 / (side2 * rmin))


def _squarify_layout(items: list[dict], x: float, y: float, w: float, h: float) -> list[tuple[float, float, float, float, dict]]:
    """
    [PL] Oblicza prostokąty algorytmem squarified treemap (Bruls, Huizing, van Wijk).
    [EN] Computes squarified treemap rectangles (Bruls, Huizing, van Wijk).
    """
    positive = [it for it in items if it["size"] > 0]
    if not positive or w <= 1.0 or h <= 1.0:
        return []

    positive.sort(key=lambda it: it["size"], reverse=True)
    total_val = float(sum(it["size"] for it in positive))
    if total_val <= 0.0:
        return []

    total_area = w * h
    scaled = [(it, (it["size"] / total_val) * total_area) for it in positive]

    rects: list[tuple[float, float, float, float, dict]] = []
    rx, ry, rw, rh = x, y, w, h
    row: list[tuple[dict, float]] = []

    def _flush(flush_row: list[tuple[dict, float]], is_last: bool) -> None:
        nonlocal rx, ry, rw, rh
        if not flush_row or rw <= 0.0 or rh <= 0.0:
            return
        row_sum = sum(a for _, a in flush_row)
        if row_sum <= 0.0:
            return

        if rw >= rh:
            strip_w = rw if is_last else min(rw, row_sum / rh)
            cur_y = ry
            for idx, (item, area) in enumerate(flush_row):
                if idx == len(flush_row) - 1:
                    ih = max(0.0, (ry + rh) - cur_y)
                else:
                    ih = min((ry + rh) - cur_y, area / strip_w if strip_w > 0 else 0.0)
                if strip_w >= 0.5 and ih >= 0.5:
                    rects.append((rx, cur_y, strip_w, ih, item))
                cur_y += ih
            rx += strip_w
            rw = max(0.0, rw - strip_w)
        else:
            strip_h = rh if is_last else min(rh, row_sum / rw)
            cur_x = rx
            for idx, (item, area) in enumerate(flush_row):
                if idx == len(flush_row) - 1:
                    iw = max(0.0, (rx + rw) - cur_x)
                else:
                    iw = min((rx + rw) - cur_x, area / strip_h if strip_h > 0 else 0.0)
                if iw >= 0.5 and strip_h >= 0.5:
                    rects.append((cur_x, ry, iw, strip_h, item))
                cur_x += iw
            ry += strip_h
            rh = max(0.0, rh - strip_h)

    idx = 0
    n = len(scaled)
    while idx < n:
        item, area = scaled[idx]
        if area <= 0.0:
            idx += 1
            continue
        short_side = min(rw, rh)
        if not row:
            row.append((item, area))
            idx += 1
            continue
        cur_areas = [a for _, a in row]
        if _worst_aspect_ratio(cur_areas + [area], short_side) <= _worst_aspect_ratio(cur_areas, short_side):
            row.append((item, area))
            idx += 1
        else:
            _flush(row, is_last=False)
            row = []

    if row:
        _flush(row, is_last=True)

    return rects


def _annular_sector_points(cx: float, cy: float, r_in: float, r_out: float,
                           start_deg: float, extent_deg: float) -> list[float]:
    """
    [PL] Generuje współrzędne wielokąta wycinka pierścienia (zgodnie z kątami Canvas CCW).
    [EN] Generates polygon coordinates for an annular ring wedge (matching Canvas CCW angles).
    """
    steps = max(3, int(math.ceil(extent_deg / 3.0)))
    pts: list[float] = []
    for i in range(steps + 1):
        rad = math.radians(start_deg + (extent_deg * i) / steps)
        pts.append(cx + r_out * math.cos(rad))
        pts.append(cy - r_out * math.sin(rad))
    for i in range(steps, -1, -1):
        rad = math.radians(start_deg + (extent_deg * i) / steps)
        pts.append(cx + r_in * math.cos(rad))
        pts.append(cy - r_in * math.sin(rad))
    return pts


class DiskMapApp:
    """
    [PL] Główne okno modułu Mapa zajętości dysku w SAKS Beta.
    [EN] Main window class for the Disk Usage Map module in SAKS Beta.
    """

    def __init__(self, root: tk.Tk | tk.Toplevel, lang: str = "pl"):
        """[PL] Inicjalizuje stan aplikacji i buduje interfejs. / [EN] Initializes app state and builds UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"

        self.root_node: DirNode | None = None
        self.nav_stack: list[DirNode] = []
        self.global_top_files: list[tuple[int, str, str, int]] = []
        self.skipped_count = 0
        self.volume_usage: tuple[int, int, int] | None = None  # (total, used, free)

        self._scan_thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._progress_lock = threading.Lock()
        self._progress_state = {
            "bytes": 0, "files": 0, "dirs": 0, "skipped": 0, "path": "",
            "done": False, "stopped": False, "elapsed": 0.0,
            "result_node": None, "result_top": None,
        }
        self._poll_after_id: str | None = None
        self._closing = False
        self._scanning = False
        self._scanning_snapshot: tuple[int, int, int] | None = None
        self._scan_bar_geom: tuple[float, float, float, float] | None = None
        self._last_scan_ui_ts = 0.0

        self._view_mode = "ring"  # "ring" (domyślny wykres kołowy) | "blocks" (treemap)
        self._active_tab = "items"  # "items" | "largest" | "cats"

        # Stan geometrii, blokady przerysowań i podświetlenia
        self._treemap_rects: list[tuple[float, float, float, float, dict]] = []
        self._donut_geom: dict = {}
        self._donut_inner_slices: list[dict] = []
        self._donut_outer_slices: list[dict] = []
        self._donut_legend_boxes: list[dict] = []
        self._hovered_key: tuple[str, int] | None = None
        self._hovered_block_idx: int | None = None
        self._last_viz_size: tuple[int, int] = (0, 0)
        self._last_bar_size: tuple[int, int] = (0, 0)
        self._last_cats_size: tuple[int, int] = (0, 0)
        self._last_hover_w = 0
        self._last_bc_width = 0
        self._raw_hover_text = ""

        self._selected_path: str = ""
        self._tree_item_meta: dict[str, dict] = {}
        self._bc_slots: list[tuple[str, tk.Widget]] = []
        self._legend_items: list[tuple[int, tk.Label]] = []
        self._drives_info: list[tuple[str, str]] = _detect_drives()

        default_path = self._drives_info[0][1] if self._drives_info else str(Path.home())
        self.var_path = tk.StringVar(value=default_path)
        self.var_status = tk.StringVar(value="")
        self.var_hover = tk.StringVar(value="")
        self.var_kpi_scanned = tk.StringVar(value="—")
        self.var_kpi_files = tk.StringVar(value="—")
        self.var_kpi_dirs = tk.StringVar(value="—")
        self.var_kpi_free = tk.StringVar(value="—")
        self.var_kpi_skip_note = tk.StringVar(value="")

        self._configure_window()
        self._hover_font = tkfont.Font(root=self.root, family="Consolas", size=8)
        self._bc_font_normal = tkfont.Font(root=self.root, family="Segoe UI", size=8, weight="normal")
        self._bc_font_bold = tkfont.Font(root=self.root, family="Segoe UI", size=8, weight="bold")
        self._configure_ttk_styles()
        self._build_ui()
        self._update_legend_texts()
        self._set_hover_default()
        self._set_status(self._t("status_ready"), FG_MUTED)
        self._draw_disk_bar()
        self._draw_viz()

    def _t(self, key: str) -> str:
        """[PL] Zwraca tłumaczenie z aktywnego słownika języka. / [EN] Returns active language string."""
        return UI_TEXTS[self.lang][key]

    def _cat_name(self, cat_idx: int) -> str:
        return self._t("cat_" + CATEGORIES[cat_idx][0])

    @staticmethod
    def _fit_text_px(text: str, font_obj: tkfont.Font, max_px: float, keep_end: bool = False) -> str:
        """[PL] Przycina tekst do zadanej szerokości w pikselach. / [EN] Trims text to pixel width."""
        if not text or max_px <= 16:
            return ""
        if font_obj.measure(text) <= max_px:
            return text
        lo, hi = 1, len(text)
        best = "…"
        while lo <= hi:
            mid = (lo + hi) // 2
            candidate = ("…" + text[-mid:]) if keep_end else (text[:mid] + "…")
            if font_obj.measure(candidate) <= max_px:
                best = candidate
                lo = mid + 1
            else:
                hi = mid - 1
        return best

    def _configure_window(self) -> None:
        self.root.title(self._t("title"))
        self.root.configure(bg=BG_MAIN)
        self.root.geometry("1020x680")
        self.root.minsize(920, 610)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Escape>", lambda _e: self._on_close())
        self.root.bind("<BackSpace>", self._on_backspace)

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "SAKS.Treeview",
            background=BG_PANEL,
            fieldbackground=BG_PANEL,
            foreground=FG_TEXT,
            rowheight=22,
            borderwidth=0,
            font=("Segoe UI", 8),
        )
        style.map(
            "SAKS.Treeview",
            background=[("selected", ROW_SEL)],
            foreground=[("selected", "#ffffff")],
        )
        style.configure(
            "SAKS.Treeview.Heading",
            background=BTN_NEUTRAL,
            foreground=FG_TEXT,
            relief="flat",
            borderwidth=0,
            font=("Segoe UI", 8, "bold"),
            padding=(4, 3),
        )
        style.map(
            "SAKS.Treeview.Heading",
            background=[("active", BTN_NEUTRAL_HOVER)],
        )
        style.configure(
            "SAKS.Vertical.TScrollbar",
            background=BTN_NEUTRAL,
            troughcolor=BG_PANEL,
            bordercolor=BG_PANEL,
            arrowcolor=FG_MUTED,
        )

    def _on_close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._stop_event.set()
        if self._poll_after_id is not None:
            try:
                self.root.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
            self._poll_after_id = None
        self.root.destroy()

    def _on_backspace(self, _event) -> None:
        if isinstance(self.root.focus_get(), (tk.Entry, ttk.Entry)):
            return
        if len(self.nav_stack) > 1:
            self._go_up()

    def _build_ui(self) -> None:
        # Nagłówek / Header
        header = tk.Frame(self.root, bg=BG_MAIN)
        header.pack(side="top", fill="x", padx=20, pady=(8, 4))

        title_box = tk.Frame(header, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_title = tk.Label(
            title_box, text=self._t("title"), font=("Segoe UI", 13, "bold"),
            fg=ACCENT, bg=BG_MAIN, anchor="w",
        )
        self.lbl_title.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box, text=self._t("subtitle"), font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w",
        )
        self.lbl_subtitle.pack(fill="x")

        hdr_btns = tk.Frame(header, bg=BG_MAIN)
        hdr_btns.pack(side="right")

        self.btn_lang = tk.Button(
            hdr_btns, text="EN" if self.lang == "pl" else "PL",
            font=("Segoe UI", 9, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            relief="flat", padx=10, pady=3, cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left", padx=(0, 8))

        self.btn_close = tk.Button(
            hdr_btns, text=self._t("btn_close"),
            font=("Segoe UI", 9, "bold"), fg="#ffffff", bg=BTN_RED,
            activebackground="#b91c1c", activeforeground="#ffffff",
            relief="flat", padx=12, pady=3, cursor="hand2",
            command=self._on_close,
        )
        self.btn_close.pack(side="left")

        # Karta wyboru dysku i ścieżki / Drive & path control bar
        ctrl_card = tk.Frame(
            self.root, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        ctrl_card.pack(side="top", fill="x", padx=20, pady=(0, 6))

        row_drives = tk.Frame(ctrl_card, bg=BG_CARD)
        row_drives.pack(fill="x", padx=12, pady=(5, 2))

        self.lbl_drives = tk.Label(
            row_drives, text=self._t("lbl_drives"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_drives.pack(side="left", padx=(0, 6))

        for label, dpath in self._drives_info:
            tk.Button(
                row_drives, text=label, font=("Consolas", 8, "bold"),
                fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=ACCENT,
                activeforeground=BG_MAIN, relief="flat", padx=8, pady=2,
                cursor="hand2", command=lambda p=dpath: self._pick_and_scan(p),
            ).pack(side="left", padx=(0, 4))

        self.btn_home = tk.Button(
            row_drives, text=self._t("btn_home"), font=("Segoe UI", 8, "bold"),
            fg=ACCENT, bg=BG_PANEL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=ACCENT, relief="flat", padx=9, pady=2,
            cursor="hand2", command=lambda: self._pick_and_scan(str(Path.home())),
        )
        self.btn_home.pack(side="right")

        row_path = tk.Frame(ctrl_card, bg=BG_CARD)
        row_path.pack(fill="x", padx=12, pady=(2, 6))

        self.lbl_path = tk.Label(
            row_path, text=self._t("lbl_path"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_path.pack(side="left", padx=(0, 6))

        self.ent_path = tk.Entry(
            row_path, textvariable=self.var_path, font=("Consolas", 9),
            fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT,
            highlightbackground=BORDER_COLOR, highlightthickness=1, relief="flat",
        )
        self.ent_path.pack(side="left", fill="x", expand=True, ipady=2, padx=(0, 6))
        self.ent_path.bind("<Return>", lambda _e: self._start_scan())

        self.btn_browse = tk.Button(
            row_path, text=self._t("btn_browse"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=9, pady=2,
            cursor="hand2", command=self._browse_folder,
        )
        self.btn_browse.pack(side="left", padx=(0, 4))

        self.btn_scan = tk.Button(
            row_path, text=self._t("btn_scan"), font=("Segoe UI", 8, "bold"),
            fg="#ffffff", bg=BTN_GREEN, activebackground="#15803d",
            activeforeground="#ffffff", relief="flat", padx=12, pady=2,
            cursor="hand2", command=self._start_scan,
        )
        self.btn_scan.pack(side="left", padx=(0, 4))

        self.btn_stop = tk.Button(
            row_path, text=self._t("btn_stop"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_PANEL, activebackground=BTN_RED,
            activeforeground="#ffffff", relief="flat", padx=10, pady=2,
            state="disabled", cursor="arrow", command=self._stop_scan,
        )
        self.btn_stop.pack(side="left", padx=(0, 4))

        self.btn_up = tk.Button(
            row_path, text=self._t("btn_up"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=9, pady=2,
            cursor="hand2", command=self._go_up,
        )
        self.btn_up.pack(side="left")

        # Stopka pakowana PRZED main_frame, żeby nigdy się nie spłaszczała
        footer = tk.Frame(self.root, bg=BG_MAIN)
        footer.pack(side="bottom", fill="x", padx=20, pady=(0, 8))

        self.btn_copy_report = tk.Button(
            footer, text=self._t("btn_copy_report"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=10, pady=3,
            cursor="hand2", command=self._copy_report,
        )
        self.btn_copy_report.pack(side="right", padx=(6, 0))

        self.btn_copy_path = tk.Button(
            footer, text=self._t("btn_copy_path"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=10, pady=3,
            cursor="hand2", command=lambda: self._copy_path(self._selected_or_current_path()),
        )
        self.btn_copy_path.pack(side="right", padx=(6, 0))

        self.btn_open_dir = tk.Button(
            footer, text=self._t("btn_open_dir"), font=("Segoe UI", 8, "bold"),
            fg=BG_MAIN, bg=ACCENT, activebackground="#7dd3fc",
            activeforeground=BG_MAIN, relief="flat", padx=10, pady=3,
            cursor="hand2", command=lambda: self._open_system_folder(self._selected_or_current_path()),
        )
        self.btn_open_dir.pack(side="right")

        # width=1 blokuje rozszerzanie okna przez długie ścieżki w statusie
        self.lbl_status = tk.Label(
            footer, textvariable=self.var_status, font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w", width=1,
        )
        self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # Główny obszar dwukolumnowy / Main two-column layout
        main_frame = tk.Frame(self.root, bg=BG_MAIN)
        main_frame.pack(fill="both", expand=True, padx=20, pady=(0, 6))

        # --- Prawa kolumna pakowana PRZED lewą, dzięki czemu nigdy się nie przesuwa ---
        right_col = tk.Frame(main_frame, bg=BG_MAIN, width=368)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        kpi_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        kpi_card.pack(side="top", fill="x", pady=(0, 6))

        kpi_grid = tk.Frame(kpi_card, bg=BG_CARD)
        kpi_grid.pack(fill="x", padx=8, pady=6)
        kpi_grid.columnconfigure(0, weight=1, uniform="kpi")
        kpi_grid.columnconfigure(1, weight=1, uniform="kpi")

        self.kpi_title_labels: dict[str, tk.Label] = {}
        kpi_specs = (
            ("scanned", "kpi_scanned", self.var_kpi_scanned, 0, 0, ACCENT),
            ("free", "kpi_free", self.var_kpi_free, 0, 1, STATUS_OK),
            ("files", "kpi_files", self.var_kpi_files, 1, 0, FG_TEXT),
            ("dirs", "kpi_dirs", self.var_kpi_dirs, 1, 1, FG_TEXT),
        )
        for kid, tkey, tvar, r, c, vcol in kpi_specs:
            cell = tk.Frame(
                kpi_grid, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
            )
            cell.grid(row=r, column=c, sticky="ew", padx=2, pady=2)
            t_lbl = tk.Label(
                cell, text=self._t(tkey), font=("Segoe UI", 7),
                fg=FG_MUTED, bg=BG_PANEL, anchor="w",
            )
            t_lbl.pack(fill="x", padx=7, pady=(3, 0))
            v_lbl = tk.Label(
                cell, textvariable=tvar, font=("Consolas", 10, "bold"),
                fg=vcol, bg=BG_PANEL, anchor="w",
            )
            v_lbl.pack(fill="x", padx=7, pady=(0, 3))
            self.kpi_title_labels[kid] = t_lbl

        self.lbl_kpi_skip = tk.Label(
            kpi_card, textvariable=self.var_kpi_skip_note, font=("Segoe UI", 7),
            fg=STATUS_WARN, bg=BG_CARD, anchor="e",
        )
        self.lbl_kpi_skip.pack(fill="x", padx=12, pady=(0, 3))

        data_card = tk.Frame(
            right_col, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        data_card.pack(side="top", fill="both", expand=True)

        tab_bar = tk.Frame(data_card, bg=BG_CARD)
        tab_bar.pack(side="top", fill="x", padx=8, pady=(7, 5))

        self.tab_buttons: dict[str, tk.Button] = {}
        for tid, tkey in (
            ("items", "tab_items"),
            ("largest", "tab_largest"),
            ("cats", "tab_cats"),
        ):
            btn = tk.Button(
                tab_bar, text=self._t(tkey), font=("Segoe UI", 8, "bold"),
                relief="flat", padx=8, pady=3, cursor="hand2",
                command=lambda k=tid: self._switch_tab(k),
            )
            btn.pack(side="left", fill="x", expand=True, padx=1)
            self.tab_buttons[tid] = btn

        self.tab_content = tk.Frame(data_card, bg=BG_CARD)
        self.tab_content.pack(side="top", fill="both", expand=True, padx=8, pady=(0, 8))

        self.tree_wrap = tk.Frame(
            self.tab_content, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.tree = ttk.Treeview(
            self.tree_wrap, style="SAKS.Treeview", show="headings", selectmode="browse",
        )
        self.tree_scroll = ttk.Scrollbar(
            self.tree_wrap, orient="vertical", command=self.tree.yview,
            style="SAKS.Vertical.TScrollbar",
        )
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree_scroll.pack(side="right", fill="y")
        self.tree.tag_configure("alt", background=ROW_ALT)
        self.tree.tag_configure("dir", foreground=ACCENT)
        self.tree.tag_configure("virtual", foreground=FG_MUTED)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        self.tree.bind("<Button-3>", self._on_tree_right_click)
        if sys.platform == "darwin":
            self.tree.bind("<Button-2>", self._on_tree_right_click)

        self.cats_canvas = tk.Canvas(
            self.tab_content, bg=BG_PANEL, highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        self.cats_canvas.bind("<Configure>", self._on_cats_configure)

        self._apply_tab_styles()
        self.tree_wrap.pack(fill="both", expand=True)
        self._configure_tree_columns()

        # --- Lewa kolumna: pasek nośnika + breadcrumb & przełącznik + wykres + legenda ---
        left_card = tk.Frame(
            main_frame, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self.disk_bar_canvas = tk.Canvas(
            left_card, height=28, bg=BG_PANEL, highlightthickness=0,
        )
        self.disk_bar_canvas.pack(side="top", fill="x", padx=10, pady=(8, 4))
        self.disk_bar_canvas.bind("<Configure>", self._on_disk_bar_configure)

        nav_row = tk.Frame(left_card, bg=BG_CARD, height=24)
        nav_row.pack(side="top", fill="x", padx=10, pady=(0, 4))
        nav_row.pack_propagate(False)

        # Przełącznik widoku Kołowy | Bloki (po prawej stronie paska nawigacji)
        view_switch = tk.Frame(nav_row, bg=BG_CARD)
        view_switch.pack(side="right", padx=(6, 0))

        self.btn_view_ring = tk.Button(
            view_switch, text=self._t("view_ring"), font=("Segoe UI", 8, "bold"),
            relief="flat", padx=9, pady=1, cursor="hand2",
            command=lambda: self._switch_view_mode("ring"),
        )
        self.btn_view_ring.pack(side="left", padx=(0, 2))

        self.btn_view_blocks = tk.Button(
            view_switch, text=self._t("view_blocks"), font=("Segoe UI", 8, "bold"),
            relief="flat", padx=9, pady=1, cursor="hand2",
            command=lambda: self._switch_view_mode("blocks"),
        )
        self.btn_view_blocks.pack(side="left")
        self._apply_view_mode_styles()

        self.breadcrumb_frame = tk.Frame(nav_row, bg=BG_CARD)
        self.breadcrumb_frame.pack(side="left", fill="both", expand=True)
        self.breadcrumb_frame.bind("<Configure>", self._on_breadcrumb_configure)

        # Legenda kategorii na dole karty (stała wysokość, bez propagacji)
        legend_frame = tk.Frame(left_card, bg=BG_CARD, height=18)
        legend_frame.pack(side="bottom", fill="x", padx=10, pady=(2, 7))
        legend_frame.pack_propagate(False)
        for cat_idx, (_ck, file_col, _dir_col, _exts) in enumerate(CATEGORIES):
            item_box = tk.Frame(legend_frame, bg=BG_CARD)
            item_box.pack(side="left", padx=(0, 6))
            swatch = tk.Frame(item_box, bg=file_col, width=10, height=10)
            swatch.pack(side="left", padx=(0, 3))
            lbl = tk.Label(
                item_box, text="", font=("Segoe UI", 7), fg=FG_MUTED, bg=BG_CARD,
            )
            lbl.pack(side="left")
            self._legend_items.append((cat_idx, lbl))

        # Pasek podglądu (sztywna wysokość + width=1 blokują skakanie układu)
        self.hover_bar = tk.Frame(
            left_card, bg=BG_PANEL, height=24,
            highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.hover_bar.pack(side="bottom", fill="x", padx=10, pady=(4, 2))
        self.hover_bar.pack_propagate(False)
        self.lbl_hover = tk.Label(
            self.hover_bar, textvariable=self.var_hover, font=self._hover_font,
            fg=FG_TEXT, bg=BG_PANEL, anchor="w", width=1,
        )
        self.lbl_hover.pack(fill="both", expand=True, padx=8, pady=2)
        self.hover_bar.bind("<Configure>", self._on_hover_bar_configure)

        # Główny Canvas wizualizacji (wykres kołowy lub mapa bloków)
        self.viz_canvas = tk.Canvas(
            left_card, bg=BG_PANEL, highlightbackground=BORDER_COLOR,
            highlightthickness=1, cursor="hand2",
        )
        self.viz_canvas.pack(side="top", fill="both", expand=True, padx=10, pady=(0, 0))
        self.viz_canvas.bind("<Configure>", self._on_viz_configure)
        self.viz_canvas.bind("<Motion>", self._on_viz_motion)
        self.viz_canvas.bind("<Leave>", self._on_viz_leave)
        self.viz_canvas.bind("<Button-1>", self._on_viz_left_click)
        self.viz_canvas.bind("<Button-3>", self._on_viz_right_click)
        if sys.platform == "darwin":
            self.viz_canvas.bind("<Button-2>", self._on_viz_right_click)

        self.ctx_menu = tk.Menu(
            self.root, tearoff=0, bg=BG_CARD, fg=FG_TEXT,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            font=("Segoe UI", 8),
        )

    # --- Ochrona przed zbędnymi przerysowaniami przy <Configure> ---

    def _on_viz_configure(self, event) -> None:
        size = (event.width, event.height)
        if size == self._last_viz_size:
            return
        self._last_viz_size = size
        self._draw_viz(scanning_snapshot=self._scanning_snapshot)

    def _on_disk_bar_configure(self, event) -> None:
        size = (event.width, event.height)
        if size == self._last_bar_size:
            return
        self._last_bar_size = size
        self._draw_disk_bar()

    def _on_cats_configure(self, event) -> None:
        size = (event.width, event.height)
        if size == self._last_cats_size:
            return
        self._last_cats_size = size
        self._draw_categories()

    def _on_hover_bar_configure(self, event) -> None:
        if event.width == self._last_hover_w:
            return
        self._last_hover_w = event.width
        if self._raw_hover_text:
            self.var_hover.set(
                self._fit_text_px(self._raw_hover_text, self._hover_font, event.width - 20, keep_end=False)
            )

    def _on_breadcrumb_configure(self, event) -> None:
        if event.width == self._last_bc_width:
            return
        self._last_bc_width = event.width
        if self.nav_stack:
            self._refresh_breadcrumbs()

    # --- Przełączanie widoku Kołowy / Bloki ---

    def _switch_view_mode(self, mode: str) -> None:
        if mode == self._view_mode or mode not in ("ring", "blocks"):
            return
        self._view_mode = mode
        self._hovered_key = None
        self._hovered_block_idx = None
        self._apply_view_mode_styles()
        self._set_hover_default()
        self._draw_viz(scanning_snapshot=self._scanning_snapshot)

    def _apply_view_mode_styles(self) -> None:
        for mode, btn in (("ring", self.btn_view_ring), ("blocks", self.btn_view_blocks)):
            if mode == self._view_mode:
                btn.config(fg=BG_MAIN, bg=ACCENT, activebackground=ACCENT, activeforeground=BG_MAIN)
            else:
                btn.config(fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT)

    # --- Sterowanie skanowaniem i wątek roboczy ---

    def _pick_and_scan(self, path: str) -> None:
        self.var_path.set(path)
        self._start_scan()

    def _browse_folder(self) -> None:
        initial = self.var_path.get().strip() or str(Path.home())
        if not os.path.isdir(initial):
            initial = str(Path.home())
        chosen = filedialog.askdirectory(initialdir=initial, parent=self.root)
        if chosen:
            self.var_path.set(os.path.normpath(chosen))
            self._start_scan()

    def _start_scan(self) -> None:
        if self._scanning:
            return
        norm_path = _normalize_dir_path(self.var_path.get())
        if not norm_path or not os.path.isdir(norm_path):
            self._set_status(self._t("status_bad_path"), STATUS_WARN)
            return

        self.var_path.set(norm_path)
        self._selected_path = norm_path
        self._scanning = True
        self._scanning_snapshot = (0, 0, 0)
        self._last_scan_ui_ts = 0.0
        self._stop_event.clear()

        try:
            du = shutil.disk_usage(norm_path)
            self.volume_usage = (du.total, du.used, du.free)
            self.var_kpi_free.set(_format_bytes(du.free))
        except OSError:
            self.volume_usage = None
            self.var_kpi_free.set("—")

        with self._progress_lock:
            self._progress_state = {
                "bytes": 0, "files": 0, "dirs": 0, "skipped": 0, "path": norm_path,
                "done": False, "stopped": False, "elapsed": 0.0,
                "result_node": None, "result_top": None,
            }

        self.root_node = None
        self.nav_stack.clear()
        self.global_top_files.clear()
        self._hovered_key = None
        self._hovered_block_idx = None
        self._refresh_breadcrumbs()
        self._draw_disk_bar()
        self._draw_viz(scanning_snapshot=(0, 0, 0))
        self._refresh_right_panel()

        self.btn_scan.config(state="disabled", bg=BTN_NEUTRAL, cursor="arrow")
        self.btn_browse.config(state="disabled")
        self.btn_stop.config(state="normal", fg="#ffffff", bg=BTN_RED, cursor="hand2")
        self.var_kpi_skip_note.set("")

        def _worker():
            def _progress(tb: int, tf: int, td: int, sk: int, cur_p: str) -> None:
                with self._progress_lock:
                    self._progress_state["bytes"] = tb
                    self._progress_state["files"] = tf
                    self._progress_state["dirs"] = td
                    self._progress_state["skipped"] = sk
                    self._progress_state["path"] = cur_p

            t0 = time.monotonic()
            node, g_top, sk, stopped = _scan_directory_tree(norm_path, self._stop_event, _progress)
            elapsed = time.monotonic() - t0
            with self._progress_lock:
                self._progress_state["result_node"] = node
                self._progress_state["result_top"] = g_top
                self._progress_state["skipped"] = sk
                self._progress_state["stopped"] = stopped
                self._progress_state["elapsed"] = elapsed
                self._progress_state["done"] = True

        self._scan_thread = threading.Thread(target=_worker, daemon=True)
        self._scan_thread.start()
        self._poll_scan()

    def _stop_scan(self) -> None:
        if self._scanning:
            self._stop_event.set()
            self.btn_stop.config(state="disabled", bg=BTN_NEUTRAL, fg=FG_MUTED, cursor="arrow")

    @staticmethod
    def _calc_scan_thumb_coords(x0: float, y0: float, bar_w: float, bar_h: float) -> tuple[float, float, float, float]:
        """[PL] Oblicza współrzędne ruchomego segmentu paska skanowania. / [EN] Computes scanning bar thumb coords."""
        seg_w = bar_w * 0.28
        travel = bar_w - seg_w
        phase = (time.monotonic() * 0.85) % 2.0
        pos = phase if phase <= 1.0 else (2.0 - phase)
        sx0 = x0 + travel * pos
        return (sx0 + 1, y0 + 1, sx0 + seg_w - 1, y0 + bar_h - 1)

    def _update_scan_bar(self) -> None:
        """[PL] Płynnie przesuwa pasek skanowania bez przerysowywania całego Canvasu. / [EN] Moves scanning bar smoothly."""
        if self._scan_bar_geom is None:
            return
        x0, y0, bar_w, bar_h = self._scan_bar_geom
        self.viz_canvas.coords("scan_thumb", *self._calc_scan_thumb_coords(x0, y0, bar_w, bar_h))

    def _poll_scan(self) -> None:
        if self._closing:
            return
        with self._progress_lock:
            snap = dict(self._progress_state)

        tb, tf, td, sk = snap["bytes"], snap["files"], snap["dirs"], snap["skipped"]

        if snap["done"]:
            self._scanning = False
            self._scanning_snapshot = None
            self._scan_bar_geom = None
            self._poll_after_id = None
            self.btn_scan.config(state="normal", bg=BTN_GREEN, cursor="hand2")
            self.btn_browse.config(state="normal")
            self.btn_stop.config(state="disabled", bg=BG_PANEL, fg=FG_MUTED, cursor="arrow")

            self.root_node = snap["result_node"]
            self.global_top_files = snap["result_top"] or []
            self.skipped_count = sk
            self.nav_stack = [self.root_node] if self.root_node is not None else []
            self._hovered_key = None
            self._hovered_block_idx = None

            self.var_kpi_skip_note.set(
                self._t("kpi_skipped").format(n=_format_int(sk)) if sk > 0 else ""
            )

            self._refresh_view()
            elapsed = snap["elapsed"]
            root_sz = self.root_node.size if self.root_node else 0
            root_files = self.root_node.files_count if self.root_node else 0
            root_dirs = self.root_node.dirs_count if self.root_node else 0

            if snap["stopped"]:
                self._set_status(
                    self._t("status_stopped").format(
                        sec=elapsed, files=_format_int(root_files), size=_format_bytes(root_sz),
                    ),
                    STATUS_WARN,
                )
            elif sk > 0:
                self._set_status(
                    self._t("status_done_skip").format(
                        sec=elapsed, files=_format_int(root_files), size=_format_bytes(root_sz),
                        skip=_format_int(sk),
                    ),
                    STATUS_OK,
                )
            else:
                self._set_status(
                    self._t("status_done").format(
                        sec=elapsed, files=_format_int(root_files),
                        dirs=_format_int(root_dirs), size=_format_bytes(root_sz),
                    ),
                    STATUS_OK,
                )
            return

        self._scanning_snapshot = (tb, tf, td)
        self._update_scan_bar()

        now = time.monotonic()
        if now - self._last_scan_ui_ts >= 0.14:
            self._last_scan_ui_ts = now
            self.var_kpi_scanned.set(_format_bytes(tb))
            self.var_kpi_files.set(_format_int(tf))
            self.var_kpi_dirs.set(_format_int(td))
            cur_p = snap["path"]
            if len(cur_p) > 52:
                cur_p = "…" + cur_p[-51:]
            self._set_status(
                self._t("status_scanning").format(
                    files=_format_int(tf), size=_format_bytes(tb), path=cur_p,
                ),
                STATUS_INFO,
            )
            if self._scan_bar_geom is not None:
                self.viz_canvas.itemconfigure(
                    "scan_text",
                    text=self._t("canvas_scanning").format(
                        size=_format_bytes(tb), files=_format_int(tf), dirs=_format_int(td),
                    ),
                )
            else:
                self._draw_viz(scanning_snapshot=(tb, tf, td))

        self._poll_after_id = self.root.after(40, self._poll_scan)

    # --- Nawigacja po drzewie ---

    def _current_node(self) -> DirNode | None:
        return self.nav_stack[-1] if self.nav_stack else None

    def _selected_or_current_path(self) -> str:
        if self._selected_path and os.path.exists(self._selected_path):
            return self._selected_path
        cur = self._current_node()
        if cur is not None:
            return cur.path
        return self.var_path.get().strip()

    def _zoom_into(self, node: DirNode) -> None:
        if self._current_node() is node:
            return
        self.nav_stack.append(node)
        self._selected_path = node.path
        self._hovered_key = None
        self._hovered_block_idx = None
        self._refresh_view()

    def _jump_breadcrumb(self, idx: int) -> None:
        if 0 <= idx < len(self.nav_stack):
            self.nav_stack = self.nav_stack[: idx + 1]
            cur = self._current_node()
            self._selected_path = cur.path if cur else ""
            self._hovered_key = None
            self._hovered_block_idx = None
            self._refresh_view()

    def _go_up(self) -> None:
        if len(self.nav_stack) > 1:
            self.nav_stack.pop()
            cur = self._current_node()
            self._selected_path = cur.path if cur else ""
            self._hovered_key = None
            self._hovered_block_idx = None
            self._refresh_view()
            return
        cur_p = _normalize_dir_path(self.var_path.get())
        if cur_p:
            parent_p = os.path.dirname(cur_p)
            if parent_p and parent_p != cur_p:
                self.var_path.set(parent_p)

    # --- Odświeżanie widoku i paneli ---

    def _refresh_view(self) -> None:
        cur = self._current_node()
        if cur is not None:
            self.var_kpi_scanned.set(_format_bytes(cur.size))
            self.var_kpi_files.set(_format_int(cur.files_count))
            self.var_kpi_dirs.set(_format_int(cur.dirs_count))
            self._selected_path = cur.path
        elif not self._scanning:
            self.var_kpi_scanned.set("—")
            self.var_kpi_files.set("—")
            self.var_kpi_dirs.set("—")

        self._refresh_breadcrumbs()
        self._draw_disk_bar()
        self._draw_viz(scanning_snapshot=self._scanning_snapshot)
        self._refresh_right_panel()
        self._set_hover_default()

    def _refresh_breadcrumbs(self) -> None:
        if not self.nav_stack:
            slot_specs: list[tuple] = [("dots", "—")]
        else:
            total = len(self.nav_stack)
            if total > 4:
                display_indices = [0, -1] + list(range(total - 3, total))
            else:
                display_indices = list(range(total))

            avail_w = self.breadcrumb_frame.winfo_width()
            if avail_w <= 40:
                avail_w = 430
            btn_count = sum(1 for idx in display_indices if idx != -1)
            overhead = max(0, (len(display_indices) - 1) * 14 + (14 if -1 in display_indices else 0))
            if btn_count <= 1:
                last_budget = max(80.0, float(avail_w - overhead - 8))
                other_budget = last_budget
            else:
                usable = max(120.0, float(avail_w - overhead - 8))
                last_budget = min(190.0, max(72.0, usable * 0.38))
                other_budget = max(44.0, (usable - last_budget) / (btn_count - 1))

            slot_specs = []
            for pos, idx in enumerate(display_indices):
                if pos > 0:
                    slot_specs.append(("sep", "›"))
                if idx == -1:
                    slot_specs.append(("dots", "…"))
                else:
                    node = self.nav_stack[idx]
                    is_last = idx == total - 1
                    fnt = self._bc_font_bold if is_last else self._bc_font_normal
                    budget = last_budget if is_last else other_budget
                    raw_text = f"⌂ {node.name}" if idx == 0 else node.name
                    label_txt = self._fit_text_px(raw_text, fnt, max(28.0, budget - 10.0), keep_end=False)
                    slot_specs.append(("btn", label_txt, idx, is_last, fnt))

        # Reużyj widgety w miejscu, kiedy układ slotów się nie zmienił (brak migotania)
        can_reuse = (
            len(slot_specs) == len(self._bc_slots)
            and all(slot_specs[i][0] == self._bc_slots[i][0] for i in range(len(slot_specs)))
        )
        if can_reuse:
            for spec, (_stype, widget) in zip(slot_specs, self._bc_slots):
                if spec[0] == "btn":
                    _t, label_txt, idx, is_last, fnt = spec
                    widget.config(
                        text=label_txt,
                        font=fnt,
                        fg=ACCENT if is_last else FG_TEXT,
                        bg=BG_PANEL if is_last else BG_CARD,
                        cursor="arrow" if is_last else "hand2",
                        command=lambda i=idx: self._jump_breadcrumb(i),
                    )
                else:
                    widget.config(text=spec[1])
            return

        for _stype, widget in self._bc_slots:
            widget.destroy()
        self._bc_slots.clear()

        for spec in slot_specs:
            stype = spec[0]
            if stype == "sep":
                w: tk.Widget = tk.Label(
                    self.breadcrumb_frame, text=spec[1], font=self._bc_font_bold,
                    fg=FG_MUTED, bg=BG_CARD,
                )
                w.pack(side="left", padx=1)
            elif stype == "dots":
                w = tk.Label(
                    self.breadcrumb_frame, text=spec[1], font=self._bc_font_normal,
                    fg=FG_MUTED, bg=BG_CARD,
                )
                w.pack(side="left", padx=1)
            else:
                _t, label_txt, idx, is_last, fnt = spec
                w = tk.Button(
                    self.breadcrumb_frame, text=label_txt, font=fnt,
                    fg=ACCENT if is_last else FG_TEXT,
                    bg=BG_PANEL if is_last else BG_CARD,
                    activebackground=ROW_SEL, activeforeground="#ffffff",
                    relief="flat", bd=0, highlightthickness=0, padx=5, pady=2,
                    cursor="arrow" if is_last else "hand2",
                    command=lambda i=idx: self._jump_breadcrumb(i),
                )
                w.pack(side="left")
            self._bc_slots.append((stype, w))

    def _draw_disk_bar(self) -> None:
        c = self.disk_bar_canvas
        c.delete("all")
        w = max(200, c.winfo_width())
        h = max(24, c.winfo_height())

        if self.volume_usage is None:
            cur = self._current_node()
            txt = (
                self._t("disk_bar_no_usage").format(view=_format_bytes(cur.size))
                if cur is not None else self._t("disk_bar_idle")
            )
            c.create_rectangle(0, 0, w, h, fill=BG_PANEL, outline=BORDER_COLOR)
            c.create_text(w / 2, h / 2, text=txt, fill=FG_MUTED, font=("Segoe UI", 8))
            return

        total, used, free = self.volume_usage
        cur = self._current_node()
        c.create_rectangle(0, 0, w, h, fill="#161f2c", outline=BORDER_COLOR)

        if total > 0:
            used_w = max(0.0, min(float(w), (used / total) * w))
            if used_w > 0:
                c.create_rectangle(1, 1, used_w, h - 1, fill="#24354d", outline="")
            if cur is not None and cur.size > 0:
                view_w = max(2.0, min(float(w), (cur.size / total) * w))
                c.create_rectangle(1, 1, view_w, h - 1, fill="#0369a1", outline="")

        if cur is not None and total > 0:
            pct = (cur.size / total) * 100.0
            txt = self._t("disk_bar_fmt").format(
                used=_format_bytes(used), total=_format_bytes(total),
                free=_format_bytes(free), view=_format_bytes(cur.size), pct=pct,
            )
        else:
            txt = self._t("disk_bar_idle")
        c.create_text(w / 2, h / 2, text=txt, fill=FG_TEXT, font=("Segoe UI", 8, "bold"))

    # --- Przygotowanie danych do wykresu ---

    def _collect_dir_items(self, node: DirNode) -> list[dict]:
        items: list[dict] = []
        for sub in node.subdirs:
            if sub.size > 0:
                cat_idx = sub.dominant_cat_idx()
                items.append({
                    "kind": "dir",
                    "name": sub.name,
                    "path": sub.path,
                    "size": sub.size,
                    "files": sub.files_count,
                    "color": CATEGORIES[cat_idx][1],
                    "block_color": CATEGORIES[cat_idx][2],
                    "node": sub,
                })
        for fsize, fname, fpath, cat_idx in node.top_files:
            if fsize > 0:
                items.append({
                    "kind": "file",
                    "name": fname,
                    "path": fpath,
                    "size": fsize,
                    "files": 1,
                    "color": CATEGORIES[cat_idx][1],
                    "block_color": CATEGORIES[cat_idx][1],
                    "node": None,
                })
        if node.other_files_size > 0:
            items.append({
                "kind": "group",
                "name": self._t("lbl_other_files").format(n=_format_int(node.other_files_count)),
                "path": node.path,
                "size": node.other_files_size,
                "files": node.other_files_count,
                "color": "#475569",
                "block_color": "#334155",
                "node": None,
            })
        items.sort(key=lambda it: it["size"], reverse=True)
        return items

    def _build_donut_slices(self, node: DirNode) -> list[dict]:
        candidates = self._collect_dir_items(node)
        if not candidates:
            return []
        if len(candidates) <= MAX_DONUT_SLICES + 1:
            return candidates

        shown = candidates[:MAX_DONUT_SLICES]
        tail = candidates[MAX_DONUT_SLICES:]
        tail_size = sum(it["size"] for it in tail)
        tail_files = sum(it["files"] for it in tail)
        shown.append({
            "kind": "group",
            "name": self._t("lbl_other_short").format(n=_format_int(len(tail))),
            "path": node.path,
            "size": tail_size,
            "files": tail_files,
            "color": "#475569",
            "block_color": "#334155",
            "node": None,
        })
        return shown

    def _build_outer_ring_segments(self, cur: DirNode) -> tuple[list[dict], str, str]:
        """
        [PL] Zwraca segmenty zewnętrznego pierścienia (cały nośnik lub cały skan).
        [EN] Returns outer ring segments (entire volume or full scan root).
        """
        if self.volume_usage is not None:
            total, used, free = self.volume_usage
            if total > 0:
                free_eff = max(0, min(free, total))
                used_cap = max(0, total - free_eff)
                view_draw = min(cur.size, used_cap)
                other_used = max(0, used_cap - view_draw)
                segs = [
                    {
                        "label": self._t("ring_cur_folder"),
                        "size": cur.size,
                        "draw_size": view_draw,
                        "pct": min(100.0, (cur.size / total) * 100.0),
                        "color": OUTER_CUR_COLOR,
                        "scope": self._t("scope_drive"),
                    },
                ]
                if other_used > 0:
                    segs.append({
                        "label": self._t("ring_other_used"),
                        "size": other_used,
                        "draw_size": other_used,
                        "pct": (other_used / total) * 100.0,
                        "color": OUTER_USED_COLOR,
                        "scope": self._t("scope_drive"),
                    })
                if free_eff > 0:
                    segs.append({
                        "label": self._t("ring_free"),
                        "size": free_eff,
                        "draw_size": free_eff,
                        "pct": (free_eff / total) * 100.0,
                        "color": OUTER_FREE_COLOR,
                        "scope": self._t("scope_drive"),
                    })
                return segs, self._t("ring_drive_hdr"), self._t("ring_of_drive").format(
                    pct=min(100.0, (cur.size / total) * 100.0)
                )

        root_sz = self.root_node.size if (self.root_node and self.root_node.size > 0) else cur.size
        other_scan = max(0, root_sz - cur.size)
        if root_sz > 0 and other_scan > 0:
            segs = [
                {
                    "label": self._t("ring_cur_folder"),
                    "size": cur.size,
                    "draw_size": cur.size,
                    "pct": (cur.size / root_sz) * 100.0,
                    "color": OUTER_CUR_COLOR,
                    "scope": self._t("scope_scan"),
                },
                {
                    "label": self._t("ring_other_scan"),
                    "size": other_scan,
                    "draw_size": other_scan,
                    "pct": (other_scan / root_sz) * 100.0,
                    "color": OUTER_USED_COLOR,
                    "scope": self._t("scope_scan"),
                },
            ]
            return segs, self._t("ring_scan_hdr"), self._t("ring_of_scan").format(
                pct=(cur.size / root_sz) * 100.0
            )
        return [], "", ""

    def _build_treemap_items(self, node: DirNode) -> list[dict]:
        candidates = self._collect_dir_items(node)
        total = node.size
        if total <= 0 or not candidates:
            return []

        shown: list[dict] = []
        other_size = 0
        other_files = 0
        other_items = 0
        for item in candidates:
            if len(shown) < MAX_TREEMAP_ITEMS and (item["size"] / total) >= MIN_TREEMAP_SHARE:
                shown.append(item)
            else:
                other_size += item["size"]
                other_files += item["files"]
                other_items += 1

        if other_size > 0:
            shown.append({
                "kind": "group",
                "name": self._t("lbl_other_items").format(n=_format_int(other_items)),
                "path": node.path,
                "size": other_size,
                "files": other_files,
                "color": "#475569",
                "block_color": "#2d3748",
                "node": None,
            })
        return shown

    @staticmethod
    def _truncate_text(text: str, max_px: float, avg_char_px: float) -> str:
        max_chars = int(max_px / avg_char_px)
        if max_chars <= 2:
            return ""
        if len(text) <= max_chars:
            return text
        return text[: max_chars - 1] + "…"

    # --- Rysowanie wizualizacji (Kołowy / Bloki) ---

    def _draw_viz(self, scanning_snapshot: tuple[int, int, int] | None = None) -> None:
        c = self.viz_canvas
        c.delete("all")
        self._scanning_snapshot = scanning_snapshot
        self._scan_bar_geom = None
        self._hovered_key = None
        self._hovered_block_idx = None
        self._treemap_rects.clear()
        self._donut_inner_slices.clear()
        self._donut_outer_slices.clear()
        self._donut_legend_boxes.clear()
        self._donut_geom.clear()

        w = max(120, c.winfo_width())
        h = max(120, c.winfo_height())

        if scanning_snapshot is not None:
            tb, tf, td = scanning_snapshot
            c.create_text(
                w / 2, h / 2 - 18,
                text=self._t("canvas_scanning").format(
                    size=_format_bytes(tb), files=_format_int(tf), dirs=_format_int(td),
                ),
                fill=ACCENT, font=("Segoe UI", 10), justify="center",
                tags="scan_text",
            )
            bar_w = min(340, max(60, w - 40))
            bar_h = 8
            x0 = (w - bar_w) / 2
            y0 = h / 2 + 38
            c.create_rectangle(
                x0, y0, x0 + bar_w, y0 + bar_h,
                fill=BG_CARD, outline=BORDER_COLOR, tags="scan_track",
            )
            sx0, sy0, sx1, sy1 = self._calc_scan_thumb_coords(x0, y0, bar_w, bar_h)
            c.create_rectangle(
                sx0, sy0, sx1, sy1,
                fill=ACCENT, outline="", tags="scan_thumb",
            )
            self._scan_bar_geom = (x0, y0, bar_w, bar_h)
            return

        cur = self._current_node()
        if cur is None:
            c.create_text(
                w / 2, h / 2, text=self._t("canvas_empty"),
                fill=FG_MUTED, font=("Segoe UI", 10), justify="center",
            )
            return

        if cur.size <= 0:
            c.create_text(
                w / 2, h / 2, text=self._t("canvas_zero"),
                fill=FG_MUTED, font=("Segoe UI", 10), justify="center",
            )
            return

        if self._view_mode == "ring":
            self._draw_donut(cur, w, h)
        else:
            self._draw_treemap(cur, w, h)

    def _draw_ring_segment(self, cx: float, cy: float, r: float, start_deg: float,
                           extent_deg: float, fill_col: str, outline_col: str,
                           outline_w: int = 1) -> None:
        """[PL] Rysuje wycinek koła z normalizacją kąta i obejściem błędu Tkintera dla 360°. / [EN] Draws pie arc safely."""
        if extent_deg < 0.05:
            return
        if extent_deg >= 359.95:
            self.viz_canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=fill_col, outline=outline_col, width=outline_w,
            )
        else:
            use_outline = outline_col if extent_deg >= 1.8 else ""
            self.viz_canvas.create_arc(
                cx - r, cy - r, cx + r, cy + r,
                start=(start_deg % 360.0), extent=extent_deg,
                style=tk.PIESLICE, fill=fill_col, outline=use_outline, width=outline_w,
            )

    def _draw_donut(self, cur: DirNode, w: int, h: int) -> None:
        c = self.viz_canvas
        slices = self._build_donut_slices(cur)
        outer_segs, outer_hdr, center_scope_txt = self._build_outer_ring_segments(cur)

        show_legend = w >= 420
        legend_w = min(252, max(198, int(w * 0.43))) if show_legend else 0
        chart_w = w - legend_w - (12 if show_legend else 0)
        cx = chart_w / 2 + 4
        cy = h / 2

        max_r = max(58.0, min(chart_w, h) / 2.0 - 16.0)
        has_outer = bool(outer_segs)
        outer_r = max_r
        outer_inner_r = max_r - 10.0 if has_outer else max_r
        donut_r = (outer_inner_r - 7.0) if has_outer else max_r
        hole_r = max(36.0, donut_r * 0.56)

        self._donut_geom = {
            "cx": cx, "cy": cy,
            "outer_r": outer_r, "outer_inner_r": outer_inner_r,
            "donut_r": donut_r, "hole_r": hole_r,
            "has_outer": has_outer,
        }

        # 1. Zewnętrzny pierścień (cały nośnik / cały skan)
        if has_outer:
            draw_total = float(sum(s["draw_size"] for s in outer_segs))
            if draw_total > 0.0:
                cursor_deg = 90.0
                for seg in outer_segs:
                    if seg["draw_size"] <= 0:
                        continue
                    ext = (seg["draw_size"] / draw_total) * 360.0
                    start_deg = (cursor_deg - ext) % 360.0
                    self._draw_ring_segment(cx, cy, outer_r, start_deg, ext, seg["color"], BG_PANEL, 2)
                    self._donut_outer_slices.append({
                        "start": start_deg, "extent": ext, "seg": seg,
                    })
                    cursor_deg = start_deg
            c.create_oval(
                cx - outer_inner_r, cy - outer_inner_r,
                cx + outer_inner_r, cy + outer_inner_r,
                fill=BG_PANEL, outline="",
            )

        # 2. Główny pierścień (zawartość bieżącego folderu)
        inner_total = float(cur.size)
        if inner_total > 0.0 and slices:
            cursor_deg = 90.0
            for item in slices:
                ext = (item["size"] / inner_total) * 360.0
                start_deg = (cursor_deg - ext) % 360.0
                self._draw_ring_segment(cx, cy, donut_r, start_deg, ext, item["color"], BG_PANEL, 2)
                self._donut_inner_slices.append({
                    "start": start_deg, "extent": ext, "item": item,
                    "pct": (item["size"] / inner_total) * 100.0,
                })
                cursor_deg = start_deg

        # 3. Środek pierścienia (czyste tło + podsumowanie folderu)
        c.create_oval(
            cx - hole_r, cy - hole_r, cx + hole_r, cy + hole_r,
            fill=BG_PANEL, outline="#1e293b", width=1,
        )
        folder_lbl = self._truncate_text(cur.name, hole_r * 1.65, 5.9)
        if folder_lbl:
            c.create_text(cx, cy - 22, text=folder_lbl, fill=FG_MUTED, font=("Segoe UI", 8, "bold"))
        c.create_text(cx, cy - 2, text=_format_bytes(cur.size), fill=FG_TEXT, font=("Consolas", 12, "bold"))
        c.create_text(
            cx, cy + 16,
            text=f"{_format_int(cur.files_count)} {self._t('rep_files_word')}",
            fill=FG_MUTED, font=("Segoe UI", 8),
        )
        if center_scope_txt:
            c.create_text(cx, cy + 31, text=center_scope_txt, fill=ACCENT, font=("Segoe UI", 8, "bold"))

        # 4. Czytelna, klikalna legenda bezpośrednio obok koła
        if show_legend:
            lx = chart_w + 10
            lw = w - lx - 10
            y = 14
            c.create_text(
                lx, y, text=self._t("ring_items_hdr"), anchor="nw",
                fill=ACCENT, font=("Segoe UI", 8, "bold"),
            )
            y += 18

            outer_reserve = (22 + len(outer_segs) * 18 + 14) if has_outer else 8
            avail_h = max(60, h - y - outer_reserve)
            n_items = len(self._donut_inner_slices)
            row_h = max(16, min(22, avail_h // max(1, n_items)))
            max_rows = max(1, avail_h // row_h)
            name_font_sz = 7 if row_h < 19 else 8

            for idx, sdata in enumerate(self._donut_inner_slices[:max_rows]):
                item = sdata["item"]
                y0 = y + idx * row_h
                ym = y0 + row_h / 2
                c.create_rectangle(lx + 2, ym - 4, lx + 10, ym + 4, fill=item["color"], outline="")

                stats_txt = f"{_format_bytes(item['size'])} ({sdata['pct']:.1f}%)"
                stats_w_est = len(stats_txt) * 5.3 + 8
                name_prefix = "▸ " if item["kind"] == "dir" else ""
                name_txt = self._truncate_text(
                    name_prefix + item["name"], max(40, lw - 18 - stats_w_est), 5.6
                )
                c.create_text(
                    lx + 15, ym, text=name_txt, anchor="w",
                    fill=FG_TEXT if item["kind"] != "group" else FG_MUTED,
                    font=("Segoe UI", name_font_sz, "bold" if item["kind"] == "dir" else "normal"),
                )
                c.create_text(
                    lx + lw - 4, ym, text=stats_txt, anchor="e",
                    fill=FG_MUTED, font=("Consolas", 7),
                )
                self._donut_legend_boxes.append({
                    "x0": lx - 2, "y0": y0, "x1": lx + lw, "y1": y0 + row_h,
                    "kind": "inner", "idx": idx,
                })

            if has_outer:
                div_y = y + min(n_items, max_rows) * row_h + 6
                div_y = max(div_y, h - outer_reserve + 2)
                c.create_line(lx, div_y, lx + lw, div_y, fill=BORDER_COLOR, width=1)
                oy = div_y + 8
                c.create_text(
                    lx, oy, text=outer_hdr, anchor="nw",
                    fill=ACCENT, font=("Segoe UI", 8, "bold"),
                )
                oy += 17
                for seg in outer_segs:
                    ym = oy + 8
                    c.create_rectangle(lx + 2, ym - 4, lx + 10, ym + 4, fill=seg["color"], outline="")
                    c.create_text(
                        lx + 15, ym, text=seg["label"], anchor="w",
                        fill=FG_TEXT, font=("Segoe UI", 7),
                    )
                    c.create_text(
                        lx + lw - 4, ym,
                        text=f"{_format_bytes(seg['size'])} ({seg['pct']:.1f}%)",
                        anchor="e", fill=FG_MUTED, font=("Consolas", 7),
                    )
                    outer_match = next(
                        (oi for oi, osd in enumerate(self._donut_outer_slices) if osd["seg"] is seg),
                        None,
                    )
                    if outer_match is not None:
                        self._donut_legend_boxes.append({
                            "x0": lx - 2, "y0": oy, "x1": lx + lw, "y1": oy + 17,
                            "kind": "outer", "idx": outer_match,
                        })
                    oy += 18

    def _draw_treemap(self, cur: DirNode, w: int, h: int) -> None:
        c = self.viz_canvas
        items = self._build_treemap_items(cur)
        rects = _squarify_layout(items, 2.0, 2.0, w - 4.0, h - 4.0)
        self._treemap_rects = rects

        for x, y, rw, rh, item in rects:
            x1 = x + rw
            y1 = y + rh
            c.create_rectangle(x, y, x1, y1, fill=item["block_color"], outline="#0d1117", width=1)

            if item["kind"] == "dir" and rw >= 16 and rh >= 12:
                c.create_line(x + 1, y + 1, x1 - 1, y + 1, fill="#cbd5e1", width=1)

            if rw >= 46 and rh >= 18:
                prefix = "▸ " if item["kind"] == "dir" else ""
                name_txt = self._truncate_text(prefix + item["name"], rw - 8, 5.9)
                if name_txt:
                    c.create_text(
                        x + 4, y + 4, text=name_txt, anchor="nw",
                        fill="#f8fafc",
                        font=("Segoe UI", 8, "bold" if item["kind"] == "dir" else "normal"),
                    )
                if rh >= 34 and rw >= 58:
                    size_txt = self._truncate_text(_format_bytes(item["size"]), rw - 8, 5.6)
                    if size_txt:
                        c.create_text(
                            x + 4, y + 19, text=size_txt, anchor="nw",
                            fill="#e2e8f0", font=("Consolas", 7),
                        )

    # --- Obsługa kursora i kliknięć na Canvasie ---

    def _hit_test_donut(self, x: float, y: float) -> tuple[str, int] | None:
        for box in self._donut_legend_boxes:
            if box["x0"] <= x <= box["x1"] and box["y0"] <= y <= box["y1"]:
                return (box["kind"], box["idx"])

        g = self._donut_geom
        if not g:
            return None
        dx = x - g["cx"]
        dy = y - g["cy"]
        dist = math.hypot(dx, dy)
        ang = math.degrees(math.atan2(-dy, dx)) % 360.0

        if g["hole_r"] <= dist <= g["donut_r"]:
            for idx, sdata in enumerate(self._donut_inner_slices):
                if sdata["extent"] >= 359.95:
                    return ("inner", idx)
                rel = (ang - sdata["start"]) % 360.0
                if 0.0 <= rel <= sdata["extent"]:
                    return ("inner", idx)
        elif g["has_outer"] and g["outer_inner_r"] <= dist <= g["outer_r"]:
            for idx, sdata in enumerate(self._donut_outer_slices):
                if sdata["extent"] >= 359.95:
                    return ("outer", idx)
                rel = (ang - sdata["start"]) % 360.0
                if 0.0 <= rel <= sdata["extent"]:
                    return ("outer", idx)
        return None

    def _hit_test_treemap(self, x: float, y: float) -> int | None:
        for idx, (rx, ry, rw, rh, _item) in enumerate(self._treemap_rects):
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                return idx
        return None

    def _set_hover_text(self, raw_text: str) -> None:
        self._raw_hover_text = raw_text
        bar_w = self.hover_bar.winfo_width() if hasattr(self, "hover_bar") else 0
        avail_px = (bar_w - 20) if bar_w > 40 else 540
        self.var_hover.set(self._fit_text_px(raw_text, self._hover_font, avail_px, keep_end=False))

    def _set_hover_default(self) -> None:
        key = "hover_default_ring" if self._view_mode == "ring" else "hover_default_blocks"
        self._set_hover_text(self._t(key))

    def _render_donut_highlight(self, hit: tuple[str, int]) -> None:
        c = self.viz_canvas
        g = self._donut_geom
        if not g:
            return
        kind, idx = hit
        cx, cy = g["cx"], g["cy"]

        if kind == "inner" and 0 <= idx < len(self._donut_inner_slices):
            sdata = self._donut_inner_slices[idx]
            r_in, r_out = g["hole_r"], g["donut_r"]
            hl_col = "#ffffff"
        elif kind == "outer" and 0 <= idx < len(self._donut_outer_slices):
            sdata = self._donut_outer_slices[idx]
            r_in, r_out = g["outer_inner_r"], g["outer_r"]
            hl_col = "#ffffff"
        else:
            return

        if sdata["extent"] >= 359.95:
            c.create_oval(cx - r_out, cy - r_out, cx + r_out, cy + r_out, outline=hl_col, width=2, tags="hover_hl")
            c.create_oval(cx - r_in, cy - r_in, cx + r_in, cy + r_in, outline=hl_col, width=2, tags="hover_hl")
        elif sdata["extent"] >= 0.2:
            pts = _annular_sector_points(cx, cy, r_in, r_out, sdata["start"], sdata["extent"])
            c.create_polygon(pts, fill="", outline=hl_col, width=2, tags="hover_hl")

        for box in self._donut_legend_boxes:
            if box["kind"] == kind and box["idx"] == idx:
                c.create_rectangle(
                    box["x0"], box["y0"], box["x1"], box["y1"],
                    fill="", outline=ACCENT, width=1, tags="hover_hl",
                )

    def _on_viz_motion(self, event) -> None:
        if self._view_mode == "ring":
            hit = self._hit_test_donut(event.x, event.y)
            if hit == self._hovered_key:
                return
            self._hovered_key = hit
            self.viz_canvas.delete("hover_hl")
            if hit is None:
                self._set_hover_default()
                return
            self._render_donut_highlight(hit)
            kind, idx = hit
            if kind == "outer":
                seg = self._donut_outer_slices[idx]["seg"]
                self._set_hover_text(
                    self._t("hover_outer_fmt").format(
                        label=seg["label"],
                        size=_format_bytes(seg["size"]),
                        pct=seg["pct"],
                        scope=seg["scope"],
                    )
                )
            else:
                self._show_item_hover(self._donut_inner_slices[idx]["item"])
        else:
            idx = self._hit_test_treemap(event.x, event.y)
            if idx == self._hovered_block_idx:
                return
            self._hovered_block_idx = idx
            self.viz_canvas.delete("hover_hl")
            if idx is None:
                self._set_hover_default()
                return
            x, y, rw, rh, item = self._treemap_rects[idx]
            self.viz_canvas.create_rectangle(
                x + 1, y + 1, x + rw - 1, y + rh - 1,
                outline=ACCENT, width=2, tags="hover_hl",
            )
            self._show_item_hover(item)

    def _show_item_hover(self, item: dict) -> None:
        cur = self._current_node()
        view_sz = cur.size if (cur and cur.size > 0) else 1
        root_sz = self.root_node.size if (self.root_node and self.root_node.size > 0) else view_sz
        kind_key = {"dir": "hover_dir", "file": "hover_file", "group": "hover_group"}[item["kind"]]
        extra = self._t("hover_files_extra").format(n=_format_int(item["files"])) if item["kind"] != "file" else ""
        disp_path = item["name"] if item["kind"] == "group" else item["path"]

        full_txt = self._t("hover_fmt").format(
            kind=self._t(kind_key),
            path=disp_path,
            size=_format_bytes(item["size"]),
            pct_view=(item["size"] / view_sz) * 100.0,
            pct_root=(item["size"] / root_sz) * 100.0,
            extra=extra,
        )
        bar_w = self.hover_bar.winfo_width() if hasattr(self, "hover_bar") else 0
        avail_px = (bar_w - 20) if bar_w > 40 else 540
        if self._hover_font.measure(full_txt) <= avail_px:
            self._raw_hover_text = full_txt
            self.var_hover.set(full_txt)
            return

        # Zachowaj statystyki, przytnij wyłącznie początek ścieżki
        empty_txt = self._t("hover_fmt").format(
            kind=self._t(kind_key),
            path="",
            size=_format_bytes(item["size"]),
            pct_view=(item["size"] / view_sz) * 100.0,
            pct_root=(item["size"] / root_sz) * 100.0,
            extra=extra,
        )
        path_budget = avail_px - self._hover_font.measure(empty_txt)
        if path_budget >= 60:
            short_path = self._fit_text_px(disp_path, self._hover_font, path_budget, keep_end=True)
            fitted = self._t("hover_fmt").format(
                kind=self._t(kind_key),
                path=short_path,
                size=_format_bytes(item["size"]),
                pct_view=(item["size"] / view_sz) * 100.0,
                pct_root=(item["size"] / root_sz) * 100.0,
                extra=extra,
            )
            self._raw_hover_text = fitted
            self.var_hover.set(fitted)
        else:
            self._set_hover_text(full_txt)

    def _on_viz_leave(self, _event) -> None:
        self._hovered_key = None
        self._hovered_block_idx = None
        self.viz_canvas.delete("hover_hl")
        self._set_hover_default()

    def _item_at_event(self, event) -> dict | None:
        if self._view_mode == "ring":
            hit = self._hit_test_donut(event.x, event.y)
            if hit is not None and hit[0] == "inner" and 0 <= hit[1] < len(self._donut_inner_slices):
                return self._donut_inner_slices[hit[1]]["item"]
            return None
        idx = self._hit_test_treemap(event.x, event.y)
        if idx is not None and 0 <= idx < len(self._treemap_rects):
            return self._treemap_rects[idx][4]
        return None

    def _on_viz_left_click(self, event) -> None:
        item = self._item_at_event(event)
        if item is None:
            return
        if item["kind"] == "dir" and item["node"] is not None:
            self._zoom_into(item["node"])
        elif item["kind"] == "file":
            self._selected_path = item["path"]
            disp = item["path"] if len(item["path"]) <= 110 else ("…" + item["path"][-109:])
            self._set_status(disp, FG_TEXT)

    def _on_viz_right_click(self, event) -> None:
        item = self._item_at_event(event)
        if item is None or item["kind"] == "group":
            return
        self._selected_path = item["path"]
        self._show_context_menu(event.x_root, event.y_root, item["path"], item.get("node"))

    # --- Zakładki prawego panelu (Elementy / Największe / Kategorie) ---

    def _switch_tab(self, tab_id: str) -> None:
        if tab_id == self._active_tab:
            return
        self._active_tab = tab_id
        self._apply_tab_styles()
        if tab_id == "cats":
            self.tree_wrap.pack_forget()
            self.cats_canvas.pack(fill="both", expand=True)
        else:
            self.cats_canvas.pack_forget()
            self.tree_wrap.pack(fill="both", expand=True)
            self._configure_tree_columns()
        self._refresh_right_panel()

    def _apply_tab_styles(self) -> None:
        for tid, btn in self.tab_buttons.items():
            if tid == self._active_tab:
                btn.config(fg=BG_MAIN, bg=ACCENT, activebackground=ACCENT, activeforeground=BG_MAIN)
            else:
                btn.config(fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT)

    def _configure_tree_columns(self) -> None:
        if self._active_tab == "items":
            self.tree.config(columns=("name", "size", "pct"))
            self.tree.heading("name", text=self._t("col_name"), anchor="w")
            self.tree.heading("size", text=self._t("col_size"), anchor="e")
            self.tree.heading("pct", text=self._t("col_pct"), anchor="e")
            self.tree.column("name", width=192, minwidth=110, anchor="w", stretch=True)
            self.tree.column("size", width=76, minwidth=62, anchor="e", stretch=False)
            self.tree.column("pct", width=56, minwidth=46, anchor="e", stretch=False)
        else:
            self.tree.config(columns=("file", "size", "folder"))
            self.tree.heading("file", text=self._t("col_file"), anchor="w")
            self.tree.heading("size", text=self._t("col_size"), anchor="e")
            self.tree.heading("folder", text=self._t("col_folder"), anchor="w")
            self.tree.column("file", width=148, minwidth=95, anchor="w", stretch=True)
            self.tree.column("size", width=72, minwidth=60, anchor="e", stretch=False)
            self.tree.column("folder", width=104, minwidth=70, anchor="w", stretch=True)

    def _refresh_right_panel(self) -> None:
        if self._active_tab == "cats":
            self._draw_categories()
            return

        self.tree.delete(*self.tree.get_children())
        self._tree_item_meta.clear()
        cur = self._current_node()
        if cur is None:
            return

        if self._active_tab == "items":
            rows = []
            for sub in cur.subdirs:
                rows.append((sub.size, "▸ " + sub.name, sub.path, "dir", sub))
            for fsize, fname, fpath, _ci in cur.top_files:
                rows.append((fsize, fname, fpath, "file", None))
            if cur.other_files_size > 0:
                rows.append((
                    cur.other_files_size,
                    self._t("lbl_other_files").format(n=_format_int(cur.other_files_count)),
                    cur.path, "virtual", None,
                ))
            rows.sort(key=lambda r: r[0], reverse=True)
            denom = max(1, cur.size)
            for idx, (sz, label, path, kind, node_obj) in enumerate(rows[:300]):
                tags = []
                if idx % 2 == 1:
                    tags.append("alt")
                if kind == "dir":
                    tags.append("dir")
                elif kind == "virtual":
                    tags.append("virtual")
                iid = self.tree.insert(
                    "", "end",
                    values=(label, _format_bytes(sz), f"{(sz / denom) * 100.0:.1f}%"),
                    tags=tuple(tags),
                )
                self._tree_item_meta[iid] = {"path": path, "kind": kind, "node": node_obj}
        else:
            if cur is self.root_node and self.global_top_files:
                top_list = self.global_top_files
            else:
                top_list = _collect_subtree_top_files(cur, SUBTREE_TOP_LIMIT)

            for idx, (fsize, fname, fpath, _ci) in enumerate(top_list):
                folder_short = os.path.basename(os.path.dirname(fpath)) or os.path.dirname(fpath)
                tags = ("alt",) if idx % 2 == 1 else ()
                iid = self.tree.insert(
                    "", "end",
                    values=(fname, _format_bytes(fsize), folder_short),
                    tags=tags,
                )
                self._tree_item_meta[iid] = {"path": fpath, "kind": "file", "node": None}

        self.tree.yview_moveto(0.0)
        self.tree.focus("")

    def _draw_categories(self) -> None:
        c = self.cats_canvas
        c.delete("all")
        w = max(240, c.winfo_width())
        h = max(200, c.winfo_height())

        cur = self._current_node()
        if cur is None or cur.size <= 0:
            c.create_text(w / 2, h / 2, text="—", fill=FG_MUTED, font=("Segoe UI", 10))
            return

        rows = sorted(
            ((cur.cat_sizes[i], cur.cat_counts[i], i) for i in range(NUM_CATS)),
            key=lambda t: t[0], reverse=True,
        )
        max_sz = max(1, rows[0][0])
        total_sz = max(1, cur.size)
        pad_x = 12
        bar_w = max(60, w - pad_x * 2)
        step_y = max(34, min(46, (h - 20) / NUM_CATS))
        y = 14

        for sz, cnt, cat_idx in rows:
            cat_label = self._cat_name(cat_idx)
            col = CATEGORIES[cat_idx][1]
            pct = (sz / total_sz) * 100.0
            fill_w = 0 if sz == 0 else max(3.0, (sz / max_sz) * bar_w)

            c.create_text(
                pad_x, y, text=cat_label, anchor="nw",
                fill=FG_TEXT if sz > 0 else FG_MUTED, font=("Segoe UI", 8, "bold"),
            )
            stats_txt = f"{_format_bytes(sz)}  •  {pct:.1f}%  •  {_format_int(cnt)} {self._t('rep_files_word')}"
            c.create_text(
                w - pad_x, y, text=stats_txt, anchor="ne",
                fill=FG_MUTED, font=("Consolas", 7),
            )
            bar_y = y + 16
            c.create_rectangle(pad_x, bar_y, pad_x + bar_w, bar_y + 10, fill="#1b2432", outline="")
            if fill_w > 0:
                c.create_rectangle(pad_x, bar_y, pad_x + fill_w, bar_y + 10, fill=col, outline="")
            y += step_y

    def _on_tree_select(self, _event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        meta = self._tree_item_meta.get(sel[0])
        if meta:
            self._selected_path = meta["path"]

    def _on_tree_double_click(self, event) -> None:
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        self.tree.selection_set(row_id)
        meta = self._tree_item_meta.get(row_id)
        if not meta:
            return
        if meta["kind"] == "dir" and meta["node"] is not None:
            self._zoom_into(meta["node"])
        elif meta["kind"] == "file":
            self._open_system_folder(meta["path"])

    def _on_tree_right_click(self, event) -> None:
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        self.tree.selection_set(row_id)
        meta = self._tree_item_meta.get(row_id)
        if not meta or meta["kind"] == "virtual":
            return
        self._selected_path = meta["path"]
        self._show_context_menu(event.x_root, event.y_root, meta["path"], meta.get("node"))

    def _show_context_menu(self, x_root: int, y_root: int, path: str, node: DirNode | None) -> None:
        self.ctx_menu.delete(0, "end")
        if node is not None:
            self.ctx_menu.add_command(
                label=self._t("ctx_enter"), command=lambda n=node: self._zoom_into(n),
            )
        self.ctx_menu.add_command(
            label=self._t("ctx_open_sys"), command=lambda p=path: self._open_system_folder(p),
        )
        self.ctx_menu.add_command(
            label=self._t("ctx_copy"), command=lambda p=path: self._copy_path(p),
        )
        try:
            self.ctx_menu.tk_popup(x_root, y_root)
        finally:
            self.ctx_menu.grab_release()

    # --- Akcje stopki (Otwórz folder, Kopiuj ścieżkę, Kopiuj raport) ---

    def _open_system_folder(self, path: str) -> None:
        if not path:
            return
        try:
            _open_folder_in_system(path)
        except Exception as exc:
            self._set_status(self._t("status_open_err").format(err=exc), STATUS_ERR)

    def _copy_path(self, path: str) -> None:
        if not path:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(path)
        self.root.update()
        self._set_status(self._t("status_copied_path"), STATUS_OK)

    def _copy_report(self) -> None:
        cur = self._current_node()
        if cur is None:
            return
        lines = [
            self._t("rep_title"),
            f"{self._t('rep_date')}: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"{self._t('rep_root')}: {self.root_node.path if self.root_node else cur.path}",
            f"{self._t('rep_view')}: {cur.path}",
            f"{self._t('kpi_scanned')}: {_format_bytes(cur.size)} | "
            f"{self._t('kpi_files')}: {_format_int(cur.files_count)} | "
            f"{self._t('kpi_dirs')}: {_format_int(cur.dirs_count)}",
            "",
            f"{self._t('rep_cats')}:",
        ]
        denom = max(1, cur.size)
        for sz, cnt, cat_idx in sorted(
            ((cur.cat_sizes[i], cur.cat_counts[i], i) for i in range(NUM_CATS)),
            reverse=True,
        ):
            if sz > 0:
                lines.append(
                    f"  - {self._cat_name(cat_idx)}: {_format_bytes(sz)} "
                    f"({(sz / denom) * 100.0:.1f}%, {_format_int(cnt)} {self._t('rep_files_word')})"
                )

        top_files = (
            self.global_top_files[:20]
            if (cur is self.root_node and self.global_top_files)
            else _collect_subtree_top_files(cur, 20)
        )
        if top_files:
            lines.append("")
            lines.append(f"{self._t('rep_top')}:")
            for idx, (fsize, _fname, fpath, _ci) in enumerate(top_files, start=1):
                lines.append(f"  {idx:2d}. {_format_bytes(fsize):>9s}  {fpath}")

        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.root.update()
        self._set_status(self._t("status_copied_report"), STATUS_OK)

    def _set_status(self, message: str, color: str = FG_MUTED) -> None:
        self.lbl_status.config(fg=color)
        self.var_status.set(message)

    def _update_legend_texts(self) -> None:
        for cat_idx, lbl in self._legend_items:
            lbl.config(text=self._cat_name(cat_idx))

    # --- Przełączanie języka PL / EN ---

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.config(text=self._t("btn_close"))
        self.lbl_drives.config(text=self._t("lbl_drives"))
        self.btn_home.config(text=self._t("btn_home"))
        self.lbl_path.config(text=self._t("lbl_path"))
        self.btn_browse.config(text=self._t("btn_browse"))
        self.btn_scan.config(text=self._t("btn_scan"))
        self.btn_stop.config(text=self._t("btn_stop"))
        self.btn_up.config(text=self._t("btn_up"))
        self.btn_open_dir.config(text=self._t("btn_open_dir"))
        self.btn_copy_path.config(text=self._t("btn_copy_path"))
        self.btn_copy_report.config(text=self._t("btn_copy_report"))
        self.btn_view_ring.config(text=self._t("view_ring"))
        self.btn_view_blocks.config(text=self._t("view_blocks"))

        kpi_map = {
            "scanned": "kpi_scanned",
            "free": "kpi_free",
            "files": "kpi_files",
            "dirs": "kpi_dirs",
        }
        for kid, lbl in self.kpi_title_labels.items():
            lbl.config(text=self._t(kpi_map[kid]))

        for tid, tkey in (("items", "tab_items"), ("largest", "tab_largest"), ("cats", "tab_cats")):
            self.tab_buttons[tid].config(text=self._t(tkey))

        if self.skipped_count > 0:
            self.var_kpi_skip_note.set(self._t("kpi_skipped").format(n=_format_int(self.skipped_count)))

        self._update_legend_texts()
        self._configure_tree_columns()
        self._refresh_view()
        if not self._scanning:
            self._set_status(self._t("status_ready"), FG_MUTED)


def open_tool(parent=None, lang=None):
    """
    [PL] Punkt wejścia modułu po weryfikacji SAKS_SESSION_KEY.
    [EN] Module entry point after passing SAKS_SESSION_KEY verification.
    """
    if not _verify_session(parent=parent):
        return None

    resolved_lang = _resolve_lang(lang)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    app = DiskMapApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


open_disk_map = open_tool


if __name__ == "__main__":
    if open_tool() is None:
        sys.exit(0)