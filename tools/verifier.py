#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - Utility & Security Module: Checksum Verifier
Author / Autor: Kajotte Studio (https://github.com/Kajotte-studio)
License / Licencja: GNU General Public License v3.0 (GPLv3)

[PL] Weryfikator sum kontrolnych i integralności plików (offline + URL na żądanie):
     sprawdzanie sum SHA-256 / SHA-512 / BLAKE2b / SHA-1 / MD5, porównywanie
     plików lokalnych i kopii na nośnikach zewnętrznych (np. D:\\, E:\\),
     strumieniowe porównanie z dowolnym URL oraz manifesty katalogów (.json).
[EN] File checksum and integrity verifier (offline + on-demand URL):
     computes and verifies SHA-256 / SHA-512 / BLAKE2b / SHA-1 / MD5 hashes,
     compares local files and backups on external drives (e.g. D:\\, E:\\),
     streams any direct URL for comparison, and manages folder manifests (.json).

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
"""

import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess # nosec B404
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.error
import urllib.parse
import urllib.request


_SCRIPT_DIR = Path(__file__).resolve().parent
if (_SCRIPT_DIR.parent / "login.py").exists() or (_SCRIPT_DIR.parent / "data").exists():
    BASE_DIR = _SCRIPT_DIR.parent
else:
    BASE_DIR = _SCRIPT_DIR

DATA_DIR = BASE_DIR / "data"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME

# Stałe operacyjne / Operational constants
FILE_CHUNK_SIZE = 1024 * 1024       # 1 MB dla dysków lokalnych i pendrive'ów
URL_CHUNK_SIZE = 64 * 1024          # 64 KB dla strumieniowego pobierania URL
URL_TIMEOUT_SEC = 20
ALGORITHMS = ("sha256", "sha512", "blake2b", "sha1", "md5")
ALGO_LABELS = {
    "sha256": "SHA-256",
    "sha512": "SHA-512",
    "blake2b": "BLAKE2b",
    "sha1": "SHA-1",
    "md5": "MD5",
}
HEX_LENGTH_TO_ALGO = {
    32: "md5",
    40: "sha1",
    64: "sha256",
}
URL_LIMIT_OPTIONS = (
    ("64 MB", 64 * 1024 * 1024),
    ("256 MB", 256 * 1024 * 1024),
    ("1 GB", 1024 * 1024 * 1024),
    ("∞", None),
)
IGNORED_DIR_NAMES = {
    "system volume information",
    "$recycle.bin",
    ".spotlight-v100",
    ".fseventsd",
    ".trashes",
}
IGNORED_FILE_NAMES = {
    "thumbs.db",
    "desktop.ini",
    ".ds_store",
}
GITHUB_BLOB_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/]+)/blob/([^?#]+)(?:[?#].*)?$",
    re.IGNORECASE,
)
MANIFEST_FORMAT = "saks-checksum-manifest"
MANIFEST_VERSION = 1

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

# Słownik tłumaczeń interfejsu (PL / EN) / Interface translation dictionary (PL / EN)
UI_TEXTS = {
    "pl": {
        "title": f"{SHORT_NAME} {APP_VERSION} — Weryfikator sum kontrolnych",
        "subtitle": "Integralność plików, kopii na pendrive i dyskach zewnętrznych oraz porównanie z dowolnym URL",
        "btn_close": "Zamknij",
        "btn_cancel": "Anuluj",
        "btn_browse": "Wybierz...",
        "btn_folder": "Folder...",
        "btn_paste": "Wklej",
        "btn_clear": "Wyczyść",
        "btn_copy": "Kopiuj",
        "algo_label": "Algorytm:",
        "algo_note_sha256": "SHA-256 — standard kryptograficzny zalecany do weryfikacji bezpieczeństwa, kopii i instalatorów.",
        "algo_note_sha512": "SHA-512 — mocniejszy skrót 512-bitowy, często szybszy na systemach 64-bitowych.",
        "algo_note_blake2b": "BLAKE2b — nowoczesny, bardzo szybki algorytm kryptograficzny (512 bitów / 128 znaków).",
        "algo_note_sha1": "SHA-1 — przestarzały dla bezpieczeństwa; używaj wyłącznie do porównania ze starszymi sumami.",
        "algo_note_md5": "MD5 — nie zapewnia ochrony przed celową podmianą; nadaje się tylko do wykrywania błędów zapisu.",
        "tab_single": "Plik i suma",
        "tab_compare": "Porównaj pliki",
        "tab_url": "Plik vs URL",
        "tab_folder": "Folder i kopia",
        "sec_single_file": "1. Plik do sprawdzenia (dysk, pendrive, dysk zewnętrzny)",
        "sec_single_expected": "2. Oczekiwana suma kontrolna (opcjonalnie — możesz wkleić całą linię z SHA256SUMS)",
        "sec_single_result": "Wynik obliczeń",
        "lbl_file_info_empty": "Nie wybrano pliku.",
        "lbl_computed_hash": "Obliczona suma:",
        "lbl_expected_norm": "Rozpoznany wzorzec:",
        "lbl_detected_128": "Wykryto 128 znaków hex — może to być SHA-512 lub BLAKE2b (wybierz właściwy przycisk).",
        "btn_compute_verify": "Oblicz / weryfikuj",
        "btn_copy_hash": "Kopiuj sumę",
        "verdict_idle": "Wybierz plik i kliknij „Oblicz / weryfikuj”.",
        "verdict_computed": "Obliczono sumę kontrolną pliku.",
        "verdict_match": "ZGODNA — plik jest w 100% nienaruszony.",
        "verdict_mismatch": "NIEZGODNA — plik różni się od podanej sumy kontrolnej!",
        "warn_bad_expected": "Wklejony ciąg nie wygląda na poprawną sumę szesnastkową (MD5 / SHA-1 / SHA-256 / SHA-512 / BLAKE2b).",
        "sec_cmp_files": "Porównanie dwóch plików (np. oryginał na dysku C:\\ oraz kopia na D:\\ / E:\\)",
        "lbl_file_a": "Plik A (źródło):",
        "lbl_file_b": "Plik B (kopia):",
        "chk_norm_text": "Normalizuj końce linii (CRLF ↔ LF) i UTF-8 BOM — tylko dla plików tekstowych i kodu",
        "btn_compare_files": "Porównaj pliki",
        "verdict_same_bin": "IDENTYCZNE — oba pliki są zgodne bit w bit.",
        "verdict_same_norm": "IDENTYCZNE TEKSTOWO — różnią się wyłącznie końcami linii (CRLF/LF) lub BOM.",
        "verdict_diff_size": "RÓŻNE PLIKI — mają inny rozmiar w bajtach.",
        "verdict_diff_hash": "RÓŻNE PLIKI — mają różne sumy kontrolne.",
        "sec_url_inputs": "Porównanie pliku lokalnego z dowolnym adresem URL (HTTP / HTTPS)",
        "lbl_url_local": "Plik lokalny:",
        "lbl_url_remote": "Adres URL:",
        "lbl_url_limit": "Limit rozmiaru:",
        "url_hint": "Linki GitHub (…/blob/…) są automatycznie zamieniane na raw. Połączenie następuje wyłącznie po kliknięciu.",
        "btn_compare_url": "Pobierz strumieniowo i porównaj",
        "verdict_url_same": "ZGODNE — plik lokalny i zasób pod adresem URL są identyczne.",
        "verdict_url_same_norm": "ZGODNE TEKSTOWO — treść identyczna po normalizacji CRLF/LF lub BOM.",
        "verdict_url_diff": "RÓŻNE — plik lokalny różni się od zawartości pod adresem URL!",
        "warn_http_plain": "Uwaga: połączenie nieszyfrowane (HTTP) nie chroni danych przed modyfikacją w sieci.",
        "err_url_invalid": "Podaj poprawny adres zaczynający się od https:// lub http://.",
        "err_url_too_big": "Zasób przekracza wybrany limit rozmiaru pobierania ({limit}).",
        "err_url_incomplete": "Transfer został przerwany przed odebraniem całego pliku.",
        "url_converted_note": "Przekierowano link GitHub blob na adres surowy (raw).",
        "det_algo": "Algorytm",
        "det_mode_bin": "binarnie (bit w bit)",
        "det_mode_norm": "tekstowo (CRLF↔LF + BOM)",
        "det_file_a": "Plik A",
        "det_file_b": "Plik B",
        "det_local_file": "Plik lokalny",
        "det_remote_url": "Adres URL",
        "det_http_mime": "HTTP / MIME",
        "det_size": "Rozmiar",
        "det_hash": "Suma",
        "det_skipped_size": "— (pominięto: inny rozmiar)",
        "sec_folder_cmp": "Porównanie dwóch folderów lub weryfikacja manifestu .json",
        "lbl_folder_a": "Folder A (źródło):",
        "lbl_folder_b": "Folder B (kopia):",
        "chk_subfolders": "Uwzględnij podfoldery",
        "chk_skip_sys": "Pomijaj metadane OS (Thumbs.db, $RECYCLE.BIN itd.)",
        "btn_compare_folders": "Porównaj A z B",
        "btn_save_manifest": "Zapisz manifest z A…",
        "btn_verify_manifest": "Weryfikuj B z manifestu…",
        "btn_copy_report": "Kopiuj raport",
        "col_status": "Status",
        "col_path": "Ścieżka względna",
        "col_size": "Rozmiar",
        "col_detail": "Szczegóły",
        "st_ok": "OK",
        "st_changed": "ZMIENIONY",
        "st_missing": "BRAK",
        "st_extra": "NOWY",
        "st_error": "BŁĄD",
        "summary_folders": "OK: {ok}  •  Zmienione: {changed}  •  Brakuje: {missing}  •  Nowe: {extra}  •  Błędy: {err}",
        "detail_size_diff": "Inny rozmiar ({a} vs {b})",
        "detail_hash_diff": "Różna suma kontrolna",
        "detail_only_a": "Obecny tylko w źródle / manifeście",
        "detail_only_b": "Obecny tylko w folderze kopii",
        "detail_unreadable": "Nie można odczytać: {msg}",
        "dlg_save_manifest": "Zapisz manifest sum kontrolnych (.json)",
        "dlg_open_manifest": "Wybierz manifest sum kontrolnych (.json)",
        "msg_manifest_saved": "Zapisano manifest ({count} plików): {name}",
        "msg_manifest_invalid": f"Wybrany plik nie jest poprawnym manifestem {SHORT_NAME} {APP_VERSION}.",
        "msg_select_file": "Wybierz istniejący plik.",
        "msg_select_both_files": "Wybierz oba istniejące pliki.",
        "msg_select_both_folders": "Wybierz oba istniejące foldery.",
        "msg_select_folder_a": "Wybierz istniejący folder A (źródło).",
        "msg_select_folder_b": "Wybierz istniejący folder B (do sprawdzenia).",
        "status_ready": "Gotowy • Tryb offline (sieć tylko na żądanie w zakładce Plik vs URL)",
        "status_hashing": "Obliczanie sumy… {pct}",
        "status_downloading": "Pobieranie strumieniowe… {bytes}",
        "status_scanning": "Skanowanie plików… {done}/{total}",
        "status_cancelled": "Operacja przerwana przez użytkownika.",
        "status_copied": "Skopiowano do schowka.",
        "status_error": "Błąd: {msg}",
        "no_limit_label": "brak limitu",
        "lbl_size_modified": "{size} ({raw} B)  •  Zmodyfikowano: {mtime}",
    },
    "en": {
        "title": f"{SHORT_NAME} {APP_VERSION} — Checksum Verifier",
        "subtitle": "File integrity, USB & external drive backup verification, and direct URL comparison",
        "btn_close": "Close",
        "btn_cancel": "Cancel",
        "btn_browse": "Browse…",
        "btn_folder": "Folder…",
        "btn_paste": "Paste",
        "btn_clear": "Clear",
        "btn_copy": "Copy",
        "algo_label": "Algorithm:",
        "algo_note_sha256": "SHA-256 — recommended cryptographic standard for security checks, backups, and installers.",
        "algo_note_sha512": "SHA-512 — stronger 512-bit digest, often faster on 64-bit CPUs.",
        "algo_note_blake2b": "BLAKE2b — modern, very fast cryptographic hash (512 bits / 128 hex chars).",
        "algo_note_sha1": "SHA-1 — deprecated for security; use only when checking legacy checksums.",
        "algo_note_md5": "MD5 — not collision-resistant; use only to spot accidental corruption.",
        "tab_single": "File & Hash",
        "tab_compare": "Compare Files",
        "tab_url": "Local vs URL",
        "tab_folder": "Folder & Backup",
        "sec_single_file": "1. File to verify (local drive, USB stick, external disk)",
        "sec_single_expected": "2. Expected checksum (optional — full SHA256SUMS lines are supported)",
        "sec_single_result": "Result",
        "lbl_file_info_empty": "No file selected.",
        "lbl_computed_hash": "Computed hash:",
        "lbl_expected_norm": "Parsed expected:",
        "lbl_detected_128": "Detected 128 hex chars — could be SHA-512 or BLAKE2b (pick the matching button).",
        "btn_compute_verify": "Compute / Verify",
        "btn_copy_hash": "Copy Hash",
        "verdict_idle": "Select a file and click “Compute / Verify”.",
        "verdict_computed": "File checksum computed.",
        "verdict_match": "MATCH — file is 100% intact.",
        "verdict_mismatch": "MISMATCH — file does not match the expected checksum!",
        "warn_bad_expected": "Input does not look like a valid hex digest (MD5 / SHA-1 / SHA-256 / SHA-512 / BLAKE2b).",
        "sec_cmp_files": "Compare two files (e.g., original on C:\\ vs copy on D:\\ / E:\\)",
        "lbl_file_a": "File A (source):",
        "lbl_file_b": "File B (copy):",
        "chk_norm_text": "Normalize line endings (CRLF ↔ LF) and UTF-8 BOM — text & code files only",
        "btn_compare_files": "Compare Files",
        "verdict_same_bin": "IDENTICAL — both files match bit for bit.",
        "verdict_same_norm": "TEXT MATCH — files differ only in line endings (CRLF/LF) or BOM.",
        "verdict_diff_size": "DIFFERENT FILES — byte sizes do not match.",
        "verdict_diff_hash": "DIFFERENT FILES — checksums do not match.",
        "sec_url_inputs": "Compare a local file against any direct URL (HTTP / HTTPS)",
        "lbl_url_local": "Local file:",
        "lbl_url_remote": "Remote URL:",
        "lbl_url_limit": "Size limit:",
        "url_hint": "GitHub links (…/blob/…) are converted to raw automatically. Network is accessed only on click.",
        "btn_compare_url": "Stream & Compare",
        "verdict_url_same": "MATCH — local file and remote URL content are identical.",
        "verdict_url_same_norm": "TEXT MATCH — identical after CRLF/LF or BOM normalization.",
        "verdict_url_diff": "MISMATCH — local file differs from remote URL content!",
        "warn_http_plain": "Note: unencrypted HTTP does not protect against in-transit tampering.",
        "err_url_invalid": "Enter a valid URL starting with https:// or http://.",
        "err_url_too_big": "Remote file exceeds the selected download limit ({limit}).",
        "err_url_incomplete": "Transfer ended prematurely before receiving the full file.",
        "url_converted_note": "Converted GitHub blob URL to raw content URL.",
        "det_algo": "Algorithm",
        "det_mode_bin": "binary (bit-for-bit)",
        "det_mode_norm": "text (CRLF↔LF + BOM)",
        "det_file_a": "File A",
        "det_file_b": "File B",
        "det_local_file": "Local file",
        "det_remote_url": "Remote URL",
        "det_http_mime": "HTTP / MIME",
        "det_size": "Size",
        "det_hash": "Hash",
        "det_skipped_size": "— (skipped: size mismatch)",
        "sec_folder_cmp": "Compare two folders or verify a .json manifest",
        "lbl_folder_a": "Folder A (source):",
        "lbl_folder_b": "Folder B (backup):",
        "chk_subfolders": "Include subfolders",
        "chk_skip_sys": "Skip OS metadata (Thumbs.db, $RECYCLE.BIN, etc.)",
        "btn_compare_folders": "Compare A vs B",
        "btn_save_manifest": "Save Manifest from A…",
        "btn_verify_manifest": "Verify B from Manifest…",
        "btn_copy_report": "Copy Report",
        "col_status": "Status",
        "col_path": "Relative Path",
        "col_size": "Size",
        "col_detail": "Details",
        "st_ok": "OK",
        "st_changed": "CHANGED",
        "st_missing": "MISSING",
        "st_extra": "NEW",
        "st_error": "ERROR",
        "summary_folders": "OK: {ok}  •  Changed: {changed}  •  Missing: {missing}  •  New: {extra}  •  Errors: {err}",
        "detail_size_diff": "Size mismatch ({a} vs {b})",
        "detail_hash_diff": "Checksum mismatch",
        "detail_only_a": "Present only in source / manifest",
        "detail_only_b": "Present only in backup folder",
        "detail_unreadable": "Cannot read: {msg}",
        "dlg_save_manifest": "Save Checksum Manifest (.json)",
        "dlg_open_manifest": "Open Checksum Manifest (.json)",
        "msg_manifest_saved": "Manifest saved ({count} files): {name}",
        "msg_manifest_invalid": f"Selected file is not a valid {SHORT_NAME} {APP_VERSION} manifest.",
        "msg_select_file": "Please select an existing file.",
        "msg_select_both_files": "Please select both existing files.",
        "msg_select_both_folders": "Please select both existing folders.",
        "msg_select_folder_a": "Please select an existing Folder A (source).",
        "msg_select_folder_b": "Please select an existing Folder B (to verify).",
        "status_ready": "Ready • Offline mode (network only on demand in Local vs URL)",
        "status_hashing": "Hashing… {pct}",
        "status_downloading": "Streaming URL… {bytes}",
        "status_scanning": "Scanning files… {done}/{total}",
        "status_cancelled": "Operation cancelled by user.",
        "status_copied": "Copied to clipboard.",
        "status_error": "Error: {msg}",
        "no_limit_label": "no limit",
        "lbl_size_modified": "{size} ({raw} B)  •  Modified: {mtime}",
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

    temp_root = None
    if parent is None:
        temp_root = tk.Tk()
        temp_root.withdraw()

    try:
        launch_login = messagebox.askyesno(
            f"{SHORT_NAME} {APP_VERSION} — Login",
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
                    f"{SHORT_NAME} {APP_VERSION} — Login",
                    "Nie znaleziono pliku login.py.\nlogin.py file not found.",
                    parent=parent or temp_root,
                )
    finally:
        if temp_root is not None:
            temp_root.destroy()

    return False


def _format_bytes(size: int) -> str:
    """[PL] Formatuje rozmiar pliku do czytelnej postaci. / [EN] Formats byte count into human-readable units."""
    val = float(max(0, size))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(val)} B"
            return f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{size} B"


def _extract_hex_hash(raw_text: str) -> str:
    """
    [PL] Wyciąga ciąg szesnastkowy z pola wzorca (obsługuje też linie SHA256SUMS i OpenSSL).
    [EN] Extracts a valid hex digest from raw input (supports SHA256SUMS and OpenSSL output).
    """
    cleaned = raw_text.strip()
    if not cleaned:
        return ""

    tokens = re.findall(r"\b[0-9a-fA-F]{32,128}\b", cleaned)
    for token in tokens:
        if len(token) in (32, 40, 64, 128):
            return token.lower()

    compact = re.sub(r"\s+", "", cleaned)
    if re.fullmatch(r"[0-9a-fA-F]+", compact) and len(compact) in (32, 40, 64, 128):
        return compact.lower()

    return ""


def _normalize_url(raw_url: str) -> tuple[str, bool, str]:
    """
    [PL] Waliduje adres URL (tylko http/https) i konwertuje linki GitHub blob na raw.
         Zwraca (docelowy_url, czy_przekonwertowano, schemat).
    [EN] Validates URL (http/https only) and converts GitHub blob links to raw.
         Returns (target_url, was_converted, scheme).
    """
    url = raw_url.strip()
    parsed = urllib.parse.urlsplit(url)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("INVALID_URL")

    match = GITHUB_BLOB_RE.match(url)
    if match:
        owner, repo, rest = match.groups()
        raw_target = f"https://raw.githubusercontent.com/{owner}/{repo}/{rest}"
        return raw_target, True, "https"

    return url, False, scheme


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """[PL] Blokuje przekierowania poza schematy http/https. / [EN] Blocks redirects outside http/https schemes."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urllib.parse.urlsplit(newurl)
        if parts.scheme.lower() not in ("http", "https"):
            raise urllib.error.URLError(f"Blocked redirect scheme: {parts.scheme}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _StreamNormalizer:
    """
    [PL] Normalizuje UTF-8 BOM (na początku) oraz końce linii CRLF/CR -> LF na granicach porcji.
    [EN] Normalizes UTF-8 BOM (at start) and CRLF/CR -> LF line endings across chunk boundaries.
    """

    def __init__(self, hasher):
        self.hasher = hasher
        self._bom_buf: bytes | None = b""
        self._carry_cr = False

    def feed(self, chunk: bytes) -> None:
        if not chunk:
            return
        if self._bom_buf is not None:
            combined = self._bom_buf + chunk
            if len(combined) < 3:
                self._bom_buf = combined
                return
            chunk = combined[3:] if combined.startswith(b"\xef\xbb\xbf") else combined
            self._bom_buf = None
        if not chunk:
            return
        if self._carry_cr:
            self._carry_cr = False
            if not chunk.startswith(b"\n"):
                self.hasher.update(b"\n")
        if chunk.endswith(b"\r"):
            self._carry_cr = True
            chunk = chunk[:-1]
        chunk = chunk.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        if chunk:
            self.hasher.update(chunk)

    def finish(self) -> None:
        if self._bom_buf is not None:
            data = self._bom_buf[3:] if self._bom_buf.startswith(b"\xef\xbb\xbf") else self._bom_buf
            self._bom_buf = None
            if data:
                self.feed(data)
        if self._carry_cr:
            self._carry_cr = False
            self.hasher.update(b"\n")


class _CancelledError(Exception):
    """[PL] Wewnętrzny sygnał przerwania zadania przez użytkownika. / [EN] Internal cancellation sentinel."""


def _hash_file(path: Path, algo: str, normalize: bool = False,
               cancel_event: threading.Event | None = None,
               progress_cb=None) -> tuple[str, int]:
    """
    [PL] Strumieniowo liczy sumę kontrolną pliku lokalnego.
    [EN] Streams a local file and computes its checksum.
    """
    total_size = path.stat().st_size
    hasher = hashlib.new(algo)
    normalizer = _StreamNormalizer(hasher) if normalize else None
    read_bytes = 0

    with path.open("rb") as handle:
        while True:
            if cancel_event is not None and cancel_event.is_set():
                raise _CancelledError()
            chunk = handle.read(FILE_CHUNK_SIZE)
            if not chunk:
                break
            if normalizer is not None:
                normalizer.feed(chunk)
            else:
                hasher.update(chunk)
            read_bytes += len(chunk)
            if progress_cb is not None:
                progress_cb(read_bytes, total_size)

    if normalizer is not None:
        normalizer.finish()

    return hasher.hexdigest(), total_size


def _hash_url(url: str, algo: str, max_bytes: int | None, normalize: bool = False,
              cancel_event: threading.Event | None = None,
              progress_cb=None) -> dict:
    """
    [PL] Strumieniowo pobiera zasób HTTP/HTTPS i liczy sumę wyłącznie w pamięci RAM.
    [EN] Streams an HTTP/HTTPS resource and computes its checksum strictly in memory.
    """
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SAKS-Beta-ChecksumVerifier/1.0",
            "Accept-Encoding": "identity",
        },
        method="GET",
    )

    hasher = hashlib.new(algo)
    normalizer = _StreamNormalizer(hasher) if normalize else None
    total_read = 0

    with opener.open(req, timeout=URL_TIMEOUT_SEC) as resp:
        final_url = resp.geturl()
        status_code = getattr(resp, "status", 200)
        content_type = resp.headers.get("Content-Type", "—")
        cl_raw = resp.headers.get("Content-Length")
        content_length = int(cl_raw) if (cl_raw and cl_raw.isdigit()) else None

        if max_bytes is not None and content_length is not None and content_length > max_bytes:
            raise ValueError("LIMIT_EXCEEDED")

        while True:
            if cancel_event is not None and cancel_event.is_set():
                raise _CancelledError()
            chunk = resp.read(URL_CHUNK_SIZE)
            if not chunk:
                break
            total_read += len(chunk)
            if max_bytes is not None and total_read > max_bytes:
                raise ValueError("LIMIT_EXCEEDED")
            if normalizer is not None:
                normalizer.feed(chunk)
            else:
                hasher.update(chunk)
            if progress_cb is not None:
                progress_cb(total_read, content_length)

        if content_length is not None and total_read < content_length:
            raise http.client.IncompleteRead(b"", content_length - total_read)

    if normalizer is not None:
        normalizer.finish()

    return {
        "hash": hasher.hexdigest(),
        "bytes": total_read,
        "status": status_code,
        "final_url": final_url,
        "content_type": content_type,
    }


def _collect_folder_files(root_dir: Path, include_subfolders: bool, skip_system: bool,
                          exclude_resolved: Path | None = None,
                          cancel_event: threading.Event | None = None) -> tuple[dict[str, Path], list[tuple[str, str]]]:
    """
    [PL] Buduje mapę ścieżka_względna_posix -> Path dla wskazanego folderu.
    [EN] Builds a relative POSIX path -> Path map for the given folder.
    """
    files_map: dict[str, Path] = {}
    errors: list[tuple[str, str]] = []
    root_resolved = root_dir.resolve()

    def _on_walk_error(err: OSError) -> None:
        errors.append((str(getattr(err, "filename", root_dir)), str(err)))

    for current_root, dir_names, file_names in os.walk(root_dir, onerror=_on_walk_error):
        if cancel_event is not None and cancel_event.is_set():
            raise _CancelledError()

        if skip_system:
            dir_names[:] = [d for d in dir_names if d.lower() not in IGNORED_DIR_NAMES]
        if not include_subfolders:
            dir_names[:] = []

        dir_names.sort(key=str.lower)
        file_names.sort(key=str.lower)

        current_path = Path(current_root)
        for fname in file_names:
            if cancel_event is not None and cancel_event.is_set():
                raise _CancelledError()
            if skip_system and fname.lower() in IGNORED_FILE_NAMES:
                continue

            full_path = current_path / fname
            try:
                resolved = full_path.resolve()
                if exclude_resolved is not None and resolved == exclude_resolved:
                    continue
                if not full_path.is_file():
                    continue
                rel = resolved.relative_to(root_resolved).as_posix()
                files_map[rel] = full_path
            except (OSError, ValueError) as err:
                errors.append((fname, str(err)))

    return files_map, errors


class ChecksumVerifierApp:
    """
    [PL] Główne okno modułu Weryfikator sum kontrolnych w SAKS Beta.
    [EN] Main window class for the Checksum Verifier module in SAKS Beta.
    """

    def __init__(self, root: tk.Tk | tk.Toplevel, lang: str = "pl"):
        """[PL] Inicjalizuje stan aplikacji i buduje interfejs. / [EN] Initializes state and builds UI."""
        self.root = root
        self.lang = lang if lang in UI_TEXTS else "pl"

        self.algo = "sha256"
        self.active_tab = "single"
        self.url_limit_idx = 1  # Domyślnie 256 MB / Default 256 MB
        self.cancel_event = threading.Event()
        self._busy = False
        self._report_lines: list[str] = []
        self._last_verdict_state = ("idle", "verdict_idle")
        self._last_cmp_payload = None
        self._last_url_payload = None
        self._last_folder_summary = None

        # Zmienne kontrolek / Control variables
        self.var_status = tk.StringVar(value="")
        self.var_progress = tk.DoubleVar(value=0.0)

        self.var_single_file = tk.StringVar(value="")
        self.var_single_info = tk.StringVar(value="")
        self.var_single_expected = tk.StringVar(value="")
        self.var_single_parsed = tk.StringVar(value="")
        self.var_single_hash = tk.StringVar(value="")

        self.var_cmp_a = tk.StringVar(value="")
        self.var_cmp_b = tk.StringVar(value="")
        self.var_cmp_norm = tk.BooleanVar(value=False)

        self.var_url_local = tk.StringVar(value="")
        self.var_url_remote = tk.StringVar(value="")
        self.var_url_norm = tk.BooleanVar(value=True)

        self.var_folder_a = tk.StringVar(value="")
        self.var_folder_b = tk.StringVar(value="")
        self.var_subfolders = tk.BooleanVar(value=True)
        self.var_skip_sys = tk.BooleanVar(value=True)
        self.var_folder_summary = tk.StringVar(value="")

        self.algo_buttons: dict[str, tk.Button] = {}
        self.tab_buttons: dict[str, tuple[tk.Button, str]] = {}
        self.limit_buttons: list[tk.Button] = []
        self.action_buttons: list[tk.Button] = []

        self._configure_styles()
        self._configure_window()
        self._build_ui()
        self._update_algo_ui()
        self._switch_tab("single")
        self._set_status(self._t("status_ready"), FG_MUTED)

    def _t(self, key: str) -> str:
        """[PL] Zwraca tłumaczenie dla bieżącego języka. / [EN] Returns localized string."""
        return UI_TEXTS[self.lang][key]

    def _ui(self, callback, *args) -> None:
        """[PL] Bezpiecznie wywołuje aktualizację GUI z wątku roboczego. / [EN] Thread-safe UI callback dispatch."""
        try:
            if self.root.winfo_exists():
                self.root.after(0, lambda: self._safe_call(callback, *args))
        except tk.TclError:
            pass

    def _safe_call(self, callback, *args) -> None:
        try:
            if self.root.winfo_exists():
                callback(*args)
        except tk.TclError:
            pass

    def _configure_styles(self) -> None:
        """[PL] Konfiguruje ciemne style ttk (Obsidian Slate). / [EN] Configures dark ttk styles."""
        style = ttk.Style(self.root)
        try:
            if style.theme_use() != "clam":
                style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Checksum.Horizontal.TProgressbar",
            troughcolor=BG_PANEL,
            background=ACCENT,
            bordercolor=BORDER_COLOR,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=8,
        )
        for orientation in ("Vertical", "Horizontal"):
            name = f"Checksum.{orientation}.TScrollbar"
            style.configure(
                name,
                gripcount=0,
                background=BTN_NEUTRAL,
                darkcolor=BG_CARD,
                lightcolor=BG_CARD,
                troughcolor=BG_PANEL,
                bordercolor=BORDER_COLOR,
                arrowcolor=FG_MUTED,
            )
            style.map(
                name,
                background=[("active", ACCENT), ("pressed", ACCENT)],
                arrowcolor=[("active", BG_MAIN)],
            )

        style.configure(
            "Checksum.Treeview",
            background=BG_PANEL,
            fieldbackground=BG_PANEL,
            foreground=FG_TEXT,
            bordercolor=BORDER_COLOR,
            rowheight=24,
            font=("Consolas", 8),
        )
        style.configure(
            "Checksum.Treeview.Heading",
            background=BTN_NEUTRAL,
            foreground=FG_TEXT,
            bordercolor=BORDER_COLOR,
            relief="flat",
            font=("Segoe UI", 8, "bold"),
        )
        style.map(
            "Checksum.Treeview",
            background=[("selected", "#1e3a5f")],
            foreground=[("selected", "#ffffff")],
        )
        style.map(
            "Checksum.Treeview.Heading",
            background=[("active", BTN_NEUTRAL_HOVER)],
        )

    def _configure_window(self) -> None:
        """[PL] Konfiguruje geometrię i zdarzenia zamykania okna. / [EN] Configures window geometry and close handler."""
        self.root.title(self._t("title"))
        self.root.configure(bg=BG_MAIN)
        self.root.geometry("980x680")
        self.root.minsize(860, 580)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Escape>", lambda _e: self._on_close())

    def _on_close(self) -> None:
        """[PL] Sygnalizuje przerwanie ewentualnych wątków i zamyka okno. / [EN] Cancels active worker threads and closes window."""
        self.cancel_event.set()
        self.root.destroy()

    def _build_ui(self) -> None:
        """[PL] Tworzy nagłówek, pasek algorytmów, stopkę statusu i zakładki. / [EN] Builds header, algorithm bar, status footer, and tabs."""
        # Nagłówek / Header
        header = tk.Frame(self.root, bg=BG_MAIN)
        header.pack(side="top", fill="x", padx=20, pady=(14, 10))

        title_box = tk.Frame(header, bg=BG_MAIN)
        title_box.pack(side="left", fill="x", expand=True)

        self.lbl_title = tk.Label(
            title_box, text=self._t("title"), font=("Segoe UI", 14, "bold"),
            fg=ACCENT, bg=BG_MAIN, anchor="w",
        )
        self.lbl_title.pack(fill="x")

        self.lbl_subtitle = tk.Label(
            title_box, text=self._t("subtitle"), font=("Segoe UI", 9),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w",
        )
        self.lbl_subtitle.pack(fill="x", pady=(1, 0))

        hdr_controls = tk.Frame(header, bg=BG_MAIN)
        hdr_controls.pack(side="right")

        self.btn_lang = tk.Button(
            hdr_controls, text="EN" if self.lang == "pl" else "PL",
            font=("Segoe UI", 9, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=ACCENT, activeforeground=BG_MAIN,
            relief="flat", padx=10, pady=4, cursor="hand2",
            command=self._toggle_language,
        )
        self.btn_lang.pack(side="left", padx=(0, 8))

        self.btn_close = tk.Button(
            hdr_controls, text=self._t("btn_close"),
            font=("Segoe UI", 9, "bold"), fg="#ffffff", bg=BTN_RED,
            activebackground="#b91c1c", activeforeground="#ffffff",
            relief="flat", padx=12, pady=4, cursor="hand2",
            command=self._on_close,
        )
        self.btn_close.pack(side="left")

        # Pasek wyboru algorytmu + krótka uwaga edukacyjna / Algorithm bar + educational note
        algo_card = tk.Frame(
            self.root, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        algo_card.pack(side="top", fill="x", padx=20, pady=(0, 8))

        algo_row = tk.Frame(algo_card, bg=BG_CARD)
        algo_row.pack(fill="x", padx=12, pady=(8, 4))

        self.lbl_algo = tk.Label(
            algo_row, text=self._t("algo_label"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_algo.pack(side="left", padx=(0, 8))

        for algo_id in ALGORITHMS:
            btn = tk.Button(
                algo_row, text=ALGO_LABELS[algo_id], font=("Consolas", 8, "bold"),
                relief="flat", padx=10, pady=3, cursor="hand2",
                command=lambda a=algo_id: self._set_algo(a),
            )
            btn.pack(side="left", padx=2)
            self.algo_buttons[algo_id] = btn

        self.lbl_algo_note = tk.Label(
            algo_card, text="", font=("Segoe UI", 8), fg=FG_MUTED,
            bg=BG_CARD, anchor="w",
        )
        self.lbl_algo_note.pack(fill="x", padx=12, pady=(0, 8))

        # Pasek zakładek / Tab switcher bar
        tab_bar = tk.Frame(self.root, bg=BG_MAIN)
        tab_bar.pack(side="top", fill="x", padx=20, pady=(0, 8))

        for idx, (tid, key) in enumerate((
            ("single", "tab_single"),
            ("compare", "tab_compare"),
            ("url", "tab_url"),
            ("folder", "tab_folder"),
        )):
            btn = tk.Button(
                tab_bar, text=self._t(key), font=("Segoe UI", 9, "bold"),
                relief="flat", padx=10, pady=6, cursor="hand2",
                command=lambda t=tid: self._switch_tab(t),
            )
            btn.pack(side="left", fill="x", expand=True, padx=(0 if idx == 0 else 4, 0))
            self.tab_buttons[tid] = (btn, key)

        # Pasek postępu i stopka statusu — pakowane PRZED tab_container, żeby nigdy się nie spłaszczały!
        footer = tk.Frame(self.root, bg=BG_MAIN)
        footer.pack(side="bottom", fill="x", padx=20, pady=(0, 14))

        self.progress_bar = ttk.Progressbar(
            footer, orient="horizontal", mode="determinate",
            variable=self.var_progress, maximum=100.0,
            style="Checksum.Horizontal.TProgressbar",
        )
        self.progress_bar.pack(fill="x", pady=(0, 6))

        status_row = tk.Frame(footer, bg=BG_MAIN)
        status_row.pack(fill="x")

        self.btn_cancel = tk.Button(
            status_row, text=self._t("btn_cancel"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BTN_NEUTRAL, disabledforeground="#64748b",
            activebackground="#b91c1c", activeforeground="#ffffff",
            relief="flat", width=10, padx=10, pady=5,
            state="disabled", cursor="arrow", command=self._cancel_task,
        )
        self.btn_cancel.pack(side="right", padx=(10, 0))

        self.lbl_status = tk.Label(
            status_row, textvariable=self.var_status, font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_MAIN, anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        # Kontener zakładek / Tab container
        self.tab_container = tk.Frame(
            self.root, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        self.tab_container.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        self._build_single_tab()
        self._build_compare_tab()
        self._build_url_tab()
        self._build_folder_tab()

    def _make_path_row(self, parent, label_key: str, var: tk.StringVar,
                       is_folder: bool = False, extra_cb=None) -> tuple[tk.Label, tk.Button]:
        """[PL] Buduje wiersz wyboru pliku lub folderu. / [EN] Creates a file/folder picker row."""
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x", padx=14, pady=4)

        lbl = tk.Label(
            row, text=self._t(label_key), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD, width=16, anchor="w",
        )
        lbl.pack(side="left")

        entry = tk.Entry(
            row, textvariable=var, font=("Consolas", 9),
            fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT,
            highlightbackground=BORDER_COLOR, highlightthickness=1, relief="flat",
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=4)

        def _pick():
            if is_folder:
                chosen = filedialog.askdirectory(parent=self.root)
            else:
                chosen = filedialog.askopenfilename(parent=self.root)
            if chosen:
                var.set(chosen)
                if extra_cb is not None:
                    extra_cb(chosen)

        btn = tk.Button(
            row, text=self._t("btn_folder" if is_folder else "btn_browse"),
            font=("Segoe UI", 8, "bold"), fg=FG_TEXT, bg=BTN_NEUTRAL,
            activebackground=BTN_NEUTRAL_HOVER, activeforeground=FG_TEXT,
            relief="flat", padx=10, pady=4, cursor="hand2", command=_pick,
        )
        btn.pack(side="right")
        return lbl, btn

    def _build_single_tab(self) -> None:
        """[PL] Zakładka 1: Plik i suma kontrolna. / [EN] Tab 1: File & Hash."""
        self.frame_single = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_s1 = tk.Label(
            self.frame_single, text=self._t("sec_single_file"),
            font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_s1.pack(fill="x", padx=14, pady=(14, 4))

        self.single_file_row_lbl, self.single_file_btn = self._make_path_row(
            self.frame_single, "lbl_url_local", self.var_single_file,
            is_folder=False, extra_cb=self._update_single_file_info,
        )

        self.var_single_info.set(self._t("lbl_file_info_empty"))
        self.lbl_single_info = tk.Label(
            self.frame_single, textvariable=self.var_single_info,
            font=("Consolas", 8), fg=FG_MUTED, bg=BG_CARD, anchor="w",
        )
        self.lbl_single_info.pack(fill="x", padx=14, pady=(2, 10))

        tk.Frame(self.frame_single, bg=BORDER_COLOR, height=1).pack(fill="x", padx=14, pady=4)

        self.lbl_sec_s2 = tk.Label(
            self.frame_single, text=self._t("sec_single_expected"),
            font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_s2.pack(fill="x", padx=14, pady=(10, 4))

        exp_row = tk.Frame(self.frame_single, bg=BG_CARD)
        exp_row.pack(fill="x", padx=14, pady=4)

        self.ent_expected = tk.Entry(
            exp_row, textvariable=self.var_single_expected, font=("Consolas", 9),
            fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT,
            highlightbackground=BORDER_COLOR, highlightthickness=1, relief="flat",
        )
        self.ent_expected.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=4)
        self.var_single_expected.trace_add("write", lambda *_: self._on_expected_change())

        self.btn_paste_exp = tk.Button(
            exp_row, text=self._t("btn_paste"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            relief="flat", padx=10, pady=4, cursor="hand2", command=self._paste_expected,
        )
        self.btn_paste_exp.pack(side="left", padx=(0, 4))

        self.btn_clear_exp = tk.Button(
            exp_row, text=self._t("btn_clear"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            relief="flat", padx=10, pady=4, cursor="hand2",
            command=lambda: self.var_single_expected.set(""),
        )
        self.btn_clear_exp.pack(side="left")

        self.lbl_single_parsed = tk.Label(
            self.frame_single, textvariable=self.var_single_parsed,
            font=("Consolas", 8), fg=FG_MUTED, bg=BG_CARD, anchor="w",
        )
        self.lbl_single_parsed.pack(fill="x", padx=14, pady=(2, 8))

        act_row = tk.Frame(self.frame_single, bg=BG_CARD)
        act_row.pack(fill="x", padx=14, pady=(4, 10))

        self.btn_compute_verify = tk.Button(
            act_row, text=self._t("btn_compute_verify"), font=("Segoe UI", 9, "bold"),
            fg=BG_MAIN, bg=ACCENT, activebackground="#7dd3fc", activeforeground=BG_MAIN,
            relief="flat", padx=16, pady=6, cursor="hand2", command=self._run_single_hash,
        )
        self.btn_compute_verify.pack(side="left", padx=(0, 8))
        self.action_buttons.append(self.btn_compute_verify)

        self.btn_copy_hash = tk.Button(
            act_row, text=self._t("btn_copy_hash"), font=("Segoe UI", 9, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=14, pady=6, cursor="hand2",
            command=lambda: self._copy_text(self.var_single_hash.get()),
        )
        self.btn_copy_hash.pack(side="left")

        # Karta wyniku / Result card
        self.lbl_sec_s3 = tk.Label(
            self.frame_single, text=self._t("sec_single_result"),
            font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_s3.pack(fill="x", padx=14, pady=(6, 4))

        res_card = tk.Frame(
            self.frame_single, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        res_card.pack(fill="x", padx=14, pady=(0, 12))

        self.lbl_single_verdict = tk.Label(
            res_card, text=self._t("verdict_idle"), font=("Segoe UI", 10, "bold"),
            fg=FG_MUTED, bg=BG_PANEL, anchor="w", padx=12, pady=10,
        )
        self.lbl_single_verdict.pack(fill="x")

        tk.Frame(res_card, bg=BORDER_COLOR, height=1).pack(fill="x", padx=12)

        hash_row = tk.Frame(res_card, bg=BG_PANEL)
        hash_row.pack(fill="x", padx=12, pady=(8, 10))

        self.lbl_computed_k = tk.Label(
            hash_row, text=self._t("lbl_computed_hash"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_PANEL,
        )
        self.lbl_computed_k.pack(side="left", padx=(0, 8))

        self.ent_single_hash = tk.Entry(
            hash_row, textvariable=self.var_single_hash, font=("Consolas", 9, "bold"),
            fg=ACCENT, bg=BG_PANEL, readonlybackground=BG_PANEL,
            relief="flat", state="readonly",
        )
        self.ent_single_hash.pack(side="left", fill="x", expand=True)

    def _build_compare_tab(self) -> None:
        """[PL] Zakładka 2: Porównywanie dwóch plików (dysk / pendrive). / [EN] Tab 2: Compare two files."""
        self.frame_compare = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_cmp = tk.Label(
            self.frame_compare, text=self._t("sec_cmp_files"),
            font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_cmp.pack(fill="x", padx=14, pady=(14, 6))

        self.cmp_a_lbl, self.cmp_a_btn = self._make_path_row(
            self.frame_compare, "lbl_file_a", self.var_cmp_a, is_folder=False,
        )
        self.cmp_b_lbl, self.cmp_b_btn = self._make_path_row(
            self.frame_compare, "lbl_file_b", self.var_cmp_b, is_folder=False,
        )

        self.chk_cmp_norm = tk.Checkbutton(
            self.frame_compare, text=self._t("chk_norm_text"),
            variable=self.var_cmp_norm, font=("Segoe UI", 8),
            fg=FG_TEXT, bg=BG_CARD, selectcolor=BG_PANEL,
            activebackground=BG_CARD, activeforeground=FG_TEXT, cursor="hand2",
        )
        self.chk_cmp_norm.pack(anchor="w", padx=14, pady=(8, 10))

        self.btn_compare_files = tk.Button(
            self.frame_compare, text=self._t("btn_compare_files"),
            font=("Segoe UI", 9, "bold"), fg=BG_MAIN, bg=ACCENT,
            activebackground="#7dd3fc", activeforeground=BG_MAIN,
            relief="flat", padx=16, pady=6, cursor="hand2",
            command=self._run_compare_files,
        )
        self.btn_compare_files.pack(anchor="w", padx=14, pady=(0, 12))
        self.action_buttons.append(self.btn_compare_files)

        cmp_card = tk.Frame(
            self.frame_compare, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        cmp_card.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self.lbl_cmp_verdict = tk.Label(
            cmp_card, text="—", font=("Segoe UI", 11, "bold"),
            fg=FG_MUTED, bg=BG_PANEL, anchor="w", padx=14, pady=12,
        )
        self.lbl_cmp_verdict.pack(fill="x")

        tk.Frame(cmp_card, bg=BORDER_COLOR, height=1).pack(fill="x", padx=14)

        self.txt_cmp_details = tk.Text(
            cmp_card, font=("Consolas", 9), fg=FG_TEXT, bg=BG_PANEL,
            relief="flat", padx=14, pady=10, height=6, state="disabled",
            wrap="word",
        )
        self.txt_cmp_details.pack(fill="both", expand=True)

    def _build_url_tab(self) -> None:
        """[PL] Zakładka 3: Plik lokalny vs dowolny URL. / [EN] Tab 3: Local file vs any direct URL."""
        self.frame_url = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_url = tk.Label(
            self.frame_url, text=self._t("sec_url_inputs"),
            font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_url.pack(fill="x", padx=14, pady=(14, 6))

        self.url_local_lbl, self.url_local_btn = self._make_path_row(
            self.frame_url, "lbl_url_local", self.var_url_local, is_folder=False,
        )

        url_row = tk.Frame(self.frame_url, bg=BG_CARD)
        url_row.pack(fill="x", padx=14, pady=4)

        self.lbl_url_remote = tk.Label(
            url_row, text=self._t("lbl_url_remote"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD, width=16, anchor="w",
        )
        self.lbl_url_remote.pack(side="left")

        self.ent_url = tk.Entry(
            url_row, textvariable=self.var_url_remote, font=("Consolas", 9),
            fg=FG_TEXT, bg=BG_INPUT, insertbackground=ACCENT,
            highlightbackground=BORDER_COLOR, highlightthickness=1, relief="flat",
        )
        self.ent_url.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=4)

        self.btn_url_paste = tk.Button(
            url_row, text=self._t("btn_paste"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            relief="flat", padx=10, pady=4, cursor="hand2", command=self._paste_url,
        )
        self.btn_url_paste.pack(side="right")

        opts_row = tk.Frame(self.frame_url, bg=BG_CARD)
        opts_row.pack(fill="x", padx=14, pady=(6, 4))

        self.chk_url_norm = tk.Checkbutton(
            opts_row, text=self._t("chk_norm_text"),
            variable=self.var_url_norm, font=("Segoe UI", 8),
            fg=FG_TEXT, bg=BG_CARD, selectcolor=BG_PANEL,
            activebackground=BG_CARD, activeforeground=FG_TEXT, cursor="hand2",
        )
        self.chk_url_norm.pack(side="left")

        lim_box = tk.Frame(opts_row, bg=BG_CARD)
        lim_box.pack(side="right")

        self.lbl_url_limit = tk.Label(
            lim_box, text=self._t("lbl_url_limit"), font=("Segoe UI", 8, "bold"),
            fg=FG_MUTED, bg=BG_CARD,
        )
        self.lbl_url_limit.pack(side="left", padx=(0, 6))

        for idx, (label, _val) in enumerate(URL_LIMIT_OPTIONS):
            b = tk.Button(
                lim_box, text=label, font=("Consolas", 8, "bold"),
                relief="flat", padx=6, pady=2, cursor="hand2",
                command=lambda i=idx: self._set_url_limit(i),
            )
            b.pack(side="left", padx=1)
            self.limit_buttons.append(b)
        self._update_limit_buttons()

        self.lbl_url_hint = tk.Label(
            self.frame_url, text=self._t("url_hint"), font=("Segoe UI", 8),
            fg=FG_MUTED, bg=BG_CARD, anchor="w",
        )
        self.lbl_url_hint.pack(fill="x", padx=14, pady=(2, 8))

        self.btn_compare_url = tk.Button(
            self.frame_url, text=self._t("btn_compare_url"),
            font=("Segoe UI", 9, "bold"), fg=BG_MAIN, bg=ACCENT,
            activebackground="#7dd3fc", activeforeground=BG_MAIN,
            relief="flat", padx=16, pady=6, cursor="hand2",
            command=self._run_compare_url,
        )
        self.btn_compare_url.pack(anchor="w", padx=14, pady=(0, 12))
        self.action_buttons.append(self.btn_compare_url)

        url_card = tk.Frame(
            self.frame_url, bg=BG_PANEL, highlightbackground=BORDER_COLOR, highlightthickness=1,
        )
        url_card.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self.lbl_url_verdict = tk.Label(
            url_card, text="—", font=("Segoe UI", 11, "bold"),
            fg=FG_MUTED, bg=BG_PANEL, anchor="w", padx=14, pady=12,
        )
        self.lbl_url_verdict.pack(fill="x")

        tk.Frame(url_card, bg=BORDER_COLOR, height=1).pack(fill="x", padx=14)

        self.txt_url_details = tk.Text(
            url_card, font=("Consolas", 8), fg=FG_TEXT, bg=BG_PANEL,
            relief="flat", padx=14, pady=10, height=6, state="disabled",
            wrap="word",
        )
        self.txt_url_details.pack(fill="both", expand=True)

    def _build_folder_tab(self) -> None:
        """[PL] Zakładka 4: Porównywanie folderów (np. pendrive) i manifesty .json. / [EN] Tab 4: Folder comparison & manifests."""
        self.frame_folder = tk.Frame(self.tab_container, bg=BG_CARD)

        self.lbl_sec_folder = tk.Label(
            self.frame_folder, text=self._t("sec_folder_cmp"),
            font=("Segoe UI", 9, "bold"), fg=ACCENT, bg=BG_CARD, anchor="w",
        )
        self.lbl_sec_folder.pack(fill="x", padx=14, pady=(12, 4))

        self.folder_a_lbl, self.folder_a_btn = self._make_path_row(
            self.frame_folder, "lbl_folder_a", self.var_folder_a, is_folder=True,
        )
        self.folder_b_lbl, self.folder_b_btn = self._make_path_row(
            self.frame_folder, "lbl_folder_b", self.var_folder_b, is_folder=True,
        )

        f_opts = tk.Frame(self.frame_folder, bg=BG_CARD)
        f_opts.pack(fill="x", padx=14, pady=(4, 6))

        self.chk_subfolders = tk.Checkbutton(
            f_opts, text=self._t("chk_subfolders"), variable=self.var_subfolders,
            font=("Segoe UI", 8), fg=FG_TEXT, bg=BG_CARD, selectcolor=BG_PANEL,
            activebackground=BG_CARD, activeforeground=FG_TEXT, cursor="hand2",
        )
        self.chk_subfolders.pack(side="left", padx=(0, 14))

        self.chk_skip_sys = tk.Checkbutton(
            f_opts, text=self._t("chk_skip_sys"), variable=self.var_skip_sys,
            font=("Segoe UI", 8), fg=FG_TEXT, bg=BG_CARD, selectcolor=BG_PANEL,
            activebackground=BG_CARD, activeforeground=FG_TEXT, cursor="hand2",
        )
        self.chk_skip_sys.pack(side="left")

        f_btns = tk.Frame(self.frame_folder, bg=BG_CARD)
        f_btns.pack(fill="x", padx=14, pady=(0, 8))

        self.btn_cmp_folders = tk.Button(
            f_btns, text=self._t("btn_compare_folders"), font=("Segoe UI", 8, "bold"),
            fg=BG_MAIN, bg=ACCENT, activebackground="#7dd3fc", activeforeground=BG_MAIN,
            relief="flat", padx=12, pady=5, cursor="hand2",
            command=self._run_compare_folders,
        )
        self.btn_cmp_folders.pack(side="left", padx=(0, 6))
        self.action_buttons.append(self.btn_cmp_folders)

        self.btn_save_manifest = tk.Button(
            f_btns, text=self._t("btn_save_manifest"), font=("Segoe UI", 8, "bold"),
            fg="#ffffff", bg=BTN_GREEN, activebackground="#15803d",
            activeforeground="#ffffff", relief="flat", padx=12, pady=5,
            cursor="hand2", command=self._run_save_manifest,
        )
        self.btn_save_manifest.pack(side="left", padx=(0, 6))
        self.action_buttons.append(self.btn_save_manifest)

        self.btn_verify_manifest = tk.Button(
            f_btns, text=self._t("btn_verify_manifest"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=12, pady=5,
            cursor="hand2", command=self._run_verify_manifest,
        )
        self.btn_verify_manifest.pack(side="left", padx=(0, 6))
        self.action_buttons.append(self.btn_verify_manifest)

        self.btn_copy_report = tk.Button(
            f_btns, text=self._t("btn_copy_report"), font=("Segoe UI", 8, "bold"),
            fg=FG_TEXT, bg=BTN_NEUTRAL, activebackground=BTN_NEUTRAL_HOVER,
            activeforeground=FG_TEXT, relief="flat", padx=12, pady=5,
            cursor="hand2", command=lambda: self._copy_text("\n".join(self._report_lines)),
        )
        self.btn_copy_report.pack(side="right")

        self.lbl_folder_summary = tk.Label(
            self.frame_folder, textvariable=self.var_folder_summary,
            font=("Consolas", 8, "bold"), fg=FG_MUTED, bg=BG_CARD, anchor="w",
        )
        self.lbl_folder_summary.pack(fill="x", padx=14, pady=(0, 4))

        tree_frame = tk.Frame(self.frame_folder, bg=BG_CARD)
        tree_frame.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            tree_frame, columns=("status", "path", "size", "detail"),
            show="headings", style="Checksum.Treeview",
        )
        self.tree.heading("status", text=self._t("col_status"))
        self.tree.heading("path", text=self._t("col_path"))
        self.tree.heading("size", text=self._t("col_size"))
        self.tree.heading("detail", text=self._t("col_detail"))

        self.tree.column("status", width=95, minwidth=80, anchor="center", stretch=False)
        self.tree.column("path", width=400, minwidth=180, anchor="w")
        self.tree.column("size", width=95, minwidth=70, anchor="e", stretch=False)
        self.tree.column("detail", width=260, minwidth=140, anchor="w")

        self.tree.tag_configure("ok", foreground=STATUS_OK)
        self.tree.tag_configure("changed", foreground=STATUS_ERR)
        self.tree.tag_configure("missing", foreground=STATUS_WARN)
        self.tree.tag_configure("extra", foreground=STATUS_INFO)
        self.tree.tag_configure("error", foreground=STATUS_ERR)

        self.tree.grid(row=0, column=0, sticky="nsew")

        ysb = ttk.Scrollbar(
            tree_frame, orient="vertical", style="Checksum.Vertical.TScrollbar",
            command=self.tree.yview,
        )
        ysb.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        xsb = ttk.Scrollbar(
            tree_frame, orient="horizontal", style="Checksum.Horizontal.TScrollbar",
            command=self.tree.xview,
        )
        xsb.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)

    # --- Pomocnicze metody stanu UI / UI state helpers ---

    def _set_algo(self, algo_id: str) -> None:
        if algo_id in ALGORITHMS:
            self.algo = algo_id
            self._update_algo_ui()

    def _update_algo_ui(self) -> None:
        for aid, btn in self.algo_buttons.items():
            if aid == self.algo:
                btn.config(bg=ACCENT, fg=BG_MAIN)
            else:
                btn.config(bg=BTN_NEUTRAL, fg=FG_TEXT)
        self.lbl_algo_note.config(text=self._t(f"algo_note_{self.algo}"))

    def _set_url_limit(self, idx: int) -> None:
        self.url_limit_idx = idx
        self._update_limit_buttons()

    def _update_limit_buttons(self) -> None:
        for i, btn in enumerate(self.limit_buttons):
            if i == self.url_limit_idx:
                btn.config(bg=ACCENT, fg=BG_MAIN)
            else:
                btn.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

    def _switch_tab(self, tab_id: str) -> None:
        self.active_tab = tab_id
        for tid, (btn, _k) in self.tab_buttons.items():
            if tid == tab_id:
                btn.config(bg=ACCENT, fg=BG_MAIN)
            else:
                btn.config(bg=BTN_NEUTRAL, fg=FG_TEXT)

        for frame in (self.frame_single, self.frame_compare, self.frame_url, self.frame_folder):
            frame.pack_forget()

        mapping = {
            "single": self.frame_single,
            "compare": self.frame_compare,
            "url": self.frame_url,
            "folder": self.frame_folder,
        }
        mapping[tab_id].pack(fill="both", expand=True)

    def _set_status(self, message: str, color: str = FG_MUTED) -> None:
        self.lbl_status.configure(fg=color)
        self.var_status.set(message)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        btn_state = "disabled" if busy else "normal"
        for btn in self.action_buttons:
            btn.configure(state=btn_state)
        if busy:
            self.btn_cancel.configure(
                state="normal", bg=BTN_RED, fg="#ffffff", cursor="hand2",
            )
        else:
            self.btn_cancel.configure(
                state="disabled", bg=BTN_NEUTRAL, fg=FG_MUTED,
                disabledforeground="#64748b", cursor="arrow",
            )
            self.var_progress.set(0.0)

    def _cancel_task(self) -> None:
        if self._busy:
            self.cancel_event.set()

    def _copy_text(self, value: str) -> None:
        if not value.strip():
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(value.strip())
        self.root.update()
        self._set_status(self._t("status_copied"), STATUS_OK)

    def _paste_expected(self) -> None:
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return
        self.var_single_expected.set(text.strip())

    def _paste_url(self) -> None:
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return
        self.var_url_remote.set(text.strip())

    def _set_text_box(self, widget: tk.Text, content: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    def _update_single_file_info(self, path_str: str | None = None) -> None:
        raw = (path_str if path_str is not None else self.var_single_file.get()).strip()
        if not raw:
            self.var_single_info.set(self._t("lbl_file_info_empty"))
            return
        p = Path(raw)
        if not p.is_file():
            self.var_single_info.set(self._t("msg_select_file"))
            return
        st = p.stat()
        mtime = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        self.var_single_info.set(
            self._t("lbl_size_modified").format(
                size=_format_bytes(st.st_size), raw=st.st_size, mtime=mtime
            )
        )

    def _on_expected_change(self) -> None:
        raw = self.var_single_expected.get().strip()
        if not raw:
            self.var_single_parsed.set("")
            self.lbl_single_parsed.configure(fg=FG_MUTED)
            return
        extracted = _extract_hex_hash(raw)
        if not extracted:
            self.var_single_parsed.set(self._t("warn_bad_expected"))
            self.lbl_single_parsed.configure(fg=STATUS_WARN)
            return

        length = len(extracted)
        if length in HEX_LENGTH_TO_ALGO:
            detected = HEX_LENGTH_TO_ALGO[length]
            if self.algo != detected:
                self._set_algo(detected)
            self.var_single_parsed.set(
                f"{self._t('lbl_expected_norm')} {ALGO_LABELS[detected]} ({length} hex)"
            )
            self.lbl_single_parsed.configure(fg=STATUS_OK)
        elif length == 128:
            if self.algo not in ("sha512", "blake2b"):
                self._set_algo("sha512")
            self.var_single_parsed.set(self._t("lbl_detected_128"))
            self.lbl_single_parsed.configure(fg=STATUS_INFO)

    def _start_worker(self, target) -> bool:
        if self._busy:
            return False
        self.cancel_event.clear()
        self._set_busy(True)
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return True

    # --- Renderowanie wyników (PL / EN) / Localized result renderers ---

    def _render_compare_result(self, update_status: bool = True) -> None:
        payload = self._last_cmp_payload
        if payload is None:
            return
        outcome, pa, pb, sa, sb, ha, hb, algo, normalize = payload
        label_map = {
            "same_bin": ("verdict_same_bin", STATUS_OK),
            "same_norm": ("verdict_same_norm", STATUS_INFO),
            "diff_size": ("verdict_diff_size", STATUS_ERR),
            "diff_hash": ("verdict_diff_hash", STATUS_ERR),
        }
        key, color = label_map[outcome]
        self.lbl_cmp_verdict.configure(text=self._t(key), fg=color)
        if update_status:
            self._set_status(self._t(key), color)

        mode_txt = self._t("det_mode_norm") if normalize else self._t("det_mode_bin")
        skipped = self._t("det_skipped_size")
        lines = [
            f"{self._t('det_algo'):<10}: {ALGO_LABELS[algo]} ({mode_txt})",
            f"{self._t('det_file_a'):<10}: {pa}",
            f"  {self._t('det_size'):<8}: {_format_bytes(sa)} ({sa} B)",
            f"  {self._t('det_hash'):<8}: {ha or skipped}",
            "",
            f"{self._t('det_file_b'):<10}: {pb}",
            f"  {self._t('det_size'):<8}: {_format_bytes(sb)} ({sb} B)",
            f"  {self._t('det_hash'):<8}: {hb or skipped}",
        ]
        self._set_text_box(self.txt_cmp_details, "\n".join(lines))

    def _render_url_result(self, update_status: bool = True) -> None:
        payload = self._last_url_payload
        if payload is None:
            return
        outcome, local_path, local_size, local_hash, _target_url, converted, scheme, remote, algo, normalize = payload
        key_map = {
            "same_bin": ("verdict_url_same", STATUS_OK),
            "same_norm": ("verdict_url_same_norm", STATUS_INFO),
            "diff": ("verdict_url_diff", STATUS_ERR),
        }
        key, color = key_map[outcome]
        self.lbl_url_verdict.configure(text=self._t(key), fg=color)
        if update_status:
            self._set_status(self._t(key), color)

        notes = []
        if converted:
            notes.append(f"• {self._t('url_converted_note')}")
        if scheme == "http" or urllib.parse.urlsplit(remote["final_url"]).scheme.lower() == "http":
            notes.append(f"• {self._t('warn_http_plain')}")

        mode_txt = self._t("det_mode_norm") if normalize else self._t("det_mode_bin")
        lines = [
            f"{self._t('det_algo'):<13}: {ALGO_LABELS[algo]} ({mode_txt})",
            f"{self._t('det_local_file'):<13}: {local_path}",
            f"  {self._t('det_size'):<11}: {_format_bytes(local_size)} ({local_size} B)",
            f"  {self._t('det_hash'):<11}: {local_hash}",
            "",
            f"{self._t('det_remote_url'):<13}: {remote['final_url']}",
            f"  {self._t('det_http_mime'):<11}: {remote['status']}  |  {remote['content_type']}",
            f"  {self._t('det_size'):<11}: {_format_bytes(remote['bytes'])} ({remote['bytes']} B)",
            f"  {self._t('det_hash'):<11}: {remote['hash']}",
        ]
        if notes:
            lines.append("")
            lines.extend(notes)
        self._set_text_box(self.txt_url_details, "\n".join(lines))

    # --- Operacje w tle / Background workers ---

    def _run_single_hash(self) -> None:
        path = Path(self.var_single_file.get().strip())
        if not path.is_file():
            messagebox.showwarning(self._t("title"), self._t("msg_select_file"), parent=self.root)
            return

        raw_exp = self.var_single_expected.get().strip()
        expected = _extract_hex_hash(raw_exp)
        if raw_exp and not expected:
            messagebox.showwarning(self._t("title"), self._t("warn_bad_expected"), parent=self.root)
            return

        algo = self.algo
        self._update_single_file_info(str(path))

        def _worker():
            try:
                digest, _size = _hash_file(
                    path, algo, normalize=False, cancel_event=self.cancel_event,
                    progress_cb=lambda done, total: self._ui(
                        self._update_progress_ratio, done, total, "status_hashing"
                    ),
                )
                self._ui(self._on_single_done, digest, expected)
            except _CancelledError:
                self._ui(self._set_status, self._t("status_cancelled"), STATUS_WARN)
            except OSError as err:
                self._ui(self._set_status, self._t("status_error").format(msg=err), STATUS_ERR)
            finally:
                self._ui(self._set_busy, False)

        self._start_worker(_worker)

    def _on_single_done(self, digest: str, expected: str) -> None:
        self.var_single_hash.set(digest)
        if not expected:
            self._last_verdict_state = ("info", "verdict_computed")
            self.lbl_single_verdict.configure(text=self._t("verdict_computed"), fg=ACCENT)
            self._set_status(self._t("verdict_computed"), ACCENT)
        elif digest.lower() == expected.lower():
            self._last_verdict_state = ("ok", "verdict_match")
            self.lbl_single_verdict.configure(text=self._t("verdict_match"), fg=STATUS_OK)
            self._set_status(self._t("verdict_match"), STATUS_OK)
        else:
            self._last_verdict_state = ("err", "verdict_mismatch")
            self.lbl_single_verdict.configure(text=self._t("verdict_mismatch"), fg=STATUS_ERR)
            self._set_status(self._t("verdict_mismatch"), STATUS_ERR)

    def _run_compare_files(self) -> None:
        pa = Path(self.var_cmp_a.get().strip())
        pb = Path(self.var_cmp_b.get().strip())
        if not pa.is_file() or not pb.is_file():
            messagebox.showwarning(self._t("title"), self._t("msg_select_both_files"), parent=self.root)
            return

        algo = self.algo
        normalize = self.var_cmp_norm.get()

        def _worker():
            try:
                sa = pa.stat().st_size
                sb = pb.stat().st_size
                if not normalize and sa != sb:
                    self._ui(
                        self._on_compare_files_done,
                        "diff_size", pa, pb, sa, sb, None, None, algo, False,
                    )
                    return

                ha, _ = _hash_file(
                    pa, algo, normalize=normalize, cancel_event=self.cancel_event,
                    progress_cb=lambda d, t: self._ui(
                        self._update_progress_ratio, d, max(1, t * 2), "status_hashing"
                    ),
                )
                hb, _ = _hash_file(
                    pb, algo, normalize=normalize, cancel_event=self.cancel_event,
                    progress_cb=lambda d, t: self._ui(
                        self._update_progress_ratio, t + d, max(1, t * 2), "status_hashing"
                    ),
                )

                if ha == hb:
                    if normalize and sa != sb:
                        outcome = "same_norm"
                    elif normalize:
                        raw_a, _ = _hash_file(pa, algo, normalize=False, cancel_event=self.cancel_event)
                        raw_b, _ = _hash_file(pb, algo, normalize=False, cancel_event=self.cancel_event)
                        outcome = "same_bin" if raw_a == raw_b else "same_norm"
                    else:
                        outcome = "same_bin"
                else:
                    outcome = "diff_hash"

                self._ui(
                    self._on_compare_files_done,
                    outcome, pa, pb, sa, sb, ha, hb, algo, normalize,
                )
            except _CancelledError:
                self._ui(self._set_status, self._t("status_cancelled"), STATUS_WARN)
            except OSError as err:
                self._ui(self._set_status, self._t("status_error").format(msg=err), STATUS_ERR)
            finally:
                self._ui(self._set_busy, False)

        self._start_worker(_worker)

    def _on_compare_files_done(self, outcome, pa, pb, sa, sb, ha, hb, algo, normalize) -> None:
        self._last_cmp_payload = (outcome, pa, pb, sa, sb, ha, hb, algo, normalize)
        self._render_compare_result(update_status=True)

    def _run_compare_url(self) -> None:
        local_path = Path(self.var_url_local.get().strip())
        if not local_path.is_file():
            messagebox.showwarning(self._t("title"), self._t("msg_select_file"), parent=self.root)
            return

        try:
            target_url, converted, scheme = _normalize_url(self.var_url_remote.get())
        except ValueError:
            messagebox.showwarning(self._t("title"), self._t("err_url_invalid"), parent=self.root)
            return

        algo = self.algo
        normalize = self.var_url_norm.get()
        limit_label, max_bytes = URL_LIMIT_OPTIONS[self.url_limit_idx]
        if max_bytes is None:
            limit_label = self._t("no_limit_label")

        def _worker():
            try:
                local_size = local_path.stat().st_size
                local_hash, _ = _hash_file(
                    local_path, algo, normalize=normalize, cancel_event=self.cancel_event,
                    progress_cb=lambda d, t: self._ui(
                        self._update_progress_ratio, d, max(1, t), "status_hashing"
                    ),
                )
                remote = _hash_url(
                    target_url, algo, max_bytes=max_bytes, normalize=normalize,
                    cancel_event=self.cancel_event,
                    progress_cb=lambda d, t: self._ui(
                        self._update_download_progress, d, t
                    ),
                )
                if local_hash == remote["hash"]:
                    if normalize and local_size != remote["bytes"]:
                        outcome = "same_norm"
                    elif normalize:
                        raw_l, _ = _hash_file(local_path, algo, normalize=False, cancel_event=self.cancel_event)
                        raw_r = _hash_url(
                            target_url, algo, max_bytes=max_bytes, normalize=False,
                            cancel_event=self.cancel_event,
                        )["hash"]
                        outcome = "same_bin" if raw_l == raw_r else "same_norm"
                    else:
                        outcome = "same_bin"
                else:
                    outcome = "diff"

                self._ui(
                    self._on_compare_url_done,
                    outcome, local_path, local_size, local_hash,
                    target_url, converted, scheme, remote, algo, normalize,
                )
            except _CancelledError:
                self._ui(self._set_status, self._t("status_cancelled"), STATUS_WARN)
            except ValueError as err:
                if str(err) == "LIMIT_EXCEEDED":
                    msg = self._t("err_url_too_big").format(limit=limit_label)
                    self._ui(self._set_url_error, msg)
                else:
                    self._ui(self._set_url_error, str(err))
            except http.client.IncompleteRead:
                self._ui(self._set_url_error, self._t("err_url_incomplete"))
            except (urllib.error.URLError, OSError) as err:
                self._ui(self._set_url_error, self._t("status_error").format(msg=err))
            finally:
                self._ui(self._set_busy, False)

        self._start_worker(_worker)

    def _set_url_error(self, msg: str) -> None:
        self._last_url_payload = None
        self.lbl_url_verdict.configure(text=msg, fg=STATUS_ERR)
        self._set_status(msg, STATUS_ERR)

    def _on_compare_url_done(self, outcome, local_path, local_size, local_hash,
                             target_url, converted, scheme, remote, algo, normalize) -> None:
        self._last_url_payload = (
            outcome, local_path, local_size, local_hash,
            target_url, converted, scheme, remote, algo, normalize,
        )
        self._render_url_result(update_status=True)

    def _run_compare_folders(self) -> None:
        dir_a = Path(self.var_folder_a.get().strip())
        dir_b = Path(self.var_folder_b.get().strip())
        if not dir_a.is_dir() or not dir_b.is_dir():
            messagebox.showwarning(self._t("title"), self._t("msg_select_both_folders"), parent=self.root)
            return

        algo = self.algo
        sub = self.var_subfolders.get()
        skip = self.var_skip_sys.get()

        def _worker():
            try:
                map_a, err_a = _collect_folder_files(dir_a, sub, skip, cancel_event=self.cancel_event)
                map_b, err_b = _collect_folder_files(dir_b, sub, skip, cancel_event=self.cancel_event)

                all_keys = sorted(set(map_a) | set(map_b), key=str.lower)
                total = max(1, len(all_keys))
                rows = []
                counts = {"ok": 0, "changed": 0, "missing": 0, "extra": 0, "err": 0}

                for name, msg in err_a + err_b:
                    counts["err"] += 1
                    rows.append(("error", name, "—", self._t("detail_unreadable").format(msg=msg)))

                for idx, rel in enumerate(all_keys, start=1):
                    if self.cancel_event.is_set():
                        raise _CancelledError()
                    self._ui(self._update_scan_progress, idx, total)

                    pa = map_a.get(rel)
                    pb = map_b.get(rel)
                    if pa is None and pb is not None:
                        try:
                            sz = pb.stat().st_size
                            rows.append(("extra", rel, _format_bytes(sz), self._t("detail_only_b")))
                            counts["extra"] += 1
                        except OSError as err:
                            rows.append(("error", rel, "—", self._t("detail_unreadable").format(msg=err)))
                            counts["err"] += 1
                        continue
                    if pb is None and pa is not None:
                        try:
                            sz = pa.stat().st_size
                            rows.append(("missing", rel, _format_bytes(sz), self._t("detail_only_a")))
                            counts["missing"] += 1
                        except OSError as err:
                            rows.append(("error", rel, "—", self._t("detail_unreadable").format(msg=err)))
                            counts["err"] += 1
                        continue

                    try:
                        sa = pa.stat().st_size
                        sb = pb.stat().st_size
                        if sa != sb:
                            counts["changed"] += 1
                            rows.append((
                                "changed", rel, _format_bytes(sb),
                                self._t("detail_size_diff").format(a=_format_bytes(sa), b=_format_bytes(sb)),
                            ))
                        else:
                            ha, _ = _hash_file(pa, algo, cancel_event=self.cancel_event)
                            hb, _ = _hash_file(pb, algo, cancel_event=self.cancel_event)
                            if ha == hb:
                                counts["ok"] += 1
                                rows.append(("ok", rel, _format_bytes(sb), ALGO_LABELS[algo]))
                            else:
                                counts["changed"] += 1
                                rows.append(("changed", rel, _format_bytes(sb), self._t("detail_hash_diff")))
                    except OSError as err:
                        counts["err"] += 1
                        rows.append(("error", rel, "—", self._t("detail_unreadable").format(msg=err)))

                self._ui(self._populate_folder_results, rows, counts, f"{dir_a}  vs  {dir_b}", False)
            except _CancelledError:
                self._ui(self._set_status, self._t("status_cancelled"), STATUS_WARN)
            finally:
                self._ui(self._set_busy, False)

        self._start_worker(_worker)

    def _run_save_manifest(self) -> None:
        dir_a = Path(self.var_folder_a.get().strip())
        if not dir_a.is_dir():
            messagebox.showwarning(self._t("title"), self._t("msg_select_folder_a"), parent=self.root)
            return

        save_str = filedialog.asksaveasfilename(
            parent=self.root,
            title=self._t("dlg_save_manifest"),
            defaultextension=".json",
            initialfile="checksum_manifest.json",
            filetypes=[("JSON Manifest", "*.json"), ("All files", "*.*")],
        )
        if not save_str:
            return
        save_path = Path(save_str)
        algo = self.algo
        sub = self.var_subfolders.get()
        skip = self.var_skip_sys.get()

        def _worker():
            try:
                exclude_res = save_path.resolve()
                files_map, errs = _collect_folder_files(
                    dir_a, sub, skip, exclude_resolved=exclude_res, cancel_event=self.cancel_event,
                )
                keys = sorted(files_map, key=str.lower)
                total = max(1, len(keys))
                entries = {}
                rows = []
                counts = {"ok": 0, "changed": 0, "missing": 0, "extra": 0, "err": 0}

                for name, msg in errs:
                    counts["err"] += 1
                    rows.append(("error", name, "—", self._t("detail_unreadable").format(msg=msg)))

                for idx, rel in enumerate(keys, start=1):
                    if self.cancel_event.is_set():
                        raise _CancelledError()
                    self._ui(self._update_scan_progress, idx, total)
                    fpath = files_map[rel]
                    try:
                        digest, size = _hash_file(fpath, algo, cancel_event=self.cancel_event)
                        entries[rel] = {"size": size, "hash": digest}
                        counts["ok"] += 1
                        rows.append(("ok", rel, _format_bytes(size), f"{digest[:16]}…"))
                    except OSError as err:
                        counts["err"] += 1
                        rows.append(("error", rel, "—", self._t("detail_unreadable").format(msg=err)))

                manifest = {
                    "format": MANIFEST_FORMAT,
                    "version": MANIFEST_VERSION,
                    "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "algorithm": algo,
                    "root_name": dir_a.name or str(dir_a),
                    "include_subfolders": sub,
                    "skip_system": skip,
                    "files": entries,
                }
                save_path.parent.mkdir(parents=True, exist_ok=True)
                with save_path.open("w", encoding="utf-8") as handle:
                    json.dump(manifest, handle, ensure_ascii=False, indent=2)

                msg = self._t("msg_manifest_saved").format(count=len(entries), name=save_path.name)
                self._ui(self._populate_folder_results, rows, counts, msg, True)
            except _CancelledError:
                self._ui(self._set_status, self._t("status_cancelled"), STATUS_WARN)
            except OSError as err:
                self._ui(self._set_status, self._t("status_error").format(msg=err), STATUS_ERR)
            finally:
                self._ui(self._set_busy, False)

        self._start_worker(_worker)

    def _run_verify_manifest(self) -> None:
        dir_b = Path(self.var_folder_b.get().strip())
        if not dir_b.is_dir():
            messagebox.showwarning(self._t("title"), self._t("msg_select_folder_b"), parent=self.root)
            return

        man_str = filedialog.askopenfilename(
            parent=self.root,
            title=self._t("dlg_open_manifest"),
            filetypes=[("JSON Manifest", "*.json"), ("All files", "*.*")],
        )
        if not man_str:
            return
        man_path = Path(man_str)

        try:
            with man_path.open("r", encoding="utf-8") as handle:
                manifest = json.load(handle)
            if (
                not isinstance(manifest, dict)
                or manifest.get("format") != MANIFEST_FORMAT
                or manifest.get("algorithm") not in ALGORITHMS
                or not isinstance(manifest.get("files"), dict)
            ):
                raise ValueError("INVALID_MANIFEST")
        except (OSError, json.JSONDecodeError, ValueError):
            messagebox.showerror(self._t("title"), self._t("msg_manifest_invalid"), parent=self.root)
            return

        algo = manifest["algorithm"]
        expected_files: dict = manifest["files"]
        sub = bool(manifest.get("include_subfolders", self.var_subfolders.get()))
        skip = bool(manifest.get("skip_system", self.var_skip_sys.get()))

        def _worker():
            try:
                actual_map, errs = _collect_folder_files(
                    dir_b, sub, skip, exclude_resolved=man_path.resolve(),
                    cancel_event=self.cancel_event,
                )
                all_keys = sorted(set(expected_files) | set(actual_map), key=str.lower)
                total = max(1, len(all_keys))
                rows = []
                counts = {"ok": 0, "changed": 0, "missing": 0, "extra": 0, "err": 0}

                for name, msg in errs:
                    counts["err"] += 1
                    rows.append(("error", name, "—", self._t("detail_unreadable").format(msg=msg)))

                for idx, rel in enumerate(all_keys, start=1):
                    if self.cancel_event.is_set():
                        raise _CancelledError()
                    self._ui(self._update_scan_progress, idx, total)

                    exp = expected_files.get(rel)
                    pb = actual_map.get(rel)
                    if exp is None and pb is not None:
                        try:
                            sz = pb.stat().st_size
                            rows.append(("extra", rel, _format_bytes(sz), self._t("detail_only_b")))
                            counts["extra"] += 1
                        except OSError as err:
                            rows.append(("error", rel, "—", self._t("detail_unreadable").format(msg=err)))
                            counts["err"] += 1
                        continue
                    if pb is None and isinstance(exp, dict):
                        sz = int(exp.get("size", 0))
                        rows.append(("missing", rel, _format_bytes(sz), self._t("detail_only_a")))
                        counts["missing"] += 1
                        continue

                    try:
                        exp_size = int(exp["size"])
                        exp_hash = str(exp["hash"]).lower()
                        actual_size = pb.stat().st_size
                        if actual_size != exp_size:
                            counts["changed"] += 1
                            rows.append((
                                "changed", rel, _format_bytes(actual_size),
                                self._t("detail_size_diff").format(
                                    a=_format_bytes(exp_size), b=_format_bytes(actual_size),
                                ),
                            ))
                        else:
                            actual_hash, _ = _hash_file(pb, algo, cancel_event=self.cancel_event)
                            if actual_hash.lower() == exp_hash:
                                counts["ok"] += 1
                                rows.append(("ok", rel, _format_bytes(actual_size), ALGO_LABELS[algo]))
                            else:
                                counts["changed"] += 1
                                rows.append(("changed", rel, _format_bytes(actual_size), self._t("detail_hash_diff")))
                    except (OSError, KeyError, TypeError, ValueError) as err:
                        counts["err"] += 1
                        rows.append(("error", rel, "—", self._t("detail_unreadable").format(msg=err)))

                self._ui(self._populate_folder_results, rows, counts, f"{man_path.name} -> {dir_b}", False)
            except _CancelledError:
                self._ui(self._set_status, self._t("status_cancelled"), STATUS_WARN)
            finally:
                self._ui(self._set_busy, False)

        self._start_worker(_worker)

    def _populate_folder_results(self, rows: list[tuple[str, str, str, str]],
                                 counts: dict[str, int], header_note: str,
                                 show_header_as_status: bool = False) -> None:
        self.tree.delete(*self.tree.get_children())
        self._report_lines = [header_note]
        status_labels = {
            "ok": self._t("st_ok"),
            "changed": self._t("st_changed"),
            "missing": self._t("st_missing"),
            "extra": self._t("st_extra"),
            "error": self._t("st_error"),
        }

        # Sortuj tak, by problemy zawsze pojawiały się na górze listy / Show mismatches first
        priority = {"changed": 0, "error": 1, "missing": 2, "extra": 3, "ok": 4}
        rows_sorted = sorted(rows, key=lambda r: (priority.get(r[0], 9), r[1].lower()))

        for tag, rel, sz, detail in rows_sorted:
            st_lbl = status_labels.get(tag, tag.upper())
            self.tree.insert("", tk.END, values=(st_lbl, rel, sz, detail), tags=(tag,))
            self._report_lines.append(f"[{st_lbl}] {rel} ({sz}) — {detail}")

        summary = self._t("summary_folders").format(**counts)
        self._last_folder_summary = counts
        color = STATUS_OK if (counts["changed"] == 0 and counts["missing"] == 0 and counts["err"] == 0) else STATUS_ERR
        self.var_folder_summary.set(summary)
        self.lbl_folder_summary.configure(fg=color)
        self._set_status(header_note if show_header_as_status else summary, color)
        self._report_lines.insert(1, summary)

    # --- Aktualizacja paska postępu / Progress bar updaters ---

    def _update_progress_ratio(self, done: int, total: int, key: str) -> None:
        if total > 0:
            pct = min(100.0, (done / total) * 100.0)
            self.var_progress.set(pct)
            self._set_status(self._t(key).format(pct=f"{pct:.0f}%"), ACCENT)
        else:
            self._set_status(self._t(key).format(pct=_format_bytes(done)), ACCENT)

    def _update_download_progress(self, done: int, total: int | None) -> None:
        if total and total > 0:
            pct = min(100.0, (done / total) * 100.0)
            self.var_progress.set(pct)
            text = f"{_format_bytes(done)} / {_format_bytes(total)} ({pct:.0f}%)"
        else:
            self.var_progress.set(50.0)
            text = _format_bytes(done)
        self._set_status(self._t("status_downloading").format(bytes=text), ACCENT)

    def _update_scan_progress(self, done: int, total: int) -> None:
        pct = min(100.0, (done / max(1, total)) * 100.0)
        self.var_progress.set(pct)
        self._set_status(self._t("status_scanning").format(done=done, total=total), ACCENT)

    # --- Przełączanie języka PL / EN / Dynamic language toggle ---

    def _toggle_language(self) -> None:
        self.lang = "en" if self.lang == "pl" else "pl"
        self.root.title(self._t("title"))
        self.lbl_title.config(text=self._t("title"))
        self.lbl_subtitle.config(text=self._t("subtitle"))
        self.btn_lang.config(text="EN" if self.lang == "pl" else "PL")
        self.btn_close.config(text=self._t("btn_close"))
        self.btn_cancel.config(text=self._t("btn_cancel"))
        self.lbl_algo.config(text=self._t("algo_label"))
        self._update_algo_ui()

        for _, (btn, key) in self.tab_buttons.items():
            btn.config(text=self._t(key))

        # Zakładka 1
        self.lbl_sec_s1.config(text=self._t("sec_single_file"))
        self.single_file_row_lbl.config(text=self._t("lbl_url_local"))
        self.single_file_btn.config(text=self._t("btn_browse"))
        self.lbl_sec_s2.config(text=self._t("sec_single_expected"))
        self.btn_paste_exp.config(text=self._t("btn_paste"))
        self.btn_clear_exp.config(text=self._t("btn_clear"))
        self.btn_compute_verify.config(text=self._t("btn_compute_verify"))
        self.btn_copy_hash.config(text=self._t("btn_copy_hash"))
        self.lbl_sec_s3.config(text=self._t("sec_single_result"))
        self.lbl_computed_k.config(text=self._t("lbl_computed_hash"))
        self._update_single_file_info()
        self._on_expected_change()
        self.lbl_single_verdict.config(text=self._t(self._last_verdict_state[1]))

        # Zakładka 2
        self.lbl_sec_cmp.config(text=self._t("sec_cmp_files"))
        self.cmp_a_lbl.config(text=self._t("lbl_file_a"))
        self.cmp_a_btn.config(text=self._t("btn_browse"))
        self.cmp_b_lbl.config(text=self._t("lbl_file_b"))
        self.cmp_b_btn.config(text=self._t("btn_browse"))
        self.chk_cmp_norm.config(text=self._t("chk_norm_text"))
        self.btn_compare_files.config(text=self._t("btn_compare_files"))
        self._render_compare_result(update_status=False)

        # Zakładka 3
        self.lbl_sec_url.config(text=self._t("sec_url_inputs"))
        self.url_local_lbl.config(text=self._t("lbl_url_local"))
        self.url_local_btn.config(text=self._t("btn_browse"))
        self.lbl_url_remote.config(text=self._t("lbl_url_remote"))
        self.btn_url_paste.config(text=self._t("btn_paste"))
        self.chk_url_norm.config(text=self._t("chk_norm_text"))
        self.lbl_url_limit.config(text=self._t("lbl_url_limit"))
        self.lbl_url_hint.config(text=self._t("url_hint"))
        self.btn_compare_url.config(text=self._t("btn_compare_url"))
        self._render_url_result(update_status=False)

        # Zakładka 4
        self.lbl_sec_folder.config(text=self._t("sec_folder_cmp"))
        self.folder_a_lbl.config(text=self._t("lbl_folder_a"))
        self.folder_a_btn.config(text=self._t("btn_folder"))
        self.folder_b_lbl.config(text=self._t("lbl_folder_b"))
        self.folder_b_btn.config(text=self._t("btn_folder"))
        self.chk_subfolders.config(text=self._t("chk_subfolders"))
        self.chk_skip_sys.config(text=self._t("chk_skip_sys"))
        self.btn_cmp_folders.config(text=self._t("btn_compare_folders"))
        self.btn_save_manifest.config(text=self._t("btn_save_manifest"))
        self.btn_verify_manifest.config(text=self._t("btn_verify_manifest"))
        self.btn_copy_report.config(text=self._t("btn_copy_report"))
        self.tree.heading("status", text=self._t("col_status"))
        self.tree.heading("path", text=self._t("col_path"))
        self.tree.heading("size", text=self._t("col_size"))
        self.tree.heading("detail", text=self._t("col_detail"))
        if self._last_folder_summary is not None:
            self.var_folder_summary.set(self._t("summary_folders").format(**self._last_folder_summary))

        if not self._busy:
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
    app = ChecksumVerifierApp(window, lang=resolved_lang)
    if parent is None:
        window.mainloop()
    return app


open_verifier = open_tool


if __name__ == "__main__":
    if open_tool() is None:
        sys.exit(0)