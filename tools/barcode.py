#!/usr/bin/env python3
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędziowy (katalog tools/): Generator i walidator kodów kreskowych (EAN-13, EAN-8, Code 128)
Utility Module (tools/): Barcode - Generator & Validator (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import csv
from datetime import datetime
import html
import json
import os
from pathlib import Path
import re
import subprocess  # nosec B404
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib.parse import quote
import webbrowser

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
HISTORY_JSON_PATH = DATA_DIR / "barcode_studio_history.json"

SCHEMA_VERSION = 1
MAX_HISTORY_ENTRIES = 50
QUIET_ZONE_MODULES = 10

# Wzorce binarne EAN (L, G, R)
EAN_L = (
    "0001101", "0011001", "0010011", "0111101", "0100011",
    "0110001", "0101111", "0111011", "0110111", "0001011",
)
EAN_G = (
    "0100111", "0110011", "0011011", "0100001", "0011101",
    "0111001", "0000101", "0010001", "0001001", "0010111",
)
EAN_R = (
    "1110010", "1100110", "1101100", "1000010", "1011100",
    "1001110", "1010000", "1000100", "1001000", "1110100",
)
EAN13_PARITY = (
    "LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
    "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL",
)

# Oficjalna tabela szerokości modułów Code 128 (ISO/IEC 15417), indeksy 0..106
CODE128_PATTERNS = (
    "212222", "222122", "222221", "121223", "121322", "131222", "122213", "122312",
    "132212", "221213", "221312", "231212", "112232", "122132", "122231", "113222",
    "123122", "123221", "223211", "221132", "221231", "213212", "223112", "312131",
    "311222", "321122", "321221", "312212", "322112", "322211", "212123", "212321",
    "232121", "111323", "131123", "131321", "112313", "132113", "132311", "211313",
    "231113", "231311", "112133", "112331", "132131", "113123", "113321", "133121",
    "313121", "211331", "231131", "213113", "213311", "213131", "311123", "311321",
    "331121", "312113", "312311", "332111", "314111", "221411", "431111", "111224",
    "111422", "121124", "121421", "141122", "141221", "112214", "112412", "122114",
    "122411", "142112", "142211", "241211", "221114", "413111", "241112", "134111",
    "111242", "121142", "121241", "114212", "124112", "124211", "411212", "421112",
    "421211", "212141", "214121", "412121", "111143", "111341", "131141", "114113",
    "114311", "411113", "411311", "113141", "114131", "311141", "411131", "211412",
    "211214", "211232", "2331112",
)
CODE128_START_B = 104
CODE128_STOP = 106


def _detect_initial_lang() -> str:
    """Wykrywa język startowy z argumentów --lang lub zmiennej SAKS_LANG."""
    args_iter = iter(arg.strip().lower() for arg in sys.argv[1:])
    for arg in args_iter:
        if arg in ("en", "--en", "-en"):
            return "en"
        if arg in ("pl", "--pl", "-pl"):
            return "pl"
        if arg.startswith("--lang="):
            _, _, val = arg.partition("=")
            return "en" if val.startswith("en") else "pl"
        if arg in ("--lang", "-l"):
            nxt = next(args_iter, "")
            return "en" if nxt.startswith("en") else "pl"
    env_lang = os.environ.get("SAKS_LANG", "pl").strip().lower()
    return "en" if env_lang.startswith("en") else "pl"


def _fit_and_center(win: tk.Wm, width: int, height: int) -> None:
    win.update_idletasks()
    px = max(0, (win.winfo_screenwidth() // 2) - (width // 2))
    py = max(0, (win.winfo_screenheight() // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{px}+{py}")


def _read_json_safe(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return None
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _write_json_atomic(path: Path, payload: dict) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(path)
        return True
    except OSError:
        return False


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _ean13_check_digit(digits12: str) -> str:
    total = sum(int(ch) * (1 if idx % 2 == 0 else 3) for idx, ch in enumerate(digits12))
    return str((10 - (total % 10)) % 10)


def _ean8_check_digit(digits7: str) -> str:
    total = sum(int(ch) * (3 if idx % 2 == 0 else 1) for idx, ch in enumerate(digits7))
    return str((10 - (total % 10)) % 10)


def _pattern_to_bits(width_pattern: str) -> str:
    bits: list[str] = []
    for idx, ch in enumerate(width_pattern):
        bar = "1" if idx % 2 == 0 else "0"
        bits.append(bar * int(ch))
    return "".join(bits)


def encode_barcode(fmt: str, raw_value: str) -> dict:
    """Waliduje i koduje EAN-13, EAN-8 lub Code 128B do ciągu bitów."""
    val = raw_value.strip()
    if fmt == "EAN-13":
        if not val.isdigit() or len(val) not in (12, 13):
            return {
                "valid": False,
                "error_pl": "EAN-13 wymaga 12 lub 13 cyfr.",
                "error_en": "EAN-13 requires 12 or 13 digits.",
            }
        expected = _ean13_check_digit(val[:12])
        if len(val) == 13 and val[12] != expected:
            return {
                "valid": False,
                "expected": expected,
                "full_code": val[:12] + expected,
                "error_pl": f"Błędna cyfra kontrolna ({val[12]} zamiast {expected}).",
                "error_en": f"Invalid check digit ({val[12]} instead of {expected}).",
            }
        full = val[:12] + expected
        parity = EAN13_PARITY[int(full[0])]
        left_bits = "".join(
            (EAN_L if parity[i] == "L" else EAN_G)[int(d)]
            for i, d in enumerate(full[1:7])
        )
        right_bits = "".join(EAN_R[int(d)] for d in full[7:13])
        bits = "101" + left_bits + "01010" + right_bits + "101"
        return {
            "valid": True,
            "format": "EAN-13",
            "value": full,
            "check_digit": expected,
            "bits": bits,
            "modules": len(bits),
        }

    if fmt == "EAN-8":
        if not val.isdigit() or len(val) not in (7, 8):
            return {
                "valid": False,
                "error_pl": "EAN-8 wymaga 7 lub 8 cyfr.",
                "error_en": "EAN-8 requires 7 or 8 digits.",
            }
        expected = _ean8_check_digit(val[:7])
        if len(val) == 8 and val[7] != expected:
            return {
                "valid": False,
                "expected": expected,
                "full_code": val[:7] + expected,
                "error_pl": f"Błędna cyfra kontrolna ({val[7]} zamiast {expected}).",
                "error_en": f"Invalid check digit ({val[7]} instead of {expected}).",
            }
        full = val[:7] + expected
        left_bits = "".join(EAN_L[int(d)] for d in full[:4])
        right_bits = "".join(EAN_R[int(d)] for d in full[4:8])
        bits = "101" + left_bits + "01010" + right_bits + "101"
        return {
            "valid": True,
            "format": "EAN-8",
            "value": full,
            "check_digit": expected,
            "bits": bits,
            "modules": len(bits),
        }

    # Code 128B (ASCII 32..126)
    if not val:
        return {
            "valid": False,
            "error_pl": "Wpisz tekst do zakodowania w Code 128B.",
            "error_en": "Enter text to encode in Code 128B.",
        }
    for ch in val:
        code = ord(ch)
        if code < 32 or code > 126:
            return {
                "valid": False,
                "error_pl": f"Nieobsługiwany znak '{ch}' (Code 128B obsługuje ASCII 32–126).",
                "error_en": f"Unsupported char '{ch}' (Code 128B supports ASCII 32–126).",
            }

    values = [CODE128_START_B] + [ord(ch) - 32 for ch in val]
    checksum = values[0]
    for weight, sym in enumerate(values[1:], start=1):
        checksum += weight * sym
    checksum %= 103
    values.extend([checksum, CODE128_STOP])
    bits = "".join(_pattern_to_bits(CODE128_PATTERNS[sym]) for sym in values)
    return {
        "valid": True,
        "format": "Code 128B",
        "value": val,
        "check_digit": str(checksum),
        "bits": bits,
        "modules": len(bits),
    }


def _bits_to_runs(bits: str) -> list[tuple[int, int]]:
    """Konwertuje ciąg '1'/'0' na listę (start_modułu, szerokość_paska) dla '1'."""
    runs: list[tuple[int, int]] = []
    i = 0
    n = len(bits)
    while i < n:
        if bits[i] == "1":
            start = i
            while i < n and bits[i] == "1":
                i += 1
            runs.append((start, i - start))
        else:
            i += 1
    return runs


def build_barcode_svg(
    encoded: dict,
    caption: str,
    bar_width: int,
    bar_height: int,
    show_text: bool,
) -> str:
    """Generuje czysty wektorowy plik SVG bez inline style i skryptów."""
    bits = encoded["bits"]
    n_mod = len(bits)
    pad_x = QUIET_ZONE_MODULES * bar_width
    top_pad = 22 if caption else 12
    text_h = 24 if show_text else 10
    svg_w = (n_mod + QUIET_ZONE_MODULES * 2) * bar_width
    svg_h = top_pad + bar_height + text_h

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
            f'viewBox="0 0 {svg_w} {svg_h}" role="img" '
            f'aria-label="{html.escape(encoded["format"] + " " + encoded["value"])}">'
        ),
        f'  <rect x="0" y="0" width="{svg_w}" height="{svg_h}" fill="#ffffff"/>',
    ]
    if caption:
        lines.append(
            f'  <text x="{svg_w / 2:.1f}" y="15" text-anchor="middle" '
            f'font-family="monospace" font-size="11" fill="#141e30">'
            f'{html.escape(caption)}</text>'
        )

    for start, width in _bits_to_runs(bits):
        x = pad_x + start * bar_width
        w = width * bar_width
        lines.append(
            f'  <rect x="{x}" y="{top_pad}" width="{w}" height="{bar_height}" fill="#000000"/>'
        )

    if show_text:
        lines.append(
            f'  <text x="{svg_w / 2:.1f}" y="{top_pad + bar_height + 16}" '
            f'text-anchor="middle" font-family="monospace" font-size="13" '
            f'font-weight="bold" fill="#000000">{html.escape(encoded["value"])}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _load_history_store() -> dict:
    raw = _read_json_safe(HISTORY_JSON_PATH)
    if isinstance(raw, dict) and raw.get("version") == SCHEMA_VERSION:
        if not isinstance(raw.get("history"), list):
            raw["history"] = []
        return raw
    return {
        "version": SCHEMA_VERSION,
        "updated": None,
        "last_action": None,
        "last_format": "EAN-13",
        "last_value": "590123412345",
        "last_caption": "",
        "options": {
            "bar_width": 3,
            "bar_height": 110,
            "show_text": True,
        },
        "history": [],
    }


def _save_history_store(store: dict) -> bool:
    store["version"] = SCHEMA_VERSION
    store["updated"] = _now_str()
    hist = [h for h in store.get("history", []) if isinstance(h, dict)]
    store["history"] = hist[:MAX_HISTORY_ENTRIES]
    return _write_json_atomic(HISTORY_JSON_PATH, store)


TEXTS = {
    "pl": {
        "win_title": "SAKS Beta — Barcode (EAN-13, EAN-8, Code 128)",
        "banner_title": "BARCODE — KODY KRESKOWE",
        "banner_sub": (
            "Generator i walidator EAN-13, EAN-8 oraz Code 128B — "
            "eksport wektorowego SVG, CSV/TXT/JSON i wysyłka e-mail"
        ),
        "lbl_format": "Format:",
        "lbl_value": "Kod / tekst:",
        "lbl_caption": "Opis (opcj.):",
        "btn_generate": "Generuj i zapisz",
        "btn_copy_val": "Kopiuj kod",
        "lbl_width": "Szer. paska:",
        "lbl_height": "Wysokość:",
        "chk_text": "Podpis pod kodem",
        "preview_title": "Podgląd wektorowy na żywo",
        "preview_invalid": "Wpisz poprawny kod, aby zobaczyć podgląd.",
        "batch_title": "Walidacja wsadowa (TXT / CSV) i historia",
        "tab_batch": "Walidator listy",
        "tab_history": "Historia (JSON)",
        "btn_load_batch": "Wczytaj TXT/CSV",
        "btn_check_batch": "Sprawdź listę",
        "btn_clear_batch": "Wyczyść",
        "btn_del_hist": "Usuń wpis",
        "btn_clear_hist": "Wyczyść historię",
        "batch_hint": "Wklej po jednym kodzie w linii (lub wczytaj plik TXT/CSV):",
        "col_input": "Wejście",
        "col_fmt": "Format",
        "col_status": "Status",
        "col_check": "Kontrolna",
        "col_note": "Uwagi / wynik",
        "col_date": "Data",
        "col_caption": "Opis",
        "status_ok": "OK",
        "status_err": "BŁĄD",
        "btn_view_json": "Podgląd JSON",
        "btn_export_svg": "Zapisz SVG",
        "btn_export_csv": "Eksportuj CSV",
        "btn_export_txt": "Eksportuj TXT",
        "btn_export_json": "Eksportuj JSON",
        "btn_email": "Wyślij e-mail",
        "btn_lang": "EN",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy. Historia JSON: {path} ({state})",
        "status_generated": "Wygenerowano {fmt}: {val} (kontrolna: {chk}, modułów: {mod}).",
        "status_copied": "Skopiowano kod do schowka: {val}",
        "status_batch_done": "Sprawdzono {total} pozycji: {ok} OK, {err} błędnych.",
        "export_ok": "Zapisano plik: {name}",
        "email_opened": "Otwarto klienta poczty z raportem.",
        "email_truncated": (
            "Raport jest długi — skopiowano pełną treść do schowka i otwarto pocztę (wklej Ctrl+V)."
        ),
        "email_err": "Nie udało się otworzyć klienta poczty.",
        "email_trunc_hint": (
            "\n\n[...raport skrócony — pełną treść skopiowano do schowka, wklej Ctrl+V]"
        ),
        "warn_invalid": "Najpierw wpisz poprawny kod kreskowy.",
        "warn_no_data": "Brak danych do eksportu.",
        "confirm_clear": "Czy na pewno wyczyścić całą historię kodów?",
        "json_win_title": "Historia — data/barcode_studio_history.json",
        "json_empty": "Plik JSON nie istnieje jeszcze lub jest pusty.",
        "ok_tag": "OK",
        "miss_tag": "BRAK",
        "note_valid": "Poprawny ({mod} modułów)",
        "rpt_title": "SAKS BETA — RAPORT BARCODE",
        "rpt_generated": "Wygenerowano",
        "rpt_current": "AKTUALNY KOD",
        "rpt_batch": "WALIDACJA WSADOWA",
        "rpt_history": "OSTATNIE WPISY HISTORII",
    },
    "en": {
        "win_title": "SAKS Beta — Barcode (EAN-13, EAN-8, Code 128)",
        "banner_title": "BARCODE",
        "banner_sub": (
            "EAN-13, EAN-8 and Code 128B generator & validator — "
            "vector SVG export, CSV/TXT/JSON & email sharing"
        ),
        "lbl_format": "Format:",
        "lbl_value": "Code / text:",
        "lbl_caption": "Caption (opt.):",
        "btn_generate": "Generate & save",
        "btn_copy_val": "Copy code",
        "lbl_width": "Bar width:",
        "lbl_height": "Height:",
        "chk_text": "Show text below",
        "preview_title": "Live vector preview",
        "preview_invalid": "Enter a valid code to display the preview.",
        "batch_title": "Batch validation (TXT / CSV) & history",
        "tab_batch": "Batch validator",
        "tab_history": "History (JSON)",
        "btn_load_batch": "Load TXT/CSV",
        "btn_check_batch": "Validate list",
        "btn_clear_batch": "Clear",
        "btn_del_hist": "Delete row",
        "btn_clear_hist": "Clear history",
        "batch_hint": "Paste one code per line (or load a TXT/CSV file):",
        "col_input": "Input",
        "col_fmt": "Format",
        "col_status": "Status",
        "col_check": "Check",
        "col_note": "Details / result",
        "col_date": "Date",
        "col_caption": "Caption",
        "status_ok": "OK",
        "status_err": "ERROR",
        "btn_view_json": "View JSON",
        "btn_export_svg": "Save SVG",
        "btn_export_csv": "Export CSV",
        "btn_export_txt": "Export TXT",
        "btn_export_json": "Export JSON",
        "btn_email": "Send Email",
        "btn_lang": "PL",
        "btn_close": "Close",
        "status_ready": "Ready. History JSON: {path} ({state})",
        "status_generated": "Generated {fmt}: {val} (check: {chk}, modules: {mod}).",
        "status_copied": "Copied code to clipboard: {val}",
        "status_batch_done": "Checked {total} items: {ok} OK, {err} invalid.",
        "export_ok": "Saved file: {name}",
        "email_opened": "Opened default email client with the report.",
        "email_truncated": (
            "Report is long — full text copied to clipboard and email opened (paste Ctrl+V)."
        ),
        "email_err": "Failed to open email client.",
        "email_trunc_hint": (
            "\n\n[...truncated — full report copied to clipboard, paste with Ctrl+V]"
        ),
        "warn_invalid": "Enter a valid barcode first.",
        "warn_no_data": "No data available to export.",
        "confirm_clear": "Are you sure you want to clear all barcode history?",
        "json_win_title": "History — data/barcode_studio_history.json",
        "json_empty": "History JSON file does not exist yet or is empty.",
        "ok_tag": "OK",
        "miss_tag": "MISSING",
        "note_valid": "Valid ({mod} modules)",
        "rpt_title": "SAKS BETA — BARCODE REPORT",
        "rpt_generated": "Generated",
        "rpt_current": "CURRENT BARCODE",
        "rpt_batch": "BATCH VALIDATION",
        "rpt_history": "RECENT HISTORY",
    },
}


class BarcodeStudioApp:
    """Okno generatora i walidatora kodów kreskowych SAKS Beta."""

    def __init__(self, root: tk.Tk, lang: str = "pl") -> None:
        self.root = root
        self.lang = "en" if lang == "en" else "pl"
        self.store = _load_history_store()

        saved_opts = self.store.get("options", {})
        if not isinstance(saved_opts, dict):
            saved_opts = {}

        init_fmt = str(self.store.get("last_format") or "EAN-13")
        if init_fmt not in ("EAN-13", "EAN-8", "Code 128B"):
            init_fmt = "EAN-13"

        self.format_var = tk.StringVar(value=init_fmt)
        self.value_var = tk.StringVar(value=str(self.store.get("last_value") or "590123412345"))
        self.caption_var = tk.StringVar(value=str(self.store.get("last_caption") or ""))
        self.bar_width_var = tk.IntVar(value=max(1, min(6, int(saved_opts.get("bar_width", 3)))))
        self.bar_height_var = tk.IntVar(value=max(50, min(200, int(saved_opts.get("bar_height", 110)))))
        self.show_text_var = tk.BooleanVar(value=bool(saved_opts.get("show_text", True)))
        self.status_var = tk.StringVar(value="")

        self.current_encoded: dict = {"valid": False}
        self.batch_results: list[dict] = []
        self._batch_text_cache = ""

        self.root.title(self._t("win_title"))
        self.root.configure(bg="#f5f1e8")
        self.root.minsize(920, 660)
        _fit_and_center(self.root, 1080, 760)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._update_preview()
        self._populate_history()
        self._update_ready_status()

    def _t(self, key: str) -> str:
        return TEXTS[self.lang][key]

    def _persist_store(self, action: str) -> None:
        self.store["last_action"] = action
        self.store["last_format"] = self.format_var.get()
        self.store["last_value"] = self.value_var.get().strip()
        self.store["last_caption"] = self.caption_var.get().strip()
        self.store["options"] = {
            "bar_width": int(self.bar_width_var.get()),
            "bar_height": int(self.bar_height_var.get()),
            "show_text": bool(self.show_text_var.get()),
        }
        _save_history_store(self.store)

    def _build_ui(self) -> None:
        banner = tk.Frame(self.root, bg="#141e30", height=56, padx=16)
        banner.pack(side="top", fill="x")
        banner.pack_propagate(False)
        tk.Frame(self.root, bg="#e09f3e", height=2).pack(side="top", fill="x")

        tk.Label(
            banner,
            text=self._t("banner_title"),
            bg="#141e30",
            fg="#f8fafc",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(anchor="w", pady=(7, 0))
        tk.Label(
            banner,
            text=self._t("banner_sub"),
            bg="#141e30",
            fg="#cbd5e1",
            font=("TkDefaultFont", 8),
        ).pack(anchor="w")

        # Dolny pasek przycisków + status
        bottom = tk.Frame(self.root, bg="#ebe5d8", padx=12, pady=6)
        bottom.pack(side="bottom", fill="x")

        btn_row = tk.Frame(bottom, bg="#ebe5d8")
        btn_row.pack(side="top", fill="x", pady=(0, 4))

        tk.Button(
            btn_row,
            text=self._t("btn_close"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=10,
            command=self._on_close,
        ).pack(side="right", padx=(4, 0))
        tk.Button(
            btn_row,
            text=self._t("btn_lang"),
            bg="#e8eef7",
            fg="#1a4b8c",
            font=("Consolas", 8, "bold"),
            padx=8,
            command=self._toggle_language,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_email"),
            bg="#fef3c7",
            fg="#92400e",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._send_email_report,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_txt"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_txt,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_csv"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_csv,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_json"),
            bg="#4338ca",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_json,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_export_svg"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._export_svg,
        ).pack(side="right", padx=4)
        tk.Button(
            btn_row,
            text=self._t("btn_view_json"),
            bg="#fffdf9",
            fg="#334155",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._open_json_viewer,
        ).pack(side="left")

        tk.Label(
            bottom,
            textvariable=self.status_var,
            bg="#ebe5d8",
            fg="#334155",
            font=("Consolas", 8),
            anchor="w",
        ).pack(side="top", fill="x")

        body = tk.Frame(self.root, bg="#f5f1e8", padx=12, pady=8)
        body.pack(fill="both", expand=True)

        # Panel sterowania generatorem
        ctrl = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        ctrl.pack(fill="x", pady=(0, 6))

        r1 = tk.Frame(ctrl, bg="#fffdf9")
        r1.pack(fill="x", pady=(0, 5))

        tk.Label(
            r1,
            text=self._t("lbl_format"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(0, 4))
        fmt_cb = ttk.Combobox(
            r1,
            textvariable=self.format_var,
            values=["EAN-13", "EAN-8", "Code 128B"],
            width=11,
            state="readonly",
        )
        fmt_cb.pack(side="left", padx=(0, 10))
        fmt_cb.bind("<<ComboboxSelected>>", lambda _e: self._update_preview())

        tk.Label(
            r1,
            text=self._t("lbl_value"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
        ).pack(side="left", padx=(0, 4))
        val_entry = tk.Entry(
            r1,
            textvariable=self.value_var,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 10, "bold"),
            width=24,
        )
        val_entry.pack(side="left", padx=(0, 10))
        val_entry.bind("<KeyRelease>", lambda _e: self._update_preview())

        tk.Label(
            r1,
            text=self._t("lbl_caption"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8),
        ).pack(side="left", padx=(0, 4))
        cap_entry = tk.Entry(
            r1,
            textvariable=self.caption_var,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 9),
        )
        cap_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        cap_entry.bind("<KeyRelease>", lambda _e: self._update_preview())

        tk.Button(
            r1,
            text=self._t("btn_copy_val"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._copy_current_code,
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            r1,
            text=self._t("btn_generate"),
            bg="#1a4b8c",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=12,
            command=self._generate_and_save,
        ).pack(side="left")

        r2 = tk.Frame(ctrl, bg="#fffdf9")
        r2.pack(fill="x")

        tk.Label(
            r2, text=self._t("lbl_width"), bg="#fffdf9", fg="#64748b", font=("TkDefaultFont", 8)
        ).pack(side="left", padx=(0, 4))
        tk.Spinbox(
            r2,
            from_=1,
            to=6,
            textvariable=self.bar_width_var,
            width=4,
            font=("Consolas", 8),
            command=self._update_preview,
        ).pack(side="left", padx=(0, 12))

        tk.Label(
            r2, text=self._t("lbl_height"), bg="#fffdf9", fg="#64748b", font=("TkDefaultFont", 8)
        ).pack(side="left", padx=(0, 4))
        tk.Spinbox(
            r2,
            from_=50,
            to=200,
            increment=10,
            textvariable=self.bar_height_var,
            width=5,
            font=("Consolas", 8),
            command=self._update_preview,
        ).pack(side="left", padx=(0, 12))

        tk.Checkbutton(
            r2,
            text=self._t("chk_text"),
            variable=self.show_text_var,
            bg="#fffdf9",
            activebackground="#fffdf9",
            font=("TkDefaultFont", 8),
            command=self._update_preview,
        ).pack(side="left")

        self.info_badge_var = tk.StringVar(value="")
        tk.Label(
            r2,
            textvariable=self.info_badge_var,
            bg="#fffdf9",
            fg="#2b5b44",
            font=("Consolas", 8, "bold"),
        ).pack(side="right")

        # Podgląd Canvas
        prev_card = tk.Frame(
            body,
            bg="#fffdf9",
            highlightbackground="#d6cfc2",
            highlightthickness=1,
            padx=10,
            pady=6,
        )
        prev_card.pack(fill="x", pady=(0, 6))
        tk.Label(
            prev_card,
            text=self._t("preview_title"),
            bg="#fffdf9",
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.preview_canvas = tk.Canvas(
            prev_card,
            height=190,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#e2e8f0",
        )
        self.preview_canvas.pack(fill="x")
        self.preview_canvas.bind("<Configure>", lambda _e: self._draw_preview())

        # Zakładki: Walidacja wsadowa + Historia
        notebook = ttk.Notebook(body)
        notebook.pack(fill="both", expand=True)

        tab_batch = tk.Frame(notebook, bg="#fffdf9", padx=10, pady=8)
        tab_hist = tk.Frame(notebook, bg="#fffdf9", padx=10, pady=8)
        notebook.add(tab_batch, text=self._t("tab_batch"))
        notebook.add(tab_hist, text=self._t("tab_history"))

        # --- Zakładka Walidator listy ---
        batch_left = tk.Frame(tab_batch, bg="#fffdf9", width=260)
        batch_left.pack(side="left", fill="y", padx=(0, 10))
        batch_left.pack_propagate(False)

        tk.Label(
            batch_left,
            text=self._t("batch_hint"),
            bg="#fffdf9",
            fg="#64748b",
            font=("TkDefaultFont", 8),
            wraplength=250,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        self.batch_text = tk.Text(
            batch_left,
            height=8,
            bg="#f8fafc",
            fg="#141e30",
            font=("Consolas", 9),
        )
        self.batch_text.pack(fill="both", expand=True, pady=(0, 5))
        if self._batch_text_cache:
            self.batch_text.insert("1.0", self._batch_text_cache)

        b_btns = tk.Frame(batch_left, bg="#fffdf9")
        b_btns.pack(fill="x")
        tk.Button(
            b_btns,
            text=self._t("btn_load_batch"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=6,
            command=self._load_batch_file,
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            b_btns,
            text=self._t("btn_clear_batch"),
            bg="#fef2f2",
            fg="#991b1b",
            font=("TkDefaultFont", 8),
            padx=6,
            command=self._clear_batch,
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            b_btns,
            text=self._t("btn_check_batch"),
            bg="#2b5b44",
            fg="#ffffff",
            font=("TkDefaultFont", 8, "bold"),
            padx=8,
            command=self._run_batch_validation,
        ).pack(side="right")

        batch_right = tk.Frame(tab_batch, bg="#fffdf9")
        batch_right.pack(side="left", fill="both", expand=True)

        by_scroll = tk.Scrollbar(batch_right, orient="vertical")
        self.batch_tree = ttk.Treeview(
            batch_right,
            columns=("input", "fmt", "status", "check", "note"),
            show="headings",
            yscrollcommand=by_scroll.set,
        )
        by_scroll.config(command=self.batch_tree.yview)
        for col, lbl_key, w, anchor, stretch in [
            ("input", "col_input", 150, "w", False),
            ("fmt", "col_fmt", 84, "center", False),
            ("status", "col_status", 68, "center", False),
            ("check", "col_check", 74, "center", False),
            ("note", "col_note", 220, "w", True),
        ]:
            self.batch_tree.heading(col, text=self._t(lbl_key))
            self.batch_tree.column(col, width=w, anchor=anchor, stretch=stretch)

        self.batch_tree.tag_configure("OK", background="#f0fdf4", foreground="#166534")
        self.batch_tree.tag_configure("ERROR", background="#fef2f2", foreground="#991b1b")
        self.batch_tree.bind("<<TreeviewSelect>>", self._on_select_batch_row)

        by_scroll.pack(side="right", fill="y")
        self.batch_tree.pack(side="left", fill="both", expand=True)
        self._populate_batch_tree()

        # --- Zakładka Historia JSON ---
        h_hdr = tk.Frame(tab_hist, bg="#fffdf9")
        h_hdr.pack(fill="x", pady=(0, 4))
        tk.Button(
            h_hdr,
            text=self._t("btn_clear_hist"),
            bg="#fef2f2",
            fg="#991b1b",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._clear_history,
        ).pack(side="right", padx=(4, 0))
        tk.Button(
            h_hdr,
            text=self._t("btn_del_hist"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8),
            padx=8,
            command=self._delete_history_entry,
        ).pack(side="right")

        h_frame = tk.Frame(tab_hist, bg="#fffdf9")
        h_frame.pack(fill="both", expand=True)
        hy_scroll = tk.Scrollbar(h_frame, orient="vertical")
        self.hist_tree = ttk.Treeview(
            h_frame,
            columns=("date", "fmt", "val", "check", "caption"),
            show="headings",
            yscrollcommand=hy_scroll.set,
        )
        hy_scroll.config(command=self.hist_tree.yview)
        for col, lbl_key, w, anchor, stretch in [
            ("date", "col_date", 140, "center", False),
            ("fmt", "col_fmt", 90, "center", False),
            ("val", "col_input", 170, "w", False),
            ("check", "col_check", 74, "center", False),
            ("caption", "col_caption", 260, "w", True),
        ]:
            self.hist_tree.heading(col, text=self._t(lbl_key))
            self.hist_tree.column(col, width=w, anchor=anchor, stretch=stretch)

        self.hist_tree.tag_configure("odd", background="#f8fafc")
        self.hist_tree.tag_configure("even", background="#ffffff")
        self.hist_tree.bind("<<TreeviewSelect>>", self._on_select_history_row)

        hy_scroll.pack(side="right", fill="y")
        self.hist_tree.pack(side="left", fill="both", expand=True)

    def _update_ready_status(self) -> None:
        state = self._t("ok_tag") if HISTORY_JSON_PATH.is_file() else self._t("miss_tag")
        self.status_var.set(
            self._t("status_ready").format(
                path="data/barcode_studio_history.json", state=state
            )
        )

    def _update_preview(self) -> None:
        fmt = self.format_var.get()
        val = self.value_var.get()
        enc = encode_barcode(fmt, val)
        self.current_encoded = enc
        if enc["valid"]:
            self.info_badge_var.set(
                f"{enc['format']}  |  {enc['value']}  |  chk: {enc['check_digit']}  |  {enc['modules']} mod."
            )
        else:
            msg = enc["error_pl"] if self.lang == "pl" else enc["error_en"]
            self.info_badge_var.set(msg)
        self._draw_preview()

    def _draw_preview(self) -> None:
        c = self.preview_canvas
        c.delete("all")
        cw = max(320, c.winfo_width())
        ch = max(140, c.winfo_height())
        enc = self.current_encoded
        if not enc.get("valid"):
            msg = (
                enc.get("error_pl" if self.lang == "pl" else "error_en")
                or self._t("preview_invalid")
            )
            c.create_text(cw / 2, ch / 2, text=msg, fill="#991b1b", font=("TkDefaultFont", 10))
            return

        bits = enc["bits"]
        n_mod = len(bits)
        bar_w = max(1, min(6, int(self.bar_width_var.get())))
        bar_h = max(40, min(ch - 52, int(self.bar_height_var.get())))
        total_w = n_mod * bar_w
        # Jeśli pasek jest szerszy niż okno, skalujemy go płynnie, żeby cały kod był widoczny
        scale = min(1.0, (cw - 40) / max(1, total_w))
        eff_w = bar_w * scale
        draw_w = n_mod * eff_w
        x0 = (cw - draw_w) / 2
        caption = self.caption_var.get().strip()
        y0 = 26 if caption else 18

        if caption:
            c.create_text(
                cw / 2, 13, text=caption, fill="#141e30", font=("Consolas", 9, "bold")
            )

        for start, width in _bits_to_runs(bits):
            rx0 = x0 + start * eff_w
            rx1 = rx0 + width * eff_w
            c.create_rectangle(rx0, y0, rx1, y0 + bar_h, fill="#000000", outline="")

        if self.show_text_var.get():
            c.create_text(
                cw / 2,
                y0 + bar_h + 15,
                text=enc["value"],
                fill="#000000",
                font=("Consolas", 12, "bold"),
            )

    def _generate_and_save(self) -> None:
        self._update_preview()
        enc = self.current_encoded
        if not enc.get("valid"):
            msg = (
                enc.get("error_pl" if self.lang == "pl" else "error_en")
                or self._t("warn_invalid")
            )
            messagebox.showwarning("SAKS Beta", msg, parent=self.root)
            return

        self.value_var.set(enc["value"])
        entry = {
            "timestamp": _now_str(),
            "format": enc["format"],
            "value": enc["value"],
            "check_digit": enc["check_digit"],
            "modules": enc["modules"],
            "caption": self.caption_var.get().strip(),
        }
        hist = [h for h in self.store.get("history", []) if isinstance(h, dict)]
        hist.insert(0, entry)
        self.store["history"] = hist[:MAX_HISTORY_ENTRIES]
        self._persist_store("generate")
        self._populate_history()
        self.status_var.set(
            self._t("status_generated").format(
                fmt=enc["format"],
                val=enc["value"],
                chk=enc["check_digit"],
                mod=enc["modules"],
            )
        )

    def _copy_current_code(self) -> None:
        val = self.current_encoded.get("value") if self.current_encoded.get("valid") else self.value_var.get().strip()
        if not val:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(val)
        self.root.update()
        self.status_var.set(self._t("status_copied").format(val=val))

    def _load_batch_file(self) -> None:
        chosen = filedialog.askopenfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            filetypes=[("TXT / CSV", "*.txt *.csv"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            raw = Path(chosen).read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)
            return
        items: list[str] = []
        for line in raw.splitlines():
            s = line.strip()
            if not s:
                continue
            first_col = re.split(r"[;,\t]", s, maxsplit=1)[0].strip()
            if first_col:
                items.append(first_col)
        self.batch_text.delete("1.0", tk.END)
        self.batch_text.insert("1.0", "\n".join(items))
        self._run_batch_validation()

    def _clear_batch(self) -> None:
        self.batch_text.delete("1.0", tk.END)
        self.batch_results = []
        self._populate_batch_tree()

    def _run_batch_validation(self) -> None:
        raw = self.batch_text.get("1.0", tk.END)
        fmt = self.format_var.get()
        results: list[dict] = []
        ok_cnt = 0
        err_cnt = 0
        for line in raw.splitlines():
            val = line.strip()
            if not val:
                continue
            enc = encode_barcode(fmt, val)
            if enc["valid"]:
                ok_cnt += 1
                results.append(
                    {
                        "input": val,
                        "format": enc["format"],
                        "status": "OK",
                        "check": enc["check_digit"],
                        "value": enc["value"],
                        "note_pl": self._t("note_valid").format(mod=enc["modules"]),
                        "note_en": TEXTS["en"]["note_valid"].format(mod=enc["modules"]),
                    }
                )
            else:
                err_cnt += 1
                results.append(
                    {
                        "input": val,
                        "format": fmt,
                        "status": "ERROR",
                        "check": enc.get("expected", "—"),
                        "value": val,
                        "note_pl": enc["error_pl"],
                        "note_en": enc["error_en"],
                    }
                )
        self.batch_results = results
        self._populate_batch_tree()
        self._persist_store("batch_validate")
        self.status_var.set(
            self._t("status_batch_done").format(total=len(results), ok=ok_cnt, err=err_cnt)
        )

    def _populate_batch_tree(self) -> None:
        for item in self.batch_tree.get_children():
            self.batch_tree.delete(item)
        for idx, res in enumerate(self.batch_results):
            note = res["note_pl"] if self.lang == "pl" else res["note_en"]
            st_lbl = self._t("status_ok") if res["status"] == "OK" else self._t("status_err")
            self.batch_tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(res["input"], res["format"], st_lbl, res["check"], note),
                tags=(res["status"],),
            )

    def _on_select_batch_row(self, _event: tk.Event) -> None:
        sel = self.batch_tree.selection()
        if not sel:
            return
        try:
            row = self.batch_results[int(sel[0])]
        except (ValueError, IndexError):
            return
        self.format_var.set(row["format"])
        self.value_var.set(row["input"])
        self._update_preview()

    def _populate_history(self) -> None:
        for item in self.hist_tree.get_children():
            self.hist_tree.delete(item)
        hist = [h for h in self.store.get("history", []) if isinstance(h, dict)]
        for idx, entry in enumerate(hist):
            tag = "even" if idx % 2 == 0 else "odd"
            self.hist_tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=(
                    entry.get("timestamp", "—"),
                    entry.get("format", "—"),
                    entry.get("value", "—"),
                    entry.get("check_digit", "—"),
                    entry.get("caption", ""),
                ),
                tags=(tag,),
            )

    def _on_select_history_row(self, _event: tk.Event) -> None:
        sel = self.hist_tree.selection()
        if not sel:
            return
        try:
            idx = int(sel[0])
            entry = self.store["history"][idx]
        except (ValueError, IndexError, KeyError):
            return
        self.format_var.set(str(entry.get("format") or "EAN-13"))
        self.value_var.set(str(entry.get("value") or ""))
        self.caption_var.set(str(entry.get("caption") or ""))
        self._update_preview()

    def _delete_history_entry(self) -> None:
        sel = self.hist_tree.selection()
        if not sel:
            return
        try:
            idx = int(sel[0])
            del self.store["history"][idx]
        except (ValueError, IndexError, KeyError):
            return
        self._persist_store("delete")
        self._populate_history()

    def _clear_history(self) -> None:
        if not self.store.get("history"):
            return
        if not messagebox.askyesno("SAKS Beta", self._t("confirm_clear"), parent=self.root):
            return
        self.store["history"] = []
        self._persist_store("clear")
        self._populate_history()

    def _export_svg(self) -> None:
        self._update_preview()
        if not self.current_encoded.get("valid"):
            messagebox.showwarning("SAKS Beta", self._t("warn_invalid"), parent=self.root)
            return
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", self.current_encoded["value"])[:40] or "barcode"
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".svg",
            initialfile=f"barcode_{safe_name}.svg",
            filetypes=[("SVG", "*.svg"), ("All files", "*.*")],
        )
        if not chosen:
            return
        svg_text = build_barcode_svg(
            self.current_encoded,
            caption=self.caption_var.get().strip(),
            bar_width=max(1, int(self.bar_width_var.get())),
            bar_height=max(50, int(self.bar_height_var.get())),
            show_text=bool(self.show_text_var.get()),
        )
        try:
            Path(chosen).write_text(svg_text, encoding="utf-8")
            self._persist_store("export_svg")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _build_report_text(self) -> str:
        lines = [
            "================================================================",
            f"  {self._t('rpt_title')}",
            f"  {self._t('rpt_generated')}: {_now_str()}",
            "================================================================",
            "",
        ]
        if self.current_encoded.get("valid"):
            enc = self.current_encoded
            lines.extend(
                [
                    f"[{self._t('rpt_current')}]",
                    f"- Format: {enc['format']}",
                    f"- Code: {enc['value']}",
                    f"- Check: {enc['check_digit']}",
                    f"- Modules: {enc['modules']}",
                ]
            )
            if self.caption_var.get().strip():
                lines.append(f"- Caption: {self.caption_var.get().strip()}")
            lines.append("")

        if self.batch_results:
            lines.append(f"[{self._t('rpt_batch')}]")
            for res in self.batch_results:
                note = res["note_pl"] if self.lang == "pl" else res["note_en"]
                lines.append(
                    f"- [{res['status']}] {res['format']} | {res['input']} | chk={res['check']} | {note}"
                )
            lines.append("")

        hist = self.store.get("history", [])[:10]
        if hist:
            lines.append(f"[{self._t('rpt_history')}]")
            for e in hist:
                lines.append(
                    f"- {e.get('timestamp', '—')} | {e.get('format', '—')} | "
                    f"{e.get('value', '—')} | {e.get('caption', '')}"
                )
        return "\n".join(lines) + "\n"

    def _export_txt(self) -> None:
        if not self.current_encoded.get("valid") and not self.batch_results and not self.store.get("history"):
            messagebox.showinfo("SAKS Beta", self._t("warn_no_data"), parent=self.root)
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".txt",
            initialfile="saks_barcode_report.txt",
            filetypes=[("Text", "*.txt"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            Path(chosen).write_text(self._build_report_text(), encoding="utf-8")
            self._persist_store("export_txt")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_csv(self) -> None:
        rows_source = self.batch_results if self.batch_results else self.store.get("history", [])
        if not rows_source:
            messagebox.showinfo("SAKS Beta", self._t("warn_no_data"), parent=self.root)
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".csv",
            initialfile="saks_barcodes.csv",
            filetypes=[("CSV", "*.csv"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            with open(chosen, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                if self.batch_results:
                    writer.writerow(["input", "format", "status", "check_digit", "note"])
                    for r in self.batch_results:
                        note = r["note_pl"] if self.lang == "pl" else r["note_en"]
                        writer.writerow([r["input"], r["format"], r["status"], r["check"], note])
                else:
                    writer.writerow(["timestamp", "format", "value", "check_digit", "modules", "caption"])
                    for e in self.store.get("history", []):
                        writer.writerow(
                            [
                                e.get("timestamp", ""),
                                e.get("format", ""),
                                e.get("value", ""),
                                e.get("check_digit", ""),
                                e.get("modules", ""),
                                e.get("caption", ""),
                            ]
                        )
            self._persist_store("export_csv")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _export_json(self) -> None:
        if not self.store.get("history") and not self.batch_results:
            messagebox.showinfo("SAKS Beta", self._t("warn_no_data"), parent=self.root)
            return
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            initialdir=str(DATA_DIR),
            defaultextension=".json",
            initialfile="saks_barcodes.json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not chosen:
            return
        payload = dict(self.store)
        if self.batch_results:
            payload["last_batch_results"] = self.batch_results
        try:
            Path(chosen).write_text(
                json.dumps(payload, indent=4, ensure_ascii=False), encoding="utf-8"
            )
            self._persist_store("export_json")
            messagebox.showinfo(
                "SAKS Beta",
                self._t("export_ok").format(name=Path(chosen).name),
                parent=self.root,
            )
        except OSError as err:
            messagebox.showerror("SAKS Beta", str(err), parent=self.root)

    def _send_email_report(self) -> None:
        if not self.current_encoded.get("valid") and not self.batch_results and not self.store.get("history"):
            messagebox.showinfo("SAKS Beta", self._t("warn_no_data"), parent=self.root)
            return
        report_txt = self._build_report_text()
        subject = (
            f"SAKS Beta — Barcode ({datetime.now().strftime('%Y-%m-%d')})"
        )
        enc_subj = quote(subject, safe="")
        hint = self._t("email_trunc_hint")

        max_url_len = 1850
        full_url = f"mailto:?subject={enc_subj}&body={quote(report_txt, safe='')}"
        truncated = len(full_url) > max_url_len

        if truncated:
            self.root.clipboard_clear()
            self.root.clipboard_append(report_txt)
            self.root.update()
            prefix_len = len(f"mailto:?subject={enc_subj}&body=") + len(quote(hint, safe=""))
            low, high = 0, len(report_txt)
            best = ""
            while low <= high:
                mid = (low + high) // 2
                cand = report_txt[:mid]
                if prefix_len + len(quote(cand, safe="")) <= max_url_len:
                    best = cand
                    low = mid + 1
                else:
                    high = mid - 1
            mailto_url = f"mailto:?subject={enc_subj}&body={quote(best + hint, safe='')}"
        else:
            mailto_url = full_url

        try:
            webbrowser.open(mailto_url)
            self._persist_store("email")
            self.status_var.set(
                self._t("email_truncated") if truncated else self._t("email_opened")
            )
        except (OSError, webbrowser.Error, tk.TclError):
            self.status_var.set(self._t("email_err"))

    def _open_json_viewer(self) -> None:
        win = tk.Toplevel(self.root)
        win.title(self._t("json_win_title"))
        win.configure(bg="#f5f1e8")
        _fit_and_center(win, 680, 480)
        win.transient(self.root)

        frame = tk.Frame(win, bg="#f5f1e8", padx=10, pady=10)
        frame.pack(fill="both", expand=True)

        y_scroll = tk.Scrollbar(frame, orient="vertical")
        txt = tk.Text(
            frame,
            wrap="none",
            bg="#fffdf9",
            fg="#141e30",
            font=("Consolas", 9),
            yscrollcommand=y_scroll.set,
        )
        y_scroll.config(command=txt.yview)
        y_scroll.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)

        if HISTORY_JSON_PATH.is_file():
            try:
                content = HISTORY_JSON_PATH.read_text(encoding="utf-8")
            except OSError as err:
                content = str(err)
        else:
            content = self._t("json_empty")

        txt.insert("1.0", content)
        txt.configure(state="disabled")

        tk.Button(
            win,
            text=self._t("btn_close"),
            bg="#e7e0d2",
            fg="#141e30",
            font=("TkDefaultFont", 8, "bold"),
            padx=12,
            command=win.destroy,
        ).pack(pady=(0, 8))

    def _toggle_language(self) -> None:
        self._batch_text_cache = self.batch_text.get("1.0", tk.END).rstrip("\n")
        self.lang = "en" if self.lang == "pl" else "pl"
        for child in self.root.winfo_children():
            child.destroy()
        self.root.title(self._t("win_title"))
        self._build_ui()
        self._update_preview()
        self._populate_history()
        self._update_ready_status()

    def _on_close(self) -> None:
        self._persist_store("close")
        self.root.destroy()


if __name__ == "__main__":
    if not os.environ.get("SAKS_SESSION_KEY"):
        _guard_root = tk.Tk()
        _guard_root.withdraw()
        if messagebox.askyesno(
            "SAKS Beta", "Czy uruchomić login.py? / Do you want to run login.py?"
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen(  # nosec B603
                    [sys.executable, str(_login)], cwd=str(_login.parent)
                )
            else:
                messagebox.showerror(
                    "SAKS Beta", "Nie znaleziono login.py / Could not find login.py."
                )
        _guard_root.destroy()
        sys.exit()

    _app_root = tk.Tk()
    BarcodeStudioApp(_app_root, lang=_detect_initial_lang())
    _app_root.mainloop()