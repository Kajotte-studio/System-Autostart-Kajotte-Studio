#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta License Header Checker
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import codecs
import csv
import html
import os
import re
import subprocess # nosec B404
import sys
import textwrap
import threading
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME, SITE_URL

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
    "text_main": "#e5e7eb",
    "text_muted": "#94a3b8",
    "ok": "#34d399",
    "warn": "#fbbf24",
    "err": "#f87171",
}

DEFAULT_EXTENSIONS = (".py", ".html", ".css", ".js", ".php")
EXCLUDED_DEV_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}
EXPECTED_ORDER = ("gpl3", "mit", "any")
MAX_HEADER_LINES = 40
MAX_HEADER_BYTES = 16384

LICENSE_LABELS = {
    "gpl3": "GPLv3",
    "mit": "MIT",
    "gpl2": "GPLv2",
    "apache2": "Apache-2.0",
    "bsd": "BSD",
}

LICENSE_PATTERNS = {
    "gpl3": re.compile(
        r"(?:GNU\s+General\s+Public\s+License\s+(?:v(?:ersion)?\.?\s*)?3(?:\.0)?\b|\bGPL[-_\s]?v?3(?:\.0)?\b)",
        re.IGNORECASE,
    ),
    "mit": re.compile(
        r"(?:\bMIT\s+License\b|SPDX-License-Identifier\s*:\s*MIT\b|(?:Licencja|License)[^\n]{0,25}\bMIT\b|\(\s*MIT\s*\))",
        re.IGNORECASE,
    ),
    "gpl2": re.compile(
        r"(?:GNU\s+General\s+Public\s+License\s+(?:v(?:ersion)?\.?\s*)?2(?:\.0)?\b|\bGPL[-_\s]?v?2(?:\.0)?\b)",
        re.IGNORECASE,
    ),
    "apache2": re.compile(
        r"(?:\bApache\s+License\s+(?:v(?:ersion)?\.?\s*)?2(?:\.0)?\b|SPDX-License-Identifier\s*:\s*Apache-2\.0\b|\bApache[-_\s]?2\.0\b)",
        re.IGNORECASE,
    ),
    "bsd": re.compile(
        r"(?:SPDX-License-Identifier\s*:\s*BSD-[^\s]+|\bBSD\s+(?:2|3)-Clause\b|\bBSD\s+License\b)",
        re.IGNORECASE,
    ),
}

COPYRIGHT_RE = re.compile(
    r"(?:\bCopyright\b|\bPrawa\s+autorskie\b|\(c\)|©)",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})(?:\s*[-–—]\s*((?:19|20)\d{2}))?\b")

AUTHOR_LABEL_RE = re.compile(
    r"""(?:^[ \t]*(?:(?:#|//|/\*+|\*+|<!--|<\?php|\"\"\"|''')[ \t]*){0,4}|[|•][ \t]+)"""
    r"""\b(?:autor(?:zy)?(?:[ \t]*/[ \t]*authors?)?|authors?(?:[ \t]*/[ \t]*autor(?:zy)?)?)[ \t]*:[ \t]*([^\r\n]{1,200})""",
    re.IGNORECASE,
)
AUTHOR_TAG_RE = re.compile(
    r"""^[ \t]*(?:(?:#|//|/\*+|\*+|<!--|<\?php)[ \t]*){0,4}@authors?[ \t]+([^\r\n]{1,200})""",
    re.IGNORECASE,
)
AUTHOR_DUNDER_RE = re.compile(
    r"""^[ \t]*__author__[ \t]*=[ \t]*["']([^"'\r\n]{1,200})["']""",
    re.IGNORECASE,
)
AUTHOR_META_NAME_FIRST_RE = re.compile(
    r"""<meta\b[^>]{0,300}\bname\s*=\s*["']author["'][^>]{0,300}\bcontent\s*=\s*["']([^"']{1,200})["']""",
    re.IGNORECASE,
)
AUTHOR_META_CONTENT_FIRST_RE = re.compile(
    r"""<meta\b[^>]{0,300}\bcontent\s*=\s*["']([^"']{1,200})["'][^>]{0,300}\bname\s*=\s*["']author["']""",
    re.IGNORECASE,
)
AUTHOR_TRAIL_RE = re.compile(r"""(?:[ \t]*(?:\*/|--!?>|\?>|\"\"\"|'''))+[ \t]*$""")

STATUS_ORDER = {
    "MISMATCH": 0,
    "ENCODING_ERR": 1,
    "READ_ERR": 2,
    "MISSING": 3,
    "PARTIAL": 4,
    "OK": 5,
}

TRANSLATIONS = {
    "pl": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — Audytor nagłówków licencji",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — NAGŁÓWKI LICENCJI",
        "header_sub": "Weryfikacja licencji, copyright i autora w plikach źródłowych (tylko odczyt) • GPLv3",
        "lang_btn": "EN",
        "btn_select": "Wybierz katalog",
        "btn_rescan": "Skanuj",
        "btn_license_fmt": "Licencja: {lic}",
        "lic_any": "Dowolna",
        "chk_exclude": "Pomiń .git, __pycache__, .venv, node_modules",
        "chk_skip_empty": "Pomiń puste pliki",
        "chk_year_fmt": "Wymagaj roku ({year})",
        "chk_author": "Wymagaj autora (Autor / Author)",
        "chk_only_issues": "Tylko problemy",
        "ext_label": "Typy:",
        "btn_copy": "Kopiuj wykaz",
        "btn_export_txt": "Eksport TXT",
        "btn_export_csv": "Eksport CSV",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "card_total": "Przeskanowane",
        "card_ok": "Zgodne (OK)",
        "card_missing_partial": "Brak / Częściowe",
        "card_mismatch_errors": "Niezgodne / Błędy",
        "col_file": "Plik",
        "col_ext": "Typ",
        "col_status": "Status",
        "col_detected": "Wykryta licencja",
        "col_copyright": "Copyright",
        "col_year": "Rok",
        "col_author": "Autor",
        "col_author_value": "Wykryty autor",
        "col_encoding": "Kodowanie",
        "st_OK": "OK",
        "st_MISSING": "Brak",
        "st_PARTIAL": "Częściowy",
        "st_MISMATCH": "Niezgodna",
        "st_ENCODING_ERR": "Błąd UTF-8",
        "st_READ_ERR": "Błąd odczytu",
        "yes": "Tak",
        "no": "Nie",
        "none": "—",
        "detail_hint": "Kliknij dowolny plik w tabeli, aby zobaczyć szczegóły i wykryty nagłówek.",
        "detail_fmt": "Plik: {path}  |  Status: {status}  |  {detail}",
        "detail_author_fmt": "  |  Autor: {author}",
        "detail_preview": "  |  Nagłówek: {preview}",
        "note_ok": "Zgodny nagłówek licencji i Copyright",
        "note_ok_author": "Zgodny nagłówek licencji, Copyright i autora",
        "note_ok_any": "Wykryto nagłówek ({detected}) i Copyright",
        "note_ok_any_author": "Wykryto nagłówek ({detected}), Copyright i autora",
        "note_missing_both": "Brak licencji i informacji Copyright",
        "note_missing_all": "Brak licencji, Copyright i informacji o autorze",
        "note_missing_license": "Brak oczekiwanej licencji ({expected})",
        "note_missing_copyright": "Brak informacji Copyright",
        "note_missing_year": "Brak bieżącego roku ({year}) w linii Copyright",
        "note_missing_author": "Brak informacji o autorze (Autor / Author)",
        "note_mismatch": "Oczekiwano {expected}, wykryto: {detected}",
        "note_binary": "Plik binarny lub bajt NUL",
        "note_decode": "Niepoprawne kodowanie UTF-8",
        "note_read_err": "Błąd odczytu: {err}",
        "status_ready": "Gotowy do skanowania.",
        "status_scanning": "Skanowanie: {path} ...",
        "status_done": "Zakończono: {total} pl. • OK: {ok} • Brak/częściowe: {mp} • Niezgodne/błędy: {me} ({ms} ms).",
        "status_done_warn": "Zakończono z uwagami: {total} pl. • OK: {ok} • Problemy: {issues} • Pom. puste: {empty}, symlinki: {syms}, błędy kat.: {dir_errs} ({ms} ms).",
        "status_copied": "Skopiowano raport do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "status_no_data": "Brak danych do eksportu.",
        "dialog_pick_title": "Wybierz katalog projektu do sprawdzenia",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_csv": "Zapisz raport CSV",
        "dialog_save_html": "Zapisz raport HTML (CSP)",
        "dialog_err_title": "Błąd",
        "dialog_err_dir": "Wybrana ścieżka nie istnieje lub nie jest katalogiem:\n{path}",
        "dialog_err_ext": "Zaznacz co najmniej jedno rozszerzenie pliku.",
        "report_title": f"{SHORT_NAME} {APP_VERSION} — Raport nagłówków licencji",
        "report_target": "Katalog docelowy",
        "report_date": "Data wygenerowania",
        "report_expected": "Oczekiwana licencja",
        "report_extensions": "Rozszerzenia",
        "report_excluded": "Pominięto katalogi robocze",
        "report_skip_empty": "Pominięto puste pliki",
        "report_check_year": "Wymagany bieżący rok",
        "report_check_author": "Wymagany autor",
        "report_only_issues": "Filtr (tylko problemy)",
        "report_skipped_empty": "Liczba pominiętych pustych",
        "report_skipped_symlinks": "Pominięte dowiązania",
        "report_dir_errors": "Błędy dostępu do katalogów",
        "report_note": "Uwagi",
        "report_preview": "Wykryta linia",
        "report_empty_list": "Brak pozycji spełniających kryteria.",
        "report_footer": f"Wygenerowano modułem {SHORT_NAME} {APP_VERSION} (GPLv3) • {SITE_URL}",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
    },
    "en": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — License Header Checker",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — LICENSE CHECKER",
        "header_sub": "Read-only license, Copyright, and author verification for source files • GPLv3",
        "lang_btn": "PL",
        "btn_select": "Select folder",
        "btn_rescan": "Scan",
        "btn_license_fmt": "License: {lic}",
        "lic_any": "Any",
        "chk_exclude": "Skip .git, __pycache__, .venv, node_modules",
        "chk_skip_empty": "Skip empty files",
        "chk_year_fmt": "Require year ({year})",
        "chk_author": "Require author (Autor / Author)",
        "chk_only_issues": "Issues only",
        "ext_label": "Types:",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_csv": "Export CSV",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "card_total": "Scanned",
        "card_ok": "Compliant (OK)",
        "card_missing_partial": "Missing / Partial",
        "card_mismatch_errors": "Mismatch / Errors",
        "col_file": "File",
        "col_ext": "Ext",
        "col_status": "Status",
        "col_detected": "Detected license",
        "col_copyright": "Copyright",
        "col_year": "Year",
        "col_author": "Author",
        "col_author_value": "Detected author",
        "col_encoding": "Encoding",
        "st_OK": "OK",
        "st_MISSING": "Missing",
        "st_PARTIAL": "Partial",
        "st_MISMATCH": "Mismatch",
        "st_ENCODING_ERR": "UTF-8 error",
        "st_READ_ERR": "Read error",
        "yes": "Yes",
        "no": "No",
        "none": "—",
        "detail_hint": "Click any file row to inspect details and the detected header line.",
        "detail_fmt": "File: {path}  |  Status: {status}  |  {detail}",
        "detail_author_fmt": "  |  Author: {author}",
        "detail_preview": "  |  Header: {preview}",
        "note_ok": "Matching license header and Copyright",
        "note_ok_author": "Matching license header, Copyright, and author",
        "note_ok_any": "Detected header ({detected}) and Copyright",
        "note_ok_any_author": "Detected header ({detected}), Copyright, and author",
        "note_missing_both": "Missing license and Copyright notice",
        "note_missing_all": "Missing license, Copyright, and author notice",
        "note_missing_license": "Missing expected license ({expected})",
        "note_missing_copyright": "Missing Copyright notice",
        "note_missing_year": "Missing current year ({year}) in Copyright line",
        "note_missing_author": "Missing author notice (Autor / Author)",
        "note_mismatch": "Expected {expected}, detected: {detected}",
        "note_binary": "Binary file or NUL byte",
        "note_decode": "Invalid UTF-8 encoding",
        "note_read_err": "Read error: {err}",
        "status_ready": "Ready to scan.",
        "status_scanning": "Scanning: {path} ...",
        "status_done": "Done: {total} files • OK: {ok} • Missing/partial: {mp} • Mismatch/errors: {me} ({ms} ms).",
        "status_done_warn": "Done with notes: {total} files • OK: {ok} • Issues: {issues} • Skipped empty: {empty}, symlinks: {syms}, dir errors: {dir_errs} ({ms} ms).",
        "status_copied": "Report copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "status_no_data": "No scan data available to export.",
        "dialog_pick_title": "Select project directory to inspect",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_csv": "Save CSV report",
        "dialog_save_html": "Save HTML report (CSP)",
        "dialog_err_title": "Error",
        "dialog_err_dir": "The selected path does not exist or is not a directory:\n{path}",
        "dialog_err_ext": "Select at least one file extension.",
        "report_title": f"{SHORT_NAME} {APP_VERSION} — License Header Report",
        "report_target": "Target directory",
        "report_date": "Generated at",
        "report_expected": "Expected license",
        "report_extensions": "Extensions",
        "report_excluded": "Skipped dev directories",
        "report_skip_empty": "Skipped empty files",
        "report_check_year": "Required current year",
        "report_check_author": "Required author",
        "report_only_issues": "Filter (issues only)",
        "report_skipped_empty": "Skipped empty count",
        "report_skipped_symlinks": "Skipped symlinks",
        "report_dir_errors": "Directory access errors",
        "report_note": "Notes",
        "report_preview": "Detected line",
        "report_empty_list": "No entries match the current filter.",
        "report_footer": f"Generated by {SHORT_NAME} {APP_VERSION} module (GPLv3) • {SITE_URL}",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
    },
}

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    try:
        import tkinter as _tk
        from tkinter import messagebox as _messagebox

        _root = _tk.Tk()
        _root.withdraw()

        if _messagebox.askyesno(
            SHORT_NAME,
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR)) # nosec B603
            else:
                _messagebox.showerror(
                    SHORT_NAME,
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _root.destroy()
    except ImportError:
        print(
            f"{SHORT_NAME}: uruchom moduł przez login.py / launch this module via login.py.",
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


def license_display_name(code: str, lang: str = "pl") -> str:
    """Zwraca czytelną nazwę licencji dla wybranego języka."""
    if code == "any":
        return TRANSLATIONS[lang]["lic_any"]
    return LICENSE_LABELS.get(code, code)


def format_detected_licenses(codes: list) -> str:
    """Formatuje listę wykrytych identyfikatorów licencji."""
    if not codes:
        return "—"
    return ", ".join(LICENSE_LABELS.get(code, code) for code in codes)


def format_status(status: str, lang: str = "pl") -> str:
    """Zwraca zlokalizowaną nazwę statusu."""
    return TRANSLATIONS[lang].get(f"st_{status}", status)


def format_note(item: dict, lang: str = "pl") -> str:
    """Buduje zlokalizowane uzasadnienie wyniku na podstawie pól strukturalnych."""
    t = TRANSLATIONS[lang]
    status = item["status"]
    expected = license_display_name(item["expected"], lang)
    detected = format_detected_licenses(item["detected"])

    if status == "OK":
        if item["expected"] == "any":
            key = "note_ok_any_author" if item["check_author"] else "note_ok_any"
            return t[key].format(detected=detected)
        return t["note_ok_author"] if item["check_author"] else t["note_ok"]

    if status == "ENCODING_ERR":
        return t["note_binary"] if item["error_kind"] == "binary" else t["note_decode"]

    if status == "READ_ERR":
        return t["note_read_err"].format(err=item["error_msg"])

    if status == "MISMATCH":
        return t["note_mismatch"].format(expected=expected, detected=detected)

    if status == "MISSING":
        return t["note_missing_all"] if item["check_author"] else t["note_missing_both"]

    # PARTIAL: może brakować licencji, Copyright, bieżącego roku i/lub autora.
    reasons = []
    if not item["license_ok"]:
        reasons.append(t["note_missing_license"].format(expected=expected))
    if not item["has_copyright"]:
        reasons.append(t["note_missing_copyright"])
    elif item["check_year"] and not item["current_year_ok"]:
        reasons.append(t["note_missing_year"].format(year=item["current_year"]))
    if item["check_author"] and not item["has_author"]:
        reasons.append(t["note_missing_author"])
    fallback_key = "note_missing_all" if item["check_author"] else "note_missing_both"
    return "; ".join(reasons) if reasons else t[fallback_key]


def _clean_preview(line: str, limit: int = 140) -> str:
    """Normalizuje pojedynczą linię nagłówka do bezpiecznego podglądu."""
    compact = " ".join(line.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())
    if len(compact) > limit:
        return compact[: limit - 1] + "…"
    return compact


def _wrap_cell(text: str, width: int, max_lines: int = 2) -> str:
    """Zawija tekst komórki Treeview do kilku linii bez ucinania poza wiersz."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return ""
    return textwrap.fill(
        cleaned,
        width=width,
        max_lines=max_lines,
        placeholder="…",
        break_long_words=True,
        break_on_hyphens=False,
    )


def _clean_author_value(raw: str, limit: int = 140) -> str:
    """Usuwa końcowe znaczniki komentarzy z wykrytej wartości autora."""
    cleaned = AUTHOR_TRAIL_RE.sub("", raw).strip()
    cleaned = _clean_preview(cleaned, limit=limit)
    if not cleaned or not any(ch.isalnum() for ch in cleaned):
        return ""
    return cleaned


def _extract_copyright_info(lines: list, current_year: int) -> tuple:
    """Wykrywa linię Copyright, lata oraz obecność bieżącego roku."""
    copyright_lines = [line for line in lines if COPYRIGHT_RE.search(line)]
    if not copyright_lines:
        return False, "", False, ""

    years = []
    seen_years = set()
    has_current = False

    for line in copyright_lines:
        for match in YEAR_RE.finditer(line):
            start_yr = int(match.group(1))
            end_yr = int(match.group(2)) if match.group(2) else start_yr
            label = f"{start_yr}-{end_yr}" if match.group(2) else str(start_yr)
            if label not in seen_years:
                seen_years.add(label)
                years.append(label)
            if start_yr <= current_year <= end_yr:
                has_current = True

    return True, ", ".join(years), has_current, copyright_lines[0]


def _extract_author_info(text: str, lines: list) -> tuple:
    """Wykrywa autora w nagłówku (Autor/Author, @author, __author__, HTML meta)."""
    for pattern in (AUTHOR_LABEL_RE, AUTHOR_TAG_RE, AUTHOR_DUNDER_RE):
        for line in lines:
            match = pattern.search(line)
            if match:
                author_val = _clean_author_value(match.group(1))
                if author_val:
                    return True, author_val, line

    for meta_pattern in (AUTHOR_META_NAME_FIRST_RE, AUTHOR_META_CONTENT_FIRST_RE):
        match = meta_pattern.search(text)
        if match:
            author_val = _clean_author_value(html.unescape(match.group(1)))
            if author_val:
                for line in lines:
                    low = line.lower()
                    if "<meta" in low and "author" in low:
                        return True, author_val, line
                return True, author_val, f'<meta name="author" content="{author_val}">'

    return False, "", ""


def _pick_header_preview(lines: list, detected: list, copyright_line: str, author_line: str = "") -> str:
    """Wybiera najbardziej informacyjną linię nagłówka do podglądu."""
    if detected:
        pat = LICENSE_PATTERNS.get(detected[0])
        if pat:
            for line in lines:
                if pat.search(line):
                    return _clean_preview(line)
    if copyright_line:
        return _clean_preview(copyright_line)
    if author_line:
        return _clean_preview(author_line)
    for line in lines:
        if line.strip():
            return _clean_preview(line)
    return ""


def _read_header_bytes(path: Path, max_lines: int = MAX_HEADER_LINES, max_bytes: int = MAX_HEADER_BYTES) -> tuple:
    """Odczytuje maksymalnie max_lines linii i max_bytes bajtów z początku pliku."""
    chunks = []
    total = 0
    truncated = False

    with open(path, "rb") as fh:
        for _ in range(max_lines):
            remaining = max_bytes - total
            if remaining <= 0:
                truncated = True
                break
            line = fh.readline(remaining + 1)
            if not line:
                break
            if len(line) > remaining:
                line = line[:remaining]
                truncated = True
            chunks.append(line)
            total += len(line)
            if truncated:
                break

    return b"".join(chunks), truncated


def inspect_file_header(
    file_path: Path,
    rel_path: str,
    expected_license: str = "gpl3",
    check_year: bool = False,
    check_author: bool = True,
    current_year: int = 0,
    max_lines: int = MAX_HEADER_LINES,
) -> dict:
    """Analizuje nagłówek pojedynczego pliku wyłącznie w trybie odczytu."""
    if not current_year:
        current_year = datetime.now().year

    item = {
        "path": file_path,
        "rel_path": rel_path,
        "ext": file_path.suffix.lower(),
        "status": "MISSING",
        "expected": expected_license,
        "detected": [],
        "license_ok": False,
        "has_copyright": False,
        "year_text": "",
        "current_year_ok": False,
        "check_year": check_year,
        "has_author": False,
        "author_text": "",
        "check_author": check_author,
        "current_year": current_year,
        "encoding": "—",
        "is_empty": False,
        "preview": "",
        "error_kind": "",
        "error_msg": "",
    }

    try:
        raw_data, truncated = _read_header_bytes(file_path, max_lines=max_lines)
    except OSError as exc:
        item["status"] = "READ_ERR"
        item["error_kind"] = "os"
        item["error_msg"] = str(exc)
        return item

    if b"\x00" in raw_data:
        item["status"] = "ENCODING_ERR"
        item["encoding"] = "binary"
        item["error_kind"] = "binary"
        return item

    has_bom = raw_data.startswith(codecs.BOM_UTF8)
    codec_name = "utf-8-sig" if has_bom else "utf-8"
    decoder = codecs.getincrementaldecoder(codec_name)()
    try:
        text = decoder.decode(raw_data, final=not truncated)
    except UnicodeDecodeError:
        item["status"] = "ENCODING_ERR"
        item["encoding"] = "non-UTF-8"
        item["error_kind"] = "decode"
        return item

    item["encoding"] = "UTF-8-BOM" if has_bom else "UTF-8"

    if not text.strip() and not truncated:
        item["is_empty"] = True
        item["status"] = "MISSING"
        return item

    lines = text.splitlines()
    detected = [code for code, pattern in LICENSE_PATTERNS.items() if pattern.search(text)]
    has_copyright, year_text, has_current_year, copyright_line = _extract_copyright_info(lines, current_year)
    has_author, author_text, author_line = _extract_author_info(text, lines)

    if expected_license == "any":
        license_ok = len(detected) > 0
        license_mismatch = False
    else:
        license_ok = expected_license in detected
        license_mismatch = len(detected) > 0 and not license_ok

    year_ok = (not check_year) or (has_copyright and has_current_year)
    author_ok = (not check_author) or has_author

    if license_mismatch:
        status = "MISMATCH"
    elif license_ok and has_copyright and year_ok and author_ok:
        status = "OK"
    elif license_ok or has_copyright or has_author:
        status = "PARTIAL"
    else:
        status = "MISSING"

    item.update(
        {
            "status": status,
            "detected": detected,
            "license_ok": license_ok,
            "has_copyright": has_copyright,
            "year_text": year_text,
            "current_year_ok": has_current_year,
            "has_author": has_author,
            "author_text": author_text,
            "preview": _pick_header_preview(lines, detected, copyright_line, author_line),
        }
    )
    return item


def _is_link_or_junction(entry: os.DirEntry) -> bool:
    """Sprawdza dowiązania symboliczne oraz punkty połączeń (junction) na Windows."""
    if entry.is_symlink():
        return True
    if hasattr(entry, "is_junction") and entry.is_junction():
        return True
    return False


def scan_project(
    root_path: Path,
    extensions: tuple = DEFAULT_EXTENSIONS,
    expected_license: str = "gpl3",
    exclude_dev: bool = True,
    skip_empty: bool = False,
    check_year: bool = False,
    check_author: bool = True,
) -> dict:
    """Iteracyjnie skanuje projekt i sprawdza nagłówki licencji pasujących plików."""
    start_time = datetime.now()
    current_year = start_time.year
    root_path = root_path.resolve()
    ext_set = set(normalize_extensions(extensions))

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
                            item = inspect_file_header(
                                file_path,
                                rel_path=rel,
                                expected_license=expected_license,
                                check_year=check_year,
                                check_author=check_author,
                                current_year=current_year,
                            )
                            if item["is_empty"] and skip_empty:
                                skipped_empty += 1
                                continue
                            items.append(item)
                    except OSError:
                        dir_errors += 1
        except OSError:
            dir_errors += 1

    items.sort(key=lambda it: (STATUS_ORDER.get(it["status"], 99), it["rel_path"].lower()))

    counts = {
        "total": len(items),
        "ok": 0,
        "missing": 0,
        "partial": 0,
        "mismatch": 0,
        "encoding_err": 0,
        "read_err": 0,
    }
    for it in items:
        st = it["status"]
        if st == "OK":
            counts["ok"] += 1
        elif st == "MISSING":
            counts["missing"] += 1
        elif st == "PARTIAL":
            counts["partial"] += 1
        elif st == "MISMATCH":
            counts["mismatch"] += 1
        elif st == "ENCODING_ERR":
            counts["encoding_err"] += 1
        elif st == "READ_ERR":
            counts["read_err"] += 1

    counts["missing_partial"] = counts["missing"] + counts["partial"]
    counts["mismatch_errors"] = counts["mismatch"] + counts["encoding_err"] + counts["read_err"]
    counts["issues"] = counts["missing_partial"] + counts["mismatch_errors"]

    elapsed_ms = int((datetime.now() - start_time).total_seconds() * 1000)

    return {
        "root_path": root_path,
        "items": items,
        "counts": counts,
        "extensions": tuple(sorted(ext_set)),
        "expected_license": expected_license,
        "exclude_dev": exclude_dev,
        "skip_empty": skip_empty,
        "check_year": check_year,
        "check_author": check_author,
        "current_year": current_year,
        "skipped_empty": skipped_empty,
        "skipped_symlinks": skipped_symlinks,
        "dir_errors": dir_errors,
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_ms": elapsed_ms,
    }


def filter_items(items: list, only_issues: bool = False) -> list:
    """Opcjonalnie odfiltrowuje poprawne pliki (OK)."""
    if only_issues:
        return [it for it in items if it["status"] != "OK"]
    return list(items)


def sort_items(items: list, sort_key: str, descending: bool) -> list:
    """Sortuje wyniki według wybranej kolumny tabeli."""
    if sort_key == "ext":
        return sorted(items, key=lambda it: (it["ext"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "status":
        return sorted(
            items,
            key=lambda it: (STATUS_ORDER.get(it["status"], 99), it["rel_path"].lower()),
            reverse=descending,
        )
    if sort_key == "detected":
        return sorted(
            items,
            key=lambda it: (format_detected_licenses(it["detected"]).lower(), it["rel_path"].lower()),
            reverse=descending,
        )
    if sort_key == "copyright":
        return sorted(
            items,
            key=lambda it: (1 if it["has_copyright"] else 0, it["rel_path"].lower()),
            reverse=descending,
        )
    if sort_key == "year":
        return sorted(items, key=lambda it: (it["year_text"], it["rel_path"].lower()), reverse=descending)
    if sort_key == "author":
        return sorted(
            items,
            key=lambda it: (1 if it["has_author"] else 0, it["author_text"].lower(), it["rel_path"].lower()),
            reverse=descending,
        )
    if sort_key == "encoding":
        return sorted(items, key=lambda it: (it["encoding"].lower(), it["rel_path"].lower()), reverse=descending)
    return sorted(items, key=lambda it: it["rel_path"].lower(), reverse=descending)


def build_txt_report(result: dict, lang: str = "pl", only_issues: bool = False) -> str:
    """Buduje czytelny raport tekstowy ze statusem każdego sprawdzonego pliku."""
    t = TRANSLATIONS[lang]
    c = result["counts"]
    visible = filter_items(result["items"], only_issues=only_issues)
    bool_str = lambda val: t["yes"] if val else t["no"]

    lines = [
        "=" * 94,
        t["report_title"].upper(),
        "=" * 94,
        f"{t['report_target']}: {result['root_path']}",
        f"{t['report_date']}: {result['scanned_at']}",
        f"{t['report_expected']}: {license_display_name(result['expected_license'], lang)}",
        f"{t['report_extensions']}: {', '.join(result['extensions'])}",
        f"{t['report_excluded']}: {bool_str(result['exclude_dev'])} | {t['report_skip_empty']}: {bool_str(result['skip_empty'])} ({result['skipped_empty']})",
        f"{t['report_check_year']}: {bool_str(result['check_year'])} ({result['current_year']}) | {t['report_check_author']}: {bool_str(result['check_author'])} | {t['report_only_issues']}: {bool_str(only_issues)}",
        f"{t['card_total']}: {c['total']} | {t['card_ok']}: {c['ok']} | {t['card_missing_partial']}: {c['missing_partial']} | {t['card_mismatch_errors']}: {c['mismatch_errors']}",
        f"{t['report_skipped_symlinks']}: {result['skipped_symlinks']} | {t['report_dir_errors']}: {result['dir_errors']}",
        "-" * 94,
    ]

    if not visible:
        lines.append(t["report_empty_list"])
    else:
        for it in visible:
            st_label = format_status(it["status"], lang)
            det = format_detected_licenses(it["detected"])
            cp = t["yes"] if it["has_copyright"] else t["no"]
            yr = it["year_text"] or t["none"]
            author_str = f"{t['yes']} ({it['author_text']})" if it["has_author"] else t["no"]
            note = format_note(it, lang)
            lines.append(
                f"[{st_label:<12}] {it['rel_path']}\n"
                f"               {t['col_detected']}: {det} | {t['col_copyright']}: {cp} ({yr}) | {t['col_author']}: {author_str} | {t['col_encoding']}: {it['encoding']}\n"
                f"               {t['report_note']}: {note}"
            )
            if it["preview"]:
                lines.append(f"               {t['report_preview']}: {it['preview']}")

    lines.append("-" * 94)
    lines.append(t["report_footer"])
    lines.append("=" * 94)
    return "\n".join(lines)


def build_csv_rows(result: dict, lang: str = "pl", only_issues: bool = False) -> list:
    """Przygotowuje wiersze do eksportu CSV (z separatorem dopasowanym do języka)."""
    t = TRANSLATIONS[lang]
    visible = filter_items(result["items"], only_issues=only_issues)
    rows = [[
        t["col_file"],
        t["col_ext"],
        t["col_status"],
        t["report_expected"],
        t["col_detected"],
        t["col_copyright"],
        t["col_year"],
        t["col_author"],
        t["col_author_value"],
        t["col_encoding"],
        t["report_note"],
        t["report_preview"],
    ]]
    for it in visible:
        rows.append([
            it["rel_path"],
            it["ext"],
            format_status(it["status"], lang),
            license_display_name(it["expected"], lang),
            format_detected_licenses(it["detected"]),
            t["yes"] if it["has_copyright"] else t["no"],
            it["year_text"],
            t["yes"] if it["has_author"] else t["no"],
            it["author_text"],
            it["encoding"],
            format_note(it, lang),
            it["preview"],
        ])
    return rows


def build_html_report(result: dict, default_lang: str = "pl", only_issues: bool = False) -> str:
    """
    Generuje samodzielny raport w czystym HTML + CSS (zgodny ze ścisłym CSP bez JS).
    Przełącznik języka PL/EN działa w 100% w CSS.
    """
    c = result["counts"]
    visible = filter_items(result["items"], only_issues=only_issues)
    checked_attr = " checked" if default_lang == "en" else ""
    escaped_root = html.escape(str(result["root_path"]), quote=True)
    escaped_ext = html.escape(", ".join(result["extensions"]), quote=True)

    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    yn = lambda val, tdict: tdict["yes"] if val else tdict["no"]

    status_cls_map = {
        "OK": "st-ok",
        "MISSING": "st-missing",
        "PARTIAL": "st-partial",
        "MISMATCH": "st-mismatch",
        "ENCODING_ERR": "st-err",
        "READ_ERR": "st-err",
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
            cls = status_cls_map.get(st, "st-missing")
            rel_esc = html.escape(it["rel_path"], quote=True)
            preview_esc = html.escape(it["preview"], quote=True)
            det_esc = html.escape(format_detected_licenses(it["detected"]))
            yr_esc = html.escape(it["year_text"] or "—")
            if it["has_author"]:
                author_esc = html.escape(it["author_text"], quote=True)
                author_cell = f'<td class="mono" title="{author_esc}">{author_esc}</td>'
            else:
                author_cell = '<td class="mono muted">—</td>'
            enc_esc = html.escape(it["encoding"])
            note_pl = html.escape(format_note(it, "pl"))
            note_en = html.escape(format_note(it, "en"))
            sub_note = ""
            if st != "OK":
                sub_note = (
                    f'<div class="note-txt">'
                    f'<span class="t-pl">{note_pl}</span>'
                    f'<span class="t-en">{note_en}</span>'
                    f'</div>'
                )
            rows_html.append(
                f'<tr>'
                f'<td title="{preview_esc}"><span class="mono">{rel_esc}</span>{sub_note}</td>'
                f'<td class="mono muted">{html.escape(it["ext"])}</td>'
                f'<td><span class="badge {cls}">'
                f'<span class="t-pl">{html.escape(format_status(st, "pl"))}</span>'
                f'<span class="t-en">{html.escape(format_status(st, "en"))}</span>'
                f'</span></td>'
                f'<td>{det_esc}</td>'
                f'<td><span class="t-pl">{yn(it["has_copyright"], pl_t)}</span>'
                f'<span class="t-en">{yn(it["has_copyright"], en_t)}</span></td>'
                f'<td class="mono">{yr_esc}</td>'
                f'{author_cell}'
                f'<td class="mono muted">{enc_esc}</td>'
                f'</tr>'
            )

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>{SHORT_NAME} {APP_VERSION} — License Header Report</title>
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
  .page {{ max-width: 1280px; margin: 0 auto; padding: 24px 16px 40px; }}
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
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px; margin: 16px 0;
  }}
  .card {{
    background: {THEME["bg_card"]}; border: 1px solid {THEME["border"]};
    border-radius: 8px; padding: 14px 16px;
  }}
  .card-label {{ font-size: 12px; color: {THEME["text_muted"]}; margin-bottom: 4px; }}
  .card-val {{ font-size: 24px; font-weight: 700; color: {THEME["text_main"]}; }}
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
  .muted {{ color: {THEME["text_muted"]}; }}
  .center {{ text-align: center; padding: 20px; }}
  .note-txt {{ margin-top: 3px; font-size: 11.5px; color: {THEME["text_muted"]}; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; white-space: nowrap; border: 1px solid transparent;
  }}
  .st-ok {{ color: {THEME["ok"]}; background: #0f2c27; border-color: #1f5c4e; }}
  .st-partial {{ color: {THEME["warn"]}; background: #2d2410; border-color: #6b531c; }}
  .st-missing {{ color: {THEME["warn"]}; background: #281f12; border-color: #5d431e; }}
  .st-mismatch, .st-err {{ color: {THEME["err"]}; background: #33171b; border-color: #6e2b33; }}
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
      <div class="card-label"><span class="t-pl">{pl_t["card_ok"]}</span><span class="t-en">{en_t["card_ok"]}</span></div>
      <div class="card-val c-ok">{c["ok"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_missing_partial"]}</span><span class="t-en">{en_t["card_missing_partial"]}</span></div>
      <div class="card-val c-warn">{c["missing_partial"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_mismatch_errors"]}</span><span class="t-en">{en_t["card_mismatch_errors"]}</span></div>
      <div class="card-val c-err">{c["mismatch_errors"]}</div>
    </div>
  </div>

  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_file"]}</span><span class="t-en">{en_t["col_file"]}</span></th>
          <th><span class="t-pl">{pl_t["col_ext"]}</span><span class="t-en">{en_t["col_ext"]}</span></th>
          <th><span class="t-pl">{pl_t["col_status"]}</span><span class="t-en">{en_t["col_status"]}</span></th>
          <th><span class="t-pl">{pl_t["col_detected"]}</span><span class="t-en">{en_t["col_detected"]}</span></th>
          <th><span class="t-pl">{pl_t["col_copyright"]}</span><span class="t-en">{en_t["col_copyright"]}</span></th>
          <th><span class="t-pl">{pl_t["col_year"]}</span><span class="t-en">{en_t["col_year"]}</span></th>
          <th><span class="t-pl">{pl_t["col_author"]}</span><span class="t-en">{en_t["col_author"]}</span></th>
          <th><span class="t-pl">{pl_t["col_encoding"]}</span><span class="t-en">{en_t["col_encoding"]}</span></th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>

  <div class="meta">
    <span class="t-pl">{pl_t["report_date"]}: {result["scanned_at"]} • {pl_t["report_expected"]}: {html.escape(license_display_name(result["expected_license"], "pl"))} • {pl_t["report_extensions"]}: {escaped_ext} • {pl_t["report_excluded"]}: {yn(result["exclude_dev"], pl_t)} • {pl_t["report_skipped_empty"]}: {result["skipped_empty"]} • {pl_t["report_check_year"]}: {yn(result["check_year"], pl_t)} ({result["current_year"]}) • {pl_t["report_check_author"]}: {yn(result["check_author"], pl_t)} • {pl_t["report_only_issues"]}: {yn(only_issues, pl_t)} • {pl_t["report_skipped_symlinks"]}: {result["skipped_symlinks"]} • {pl_t["report_dir_errors"]}: {result["dir_errors"]}</span>
    <span class="t-en">{en_t["report_date"]}: {result["scanned_at"]} • {en_t["report_expected"]}: {html.escape(license_display_name(result["expected_license"], "en"))} • {en_t["report_extensions"]}: {escaped_ext} • {en_t["report_excluded"]}: {yn(result["exclude_dev"], en_t)} • {en_t["report_skipped_empty"]}: {result["skipped_empty"]} • {en_t["report_check_year"]}: {yn(result["check_year"], en_t)} ({result["current_year"]}) • {en_t["report_check_author"]}: {yn(result["check_author"], en_t)} • {en_t["report_only_issues"]}: {yn(only_issues, en_t)} • {en_t["report_skipped_symlinks"]}: {result["skipped_symlinks"]} • {en_t["report_dir_errors"]}: {result["dir_errors"]}</span>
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
    initial_license: str = "gpl3",
    initial_extensions: tuple = DEFAULT_EXTENSIONS,
    initial_exclude_dev: bool = True,
    initial_skip_empty: bool = False,
    initial_check_year: bool = False,
    initial_check_author: bool = True,
    initial_only_issues: bool = False,
) -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class SaksLicenseApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.expected_license = initial_license
            self.target_dir = initial_dir
            self.sort_key = "status"
            self.sort_desc = False
            self.scan_result = None
            self._iid_to_item = {}
            self._selected_item = None
            self._scan_token = 0
            self._closing = False
            self.current_year = datetime.now().year

            self.exclude_dev_var = tk.BooleanVar(value=initial_exclude_dev)
            self.skip_empty_var = tk.BooleanVar(value=initial_skip_empty)
            self.check_year_var = tk.BooleanVar(value=initial_check_year)
            self.check_author_var = tk.BooleanVar(value=initial_check_author)
            self.only_issues_var = tk.BooleanVar(value=initial_only_issues)

            active_exts = set(normalize_extensions(initial_extensions))
            self.ext_vars = {
                ext: tk.BooleanVar(value=(ext in active_exts)) for ext in DEFAULT_EXTENSIONS
            }
            self.extra_extensions = tuple(ext for ext in active_exts if ext not in DEFAULT_EXTENSIONS)

            self._fit_window()
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()
            self.start_scan(self.target_dir)

        def _fit_window(self) -> None:
            self.update_idletasks()
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            win_w = min(1180, max(900, sw - 40))
            win_h = min(720, max(540, sh - 80))
            pos_x = max(0, (sw - win_w) // 2)
            pos_y = max(0, (sh - win_h) // 2)
            self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
            self.minsize(min(940, win_w), min(520, win_h))

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _close_app(self) -> None:
            self._closing = True
            self._scan_token += 1
            self.destroy()

        def _update_wrap(self, widget: tk.Label, width: int, pad: int) -> None:
            if width < 140:
                return
            new_wrap = max(180, width - pad)
            try:
                current = int(float(widget.cget("wraplength")))
            except (TypeError, ValueError):
                current = 0
            if current != new_wrap:
                widget.configure(wraplength=new_wrap)

        def _set_detail_text(self, text: str, color: str) -> None:
            self.detail_text.configure(state="normal", fg=color)
            self.detail_text.delete("1.0", "end")
            self.detail_text.insert("1.0", text)
            self.detail_text.configure(state="disabled")

        def _configure_styles(self) -> None:
            style = ttk.Style(self)
            style.theme_use("clam")

            style.configure(
                "Saks.Treeview",
                background=THEME["bg_panel"],
                fieldbackground=THEME["bg_panel"],
                foreground=THEME["text_main"],
                borderwidth=0,
                rowheight=36,
                font=("Consolas", 9),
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
                padding=(8, 5),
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

        def _make_btn(self, parent, command, primary: bool = False) -> tk.Button:
            bg = THEME["accent"] if primary else THEME["bg_card"]
            hover = THEME["accent_hover"] if primary else THEME["border"]
            fg = "#ffffff" if primary else THEME["text_main"]
            btn = tk.Button(
                parent,
                command=command,
                bg=bg,
                fg=fg,
                activebackground=hover,
                activeforeground="#ffffff",
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=THEME["accent"] if primary else THEME["border"],
                padx=12,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 9, "bold" if primary else "normal"),
            )
            btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
            btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
            return btn

        def _make_chk(self, parent, text: str, variable: tk.BooleanVar, command) -> tk.Checkbutton:
            return tk.Checkbutton(
                parent,
                text=text,
                variable=variable,
                command=command,
                bg=THEME["bg_main"],
                fg=THEME["text_muted"],
                selectcolor=THEME["bg_card"],
                activebackground=THEME["bg_main"],
                activeforeground=THEME["text_main"],
                font=("Segoe UI", 9),
                cursor="hand2",
            )

        def _build_layout(self) -> None:
            # 1. Nagłówek (przycisk języka pakowany najpierw po prawej)
            header = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            header.pack(side="top", fill="x", padx=14, pady=(12, 6))

            self.btn_lang = self._make_btn(header, self._toggle_language, primary=True)
            self.btn_lang.pack(side="right", padx=14, pady=10)

            title_box = tk.Frame(header, bg=THEME["bg_panel"])
            title_box.pack(side="left", fill="x", expand=True, padx=14, pady=8)

            self.lbl_title = tk.Label(
                title_box, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 14, "bold"), anchor="w"
            )
            self.lbl_title.pack(fill="x")
            self.lbl_sub = tk.Label(
                title_box, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w", justify="left"
            )
            self.lbl_sub.pack(fill="x")

            # 2. Pasek ścieżki (przyciski po prawej pakowane najpierw)
            toolbar = tk.Frame(self, bg=THEME["bg_main"])
            toolbar.pack(side="top", fill="x", padx=14, pady=4)

            self.btn_rescan = self._make_btn(toolbar, self._rescan, primary=True)
            self.btn_rescan.pack(side="right")

            self.btn_select = self._make_btn(toolbar, self._pick_folder)
            self.btn_select.pack(side="right", padx=(0, 6))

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

            # 3. Pasek licencji i filtrów rozszerzeń
            row_ext = tk.Frame(self, bg=THEME["bg_main"])
            row_ext.pack(side="top", fill="x", padx=14, pady=(2, 2))

            self.chk_only_issues = self._make_chk(row_ext, "", self.only_issues_var, self._render_results)
            self.chk_only_issues.pack(side="right")

            self.btn_license = self._make_btn(row_ext, self._cycle_license)
            self.btn_license.pack(side="left", padx=(0, 12))

            self.lbl_ext = tk.Label(row_ext, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
            self.lbl_ext.pack(side="left", padx=(0, 4))

            for ext in DEFAULT_EXTENSIONS:
                chk = self._make_chk(row_ext, ext, self.ext_vars[ext], self._rescan)
                chk.pack(side="left", padx=(0, 6))

            # 4. Pasek opcji skanowania
            row_opts = tk.Frame(self, bg=THEME["bg_main"])
            row_opts.pack(side="top", fill="x", padx=14, pady=(0, 6))

            self.chk_exclude = self._make_chk(row_opts, "", self.exclude_dev_var, self._rescan)
            self.chk_exclude.pack(side="left", padx=(0, 12))

            self.chk_skip_empty = self._make_chk(row_opts, "", self.skip_empty_var, self._rescan)
            self.chk_skip_empty.pack(side="left", padx=(0, 12))

            self.chk_year = self._make_chk(row_opts, "", self.check_year_var, self._rescan)
            self.chk_year.pack(side="left", padx=(0, 12))

            self.chk_author = self._make_chk(row_opts, "", self.check_author_var, self._rescan)
            self.chk_author.pack(side="left")

            # 5. Karty podsumowania
            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(side="top", fill="x", padx=14, pady=(0, 6))
            for col in range(4):
                cards.columnconfigure(col, weight=1, uniform="card")

            card_defs = (
                ("card_total", THEME["accent_soft"]),
                ("card_ok", THEME["ok"]),
                ("card_missing_partial", THEME["warn"]),
                ("card_mismatch_errors", THEME["err"]),
            )
            self.card_labels = {}
            self.card_values = {}
            for col, (key, color) in enumerate(card_defs):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(6, 1))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 15, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 7))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # 6. STOPKA (pakowana side="bottom" PRZED tabelą — przyciski nigdy nie znikną!)
            footer = tk.Frame(self, bg=THEME["bg_main"])
            footer.pack(side="bottom", fill="x", padx=14, pady=(0, 12))

            self.btn_close = self._make_btn(footer, self._close_app)
            self.btn_close.pack(side="right", padx=(10, 0))
            self.btn_html = self._make_btn(footer, self._export_html)
            self.btn_html.pack(side="right", padx=(6, 0))
            self.btn_csv = self._make_btn(footer, self._export_csv)
            self.btn_csv.pack(side="right", padx=(6, 0))
            self.btn_txt = self._make_btn(footer, self._export_txt)
            self.btn_txt.pack(side="right", padx=(6, 0))
            self.btn_copy = self._make_btn(footer, self._copy_report)
            self.btn_copy.pack(side="right")

            self.lbl_status = tk.Label(
                footer,
                bg=THEME["bg_main"],
                fg=THEME["ok"],
                font=("Segoe UI", 9),
                anchor="w",
                justify="left",
                wraplength=420,
            )
            self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 10))
            self.lbl_status.bind(
                "<Configure>",
                lambda e: self._update_wrap(self.lbl_status, e.width, 8),
            )

            # 7. Pasek szczegółów (stałe 3 linie, automatyczne zawijanie + kopiowanie)
            detail_wrap = tk.Frame(
                self,
                bg=THEME["bg_card"],
                highlightbackground=THEME["border"],
                highlightthickness=1,
            )
            detail_wrap.pack(side="bottom", fill="x", padx=14, pady=(0, 6))
            detail_wrap.columnconfigure(0, weight=1)

            self.detail_text = tk.Text(
                detail_wrap,
                height=3,
                wrap="word",
                bg=THEME["bg_card"],
                fg=THEME["text_muted"],
                font=("Consolas", 9),
                relief="flat",
                bd=0,
                padx=10,
                pady=5,
                state="disabled",
                cursor="xterm",
                highlightthickness=0,
                selectbackground=THEME["bg_select"],
                selectforeground="#ffffff",
            )
            self.detail_text.grid(row=0, column=0, sticky="ew")

            detail_vsb = ttk.Scrollbar(
                detail_wrap,
                orient="vertical",
                command=self.detail_text.yview,
                style="Saks.Vertical.TScrollbar",
            )
            detail_vsb.grid(row=0, column=1, sticky="ns")
            self.detail_text.configure(yscrollcommand=detail_vsb.set)

            # 8. Tabela wyników (pakowana OSTATNIA — zajmuje pozostałe miejsce)
            table_wrap = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            table_wrap.pack(side="top", fill="both", expand=True, padx=14, pady=(0, 6))
            table_wrap.rowconfigure(0, weight=1)
            table_wrap.columnconfigure(0, weight=1)

            self.cols = ("rel_path", "ext", "status", "detected", "copyright", "year", "author", "encoding")
            self.tree = ttk.Treeview(
                table_wrap,
                columns=self.cols,
                show="headings",
                style="Saks.Treeview",
                height=6,
            )
            self.tree.grid(row=0, column=0, sticky="nsew")

            vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview, style="Saks.Vertical.TScrollbar")
            vsb.grid(row=0, column=1, sticky="ns")
            hsb = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.tree.xview, style="Saks.Horizontal.TScrollbar")
            hsb.grid(row=1, column=0, sticky="ew")
            self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

            col_cfg = (
                ("rel_path", 340, 200, "w"),
                ("ext", 58, 48, "center"),
                ("status", 110, 90, "w"),
                ("detected", 125, 90, "w"),
                ("copyright", 82, 68, "center"),
                ("year", 92, 72, "center"),
                ("author", 175, 95, "w"),
                ("encoding", 98, 82, "center"),
            )
            for col_id, width, minwidth, anchor in col_cfg:
                self.tree.column(col_id, width=width, minwidth=minwidth, anchor=anchor)
                self.tree.heading(col_id, command=lambda k=col_id: self._on_sort(k))

            self.tree.tag_configure("even", background=THEME["bg_panel"])
            self.tree.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree.tag_configure("st_OK", foreground=THEME["ok"])
            self.tree.tag_configure("st_MISSING", foreground=THEME["warn"])
            self.tree.tag_configure("st_PARTIAL", foreground=THEME["warn"])
            self.tree.tag_configure("st_MISMATCH", foreground=THEME["err"])
            self.tree.tag_configure("st_ENCODING_ERR", foreground=THEME["err"])
            self.tree.tag_configure("st_READ_ERR", foreground=THEME["err"])

            self.tree.bind("<<TreeviewSelect>>", self._on_select_row)

        def _selected_extensions(self) -> tuple:
            selected = [ext for ext, var in self.ext_vars.items() if var.get()]
            selected.extend(self.extra_extensions)
            return normalize_extensions(selected)

        def _update_headings(self) -> None:
            titles = {
                "rel_path": self._t("col_file"),
                "ext": self._t("col_ext"),
                "status": self._t("col_status"),
                "detected": self._t("col_detected"),
                "copyright": self._t("col_copyright"),
                "year": self._t("col_year"),
                "author": self._t("col_author"),
                "encoding": self._t("col_encoding"),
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
            self.btn_license.configure(
                text=self._t("btn_license_fmt").format(lic=license_display_name(self.expected_license, self.lang))
            )
            self.lbl_ext.configure(text=self._t("ext_label"))
            self.chk_only_issues.configure(text=self._t("chk_only_issues"))
            self.chk_exclude.configure(text=self._t("chk_exclude"))
            self.chk_skip_empty.configure(text=self._t("chk_skip_empty"))
            self.chk_year.configure(text=self._t("chk_year_fmt").format(year=self.current_year))
            self.chk_author.configure(text=self._t("chk_author"))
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
                self._update_detail_bar(self._selected_item)
            else:
                self._set_detail_text(self._t("detail_hint"), THEME["text_muted"])
                self.lbl_status.configure(text=self._t("status_ready"), fg=THEME["text_muted"])

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _cycle_license(self) -> None:
            idx = EXPECTED_ORDER.index(self.expected_license)
            self.expected_license = EXPECTED_ORDER[(idx + 1) % len(EXPECTED_ORDER)]
            self.btn_license.configure(
                text=self._t("btn_license_fmt").format(lic=license_display_name(self.expected_license, self.lang))
            )
            self._rescan()

        def _on_sort(self, key: str) -> None:
            if self.sort_key == key:
                self.sort_desc = not self.sort_desc
            else:
                self.sort_key = key
                self.sort_desc = False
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

        def start_scan(self, path: Path) -> None:
            if not path.exists() or not path.is_dir():
                messagebox.showerror(self._t("dialog_err_title"), self._t("dialog_err_dir").format(path=path))
                return

            extensions = self._selected_extensions()
            if not extensions:
                messagebox.showwarning(self._t("dialog_err_title"), self._t("dialog_err_ext"))
                self.lbl_status.configure(text=self._t("dialog_err_ext"), fg=THEME["warn"])
                return

            self.target_dir = path.resolve()
            self.path_var.set(str(self.target_dir))
            self._scan_token += 1
            token = self._scan_token

            expected = self.expected_license
            exclude_dev = self.exclude_dev_var.get()
            skip_empty = self.skip_empty_var.get()
            check_year = self.check_year_var.get()
            check_author = self.check_author_var.get()

            self.lbl_status.configure(text=self._t("status_scanning").format(path=self.target_dir), fg=THEME["accent_soft"])
            self.btn_rescan.configure(state="disabled")

            def worker() -> None:
                res = scan_project(
                    self.target_dir,
                    extensions=extensions,
                    expected_license=expected,
                    exclude_dev=exclude_dev,
                    skip_empty=skip_empty,
                    check_year=check_year,
                    check_author=check_author,
                )
                if self._closing:
                    return
                try:
                    self.after(0, lambda: self._on_scan_finished(token, res))
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_scan_finished(self, token: int, result: dict) -> None:
            if token != self._scan_token or not self.winfo_exists():
                return
            self.scan_result = result
            self.btn_rescan.configure(state="normal")
            self._selected_item = result["items"][0] if result["items"] else None
            self._render_results()

        def _render_results(self) -> None:
            self.tree.delete(*self.tree.get_children())
            self._iid_to_item.clear()
            if not self.scan_result:
                return

            c = self.scan_result["counts"]
            self.card_values["card_total"].configure(text=str(c["total"]))
            self.card_values["card_ok"].configure(text=str(c["ok"]))
            self.card_values["card_missing_partial"].configure(text=str(c["missing_partial"]))
            self.card_values["card_mismatch_errors"].configure(text=str(c["mismatch_errors"]))

            visible = filter_items(self.scan_result["items"], only_issues=self.only_issues_var.get())
            visible = sort_items(visible, self.sort_key, self.sort_desc)

            selected_rel = self._selected_item["rel_path"] if self._selected_item else None
            new_selected = None

            for idx, it in enumerate(visible):
                row_bg = "even" if idx % 2 == 0 else "odd"
                st_tag = f"st_{it['status']}"
                values = (
                    _wrap_cell(it["rel_path"], 38, max_lines=2),
                    it["ext"],
                    format_status(it["status"], self.lang),
                    _wrap_cell(format_detected_licenses(it["detected"]), 14, max_lines=2),
                    self._t("yes") if it["has_copyright"] else self._t("no"),
                    it["year_text"] or self._t("none"),
                    _wrap_cell(it["author_text"], 20, max_lines=2) if it["author_text"] else self._t("none"),
                    it["encoding"],
                )
                iid = self.tree.insert("", "end", values=values, tags=(row_bg, st_tag))
                self._iid_to_item[iid] = it
                if selected_rel and it["rel_path"] == selected_rel:
                    new_selected = (iid, it)

            if new_selected:
                self.tree.selection_set(new_selected[0])
                self._selected_item = new_selected[1]
            elif visible:
                self._selected_item = visible[0]
            else:
                self._selected_item = None

            self._update_detail_bar(self._selected_item)

            if self.scan_result["skipped_empty"] or self.scan_result["skipped_symlinks"] or self.scan_result["dir_errors"]:
                msg = self._t("status_done_warn").format(
                    total=c["total"],
                    ok=c["ok"],
                    issues=c["issues"],
                    empty=self.scan_result["skipped_empty"],
                    syms=self.scan_result["skipped_symlinks"],
                    dir_errs=self.scan_result["dir_errors"],
                    ms=self.scan_result["elapsed_ms"],
                )
                self.lbl_status.configure(text=msg, fg=THEME["warn"])
            else:
                msg = self._t("status_done").format(
                    total=c["total"],
                    ok=c["ok"],
                    mp=c["missing_partial"],
                    me=c["mismatch_errors"],
                    ms=self.scan_result["elapsed_ms"],
                )
                status_color = THEME["ok"] if c["issues"] == 0 else THEME["warn"]
                self.lbl_status.configure(text=msg, fg=status_color)

        def _on_select_row(self, _event=None) -> None:
            sel = self.tree.selection()
            if not sel:
                return
            item = self._iid_to_item.get(sel[0])
            self._selected_item = item
            self._update_detail_bar(item)

        def _update_detail_bar(self, item) -> None:
            if not item:
                self._set_detail_text(self._t("detail_hint"), THEME["text_muted"])
                return
            text = self._t("detail_fmt").format(
                path=item["rel_path"],
                status=format_status(item["status"], self.lang),
                detail=format_note(item, self.lang),
            )
            if item["has_author"]:
                text += self._t("detail_author_fmt").format(author=_clean_preview(item["author_text"], limit=70))
            if item["preview"]:
                text += self._t("detail_preview").format(preview=item["preview"])

            color = THEME["ok"]
            if item["status"] in ("MISSING", "PARTIAL"):
                color = THEME["warn"]
            elif item["status"] in ("MISMATCH", "ENCODING_ERR", "READ_ERR"):
                color = THEME["err"]
            self._set_detail_text(text, color)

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
                initialfile="saks_beta_licenses.txt",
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
                initialfile="saks_beta_licenses.csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            )
            if out:
                delimiter = ";" if self.lang == "pl" else ","
                rows = build_csv_rows(self.scan_result, self.lang, only_issues=self.only_issues_var.get())
                with open(out, "w", encoding="utf-8-sig", newline="") as fh:
                    writer = csv.writer(fh, delimiter=delimiter)
                    writer.writerows(rows)
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_html(self) -> None:
            if not self.scan_result:
                self.lbl_status.configure(text=self._t("status_no_data"), fg=THEME["warn"])
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_html"),
                defaultextension=".html",
                initialfile="saks_beta_licenses.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                content = build_html_report(self.scan_result, self.lang, only_issues=self.only_issues_var.get())
                Path(out).write_text(content, encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksLicenseApp()
    app.mainloop()


def _run_cli(args, target: Path, extensions: tuple) -> int:
    """Wykonuje skanowanie w trybie terminalowym i opcjonalnie zapisuje raporty."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if not target.is_dir():
        print(TRANSLATIONS[args.lang]["dialog_err_dir"].format(path=target), file=sys.stderr)
        return 1

    if not extensions:
        print(TRANSLATIONS[args.lang]["dialog_err_ext"], file=sys.stderr)
        return 1

    result = scan_project(
        target,
        extensions=extensions,
        expected_license=args.license,
        exclude_dev=not args.include_dev,
        skip_empty=args.skip_empty,
        check_year=args.check_year,
        check_author=not args.no_check_author,
    )
    txt_report = build_txt_report(result, lang=args.lang, only_issues=args.only_issues)
    print(txt_report)

    if args.export_txt:
        Path(args.export_txt).write_text(txt_report, encoding="utf-8")
        print(TRANSLATIONS[args.lang]["status_saved"].format(path=args.export_txt), file=sys.stderr)

    if args.export_csv:
        delimiter = ";" if args.lang == "pl" else ","
        rows = build_csv_rows(result, lang=args.lang, only_issues=args.only_issues)
        with open(args.export_csv, "w", encoding="utf-8-sig", newline="") as fh:
            csv.writer(fh, delimiter=delimiter).writerows(rows)
        print(TRANSLATIONS[args.lang]["status_saved"].format(path=args.export_csv), file=sys.stderr)

    if args.export_html:
        html_report = build_html_report(result, default_lang=args.lang, only_issues=args.only_issues)
        Path(args.export_html).write_text(html_report, encoding="utf-8")
        print(TRANSLATIONS[args.lang]["status_saved"].format(path=args.export_html), file=sys.stderr)

    if args.strict and result["counts"]["issues"] > 0:
        return 2
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{SHORT_NAME} License Header Checker")
    parser.add_argument("path", nargs="?", help=f"Path to project directory (default: {SHORT_NAME} root)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    parser.add_argument("--license", choices=EXPECTED_ORDER, default="gpl3", help="Expected license (gpl3/mit/any)")
    parser.add_argument(
        "--ext",
        default=",".join(DEFAULT_EXTENSIONS),
        help="Comma-separated extensions (default: .py,.html,.css,.js,.php)",
    )
    parser.add_argument("--include-dev", action="store_true", help="Do not skip .git, __pycache__, .venv, node_modules")
    parser.add_argument("--skip-empty", action="store_true", help="Skip empty or whitespace-only files")
    parser.add_argument("--check-year", action="store_true", help="Require current year in Copyright line")
    parser.add_argument("--no-check-author", action="store_true", help="Do not require Autor / Author notice for OK status")
    parser.add_argument("--only-issues", action="store_true", help="Show/export only non-OK entries")
    parser.add_argument("--strict", action="store_true", help="CLI mode: exit with code 2 when issues are found")
    parser.add_argument("--export-txt", help="CLI mode: save TXT report to path")
    parser.add_argument("--export-csv", help="CLI mode: save CSV report to path")
    parser.add_argument("--export-html", help="CLI mode: save standalone CSP-safe HTML report to path")
    args = parser.parse_args()

    target = Path(args.path) if args.path else detect_default_dir()
    extensions = normalize_extensions(args.ext)

    if args.cli:
        sys.exit(_run_cli(args, target, extensions))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args, target, extensions))

    run_gui(
        target,
        initial_lang=args.lang,
        initial_license=args.license,
        initial_extensions=extensions,
        initial_exclude_dev=not args.include_dev,
        initial_skip_empty=args.skip_empty,
        initial_check_year=args.check_year,
        initial_check_author=not args.no_check_author,
        initial_only_issues=args.only_issues,
    )


if __name__ == "__main__":
    main()