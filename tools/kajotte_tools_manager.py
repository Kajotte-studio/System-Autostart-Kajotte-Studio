#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta kajotte-studio-tools Manager & Live Preview
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library (optional: kajotte-studio-tools for live preview)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import codecs
import importlib
import importlib.metadata
import importlib.util
import json
import os
import queue
import re
import shlex
import subprocess  # nosec B404
import sys
import sysconfig
import threading
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

try:
    import tomllib
except ImportError:
    tomllib = None

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME, SITE_URL

# Bezpośredni opcjonalny import pakietu (moduł działa też przed jego instalacją).
try:
    import kajotte_tools
except ImportError:
    kajotte_tools = None

PACKAGE_NAME = "kajotte-studio-tools"
IMPORT_NAME = "kajotte_tools"
PYPI_JSON_URL = f"https://pypi.org/pypi/{PACKAGE_NAME}/json"
PYPI_PROJECT_URL = f"https://pypi.org/project/{PACKAGE_NAME}/"
GITHUB_PROFILE_URL = "https://github.com/Kajotte-studio"
# Używane wyłącznie jako punkt startowy, jeśli PyPI ani lokalne metadane nie podają URL GitHub.
BOOTSTRAP_REPO_URL = "https://github.com/Kajotte-studio/Python-colors"

REQUEST_TIMEOUT_SEC = 12
MAX_HTTP_BYTES = 4 * 1024 * 1024
MAX_API_ITEMS = 500

VERSION_RE = re.compile(
    r"^v?(\d+(?:\.\d+)*)"
    r"(?:(a|b|rc)(\d+))?"
    r"(?:\.post(\d+))?"
    r"(?:\.dev(\d+))?$",
    re.IGNORECASE,
)
GITHUB_PATH_RE = re.compile(r"^/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
CODE_BLOCK_RE = re.compile(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
ANSI_SEQ_RE = re.compile(r"\x1b\[([0-9;?]*)([ -/]*[@-~])")
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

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

ANSI_STD_FG = (
    "#1e293b", "#f87171", "#34d399", "#fbbf24",
    "#60a5fa", "#c084fc", "#22d3ee", "#e5e7eb",
)
ANSI_BRIGHT_FG = (
    "#64748b", "#fca5a5", "#6ee7b7", "#fde68a",
    "#93c5fd", "#d8b4fe", "#67e8f9", "#ffffff",
)
ANSI_STD_BG = (
    "#0f172a", "#7f1d1d", "#065f46", "#78350f",
    "#1e3a8a", "#581c87", "#155e75", "#475569",
)
ANSI_BRIGHT_BG = (
    "#334155", "#b91c1c", "#047857", "#b45309",
    "#2563eb", "#7e22ce", "#0e7490", "#94a3b8",
)
XTERM_BASE_16 = (
    "#000000", "#800000", "#008000", "#808000",
    "#000080", "#800080", "#008080", "#c0c0c0",
    "#808080", "#ff0000", "#00ff00", "#ffff00",
    "#0000ff", "#ff00ff", "#00ffff", "#ffffff",
)

TRANSLATIONS = {
    "pl": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — kajotte-studio-tools",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — KAJOTTE-STUDIO-TOOLS",
        "header_sub": "Dane na żywo z repozytorium i PyPI + import i podgląd ANSI (GPLv3)",
        "lang_btn": "EN",
        "lbl_repo": "GitHub:",
        "btn_refresh_all": "Odśwież z GitHub i PyPI",
        "btn_install": "Zainstaluj",
        "btn_upgrade": "Aktualizuj",
        "btn_copy_cmd": "Kopiuj pip",
        "btn_close": "Zamknij",
        "btn_open_repo": "Otwórz GitHub",
        "btn_open_pypi": "Otwórz PyPI",
        "btn_copy_url": "Kopiuj",
        "btn_open": "Otwórz",
        "btn_copy_snippet": "Kopiuj przykład z README",
        "btn_refresh_preview": "Odśwież podgląd",
        "btn_test_selected": "Testuj zaznaczone",
        "btn_stop_demo": "Zatrzymaj",
        "lbl_sample": "Tekst testowy:",
        "sample_default": "SAKS Beta • kajotte_tools",
        "card_installed": "Zainstalowana wersja",
        "card_latest": "Najnowsza (PyPI / GitHub)",
        "card_status": "Status",
        "card_import": "Import kajotte_tools",
        "tab_status": "Status i log",
        "tab_preview": "Podgląd na żywo",
        "tab_repo": "README i wydanie",
        "tab_links": "Linki z GitHub i PyPI",
        "not_installed": "Brak",
        "checking": "Pobieranie…",
        "unknown": "—",
        "imp_ok": "OK (załadowano)",
        "imp_missing": "Brak pakietu",
        "env_venv": "venv (izolowane)",
        "env_pep668": "system (PEP 668)",
        "env_system": "systemowe",
        "st_up_to_date": "Aktualna",
        "st_update_available": "Dostępna aktualizacja",
        "st_not_installed": "Nie zainstalowano",
        "st_ahead": "Nowsza niż zdalna",
        "st_offline": "Brak połączenia",
        "st_unchecked": "Niesprawdzono online",
        "st_unknown": "Nieznany status",
        "meta_package": "Pakiet PyPI:",
        "meta_env": "Środowisko:",
        "meta_python": "Twój Python:",
        "meta_requires_python": "Wymagany Python:",
        "meta_license": "Licencja:",
        "meta_released": "Wydanie:",
        "meta_pip": "Narzędzie pip:",
        "meta_pip_ok": "dostępny",
        "meta_pip_missing": "brak",
        "meta_deps": "Zależności (GitHub):",
        "meta_location": "Lokalizacja:",
        "meta_interpreter": "Interpreter:",
        "meta_summary": "Opis (GitHub / PyPI):",
        "meta_command": "Komenda pip:",
        "col_kind": "Typ",
        "col_name": "Nazwa / Atrybut",
        "kind_const_ansi": "KOLOR",
        "kind_const_hex": "HEX",
        "kind_class": "KLASA",
        "kind_function": "FUNKCJA",
        "kind_module": "MODUŁ",
        "release_heading": "Najnowsze wydanie / tag z repozytorium",
        "readme_heading": "README prosto z repozytorium (fallback: opis z PyPI)",
        "readme_empty": "Brak pobranego README. Kliknij „Odśwież z GitHub i PyPI” albo sprawdź log błędów.",
        "release_empty": "Brak opublikowanego wydania lub tagu (albo repozytorium jest nieosiągalne).",
        "links_empty": "Brak linków do wyświetlenia. Kliknij „Odśwież z GitHub i PyPI”.",
        "links_source_repo": "Źródło: repozytorium GitHub",
        "links_source_pypi": "Źródło: metadane PyPI",
        "links_source_local": "Źródło: zainstalowany pakiet",
        "links_source_base": "Źródło: nawigacja ekosystemu",
        "preview_no_pkg": (
            "Pakiet kajotte_tools nie jest jeszcze zainstalowany w tym interpreterze.\n"
            "Kliknij „Zainstaluj”, aby pobrać go przez pip i uruchomić żywy podgląd kolorów, paska postępu oraz timera."
        ),
        "preview_colors_hdr": "=== WYKRYTE KOLORY / STYLE ANSI (RENDER NA ŻYWO) ===",
        "preview_hex_hdr": "=== WYKRYTE STAŁE HEX ===",
        "preview_no_colors": "Nie wykryto stałych tekstowych ANSI ani HEX w publicznym API pakietu.",
        "preview_bar_hdr": "=== PODGLĄD PASKA POSTĘPU ({name}) ===",
        "preview_timer_hdr": "=== PODGLĄD TIMERA ({name}) ===",
        "preview_select_hint": "Zaznacz (lub kliknij dwukrotnie) pozycję po lewej, aby ją opisać i przetestować.",
        "status_ready": "Gotowy.",
        "status_checking": "Pobieranie danych z PyPI i repozytorium GitHub…",
        "status_checked": "Zaktualizowano z GitHub i PyPI • Status: {status}.",
        "status_check_warn": "Pobrano częściowo — sprawdź log w zakładce „Status i log”.",
        "status_copied_cmd": "Skopiowano komendę pip.",
        "status_copied_url": "Skopiowano link.",
        "status_copied_snippet": "Skopiowano przykład kodu z README.",
        "status_no_snippet": "README nie zawiera bloku kodu Python.",
        "status_opened": "Otwarto: {url}",
        "status_open_err": "Nie udało się otworzyć linku: {err}",
        "status_installing": "Uruchamianie pip…",
        "status_install_ok": "Operacja pip zakończona pomyślnie — odświeżam podgląd.",
        "status_install_fail": "pip zakończył się błędem (kod {code}).",
        "status_pip_missing": "Brak modułu pip w tym interpreterze Python.",
        "status_pep668_warn": "Środowisko systemowe chronione przez PEP 668 — zalecane użycie venv.",
        "status_busy": "Trwa operacja w tle. Poczekaj lub kliknij Zatrzymaj.",
        "status_demo_running": "Uruchamianie podglądu na żywo…",
        "status_demo_done": "Podgląd zakończony (kod {code}).",
        "status_demo_stopped": "Zatrzymano podgląd.",
        "status_select_item": "Zaznacz najpierw pozycję na liście API po lewej.",
        "dialog_confirm_title": "Potwierdzenie pip",
        "dialog_confirm_install": "Zainstalować {pkg} w tym środowisku Python?\n\n{cmd}",
        "dialog_confirm_upgrade": "Zaktualizować {pkg} ({cur} → {new})?\n\n{cmd}",
        "dialog_confirm_pep668": (
            "Wykryto środowisko systemowe PEP 668 (EXTERNALLY-MANAGED).\n"
            "Moduł nie używa --break-system-packages — zalecane jest venv.\n\n"
            "Czy mimo to uruchomić:\n{cmd} ?"
        ),
        "dialog_close_title": "Operacja w toku",
        "dialog_close_busy": "Proces w tle nadal działa. Przerwać i zamknąć okno?",
        "dialog_err_title": "Błąd",
        "log_start": ">> Start odświeżania źródeł (PyPI + GitHub)…",
        "log_pypi_ok": ">> PyPI OK: wersja {ver} (wydanie: {date})",
        "log_pypi_err": ">> PyPI BŁĄD: {err}",
        "log_repo_ok": ">> GitHub OK: {url} (gałąź: {branch}, gwiazdki: {stars})",
        "log_repo_err": ">> GitHub BŁĄD: {err}",
        "log_rel_ok": ">> GitHub release/tag OK: {tag} ({date})",
        "log_rel_err": ">> GitHub release UWAGA: {err}",
        "log_readme_ok": ">> README OK ({src}, {size} znaków)",
        "log_readme_err": ">> README UWAGA: {err}",
        "log_pyproject_ok": ">> pyproject.toml OK (wersja: {ver})",
        "log_cmd": ">> Uruchamiam: {cmd}",
        "log_done": ">> Zakończono z kodem: {code}",
        "cli_missing_tk": "Uwaga: brak tkinter — uruchamiam tryb konsolowy.",
        "cli_cancelled": "Anulowano instalację.",
        "cli_prompt_upgrade": "Uruchomić: {cmd} ? [t/N]: ",
    },
    "en": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — kajotte-studio-tools",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — KAJOTTE-STUDIO-TOOLS",
        "header_sub": "Live repository & PyPI metadata + direct import & ANSI preview (GPLv3)",
        "lang_btn": "PL",
        "lbl_repo": "GitHub:",
        "btn_refresh_all": "Refresh GitHub & PyPI",
        "btn_install": "Install",
        "btn_upgrade": "Upgrade",
        "btn_copy_cmd": "Copy pip",
        "btn_close": "Close",
        "btn_open_repo": "Open GitHub",
        "btn_open_pypi": "Open PyPI",
        "btn_copy_url": "Copy",
        "btn_open": "Open",
        "btn_copy_snippet": "Copy README snippet",
        "btn_refresh_preview": "Refresh preview",
        "btn_test_selected": "Test selected",
        "btn_stop_demo": "Stop",
        "lbl_sample": "Sample text:",
        "sample_default": "SAKS Beta • kajotte_tools",
        "card_installed": "Installed version",
        "card_latest": "Latest (PyPI / GitHub)",
        "card_status": "Status",
        "card_import": "Import kajotte_tools",
        "tab_status": "Status & Log",
        "tab_preview": "Live Preview",
        "tab_repo": "README & Release",
        "tab_links": "GitHub & PyPI Links",
        "not_installed": "Missing",
        "checking": "Fetching…",
        "unknown": "—",
        "imp_ok": "OK (loaded)",
        "imp_missing": "Not installed",
        "env_venv": "venv (isolated)",
        "env_pep668": "system (PEP 668)",
        "env_system": "system",
        "st_up_to_date": "Up to date",
        "st_update_available": "Update available",
        "st_not_installed": "Not installed",
        "st_ahead": "Newer than remote",
        "st_offline": "Offline",
        "st_unchecked": "Not checked online",
        "st_unknown": "Unknown status",
        "meta_package": "PyPI package:",
        "meta_env": "Environment:",
        "meta_python": "Your Python:",
        "meta_requires_python": "Requires Python:",
        "meta_license": "License:",
        "meta_released": "Released:",
        "meta_pip": "pip tool:",
        "meta_pip_ok": "available",
        "meta_pip_missing": "missing",
        "meta_deps": "Dependencies (GitHub):",
        "meta_location": "Location:",
        "meta_interpreter": "Interpreter:",
        "meta_summary": "Summary (GitHub / PyPI):",
        "meta_command": "pip command:",
        "col_kind": "Kind",
        "col_name": "Name / Attribute",
        "kind_const_ansi": "COLOR",
        "kind_const_hex": "HEX",
        "kind_class": "CLASS",
        "kind_function": "FUNC",
        "kind_module": "MODULE",
        "release_heading": "Latest release / tag from repository",
        "readme_heading": "README live from repository (fallback: PyPI description)",
        "readme_empty": "No README fetched yet. Click “Refresh GitHub & PyPI” or inspect the log.",
        "release_empty": "No published release or tag found (or repository unreachable).",
        "links_empty": "No links loaded yet. Click “Refresh GitHub & PyPI”.",
        "links_source_repo": "Source: GitHub repository",
        "links_source_pypi": "Source: PyPI metadata",
        "links_source_local": "Source: installed package",
        "links_source_base": "Source: ecosystem navigation",
        "preview_no_pkg": (
            "kajotte_tools is not installed in this Python interpreter yet.\n"
            "Click “Install” to install it via pip and unlock live colors, ProgressBar, and Timer preview."
        ),
        "preview_colors_hdr": "=== DETECTED ANSI COLORS / STYLES (LIVE RENDER) ===",
        "preview_hex_hdr": "=== DETECTED HEX CONSTANTS ===",
        "preview_no_colors": "No ANSI or HEX string constants detected in the package public API.",
        "preview_bar_hdr": "=== PROGRESS BAR PREVIEW ({name}) ===",
        "preview_timer_hdr": "=== TIMER PREVIEW ({name}) ===",
        "preview_select_hint": "Select (or double-click) any item on the left to inspect and test it.",
        "status_ready": "Ready.",
        "status_checking": "Fetching metadata from PyPI and GitHub repository…",
        "status_checked": "Synced from GitHub & PyPI • Status: {status}.",
        "status_check_warn": "Partially fetched — check the log in “Status & Log”.",
        "status_copied_cmd": "pip command copied.",
        "status_copied_url": "Link copied.",
        "status_copied_snippet": "Code snippet copied from README.",
        "status_no_snippet": "No Python code block found in README.",
        "status_opened": "Opened: {url}",
        "status_open_err": "Could not open link: {err}",
        "status_installing": "Running pip…",
        "status_install_ok": "pip completed — refreshing live preview.",
        "status_install_fail": "pip exited with error (code {code}).",
        "status_pip_missing": "The pip module is missing in this Python interpreter.",
        "status_pep668_warn": "PEP 668 managed environment detected — venv is recommended.",
        "status_busy": "An operation is running. Wait or click Stop.",
        "status_demo_running": "Running live preview…",
        "status_demo_done": "Preview finished (code {code}).",
        "status_demo_stopped": "Preview stopped.",
        "status_select_item": "Select an item in the API list first.",
        "dialog_confirm_title": "Confirm pip",
        "dialog_confirm_install": "Install {pkg} in this Python environment?\n\n{cmd}",
        "dialog_confirm_upgrade": "Upgrade {pkg} ({cur} → {new})?\n\n{cmd}",
        "dialog_confirm_pep668": (
            "A PEP 668 externally managed environment was detected.\n"
            "This module never passes --break-system-packages — venv is recommended.\n\n"
            "Try running anyway:\n{cmd} ?"
        ),
        "dialog_close_title": "Task in progress",
        "dialog_close_busy": "A background process is still running. Terminate and close?",
        "dialog_err_title": "Error",
        "log_start": ">> Refreshing live sources (PyPI + GitHub)…",
        "log_pypi_ok": ">> PyPI OK: version {ver} (released: {date})",
        "log_pypi_err": ">> PyPI ERROR: {err}",
        "log_repo_ok": ">> GitHub OK: {url} (branch: {branch}, stars: {stars})",
        "log_repo_err": ">> GitHub ERROR: {err}",
        "log_rel_ok": ">> GitHub release/tag OK: {tag} ({date})",
        "log_rel_err": ">> GitHub release NOTE: {err}",
        "log_readme_ok": ">> README OK ({src}, {size} chars)",
        "log_readme_err": ">> README NOTE: {err}",
        "log_pyproject_ok": ">> pyproject.toml OK (version: {ver})",
        "log_cmd": ">> Running: {cmd}",
        "log_done": ">> Finished with exit code: {code}",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
        "cli_cancelled": "Installation cancelled.",
        "cli_prompt_upgrade": "Run: {cmd} ? [y/N]: ",
    },
}

# Skrypt uruchamiany w osobnym procesie interpretera (świeży stan po pip upgrade).
_INTROSPECT_SCRIPT = r"""
import contextlib
import importlib
import inspect
import io
import json
import pkgutil
import re
import sys

PKG = sys.argv[1]
MARKER = "___KJT_INTROSPECT_JSON___"
MAX_ITEMS = 500
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

buf = io.StringIO()
result = {
    "ok": False,
    "error": "",
    "version": "",
    "file": "",
    "doc": "",
    "submodules": [],
    "items": [],
}

try:
    with contextlib.redirect_stdout(buf):
        mod = importlib.import_module(PKG)
    result["ok"] = True
    result["version"] = str(getattr(mod, "__version__", "") or "")
    result["file"] = str(getattr(mod, "__file__", "") or "")
    result["doc"] = (inspect.getdoc(mod) or "").strip()

    modules = [(PKG, mod)]
    pkg_path = getattr(mod, "__path__", None)
    if pkg_path:
        for info in pkgutil.iter_modules(pkg_path):
            if info.name.startswith("_"):
                continue
            full_name = f"{PKG}.{info.name}"
            result["submodules"].append(full_name)
            try:
                with contextlib.redirect_stdout(buf):
                    sub = importlib.import_module(full_name)
                modules.append((full_name, sub))
            except Exception:
                pass

    seen = set()
    items = []

    def add_item(entry):
        key = (entry["kind"], entry["module"], entry["qualname"])
        if key in seen or len(items) >= MAX_ITEMS:
            return
        seen.add(key)
        items.append(entry)

    def safe_sig(obj):
        try:
            return str(inspect.signature(obj))
        except Exception:
            return "()"

    def scan_str_value(mod_name, qual, val):
        if not isinstance(val, str) or len(val) > 200:
            return
        if "\x1b[" in val:
            add_item({
                "kind": "const_ansi",
                "module": mod_name,
                "name": qual,
                "qualname": qual,
                "value": val,
                "value_repr": repr(val),
                "signature": "",
                "doc": "",
                "is_progress": False,
                "is_timer": False,
                "is_demo": False,
            })
        elif HEX_RE.match(val.strip()):
            add_item({
                "kind": "const_hex",
                "module": mod_name,
                "name": qual,
                "qualname": qual,
                "value": val.strip(),
                "value_repr": repr(val.strip()),
                "signature": "",
                "doc": "",
                "is_progress": False,
                "is_timer": False,
                "is_demo": False,
            })

    for mod_name, m_obj in modules:
        if mod_name != PKG:
            add_item({
                "kind": "module",
                "module": mod_name,
                "name": mod_name,
                "qualname": mod_name,
                "value": "",
                "value_repr": "",
                "signature": "",
                "doc": (inspect.getdoc(m_obj) or "").strip(),
                "is_progress": False,
                "is_timer": False,
                "is_demo": False,
            })

        export_names = getattr(m_obj, "__all__", None)
        if isinstance(export_names, (list, tuple, set)):
            names = [n for n in export_names if isinstance(n, str)]
        else:
            names = [n for n in dir(m_obj) if not n.startswith("_")]

        for name in sorted(names):
            try:
                obj = getattr(m_obj, name)
            except Exception:
                continue

            if isinstance(obj, str):
                scan_str_value(mod_name, name, obj)
            elif isinstance(obj, dict) and len(obj) <= 120:
                for dk, dv in obj.items():
                    if isinstance(dk, str) and isinstance(dv, str):
                        scan_str_value(mod_name, f"{name}[{dk!r}]", dv)
            elif inspect.isclass(obj):
                obj_mod = getattr(obj, "__module__", "") or ""
                if not (obj_mod == PKG or obj_mod.startswith(PKG + ".")):
                    continue
                pub_methods = []
                for mn, mv in inspect.getmembers(obj):
                    if mn.startswith("_") and mn not in ("__enter__", "__exit__"):
                        continue
                    if callable(mv):
                        pub_methods.append(f"{mn}{safe_sig(mv)}")
                low_name = name.lower()
                is_prog = (
                    ("progress" in low_name or "bar" in low_name)
                    and any(hasattr(obj, m) for m in ("update", "advance", "step", "tick", "set"))
                )
                is_timer = (
                    ("timer" in low_name or "countdown" in low_name)
                    and any(hasattr(obj, m) for m in ("start", "run", "countdown"))
                )
                add_item({
                    "kind": "class",
                    "module": mod_name,
                    "name": name,
                    "qualname": name,
                    "value": "",
                    "value_repr": "",
                    "signature": safe_sig(obj),
                    "doc": (inspect.getdoc(obj) or "").strip(),
                    "methods": pub_methods[:40],
                    "is_progress": is_prog,
                    "is_timer": is_timer,
                    "is_demo": False,
                })
                # Skanowanie stałych kolorów zdefiniowanych wewnątrz klas (np. Colors.RED).
                for cn in dir(obj):
                    if cn.startswith("_"):
                        continue
                    try:
                        cv = getattr(obj, cn)
                    except Exception:
                        continue
                    if isinstance(cv, str):
                        scan_str_value(mod_name, f"{name}.{cn}", cv)
            elif inspect.isfunction(obj):
                obj_mod = getattr(obj, "__module__", "") or ""
                if not (obj_mod == PKG or obj_mod.startswith(PKG + ".")):
                    continue
                low_name = name.lower()
                is_demo = low_name in ("demo", "preview", "showcase", "test_colors", "color_demo", "demo_colors")
                add_item({
                    "kind": "function",
                    "module": mod_name,
                    "name": name,
                    "qualname": name,
                    "value": "",
                    "value_repr": "",
                    "signature": safe_sig(obj),
                    "doc": (inspect.getdoc(obj) or "").strip(),
                    "is_progress": False,
                    "is_timer": False,
                    "is_demo": is_demo,
                })

    result["items"] = items
except Exception as exc:
    result["error"] = f"{type(exc).__name__}: {exc}"

print(MARKER)
print(json.dumps(result, ensure_ascii=False))
"""

_DEMO_SCRIPT = r"""
import importlib
import inspect
import json
import sys
import time
import traceback

cfg = json.loads(sys.argv[1])
mode = cfg.get("mode", "colors")
sample_text = cfg.get("sample_text", "SAKS Beta • kajotte_tools")
mod_name = cfg.get("module", "kajotte_tools")
target_name = cfg.get("name", "")


class _TtyProxy:
    encoding = "utf-8"
    errors = "replace"

    def __init__(self, wrapped):
        self._w = wrapped

    def write(self, data):
        out = self._w.write(data)
        try:
            self._w.flush()
        except Exception:
            pass
        return out

    def writelines(self, lines):
        self._w.writelines(lines)
        try:
            self._w.flush()
        except Exception:
            pass

    def flush(self):
        try:
            self._w.flush()
        except Exception:
            pass

    def isatty(self):
        return True

    def readable(self):
        return False

    def writable(self):
        return True

    def fileno(self):
        return self._w.fileno()


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

proxy = _TtyProxy(sys.__stdout__)
sys.stdout = proxy


def _safe_params(obj):
    try:
        return list(inspect.signature(obj).parameters.values())
    except Exception:
        return []


def run_progress_class(cls, label):
    total = 40
    kwargs = {}
    pos_args = []
    params = _safe_params(cls)

    if params:
        names = [p.name for p in params]
        if "total" in names:
            kwargs["total"] = total
        elif params[0].kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD):
            pos_args.append(total)

        for key in ("task", "desc", "description", "label", "title", "prefix"):
            if key in names and key not in kwargs:
                kwargs[key] = label
                break
        if "width" in names and "width" not in kwargs:
            kwargs["width"] = 30
        for key in ("stream", "file"):
            if key in names and key not in kwargs:
                kwargs[key] = proxy
                break
    else:
        pos_args.append(total)

    bar = cls(*pos_args, **kwargs)
    is_cm = hasattr(bar, "__enter__") and hasattr(bar, "__exit__")
    if is_cm:
        bar = bar.__enter__()

    try:
        method_name = None
        for cand in ("update", "advance", "step", "tick", "set"):
            if callable(getattr(bar, cand, None)):
                method_name = cand
                break
        if method_name is None:
            print(f"[INFO] Brak znanej metody aktualizacji w {cls.__name__}")
            return

        method = getattr(bar, method_name)
        mparams = _safe_params(method)
        mnames = [p.name for p in mparams]
        detail_key = None
        for cand in ("detail", "message", "msg", "status", "text", "suffix", "info"):
            if cand in mnames:
                detail_key = cand
                break

        abs_mode = False
        if method_name == "set":
            abs_mode = True
        elif mparams and mparams[0].name.lower() in (
            "current", "value", "progress", "count", "done", "completed", "pos", "index"
        ):
            abs_mode = True

        for i in range(1, total + 1):
            mkw = {}
            if detail_key:
                mkw[detail_key] = f"item_{i:02d}.py"
            if method_name == "tick":
                method(**mkw)
            elif not mparams:
                method()
            else:
                val = i if abs_mode else 1
                method(val, **mkw)
            time.sleep(0.045)
    finally:
        if is_cm:
            bar.__exit__(None, None, None)
        else:
            for end_m in ("finish", "close", "done"):
                fn = getattr(bar, end_m, None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:
                        pass
                    break
    print()


def run_timer_class(cls, label):
    duration = 3
    kwargs = {}
    pos_args = []
    params = _safe_params(cls)
    by_name = {p.name: p for p in params}

    for key in ("seconds", "duration", "sec"):
        if key in by_name:
            if by_name[key].kind == inspect.Parameter.POSITIONAL_ONLY:
                pos_args.append(duration)
            else:
                kwargs[key] = duration
            break

    for key in ("task", "desc", "description", "label", "title", "prefix"):
        if key in by_name and key not in kwargs:
            if by_name[key].kind == inspect.Parameter.POSITIONAL_ONLY:
                pos_args.insert(0, label)
            else:
                kwargs[key] = label
            break

    if "width" in by_name and by_name["width"].kind != inspect.Parameter.POSITIONAL_ONLY:
        kwargs["width"] = 20

    for key in ("stream", "file"):
        if key in by_name and by_name[key].kind != inspect.Parameter.POSITIONAL_ONLY:
            kwargs[key] = proxy
            break

    handled = set(kwargs.keys())
    for p in params:
        if p.name in handled or p.kind == inspect.Parameter.POSITIONAL_ONLY:
            continue
        if p.default is inspect.Parameter.empty and p.kind == inspect.Parameter.POSITIONAL_OR_KEYWORD:
            low = p.name.lower()
            if any(tok in low for tok in ("sec", "dur", "time")):
                kwargs[p.name] = duration
            else:
                kwargs[p.name] = label

    timer = cls(*pos_args, **kwargs)
    is_cm = hasattr(timer, "__enter__") and hasattr(timer, "__exit__")
    if is_cm:
        timer = timer.__enter__()

    try:
        started = False
        for meth in ("start", "run", "countdown"):
            fn = getattr(timer, meth, None)
            if callable(fn):
                fn()
                started = True
                break
        if not started:
            print(f"[INFO] Brak znanej metody uruchomienia w {cls.__name__}")
    finally:
        if is_cm:
            timer.__exit__(None, None, None)
    print()


try:
    mod = importlib.import_module(mod_name)

    if mode == "progress":
        cls = getattr(mod, target_name)
        run_progress_class(cls, sample_text)
    elif mode == "timer":
        cls = getattr(mod, target_name)
        run_timer_class(cls, sample_text)
    elif mode == "const_ansi":
        val = cfg.get("raw_value", "")
        print(f"{target_name}  =  {val!r}")
        if val.strip("\x1b[0m") == "":
            print(f"{val}Przykład (reset ANSI)\x1b[0m")
        else:
            print(f"{val}  {sample_text}  ████  \x1b[0m")
    elif mode == "const_hex":
        hx = cfg.get("raw_value", "#ffffff").lstrip("#")
        r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
        print(f"{target_name}  =  #{hx}")
        print(f"\x1b[38;2;{r};{g};{b}m  ████████  {sample_text}  \x1b[0m")
    elif mode == "call":
        obj = getattr(mod, target_name)
        if inspect.isclass(obj):
            pnames = {p.name for p in _safe_params(obj)}
            if any(hasattr(obj, m) for m in ("update", "advance", "step", "tick", "set")):
                run_progress_class(obj, sample_text)
            elif any(hasattr(obj, m) for m in ("start", "run", "countdown")) and (
                "timer" in target_name.lower()
                or "countdown" in target_name.lower()
                or bool(pnames & {"seconds", "duration", "sec"})
            ):
                run_timer_class(obj, sample_text)
            else:
                try:
                    sig_str = str(inspect.signature(obj))
                except Exception:
                    sig_str = "()"
                print(f"class {target_name}{sig_str}")
                print(inspect.getdoc(obj) or "")
        elif callable(obj):
            sig = inspect.signature(obj)
            req = [
                p for p in sig.parameters.values()
                if p.default is inspect.Parameter.empty
                and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            ]
            if len(req) == 0:
                res = obj()
                if res is not None:
                    print(res)
            elif len(req) == 1:
                res = obj(sample_text)
                if res is not None:
                    print(res)
            else:
                print(f"[INFO] Funkcja {target_name}{sig} wymaga {len(req)} argumentów.")
                doc = inspect.getdoc(obj)
                if doc:
                    print(doc)
except Exception:
    traceback.print_exc()
    sys.exit(1)
"""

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
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR))  # nosec B603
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


def detect_initial_lang(cli_lang=None) -> str:
    """Pobiera język startowy z flagi --lang lub zmiennych środowiskowych SAKS."""
    if cli_lang in ("pl", "en"):
        return cli_lang
    for env_key in ("SAKS_LANG", "SAKS_LANGUAGE", "APP_LANG"):
        raw = (os.environ.get(env_key) or "").strip().lower()
        if raw.startswith("en"):
            return "en"
        if raw.startswith("pl"):
            return "pl"
    return "pl"


def is_safe_https_url(url: str) -> bool:
    """Akceptuje wyłącznie poprawne adresy HTTPS bez znaków sterujących."""
    if not isinstance(url, str):
        return False
    cleaned = url.strip()
    if not cleaned or "\r" in cleaned or "\n" in cleaned:
        return False
    try:
        parsed = urlparse(cleaned)
    except ValueError:
        return False
    return parsed.scheme == "https" and bool(parsed.netloc)


def parse_github_repo(url: str):
    """Wyciąga (owner, repo) z adresu github.com lub zwraca None."""
    if not is_safe_https_url(url):
        return None
    parsed = urlparse(url.strip())
    if parsed.netloc.lower() not in ("github.com", "www.github.com"):
        return None
    match = GITHUB_PATH_RE.match(parsed.path)
    if not match:
        return None
    return match.group(1), match.group(2)


def is_in_venv() -> bool:
    """Sprawdza, czy Python działa w środowisku wirtualnym (venv)."""
    return sys.prefix != sys.base_prefix or hasattr(sys, "real_prefix")


def is_pep668_managed() -> bool:
    """Wykrywa systemowe środowisko chronione przez PEP 668 (EXTERNALLY-MANAGED)."""
    if is_in_venv():
        return False
    stdlib_dir = sysconfig.get_path("stdlib")
    if stdlib_dir and (Path(stdlib_dir) / "EXTERNALLY-MANAGED").is_file():
        return True
    return (Path(sys.prefix) / "EXTERNALLY-MANAGED").is_file()


def get_python_for_pip() -> str:
    """Zwraca python.exe zamiast pythonw.exe na Windowsie."""
    exe = Path(sys.executable)
    if os.name == "nt" and exe.name.lower() == "pythonw.exe":
        console_py = exe.with_name("python.exe")
        if console_py.is_file():
            return str(console_py)
    return str(exe)


def build_pip_command() -> list:
    """Buduje bezpieczną listę argumentów pip (bez shell=True)."""
    return [get_python_for_pip(), "-m", "pip", "install", "--upgrade", PACKAGE_NAME]


def format_pip_command(cmd: list) -> str:
    """Formatuje komendę pip do wyświetlenia i kopiowania."""
    if os.name == "nt":
        return subprocess.list2cmdline(cmd)
    return shlex.join(cmd)


def parse_version_key(version_str: str):
    """Lekki parser PEP 440 bez zależności zewnętrznych."""
    if not version_str:
        return None
    match = VERSION_RE.match(version_str.strip())
    if not match:
        return None
    parts = [int(p) for p in match.group(1).split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    core = tuple(parts)

    pre_tag = match.group(2)
    pre_num = int(match.group(3)) if match.group(3) else 0
    post_num = int(match.group(4)) if match.group(4) else None
    dev_num = int(match.group(5)) if match.group(5) else None

    if pre_tag:
        stage_rank = {"a": 0, "b": 1, "rc": 2}[pre_tag.lower()]
        stage_n = pre_num
    elif dev_num is not None and post_num is None:
        stage_rank = -1
        stage_n = 0
    else:
        stage_rank = 3
        stage_n = 0

    post_n = post_num if post_num is not None else -1
    if dev_num is None:
        dev_flag, dev_n = 1, 0
    else:
        dev_flag, dev_n = 0, dev_num
    return (core, stage_rank, stage_n, post_n, dev_flag, dev_n)


def compute_status(installed_ver: str, latest_ver: str, checked: bool, error: str) -> str:
    """Porównuje lokalną wersję z najnowszą znaną z PyPI / repozytorium GitHub."""
    if not installed_ver:
        return "not_installed"
    if not latest_ver:
        return "offline" if error else ("unchecked" if not checked else "unknown")

    cur_key = parse_version_key(installed_ver)
    new_key = parse_version_key(latest_ver)
    if cur_key is None or new_key is None:
        return "up_to_date" if installed_ver.strip() == latest_ver.strip() else "unknown"
    if cur_key == new_key:
        return "up_to_date"
    if cur_key < new_key:
        return "update_available"
    return "ahead"


def _subprocess_env() -> dict:
    """Środowisko zapewniające UTF-8, brak buforowania i wymuszone ANSI w podglądzie."""
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["FORCE_COLOR"] = "1"
    env["CLICOLOR_FORCE"] = "1"
    env["TERM"] = "xterm-256color"
    env["COLORTERM"] = "truecolor"
    env["COLUMNS"] = "84"
    env.pop("NO_COLOR", None)
    return env


def _http_get_text(url: str, accept: str = "*/*") -> str:
    """Wykonuje bezpieczne żądanie HTTPS GET z limitem czasu i rozmiaru."""
    if not is_safe_https_url(url):
        raise ValueError(f"Blocked non-HTTPS URL: {url}")
    req = urllib.request.Request(
        url,
        headers={
            "Accept": accept,
            "User-Agent": f"{SHORT_NAME}/{APP_VERSION}",
        },
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:  # nosec B310
        raw = resp.read(MAX_HTTP_BYTES + 1)
    if len(raw) > MAX_HTTP_BYTES:
        raise ValueError("Response exceeded size limit")
    return raw.decode("utf-8", errors="replace")


def _extract_python_snippets(markdown_text: str) -> list:
    """Wyciąga bloki kodu Python bezpośrednio z README pobranego z GitHub."""
    snippets = []
    for match in CODE_BLOCK_RE.finditer(markdown_text or ""):
        body = match.group(1).strip()
        if body:
            snippets.append(body)
    return snippets


def inspect_local_environment() -> dict:
    """Odczytuje wersję, metadane Project-URL oraz stan środowiska Python."""
    importlib.invalidate_caches()
    installed_ver = ""
    location = ""
    license_name = ""
    summary = ""
    local_urls = []

    try:
        dist = importlib.metadata.distribution(PACKAGE_NAME)
        installed_ver = dist.version or ""
        try:
            location = str(dist.locate_file(""))
        except Exception:
            location = ""
        meta = dist.metadata
        if meta is not None:
            license_name = (meta.get("License-Expression") or meta.get("License") or "").strip()
            summary = (meta.get("Summary") or "").strip()
            for entry in meta.get_all("Project-URL") or []:
                if "," in entry:
                    label, url = entry.split(",", 1)
                    if is_safe_https_url(url):
                        local_urls.append((label.strip(), url.strip()))
            home = (meta.get("Home-page") or "").strip()
            if is_safe_https_url(home):
                local_urls.append(("Homepage", home))
    except importlib.metadata.PackageNotFoundError:
        pass

    module_found = False
    try:
        module_found = importlib.util.find_spec(IMPORT_NAME) is not None
    except (ImportError, ValueError):
        module_found = False

    pip_available = False
    try:
        pip_available = importlib.util.find_spec("pip") is not None
    except (ImportError, ValueError):
        pip_available = False

    venv = is_in_venv()
    pep668 = is_pep668_managed()
    env_key = "env_venv" if venv else ("env_pep668" if pep668 else "env_system")

    return {
        "installed_ver": installed_ver,
        "location": location,
        "local_license": license_name,
        "local_summary": summary,
        "local_urls": local_urls,
        "direct_import_ok": kajotte_tools is not None,
        "module_found": module_found,
        "pip_available": pip_available,
        "in_venv": venv,
        "pep668": pep668,
        "env_key": env_key,
        "python_ver": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "python_exe": get_python_for_pip(),
    }


def _pick_github_url(url_pairs: list) -> str:
    """Wybiera najlepszy URL repozytorium GitHub z listy par (label, url)."""
    preferred = ("repository", "source", "source code", "github", "code")
    for label, url in url_pairs:
        if label.strip().lower() in preferred and parse_github_repo(url):
            return url.strip()
    for _label, url in url_pairs:
        if parse_github_repo(url):
            return url.strip()
    return ""


def _parse_pyproject(toml_text: str) -> dict:
    """Parsuje podstawowe pola pyproject.toml z GitHub (bez zależności zewnętrznych)."""
    info = {
        "version": "",
        "description": "",
        "requires_python": "",
        "license": "",
        "dependencies": [],
        "urls": [],
    }
    if not toml_text:
        return info

    if tomllib is not None:
        try:
            data = tomllib.loads(toml_text)
            proj = data.get("project", {}) if isinstance(data, dict) else {}
            if isinstance(proj, dict):
                info["version"] = str(proj.get("version") or "").strip()
                info["description"] = str(proj.get("description") or "").strip()
                info["requires_python"] = str(proj.get("requires-python") or "").strip()
                lic = proj.get("license")
                if isinstance(lic, dict):
                    info["license"] = str(lic.get("text") or lic.get("file") or "").strip()
                elif isinstance(lic, str):
                    info["license"] = lic.strip()
                deps = proj.get("dependencies")
                if isinstance(deps, list):
                    info["dependencies"] = [str(d) for d in deps]
                urls = proj.get("urls")
                if isinstance(urls, dict):
                    for k, v in urls.items():
                        if is_safe_https_url(str(v)):
                            info["urls"].append((str(k), str(v).strip()))
            return info
        except Exception:
            pass

    # Fallback dla Python 3.10 bez tomllib
    for key, pat in (
        ("version", r'(?m)^\s*version\s*=\s*["\']([^"\']+)["\']'),
        ("description", r'(?m)^\s*description\s*=\s*["\']([^"\']+)["\']'),
        ("requires_python", r'(?m)^\s*requires-python\s*=\s*["\']([^"\']+)["\']'),
    ):
        m = re.search(pat, toml_text)
        if m:
            info[key] = m.group(1).strip()
    return info


def fetch_all_remote_info(override_repo_url: str, local_urls: list, log_cb=None) -> dict:
    """Pobiera wyłącznie żywe dane z PyPI i repozytorium GitHub."""
    def emit(msg: tuple) -> None:
        if log_cb is not None:
            log_cb(msg)

    bundle = {
        "pypi_ok": False,
        "pypi_error": "",
        "pypi_version": "",
        "pypi_summary": "",
        "pypi_description": "",
        "pypi_requires_python": "",
        "pypi_license": "",
        "pypi_release_date": "",
        "pypi_urls": [],
        "repo_url": "",
        "repo_ok": False,
        "repo_error": "",
        "repo_description": "",
        "repo_branch": "main",
        "repo_license": "",
        "repo_homepage": "",
        "repo_stars": 0,
        "repo_pushed": "",
        "release_tag": "",
        "release_name": "",
        "release_date": "",
        "release_body": "",
        "release_url": "",
        "release_error": "",
        "readme_text": "",
        "readme_source": "",
        "readme_error": "",
        "pyproject": {},
        "snippets": [],
    }

    # 1. PyPI JSON API
    try:
        raw = _http_get_text(PYPI_JSON_URL, accept="application/json")
        data = json.loads(raw)
        info = data.get("info") if isinstance(data, dict) else {}
        if not isinstance(info, dict):
            raise ValueError("Unexpected PyPI JSON structure")

        ver = str(info.get("version") or "").strip()
        bundle["pypi_ok"] = True
        bundle["pypi_version"] = ver
        bundle["pypi_summary"] = str(info.get("summary") or "").strip()
        bundle["pypi_description"] = str(info.get("description") or "").strip()
        bundle["pypi_requires_python"] = str(info.get("requires_python") or "").strip()
        lic = str(info.get("license_expression") or info.get("license") or "").strip()
        if len(lic) > 120:
            lic = lic.splitlines()[0][:117] + "…"
        bundle["pypi_license"] = lic

        urls = data.get("urls")
        if (not isinstance(urls, list) or not urls) and isinstance(data.get("releases"), dict):
            urls = data["releases"].get(ver)
        if isinstance(urls, list):
            dates = []
            for entry in urls:
                if isinstance(entry, dict):
                    stamp = str(entry.get("upload_time_iso_8601") or entry.get("upload_time") or "")
                    if len(stamp) >= 10:
                        dates.append(stamp[:10])
            if dates:
                bundle["pypi_release_date"] = sorted(dates)[0]

        p_urls = info.get("project_urls")
        if isinstance(p_urls, dict):
            for k, v in p_urls.items():
                if is_safe_https_url(str(v)):
                    bundle["pypi_urls"].append((str(k), str(v).strip()))
        hp = str(info.get("home_page") or "").strip()
        if is_safe_https_url(hp):
            bundle["pypi_urls"].append(("Homepage", hp))

        emit(("pypi_ok", ver or "?", bundle["pypi_release_date"] or "—"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError) as exc:
        bundle["pypi_error"] = str(exc)
        emit(("pypi_err", str(exc)))

    # 2. Wybór adresu repozytorium GitHub (użytkownik -> PyPI -> lokalny pakiet -> bootstrap)
    candidate_repo = ""
    if override_repo_url and parse_github_repo(override_repo_url):
        candidate_repo = override_repo_url.strip()
    if not candidate_repo:
        candidate_repo = _pick_github_url(bundle["pypi_urls"])
    if not candidate_repo:
        candidate_repo = _pick_github_url(local_urls)
    if not candidate_repo:
        candidate_repo = BOOTSTRAP_REPO_URL

    bundle["repo_url"] = candidate_repo
    gh = parse_github_repo(candidate_repo)
    if not gh:
        bundle["repo_error"] = f"Invalid GitHub URL: {candidate_repo}"
        emit(("repo_err", bundle["repo_error"]))
        return bundle

    owner, repo = gh
    api_base = f"https://api.github.com/repos/{owner}/{repo}"

    # 3. GitHub repo metadata
    try:
        repo_json = json.loads(_http_get_text(api_base, accept="application/vnd.github+json"))
        bundle["repo_ok"] = True
        bundle["repo_url"] = str(repo_json.get("html_url") or candidate_repo).strip()
        bundle["repo_description"] = str(repo_json.get("description") or "").strip()
        bundle["repo_branch"] = str(repo_json.get("default_branch") or "main").strip()
        bundle["repo_stars"] = int(repo_json.get("stargazers_count") or 0)
        bundle["repo_pushed"] = str(repo_json.get("pushed_at") or "")[:10]
        hp = str(repo_json.get("homepage") or "").strip()
        if is_safe_https_url(hp):
            bundle["repo_homepage"] = hp
        lic_obj = repo_json.get("license")
        if isinstance(lic_obj, dict):
            bundle["repo_license"] = str(lic_obj.get("spdx_id") or lic_obj.get("name") or "").strip()
        emit(("repo_ok", bundle["repo_url"], bundle["repo_branch"], bundle["repo_stars"]))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError) as exc:
        bundle["repo_error"] = str(exc)
        emit(("repo_err", str(exc)))

    # 4. Najnowszy release lub tag z repozytorium GitHub
    try:
        try:
            rel_data = json.loads(_http_get_text(f"{api_base}/releases/latest", accept="application/vnd.github+json"))
        except urllib.error.HTTPError as he:
            if he.code == 404:
                rel_list = json.loads(_http_get_text(f"{api_base}/releases?per_page=1", accept="application/vnd.github+json"))
                rel_data = rel_list[0] if isinstance(rel_list, list) and rel_list else None
            else:
                raise
        if isinstance(rel_data, dict):
            bundle["release_tag"] = str(rel_data.get("tag_name") or "").strip()
            bundle["release_name"] = str(rel_data.get("name") or "").strip()
            bundle["release_date"] = str(rel_data.get("published_at") or "")[:10]
            bundle["release_body"] = str(rel_data.get("body") or "").strip()
            rurl = str(rel_data.get("html_url") or "").strip()
            bundle["release_url"] = rurl if is_safe_https_url(rurl) else ""
            emit(("rel_ok", bundle["release_tag"] or "?", bundle["release_date"] or "—"))
        else:
            tags = json.loads(_http_get_text(f"{api_base}/tags?per_page=5", accept="application/vnd.github+json"))
            if isinstance(tags, list) and tags:
                bundle["release_tag"] = str(tags[0].get("name") or "").strip()
                bundle["release_body"] = "\n".join(str(tg.get("name") or "") for tg in tags)
                emit(("rel_ok", bundle["release_tag"], "tag"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError) as exc:
        bundle["release_error"] = str(exc)
        emit(("rel_err", str(exc)))

    # 5. README prosto z GitHub (API raw -> raw.githubusercontent.com -> PyPI description)
    readme_text = ""
    readme_src = ""
    try:
        readme_text = _http_get_text(f"{api_base}/readme", accept="application/vnd.github.raw+json")
        readme_src = "GitHub API /readme"
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc_api:
        for branch in dict.fromkeys((bundle["repo_branch"], "main", "master")):
            try:
                raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/README.md"
                readme_text = _http_get_text(raw_url)
                readme_src = f"raw/{branch}/README.md"
                break
            except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                pass
        if not readme_text and bundle["pypi_description"]:
            readme_text = bundle["pypi_description"]
            readme_src = "PyPI info.description"
        elif not readme_text:
            bundle["readme_error"] = str(exc_api)
            emit(("readme_err", str(exc_api)))

    if readme_text:
        bundle["readme_text"] = readme_text.strip()
        bundle["readme_source"] = readme_src
        bundle["snippets"] = _extract_python_snippets(bundle["readme_text"])
        emit(("readme_ok", readme_src, len(bundle["readme_text"])))

    # 6. pyproject.toml z gałęzi domyślnej (raw — nie obciąża limitu API)
    for branch in dict.fromkeys((bundle["repo_branch"], "main", "master")):
        try:
            toml_text = _http_get_text(f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/pyproject.toml")
            parsed_toml = _parse_pyproject(toml_text)
            bundle["pyproject"] = parsed_toml
            if parsed_toml.get("version"):
                emit(("pyproject_ok", parsed_toml["version"]))
            break
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass

    return bundle


def run_introspection_subprocess() -> dict:
    """Importuje i skanuje publiczne API kajotte_tools w świeżym procesie Python."""
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    cmd = [get_python_for_pip(), "-c", _INTROSPECT_SCRIPT, IMPORT_NAME]
    try:
        proc = subprocess.run(  # nosec B603
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            env=_subprocess_env(),
            creationflags=creationflags,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": str(exc), "items": [], "submodules": []}

    marker = "___KJT_INTROSPECT_JSON___"
    if marker not in proc.stdout:
        return {"ok": False, "error": (proc.stderr or proc.stdout).strip()[:400], "items": [], "submodules": []}

    json_part = proc.stdout.split(marker, 1)[1].strip()
    try:
        return json.loads(json_part)
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": str(exc), "items": [], "submodules": []}


def _xterm_256_hex(idx: int) -> str:
    """Konwertuje indeks koloru xterm-256 na kod #RRGGBB."""
    idx = max(0, min(255, int(idx)))
    if idx < 16:
        return XTERM_BASE_16[idx]
    if idx < 232:
        n = idx - 16
        levels = (0, 95, 135, 175, 215, 255)
        r = levels[n // 36]
        g = levels[(n % 36) // 6]
        b = levels[n % 6]
        return f"#{r:02x}{g:02x}{b:02x}"
    gray = 8 + (idx - 232) * 10
    return f"#{gray:02x}{gray:02x}{gray:02x}"


def _rgb_hex(r: int, g: int, b: int) -> str:
    """Konwertuje składowe RGB (0..255) na #RRGGBB."""
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"


def _dim_hex(fg_hex: str) -> str:
    """Przyciemnia kolor dla atrybutu ANSI SGR 2 (dim)."""
    hx = fg_hex.lstrip("#")
    if len(hx) != 6:
        return fg_hex
    r = int(int(hx[0:2], 16) * 0.62 + 11 * 0.38)
    g = int(int(hx[2:4], 16) * 0.62 + 17 * 0.38)
    b = int(int(hx[4:6], 16) * 0.62 + 32 * 0.38)
    return _rgb_hex(r, g, b)


class AnsiTerminalView:
    """Renderer sekwencji ANSI SGR + \\r + \\x1b[G + poprawne \\x1b[K/2K do tk.Text."""

    def __init__(self, text_widget) -> None:
        self.tw = text_widget
        self._tag_cache = set()
        self._pending = ""
        self._cr_pending = False
        self.reset_state()

    def reset_state(self) -> None:
        self.fg = None
        self.bg = None
        self.bold = False
        self.dim = False
        self.italic = False
        self.underline = False
        self.reverse = False
        self.strike = False

    def clear(self) -> None:
        self.reset_state()
        self._pending = ""
        self._cr_pending = False
        self.tw.configure(state="normal")
        self.tw.delete("1.0", "end")
        self.tw.configure(state="disabled")

    def is_empty(self) -> bool:
        return self.tw.index("end-1c") == "1.0"

    def _apply_sgr(self, params_str: str) -> None:
        if not params_str:
            self.reset_state()
            return
        raw_parts = params_str.split(";")
        params = [int(p) if p.isdigit() else 0 for p in raw_parts]
        i = 0
        while i < len(params):
            c = params[i]
            if c == 0:
                self.reset_state()
            elif c == 1:
                self.bold = True
            elif c == 2:
                self.dim = True
            elif c == 3:
                self.italic = True
            elif c == 4:
                self.underline = True
            elif c == 7:
                self.reverse = True
            elif c == 9:
                self.strike = True
            elif c == 22:
                self.bold = False
                self.dim = False
            elif c == 23:
                self.italic = False
            elif c == 24:
                self.underline = False
            elif c == 27:
                self.reverse = False
            elif c == 29:
                self.strike = False
            elif 30 <= c <= 37:
                self.fg = ANSI_STD_FG[c - 30]
            elif 90 <= c <= 97:
                self.fg = ANSI_BRIGHT_FG[c - 90]
            elif c == 39:
                self.fg = None
            elif 40 <= c <= 47:
                self.bg = ANSI_STD_BG[c - 40]
            elif 100 <= c <= 107:
                self.bg = ANSI_BRIGHT_BG[c - 107]
            elif c == 49:
                self.bg = None
            elif c in (38, 48):
                if i + 2 < len(params) and params[i + 1] == 5:
                    color = _xterm_256_hex(params[i + 2])
                    if c == 38:
                        self.fg = color
                    else:
                        self.bg = color
                    i += 2
                elif i + 4 < len(params) and params[i + 1] == 2:
                    color = _rgb_hex(params[i + 2], params[i + 3], params[i + 4])
                    if c == 38:
                        self.fg = color
                    else:
                        self.bg = color
                    i += 4
            i += 1

    def _current_tag(self) -> str:
        fg = self.fg or THEME["text_main"]
        bg = self.bg or THEME["bg_main"]
        if self.reverse:
            fg, bg = bg, fg
        if self.dim:
            fg = _dim_hex(fg)
        tag = f"a_{fg}_{bg}_{int(self.bold)}_{int(self.italic)}_{int(self.underline)}_{int(self.strike)}"
        if tag not in self._tag_cache:
            font_parts = ["Consolas", 9]
            if self.bold:
                font_parts.append("bold")
            if self.italic:
                font_parts.append("italic")
            self.tw.tag_configure(
                tag,
                foreground=fg,
                background=bg,
                font=tuple(font_parts),
                underline=self.underline,
                overstrike=self.strike,
            )
            self._tag_cache.add(tag)
        return tag

    def _write_plain(self, segment: str) -> None:
        if not segment:
            return
        idx = 0
        n = len(segment)
        while idx < n:
            pos_r = segment.find("\r", idx)
            pos_n = segment.find("\n", idx)
            stops = [p for p in (pos_r, pos_n) if p != -1]
            nxt = min(stops) if stops else n
            if nxt > idx:
                if self._cr_pending:
                    self.tw.delete("end-1c linestart", "end-1c")
                    self._cr_pending = False
                self.tw.insert("end-1c", segment[idx:nxt], self._current_tag())
            if nxt == n:
                break
            ch = segment[nxt]
            if ch == "\r":
                self._cr_pending = True
            else:
                self._cr_pending = False
                self.tw.insert("end-1c", "\n", self._current_tag())
            idx = nxt + 1

    def write(self, chunk: str) -> None:
        data = self._pending + chunk
        self._pending = ""

        # Buforowanie urwanej sekwencji ESC na końcu chunka.
        esc_tail = data.rfind("\x1b")
        if esc_tail != -1 and len(data) - esc_tail < 32:
            tail = data[esc_tail:]
            if tail == "\x1b" or (tail.startswith("\x1b[") and ANSI_SEQ_RE.match(tail) is None):
                self._pending = tail
                data = data[:esc_tail]

        self.tw.configure(state="normal")
        pos = 0
        for match in ANSI_SEQ_RE.finditer(data):
            if match.start() > pos:
                self._write_plain(data[pos:match.start()])
            params_str, final_cmd = match.group(1), match.group(2)
            if final_cmd == "m":
                self._apply_sgr(params_str)
            elif final_cmd == "K":
                if params_str in ("2", "1"):
                    self.tw.delete("end-1c linestart", "end-1c")
                    self._cr_pending = False
                elif params_str in ("", "0") and self._cr_pending:
                    # EL 0 czyści od kursora do końca linii; gdy kursor jest na końcu, nie kasuje tekstu.
                    self.tw.delete("end-1c linestart", "end-1c")
                    self._cr_pending = False
            elif final_cmd == "G" and params_str in ("", "0", "1"):
                self._cr_pending = True
            pos = match.end()
        if pos < len(data):
            self._write_plain(data[pos:])
        self.tw.see("end")
        self.tw.configure(state="disabled")


def run_gui(initial_repo_url: str = "", initial_lang: str = "pl") -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import messagebox, ttk

    class KajotteToolsApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang if initial_lang in ("pl", "en") else "pl"
            self.local_info = inspect_local_environment()
            self.remote = None
            self.introspect = {"ok": False, "items": [], "submodules": [], "error": ""}
            self._checking = False
            self._installing = False
            self._demo_running = False
            self._closing = False
            self._active_proc = None
            self._demo_proc = None
            self._queue = queue.Queue()
            self._auto_queue = []
            self._api_items = {}
            self._selected_api = None
            self._pip_cmd = build_pip_command()
            self._pip_cmd_str = format_pip_command(self._pip_cmd)

            self.repo_var = tk.StringVar(value=initial_repo_url)
            self.sample_var = tk.StringVar(value=TRANSLATIONS[self.lang]["sample_default"])
            self._meta_labels = {}
            self._meta_values = {}

            self._fit_window()
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()
            self.after(40, self._poll_queue)
            self._start_refresh_all()
            self._start_introspection(auto_run_demos=True)

        def _fit_window(self) -> None:
            self.update_idletasks()
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            win_w = min(1180, max(920, sw - 50))
            win_h = min(740, max(560, sh - 80))
            pos_x = max(0, (sw - win_w) // 2)
            pos_y = max(0, (sh - win_h) // 2)
            self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
            self.minsize(min(900, win_w), min(560, win_h))

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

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

        def _configure_styles(self) -> None:
            style = ttk.Style(self)
            style.theme_use("clam")
            style.configure("Saks.TNotebook", background=THEME["bg_main"], borderwidth=0)
            style.configure(
                "Saks.TNotebook.Tab",
                background=THEME["bg_card"],
                foreground=THEME["text_muted"],
                padding=(14, 7),
                borderwidth=1,
                bordercolor=THEME["border"],
                font=("Segoe UI", 9, "bold"),
            )
            style.map(
                "Saks.TNotebook.Tab",
                background=[("selected", THEME["bg_select"]), ("active", THEME["border"])],
                foreground=[("selected", "#ffffff"), ("active", THEME["text_main"])],
            )
            style.configure(
                "Saks.Treeview",
                background=THEME["bg_main"],
                fieldbackground=THEME["bg_main"],
                foreground=THEME["text_main"],
                borderwidth=0,
                rowheight=24,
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
                font=("Segoe UI", 9, "bold"),
                padding=(6, 4),
            )
            for sname in ("Saks.Vertical.TScrollbar", "Saks.Horizontal.TScrollbar"):
                style.configure(
                    sname,
                    background=THEME["bg_card"],
                    troughcolor=THEME["bg_main"],
                    bordercolor=THEME["border"],
                    arrowcolor=THEME["text_muted"],
                )

        def _make_btn(
            self,
            parent,
            command,
            primary: bool = False,
            text: str = "",
            bg_override: str = "",
        ) -> tk.Button:
            bg = THEME["accent"] if primary else (bg_override or THEME["bg_card"])
            hover = THEME["accent_hover"] if primary else THEME["border"]
            fg = "#ffffff" if primary else THEME["text_main"]
            btn = tk.Button(
                parent,
                text=text,
                command=command,
                bg=bg,
                fg=fg,
                activebackground=hover,
                activeforeground="#ffffff",
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=THEME["accent"] if primary else THEME["border"],
                padx=11,
                pady=5,
                cursor="hand2",
                font=("Segoe UI", 9, "bold" if primary else "normal"),
            )
            btn.bind("<Enter>", lambda _e: btn.configure(bg=hover) if str(btn["state"]) != "disabled" else None)
            btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
            return btn

        def _build_layout(self) -> None:
            # 1. Nagłówek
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
                title_box, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w"
            )
            self.lbl_sub.pack(fill="x")

            # 2. Karty podsumowania
            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(side="top", fill="x", padx=14, pady=(0, 6))
            for col in range(4):
                cards.columnconfigure(col, weight=1, uniform="card")

            self.card_labels = {}
            self.card_values = {}
            for col, (key, color) in enumerate((
                ("card_installed", THEME["accent_soft"]),
                ("card_latest", THEME["accent_soft"]),
                ("card_status", THEME["warn"]),
                ("card_import", THEME["ok"]),
            )):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(6, 1))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 13, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 7))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # 3. Pasek GitHub i akcji
            toolbar = tk.Frame(self, bg=THEME["bg_main"])
            toolbar.pack(side="top", fill="x", padx=14, pady=(0, 6))

            self.btn_copy_cmd = self._make_btn(toolbar, self._copy_pip_cmd)
            self.btn_copy_cmd.pack(side="right")

            self.btn_action = self._make_btn(toolbar, self._start_install_or_upgrade, primary=True)
            self.btn_action.pack(side="right", padx=(0, 6))

            self.btn_refresh = self._make_btn(toolbar, self._start_refresh_all, primary=True)
            self.btn_refresh.pack(side="right", padx=(0, 6))

            self.lbl_repo = tk.Label(toolbar, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
            self.lbl_repo.pack(side="left", padx=(0, 6))

            self.entry_repo = tk.Entry(
                toolbar,
                textvariable=self.repo_var,
                bg=THEME["bg_panel"],
                fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                highlightcolor=THEME["accent"],
                font=("Consolas", 9),
            )
            self.entry_repo.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
            self.entry_repo.bind("<Return>", lambda _e: self._start_refresh_all())

            # 4. Stopka (pakowana przed Notebookiem)
            footer = tk.Frame(self, bg=THEME["bg_main"])
            footer.pack(side="bottom", fill="x", padx=14, pady=(0, 12))

            self.btn_close = self._make_btn(footer, self._close_app)
            self.btn_close.pack(side="right", padx=(8, 0))
            self.btn_open_pypi = self._make_btn(footer, lambda: self._open_url(PYPI_PROJECT_URL))
            self.btn_open_pypi.pack(side="right", padx=(6, 0))
            self.btn_open_repo = self._make_btn(footer, lambda: self._open_url(self._active_repo_url()))
            self.btn_open_repo.pack(side="right")

            self.lbl_status = tk.Label(
                footer,
                bg=THEME["bg_main"],
                fg=THEME["text_muted"],
                font=("Segoe UI", 9),
                anchor="w",
                justify="left",
                wraplength=480,
            )
            self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 10))
            self.lbl_status.bind("<Configure>", lambda e: self._update_wrap(self.lbl_status, e.width, 8))

            # 5. Zakładki
            self.notebook = ttk.Notebook(self, style="Saks.TNotebook")
            self.notebook.pack(side="top", fill="both", expand=True, padx=14, pady=(0, 6))

            self.tab_status = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.tab_preview = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.tab_repo = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.tab_links = tk.Frame(self.notebook, bg=THEME["bg_panel"])

            self.notebook.add(self.tab_status, text="")
            self.notebook.add(self.tab_preview, text="")
            self.notebook.add(self.tab_repo, text="")
            self.notebook.add(self.tab_links, text="")

            self._build_status_tab()
            self._build_preview_tab()
            self._build_repo_tab()
            self._build_links_tab()

        def _build_status_tab(self) -> None:
            meta = tk.Frame(
                self.tab_status, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1
            )
            meta.pack(side="top", fill="x", padx=12, pady=(10, 8))
            meta.columnconfigure(1, weight=1)
            meta.columnconfigure(3, weight=1)

            pairs = (
                ("meta_package", 0, 0), ("meta_env", 0, 2),
                ("meta_python", 1, 0), ("meta_requires_python", 1, 2),
                ("meta_license", 2, 0), ("meta_released", 2, 2),
                ("meta_pip", 3, 0), ("meta_deps", 3, 2),
            )
            for key, r, c in pairs:
                lbl = tk.Label(meta, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
                lbl.grid(row=r, column=c, sticky="w", padx=(10, 6), pady=3)
                val = tk.Label(meta, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Consolas", 9), anchor="w")
                val.grid(row=r, column=c + 1, sticky="ew", padx=(0, 10), pady=3)
                self._meta_labels[key] = lbl
                self._meta_values[key] = val

            for row_idx, key in ((4, "meta_location"), (5, "meta_interpreter"), (6, "meta_summary")):
                lbl = tk.Label(meta, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
                lbl.grid(row=row_idx, column=0, sticky="w", padx=(10, 6), pady=3)
                val = tk.Label(
                    meta,
                    bg=THEME["bg_card"],
                    fg=THEME["text_main"],
                    font=("Segoe UI" if key == "meta_summary" else "Consolas", 9),
                    anchor="w",
                    justify="left",
                )
                val.grid(row=row_idx, column=1, columnspan=3, sticky="ew", padx=(0, 10), pady=3)
                if key == "meta_summary":
                    val.bind("<Configure>", lambda e, w=val: self._update_wrap(w, e.width, 8))
                self._meta_labels[key] = lbl
                self._meta_values[key] = val

            lbl_cmd = tk.Label(meta, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
            lbl_cmd.grid(row=7, column=0, sticky="w", padx=(10, 6), pady=(3, 8))
            cmd_entry = tk.Entry(
                meta,
                textvariable=tk.StringVar(value=self._pip_cmd_str),
                state="readonly",
                readonlybackground=THEME["bg_panel"],
                fg=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                font=("Consolas", 9),
            )
            cmd_entry.grid(row=7, column=1, columnspan=3, sticky="ew", padx=(0, 10), pady=(3, 8), ipady=3)
            self._meta_labels["meta_command"] = lbl_cmd

            log_wrap = tk.Frame(self.tab_status, bg=THEME["bg_main"], highlightbackground=THEME["border"], highlightthickness=1)
            log_wrap.pack(side="top", fill="both", expand=True, padx=12, pady=(0, 10))
            log_wrap.rowconfigure(0, weight=1)
            log_wrap.columnconfigure(0, weight=1)

            self.log_text = tk.Text(
                log_wrap,
                wrap="word",
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                font=("Consolas", 9),
                relief="flat",
                bd=0,
                padx=10,
                pady=8,
                state="disabled",
                highlightthickness=0,
            )
            self.log_text.grid(row=0, column=0, sticky="nsew")
            l_vsb = ttk.Scrollbar(log_wrap, orient="vertical", command=self.log_text.yview, style="Saks.Vertical.TScrollbar")
            l_vsb.grid(row=0, column=1, sticky="ns")
            self.log_text.configure(yscrollcommand=l_vsb.set)

        def _build_preview_tab(self) -> None:
            bar = tk.Frame(self.tab_preview, bg=THEME["bg_panel"])
            bar.pack(side="top", fill="x", padx=12, pady=(10, 6))

            self.btn_refresh_preview = self._make_btn(
                bar, lambda: self._start_introspection(auto_run_demos=True), primary=True
            )
            self.btn_refresh_preview.pack(side="left", padx=(0, 6))
            self.btn_test_selected = self._make_btn(bar, self._test_selected_item)
            self.btn_test_selected.pack(side="left", padx=(0, 6))
            self.btn_stop_demo = self._make_btn(bar, self._stop_demo)
            self.btn_stop_demo.pack(side="left")

            self.lbl_sample = tk.Label(bar, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_sample.pack(side="left", padx=(14, 4))
            self.entry_sample = tk.Entry(
                bar,
                textvariable=self.sample_var,
                width=24,
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                font=("Consolas", 9),
            )
            self.entry_sample.pack(side="left", fill="x", expand=True, ipady=4)

            paned = tk.PanedWindow(
                self.tab_preview, orient="horizontal", bg=THEME["border"], sashwidth=4, bd=0, relief="flat"
            )
            paned.pack(side="top", fill="both", expand=True, padx=12, pady=(0, 10))

            # Lewy panel: lista auto-wykrytego API + docstring
            left = tk.Frame(paned, bg=THEME["bg_panel"])
            left.rowconfigure(0, weight=1)
            left.columnconfigure(0, weight=1)

            self.api_tree = ttk.Treeview(
                left, columns=("kind", "name"), show="headings", style="Saks.Treeview", height=10
            )
            self.api_tree.column("kind", width=76, minwidth=64, anchor="center")
            self.api_tree.column("name", width=250, minwidth=160, anchor="w")
            self.api_tree.grid(row=0, column=0, sticky="nsew")

            a_vsb = ttk.Scrollbar(left, orient="vertical", command=self.api_tree.yview, style="Saks.Vertical.TScrollbar")
            a_vsb.grid(row=0, column=1, sticky="ns")
            self.api_tree.configure(yscrollcommand=a_vsb.set)
            self.api_tree.bind("<<TreeviewSelect>>", self._on_select_api)
            self.api_tree.bind("<Double-1>", lambda _e: self._test_selected_item())

            self.api_doc = tk.Text(
                left,
                height=6,
                wrap="word",
                bg=THEME["bg_card"],
                fg=THEME["text_main"],
                font=("Consolas", 8),
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                padx=8,
                pady=6,
                state="disabled",
            )
            self.api_doc.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

            # Prawy panel: terminal ANSI
            right = tk.Frame(paned, bg=THEME["bg_main"], highlightbackground=THEME["border"], highlightthickness=1)
            right.rowconfigure(0, weight=1)
            right.columnconfigure(0, weight=1)

            self.term_text = tk.Text(
                right,
                wrap="none",
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                font=("Consolas", 9),
                relief="flat",
                bd=0,
                padx=10,
                pady=8,
                state="disabled",
                highlightthickness=0,
            )
            self.term_text.grid(row=0, column=0, sticky="nsew")
            t_vsb = ttk.Scrollbar(right, orient="vertical", command=self.term_text.yview, style="Saks.Vertical.TScrollbar")
            t_vsb.grid(row=0, column=1, sticky="ns")
            t_hsb = ttk.Scrollbar(right, orient="horizontal", command=self.term_text.xview, style="Saks.Horizontal.TScrollbar")
            t_hsb.grid(row=1, column=0, sticky="ew")
            self.term_text.configure(yscrollcommand=t_vsb.set, xscrollcommand=t_hsb.set)

            self.ansi_view = AnsiTerminalView(self.term_text)

            paned.add(left, minsize=290, stretch="never")
            paned.add(right, minsize=430, stretch="always")

        def _build_repo_tab(self) -> None:
            wrap = tk.Frame(self.tab_repo, bg=THEME["bg_panel"])
            wrap.pack(fill="both", expand=True, padx=12, pady=10)

            self.lbl_release_hdr = tk.Label(
                wrap, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 10, "bold"), anchor="w"
            )
            self.lbl_release_hdr.pack(fill="x", pady=(0, 3))

            rel_box = tk.Frame(wrap, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
            rel_box.pack(fill="x", pady=(0, 8))
            rel_box.columnconfigure(0, weight=1)

            self.release_text = tk.Text(
                rel_box,
                height=6,
                wrap="word",
                bg=THEME["bg_card"],
                fg=THEME["text_main"],
                font=("Consolas", 9),
                relief="flat",
                bd=0,
                padx=10,
                pady=6,
                state="disabled",
            )
            self.release_text.grid(row=0, column=0, sticky="ew")
            r_vsb = ttk.Scrollbar(rel_box, orient="vertical", command=self.release_text.yview, style="Saks.Vertical.TScrollbar")
            r_vsb.grid(row=0, column=1, sticky="ns")
            self.release_text.configure(yscrollcommand=r_vsb.set)

            rh = tk.Frame(wrap, bg=THEME["bg_panel"])
            rh.pack(fill="x", pady=(0, 3))
            self.btn_copy_snippet = self._make_btn(rh, self._copy_readme_snippet)
            self.btn_copy_snippet.pack(side="right")
            self.lbl_readme_hdr = tk.Label(
                rh, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 10, "bold"), anchor="w"
            )
            self.lbl_readme_hdr.pack(side="left", fill="x", expand=True)

            rd_box = tk.Frame(wrap, bg=THEME["bg_main"], highlightbackground=THEME["border"], highlightthickness=1)
            rd_box.pack(fill="both", expand=True)
            rd_box.rowconfigure(0, weight=1)
            rd_box.columnconfigure(0, weight=1)

            self.readme_text = tk.Text(
                rd_box,
                wrap="word",
                bg=THEME["bg_main"],
                fg=THEME["text_main"],
                font=("Consolas", 9),
                relief="flat",
                bd=0,
                padx=10,
                pady=8,
                state="disabled",
            )
            self.readme_text.grid(row=0, column=0, sticky="nsew")
            d_vsb = ttk.Scrollbar(rd_box, orient="vertical", command=self.readme_text.yview, style="Saks.Vertical.TScrollbar")
            d_vsb.grid(row=0, column=1, sticky="ns")
            self.readme_text.configure(yscrollcommand=d_vsb.set)

        def _build_links_tab(self) -> None:
            wrap = tk.Frame(self.tab_links, bg=THEME["bg_panel"])
            wrap.pack(fill="both", expand=True, padx=12, pady=10)
            wrap.rowconfigure(0, weight=1)
            wrap.columnconfigure(0, weight=1)

            self.links_canvas = tk.Canvas(wrap, bg=THEME["bg_panel"], highlightthickness=0, bd=0)
            self.links_canvas.grid(row=0, column=0, sticky="nsew")
            lv_sb = ttk.Scrollbar(wrap, orient="vertical", command=self.links_canvas.yview, style="Saks.Vertical.TScrollbar")
            lv_sb.grid(row=0, column=1, sticky="ns")
            self.links_canvas.configure(yscrollcommand=lv_sb.set)

            self.links_inner = tk.Frame(self.links_canvas, bg=THEME["bg_panel"])
            self._links_win = self.links_canvas.create_window((0, 0), window=self.links_inner, anchor="nw")
            self.links_inner.bind(
                "<Configure>", lambda _e: self.links_canvas.configure(scrollregion=self.links_canvas.bbox("all"))
            )
            self.links_canvas.bind(
                "<Configure>", lambda e: self.links_canvas.itemconfigure(self._links_win, width=e.width)
            )

        def _active_repo_url(self) -> str:
            typed = self.repo_var.get().strip()
            if typed and parse_github_repo(typed):
                return typed
            if self.remote and is_safe_https_url(self.remote.get("repo_url", "")):
                return self.remote["repo_url"]
            return BOOTSTRAP_REPO_URL

        def _best_latest_version(self) -> str:
            if not self.remote:
                return ""
            return (
                self.remote.get("pypi_version")
                or (self.remote.get("pyproject") or {}).get("version")
                or self.remote.get("release_tag", "").lstrip("vV")
            )

        def _set_text_widget(self, widget: tk.Text, content: str) -> None:
            widget.configure(state="normal")
            widget.delete("1.0", "end")
            widget.insert("1.0", content)
            widget.configure(state="disabled")

        def _append_log(self, line: str) -> None:
            self.log_text.configure(state="normal")
            self.log_text.insert("end", line.rstrip("\n") + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            self.lbl_repo.configure(text=self._t("lbl_repo"))
            self.btn_refresh.configure(text=self._t("btn_refresh_all"))
            self.btn_copy_cmd.configure(text=self._t("btn_copy_cmd"))
            self.btn_close.configure(text=self._t("btn_close"))
            self.btn_open_repo.configure(text=self._t("btn_open_repo"))
            self.btn_open_pypi.configure(text=self._t("btn_open_pypi"))
            self.btn_copy_snippet.configure(text=self._t("btn_copy_snippet"))
            self.btn_refresh_preview.configure(text=self._t("btn_refresh_preview"))
            self.btn_test_selected.configure(text=self._t("btn_test_selected"))
            self.btn_stop_demo.configure(text=self._t("btn_stop_demo"))
            self.lbl_sample.configure(text=self._t("lbl_sample"))

            self.lbl_release_hdr.configure(text=self._t("release_heading"))
            self.lbl_readme_hdr.configure(text=self._t("readme_heading"))

            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))
            for key, lbl in self._meta_labels.items():
                lbl.configure(text=self._t(key))

            self.notebook.tab(self.tab_status, text=self._t("tab_status"))
            self.notebook.tab(self.tab_preview, text=self._t("tab_preview"))
            self.notebook.tab(self.tab_repo, text=self._t("tab_repo"))
            self.notebook.tab(self.tab_links, text=self._t("tab_links"))

            self.api_tree.heading("kind", text=self._t("col_kind"))
            self.api_tree.heading("name", text=self._t("col_name"))

            self._refresh_view()
            self._rebuild_links()
            self._populate_api_tree()

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _refresh_view(self) -> None:
            loc = self.local_info
            rem = self.remote or {}
            inst = loc["installed_ver"]
            latest = self._best_latest_version()
            err_flag = rem.get("pypi_error") or rem.get("repo_error") or ""
            status = compute_status(inst, latest, bool(self.remote), err_flag)

            self.card_values["card_installed"].configure(
                text=inst or self._t("not_installed"), fg=THEME["ok"] if inst else THEME["warn"]
            )
            self.card_values["card_latest"].configure(
                text=self._t("checking") if self._checking else (latest or self._t("unknown"))
            )
            st_colors = {
                "up_to_date": THEME["ok"],
                "update_available": THEME["warn"],
                "not_installed": THEME["warn"],
                "ahead": THEME["accent_soft"],
                "offline": THEME["err"],
            }
            self.card_values["card_status"].configure(
                text=self._t(f"st_{status}"), fg=st_colors.get(status, THEME["text_muted"])
            )
            imp_ok = self.introspect.get("ok") or loc["direct_import_ok"] or loc["module_found"]
            self.card_values["card_import"].configure(
                text=self._t("imp_ok" if imp_ok else "imp_missing"), fg=THEME["ok"] if imp_ok else THEME["warn"]
            )

            self._meta_values["meta_package"].configure(text=PACKAGE_NAME)
            self._meta_values["meta_env"].configure(text=self._t(loc["env_key"]))
            self._meta_values["meta_python"].configure(text=loc["python_ver"])
            py_proj = rem.get("pyproject") or {}
            self._meta_values["meta_requires_python"].configure(
                text=rem.get("pypi_requires_python") or py_proj.get("requires_python") or self._t("unknown")
            )
            self._meta_values["meta_license"].configure(
                text=rem.get("pypi_license") or rem.get("repo_license") or py_proj.get("license") or loc["local_license"] or self._t("unknown")
            )
            self._meta_values["meta_released"].configure(
                text=rem.get("release_date") or rem.get("pypi_release_date") or rem.get("repo_pushed") or self._t("unknown")
            )
            self._meta_values["meta_pip"].configure(
                text=self._t("meta_pip_ok" if loc["pip_available"] else "meta_pip_missing")
            )
            deps = py_proj.get("dependencies") or []
            self._meta_values["meta_deps"].configure(text=", ".join(deps) if deps else "stdlib / none")
            self._meta_values["meta_location"].configure(
                text=self.introspect.get("file") or loc["location"] or self._t("unknown")
            )
            self._meta_values["meta_interpreter"].configure(text=loc["python_exe"])
            self._meta_values["meta_summary"].configure(
                text=rem.get("repo_description") or rem.get("pypi_summary") or py_proj.get("description") or loc["local_summary"] or self._t("unknown")
            )

            # Zakładka README i wydanie (w 100% dynamicznie)
            if rem.get("release_tag") or rem.get("release_body"):
                rel_header = f"{rem.get('release_tag', '')}  {rem.get('release_name', '')}".strip()
                if rem.get("release_date"):
                    rel_header += f"  ({rem['release_date']})"
                rel_txt = f"{rel_header}\n{'-' * 60}\n{rem.get('release_body') or ''}".strip()
                self._set_text_widget(self.release_text, rel_txt)
            else:
                self._set_text_widget(self.release_text, self._t("release_empty"))

            if rem.get("readme_text"):
                src_line = f"[{rem.get('readme_source', 'GitHub')}]\n\n"
                self._set_text_widget(self.readme_text, src_line + rem["readme_text"])
            else:
                self._set_text_widget(self.readme_text, self._t("readme_empty"))

            has_snippets = bool(rem.get("snippets"))
            self.btn_copy_snippet.configure(state="normal" if has_snippets else "disabled")

            self.btn_action.configure(text=self._t("btn_upgrade" if inst else "btn_install"))
            self.btn_refresh.configure(state="disabled" if (self._checking or self._installing) else "normal")
            self.btn_action.configure(state="disabled" if (self._installing or not loc["pip_available"]) else "normal")
            self.btn_test_selected.configure(
                state="normal" if (self.introspect.get("ok") and not self._demo_running) else "disabled"
            )
            self.btn_stop_demo.configure(state="normal" if self._demo_running else "disabled")

        def _collect_links(self) -> list:
            """Składa listę linków w 100% z GitHub, PyPI i metadanych lokalnego pakietu."""
            entries = []
            seen = set()

            def add(label: str, url: str, source_key: str) -> None:
                if not is_safe_https_url(url):
                    return
                norm = url.strip().rstrip("/")
                if norm in seen:
                    return
                seen.add(norm)
                entries.append((label, url.strip(), self._t(source_key)))

            rem = self.remote or {}
            repo_url = rem.get("repo_url") or ""
            if parse_github_repo(repo_url):
                base = repo_url.rstrip("/")
                add("Repository", base, "links_source_repo")
                add("Releases", f"{base}/releases", "links_source_repo")
                add("Issues", f"{base}/issues", "links_source_repo")
                if rem.get("release_url"):
                    add(f"Latest release ({rem.get('release_tag', '')})".strip(), rem["release_url"], "links_source_repo")
                if rem.get("repo_homepage"):
                    add("Homepage (GitHub)", rem["repo_homepage"], "links_source_repo")

            py_proj = rem.get("pyproject") or {}
            for label, url in py_proj.get("urls", []):
                add(label, url, "links_source_repo")
            for label, url in rem.get("pypi_urls", []):
                add(label, url, "links_source_pypi")
            add(f"PyPI ({PACKAGE_NAME})", PYPI_PROJECT_URL, "links_source_pypi")

            for label, url in self.local_info.get("local_urls", []):
                add(label, url, "links_source_local")

            add("GitHub Profile", GITHUB_PROFILE_URL, "links_source_base")
            add("Kajotte Studio", SITE_URL, "links_source_base")
            return entries

        def _rebuild_links(self) -> None:
            for child in self.links_inner.winfo_children():
                child.destroy()
            entries = self._collect_links()
            if not entries:
                tk.Label(
                    self.links_inner, text=self._t("links_empty"), bg=THEME["bg_panel"],
                    fg=THEME["text_muted"], font=("Segoe UI", 9),
                ).pack(anchor="w", pady=8)
                return

            open_txt = self._t("btn_open")
            copy_txt = self._t("btn_copy_url")

            for label, url, src_txt in entries:
                card = tk.Frame(
                    self.links_inner, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1
                )
                card.pack(fill="x", pady=(0, 6))

                btns = tk.Frame(card, bg=THEME["bg_card"])
                btns.pack(side="right", padx=10, pady=8)

                is_primary = label == "Repository"
                self._make_btn(
                    btns,
                    lambda u=url: self._open_url(u),
                    primary=is_primary,
                    text=open_txt,
                    bg_override="" if is_primary else THEME["bg_panel"],
                ).pack(side="right", padx=(6, 0))
                self._make_btn(
                    btns,
                    lambda u=url: self._copy_url(u),
                    text=copy_txt,
                    bg_override=THEME["bg_panel"],
                ).pack(side="right")

                txt = tk.Frame(card, bg=THEME["bg_card"])
                txt.pack(side="left", fill="x", expand=True, padx=12, pady=6)
                tk.Label(txt, text=label, bg=THEME["bg_card"], fg=THEME["accent_soft"], font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
                tk.Label(txt, text=src_txt, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 8), anchor="w").pack(fill="x")
                url_lbl = tk.Label(txt, text=url, bg=THEME["bg_card"], fg=THEME["text_main"], font=("Consolas", 8), anchor="w", justify="left")
                url_lbl.pack(fill="x")
                url_lbl.bind("<Configure>", lambda e, w=url_lbl: self._update_wrap(w, e.width, 6))

        def _populate_api_tree(self) -> None:
            self.api_tree.delete(*self.api_tree.get_children())
            self._api_items.clear()
            order = {"const_ansi": 0, "const_hex": 1, "class": 2, "function": 3, "module": 4}
            items = sorted(self.introspect.get("items", []), key=lambda x: (order.get(x["kind"], 9), x["name"].lower()))
            for it in items:
                iid = self.api_tree.insert("", "end", values=(self._t(f"kind_{it['kind']}"), it["name"]))
                self._api_items[iid] = it
            if not self._selected_api:
                self._set_text_widget(self.api_doc, self._t("preview_select_hint"))

        def _on_select_api(self, _event=None) -> None:
            sel = self.api_tree.selection()
            if not sel:
                return
            it = self._api_items.get(sel[0])
            if not it:
                return
            self._selected_api = it
            lines = [f"{it['module']}.{it['name']}{it.get('signature', '')}"]
            if it.get("value_repr"):
                lines.append(f"value = {it['value_repr']}")
            if it.get("methods"):
                lines.append("methods: " + ", ".join(it["methods"][:12]))
            if it.get("doc"):
                lines.append("\n" + it["doc"])
            self._set_text_widget(self.api_doc, "\n".join(lines))

        def _render_static_preview(self) -> None:
            self.ansi_view.clear()
            if not self.introspect.get("ok"):
                err = self.introspect.get("error") or ""
                msg = self._t("preview_no_pkg")
                if err and self.local_info["module_found"]:
                    msg += f"\n\n{err}"
                self.ansi_view.write(msg + "\n")
                return

            sample = self.sample_var.get().strip() or self._t("sample_default")
            ver = self.introspect.get("version") or self.local_info["installed_ver"] or "?"
            self.ansi_view.write(f"\x1b[1;96m{IMPORT_NAME} {ver}\x1b[0m  ({self.introspect.get('file', '')})\n\n")

            ansi_items = [it for it in self.introspect.get("items", []) if it["kind"] == "const_ansi"]
            hex_items = [it for it in self.introspect.get("items", []) if it["kind"] == "const_hex"]

            if ansi_items:
                self.ansi_view.write(f"\x1b[1;94m{self._t('preview_colors_hdr')}\x1b[0m\n")
                for it in ansi_items:
                    raw = it["value"]
                    shown_raw = raw.replace("\x1b", "\\x1b")
                    tag_sample = "(reset)" if raw in ("\x1b[0m", "\x1b[m") else sample
                    self.ansi_view.write(f"{it['name']:<26} │ {raw} {tag_sample} \x1b[0m │ \x1b[90m{shown_raw}\x1b[0m\n")
                self.ansi_view.write("\n")

            if hex_items:
                self.ansi_view.write(f"\x1b[1;94m{self._t('preview_hex_hdr')}\x1b[0m\n")
                for it in hex_items:
                    hx = it["value"].lstrip("#")
                    r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
                    self.ansi_view.write(
                        f"{it['name']:<26} │ \x1b[38;2;{r};{g};{b}m████████ {it['value']}\x1b[0m\n"
                    )
                self.ansi_view.write("\n")

            if not ansi_items and not hex_items:
                self.ansi_view.write(f"{self._t('preview_no_colors')}\n\n")

        def _start_refresh_all(self) -> None:
            if self._checking or self._installing:
                self.lbl_status.configure(text=self._t("status_busy"), fg=THEME["warn"])
                return
            self._checking = True
            self.local_info = inspect_local_environment()
            override = self.repo_var.get().strip()
            local_urls = self.local_info["local_urls"]
            self.lbl_status.configure(text=self._t("status_checking"), fg=THEME["accent_soft"])
            self._append_log(self._t("log_start"))
            self._refresh_view()

            def log_cb(evt: tuple) -> None:
                self._queue.put(("remote_log", evt))

            def worker() -> None:
                data = fetch_all_remote_info(override, local_urls, log_cb=log_cb)
                self._queue.put(("remote_done", data))

            threading.Thread(target=worker, daemon=True).start()

        def _start_introspection(self, auto_run_demos: bool = False) -> None:
            self._auto_queue.clear()

            def worker() -> None:
                res = run_introspection_subprocess()
                self._queue.put(("introspect_done", (res, auto_run_demos)))

            threading.Thread(target=worker, daemon=True).start()

        def _run_next_auto_demo(self) -> None:
            if self._closing or not self.winfo_exists() or self._demo_running or not self._auto_queue:
                return
            kind, item = self._auto_queue.pop(0)
            sample = self.sample_var.get().strip() or self._t("sample_default")
            if kind == "progress":
                self._launch_demo_payload(
                    {"mode": "progress", "module": item["module"], "name": item["name"], "sample_text": sample},
                    header=self._t("preview_bar_hdr").format(name=f"{item['module']}.{item['name']}"),
                )
            elif kind == "timer":
                self._launch_demo_payload(
                    {"mode": "timer", "module": item["module"], "name": item["name"], "sample_text": sample},
                    header=self._t("preview_timer_hdr").format(name=f"{item['module']}.{item['name']}"),
                )

        def _launch_demo_payload(self, payload: dict, header: str = "") -> None:
            if self._demo_running:
                self.lbl_status.configure(text=self._t("status_busy"), fg=THEME["warn"])
                return
            self._demo_running = True
            if header:
                prefix = "\n" if not self.ansi_view.is_empty() else ""
                self.ansi_view.write(f"{prefix}\x1b[1;94m{header}\x1b[0m\n")
            self.lbl_status.configure(text=self._t("status_demo_running"), fg=THEME["accent_soft"])
            self._refresh_view()

            def worker() -> None:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
                cmd = [get_python_for_pip(), "-c", _DEMO_SCRIPT, json.dumps(payload)]
                code = -1
                try:
                    proc = subprocess.Popen(  # nosec B603
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        stdin=subprocess.DEVNULL,
                        bufsize=0,
                        env=_subprocess_env(),
                        creationflags=creationflags,
                    )
                    self._demo_proc = proc
                    decoder = codecs.getincrementaldecoder("utf-8")("replace")
                    if proc.stdout is not None:
                        while True:
                            raw = proc.stdout.read1(128) if hasattr(proc.stdout, "read1") else proc.stdout.read(64)
                            if not raw:
                                break
                            chunk = decoder.decode(raw)
                            if chunk:
                                self._queue.put(("ansi", chunk.replace("\r\n", "\n")))
                        tail = decoder.decode(b"", final=True)
                        if tail:
                            self._queue.put(("ansi", tail.replace("\r\n", "\n")))
                    code = proc.wait()
                except OSError as exc:
                    self._queue.put(("ansi", f"{exc}\n"))
                finally:
                    self._demo_proc = None
                    self._queue.put(("demo_done", code))

            threading.Thread(target=worker, daemon=True).start()

        def _test_selected_item(self) -> None:
            if self._demo_running:
                self.lbl_status.configure(text=self._t("status_busy"), fg=THEME["warn"])
                return
            it = self._selected_api
            if not it:
                self.lbl_status.configure(text=self._t("status_select_item"), fg=THEME["warn"])
                return
            self._auto_queue.clear()
            sample = self.sample_var.get().strip() or self._t("sample_default")
            if it["kind"] in ("const_ansi", "const_hex"):
                payload = {
                    "mode": it["kind"],
                    "module": it["module"],
                    "name": it["name"],
                    "raw_value": it["value"],
                    "sample_text": sample,
                }
            elif it["kind"] in ("class", "function"):
                payload = {
                    "mode": "call",
                    "module": it["module"],
                    "name": it["name"],
                    "sample_text": sample,
                }
            else:
                self.ansi_view.write(f"\n{it['module']}: {it.get('doc', '')}\n")
                return
            self._launch_demo_payload(payload, header=f"=== TEST: {it['module']}.{it['name']} ===")

        def _stop_demo(self) -> None:
            self._auto_queue.clear()
            if self._demo_proc is not None:
                try:
                    self._demo_proc.terminate()
                except OSError:
                    pass
            self._demo_running = False
            self.lbl_status.configure(text=self._t("status_demo_stopped"), fg=THEME["warn"])
            self._refresh_view()

        def _start_install_or_upgrade(self) -> None:
            if self._installing:
                self.lbl_status.configure(text=self._t("status_busy"), fg=THEME["warn"])
                return
            if not self.local_info["pip_available"]:
                messagebox.showerror(self._t("dialog_err_title"), self._t("status_pip_missing"))
                return
            inst = self.local_info["installed_ver"]
            latest = self._best_latest_version() or self._t("unknown")
            msg = (
                self._t("dialog_confirm_upgrade").format(pkg=PACKAGE_NAME, cur=inst, new=latest, cmd=self._pip_cmd_str)
                if inst
                else self._t("dialog_confirm_install").format(pkg=PACKAGE_NAME, cmd=self._pip_cmd_str)
            )
            if not messagebox.askyesno(self._t("dialog_confirm_title"), msg):
                return
            if self.local_info["pep668"]:
                if not messagebox.askyesno(
                    self._t("dialog_confirm_title"), self._t("dialog_confirm_pep668").format(cmd=self._pip_cmd_str)
                ):
                    return

            self._installing = True
            self.notebook.select(self.tab_status)
            self.lbl_status.configure(text=self._t("status_installing"), fg=THEME["accent_soft"])
            self._append_log(self._t("log_cmd").format(cmd=self._pip_cmd_str))
            self._refresh_view()

            def worker() -> None:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
                code = -1
                try:
                    proc = subprocess.Popen(  # nosec B603
                        self._pip_cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        stdin=subprocess.DEVNULL,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        bufsize=1,
                        env=_subprocess_env(),
                        creationflags=creationflags,
                    )
                    self._active_proc = proc
                    if proc.stdout is not None:
                        for line in proc.stdout:
                            self._queue.put(("log", line.rstrip("\r\n")))
                    code = proc.wait()
                except OSError as exc:
                    self._queue.put(("log", str(exc)))
                finally:
                    self._active_proc = None
                    self._queue.put(("install_done", code))

            threading.Thread(target=worker, daemon=True).start()

        def _poll_queue(self) -> None:
            if self._closing or not self.winfo_exists():
                return
            try:
                while True:
                    event, payload = self._queue.get_nowait()
                    if event == "log":
                        self._append_log(str(payload))
                    elif event == "remote_log":
                        kind = payload[0]
                        if kind == "pypi_ok":
                            self._append_log(self._t("log_pypi_ok").format(ver=payload[1], date=payload[2]))
                        elif kind == "pypi_err":
                            self._append_log(self._t("log_pypi_err").format(err=payload[1]))
                        elif kind == "repo_ok":
                            self._append_log(
                                self._t("log_repo_ok").format(url=payload[1], branch=payload[2], stars=payload[3])
                            )
                        elif kind == "repo_err":
                            self._append_log(self._t("log_repo_err").format(err=payload[1]))
                        elif kind == "rel_ok":
                            self._append_log(self._t("log_rel_ok").format(tag=payload[1], date=payload[2]))
                        elif kind == "rel_err":
                            self._append_log(self._t("log_rel_err").format(err=payload[1]))
                        elif kind == "readme_ok":
                            self._append_log(self._t("log_readme_ok").format(src=payload[1], size=payload[2]))
                        elif kind == "readme_err":
                            self._append_log(self._t("log_readme_err").format(err=payload[1]))
                        elif kind == "pyproject_ok":
                            self._append_log(self._t("log_pyproject_ok").format(ver=payload[1]))
                    elif event == "remote_done":
                        self._checking = False
                        self.remote = payload
                        if not self.repo_var.get().strip() and payload.get("repo_url"):
                            self.repo_var.set(payload["repo_url"])
                        status = compute_status(
                            self.local_info["installed_ver"],
                            self._best_latest_version(),
                            True,
                            payload.get("pypi_error") or payload.get("repo_error") or "",
                        )
                        if payload.get("pypi_ok") and payload.get("repo_ok"):
                            color = THEME["ok"] if status in ("up_to_date", "ahead") else THEME["warn"]
                            self.lbl_status.configure(
                                text=self._t("status_checked").format(status=self._t(f"st_{status}")), fg=color
                            )
                        else:
                            self.lbl_status.configure(text=self._t("status_check_warn"), fg=THEME["warn"])
                        self._refresh_view()
                        self._rebuild_links()
                    elif event == "introspect_done":
                        res, auto_demos = payload
                        self.introspect = res
                        self._populate_api_tree()
                        self._render_static_preview()
                        self._refresh_view()
                        if auto_demos and res.get("ok") and not self._demo_running:
                            bars = [it for it in res.get("items", []) if it.get("is_progress")]
                            timers = [it for it in res.get("items", []) if it.get("is_timer")]
                            if bars:
                                self._auto_queue.append(("progress", bars[0]))
                            if timers:
                                self._auto_queue.append(("timer", timers[0]))
                            self._run_next_auto_demo()
                    elif event == "ansi":
                        self.ansi_view.write(str(payload))
                    elif event == "demo_done":
                        self._demo_running = False
                        code = int(payload)
                        self.lbl_status.configure(
                            text=self._t("status_demo_done").format(code=code),
                            fg=THEME["ok"] if code == 0 else THEME["err"],
                        )
                        self._refresh_view()
                        if code == 0 and self._auto_queue:
                            self.after(150, self._run_next_auto_demo)
                        else:
                            self._auto_queue.clear()
                    elif event == "install_done":
                        self._installing = False
                        code = int(payload)
                        self.local_info = inspect_local_environment()
                        self._append_log(self._t("log_done").format(code=code))
                        if code == 0:
                            self.lbl_status.configure(text=self._t("status_install_ok"), fg=THEME["ok"])
                            self._start_introspection(auto_run_demos=True)
                        else:
                            self.lbl_status.configure(
                                text=self._t("status_install_fail").format(code=code), fg=THEME["err"]
                            )
                        self._refresh_view()
            except queue.Empty:
                pass
            if not self._closing and self.winfo_exists():
                self.after(40, self._poll_queue)

        def _copy_pip_cmd(self) -> None:
            self.clipboard_clear()
            self.clipboard_append(self._pip_cmd_str)
            self.lbl_status.configure(text=self._t("status_copied_cmd"), fg=THEME["ok"])

        def _copy_url(self, url: str) -> None:
            self.clipboard_clear()
            self.clipboard_append(url)
            self.lbl_status.configure(text=self._t("status_copied_url"), fg=THEME["ok"])

        def _copy_readme_snippet(self) -> None:
            snippets = (self.remote or {}).get("snippets") or []
            if not snippets:
                self.lbl_status.configure(text=self._t("status_no_snippet"), fg=THEME["warn"])
                return
            self.clipboard_clear()
            self.clipboard_append(snippets[0])
            self.lbl_status.configure(text=self._t("status_copied_snippet"), fg=THEME["ok"])

        def _open_url(self, url: str) -> None:
            if not is_safe_https_url(url):
                self.lbl_status.configure(text=self._t("status_open_err").format(err=url), fg=THEME["err"])
                return
            try:
                webbrowser.open(url)
                self.lbl_status.configure(text=self._t("status_opened").format(url=url), fg=THEME["ok"])
            except Exception as exc:
                self.lbl_status.configure(text=self._t("status_open_err").format(err=exc), fg=THEME["err"])

        def _close_app(self) -> None:
            self._auto_queue.clear()
            if (self._installing and self._active_proc is not None) or (self._demo_running and self._demo_proc is not None):
                if not messagebox.askyesno(self._t("dialog_close_title"), self._t("dialog_close_busy")):
                    return
                for proc in (self._active_proc, self._demo_proc):
                    if proc is not None:
                        try:
                            proc.terminate()
                        except OSError:
                            pass
            self._closing = True
            self.destroy()

    app = KajotteToolsApp()
    app.mainloop()


def _run_cli(args, lang: str) -> int:
    """Tryb terminalowy: pobiera dane z GitHub/PyPI, uruchamia introspekcję i podgląd."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    t = TRANSLATIONS[lang]
    local_info = inspect_local_environment()
    remote = None
    if not args.offline:
        remote = fetch_all_remote_info(args.repo or "", local_info["local_urls"])

    rem = remote or {}
    latest = rem.get("pypi_version") or (rem.get("pyproject") or {}).get("version") or rem.get("release_tag", "").lstrip("vV")
    status = compute_status(
        local_info["installed_ver"], latest, bool(remote), rem.get("pypi_error") or rem.get("repo_error") or ""
    )
    cmd = build_pip_command()
    cmd_str = format_pip_command(cmd)

    print("=" * 72)
    print(f"{SHORT_NAME} {APP_VERSION} — {PACKAGE_NAME}".upper())
    print("=" * 72)
    print(f"{t['card_installed']}: {local_info['installed_ver'] or t['not_installed']}")
    print(f"{t['card_latest']}: {latest or t['unknown']}")
    print(f"{t['card_status']}: {t[f'st_{status}']}")
    print(f"{t['card_import']}: {t['imp_ok' if local_info['direct_import_ok'] else 'imp_missing']}")
    print(f"GitHub: {rem.get('repo_url') or args.repo or BOOTSTRAP_REPO_URL}")
    print(f"PyPI: {PYPI_PROJECT_URL}")
    print(f"{t['meta_command']} {cmd_str}")
    if rem.get("pypi_error"):
        print(f"PyPI ERROR: {rem['pypi_error']}")
    if rem.get("repo_error"):
        print(f"GitHub ERROR: {rem['repo_error']}")

    if args.readme and rem.get("readme_text"):
        print("-" * 72)
        print(f"README ({rem.get('readme_source', 'GitHub')}):\n")
        print(rem["readme_text"])

    if args.preview:
        print("-" * 72)
        intro = run_introspection_subprocess()
        if not intro.get("ok"):
            print(t["preview_no_pkg"], file=sys.stderr)
            if intro.get("error"):
                print(intro["error"], file=sys.stderr)
        else:
            for it in intro.get("items", []):
                if it["kind"] == "const_ansi":
                    print(f"{it['name']:<26} {it['value']}SAKS Beta\x1b[0m  {it['value_repr']}")
                elif it["kind"] in ("class", "function"):
                    print(f"[{it['kind']}] {it['module']}.{it['name']}{it.get('signature', '')}")
            bars = [it for it in intro.get("items", []) if it.get("is_progress")]
            if bars:
                payload = json.dumps({
                    "mode": "progress",
                    "module": bars[0]["module"],
                    "name": bars[0]["name"],
                    "sample_text": t["sample_default"],
                })
                subprocess.run([get_python_for_pip(), "-c", _DEMO_SCRIPT, payload], env=_subprocess_env())  # nosec B603
            timers = [it for it in intro.get("items", []) if it.get("is_timer")]
            if timers:
                payload = json.dumps({
                    "mode": "timer",
                    "module": timers[0]["module"],
                    "name": timers[0]["name"],
                    "sample_text": t["sample_default"],
                })
                subprocess.run([get_python_for_pip(), "-c", _DEMO_SCRIPT, payload], env=_subprocess_env())  # nosec B603

    if args.install or args.upgrade:
        if not local_info["pip_available"]:
            print(t["status_pip_missing"], file=sys.stderr)
            return 1
        if local_info["pep668"]:
            print(t["status_pep668_warn"], file=sys.stderr)
        if not args.yes:
            ans = input(t["cli_prompt_upgrade"].format(cmd=cmd_str)).strip().lower()
            if ans not in ("y", "yes", "t", "tak"):
                print(t["cli_cancelled"])
                return 0
        proc = subprocess.run(cmd, env=_subprocess_env())  # nosec B603
        return proc.returncode

    if args.strict and status in ("not_installed", "update_available"):
        return 2
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{SHORT_NAME} kajotte-studio-tools Manager")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("-l", "--lang", type=str.lower, choices=("pl", "en"), default=None, help="Initial language (pl/en)")
    parser.add_argument("--repo", default="", help="Override GitHub repository URL")
    parser.add_argument("--offline", action="store_true", help="CLI mode: skip remote requests")
    parser.add_argument("--readme", action="store_true", help="CLI mode: print live README from GitHub")
    parser.add_argument("--preview", action="store_true", help="CLI mode: inspect API and preview ANSI/ProgressBar/Timer")
    parser.add_argument("--install", action="store_true", help="CLI mode: install kajotte-studio-tools")
    parser.add_argument("--upgrade", action="store_true", help="CLI mode: upgrade kajotte-studio-tools")
    parser.add_argument("--yes", action="store_true", help="CLI mode: skip confirmation prompt")
    parser.add_argument("--strict", action="store_true", help="CLI mode: exit 2 when missing or outdated")
    args = parser.parse_args()

    lang = detect_initial_lang(args.lang)

    if args.cli:
        sys.exit(_run_cli(args, lang))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args, lang))

    run_gui(initial_repo_url=args.repo, initial_lang=lang)


if __name__ == "__main__":
    main()