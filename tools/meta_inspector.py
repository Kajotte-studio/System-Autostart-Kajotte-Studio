#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta Binary Header, Metadata Inspector & Stripper
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import csv
import html
import os
import re
import shutil
import struct
import subprocess # nosec B404
import sys
import tempfile
import threading
import zlib
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION

# Ciemna paleta kolorów spójna z innymi modułami SAKS Beta / Kajotte Studio.
THEME = {
    "bg_main": "#0b1120",
    "bg_panel": "#111827",
    "bg_card": "#172033",
    "bg_row_alt": "#131c2e",
    "bg_select": "#1e3a8a",
    "border": "#243249",
    "accent": "#3b82f6",
    "accent_hover": "#2563eb",
    "accent_soft": "#60a5fa",
    "danger": "#dc2626",
    "danger_hover": "#b91c1c",
    "text_main": "#e5e7eb",
    "text_muted": "#94a3b8",
    "ok": "#34d399",
    "warn": "#fbbf24",
    "err": "#f87171",
}

DEFAULT_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".bmp",
    ".ico",
    ".tif",
    ".tiff",
    ".pdf",
)
UI_EXT_GROUPS = (
    (".jpg / .jpeg", (".jpg", ".jpeg")),
    (".png", (".png",)),
    (".webp", (".webp",)),
    (".gif", (".gif",)),
    (".bmp", (".bmp",)),
    (".ico", (".ico",)),
    (".tif / .tiff", (".tif", ".tiff")),
    (".pdf", (".pdf",)),
)
EXCLUDED_DEV_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}

MAX_INSPECT_PAYLOAD = 256 * 1024
MAX_ZLIB_BYTES = 64 * 1024
MAX_JPEG_SCAN_BYTES = 64 * 1024 * 1024
MAX_IFD_ENTRIES = 256
COPY_CHUNK_SIZE = 262144

SUPPORTED_META_FORMATS = {"JPEG", "PNG", "WebP", "GIF"}

EXT_EXPECTED_FORMATS = {
    ".jpg": {"JPEG"},
    ".jpeg": {"JPEG"},
    ".jpe": {"JPEG"},
    ".jfif": {"JPEG"},
    ".png": {"PNG"},
    ".webp": {"WebP"},
    ".gif": {"GIF"},
    ".bmp": {"BMP"},
    ".ico": {"ICO"},
    ".tif": {"TIFF"},
    ".tiff": {"TIFF"},
    ".dng": {"TIFF"},
    ".pdf": {"PDF"},
    ".zip": {"ZIP"},
    ".gz": {"GZIP"},
    ".mp3": {"MP3"},
    ".mp4": {"MP4"},
    ".mov": {"MP4"},
    ".wav": {"WAV"},
    ".flac": {"FLAC"},
    ".avi": {"AVI"},
}

TIFF_TYPE_SIZES = {
    1: 1,
    2: 1,
    3: 2,
    4: 4,
    5: 8,
    6: 1,
    7: 1,
    8: 2,
    9: 4,
    10: 8,
    11: 4,
    12: 8,
}

# JPEG: bezpieczne segmenty metadanych (zachowujemy APP0 JFIF oraz APP14 Adobe).
JPEG_REMOVABLE_MARKERS = {
    0xE1,  # APP1: EXIF / XMP / ExtendedXMP
    0xE3,
    0xE4,
    0xE5,
    0xE6,
    0xE7,
    0xE8,
    0xE9,
    0xEA,
    0xEB,  # APP3-APP11: vendor / JUMBF / C2PA
    0xEC,  # APP12: Ducky / PictureInfo
    0xED,  # APP13: IPTC / Photoshop IRB
    0xEF,  # APP15
    0xFE,  # COM: komentarz
}
JPEG_VALID_SCAN_MARKERS = (
    set(range(0xC0, 0xD0))
    | set(range(0xD0, 0xDA))
    | set(range(0xDA, 0xFF))
    | {0x00, 0x01, 0xFF}
)

# PNG: wyłącznie niekrytyczne chunki metadanych (iCCP osobno, tRNS/sRGB/gAMA/cHRM/pHYs zostają).
PNG_REMOVABLE_CHUNKS = {
    b"tEXt",
    b"zTXt",
    b"iTXt",
    b"eXIf",
    b"tIME",
    b"oFFs",
    b"pCAL",
    b"sCAL",
    b"hIST",
    b"sPLT",
    b"caBX",
}
PNG_TEXT_CHUNKS = {b"tEXt", b"zTXt", b"iTXt"}
PNG_INTERESTING_KEYS = {
    "author",
    "artist",
    "creator",
    "copyright",
    "software",
    "comment",
    "description",
    "title",
    "creation time",
    "parameters",
    "prompt",
    "source",
}

XMP_GPS_RE = re.compile(rb"exif:GPS(?:Latitude|Longitude|Position)\b", re.IGNORECASE)
XMP_CREATOR_RE = re.compile(
    rb"<(?:dc:creator|xmp:CreatorTool|tiff:Model|tiff:Make)[^>]*>(?:<rdf:Seq><rdf:li[^>]*>)?([^<]{1,100})",
    re.IGNORECASE,
)

STATUS_ORDER = {
    "MISMATCH": 0,
    "CORRUPT": 1,
    "READ_ERR": 2,
    "GPS": 3,
    "META": 4,
    "UNSUPPORTED": 5,
    "OK": 6,
}

TRANSLATIONS = {
    "pl": {
        "window_title": "SAKS Beta — Inspektor i czyszczenie metadanych",
        "header_title": "SAKS BETA — INSPEKTOR I USUWANIE METADANYCH",
        "header_sub": f"Sygnatury magic bytes, wykrywanie EXIF/GPS/XMP i bezpieczne bezstratne czyszczenie • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "EN",
        "btn_select": "Wybierz katalog",
        "btn_rescan": "Skanuj",
        "ext_label": "Typy:",
        "chk_exclude": "Pomiń .git, __pycache__, .venv, node_modules",
        "chk_skip_empty": "Pomiń puste pliki",
        "chk_include_icc": "Wlicz / usuń profil ICC",
        "chk_strip_trailing": "Wlicz / usuń dane za EOF",
        "chk_only_issues": "Tylko z meta / problemami",
        "strip_mode_label": "Czyszczenie:",
        "chk_overwrite": "Nadpisz oryginały",
        "chk_backup": "Kopia .bak (przy nadpisaniu)",
        "btn_strip_selected": "Usuń meta (wybrane)",
        "btn_strip_all": "Usuń meta (wszystkie)",
        "mode_copy": "zapis kopii (oryginały bezpieczne)",
        "mode_overwrite": "NADPISANIE oryginałów BEZ kopii .bak",
        "mode_overwrite_bak": "nadpisanie oryginałów z kopią .bak",
        "btn_copy": "Kopiuj wykaz",
        "btn_export_txt": "Eksport TXT",
        "btn_export_csv": "Eksport CSV",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "card_total": "Przeskanowane",
        "card_size": "Rozmiar łączny",
        "card_clean": "Po usunięciu meta",
        "card_saved": "Do odzyskania",
        "card_alerts": "Alerty (GPS / Sygn.)",
        "col_file": "Plik",
        "col_format": "Format",
        "col_status": "Status",
        "col_size": "Rozmiar",
        "col_meta": "Metadane",
        "col_after": "Po usunięciu",
        "col_saved_pct": "Oszczędność",
        "col_found": "Znalezione",
        "col_ext": "Rozszerzenie",
        "col_size_b": "Rozmiar (B)",
        "col_meta_b": "Metadane do usunięcia (B)",
        "col_icc_b": "Profil ICC (B)",
        "col_tail_b": "Dane za EOF (B)",
        "col_after_b": "Po usunięciu (B)",
        "col_magic_ok": "Zgodność sygnatury",
        "col_gps": "GPS",
        "col_orient": "Orientacja EXIF",
        "st_OK": "OK",
        "st_META": "Metadane",
        "st_GPS": "GPS!",
        "st_MISMATCH": "Zła sygn.",
        "st_CORRUPT": "Uszkodzony",
        "st_UNSUPPORTED": "Tylko sygn.",
        "st_READ_ERR": "Błąd odczytu",
        "yes": "Tak",
        "no": "Nie",
        "none": "—",
        "detail_hint": "Kliknij plik (Ctrl/Shift dla wielu), aby zobaczyć bajty lub usunąć metadane.",
        "detail_multi_sel": "Zaznaczono: {count} pl.  |  Do usunięcia (kwalifikowane: {elig}): {meta_ex} ({meta_h})",
        "detail_size_fmt": (
            "{path}  |  {status}  |  Rozmiar: {size_ex} ({size_h})  |  "
            "Meta: {meta_ex} ({meta_h})  |  Po usunięciu: {clean_ex} ({clean_h}, -{pct})"
        ),
        "detail_size_simple": "{path}  |  {status}  |  Rozmiar: {size_ex} ({size_h})",
        "detail_icc_fmt": "  |  ICC: {val}",
        "detail_tail_fmt": "  |  Za EOF: {val}",
        "detail_info_fmt": "  |  {info}",
        "note_ok": "Brak usuwalnych metadanych (tryb bieżący)",
        "note_meta": "Do usunięcia: {meta} ({pct}) — sekcje: {tags}",
        "note_tail_only": "Brak sekcji meta w nagłówku, ale są dane za EOF: {tail}",
        "note_gps": "Wykryto dane lokalizacji GPS! Meta: {meta} ({pct})",
        "note_mismatch": "Niezgodność sygnatury: rozszerzenie {ext}, wykryto {fmt}",
        "note_corrupt": "Uszkodzona lub ucięta struktura pliku ({fmt})",
        "note_unsupported": "Sprawdzono sygnaturę ({fmt}); brak modułu usuwania meta dla tego formatu",
        "note_empty": "Pusty plik (0 B)",
        "note_read_err": "Błąd odczytu: {err}",
        "warn_orient": "Orientacja EXIF={val} (usunięcie bez obrócenia pikseli zmieni kadr)",
        "warn_capped": "Plik przekracza limit skanowania EOI (64 MB); czyszczenie i tak działa strumieniowo",
        "warn_vp8x": "WebP VP8X: przy pełnym czyszczeniu możliwy dodatkowy zysk ok. 18 B",
        "label_icc_included": "ICC wliczone",
        "label_icc_kept": "ICC zachowane",
        "label_tail_included": "EOF+ wliczone",
        "label_tail_kept": "EOF+ zachowane",
        "label_thumb": "miniatura {val}",
        "label_make_model": "aparat: {val}",
        "label_software": "program: {val}",
        "label_artist": "autor: {val}",
        "label_date": "data: {val}",
        "label_comment": "komentarz: {val}",
        "label_text": "tekst: {val}",
        "status_ready": "Gotowy do skanowania.",
        "status_scanning": "Skanowanie: {path} ...",
        "status_stripping": "Czyszczenie {idx}/{total}: {name} ...",
        "status_done": (
            "Zakończono: {total} pl. • Łącznie: {size} • Po usunięciu: {clean} "
            "(−{saved}, {pct}) • Alerty: {alerts} ({ms} ms)."
        ),
        "status_done_warn": (
            "Zakończono z uwagami: {total} pl. • Łącznie: {size} • −{saved} ({pct}) • "
            "Alerty: {alerts} • Pom. puste: {empty}, symlinki: {syms}, błędy kat.: {dir_errs} ({ms} ms)."
        ),
        "status_strip_done": (
            "Wyczyszczono: {cleaned} pl. • Oszczędzono: {saved} ({saved_ex}) • "
            "Pominięto: {skipped} • Błędy: {errors}."
        ),
        "status_no_eligible": "Brak plików kwalifikujących się do usunięcia metadanych.",
        "status_select_first": "Zaznacz co najmniej jeden plik w tabeli.",
        "confirm_strip_title": "Potwierdzenie usuwania metadanych",
        "confirm_strip_body": (
            "Pliki do wyczyszczenia: {count}\n"
            "Szacowana oszczędność: {saved} ({saved_ex})\n"
            "Tryb zapisu: {mode}\n\n"
            "Czy kontynuować?"
        ),
        "confirm_strip_orient_warn": (
            "\n\nUWAGA: {rotated} plik(ów) ma tag EXIF Orientation ≠ 1!\n"
            "Bezstratne usunięcie bez obrócenia pikseli może zmienić orientację kadru (np. pion → poziom).\n\n"
            "• Tak — wyczyść wszystkie (łącznie z obróconymi)\n"
            "• Nie — pomiń obrócone i wyczyść pozostałe\n"
            "• Anuluj — przerwij operację"
        ),
        "strip_err_summary_title": "Podsumowanie czyszczenia — uwagi i błędy",
        "strip_err_more": "... (+{n} więcej)",
        "strip_action_cleaned": "WYCZYSZCZONO",
        "strip_action_skipped": "POMINIĘTO",
        "strip_action_error": "BŁĄD",
        "strip_reason_rotated": "EXIF Orientation ≠ 1 (pominięto)",
        "strip_reason_clean": "Brak usuwalnych metadanych",
        "strip_reason_ineligible": "Nieobsługiwany, uszkodzony lub niezgodna sygnatura",
        "strip_reason_symlink": "Pominięto dowiązanie symboliczne",
        "strip_reason_missing": "Plik nie istnieje",
        "strip_reason_verify": "Weryfikacja pliku wyjściowego nie powiodła się — oryginał nietknięty",
        "strip_backup_fmt": " (kopia: {bak})",
        "status_copied": "Skopiowano raport do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "status_no_data": "Brak danych do eksportu.",
        "dialog_pick_title": "Wybierz katalog do inspekcji metadanych",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_csv": "Zapisz raport CSV",
        "dialog_save_html": "Zapisz raport HTML",
        "dialog_err_title": "Błąd",
        "dialog_err_dir": "Wybrana ścieżka nie istnieje lub nie jest katalogiem:\n{path}",
        "dialog_err_ext": "Zaznacz co najmniej jedno rozszerzenie pliku.",
        "report_title": "SAKS Beta — Raport metadanych i rozmiaru plików",
        "report_target": "Katalog docelowy",
        "report_date": "Data wygenerowania",
        "report_extensions": "Rozszerzenia",
        "report_excluded": "Pominięto katalogi robocze",
        "report_skip_empty": "Pominięto puste pliki",
        "report_include_icc": "Profil ICC wliczany/usuwany",
        "report_strip_trailing": "Dane za EOF wliczane/usuwane",
        "report_only_issues": "Filtr (tylko z meta / problemami)",
        "report_skipped_symlinks": "Pominięte dowiązania",
        "report_dir_errors": "Błędy dostępu do katalogów",
        "report_note": "Uwagi i szczegóły",
        "report_empty_list": "Brak pozycji spełniających kryteria.",
        "report_footer": "Wygenerowano modułem SAKS Beta (GPLv3) • Kajotte-studio.com",
        "report_csp_note": "Skanowanie jest read-only; pliki modyfikowane są wyłącznie po uruchomieniu czyszczenia.",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
        "cli_strip_header": "USUWANIE METADANYCH",
        "cli_strip_done": "Wyczyszczono: {cleaned} | Pominięto: {skipped} | Błędy: {errors} | Oszczędzono: {saved} ({saved_ex})",
    },
    "en": {
        "window_title": "SAKS Beta — Metadata Inspector & Stripper",
        "header_title": "SAKS BETA — METADATA INSPECTOR & STRIPPER",
        "header_sub": f"Magic bytes, EXIF/GPS/XMP detection, and safe lossless stripping • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "PL",
        "btn_select": "Select folder",
        "btn_rescan": "Scan",
        "ext_label": "Types:",
        "chk_exclude": "Skip .git, __pycache__, .venv, node_modules",
        "chk_skip_empty": "Skip empty files",
        "chk_include_icc": "Count / strip ICC profile",
        "chk_strip_trailing": "Count / strip trailing EOF bytes",
        "chk_only_issues": "Meta / issues only",
        "strip_mode_label": "Cleaning:",
        "chk_overwrite": "Overwrite originals",
        "chk_backup": ".bak backup (when overwriting)",
        "btn_strip_selected": "Strip meta (selected)",
        "btn_strip_all": "Strip meta (all)",
        "mode_copy": "save copy (originals untouched)",
        "mode_overwrite": "OVERWRITE originals WITHOUT .bak backup",
        "mode_overwrite_bak": "overwrite originals with .bak backup",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_csv": "Export CSV",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "card_total": "Scanned",
        "card_size": "Total size",
        "card_clean": "After strip",
        "card_saved": "Recoverable",
        "card_alerts": "Alerts (GPS / Magic)",
        "col_file": "File",
        "col_format": "Format",
        "col_status": "Status",
        "col_size": "Size",
        "col_meta": "Metadata",
        "col_after": "After strip",
        "col_saved_pct": "Saved",
        "col_found": "Found",
        "col_ext": "Extension",
        "col_size_b": "Size (B)",
        "col_meta_b": "Removable meta (B)",
        "col_icc_b": "ICC profile (B)",
        "col_tail_b": "Trailing EOF (B)",
        "col_after_b": "After strip (B)",
        "col_magic_ok": "Magic match",
        "col_gps": "GPS",
        "col_orient": "EXIF orientation",
        "st_OK": "OK",
        "st_META": "Metadata",
        "st_GPS": "GPS!",
        "st_MISMATCH": "Bad magic",
        "st_CORRUPT": "Corrupt",
        "st_UNSUPPORTED": "Magic only",
        "st_READ_ERR": "Read error",
        "yes": "Yes",
        "no": "No",
        "none": "—",
        "detail_hint": "Click a row (Ctrl/Shift for multiple) to inspect bytes or strip metadata.",
        "detail_multi_sel": "Selected: {count} files  |  Removable (eligible: {elig}): {meta_ex} ({meta_h})",
        "detail_size_fmt": (
            "{path}  |  {status}  |  Size: {size_ex} ({size_h})  |  "
            "Meta: {meta_ex} ({meta_h})  |  After strip: {clean_ex} ({clean_h}, -{pct})"
        ),
        "detail_size_simple": "{path}  |  {status}  |  Size: {size_ex} ({size_h})",
        "detail_icc_fmt": "  |  ICC: {val}",
        "detail_tail_fmt": "  |  Trailing EOF: {val}",
        "detail_info_fmt": "  |  {info}",
        "note_ok": "No removable metadata (current mode)",
        "note_meta": "Removable: {meta} ({pct}) — sections: {tags}",
        "note_tail_only": "No header metadata, but trailing bytes found after EOF: {tail}",
        "note_gps": "GPS location data detected! Meta: {meta} ({pct})",
        "note_mismatch": "Signature mismatch: extension {ext}, detected {fmt}",
        "note_corrupt": "Corrupt or truncated file structure ({fmt})",
        "note_unsupported": "Signature checked ({fmt}); no metadata stripper for this format",
        "note_empty": "Empty file (0 B)",
        "note_read_err": "Read error: {err}",
        "warn_orient": "EXIF Orientation={val} (stripping without rotating pixels changes orientation)",
        "warn_capped": "File exceeded EOI scan limit (64 MB); streaming strip still supported",
        "warn_vp8x": "WebP VP8X: full strip may save an extra ~18 B",
        "label_icc_included": "ICC counted",
        "label_icc_kept": "ICC kept",
        "label_tail_included": "EOF+ counted",
        "label_tail_kept": "EOF+ kept",
        "label_thumb": "thumb {val}",
        "label_make_model": "camera: {val}",
        "label_software": "software: {val}",
        "label_artist": "artist: {val}",
        "label_date": "date: {val}",
        "label_comment": "comment: {val}",
        "label_text": "text: {val}",
        "status_ready": "Ready to scan.",
        "status_scanning": "Scanning: {path} ...",
        "status_stripping": "Cleaning {idx}/{total}: {name} ...",
        "status_done": (
            "Done: {total} files • Total: {size} • After strip: {clean} "
            "(−{saved}, {pct}) • Alerts: {alerts} ({ms} ms)."
        ),
        "status_done_warn": (
            "Done with notes: {total} files • Total: {size} • −{saved} ({pct}) • "
            "Alerts: {alerts} • Skipped empty: {empty}, symlinks: {syms}, dir errors: {dir_errs} ({ms} ms)."
        ),
        "status_strip_done": (
            "Cleaned: {cleaned} files • Saved: {saved} ({saved_ex}) • "
            "Skipped: {skipped} • Errors: {errors}."
        ),
        "status_no_eligible": "No files eligible for metadata removal.",
        "status_select_first": "Select at least one file row in the table.",
        "confirm_strip_title": "Confirm metadata removal",
        "confirm_strip_body": (
            "Files to clean: {count}\n"
            "Estimated savings: {saved} ({saved_ex})\n"
            "Write mode: {mode}\n\n"
            "Continue?"
        ),
        "confirm_strip_orient_warn": (
            "\n\nWARNING: {rotated} file(s) have EXIF Orientation ≠ 1!\n"
            "Lossless stripping without rotating pixels may alter image orientation (e.g. portrait → landscape).\n\n"
            "• Yes — strip all (including rotated)\n"
            "• No — skip rotated and strip the rest\n"
            "• Cancel — abort"
        ),
        "strip_err_summary_title": "Cleaning summary — notes & errors",
        "strip_err_more": "... (+{n} more)",
        "strip_action_cleaned": "CLEANED",
        "strip_action_skipped": "SKIPPED",
        "strip_action_error": "ERROR",
        "strip_reason_rotated": "EXIF Orientation ≠ 1 (skipped)",
        "strip_reason_clean": "No removable metadata",
        "strip_reason_ineligible": "Unsupported, corrupt, or signature mismatch",
        "strip_reason_symlink": "Skipped symbolic link",
        "strip_reason_missing": "File does not exist",
        "strip_reason_verify": "Output file verification failed — original left untouched",
        "strip_backup_fmt": " (backup: {bak})",
        "status_copied": "Report copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "status_no_data": "No scan data available to export.",
        "dialog_pick_title": "Select directory for metadata inspection",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_csv": "Save CSV report",
        "dialog_save_html": "Save HTML report",
        "dialog_err_title": "Error",
        "dialog_err_dir": "The selected path does not exist or is not a directory:\n{path}",
        "dialog_err_ext": "Select at least one file extension.",
        "report_title": "SAKS Beta — Metadata & File Size Report",
        "report_target": "Target directory",
        "report_date": "Generated at",
        "report_extensions": "Extensions",
        "report_excluded": "Skipped dev directories",
        "report_skip_empty": "Skipped empty files",
        "report_include_icc": "Count/strip ICC profile",
        "report_strip_trailing": "Count/strip trailing EOF bytes",
        "report_only_issues": "Filter (meta / issues only)",
        "report_skipped_symlinks": "Skipped symlinks",
        "report_dir_errors": "Directory access errors",
        "report_note": "Notes & details",
        "report_empty_list": "No entries match the current filter.",
        "report_footer": "Generated by SAKS Beta module (GPLv3) • Kajotte-studio.com",
        "report_csp_note": "Scanning is read-only; files are modified only when you run cleaning.",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
        "cli_strip_header": "METADATA STRIPPING",
        "cli_strip_done": "Cleaned: {cleaned} | Skipped: {skipped} | Errors: {errors} | Saved: {saved} ({saved_ex})",
    },
}

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    try:
        import tkinter as _tk
        from tkinter import messagebox as _messagebox

        _root = _tk.Tk()
        _root.withdraw()

        if _messagebox.askyesno(
            "SAKS Beta",
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR)) # nosec B603
            else:
                _messagebox.showerror(
                    "SAKS Beta",
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _root.destroy()
    except ImportError:
        print(
            "SAKS Beta: uruchom moduł przez login.py / launch this module via login.py.",
            file=sys.stderr,
        )
    sys.exit(0)


def detect_default_dir() -> Path:
    """Zwraca katalog główny projektu (nadrzędny względem katalogu tools/)."""
    return BASE_DIR


def normalize_extensions(raw_extensions) -> tuple:
    """Normalizuje rozszerzenia do małych liter z wiodącą kropką bez duplikatów."""
    if isinstance(raw_extensions, str):
        parts = raw_extensions.split(",")
    else:
        parts = list(raw_extensions)

    result = []
    seen = set()
    for part in parts:
        ext = str(part).strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = "." + ext
        if ext not in seen:
            seen.add(ext)
            result.append(ext)
    return tuple(result)


def format_bytes(size: int) -> str:
    """Formatuje rozmiar w czytelnych jednostkach (B / KB / MB / GB)."""
    if size < 1024:
        return f"{size} B"
    val = float(size)
    for unit in ("KB", "MB", "GB", "TB"):
        val /= 1024.0
        if val < 1024.0 or unit == "TB":
            return f"{val:.1f} {unit}" if val >= 10 else f"{val:.2f} {unit}"
    return f"{size} B"


def format_bytes_exact(size: int) -> str:
    """Formatuje dokładną liczbę bajtów z separatorem tysięcy."""
    return f"{size:,}".replace(",", " ") + " B"


def format_pct(saved: int, total: int) -> str:
    """Zwraca udział procentowy zaoszczędzonego rozmiaru."""
    if total <= 0:
        return "0.0%"
    return f"{(saved / total) * 100.0:.1f}%"


def _clean_text(raw: str, limit: int = 90) -> str:
    """Czyści ciągi z metadanych do bezpiecznego jednolinijkowego podglądu."""
    cleaned = "".join(ch if ch >= " " or ch == " " else " " for ch in raw)
    compact = " ".join(cleaned.split())
    if len(compact) > limit:
        return compact[: limit - 1] + "…"
    return compact


def _add_unique(lst: list, value: str) -> None:
    if value and value not in lst:
        lst.append(value)


def detect_format(head: bytes) -> str:
    """Wykrywa rzeczywisty format pliku na podstawie sygnatury magic bytes."""
    if len(head) >= 3 and head[:3] == b"\xff\xd8\xff":
        return "JPEG"
    if len(head) >= 8 and head[:8] == b"\x89PNG\r\n\x1a\n":
        return "PNG"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "WebP"
    if len(head) >= 6 and head[:6] in (b"GIF87a", b"GIF89a"):
        return "GIF"
    if len(head) >= 2 and head[:2] == b"BM":
        return "BMP"
    if len(head) >= 4 and head[:4] == b"\x00\x00\x01\x00":
        return "ICO"
    if len(head) >= 4 and head[:4] in (b"II\x2a\x00", b"MM\x00\x2a"):
        return "TIFF"
    if len(head) >= 5 and head[:5] == b"%PDF-":
        return "PDF"
    if len(head) >= 4 and head[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return "ZIP"
    if len(head) >= 2 and head[:2] == b"\x1f\x8b":
        return "GZIP"
    if len(head) >= 2 and head[:2] == b"MZ":
        return "PE/EXE"
    if len(head) >= 4 and head[:4] == b"\x7fELF":
        return "ELF"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "WAV"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"AVI ":
        return "AVI"
    if len(head) >= 4 and head[:4] == b"fLaC":
        return "FLAC"
    if len(head) >= 8 and head[4:8] == b"ftyp":
        return "MP4"
    if len(head) >= 3 and head[:3] == b"ID3":
        return "MP3"
    if len(head) >= 2 and head[0] == 0xFF and head[1] in (0xFB, 0xF3, 0xF2, 0xFA):
        return "MP3"
    stripped = head.lstrip()
    low = stripped[:32].lower()
    if low.startswith((b"<?xml", b"<svg")):
        return "SVG/XML"
    if low.startswith((b"<!doctype html", b"<html", b"<?php")):
        return "HTML/PHP"
    return "UNKNOWN"


def _read_ifd_entries(tiff: bytes, offset: int, endian: str) -> tuple:
    """Bezpiecznie odczytuje wpisy katalogu IFD w strukturze TIFF/EXIF."""
    if offset <= 0 or offset + 2 > len(tiff):
        return {}, 0
    num_entries = struct.unpack_from(endian + "H", tiff, offset)[0]
    if num_entries > MAX_IFD_ENTRIES:
        num_entries = MAX_IFD_ENTRIES
    pos = offset + 2
    entries = {}
    for _ in range(num_entries):
        if pos + 12 > len(tiff):
            return entries, 0
        tag, ftype, count = struct.unpack_from(endian + "HHI", tiff, pos)
        val_raw = tiff[pos + 8 : pos + 12]
        entries[tag] = (ftype, count, val_raw)
        pos += 12
    next_ifd = 0
    if pos + 4 <= len(tiff):
        next_ifd = struct.unpack_from(endian + "I", tiff, pos)[0]
    return entries, next_ifd


def _decode_tiff_ascii(tiff: bytes, entry: tuple, endian: str) -> str:
    ftype, count, val_raw = entry
    if ftype != 2 or count <= 0:
        return ""
    if count <= 4:
        raw = val_raw[:count]
    else:
        val_off = struct.unpack(endian + "I", val_raw)[0]
        if val_off + count > len(tiff):
            return ""
        raw = tiff[val_off : val_off + min(count, 256)]
    raw = raw.split(b"\x00", 1)[0]
    return _clean_text(raw.decode("utf-8", errors="replace"), limit=64)


def _decode_tiff_int(entry: tuple, endian: str) -> int:
    ftype, count, val_raw = entry
    if count < 1:
        return 0
    if ftype == 3:
        return struct.unpack(endian + "H", val_raw[:2])[0]
    if ftype == 4:
        return struct.unpack(endian + "I", val_raw)[0]
    return 0


def _parse_exif_tiff(tiff: bytes) -> dict:
    """Parsuje podstawowe pola EXIF/TIFF (aparat, program, autor, data, GPS, miniatura)."""
    info = {
        "has_gps": False,
        "make": "",
        "model": "",
        "software": "",
        "artist": "",
        "date": "",
        "orientation": 0,
        "thumb_bytes": 0,
    }
    if len(tiff) < 8:
        return info
    if tiff[:4] == b"II\x2a\x00":
        endian = "<"
    elif tiff[:4] == b"MM\x00\x2a":
        endian = ">"
    else:
        return info

    ifd0_off = struct.unpack_from(endian + "I", tiff, 4)[0]
    ifd0, ifd1_off = _read_ifd_entries(tiff, ifd0_off, endian)
    if not ifd0:
        return info

    if 0x010F in ifd0:
        info["make"] = _decode_tiff_ascii(tiff, ifd0[0x010F], endian)
    if 0x0110 in ifd0:
        info["model"] = _decode_tiff_ascii(tiff, ifd0[0x0110], endian)
    if 0x0131 in ifd0:
        info["software"] = _decode_tiff_ascii(tiff, ifd0[0x0131], endian)
    if 0x013B in ifd0:
        info["artist"] = _decode_tiff_ascii(tiff, ifd0[0x013B], endian)
    if 0x0132 in ifd0:
        info["date"] = _decode_tiff_ascii(tiff, ifd0[0x0132], endian)
    if 0x0112 in ifd0:
        info["orientation"] = _decode_tiff_int(ifd0[0x0112], endian)

    # Podkatalog ExifIFD (DateTimeOriginal)
    if 0x8769 in ifd0:
        exif_off = _decode_tiff_int(ifd0[0x8769], endian)
        exif_ifd, _ = _read_ifd_entries(tiff, exif_off, endian)
        if 0x9003 in exif_ifd:
            dto = _decode_tiff_ascii(tiff, exif_ifd[0x9003], endian)
            if dto:
                info["date"] = dto

    # Podkatalog GPS IFD — sprawdzamy realną obecność współrzędnych lub tagów GPS.
    if 0x8825 in ifd0:
        gps_off = _decode_tiff_int(ifd0[0x8825], endian)
        gps_ifd, _ = _read_ifd_entries(tiff, gps_off, endian)
        if gps_ifd and (0x0002 in gps_ifd or 0x0004 in gps_ifd or 0x0006 in gps_ifd or len(gps_ifd) >= 2):
            info["has_gps"] = True

    # Podkatalog IFD1 (osadzona miniatura JPEG)
    if ifd1_off:
        ifd1, _ = _read_ifd_entries(tiff, ifd1_off, endian)
        if 0x0202 in ifd1:
            info["thumb_bytes"] = _decode_tiff_int(ifd1[0x0202], endian)

    return info


def _merge_exif_info(target: dict, exif: dict) -> None:
    if exif.get("has_gps"):
        target["has_gps"] = True
    for key in ("make", "model", "software", "artist", "date"):
        if exif.get(key) and not target.get(key):
            target[key] = exif[key]
    if exif.get("orientation") and not target.get("orientation"):
        target["orientation"] = exif["orientation"]
    if exif.get("thumb_bytes"):
        target["thumb_bytes"] = max(target.get("thumb_bytes", 0), exif["thumb_bytes"])


def _inspect_xmp_bytes(data: bytes, info: dict) -> None:
    sample = data[:65536]
    if XMP_GPS_RE.search(sample):
        info["has_gps"] = True
    for match in XMP_CREATOR_RE.finditer(sample):
        val = _clean_text(html.unescape(match.group(1).decode("utf-8", errors="replace")), limit=60)
        if val:
            full_tag = match.group(0).lower()
            if b"creatortool" in full_tag and not info.get("software"):
                info["software"] = val
            elif b"creator" in full_tag and not info.get("artist"):
                info["artist"] = val
            elif b"model" in full_tag and not info.get("model"):
                info["model"] = val
            elif b"make" in full_tag and not info.get("make"):
                info["make"] = val


def _find_jpeg_eoi_and_late_meta(fh, start_pos: int, file_size: int) -> tuple:
    """Skanuje strumień po pierwszym SOS w poszukiwaniu końca obrazu (EOI 0xFFD9)."""
    if file_size - start_pos > MAX_JPEG_SCAN_BYTES:
        return None, 0, 0, True

    pos = start_pos
    fh.seek(pos)
    buf = b""
    buf_start = pos
    late_meta = 0
    late_icc = 0

    while True:
        more = fh.read(COPY_CHUNK_SIZE)
        if not more:
            return None, late_meta, late_icc, False
        if buf:
            buf += more
        else:
            buf = more
            buf_start = pos
        pos += len(more)

        idx = 0
        limit = len(buf) - 1
        while idx < limit:
            ff = buf.find(b"\xff", idx, limit)
            if ff == -1:
                idx = limit
                break
            nxt = buf[ff + 1]
            if nxt == 0x00 or (0xD0 <= nxt <= 0xD7):
                idx = ff + 2
                continue
            if nxt == 0xFF:
                idx = ff + 1
                continue
            if nxt not in JPEG_VALID_SCAN_MARKERS:
                return None, late_meta, late_icc, False
            if nxt == 0xD9:
                return buf_start + ff + 2, late_meta, late_icc, False
            if nxt == 0x01:
                idx = ff + 2
                continue

            abs_len_pos = buf_start + ff + 2
            if abs_len_pos + 2 > buf_start + len(buf):
                idx = ff
                break
            seg_len = struct.unpack_from(">H", buf, ff + 2)[0]
            if seg_len < 2:
                return None, late_meta, late_icc, False
            next_abs = abs_len_pos + seg_len
            if next_abs > file_size:
                return None, late_meta, late_icc, False
            if nxt in JPEG_REMOVABLE_MARKERS:
                late_meta += 2 + seg_len
            elif nxt == 0xE2 and seg_len >= 14:
                if abs_len_pos + 14 > buf_start + len(buf):
                    idx = ff
                    break
                if buf[ff + 4 : ff + 16] == b"ICC_PROFILE\x00":
                    late_icc += 2 + seg_len

            if next_abs <= buf_start + len(buf):
                idx = next_abs - buf_start
            else:
                pos = next_abs
                fh.seek(pos)
                buf = b""
                buf_start = pos
                idx = 0
                break

        if buf:
            buf_start += idx
            buf = buf[idx:]


def _inspect_jpeg(fh, file_size: int) -> dict:
    """Analizuje segmenty JPEG i wylicza dokładny rozmiar usuwalnych metadanych."""
    res = {
        "meta_bytes": 0,
        "icc_bytes": 0,
        "trailing_bytes": 0,
        "corrupt": False,
        "scan_capped": False,
        "tags": [],
        "notes_codes": [],
        "exif": {},
        "has_gps": False,
        "comment": "",
        "text_items": [],
    }
    exif_agg = {
        "has_gps": False,
        "make": "",
        "model": "",
        "software": "",
        "artist": "",
        "date": "",
        "orientation": 0,
        "thumb_bytes": 0,
    }

    fh.seek(2)
    while True:
        marker_start = fh.tell()
        if marker_start >= file_size:
            res["corrupt"] = True
            break
        b = fh.read(1)
        if not b or b != b"\xff":
            res["corrupt"] = True
            break
        while b == b"\xff":
            b = fh.read(1)
            if not b:
                res["corrupt"] = True
                break
        if res["corrupt"]:
            break
        marker = b[0]

        if marker == 0xD9:
            res["trailing_bytes"] = file_size - fh.tell()
            break
        if marker == 0x01 or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xDA:
            len_bytes = fh.read(2)
            if len(len_bytes) < 2:
                res["corrupt"] = True
                break
            seg_len = struct.unpack(">H", len_bytes)[0]
            sos_end = fh.tell() + (seg_len - 2)
            if seg_len < 2 or sos_end > file_size:
                res["corrupt"] = True
                break
            eoi_end, late_meta, late_icc, scan_capped = _find_jpeg_eoi_and_late_meta(fh, sos_end, file_size)
            if late_meta:
                res["meta_bytes"] += late_meta
                _add_unique(res["tags"], "META+")
            if late_icc:
                res["icc_bytes"] += late_icc
                _add_unique(res["tags"], "ICC")
            if scan_capped:
                res["scan_capped"] = True
                _add_unique(res["notes_codes"], "warn_capped")
            elif eoi_end is None:
                res["corrupt"] = True
            else:
                res["trailing_bytes"] = max(0, file_size - eoi_end)
            break

        len_bytes = fh.read(2)
        if len(len_bytes) < 2:
            res["corrupt"] = True
            break
        seg_len = struct.unpack(">H", len_bytes)[0]
        payload_len = seg_len - 2
        payload_start = fh.tell()
        seg_end = payload_start + payload_len
        if seg_len < 2 or seg_end > file_size:
            res["corrupt"] = True
            break

        seg_total = seg_end - marker_start
        read_len = min(payload_len, MAX_INSPECT_PAYLOAD)
        payload = fh.read(read_len) if (marker in JPEG_REMOVABLE_MARKERS or marker == 0xE2) else b""

        if marker == 0xE1:
            res["meta_bytes"] += seg_total
            if payload.startswith(b"Exif\x00\x00"):
                _add_unique(res["tags"], "EXIF")
                parsed = _parse_exif_tiff(payload[6:])
                _merge_exif_info(exif_agg, parsed)
                if parsed.get("thumb_bytes"):
                    _add_unique(res["tags"], "THUMB")
            elif payload.startswith(b"http://ns.adobe.com/xap/1.0/\x00"):
                _add_unique(res["tags"], "XMP")
                _inspect_xmp_bytes(payload[29:], exif_agg)
            elif payload.startswith(b"http://ns.adobe.com/xmp/extension/\x00"):
                _add_unique(res["tags"], "XMP")
            else:
                _add_unique(res["tags"], "APP1")
        elif marker == 0xE2:
            if payload.startswith(b"ICC_PROFILE\x00"):
                res["icc_bytes"] += seg_total
                _add_unique(res["tags"], "ICC")
            elif payload.startswith(b"MPF\x00"):
                _add_unique(res["tags"], "MPF")
        elif marker == 0xED:
            res["meta_bytes"] += seg_total
            if payload.startswith(b"Photoshop 3.0\x00"):
                _add_unique(res["tags"], "IPTC")
            else:
                _add_unique(res["tags"], "APP13")
        elif marker == 0xFE:
            res["meta_bytes"] += seg_total
            _add_unique(res["tags"], "COM")
            if payload and not res["comment"]:
                res["comment"] = _clean_text(payload.decode("utf-8", errors="replace"), limit=60)
        elif marker in JPEG_REMOVABLE_MARKERS:
            res["meta_bytes"] += seg_total
            _add_unique(res["tags"], f"APP{marker - 0xE0}")

        fh.seek(seg_end)

    res["exif"] = exif_agg
    res["has_gps"] = exif_agg["has_gps"]
    if res["has_gps"]:
        _add_unique(res["tags"], "GPS")
    return res


def _parse_png_text_chunk(ctype: bytes, payload: bytes, exif_agg: dict) -> str:
    """Wyciąga parę klucz=wartość z chunków tEXt / zTXt / iTXt bez ryzyka bomby zlib."""
    nul = payload.find(b"\x00")
    if nul == -1:
        return ""
    keyword = payload[:nul].decode("latin-1", errors="replace").strip()
    rest = payload[nul + 1 :]
    text_raw = b""

    if ctype == b"tEXt":
        text_raw = rest
    elif ctype == b"zTXt":
        if len(rest) >= 2 and rest[0] == 0:
            try:
                decomp = zlib.decompressobj()
                text_raw = decomp.decompress(rest[1:], MAX_ZLIB_BYTES)
            except zlib.error:
                return ""
    elif ctype == b"iTXt":
        if len(rest) < 3:
            return ""
        comp_flag = rest[0]
        comp_method = rest[1]
        pos = rest.find(b"\x00", 2)
        if pos == -1:
            return ""
        pos2 = rest.find(b"\x00", pos + 1)
        if pos2 == -1:
            return ""
        body = rest[pos2 + 1 :]
        if comp_flag == 1 and comp_method == 0:
            try:
                decomp = zlib.decompressobj()
                text_raw = decomp.decompress(body, MAX_ZLIB_BYTES)
            except zlib.error:
                return ""
        else:
            text_raw = body

    if keyword == "XML:com.adobe.xmp" and text_raw:
        _inspect_xmp_bytes(text_raw, exif_agg)
        return "XMP"

    if keyword.lower() in PNG_INTERESTING_KEYS and text_raw:
        val = _clean_text(text_raw.decode("utf-8", errors="replace"), limit=50)
        if val:
            return f"{keyword}: {val}"
    return keyword


def _inspect_png(fh, file_size: int) -> dict:
    """Analizuje chunki PNG (przeskakuje IDAT przez seek — szybkie także dla dużych plików)."""
    res = {
        "meta_bytes": 0,
        "icc_bytes": 0,
        "trailing_bytes": 0,
        "corrupt": False,
        "tags": [],
        "notes_codes": [],
        "exif": {},
        "has_gps": False,
        "comment": "",
        "text_items": [],
    }
    exif_agg = {
        "has_gps": False,
        "make": "",
        "model": "",
        "software": "",
        "artist": "",
        "date": "",
        "orientation": 0,
        "thumb_bytes": 0,
    }

    pos = 8
    fh.seek(pos)
    saw_iend = False

    while pos + 12 <= file_size:
        hdr = fh.read(8)
        if len(hdr) < 8:
            res["corrupt"] = True
            break
        length, ctype = struct.unpack(">I4s", hdr)
        chunk_end = pos + 12 + length
        if not all(65 <= ch <= 90 or 97 <= ch <= 122 for ch in ctype) or chunk_end > file_size:
            res["corrupt"] = True
            break

        chunk_total = 12 + length
        if ctype == b"IEND":
            saw_iend = True
            res["trailing_bytes"] = max(0, file_size - chunk_end)
            break

        if ctype in PNG_REMOVABLE_CHUNKS:
            res["meta_bytes"] += chunk_total
            tag_name = ctype.decode("ascii")
            if ctype == b"eXIf":
                _add_unique(res["tags"], "EXIF")
                payload = fh.read(min(length, MAX_INSPECT_PAYLOAD))
                parsed = _parse_exif_tiff(payload)
                _merge_exif_info(exif_agg, parsed)
            elif ctype in PNG_TEXT_CHUNKS:
                payload = fh.read(min(length, MAX_INSPECT_PAYLOAD))
                label = _parse_png_text_chunk(ctype, payload, exif_agg)
                if label == "XMP":
                    _add_unique(res["tags"], "XMP")
                else:
                    _add_unique(res["tags"], tag_name)
                    if label and ":" in label and len(res["text_items"]) < 3:
                        res["text_items"].append(label)
            else:
                _add_unique(res["tags"], tag_name)
        elif ctype == b"iCCP":
            res["icc_bytes"] += chunk_total
            _add_unique(res["tags"], "ICC")
        elif ctype == b"pHYs":
            _add_unique(res["tags"], "pHYs")

        pos = chunk_end
        fh.seek(pos)

    if not saw_iend:
        res["corrupt"] = True

    res["exif"] = exif_agg
    res["has_gps"] = exif_agg["has_gps"]
    if res["has_gps"]:
        _add_unique(res["tags"], "GPS")
    return res


def _inspect_webp(fh, file_size: int) -> dict:
    """Analizuje chunki kontenera RIFF/WebP bez wczytywania strumienia obrazu."""
    res = {
        "meta_bytes": 0,
        "icc_bytes": 0,
        "trailing_bytes": 0,
        "corrupt": False,
        "tags": [],
        "notes_codes": [],
        "exif": {},
        "has_gps": False,
        "comment": "",
        "text_items": [],
    }
    exif_agg = {
        "has_gps": False,
        "make": "",
        "model": "",
        "software": "",
        "artist": "",
        "date": "",
        "orientation": 0,
        "thumb_bytes": 0,
    }

    if file_size < 12:
        res["corrupt"] = True
        return res

    fh.seek(4)
    riff_size = struct.unpack("<I", fh.read(4))[0]
    container_end = 8 + riff_size
    if container_end > file_size:
        res["corrupt"] = True
        parse_limit = file_size
    else:
        res["trailing_bytes"] = max(0, file_size - container_end)
        parse_limit = container_end

    pos = 12
    fh.seek(pos)
    has_vp8x = False

    while pos + 8 <= parse_limit:
        hdr = fh.read(8)
        if len(hdr) < 8:
            res["corrupt"] = True
            break
        fourcc, size = struct.unpack("<4sI", hdr)
        padded = size + (size & 1)
        if pos + 8 + size > file_size:
            res["corrupt"] = True
            break
        actual_padded = min(padded, file_size - (pos + 8))
        chunk_total = 8 + actual_padded

        if fourcc == b"EXIF":
            res["meta_bytes"] += chunk_total
            _add_unique(res["tags"], "EXIF")
            payload = fh.read(min(size, MAX_INSPECT_PAYLOAD))
            if payload.startswith(b"Exif\x00\x00"):
                payload = payload[6:]
            parsed = _parse_exif_tiff(payload)
            _merge_exif_info(exif_agg, parsed)
        elif fourcc == b"XMP ":
            res["meta_bytes"] += chunk_total
            _add_unique(res["tags"], "XMP")
            payload = fh.read(min(size, MAX_INSPECT_PAYLOAD))
            _inspect_xmp_bytes(payload, exif_agg)
        elif fourcc == b"ICCP":
            res["icc_bytes"] += chunk_total
            _add_unique(res["tags"], "ICC")
        elif fourcc == b"VP8X":
            has_vp8x = True

        pos += chunk_total
        fh.seek(pos)

    if has_vp8x and (res["meta_bytes"] or res["icc_bytes"]):
        _add_unique(res["notes_codes"], "warn_vp8x")

    res["exif"] = exif_agg
    res["has_gps"] = exif_agg["has_gps"]
    if res["has_gps"]:
        _add_unique(res["tags"], "GPS")
    return res


def _skip_gif_subblocks(fh, file_size: int, capture: int = 0) -> tuple:
    """Przeskakuje podbloki GIF i zwraca (liczba_bajtów_z_terminatorem, ok, próbka)."""
    total = 0
    captured = bytearray()
    while True:
        if fh.tell() >= file_size:
            return total, False, bytes(captured)
        sz_b = fh.read(1)
        if not sz_b:
            return total, False, bytes(captured)
        total += 1
        sz = sz_b[0]
        if sz == 0:
            return total, True, bytes(captured)
        if fh.tell() + sz > file_size:
            return total, False, bytes(captured)
        total += sz
        if capture > len(captured):
            need = min(sz, capture - len(captured))
            captured.extend(fh.read(need))
            rem = sz - need
            if rem:
                fh.seek(rem, os.SEEK_CUR)
        else:
            fh.seek(sz, os.SEEK_CUR)


def _copy_gif_subblocks(in_fh, out_fh, file_size: int) -> None:
    """Kopiuje podbloki GIF aż do bajtu terminatora 0x00."""
    while True:
        if in_fh.tell() >= file_size:
            raise ValueError("Unexpected EOF in GIF sub-blocks")
        sz_b = in_fh.read(1)
        if not sz_b:
            raise ValueError("Unexpected EOF in GIF sub-blocks")
        out_fh.write(sz_b)
        sz = sz_b[0]
        if sz == 0:
            return
        data = in_fh.read(sz)
        if len(data) < sz:
            raise ValueError("Truncated GIF sub-block")
        out_fh.write(data)


def _inspect_gif(fh, file_size: int) -> dict:
    """Analizuje bloki GIF (wykrywa rozszerzenia komentarzy oraz XMP)."""
    res = {
        "meta_bytes": 0,
        "icc_bytes": 0,
        "trailing_bytes": 0,
        "corrupt": False,
        "tags": [],
        "notes_codes": [],
        "exif": {},
        "has_gps": False,
        "comment": "",
        "text_items": [],
    }
    exif_agg = {
        "has_gps": False,
        "make": "",
        "model": "",
        "software": "",
        "artist": "",
        "date": "",
        "orientation": 0,
        "thumb_bytes": 0,
    }

    if file_size < 14:
        res["corrupt"] = True
        return res

    fh.seek(6)
    lsd = fh.read(7)
    if len(lsd) < 7:
        res["corrupt"] = True
        return res
    packed = lsd[4]
    if packed & 0x80:
        gct_size = 3 * (2 ** ((packed & 0x07) + 1))
        fh.seek(gct_size, os.SEEK_CUR)

    saw_trailer = False
    while fh.tell() < file_size:
        intro_b = fh.read(1)
        if not intro_b:
            break
        intro = intro_b[0]
        if intro == 0x3B:
            saw_trailer = True
            res["trailing_bytes"] = max(0, file_size - fh.tell())
            break
        if intro == 0x21:
            lbl_b = fh.read(1)
            if not lbl_b:
                res["corrupt"] = True
                break
            lbl = lbl_b[0]
            if lbl == 0xFE:
                sub_bytes, ok, sample = _skip_gif_subblocks(fh, file_size, capture=128)
                res["meta_bytes"] += 2 + sub_bytes
                _add_unique(res["tags"], "COM")
                if sample and not res["comment"]:
                    res["comment"] = _clean_text(sample.decode("utf-8", errors="replace"), limit=60)
                if not ok:
                    res["corrupt"] = True
                    break
            elif lbl == 0xFF:
                blk_len_b = fh.read(1)
                if not blk_len_b:
                    res["corrupt"] = True
                    break
                blk_len = blk_len_b[0]
                app_id = fh.read(blk_len)
                if len(app_id) < blk_len:
                    res["corrupt"] = True
                    break
                capture = 65536 if app_id == b"XMP DataXMP" else 0
                sub_bytes, ok, sample = _skip_gif_subblocks(fh, file_size, capture=capture)
                if app_id == b"XMP DataXMP":
                    res["meta_bytes"] += 3 + blk_len + sub_bytes
                    _add_unique(res["tags"], "XMP")
                    if sample:
                        _inspect_xmp_bytes(sample, exif_agg)
                if not ok:
                    res["corrupt"] = True
                    break
            else:
                _, ok, _ = _skip_gif_subblocks(fh, file_size)
                if not ok:
                    res["corrupt"] = True
                    break
        elif intro == 0x2C:
            desc = fh.read(9)
            if len(desc) < 9:
                res["corrupt"] = True
                break
            ipacked = desc[8]
            if ipacked & 0x80:
                lct_size = 3 * (2 ** ((ipacked & 0x07) + 1))
                fh.seek(lct_size, os.SEEK_CUR)
            if fh.tell() >= file_size:
                res["corrupt"] = True
                break
            fh.seek(1, os.SEEK_CUR)  # LZW min code size
            _, ok, _ = _skip_gif_subblocks(fh, file_size)
            if not ok:
                res["corrupt"] = True
                break
        else:
            res["corrupt"] = True
            break

    if not saw_trailer:
        res["corrupt"] = True

    res["exif"] = exif_agg
    res["has_gps"] = exif_agg["has_gps"]
    if res["has_gps"]:
        _add_unique(res["tags"], "GPS")
    return res


def _copy_exact(in_fh, out_fh, count: int) -> None:
    """Kopiuje dokładnie `count` bajtów strumieniowo."""
    rem = count
    while rem > 0:
        chunk = in_fh.read(min(COPY_CHUNK_SIZE, rem))
        if not chunk:
            raise ValueError("Unexpected EOF while copying stream")
        out_fh.write(chunk)
        rem -= len(chunk)


def _copy_to_eof(in_fh, out_fh) -> None:
    """Kopiuje pozostałe bajty do końca pliku."""
    while True:
        chunk = in_fh.read(COPY_CHUNK_SIZE)
        if not chunk:
            return
        out_fh.write(chunk)


class _BufferedStream:
    """Lekki bufor strumieniowy do bezpiecznego filtrowania segmentów JPEG w strumieniu SOS."""

    def __init__(self, fh, start_pos: int, file_size: int) -> None:
        self.fh = fh
        self.file_size = file_size
        self.fh.seek(start_pos)
        self.buf = b""

    def ensure(self, n: int) -> None:
        if len(self.buf) >= n:
            return
        parts = [self.buf] if self.buf else []
        have = len(self.buf)
        while have < n:
            more = self.fh.read(max(COPY_CHUNK_SIZE, n - have))
            if not more:
                break
            parts.append(more)
            have += len(more)
        self.buf = b"".join(parts)

    def remaining_bytes(self) -> int:
        return len(self.buf) + max(0, self.file_size - self.fh.tell())

    def read_exact(self, n: int) -> bytes:
        self.ensure(n)
        if len(self.buf) < n:
            raise ValueError("Unexpected EOF in JPEG stream")
        data = self.buf[:n]
        self.buf = self.buf[n:]
        return data

    def skip_exact(self, n: int) -> None:
        if n <= len(self.buf):
            self.buf = self.buf[n:]
            return
        rem = n - len(self.buf)
        self.buf = b""
        target = self.fh.tell() + rem
        if target > self.file_size:
            raise ValueError("Unexpected EOF while skipping JPEG segment")
        self.fh.seek(target)

    def copy_exact(self, out_fh, n: int) -> None:
        rem = n
        if self.buf:
            take = min(rem, len(self.buf))
            out_fh.write(self.buf[:take])
            self.buf = self.buf[take:]
            rem -= take
        if rem > 0:
            _copy_exact(self.fh, out_fh, rem)

    def copy_to_eof(self, out_fh) -> None:
        if self.buf:
            out_fh.write(self.buf)
            self.buf = b""
        _copy_to_eof(self.fh, out_fh)


def _strip_jpeg_stream(in_fh, out_fh, file_size: int, strip_icc: bool, strip_trailing: bool) -> int:
    """Usuwa segmenty metadanych JPEG bez ponownego kodowania obrazu (w pełni strumieniowo)."""
    in_fh.seek(0)
    soi = in_fh.read(2)
    if soi != b"\xff\xd8":
        raise ValueError("Invalid JPEG SOI")
    out_fh.write(soi)
    removed = 0

    while True:
        marker_start = in_fh.tell()
        if marker_start >= file_size:
            raise ValueError("Truncated JPEG before SOS/EOI")
        b = in_fh.read(1)
        if not b or b != b"\xff":
            raise ValueError("Expected JPEG marker prefix 0xFF")
        while b == b"\xff":
            b = in_fh.read(1)
            if not b:
                raise ValueError("Truncated JPEG marker")
        marker = b[0]

        if marker == 0xD9:
            out_fh.write(b"\xff\xd9")
            rem_tail = max(0, file_size - in_fh.tell())
            if strip_trailing:
                removed += rem_tail
            elif rem_tail:
                _copy_to_eof(in_fh, out_fh)
            return removed

        if marker == 0x01 or (0xD0 <= marker <= 0xD7):
            out_fh.write(b"\xff" + bytes([marker]))
            continue

        len_bytes = in_fh.read(2)
        if len(len_bytes) < 2:
            raise ValueError("Truncated JPEG segment length")
        seg_len = struct.unpack(">H", len_bytes)[0]
        payload_len = seg_len - 2
        seg_end = in_fh.tell() + payload_len
        if seg_len < 2 or seg_end > file_size:
            raise ValueError("Invalid JPEG segment length")

        if marker == 0xDA:
            out_fh.write(b"\xff\xda" + len_bytes)
            _copy_exact(in_fh, out_fh, payload_len)
            break

        if marker in JPEG_REMOVABLE_MARKERS:
            in_fh.seek(seg_end)
            removed += seg_end - marker_start
        elif marker == 0xE2 and strip_icc:
            peek_len = min(12, payload_len)
            peek = in_fh.read(peek_len)
            if peek == b"ICC_PROFILE\x00":
                in_fh.seek(seg_end)
                removed += seg_end - marker_start
            else:
                out_fh.write(b"\xff\xe2" + len_bytes + peek)
                _copy_exact(in_fh, out_fh, payload_len - peek_len)
        else:
            out_fh.write(b"\xff" + bytes([marker]) + len_bytes)
            _copy_exact(in_fh, out_fh, payload_len)

    # Faza 2: strumień zakodowanych danych po pierwszym SOS (obsługa progresywnych JPEG i >64 MB).
    bs = _BufferedStream(in_fh, in_fh.tell(), file_size)
    while True:
        if not bs.buf:
            bs.ensure(1)
            if not bs.buf:
                raise ValueError("Missing JPEG EOI marker")

        ff = bs.buf.find(b"\xff")
        if ff == -1:
            out_fh.write(bs.buf)
            bs.buf = b""
            continue
        if ff > 0:
            out_fh.write(bs.buf[:ff])
            bs.buf = bs.buf[ff:]

        bs.ensure(2)
        if len(bs.buf) < 2:
            raise ValueError("Truncated JPEG marker in scan stream")
        nxt = bs.buf[1]

        if nxt == 0xFF:
            out_fh.write(b"\xff")
            bs.buf = bs.buf[1:]
            continue
        if nxt == 0x00 or (0xD0 <= nxt <= 0xD7) or nxt == 0x01:
            out_fh.write(bs.buf[:2])
            bs.buf = bs.buf[2:]
            continue
        if nxt not in JPEG_VALID_SCAN_MARKERS:
            raise ValueError(f"Invalid JPEG marker 0xFF{nxt:02X} in scan stream")

        if nxt == 0xD9:
            out_fh.write(b"\xff\xd9")
            bs.buf = bs.buf[2:]
            if strip_trailing:
                removed += bs.remaining_bytes()
            else:
                bs.copy_to_eof(out_fh)
            return removed

        seg_hdr = bs.read_exact(4)
        seg_len = struct.unpack_from(">H", seg_hdr, 2)[0]
        if seg_len < 2:
            raise ValueError("Invalid JPEG segment length in scan stream")
        payload_len = seg_len - 2
        if payload_len > bs.remaining_bytes():
            raise ValueError("Truncated JPEG segment in scan stream")

        if nxt in JPEG_REMOVABLE_MARKERS:
            bs.skip_exact(payload_len)
            removed += 2 + seg_len
        elif nxt == 0xE2 and strip_icc:
            peek_len = min(12, payload_len)
            peek = bs.read_exact(peek_len)
            if peek == b"ICC_PROFILE\x00":
                bs.skip_exact(payload_len - peek_len)
                removed += 2 + seg_len
            else:
                out_fh.write(seg_hdr + peek)
                bs.copy_exact(out_fh, payload_len - peek_len)
        else:
            out_fh.write(seg_hdr)
            bs.copy_exact(out_fh, payload_len)


def _strip_png_stream(in_fh, out_fh, file_size: int, strip_icc: bool, strip_trailing: bool) -> int:
    """Usuwa niekrytyczne chunki metadanych PNG bez rekompresji IDAT."""
    in_fh.seek(0)
    sig = in_fh.read(8)
    if sig != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    out_fh.write(sig)

    pos = 8
    removed = 0
    saw_iend = False

    while pos + 12 <= file_size:
        hdr = in_fh.read(8)
        if len(hdr) < 8:
            raise ValueError("Truncated PNG chunk header")
        length, ctype = struct.unpack(">I4s", hdr)
        chunk_end = pos + 12 + length
        if not all(65 <= ch <= 90 or 97 <= ch <= 122 for ch in ctype) or chunk_end > file_size:
            raise ValueError("Corrupt PNG chunk structure")

        if ctype == b"IEND":
            saw_iend = True
            out_fh.write(hdr)
            _copy_exact(in_fh, out_fh, length + 4)
            rem_tail = max(0, file_size - chunk_end)
            if strip_trailing:
                removed += rem_tail
            elif rem_tail:
                _copy_to_eof(in_fh, out_fh)
            break

        drop = ctype in PNG_REMOVABLE_CHUNKS or (ctype == b"iCCP" and strip_icc)
        if drop:
            in_fh.seek(chunk_end)
            removed += 12 + length
        else:
            out_fh.write(hdr)
            _copy_exact(in_fh, out_fh, length + 4)
        pos = chunk_end

    if not saw_iend:
        raise ValueError("Missing PNG IEND chunk")
    return removed


def _strip_webp_stream(in_fh, out_fh, file_size: int, strip_icc: bool, strip_trailing: bool) -> int:
    """Usuwa chunki EXIF/XMP(/ICCP) z RIFF/WebP, aktualizuje flagi VP8X oraz rozmiar RIFF."""
    if file_size < 12:
        raise ValueError("Truncated WebP file")

    in_fh.seek(0)
    head = in_fh.read(12)
    if head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        raise ValueError("Invalid WebP header")

    riff_size = struct.unpack_from("<I", head, 4)[0]
    container_end = 8 + riff_size
    if container_end > file_size:
        raise ValueError("Truncated WebP RIFF container")

    # Przebieg 1: szybkie skanowanie struktury chunków (bez wczytywania obrazu).
    chunks = []
    pos = 12
    in_fh.seek(pos)
    vp8x_payload = None
    dropped_exif = False
    dropped_xmp = False
    dropped_icc = False
    other_fourccs = []

    while pos + 8 <= container_end:
        hdr = in_fh.read(8)
        if len(hdr) < 8:
            raise ValueError("Truncated WebP chunk header")
        fourcc, size = struct.unpack("<4sI", hdr)
        padded = size + (size & 1)
        if pos + 8 + size > file_size:
            raise ValueError("Corrupt WebP chunk size")
        actual_padded = min(padded, file_size - (pos + 8))

        is_dropped = False
        if fourcc == b"EXIF":
            is_dropped = True
            dropped_exif = True
        elif fourcc == b"XMP ":
            is_dropped = True
            dropped_xmp = True
        elif fourcc == b"ICCP" and strip_icc:
            is_dropped = True
            dropped_icc = True
        elif fourcc == b"VP8X" and size == 10:
            vp8x_payload = bytearray(in_fh.read(10))
        else:
            other_fourccs.append(fourcc)

        chunks.append((fourcc, pos, size, actual_padded, is_dropped))
        pos += 8 + actual_padded
        in_fh.seek(pos)

    new_vp8x_payload = None
    drop_vp8x = False
    if vp8x_payload is not None and (dropped_exif or dropped_xmp or dropped_icc):
        flags = vp8x_payload[0]
        if dropped_exif:
            flags &= ~0x08  # EXIF bit
        if dropped_xmp:
            flags &= ~0x04  # XMP bit
        if dropped_icc:
            flags &= ~0x20  # ICCP bit
        if flags == 0 and other_fourccs in ([b"VP8 "], [b"VP8L"]):
            drop_vp8x = True
        else:
            vp8x_payload[0] = flags
            new_vp8x_payload = bytes(vp8x_payload)

    # Przebieg 2: zapis oczyszczonego kontenera RIFF/WebP.
    out_fh.write(b"RIFF\x00\x00\x00\x00WEBP")
    riff_body_size = 4
    removed = 0

    for fourcc, c_pos, size, actual_padded, is_dropped in chunks:
        if is_dropped or (fourcc == b"VP8X" and drop_vp8x):
            removed += 8 + actual_padded
            continue
        if fourcc == b"VP8X" and new_vp8x_payload is not None:
            out_fh.write(b"VP8X" + struct.pack("<I", 10) + new_vp8x_payload)
            riff_body_size += 18
            continue

        in_fh.seek(c_pos)
        out_fh.write(in_fh.read(8))
        _copy_exact(in_fh, out_fh, size)
        if size & 1:
            out_fh.write(b"\x00")
            riff_body_size += 8 + size + 1
        else:
            riff_body_size += 8 + size

    rem_tail = max(0, file_size - container_end)
    if strip_trailing:
        removed += rem_tail
    elif rem_tail:
        in_fh.seek(container_end)
        _copy_to_eof(in_fh, out_fh)

    out_fh.seek(4)
    out_fh.write(struct.pack("<I", riff_body_size))
    return removed


def _strip_gif_stream(in_fh, out_fh, file_size: int, strip_trailing: bool) -> int:
    """Usuwa bloki komentarzy (0xFE) oraz XMP DataXMP z pliku GIF (zachowuje animację i pętle)."""
    if file_size < 14:
        raise ValueError("Truncated GIF file")

    in_fh.seek(0)
    hdr = in_fh.read(13)
    if len(hdr) < 13 or hdr[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("Invalid GIF header")
    out_fh.write(hdr)

    packed = hdr[10]
    if packed & 0x80:
        gct_size = 3 * (2 ** ((packed & 0x07) + 1))
        _copy_exact(in_fh, out_fh, gct_size)

    removed = 0
    saw_trailer = False

    while in_fh.tell() < file_size:
        intro_b = in_fh.read(1)
        if not intro_b:
            break
        intro = intro_b[0]

        if intro == 0x3B:
            saw_trailer = True
            out_fh.write(b"\x3b")
            rem_tail = max(0, file_size - in_fh.tell())
            if strip_trailing:
                removed += rem_tail
            elif rem_tail:
                _copy_to_eof(in_fh, out_fh)
            break

        if intro == 0x21:
            lbl_b = in_fh.read(1)
            if not lbl_b:
                raise ValueError("Truncated GIF extension")
            lbl = lbl_b[0]

            if lbl == 0xFE:
                sub_bytes, ok, _ = _skip_gif_subblocks(in_fh, file_size)
                if not ok:
                    raise ValueError("Corrupt GIF comment extension")
                removed += 2 + sub_bytes
            elif lbl == 0xFF:
                blk_len_b = in_fh.read(1)
                if not blk_len_b:
                    raise ValueError("Truncated GIF application extension")
                blk_len = blk_len_b[0]
                app_id = in_fh.read(blk_len)
                if len(app_id) < blk_len:
                    raise ValueError("Truncated GIF application ID")
                if app_id == b"XMP DataXMP":
                    sub_bytes, ok, _ = _skip_gif_subblocks(in_fh, file_size)
                    if not ok:
                        raise ValueError("Corrupt GIF XMP extension")
                    removed += 3 + blk_len + sub_bytes
                else:
                    out_fh.write(b"\x21\xff" + blk_len_b + app_id)
                    _copy_gif_subblocks(in_fh, out_fh, file_size)
            else:
                out_fh.write(b"\x21" + lbl_b)
                _copy_gif_subblocks(in_fh, out_fh, file_size)
        elif intro == 0x2C:
            desc = in_fh.read(9)
            if len(desc) < 9:
                raise ValueError("Truncated GIF image descriptor")
            out_fh.write(b"\x2c" + desc)
            ipacked = desc[8]
            if ipacked & 0x80:
                lct_size = 3 * (2 ** ((ipacked & 0x07) + 1))
                _copy_exact(in_fh, out_fh, lct_size)
            lzw_min = in_fh.read(1)
            if not lzw_min:
                raise ValueError("Truncated GIF LZW min code size")
            out_fh.write(lzw_min)
            _copy_gif_subblocks(in_fh, out_fh, file_size)
        else:
            raise ValueError(f"Unexpected GIF block introducer: 0x{intro:02X}")

    if not saw_trailer:
        raise ValueError("Missing GIF trailer 0x3B")
    return removed


def _unique_clean_path(src: Path) -> Path:
    """Tworzy unikalną ścieżkę `<stem>_clean<ext>` bez nadpisywania istniejących kopii."""
    candidate = src.with_name(f"{src.stem}_clean{src.suffix}")
    idx = 2
    while candidate.exists():
        candidate = src.with_name(f"{src.stem}_clean_{idx}{src.suffix}")
        idx += 1
    return candidate


def _unique_backup_path(src: Path) -> Path:
    """Tworzy unikalną ścieżkę `<nazwa>.bak` bez nadpisywania wcześniejszej kopii zapasowej."""
    candidate = src.with_name(src.name + ".bak")
    idx = 1
    while candidate.exists():
        candidate = src.with_name(f"{src.name}.bak{idx}")
        idx += 1
    return candidate


def is_eligible_for_strip(item: dict) -> bool:
    """Sprawdza, czy wynik inspekcji kwalifikuje plik do bezpiecznego czyszczenia."""
    return (
        item.get("supported", False)
        and item.get("magic_ok", False)
        and item.get("status") not in ("CORRUPT", "READ_ERR", "MISMATCH", "UNSUPPORTED")
        and item.get("removable_bytes", 0) > 0
    )


def has_non_default_orientation(item: dict) -> bool:
    """Zwraca True, jeśli plik ma tag EXIF Orientation różny od domyślnego (2..8)."""
    return (item.get("exif") or {}).get("orientation", 0) in range(2, 9)


def strip_file_metadata(
    src_path: Path,
    *,
    overwrite: bool = False,
    backup: bool = True,
    include_icc: bool = False,
    strip_trailing: bool = False,
    skip_rotated: bool = False,
    output_path: Path = None,
) -> dict:
    """
    Bezstratnie usuwa metadane z pojedynczego pliku (JPEG, PNG, WebP, GIF) z zapisem atomowym
    i obowiązkową weryfikacją struktury pliku wyjściowego przed podmianą.
    """
    src = Path(src_path)
    res = {
        "src": src,
        "dst": None,
        "backup": None,
        "action": "error",
        "reason_code": "",
        "error": "",
        "orig_size": 0,
        "new_size": 0,
        "saved_bytes": 0,
    }

    if not src.exists() or not src.is_file():
        res["reason_code"] = "strip_reason_missing"
        return res
    if src.is_symlink():
        res["action"] = "skipped"
        res["reason_code"] = "strip_reason_symlink"
        return res

    # Ponowna świeża inspekcja bezpośrednio przed zapisem.
    src_info = inspect_file_metadata(
        src,
        rel_path=src.name,
        include_icc=include_icc,
        strip_trailing=strip_trailing,
    )
    res["orig_size"] = src_info["file_size"]

    if (
        not src_info["supported"]
        or not src_info["magic_ok"]
        or src_info["status"] in ("CORRUPT", "READ_ERR", "MISMATCH", "UNSUPPORTED")
    ):
        res["action"] = "skipped"
        res["reason_code"] = "strip_reason_ineligible"
        return res

    if skip_rotated and has_non_default_orientation(src_info):
        res["action"] = "skipped"
        res["reason_code"] = "strip_reason_rotated"
        return res

    can_clean_capped_jpeg = src_info["detected_format"] == "JPEG" and src_info.get("scan_capped")
    if src_info["removable_bytes"] == 0 and not can_clean_capped_jpeg:
        res["action"] = "skipped"
        res["reason_code"] = "strip_reason_clean"
        return res

    if output_path is not None:
        dst = Path(output_path)
    elif overwrite:
        dst = src
    else:
        dst = _unique_clean_path(src)
    res["dst"] = dst

    tmp_path = None
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(dst.parent),
            prefix=f".{dst.stem}_",
            suffix=".saks_tmp",
        )
        os.close(fd)
        tmp_path = Path(tmp_name)

        with open(src, "rb") as in_fh, open(tmp_path, "wb") as out_fh:
            fmt = src_info["detected_format"]
            if fmt == "JPEG":
                _strip_jpeg_stream(in_fh, out_fh, src_info["file_size"], include_icc, strip_trailing)
            elif fmt == "PNG":
                _strip_png_stream(in_fh, out_fh, src_info["file_size"], include_icc, strip_trailing)
            elif fmt == "WebP":
                _strip_webp_stream(in_fh, out_fh, src_info["file_size"], include_icc, strip_trailing)
            elif fmt == "GIF":
                _strip_gif_stream(in_fh, out_fh, src_info["file_size"], strip_trailing)
            else:
                raise ValueError(f"Unsupported format: {fmt}")
            out_fh.flush()
            os.fsync(out_fh.fileno())

        # Weryfikacja wyniku przed nadpisaniem lub udostępnieniem kopii.
        verify = inspect_file_metadata(
            tmp_path,
            rel_path=dst.name,
            include_icc=include_icc,
            strip_trailing=strip_trailing,
        )
        if (
            verify["detected_format"] != src_info["detected_format"]
            or verify["status"] in ("CORRUPT", "READ_ERR", "MISMATCH")
            or verify["removable_bytes"] > 0
        ):
            tmp_path.unlink(missing_ok=True)
            res["action"] = "error"
            res["reason_code"] = "strip_reason_verify"
            return res

        try:
            shutil.copymode(src, tmp_path)
        except OSError:
            pass

        if overwrite and backup:
            bak = _unique_backup_path(src)
            shutil.copy2(src, bak)
            res["backup"] = bak

        os.replace(tmp_path, dst)
        tmp_path = None

        res["action"] = "cleaned"
        res["new_size"] = verify["file_size"]
        res["saved_bytes"] = max(0, src_info["file_size"] - verify["file_size"])
        return res
    except (OSError, ValueError, struct.error) as exc:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
        res["action"] = "error"
        res["error"] = str(exc)
        return res


def format_status(status: str, lang: str = "pl") -> str:
    return TRANSLATIONS[lang].get(f"st_{status}", status)


def build_detail_summary(item: dict, lang: str = "pl") -> str:
    """Buduje zlokalizowany opis wykrytych pól metadanych."""
    t = TRANSLATIONS[lang]
    parts = []
    exif = item.get("exif") or {}

    camera = " ".join(x for x in (exif.get("make", ""), exif.get("model", "")) if x).strip()
    if camera:
        parts.append(t["label_make_model"].format(val=camera))
    if exif.get("software"):
        parts.append(t["label_software"].format(val=exif["software"]))
    if exif.get("artist"):
        parts.append(t["label_artist"].format(val=exif["artist"]))
    if exif.get("date"):
        parts.append(t["label_date"].format(val=exif["date"]))
    if exif.get("thumb_bytes"):
        parts.append(t["label_thumb"].format(val=format_bytes(exif["thumb_bytes"])))
    if exif.get("orientation") and exif["orientation"] in range(2, 9):
        parts.append(t["warn_orient"].format(val=exif["orientation"]))
    if item.get("comment"):
        parts.append(t["label_comment"].format(val=item["comment"]))
    if item.get("text_items"):
        parts.append(t["label_text"].format(val="; ".join(item["text_items"])))
    if item.get("icc_bytes"):
        parts.append(t["label_icc_included"] if item["include_icc"] else t["label_icc_kept"])
    if item.get("trailing_bytes"):
        parts.append(t["label_tail_included"] if item.get("strip_trailing") else t["label_tail_kept"])
    for code in item.get("notes_codes", []):
        if code in t:
            parts.append(t[code])
    return " • ".join(parts)


def format_note(item: dict, lang: str = "pl") -> str:
    """Buduje pełne uzasadnienie statusu dla wybranego pliku."""
    t = TRANSLATIONS[lang]
    st = item["status"]
    if st == "READ_ERR":
        return t["note_read_err"].format(err=item["error_msg"])
    if item["is_empty"]:
        return t["note_empty"]
    if st == "MISMATCH":
        base = t["note_mismatch"].format(ext=item["ext"], fmt=item["detected_format"])
    elif st == "CORRUPT":
        base = t["note_corrupt"].format(fmt=item["detected_format"])
    elif st == "UNSUPPORTED":
        base = t["note_unsupported"].format(fmt=item["detected_format"])
    elif st == "GPS":
        base = t["note_gps"].format(
            meta=format_bytes(item["removable_bytes"]),
            pct=format_pct(item["removable_bytes"], item["file_size"]),
        )
    elif st == "META":
        if item["removable_bytes"] > 0:
            base = t["note_meta"].format(
                meta=format_bytes(item["removable_bytes"]),
                pct=format_pct(item["removable_bytes"], item["file_size"]),
                tags=", ".join(item["tags"]) if item["tags"] else "—",
            )
        else:
            base = t["note_tail_only"].format(tail=format_bytes(item["trailing_bytes"]))
    else:
        base = t["note_ok"]

    extra = build_detail_summary(item, lang)
    return f"{base} | {extra}" if extra else base


def inspect_file_metadata(
    file_path: Path,
    rel_path: str,
    include_icc: bool = False,
    strip_trailing: bool = False,
) -> dict:
    """Inspekcjonuje sygnaturę oraz rozmiar metadanych pojedynczego pliku (read-only)."""
    item = {
        "path": file_path,
        "rel_path": rel_path,
        "ext": file_path.suffix.lower(),
        "detected_format": "UNKNOWN",
        "magic_ok": True,
        "supported": False,
        "status": "OK",
        "file_size": 0,
        "meta_bytes": 0,
        "icc_bytes": 0,
        "trailing_bytes": 0,
        "removable_bytes": 0,
        "clean_size": 0,
        "saved_pct": 0.0,
        "include_icc": include_icc,
        "strip_trailing": strip_trailing,
        "scan_capped": False,
        "tags": [],
        "notes_codes": [],
        "exif": {},
        "has_gps": False,
        "comment": "",
        "text_items": [],
        "is_empty": False,
        "error_msg": "",
    }

    try:
        file_size = file_path.stat().st_size
    except OSError as exc:
        item["status"] = "READ_ERR"
        item["error_msg"] = str(exc)
        return item

    item["file_size"] = file_size
    item["clean_size"] = file_size

    if file_size == 0:
        item["is_empty"] = True
        item["status"] = "CORRUPT"
        item["detected_format"] = "EMPTY"
        return item

    try:
        with open(file_path, "rb") as fh:
            head = fh.read(64)
            fmt = detect_format(head)
            item["detected_format"] = fmt

            expected = EXT_EXPECTED_FORMATS.get(item["ext"])
            magic_ok = (fmt in expected) if expected else True
            item["magic_ok"] = magic_ok

            parsed = None
            if fmt == "JPEG":
                parsed = _inspect_jpeg(fh, file_size)
            elif fmt == "PNG":
                parsed = _inspect_png(fh, file_size)
            elif fmt == "WebP":
                parsed = _inspect_webp(fh, file_size)
            elif fmt == "GIF":
                parsed = _inspect_gif(fh, file_size)
    except OSError as exc:
        item["status"] = "READ_ERR"
        item["error_msg"] = str(exc)
        return item

    if parsed is not None:
        item["supported"] = True
        item["meta_bytes"] = parsed["meta_bytes"]
        item["icc_bytes"] = parsed["icc_bytes"]
        item["trailing_bytes"] = parsed["trailing_bytes"]
        item["scan_capped"] = parsed.get("scan_capped", False)
        item["tags"] = parsed["tags"]
        item["notes_codes"] = parsed["notes_codes"]
        item["exif"] = parsed["exif"]
        item["has_gps"] = parsed["has_gps"]
        item["comment"] = parsed["comment"]
        item["text_items"] = parsed["text_items"]

        removable = (
            parsed["meta_bytes"]
            + (parsed["icc_bytes"] if include_icc else 0)
            + (parsed["trailing_bytes"] if strip_trailing else 0)
        )
        removable = min(removable, file_size)
        clean_size = max(0, file_size - removable)
        item["removable_bytes"] = removable
        item["clean_size"] = clean_size
        item["saved_pct"] = (removable / file_size) * 100.0 if file_size > 0 else 0.0

        if not magic_ok:
            status = "MISMATCH"
        elif parsed["corrupt"]:
            status = "CORRUPT"
        elif parsed["has_gps"]:
            status = "GPS"
        elif removable > 0 or parsed["trailing_bytes"] > 0:
            status = "META"
        else:
            status = "OK"
    else:
        status = "MISMATCH" if not magic_ok else "UNSUPPORTED"

    item["status"] = status
    return item


def _is_link_or_junction(entry: os.DirEntry) -> bool:
    """Sprawdza dowiązania symboliczne oraz punkty połączeń (junction) na Windows."""
    if entry.is_symlink():
        return True
    if hasattr(entry, "is_junction") and entry.is_junction():
        return True
    return False


def _summarize_scan_items(
    root_path: Path,
    items: list,
    extensions: tuple,
    exclude_dev: bool,
    skip_empty: bool,
    include_icc: bool,
    strip_trailing: bool,
    skipped_empty: int,
    skipped_symlinks: int,
    dir_errors: int,
    start_time: datetime,
) -> dict:
    items.sort(key=lambda it: (STATUS_ORDER.get(it["status"], 99), -it["removable_bytes"], it["rel_path"].lower()))

    counts = {
        "total": len(items),
        "total_bytes": 0,
        "total_removable_bytes": 0,
        "total_clean_bytes": 0,
        "total_icc_bytes": 0,
        "total_trailing_bytes": 0,
        "ok": 0,
        "meta": 0,
        "gps": 0,
        "mismatch": 0,
        "corrupt": 0,
        "read_err": 0,
        "unsupported": 0,
    }
    for it in items:
        counts["total_bytes"] += it["file_size"]
        counts["total_removable_bytes"] += it["removable_bytes"]
        counts["total_clean_bytes"] += it["clean_size"]
        counts["total_icc_bytes"] += it["icc_bytes"]
        counts["total_trailing_bytes"] += it["trailing_bytes"]
        st = it["status"]
        if st == "OK":
            counts["ok"] += 1
        elif st == "META":
            counts["meta"] += 1
        elif st == "GPS":
            counts["gps"] += 1
        elif st == "MISMATCH":
            counts["mismatch"] += 1
        elif st == "CORRUPT":
            counts["corrupt"] += 1
        elif st == "READ_ERR":
            counts["read_err"] += 1
        elif st == "UNSUPPORTED":
            counts["unsupported"] += 1

    counts["alerts"] = counts["mismatch"] + counts["corrupt"] + counts["read_err"] + counts["gps"]
    counts["issues"] = counts["alerts"] + counts["meta"]
    elapsed_ms = int((datetime.now() - start_time).total_seconds() * 1000)

    return {
        "root_path": root_path,
        "items": items,
        "counts": counts,
        "extensions": tuple(sorted(set(normalize_extensions(extensions)))),
        "exclude_dev": exclude_dev,
        "skip_empty": skip_empty,
        "include_icc": include_icc,
        "strip_trailing": strip_trailing,
        "skipped_empty": skipped_empty,
        "skipped_symlinks": skipped_symlinks,
        "dir_errors": dir_errors,
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_ms": elapsed_ms,
    }


def scan_project(
    root_path: Path,
    extensions: tuple = DEFAULT_EXTENSIONS,
    exclude_dev: bool = True,
    skip_empty: bool = False,
    include_icc: bool = False,
    strip_trailing: bool = False,
) -> dict:
    """Iteracyjnie skanuje katalog lub pojedynczy plik i zbiera metryki metadanych."""
    start_time = datetime.now()
    root_path = root_path.resolve()
    ext_set = set(normalize_extensions(extensions))

    if root_path.is_file():
        item = inspect_file_metadata(
            root_path,
            rel_path=root_path.name,
            include_icc=include_icc,
            strip_trailing=strip_trailing,
        )
        items = [] if (item["is_empty"] and skip_empty) else [item]
        return _summarize_scan_items(
            root_path=root_path.parent,
            items=items,
            extensions=(root_path.suffix.lower() or ".*",),
            exclude_dev=exclude_dev,
            skip_empty=skip_empty,
            include_icc=include_icc,
            strip_trailing=strip_trailing,
            skipped_empty=1 if (item["is_empty"] and skip_empty) else 0,
            skipped_symlinks=0,
            dir_errors=0,
            start_time=start_time,
        )

    stack = [root_path]
    items = []
    dir_errors = 0
    skipped_symlinks = 0
    skipped_empty = 0

    while stack:
        current_dir = stack.pop()
        try:
            with os.scandir(current_dir) as entries:
                for entry in entries:
                    try:
                        if _is_link_or_junction(entry):
                            skipped_symlinks += 1
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            if exclude_dev and entry.name in EXCLUDED_DEV_DIRS:
                                continue
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            file_path = Path(entry.path)
                            if file_path.suffix.lower() not in ext_set:
                                continue
                            rel = file_path.relative_to(root_path).as_posix()
                            item = inspect_file_metadata(
                                file_path,
                                rel_path=rel,
                                include_icc=include_icc,
                                strip_trailing=strip_trailing,
                            )
                            if item["is_empty"] and skip_empty:
                                skipped_empty += 1
                                continue
                            items.append(item)
                    except OSError:
                        dir_errors += 1
        except OSError:
            dir_errors += 1

    return _summarize_scan_items(
        root_path=root_path,
        items=items,
        extensions=tuple(ext_set),
        exclude_dev=exclude_dev,
        skip_empty=skip_empty,
        include_icc=include_icc,
        strip_trailing=strip_trailing,
        skipped_empty=skipped_empty,
        skipped_symlinks=skipped_symlinks,
        dir_errors=dir_errors,
        start_time=start_time,
    )


def filter_items(items: list, only_issues: bool = False) -> list:
    if only_issues:
        return [it for it in items if it["status"] not in ("OK", "UNSUPPORTED")]
    return list(items)


def sort_items(items: list, sort_key: str, descending: bool) -> list:
    if sort_key == "format":
        return sorted(items, key=lambda it: (it["detected_format"].lower(), it["rel_path"].lower()), reverse=descending)
    if sort_key == "status":
        return sorted(items, key=lambda it: (STATUS_ORDER.get(it["status"], 99), -it["removable_bytes"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "size":
        return sorted(items, key=lambda it: (it["file_size"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "meta":
        return sorted(items, key=lambda it: (it["removable_bytes"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "after":
        return sorted(items, key=lambda it: (it["clean_size"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "saved_pct":
        return sorted(items, key=lambda it: (it["saved_pct"], it["removable_bytes"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "found":
        return sorted(items, key=lambda it: (", ".join(it["tags"]).lower(), it["rel_path"].lower()), reverse=descending)
    return sorted(items, key=lambda it: it["rel_path"].lower(), reverse=descending)


def build_txt_report(result: dict, lang: str = "pl", only_issues: bool = False) -> str:
    """Buduje czytelny raport tekstowy z rozmiarami przed i po usunięciu metadanych."""
    t = TRANSLATIONS[lang]
    c = result["counts"]
    visible = filter_items(result["items"], only_issues=only_issues)
    bool_str = lambda val: t["yes"] if val else t["no"]
    pct_total = format_pct(c["total_removable_bytes"], c["total_bytes"])

    lines = [
        "=" * 96,
        t["report_title"].upper(),
        "=" * 96,
        f"{t['report_target']}: {result['root_path']}",
        f"{t['report_date']}: {result['scanned_at']}",
        f"{t['report_extensions']}: {', '.join(result['extensions'])}",
        f"{t['report_excluded']}: {bool_str(result['exclude_dev'])} | {t['report_skip_empty']}: {bool_str(result['skip_empty'])} ({result['skipped_empty']})",
        (
            f"{t['report_include_icc']}: {bool_str(result['include_icc'])} | "
            f"{t['report_strip_trailing']}: {bool_str(result.get('strip_trailing', False))} | "
            f"{t['report_only_issues']}: {bool_str(only_issues)}"
        ),
        (
            f"{t['card_total']}: {c['total']} | "
            f"{t['card_size']}: {format_bytes(c['total_bytes'])} ({format_bytes_exact(c['total_bytes'])})"
        ),
        (
            f"{t['card_clean']}: {format_bytes(c['total_clean_bytes'])} ({format_bytes_exact(c['total_clean_bytes'])}) | "
            f"{t['card_saved']}: {format_bytes(c['total_removable_bytes'])} ({format_bytes_exact(c['total_removable_bytes'])}, {pct_total})"
        ),
        (
            f"{t['card_alerts']}: {c['alerts']} (GPS: {c['gps']}, {t['st_MISMATCH']}: {c['mismatch']}, "
            f"{t['st_CORRUPT']}: {c['corrupt']}, {t['st_READ_ERR']}: {c['read_err']}) | "
            f"{t['report_skipped_symlinks']}: {result['skipped_symlinks']} | {t['report_dir_errors']}: {result['dir_errors']}"
        ),
        f"{t['report_csp_note']}",
        "-" * 96,
    ]

    if not visible:
        lines.append(t["report_empty_list"])
    else:
        for it in visible:
            st_lbl = format_status(it["status"], lang)
            tags_str = ", ".join(it["tags"]) if it["tags"] else t["none"]
            if it["supported"]:
                size_line = (
                    f"{t['col_size']}: {format_bytes_exact(it['file_size'])} ({format_bytes(it['file_size'])}) | "
                    f"{t['col_meta']}: {format_bytes_exact(it['removable_bytes'])} ({format_bytes(it['removable_bytes'])}) | "
                    f"{t['col_after']}: {format_bytes_exact(it['clean_size'])} ({format_bytes(it['clean_size'])}, -{format_pct(it['removable_bytes'], it['file_size'])})"
                )
            else:
                size_line = (
                    f"{t['col_size']}: {format_bytes_exact(it['file_size'])} ({format_bytes(it['file_size'])}) | "
                    f"{t['col_meta']}: {t['none']} | {t['col_after']}: {t['none']}"
                )
            extra_sizes = []
            if it["icc_bytes"]:
                extra_sizes.append(f"ICC: {format_bytes_exact(it['icc_bytes'])}")
            if it["trailing_bytes"]:
                extra_sizes.append(f"EOF+: {format_bytes_exact(it['trailing_bytes'])}")
            if extra_sizes:
                size_line += " | " + ", ".join(extra_sizes)

            lines.append(
                f"[{st_lbl:<11}] {it['rel_path']}  [{it['detected_format']}]\n"
                f"              {size_line}\n"
                f"              {t['col_found']}: {tags_str}\n"
                f"              {t['report_note']}: {format_note(it, lang)}"
            )

    lines.append("-" * 96)
    lines.append(t["report_footer"])
    lines.append("=" * 96)
    return "\n".join(lines)


def build_csv_rows(result: dict, lang: str = "pl", only_issues: bool = False) -> list:
    """Przygotowuje wiersze CSV z dokładnymi wartościami w bajtach do analizy w arkuszu."""
    t = TRANSLATIONS[lang]
    visible = filter_items(result["items"], only_issues=only_issues)
    rows = [[
        t["col_file"],
        t["col_ext"],
        t["col_format"],
        t["col_magic_ok"],
        t["col_status"],
        t["col_size_b"],
        t["col_meta_b"],
        t["col_icc_b"],
        t["col_tail_b"],
        t["col_after_b"],
        t["col_saved_pct"],
        t["col_gps"],
        t["col_orient"],
        t["col_found"],
        t["report_note"],
    ]]
    for it in visible:
        orient = (it.get("exif") or {}).get("orientation", 0)
        rows.append([
            it["rel_path"],
            it["ext"],
            it["detected_format"],
            t["yes"] if it["magic_ok"] else t["no"],
            format_status(it["status"], lang),
            it["file_size"],
            it["removable_bytes"] if it["supported"] else "",
            it["icc_bytes"] if it["supported"] else "",
            it["trailing_bytes"] if it["supported"] else "",
            it["clean_size"] if it["supported"] else "",
            f"{it['saved_pct']:.2f}" if it["supported"] else "",
            t["yes"] if it["has_gps"] else t["no"],
            orient if orient else "",
            ", ".join(it["tags"]),
            format_note(it, lang),
        ])
    return rows


def build_html_report(result: dict, default_lang: str = "pl", only_issues: bool = False) -> str:
    """Generuje samodzielny raport HTML/CSS z przełącznikiem PL/EN w czystym CSS (bez JS)."""
    c = result["counts"]
    visible = filter_items(result["items"], only_issues=only_issues)
    checked_attr = " checked" if default_lang == "en" else ""
    escaped_root = html.escape(str(result["root_path"]), quote=True)
    escaped_ext = html.escape(", ".join(result["extensions"]), quote=True)
    pct_total = format_pct(c["total_removable_bytes"], c["total_bytes"])
    strip_trailing = result.get("strip_trailing", False)

    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    yn = lambda val, tdict: tdict["yes"] if val else tdict["no"]

    status_cls_map = {
        "OK": "st-ok",
        "META": "st-meta",
        "GPS": "st-err",
        "MISMATCH": "st-err",
        "CORRUPT": "st-err",
        "READ_ERR": "st-err",
        "UNSUPPORTED": "st-muted",
    }

    rows_html = []
    if not visible:
        rows_html.append(
            f'<tr><td colspan="8" class="muted center">'
            f'<span class="t-pl">{html.escape(pl_t["report_empty_list"])}</span>'
            f'<span class="t-en">{html.escape(en_t["report_empty_list"])}</span>'
            f'</td></tr>'
        )
    else:
        for it in visible:
            st = it["status"]
            cls = status_cls_map.get(st, "st-muted")
            rel_esc = html.escape(it["rel_path"], quote=True)
            fmt_esc = html.escape(it["detected_format"])
            tags_esc = html.escape(", ".join(it["tags"]) if it["tags"] else "—")
            size_title = html.escape(format_bytes_exact(it["file_size"]), quote=True)
            meta_cell = (
                f'<td class="mono num" title="{html.escape(format_bytes_exact(it["removable_bytes"]), quote=True)}">'
                f'{html.escape(format_bytes(it["removable_bytes"]))}</td>'
                if it["supported"]
                else '<td class="mono muted num">—</td>'
            )
            after_cell = (
                f'<td class="mono num" title="{html.escape(format_bytes_exact(it["clean_size"]), quote=True)}">'
                f'{html.escape(format_bytes(it["clean_size"]))}</td>'
                if it["supported"]
                else '<td class="mono muted num">—</td>'
            )
            pct_cell = (
                f'<td class="mono num">{html.escape(format_pct(it["removable_bytes"], it["file_size"]))}</td>'
                if it["supported"]
                else '<td class="mono muted num">—</td>'
            )
            note_pl = html.escape(format_note(it, "pl"))
            note_en = html.escape(format_note(it, "en"))
            sub_note = ""
            if st != "OK" or it["icc_bytes"] or it["tags"]:
                sub_note = (
                    f'<div class="note-txt">'
                    f'<span class="t-pl">{note_pl}</span>'
                    f'<span class="t-en">{note_en}</span>'
                    f'</div>'
                )
            rows_html.append(
                f'<tr>'
                f'<td><span class="mono">{rel_esc}</span>{sub_note}</td>'
                f'<td class="mono muted">{fmt_esc}</td>'
                f'<td><span class="badge {cls}">'
                f'<span class="t-pl">{html.escape(format_status(st, "pl"))}</span>'
                f'<span class="t-en">{html.escape(format_status(st, "en"))}</span>'
                f'</span></td>'
                f'<td class="mono num" title="{size_title}">{html.escape(format_bytes(it["file_size"]))}</td>'
                f'{meta_cell}'
                f'{after_cell}'
                f'{pct_cell}'
                f'<td class="mono muted">{tags_esc}</td>'
                f'</tr>'
            )

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>SAKS Beta — Metadata &amp; Size Report</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: {THEME["bg_main"]};
    color: {THEME["text_main"]};
    line-height: 1.45;
  }}
  .lang-input {{ position: absolute; opacity: 0; pointer-events: none; }}
  .t-en {{ display: none; }}
  .lang-input:checked ~ .page .t-pl {{ display: none; }}
  .lang-input:checked ~ .page .t-en {{ display: inline; }}
  .page {{ max-width: 1320px; margin: 0 auto; padding: 24px 16px 40px; }}
  .header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; padding: 18px 20px; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  h1 {{ margin: 0; font-size: 20px; letter-spacing: 0.4px; color: {THEME["accent_soft"]}; }}
  .sub {{ margin-top: 4px; font-size: 13px; color: {THEME["text_muted"]}; word-break: break-all; }}
  .lang-btn {{
    cursor: pointer; user-select: none; padding: 8px 14px; border-radius: 6px;
    background: {THEME["accent"]}; color: #fff; font-weight: 600; font-size: 13px;
  }}
  .cards {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 12px; margin: 16px 0;
  }}
  .card {{
    background: {THEME["bg_card"]}; border: 1px solid {THEME["border"]};
    border-radius: 8px; padding: 14px 16px;
  }}
  .card-label {{ font-size: 12px; color: {THEME["text_muted"]}; margin-bottom: 4px; }}
  .card-val {{ font-size: 22px; font-weight: 700; color: {THEME["text_main"]}; }}
  .card-sub {{ margin-top: 2px; font-size: 11.5px; color: {THEME["text_muted"]}; }}
  .c-accent {{ color: {THEME["accent_soft"]}; }}
  .c-ok {{ color: {THEME["ok"]}; }}
  .c-warn {{ color: {THEME["warn"]}; }}
  .c-err {{ color: {THEME["err"]}; }}
  .wrap {{
    overflow-x: auto; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 9px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; vertical-align: top; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; white-space: nowrap; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 12px; }}
  .num {{ text-align: right; white-space: nowrap; }}
  .muted {{ color: {THEME["text_muted"]}; }}
  .center {{ text-align: center; padding: 20px; }}
  .note-txt {{ margin-top: 3px; font-size: 11.5px; color: {THEME["text_muted"]}; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; white-space: nowrap; border: 1px solid transparent;
  }}
  .st-ok {{ color: {THEME["ok"]}; background: #0f2c27; border-color: #1f5c4e; }}
  .st-meta {{ color: {THEME["warn"]}; background: #2d2410; border-color: #6b531c; }}
  .st-err {{ color: {THEME["err"]}; background: #33171b; border-color: #6e2b33; }}
  .st-muted {{ color: {THEME["text_muted"]}; background: #1e293b; border-color: #334155; }}
  .meta, footer {{ margin-top: 14px; font-size: 12px; color: {THEME["text_muted"]}; }}
  footer {{ text-align: center; padding-top: 10px; }}
</style>
</head>
<body>
<input type="checkbox" id="lang-toggle" class="lang-input"{checked_attr}>
<div class="page">
  <div class="header">
    <div>
      <h1>
        <span class="t-pl">{html.escape(pl_t["report_title"])}</span>
        <span class="t-en">{html.escape(en_t["report_title"])}</span>
      </h1>
      <div class="sub">{escaped_root}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">{html.escape(pl_t["lang_btn"])}</span>
      <span class="t-en">{html.escape(en_t["lang_btn"])}</span>
    </label>
  </div>

  <div class="cards">
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_total"]}</span><span class="t-en">{en_t["card_total"]}</span></div>
      <div class="card-val c-accent">{c["total"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_size"]}</span><span class="t-en">{en_t["card_size"]}</span></div>
      <div class="card-val">{html.escape(format_bytes(c["total_bytes"]))}</div>
      <div class="card-sub mono">{html.escape(format_bytes_exact(c["total_bytes"]))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_clean"]}</span><span class="t-en">{en_t["card_clean"]}</span></div>
      <div class="card-val c-ok">{html.escape(format_bytes(c["total_clean_bytes"]))}</div>
      <div class="card-sub mono">{html.escape(format_bytes_exact(c["total_clean_bytes"]))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_saved"]}</span><span class="t-en">{en_t["card_saved"]}</span></div>
      <div class="card-val c-warn">{html.escape(format_bytes(c["total_removable_bytes"]))} ({pct_total})</div>
      <div class="card-sub mono">{html.escape(format_bytes_exact(c["total_removable_bytes"]))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_alerts"]}</span><span class="t-en">{en_t["card_alerts"]}</span></div>
      <div class="card-val c-err">{c["alerts"]}</div>
    </div>
  </div>

  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_file"]}</span><span class="t-en">{en_t["col_file"]}</span></th>
          <th><span class="t-pl">{pl_t["col_format"]}</span><span class="t-en">{en_t["col_format"]}</span></th>
          <th><span class="t-pl">{pl_t["col_status"]}</span><span class="t-en">{en_t["col_status"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_size"]}</span><span class="t-en">{en_t["col_size"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_meta"]}</span><span class="t-en">{en_t["col_meta"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_after"]}</span><span class="t-en">{en_t["col_after"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_saved_pct"]}</span><span class="t-en">{en_t["col_saved_pct"]}</span></th>
          <th><span class="t-pl">{pl_t["col_found"]}</span><span class="t-en">{en_t["col_found"]}</span></th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>

  <div class="meta">
    <span class="t-pl">{pl_t["report_date"]}: {result["scanned_at"]} • {pl_t["report_extensions"]}: {escaped_ext} • {pl_t["report_include_icc"]}: {yn(result["include_icc"], pl_t)} • {pl_t["report_strip_trailing"]}: {yn(strip_trailing, pl_t)} • {pl_t["report_excluded"]}: {yn(result["exclude_dev"], pl_t)} • {pl_t["report_skipped_symlinks"]}: {result["skipped_symlinks"]} • {pl_t["report_dir_errors"]}: {result["dir_errors"]} • {html.escape(pl_t["report_csp_note"])}</span>
    <span class="t-en">{en_t["report_date"]}: {result["scanned_at"]} • {en_t["report_extensions"]}: {escaped_ext} • {en_t["report_include_icc"]}: {yn(result["include_icc"], en_t)} • {en_t["report_strip_trailing"]}: {yn(strip_trailing, en_t)} • {en_t["report_excluded"]}: {yn(result["exclude_dev"], en_t)} • {en_t["report_skipped_symlinks"]}: {result["skipped_symlinks"]} • {en_t["report_dir_errors"]}: {result["dir_errors"]} • {html.escape(en_t["report_csp_note"])}</span>
  </div>
  <footer>
    <span class="t-pl">{html.escape(pl_t["report_footer"])}</span>
    <span class="t-en">{html.escape(en_t["report_footer"])}</span>
  </footer>
</div>
</body>
</html>
"""


def run_gui(
    initial_dir: Path,
    initial_lang: str = "pl",
    initial_extensions: tuple = DEFAULT_EXTENSIONS,
    initial_exclude_dev: bool = True,
    initial_skip_empty: bool = False,
    initial_include_icc: bool = False,
    initial_strip_trailing: bool = False,
    initial_only_issues: bool = False,
) -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class SaksMetaApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.target_dir = initial_dir
            self.sort_key = "meta"
            self.sort_desc = True
            self.scan_result = None
            self._iid_to_item = {}
            self._selected_items = []
            self._scan_token = 0
            self._busy = False
            self._closing = False

            self.exclude_dev_var = tk.BooleanVar(value=initial_exclude_dev)
            self.skip_empty_var = tk.BooleanVar(value=initial_skip_empty)
            self.include_icc_var = tk.BooleanVar(value=initial_include_icc)
            self.strip_trailing_var = tk.BooleanVar(value=initial_strip_trailing)
            self.only_issues_var = tk.BooleanVar(value=initial_only_issues)
            self.overwrite_var = tk.BooleanVar(value=False)
            self.backup_var = tk.BooleanVar(value=True)

            active_exts = set(normalize_extensions(initial_extensions))
            self.ext_group_vars = {}
            grouped_known = set()
            for label, exts in UI_EXT_GROUPS:
                grouped_known.update(exts)
                self.ext_group_vars[label] = (
                    tk.BooleanVar(value=any(e in active_exts for e in exts)),
                    exts,
                )
            self.extra_extensions = tuple(e for e in active_exts if e not in grouped_known)

            self.geometry("1260x780")
            self.minsize(1020, 620)
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()
            self._sync_backup_state()
            self.start_scan(self.target_dir)

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _close_app(self) -> None:
            self._closing = True
            self._scan_token += 1
            self.destroy()

        def _configure_styles(self) -> None:
            style = ttk.Style(self)
            style.theme_use("clam")

            style.configure(
                "Saks.Treeview",
                background=THEME["bg_panel"],
                fieldbackground=THEME["bg_panel"],
                foreground=THEME["text_main"],
                borderwidth=0,
                rowheight=26,
                font=("Consolas", 10),
            )
            style.map(
                "Saks.Treeview",
                background=[("selected", THEME["bg_select"])],
                foreground=[("selected", "#ffffff")],
            )
            style.configure(
                "Saks.Treeview.Heading",
                background=THEME["bg_card"],
                foreground=THEME["accent_soft"],
                borderwidth=1,
                bordercolor=THEME["border"],
                relief="flat",
                font=("Segoe UI", 10, "bold"),
                padding=(8, 6),
            )
            style.map(
                "Saks.Treeview.Heading",
                background=[("active", THEME["border"])],
                foreground=[("active", "#ffffff")],
            )
            style.configure(
                "Saks.Vertical.TScrollbar",
                background=THEME["bg_card"],
                troughcolor=THEME["bg_main"],
                bordercolor=THEME["border"],
                arrowcolor=THEME["text_muted"],
            )
            style.configure(
                "Saks.Horizontal.TScrollbar",
                background=THEME["bg_card"],
                troughcolor=THEME["bg_main"],
                bordercolor=THEME["border"],
                arrowcolor=THEME["text_muted"],
            )

        def _make_btn(self, parent, command, variant: str = "normal") -> tk.Button:
            if variant == "primary":
                bg, hover, fg, border = THEME["accent"], THEME["accent_hover"], "#ffffff", THEME["accent"]
                weight = "bold"
            elif variant == "danger":
                bg, hover, fg, border = THEME["danger"], THEME["danger_hover"], "#ffffff", THEME["danger"]
                weight = "bold"
            else:
                bg, hover, fg, border = THEME["bg_card"], THEME["border"], THEME["text_main"], THEME["border"]
                weight = "normal"

            btn = tk.Button(
                parent,
                command=command,
                bg=bg,
                fg=fg,
                activebackground=hover,
                activeforeground="#ffffff",
                disabledforeground=THEME["text_muted"],
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=border,
                padx=12,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 9, weight),
            )
            btn.bind("<Enter>", lambda _e: btn.configure(bg=hover) if str(btn["state"]) == "normal" else None)
            btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
            return btn

        def _make_chk(self, parent, text: str, variable: tk.BooleanVar, command, bg: str = None) -> tk.Checkbutton:
            use_bg = bg or THEME["bg_main"]
            return tk.Checkbutton(
                parent,
                text=text,
                variable=variable,
                command=command,
                bg=use_bg,
                fg=THEME["text_muted"],
                selectcolor=THEME["bg_card"],
                activebackground=use_bg,
                activeforeground=THEME["text_main"],
                disabledforeground="#475569",
                font=("Segoe UI", 9),
                cursor="hand2",
            )

        def _set_busy(self, busy: bool) -> None:
            self._busy = busy
            state = "disabled" if busy else "normal"
            self.btn_rescan.configure(state=state)
            self.btn_select.configure(state=state)
            self.btn_strip_selected.configure(state=state)
            self.btn_strip_all.configure(state=state)
            self._sync_backup_state()

        def _sync_backup_state(self) -> None:
            if self._busy:
                self.chk_backup.configure(state="disabled")
            else:
                self.chk_backup.configure(state="normal" if self.overwrite_var.get() else "disabled")

        def _build_layout(self) -> None:
            header = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            header.pack(fill="x", padx=14, pady=(14, 8))

            title_box = tk.Frame(header, bg=THEME["bg_panel"])
            title_box.pack(side="left", padx=14, pady=10)

            self.lbl_title = tk.Label(
                title_box, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 14, "bold")
            )
            self.lbl_title.pack(anchor="w")
            self.lbl_sub = tk.Label(
                title_box, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9)
            )
            self.lbl_sub.pack(anchor="w")

            self.btn_lang = self._make_btn(header, self._toggle_language, variant="primary")
            self.btn_lang.pack(side="right", padx=14, pady=12)

            toolbar = tk.Frame(self, bg=THEME["bg_main"])
            toolbar.pack(fill="x", padx=14, pady=4)

            self.path_var = tk.StringVar(value=str(self.target_dir))
            self.entry_path = tk.Entry(
                toolbar,
                textvariable=self.path_var,
                bg=THEME["bg_panel"],
                fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                highlightcolor=THEME["accent"],
                font=("Consolas", 10),
            )
            self.entry_path.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
            self.entry_path.bind("<Return>", lambda _e: self._rescan())

            self.btn_select = self._make_btn(toolbar, self._pick_folder)
            self.btn_select.pack(side="left", padx=(0, 6))

            self.btn_rescan = self._make_btn(toolbar, self._rescan, variant="primary")
            self.btn_rescan.pack(side="left")

            row_ext = tk.Frame(self, bg=THEME["bg_main"])
            row_ext.pack(fill="x", padx=14, pady=(2, 2))

            self.lbl_ext = tk.Label(row_ext, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
            self.lbl_ext.pack(side="left", padx=(0, 4))

            for label, (var, _exts) in self.ext_group_vars.items():
                chk = self._make_chk(row_ext, label, var, self._rescan)
                chk.pack(side="left", padx=(0, 6))

            self.chk_only_issues = self._make_chk(row_ext, "", self.only_issues_var, self._render_results)
            self.chk_only_issues.pack(side="right")

            row_opts = tk.Frame(self, bg=THEME["bg_main"])
            row_opts.pack(fill="x", padx=14, pady=(0, 6))

            self.chk_exclude = self._make_chk(row_opts, "", self.exclude_dev_var, self._rescan)
            self.chk_exclude.pack(side="left", padx=(0, 12))

            self.chk_skip_empty = self._make_chk(row_opts, "", self.skip_empty_var, self._rescan)
            self.chk_skip_empty.pack(side="left", padx=(0, 12))

            self.chk_include_icc = self._make_chk(row_opts, "", self.include_icc_var, self._rescan)
            self.chk_include_icc.pack(side="left", padx=(0, 12))

            self.chk_strip_trailing = self._make_chk(row_opts, "", self.strip_trailing_var, self._rescan)
            self.chk_strip_trailing.pack(side="left")

            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(fill="x", padx=14, pady=(0, 8))
            for col in range(5):
                cards.columnconfigure(col, weight=1, uniform="card")

            card_defs = (
                ("card_total", THEME["accent_soft"]),
                ("card_size", THEME["text_main"]),
                ("card_clean", THEME["ok"]),
                ("card_saved", THEME["warn"]),
                ("card_alerts", THEME["err"]),
            )
            self.card_labels = {}
            self.card_values = {}
            for col, (key, color) in enumerate(card_defs):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(8, 2))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 14, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 10))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            strip_bar = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            strip_bar.pack(fill="x", padx=14, pady=(0, 8))

            self.lbl_strip_mode = tk.Label(
                strip_bar, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 9, "bold")
            )
            self.lbl_strip_mode.pack(side="left", padx=(12, 8), pady=8)

            self.chk_overwrite = self._make_chk(
                strip_bar, "", self.overwrite_var, self._sync_backup_state, bg=THEME["bg_panel"]
            )
            self.chk_overwrite.pack(side="left", padx=(0, 12))

            self.chk_backup = self._make_chk(
                strip_bar, "", self.backup_var, lambda: None, bg=THEME["bg_panel"]
            )
            self.chk_backup.pack(side="left")

            self.btn_strip_all = self._make_btn(strip_bar, self._strip_all_click, variant="danger")
            self.btn_strip_all.pack(side="right", padx=(6, 12), pady=6)

            self.btn_strip_selected = self._make_btn(strip_bar, self._strip_selected_click, variant="primary")
            self.btn_strip_selected.pack(side="right", padx=(0, 0), pady=6)

            table_wrap = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            table_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 6))
            table_wrap.rowconfigure(0, weight=1)
            table_wrap.columnconfigure(0, weight=1)

            self.cols = ("rel_path", "format", "status", "size", "meta", "after", "saved_pct", "found")
            self.tree = ttk.Treeview(
                table_wrap,
                columns=self.cols,
                show="headings",
                style="Saks.Treeview",
                selectmode="extended",
            )
            self.tree.grid(row=0, column=0, sticky="nsew")

            vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview, style="Saks.Vertical.TScrollbar")
            vsb.grid(row=0, column=1, sticky="ns")
            hsb = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.tree.xview, style="Saks.Horizontal.TScrollbar")
            hsb.grid(row=1, column=0, sticky="ew")
            self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

            col_cfg = (
                ("rel_path", 330, 190, "w"),
                ("format", 80, 65, "center"),
                ("status", 105, 85, "w"),
                ("size", 98, 80, "e"),
                ("meta", 98, 80, "e"),
                ("after", 102, 85, "e"),
                ("saved_pct", 95, 75, "e"),
                ("found", 230, 110, "w"),
            )
            for col_id, width, minwidth, anchor in col_cfg:
                self.tree.column(col_id, width=width, minwidth=minwidth, anchor=anchor)
                self.tree.heading(col_id, command=lambda k=col_id: self._on_sort(k))

            self.tree.tag_configure("even", background=THEME["bg_panel"])
            self.tree.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree.tag_configure("st_OK", foreground=THEME["ok"])
            self.tree.tag_configure("st_META", foreground=THEME["warn"])
            self.tree.tag_configure("st_GPS", foreground=THEME["err"])
            self.tree.tag_configure("st_MISMATCH", foreground=THEME["err"])
            self.tree.tag_configure("st_CORRUPT", foreground=THEME["err"])
            self.tree.tag_configure("st_READ_ERR", foreground=THEME["err"])
            self.tree.tag_configure("st_UNSUPPORTED", foreground=THEME["text_muted"])

            self.tree.bind("<<TreeviewSelect>>", self._on_select_row)

            self.lbl_detail = tk.Label(
                self,
                bg=THEME["bg_card"],
                fg=THEME["text_muted"],
                anchor="w",
                justify="left",
                wraplength=1200,
                padx=12,
                pady=6,
                font=("Consolas", 9),
                highlightbackground=THEME["border"],
                highlightthickness=1,
            )
            self.lbl_detail.pack(fill="x", padx=14, pady=(0, 6))

            footer = tk.Frame(self, bg=THEME["bg_main"])
            footer.pack(fill="x", padx=14, pady=(0, 14))

            self.lbl_status = tk.Label(footer, bg=THEME["bg_main"], fg=THEME["ok"], font=("Segoe UI", 9))
            self.lbl_status.pack(side="left")

            self.btn_close = self._make_btn(footer, self._close_app)
            self.btn_close.pack(side="right", padx=(12, 0))
            self.btn_html = self._make_btn(footer, self._export_html)
            self.btn_html.pack(side="right", padx=(6, 0))
            self.btn_csv = self._make_btn(footer, self._export_csv)
            self.btn_csv.pack(side="right", padx=(6, 0))
            self.btn_txt = self._make_btn(footer, self._export_txt)
            self.btn_txt.pack(side="right", padx=(6, 0))
            self.btn_copy = self._make_btn(footer, self._copy_report)
            self.btn_copy.pack(side="right")

        def _selected_extensions(self) -> tuple:
            selected = []
            for var, exts in self.ext_group_vars.values():
                if var.get():
                    selected.extend(exts)
            selected.extend(self.extra_extensions)
            return normalize_extensions(selected)

        def _update_headings(self) -> None:
            titles = {
                "rel_path": self._t("col_file"),
                "format": self._t("col_format"),
                "status": self._t("col_status"),
                "size": self._t("col_size"),
                "meta": self._t("col_meta"),
                "after": self._t("col_after"),
                "saved_pct": self._t("col_saved_pct"),
                "found": self._t("col_found"),
            }
            for col_id in self.cols:
                arrow = ""
                if self.sort_key == col_id:
                    arrow = " ▼" if self.sort_desc else " ▲"
                self.tree.heading(col_id, text=titles[col_id] + arrow)

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            self.btn_select.configure(text=self._t("btn_select"))
            self.btn_rescan.configure(text=self._t("btn_rescan"))
            self.lbl_ext.configure(text=self._t("ext_label"))
            self.chk_only_issues.configure(text=self._t("chk_only_issues"))
            self.chk_exclude.configure(text=self._t("chk_exclude"))
            self.chk_skip_empty.configure(text=self._t("chk_skip_empty"))
            self.chk_include_icc.configure(text=self._t("chk_include_icc"))
            self.chk_strip_trailing.configure(text=self._t("chk_strip_trailing"))
            self.lbl_strip_mode.configure(text=self._t("strip_mode_label"))
            self.chk_overwrite.configure(text=self._t("chk_overwrite"))
            self.chk_backup.configure(text=self._t("chk_backup"))
            self.btn_strip_selected.configure(text=self._t("btn_strip_selected"))
            self.btn_strip_all.configure(text=self._t("btn_strip_all"))
            self.btn_copy.configure(text=self._t("btn_copy"))
            self.btn_txt.configure(text=self._t("btn_export_txt"))
            self.btn_csv.configure(text=self._t("btn_export_csv"))
            self.btn_html.configure(text=self._t("btn_export_html"))
            self.btn_close.configure(text=self._t("btn_close"))

            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))

            self._update_headings()
            if self.scan_result:
                self._render_results()
                self._update_detail_bar(self._selected_items)
            else:
                self.lbl_detail.configure(text=self._t("detail_hint"))
                self.lbl_status.configure(text=self._t("status_ready"), fg=THEME["text_muted"])

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _on_sort(self, key: str) -> None:
            if self.sort_key == key:
                self.sort_desc = not self.sort_desc
            else:
                self.sort_key = key
                self.sort_desc = key in ("size", "meta", "after", "saved_pct")
            self._update_headings()
            self._render_results()

        def _pick_folder(self) -> None:
            selected = filedialog.askdirectory(
                title=self._t("dialog_pick_title"),
                initialdir=str(self.target_dir if self.target_dir.is_dir() else Path.cwd()),
            )
            if selected:
                self.path_var.set(selected)
                self.start_scan(Path(selected))

        def _rescan(self) -> None:
            raw = self.path_var.get().strip()
            self.start_scan(Path(raw) if raw else self.target_dir)

        def start_scan(self, path: Path, preserve_status: bool = False) -> None:
            if not path.exists() or (not path.is_dir() and not path.is_file()):
                messagebox.showerror(self._t("dialog_err_title"), self._t("dialog_err_dir").format(path=path))
                return

            extensions = self._selected_extensions()
            if path.is_dir() and not extensions:
                messagebox.showwarning(self._t("dialog_err_title"), self._t("dialog_err_ext"))
                self.lbl_status.configure(text=self._t("dialog_err_ext"), fg=THEME["warn"])
                return

            self.target_dir = path.resolve()
            self.path_var.set(str(self.target_dir))
            self._scan_token += 1
            token = self._scan_token

            exclude_dev = self.exclude_dev_var.get()
            skip_empty = self.skip_empty_var.get()
            include_icc = self.include_icc_var.get()
            strip_trailing = self.strip_trailing_var.get()

            if not preserve_status:
                self.lbl_status.configure(
                    text=self._t("status_scanning").format(path=self.target_dir),
                    fg=THEME["accent_soft"],
                )
            self._set_busy(True)

            def worker() -> None:
                res = scan_project(
                    self.target_dir,
                    extensions=extensions,
                    exclude_dev=exclude_dev,
                    skip_empty=skip_empty,
                    include_icc=include_icc,
                    strip_trailing=strip_trailing,
                )
                if self._closing:
                    return
                try:
                    self.after(0, lambda: self._on_scan_finished(token, res, preserve_status))
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_scan_finished(self, token: int, result: dict, preserve_status: bool = False) -> None:
            if token != self._scan_token or not self.winfo_exists():
                return
            self.scan_result = result
            self._set_busy(False)
            self._selected_items = [result["items"][0]] if result["items"] else []
            self._render_results(preserve_status=preserve_status)

        def _render_results(self, preserve_status: bool = False) -> None:
            self.tree.delete(*self.tree.get_children())
            self._iid_to_item.clear()
            if not self.scan_result:
                return

            c = self.scan_result["counts"]
            pct_total = format_pct(c["total_removable_bytes"], c["total_bytes"])
            self.card_values["card_total"].configure(text=str(c["total"]))
            self.card_values["card_size"].configure(text=format_bytes(c["total_bytes"]))
            self.card_values["card_clean"].configure(text=format_bytes(c["total_clean_bytes"]))
            self.card_values["card_saved"].configure(
                text=f"{format_bytes(c['total_removable_bytes'])} ({pct_total})"
            )
            self.card_values["card_alerts"].configure(text=str(c["alerts"]))

            visible = filter_items(self.scan_result["items"], only_issues=self.only_issues_var.get())
            visible = sort_items(visible, self.sort_key, self.sort_desc)

            prev_rels = {it["rel_path"] for it in self._selected_items}
            new_sel_iids = []
            new_sel_items = []

            for idx, it in enumerate(visible):
                row_bg = "even" if idx % 2 == 0 else "odd"
                st_tag = f"st_{it['status']}"
                if it["supported"]:
                    meta_str = format_bytes(it["removable_bytes"])
                    after_str = format_bytes(it["clean_size"])
                    pct_str = format_pct(it["removable_bytes"], it["file_size"])
                else:
                    meta_str = self._t("none")
                    after_str = self._t("none")
                    pct_str = self._t("none")
                tags_str = ", ".join(it["tags"]) if it["tags"] else self._t("none")

                values = (
                    it["rel_path"],
                    it["detected_format"],
                    format_status(it["status"], self.lang),
                    format_bytes(it["file_size"]),
                    meta_str,
                    after_str,
                    pct_str,
                    tags_str,
                )
                iid = self.tree.insert("", "end", values=values, tags=(row_bg, st_tag))
                self._iid_to_item[iid] = it
                if it["rel_path"] in prev_rels:
                    new_sel_iids.append(iid)
                    new_sel_items.append(it)

            if new_sel_iids:
                self.tree.selection_set(new_sel_iids)
                self._selected_items = new_sel_items
            elif visible:
                self._selected_items = [visible[0]]
            else:
                self._selected_items = []

            self._update_detail_bar(self._selected_items)

            if preserve_status:
                return

            if self.scan_result["skipped_empty"] or self.scan_result["skipped_symlinks"] or self.scan_result["dir_errors"]:
                msg = self._t("status_done_warn").format(
                    total=c["total"],
                    size=format_bytes(c["total_bytes"]),
                    saved=format_bytes(c["total_removable_bytes"]),
                    pct=pct_total,
                    alerts=c["alerts"],
                    empty=self.scan_result["skipped_empty"],
                    syms=self.scan_result["skipped_symlinks"],
                    dir_errs=self.scan_result["dir_errors"],
                    ms=self.scan_result["elapsed_ms"],
                )
                self.lbl_status.configure(text=msg, fg=THEME["warn"])
            else:
                msg = self._t("status_done").format(
                    total=c["total"],
                    size=format_bytes(c["total_bytes"]),
                    clean=format_bytes(c["total_clean_bytes"]),
                    saved=format_bytes(c["total_removable_bytes"]),
                    pct=pct_total,
                    alerts=c["alerts"],
                    ms=self.scan_result["elapsed_ms"],
                )
                status_color = THEME["ok"] if c["issues"] == 0 else (THEME["err"] if c["alerts"] else THEME["warn"])
                self.lbl_status.configure(text=msg, fg=status_color)

        def _on_select_row(self, _event=None) -> None:
            sel = self.tree.selection()
            items = [self._iid_to_item[iid] for iid in sel if iid in self._iid_to_item]
            self._selected_items = items
            self._update_detail_bar(items)

        def _update_detail_bar(self, items: list) -> None:
            if not items:
                self.lbl_detail.configure(text=self._t("detail_hint"), fg=THEME["text_muted"])
                return

            if len(items) > 1:
                elig = [it for it in items if is_eligible_for_strip(it)]
                total_meta = sum(it["removable_bytes"] for it in elig)
                text = self._t("detail_multi_sel").format(
                    count=len(items),
                    elig=len(elig),
                    meta_ex=format_bytes_exact(total_meta),
                    meta_h=format_bytes(total_meta),
                )
                self.lbl_detail.configure(text=text, fg=THEME["warn"] if elig else THEME["text_muted"])
                return

            item = items[0]
            if item["supported"]:
                text = self._t("detail_size_fmt").format(
                    path=item["rel_path"],
                    status=format_status(item["status"], self.lang),
                    size_ex=format_bytes_exact(item["file_size"]),
                    size_h=format_bytes(item["file_size"]),
                    meta_ex=format_bytes_exact(item["removable_bytes"]),
                    meta_h=format_bytes(item["removable_bytes"]),
                    clean_ex=format_bytes_exact(item["clean_size"]),
                    clean_h=format_bytes(item["clean_size"]),
                    pct=format_pct(item["removable_bytes"], item["file_size"]),
                )
            else:
                text = self._t("detail_size_simple").format(
                    path=item["rel_path"],
                    status=format_status(item["status"], self.lang),
                    size_ex=format_bytes_exact(item["file_size"]),
                    size_h=format_bytes(item["file_size"]),
                )

            if item["icc_bytes"]:
                text += self._t("detail_icc_fmt").format(val=format_bytes_exact(item["icc_bytes"]))
            if item["trailing_bytes"]:
                text += self._t("detail_tail_fmt").format(val=format_bytes_exact(item["trailing_bytes"]))
            info = build_detail_summary(item, self.lang)
            if info:
                text += self._t("detail_info_fmt").format(info=info)
            elif not item["magic_ok"]:
                text += self._t("detail_info_fmt").format(
                    info=self._t("note_mismatch").format(ext=item["ext"], fmt=item["detected_format"])
                )

            color = THEME["ok"]
            if item["status"] == "META":
                color = THEME["warn"]
            elif item["status"] in ("GPS", "MISMATCH", "CORRUPT", "READ_ERR"):
                color = THEME["err"]
            elif item["status"] == "UNSUPPORTED":
                color = THEME["text_muted"]
            self.lbl_detail.configure(text=text, fg=color)

        def _strip_selected_click(self) -> None:
            if not self.scan_result or self._busy:
                return
            sel = self.tree.selection()
            if not sel:
                self.lbl_status.configure(text=self._t("status_select_first"), fg=THEME["warn"])
                return
            candidates = [self._iid_to_item[iid] for iid in sel if iid in self._iid_to_item]
            self._confirm_and_strip(candidates)

        def _strip_all_click(self) -> None:
            if not self.scan_result or self._busy:
                return
            visible = filter_items(self.scan_result["items"], only_issues=self.only_issues_var.get())
            self._confirm_and_strip(visible)

        def _confirm_and_strip(self, candidates: list) -> None:
            eligible = [it for it in candidates if is_eligible_for_strip(it)]
            if not eligible:
                messagebox.showinfo(self._t("confirm_strip_title"), self._t("status_no_eligible"))
                self.lbl_status.configure(text=self._t("status_no_eligible"), fg=THEME["warn"])
                return

            overwrite = self.overwrite_var.get()
            backup = self.backup_var.get() and overwrite
            include_icc = self.include_icc_var.get()
            strip_trailing = self.strip_trailing_var.get()

            if not overwrite:
                mode_str = self._t("mode_copy")
            elif backup:
                mode_str = self._t("mode_overwrite_bak")
            else:
                mode_str = self._t("mode_overwrite")

            est_saved = sum(it["removable_bytes"] for it in eligible)
            rotated = [it for it in eligible if has_non_default_orientation(it)]

            body = self._t("confirm_strip_body").format(
                count=len(eligible),
                saved=format_bytes(est_saved),
                saved_ex=format_bytes_exact(est_saved),
                mode=mode_str,
            )

            skip_rotated = False
            if rotated:
                body += self._t("confirm_strip_orient_warn").format(rotated=len(rotated))
                answer = messagebox.askyesnocancel(self._t("confirm_strip_title"), body, icon="warning")
                if answer is None:
                    return
                if answer is False:
                    skip_rotated = True
            else:
                if not messagebox.askyesno(self._t("confirm_strip_title"), body):
                    return

            self._set_busy(True)
            total = len(eligible)

            def worker() -> None:
                cleaned = 0
                skipped = 0
                errors = 0
                total_saved = 0
                problem_lines = []

                for idx, it in enumerate(eligible, start=1):
                    if self._closing:
                        return
                    try:
                        self.after(
                            0,
                            lambda i=idx, n=it["rel_path"]: self.lbl_status.configure(
                                text=self._t("status_stripping").format(idx=i, total=total, name=n),
                                fg=THEME["accent_soft"],
                            )
                            if self.winfo_exists()
                            else None,
                        )
                    except (tk.TclError, RuntimeError):
                        pass

                    res = strip_file_metadata(
                        it["path"],
                        overwrite=overwrite,
                        backup=backup,
                        include_icc=include_icc,
                        strip_trailing=strip_trailing,
                        skip_rotated=skip_rotated,
                    )
                    if res["action"] == "cleaned":
                        cleaned += 1
                        total_saved += res["saved_bytes"]
                    elif res["action"] == "skipped":
                        skipped += 1
                        reason = self._t(res["reason_code"]) if res["reason_code"] in TRANSLATIONS[self.lang] else res["reason_code"]
                        problem_lines.append(f"[{self._t('strip_action_skipped')}] {it['rel_path']}: {reason}")
                    else:
                        errors += 1
                        reason = (
                            self._t(res["reason_code"])
                            if res["reason_code"] in TRANSLATIONS[self.lang]
                            else (res["error"] or "error")
                        )
                        problem_lines.append(f"[{self._t('strip_action_error')}] {it['rel_path']}: {reason}")

                if self._closing:
                    return
                try:
                    self.after(
                        0,
                        lambda: self._on_strip_finished(cleaned, skipped, errors, total_saved, problem_lines),
                    )
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_strip_finished(
            self,
            cleaned: int,
            skipped: int,
            errors: int,
            total_saved: int,
            problem_lines: list,
        ) -> None:
            if not self.winfo_exists():
                return
            msg = self._t("status_strip_done").format(
                cleaned=cleaned,
                saved=format_bytes(total_saved),
                saved_ex=format_bytes_exact(total_saved),
                skipped=skipped,
                errors=errors,
            )
            color = THEME["err"] if errors else (THEME["warn"] if skipped else THEME["ok"])
            self.lbl_status.configure(text=msg, fg=color)

            if problem_lines:
                shown = problem_lines[:15]
                if len(problem_lines) > 15:
                    shown.append(self._t("strip_err_more").format(n=len(problem_lines) - 15))
                messagebox.showwarning(
                    self._t("strip_err_summary_title"),
                    msg + "\n\n" + "\n".join(shown),
                )

            self.start_scan(self.target_dir, preserve_status=True)

        def _copy_report(self) -> None:
            if not self.scan_result:
                self.lbl_status.configure(text=self._t("status_no_data"), fg=THEME["warn"])
                return
            report = build_txt_report(self.scan_result, self.lang, only_issues=self.only_issues_var.get())
            self.clipboard_clear()
            self.clipboard_append(report)
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

        def _export_txt(self) -> None:
            if not self.scan_result:
                self.lbl_status.configure(text=self._t("status_no_data"), fg=THEME["warn"])
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_txt"),
                defaultextension=".txt",
                initialfile="saks_beta_metadata.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                content = build_txt_report(self.scan_result, self.lang, only_issues=self.only_issues_var.get())
                Path(out).write_text(content, encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_csv(self) -> None:
            if not self.scan_result:
                self.lbl_status.configure(text=self._t("status_no_data"), fg=THEME["warn"])
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_csv"),
                defaultextension=".csv",
                initialfile="saks_beta_metadata.csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            )
            if out:
                delimiter = ";" if self.lang == "pl" else ","
                rows = build_csv_rows(self.scan_result, self.lang, only_issues=self.only_issues_var.get())
                with open(out, "w", encoding="utf-8-sig", newline="") as fh:
                    csv.writer(fh, delimiter=delimiter).writerows(rows)
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_html(self) -> None:
            if not self.scan_result:
                self.lbl_status.configure(text=self._t("status_no_data"), fg=THEME["warn"])
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_html"),
                defaultextension=".html",
                initialfile="saks_beta_metadata.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                content = build_html_report(self.scan_result, self.lang, only_issues=self.only_issues_var.get())
                Path(out).write_text(content, encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksMetaApp()
    app.mainloop()


def _run_cli(args, target: Path, extensions: tuple) -> int:
    """Wykonuje skanowanie i opcjonalne czyszczenie metadanych w trybie terminalowym."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    t = TRANSLATIONS[args.lang]

    if not target.exists() or (not target.is_dir() and not target.is_file()):
        print(t["dialog_err_dir"].format(path=target), file=sys.stderr)
        return 1

    if target.is_dir() and not extensions:
        print(t["dialog_err_ext"], file=sys.stderr)
        return 1

    result = scan_project(
        target,
        extensions=extensions,
        exclude_dev=not args.include_dev,
        skip_empty=args.skip_empty,
        include_icc=args.include_icc,
        strip_trailing=args.strip_trailing,
    )
    txt_report = build_txt_report(result, lang=args.lang, only_issues=args.only_issues)
    print(txt_report)

    if args.export_txt:
        Path(args.export_txt).write_text(txt_report, encoding="utf-8")
        print(t["status_saved"].format(path=args.export_txt), file=sys.stderr)

    if args.export_csv:
        delimiter = ";" if args.lang == "pl" else ","
        rows = build_csv_rows(result, lang=args.lang, only_issues=args.only_issues)
        with open(args.export_csv, "w", encoding="utf-8-sig", newline="") as fh:
            csv.writer(fh, delimiter=delimiter).writerows(rows)
        print(t["status_saved"].format(path=args.export_csv), file=sys.stderr)

    if args.export_html:
        html_report = build_html_report(result, default_lang=args.lang, only_issues=args.only_issues)
        Path(args.export_html).write_text(html_report, encoding="utf-8")
        print(t["status_saved"].format(path=args.export_html), file=sys.stderr)

    strip_errors = 0
    if args.strip:
        print("\n" + t["cli_strip_header"])
        print("-" * 96)
        cleaned = 0
        skipped = 0
        total_saved = 0
        for it in filter_items(result["items"], only_issues=args.only_issues):
            if not is_eligible_for_strip(it):
                continue
            sres = strip_file_metadata(
                it["path"],
                overwrite=args.overwrite,
                backup=not args.no_backup,
                include_icc=args.include_icc,
                strip_trailing=args.strip_trailing,
                skip_rotated=args.skip_rotated,
            )
            if sres["action"] == "cleaned":
                cleaned += 1
                total_saved += sres["saved_bytes"]
                bak_info = t["strip_backup_fmt"].format(bak=sres["backup"].name) if sres["backup"] else ""
                print(
                    f"[{t['strip_action_cleaned']:<12}] {it['rel_path']} -> {sres['dst'].name} "
                    f"(−{format_bytes(sres['saved_bytes'])}){bak_info}"
                )
            elif sres["action"] == "skipped":
                skipped += 1
                reason = t[sres["reason_code"]] if sres["reason_code"] in t else sres["reason_code"]
                print(f"[{t['strip_action_skipped']:<12}] {it['rel_path']}: {reason}")
            else:
                strip_errors += 1
                reason = t[sres["reason_code"]] if sres["reason_code"] in t else sres["error"]
                print(f"[{t['strip_action_error']:<12}] {it['rel_path']}: {reason}", file=sys.stderr)
        print("-" * 96)
        print(
            t["cli_strip_done"].format(
                cleaned=cleaned,
                skipped=skipped,
                errors=strip_errors,
                saved=format_bytes(total_saved),
                saved_ex=format_bytes_exact(total_saved),
            )
        )

    if strip_errors > 0:
        return 3
    if args.strict and result["counts"]["issues"] > 0:
        return 2
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="SAKS Beta Binary Header, Metadata Inspector & Stripper")
    parser.add_argument("path", nargs="?", help="Path to directory or single file (default: SAKS Beta root)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    parser.add_argument(
        "--ext",
        default=",".join(DEFAULT_EXTENSIONS),
        help="Comma-separated extensions (default: .jpg,.jpeg,.png,.webp,.gif,.bmp,.ico,.tif,.tiff,.pdf)",
    )
    parser.add_argument("--include-dev", action="store_true", help="Do not skip .git, __pycache__, .venv, node_modules")
    parser.add_argument("--skip-empty", action="store_true", help="Skip empty (0 B) files")
    parser.add_argument("--include-icc", action="store_true", help="Count/strip ICC color profile")
    parser.add_argument("--strip-trailing", action="store_true", help="Count/strip trailing bytes after EOF")
    parser.add_argument("--only-issues", action="store_true", help="Show/export/strip only entries with metadata or alerts")
    parser.add_argument("--strip", action="store_true", help="CLI mode: strip metadata from eligible files")
    parser.add_argument("--overwrite", action="store_true", help="CLI mode: overwrite originals instead of creating _clean copies")
    parser.add_argument("--no-backup", action="store_true", help="CLI mode: do not create .bak backup when overwriting")
    parser.add_argument("--skip-rotated", action="store_true", help="CLI mode: skip files with EXIF Orientation 2..8")
    parser.add_argument("--strict", action="store_true", help="CLI mode: exit with code 2 if metadata or alerts are found")
    parser.add_argument("--export-txt", help="CLI mode: save TXT report to path")
    parser.add_argument("--export-csv", help="CLI mode: save CSV report to path")
    parser.add_argument("--export-html", help="CLI mode: save standalone HTML report to path")
    args = parser.parse_args()

    target = Path(args.path) if args.path else detect_default_dir()
    extensions = normalize_extensions(args.ext)

    if args.cli or args.strip:
        sys.exit(_run_cli(args, target, extensions))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args, target, extensions))

    run_gui(
        target,
        initial_lang=args.lang,
        initial_extensions=extensions,
        initial_exclude_dev=not args.include_dev,
        initial_skip_empty=args.skip_empty,
        initial_include_icc=args.include_icc,
        initial_strip_trailing=args.strip_trailing,
        initial_only_issues=args.only_issues,
    )


if __name__ == "__main__":
    main()