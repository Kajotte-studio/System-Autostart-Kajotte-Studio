#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł narzędzi i przybornik deweloperski / Tools & Dev Utility Module (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import base64
import hashlib
import math
import os
from pathlib import Path
import re
import secrets
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser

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
AUTO_TOOLS_DIR = BASE_DIR / "tools"

DEV_TOOLS_URL_PL = "https://kajotte-studio.com/testsite0_pl.html"
DEV_TOOLS_URL_EN = "https://kajotte-studio.com/testsite0_en.html"

# ==============================================================================
# LISTA LOKALNYCH NARZĘDZI PYTHON
# Aby dodać własne narzędzie, dopisz krotkę lub wrzuć skrypt .py do tools/
# ==============================================================================
TOOLS_MODULES_PL: list[tuple[str, str, str]] = [
    (
        "Wygaszacze ekranu",
        "Pełnoekranowe wygaszacze na czas przerwy od pracy, uruchamiane z jednego przejrzystego okna.",
        "tools/screensavers.py",
    ),
    (
        "Menedżer skrótów",
        "(od 1 do 100 wpisów) zapewniający szybki dostęp do witryn online oraz lokalnych plików stron offline (np. index.html).",
        "tools/site_launcher.py",
    ),
    (
        "Menedżer tapety",
        "Samodzielny, wieloplatformowy moduł w ciemnym stylu do przeglądania i ustawiania tapet z katalogu images/wallpaper bez zewnętrznych zależności.",
        "tools/wallpaper_manager.py",
    ),
    (
        "Generator kodów QR",
        "ISO/IEC 18004 z szablonami URL, Wi-Fi i vCard oraz eksportem do PNG i SVG.",
        "tools/qr_generator.py",
    ),
    (
        "Generator kodów kreskowych",
        "Narzędzie do generowania i walidacji kodów kreskowych EAN-13, EAN-8 oraz Code 128B z podglądem na żywo, eksportem wektorowego SVG, CSV, TXT i JSON oraz wysyłką raportu e-mailem.",
        "tools/barcode.py",
    ),
    (
        "Notatnik",
        "Wielokartowy notatnik z edytorem HTML oraz podglądem i zapisem danych z pamięci.",
        "tools/notebook.py",
    ),
    (
        "Statystyki startu i logów",
        f"Analizator uruchomień systemu, czasu ładowania do sesji i historii wyłączeń na podstawie plików JSON {SHORT_NAME} {APP_VERSION}.",
        "tools/autostart_stats.py",
    ),
    (
        "Kontrola integralności",
        "Weryfikuje integralność plików oraz kopii na dyskach i pendrive’ach za pomocą sum kontrolnych, porównuje pliki lokalne z dowolnym adresem URL na żądanie i obsługuje manifesty folderów (.json).",
        "tools/verifier.py",
    ),
    (
        "Mapa zajętości dysku",
        "Skanuje dysk, folder lub pendrive wyłącznie do odczytu, pokazując wizualną mapę zajętego miejsca, podział na kategorie oraz listę największych plików.",
        "tools/disk_map.py",
    ),
    (
        "Analizator rozmiaru katalogów",
        "Dokładnie mierzy rozmiar katalogów i podkatalogów z eksportem do TXT, CSV i HTML.",
        "tools/saks_beta_size.py",
    ),
    (
        "Planer notatek i checklist",
        "Lekkie narzędzie offline do tworzenia notatek w Markdown (z podglądem na żywo) i interaktywnych list zadań z autozapisem oraz importem/eksportem plików .md.",
        "tools/notes_planner.py",
    ),
    (
        "Struktura i dokumentacja",
        f"Wyświetla drzewo katalogów i wykaz plików {SHORT_NAME} {APP_VERSION} wraz z podglądem pełnej dokumentacji modułów .py (bez uruchamiania kodu).",
        "tools/structure_explorer.py",
    ),
    (
        "Moduł diagnostyki środowiska",
        "Sprawdza wersję Pythona, środowisko venv oraz blokadę PEP 668 i umożliwia opcjonalną aktualizację pip po potwierdzeniu przez użytkownika.",
        "tools/env_check.py",
    ),
    (
        f"Czyszczenie pamięci podręcznej {SHORT_NAME} {APP_VERSION}",
        f"Wyszukuje i usuwa katalogi __pycache__ oraz pliki .pyc/.pyo wyłącznie w katalogu projektu {SHORT_NAME} {APP_VERSION}, generując raport i zapisując operację w dzienniku JSON.",
        "tools/cache_clean.py",
    ),
    (
        "Sprawdzacz nagłówków licencji",
        "Moduł automatycznie weryfikujący obecność i poprawność nagłówków licencyjnych w plikach źródłowych projektu.",
        "tools/license_checker.py",
    ),
    (
        "Meta inspektor",
        "Moduł weryfikuje sygnatury binarne plików (magic bytes), wykrywa metadane EXIF/GPS/XMP oraz dane za EOF i bezpiecznie, bezstratnie je usuwa z plików JPEG, PNG, WebP i GIF, oferując tryb GUI i CLI oraz eksport raportów TXT/CSV/HTML.",
        "tools/meta_inspector.py",
    ),
    (
        "System Pulse — Monitor zasobów systemowych",
        "Lekki monitor tylko do odczytu, który na żywo śledzi CPU, RAM, uptime, dyski i procesy z eksportem raportów TXT/JSON/HTML.",
        "tools/system_pulse.py",
    ),
    (
        "NetWatch — Inspektor portów i połączeń sieciowych",
        "Pasywny moduł do podglądu otwartych portów, aktywnych połączeń z przypisanymi procesami oraz szybkiego testowania portów TCP z eksportem raportów TXT/JSON/HTML.",
        "tools/netwatch.py",
    ),
    (
        "Autorun Audit — Inspektor autostartu i usług",
        "Pasywny moduł (Windows / Linux / macOS) do przeglądu programów uruchamianych przy starcie i usług systemowych z eksportem raportów TXT/JSON/HTML.",
        "tools/autorun_audit.py",
    ),
    (
        "Web Audit — Inspektor SSL/TLS i nagłówków HTTP",
        "Pasywny moduł do sprawdzania certyfikatu SSL/TLS, polityki CSP i nagłówków bezpieczeństwa HTTP z eksportem raportów TXT/JSON/HTML.",
        "tools/web_audit.py",
    ),
    (
        "Audytor higieny kodu",
        "Narzędzie do analizy plików Python, HTML, CSS, PHP i JS pod kątem składni, domknięcia tagów, zgodności z CSP i podstawowego bezpieczeństwa, z eksportem raportów TXT/CSV/JSON, wysyłką e-mailem oraz automatycznym zapisem ostatniej aktywności.",
        "tools/code_auditor.py",
    ),
    (
        "Szybkość dysku i nośników USB",
        "Narzędzie do pomiaru szybkości zapisu i odczytu sekwencyjnego oraz losowego 4K (IOPS) dysków i nośników USB, z omijaniem cache systemu, wykresami porównawczymi oraz eksportem wyników do TXT, CSV i JSON.",
        "tools/disk_speed.py",
    ),
    (
        "Menedżer pakietu kajotte-studio-tools",
        "Moduł do zarządzania pakietem kajotte-studio-tools w bieżącym środowisku Python. Pobiera aktualne dane, wydania i plik README na żywo z GitHub oraz PyPI, umożliwia instalację i aktualizację przez pip, a także udostępnia interaktywny podgląd kolorów ANSI, paska postępu oraz timera.",
        "tools/kajotte_tools_manager.py",
    ),
    (
        "Inspektor repozytoriów GitHub",
        "Wyszukuje publiczne repozytoria GitHub (domyślnie Kajotte-studio), odczytuje wykryte wersje, wymagania Pythona, najnowsze wydania oraz nagłówki z README.md i pozwala wyeksportować raport do JSON.",
        "tools/github_repos_inspector.py",
    ),
]

TOOLS_MODULES_EN: list[tuple[str, str, str]] = [
    (
        "Screensavers",
        "Full-screen screensavers for breaks away from work, launched from one clean window.",
        "tools/screensavers.py",
    ),
    (
        "Shortcut Manager",
        "(1 to 100 entries) providing quick access to online websites and local offline HTML files (e.g., index.html).",
        "tools/site_launcher.py",
    ),
    (
        "Wallpaper Manager",
        "A standalone, dark-themed cross-platform module for browsing and applying wallpapers from images/wallpaper with zero external dependencies.",
        "tools/wallpaper_manager.py",
    ),
    (
        "QR Code Generator",
        "ISO/IEC 18004 with URL, Wi-Fi, and vCard templates plus PNG and SVG export.",
        "tools/qr_generator.py",
    ),
    (
        "Barcode Generator",
        "A tool for generating and validating EAN-13, EAN-8, and Code 128B barcodes with live preview, vector SVG, CSV, TXT, and JSON exports, and email report sharing.",
        "tools/barcode.py",
    ),
    (
        "Notebook",
        "Multi-tab notebook with an HTML editor and access to shared SAKS module memory.",
        "tools/notebook.py",
    ),
    (
        "Startup & Log Statistics",
        f"Analyzer of system boots, session load times, and shutdown history based on {SHORT_NAME} {APP_VERSION} JSON logs.",
        "tools/autostart_stats.py",
    ),
    (
        "Integrity Check",
        "Verifies the integrity of files and external or USB drive backups using checksums, compares local files against any direct URL on demand, and manages folder manifests (.json).",
        "tools/verifier.py",
    ),
    (
        "Disk Usage Map",
        "Scans a drive, folder, or USB stick in read-only mode, displaying a visual space map, file category breakdown, and a list of the largest files.",
        "tools/disk_map.py",
    ),
    (
        "Directory Size Analyzer",
        "Accurately measures directory and subdirectory sizes (GUI/CLI) with TXT, CSV, and HTML export.",
        "tools/saks_beta_size.py",
    ),
    (
        "Notes & Checklist Planner",
        "A lightweight offline tool for Markdown notes (with live preview) and interactive checklists, featuring autosave and .md file import/export.",
        "tools/notes_planner.py",
    ),
    (
        "Structure & docs",
        f"Displays the {SHORT_NAME} {APP_VERSION} directory tree and file list with a full .py module documentation preview (without executing code).",
        "tools/structure_explorer.py",
    ),
    (
        "Environment Check Module",
        "Checks the Python version, venv, and PEP 668 status, and offers an optional pip upgrade after user confirmation.",
        "tools/env_check.py",
    ),
    (
        f"{SHORT_NAME} {APP_VERSION} Cache Cleaner",
        f"Scans and removes __pycache__ directories and .pyc/.pyo files exclusively within the {SHORT_NAME} {APP_VERSION} project directory, generating a report and logging the operation to JSON.",
        "tools/cache_clean.py",
    ),
    (
        "License Header Checker",
        "Automatically scans source files to verify the presence and consistency of required license headers, helping maintain compliance across the codebase.",
        "tools/license_checker.py",
    ),
    (
        "Meta Inspector",
        "This module verifies binary file signatures (magic bytes), detects EXIF/GPS/XMP metadata and trailing EOF bytes, and safely, losslessly strips them from JPEG, PNG, WebP, and GIF files, offering both GUI and CLI modes along with TXT/CSV/HTML report exports.",
        "tools/meta_inspector.py",
    ),
    (
        "System Pulse — System Resource Monitor",
        "A lightweight, read-only monitor in that tracks CPU, RAM, uptime, disks, and processes in real time with TXT/JSON/HTML report exports.",
        "tools/system_pulse.py",
    ),
    (
        "NetWatch — Ports & Network Connections Inspector",
        "A read-only module for viewing open ports, active connections mapped to processes, and quickly testing TCP ports with TXT/JSON/HTML report exports.",
        "tools/netwatch.py",
    ),
    (
        "Autorun Audit — Startup & Services Inspector",
        "A read-only module (Windows / Linux / macOS) for inspecting startup entries and system services with TXT/JSON/HTML report exports.",
        "tools/autorun_audit.py",
    ),
    (
        "Web Audit — SSL/TLS & HTTP Headers Inspector",
        "A passive module for inspecting SSL/TLS certificates, CSP, and HTTP security headers with TXT/JSON/HTML report exports.",
        "tools/web_audit.py",
    ),
    (
        "Code Hygiene Auditor",
        "A analysis tool for Python, HTML, CSS, PHP, and JS files that checks syntax, tag pairing, CSP compliance, and basic security issues, featuring TXT/CSV/JSON exports, email sharing, and automatic activity logging.",
        "tools/code_auditor.py",
    ),
    (
        "Disk & USB Drive Speed",
        "A tool for benchmarking sequential read/write speeds and random 4K (IOPS) performance on drives and USB media, featuring OS cache bypass, comparison charts, and TXT/CSV/JSON exports.",
        "tools/disk_speed.py",
    ),
    (
        "kajotte-studio-tools Package Manager",
        "A module for managing the kajotte-studio-tools package in the current Python environment. It fetches live metadata, releases, and the README from GitHub and PyPI, handles installation and upgrades via pip, and provides an interactive live preview of ANSI colors, progress bars, and timers.",
        "tools/kajotte_tools_manager.py",
    ),
    (
        "GitHub Repositories Inspector",
        "Discovers public GitHub repositories (default: Kajotte-studio), extracts detected versions, Python requirements, latest releases, and README.md headings, and supports exporting the report to JSON.",
        "tools/github_repos_inspector.py",
    ),
]

# ==============================================================================
# KATEGORIE DLA WIDOKU POGRUPOWANEGO
# Dopisuj tutaj nazwy plików z tools/ — nowe skrypty trafią automatycznie do "custom"
# ==============================================================================
TOOL_CATEGORIES_PL: list[tuple[str, str]] = [
    ("saks", "SAKS i projekt"),
    ("audit", "Audyt systemu i sieci"),
    ("disk", "Dyski i pliki"),
    ("dev", "Kod i generatory"),
    ("notes", "Notatki i produktywność"),
    ("desktop", "Pulpit i skróty"),
    ("custom", "Inne / własne (auto)"),
]

TOOL_CATEGORIES_EN: list[tuple[str, str]] = [
    ("saks", "SAKS & Project"),
    ("audit", "System & Network Audit"),
    ("disk", "Disks & Files"),
    ("dev", "Code & Generators"),
    ("notes", "Notes & Productivity"),
    ("desktop", "Desktop & Shortcuts"),
    ("custom", "Other / Custom (auto)"),
]

TOOL_CATEGORY_MAP: dict[str, str] = {
    # SAKS i projekt
    "autostart_stats.py": "saks",
    "structure_explorer.py": "saks",
    "cache_clean.py": "saks",
    "saks_beta_size.py": "saks",
    "env_check.py": "saks",
    "license_checker.py": "saks",
    "kajotte_tools_manager.py": "saks",
    # Audyt systemu i sieci
    "site_launcher.py": "audit",
    "system_pulse.py": "audit",
    "netwatch.py": "audit",
    "autorun_audit.py": "audit",
    "web_audit.py": "audit",
    "code_auditor.py": "audit",
    "github_repos_inspector.py": "audit",
    # Dyski i pliki
    "disk_map.py": "disk",
    "disk_speed.py": "disk",
    "verifier.py": "disk",
    "meta_inspector.py": "disk",
    # Kod i generatory
    "qr_generator.py": "dev",
    "barcode.py": "dev",
    # Notatki i produktywność
    "notebook.py": "notes",
    "notes_planner.py": "notes",
    # Pulpit i skróty
    "wallpaper_manager.py": "desktop",
    "screensavers.py": "desktop",
}


def _collect_tools_modules(
    configured: list[tuple[str, str, str]],
    auto_desc: str,
) -> list[tuple[str, str, Path, bool]]:
    """Łączy listę zdefiniowaną w pliku z opcjonalnymi skryptami z folderu tools/."""
    items: list[tuple[str, str, Path, bool]] = []
    registered_paths: set[Path] = set()

    for title, desc, rel_path in configured:
        target = (BASE_DIR / rel_path).resolve()
        registered_paths.add(target)
        items.append((title, desc, target, target.is_file()))

    if AUTO_TOOLS_DIR.is_dir():
        for script in sorted(AUTO_TOOLS_DIR.glob("*.py")):
            if script.name.startswith("_"):
                continue
            resolved = script.resolve()
            if resolved in registered_paths:
                continue
            pretty_name = script.stem.replace("_", " ").capitalize()
            items.append((pretty_name, auto_desc, resolved, True))

    return items


def _group_tools_by_category(
    modules: list[tuple[str, str, Path, bool]],
    categories: list[tuple[str, str]],
    category_map: dict[str, str],
) -> list[tuple[str, str, list[tuple[str, str, Path, bool]]]]:
    """Grupuje moduły według zdefiniowanej kolejności kategorii i pomija puste sekcje."""
    buckets: dict[str, list[tuple[str, str, Path, bool]]] = {key: [] for key, _ in categories}
    fallback_key = "custom" if "custom" in buckets else categories[-1][0]

    for item in modules:
        target_path = item[2]
        cat_key = category_map.get(target_path.name, fallback_key)
        if cat_key not in buckets:
            cat_key = fallback_key
        buckets[cat_key].append(item)

    return [
        (key, label, buckets[key])
        for key, label in categories
        if buckets[key]
    ]


def _decode_base64_utf8(raw_text: str) -> str:
    """Dekoduje ciąg Base64 do UTF-8 z obsługą brakującego dopełnienia '='."""
    compact = "".join(raw_text.split())
    if not compact:
        return ""
    padded = compact + ("=" * ((4 - len(compact) % 4) % 4))
    raw_bytes = base64.b64decode(padded.encode("ascii"), validate=True)
    return raw_bytes.decode("utf-8")


def _convert_hex_rgb(raw_text: str, invalid_hint: str) -> tuple[str, str | None]:
    """Konwertuje #RRGGBB / #RGB na rgb(r, g, b) lub r, g, b na #RRGGBB."""
    text = raw_text.strip()
    if not text:
        return "", None

    cleaned_hex = text.lstrip("#")
    if len(cleaned_hex) in (3, 6) and all(c in "0123456789abcdefABCDEF" for c in cleaned_hex):
        if len(cleaned_hex) == 3:
            cleaned_hex = "".join(ch * 2 for ch in cleaned_hex)
        r = int(cleaned_hex[0:2], 16)
        g = int(cleaned_hex[2:4], 16)
        b = int(cleaned_hex[4:6], 16)
        return f"rgb({r}, {g}, {b})", f"#{cleaned_hex.lower()}"

    rgb_match = re.fullmatch(
        r"(?:rgba?\s*\(\s*)?(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\)?",
        text,
        flags=re.IGNORECASE,
    )
    if rgb_match:
        nums = [int(rgb_match.group(1)), int(rgb_match.group(2)), int(rgb_match.group(3))]
        if all(0 <= n <= 255 for n in nums):
            hex_out = f"#{nums[0]:02X}{nums[1]:02X}{nums[2]:02X}"
            return hex_out, hex_out.lower()

    return invalid_hint, None


def _gear_polygon_points(
    cx: float,
    cy: float,
    r_inner: float,
    r_outer: float,
    teeth: int,
    angle_offset: float,
) -> list[float]:
    """Generuje współrzędne wierzchołków koła zębatego dla tk.Canvas."""
    points: list[float] = []
    step = (2.0 * math.pi) / teeth
    for i in range(teeth):
        a0 = angle_offset + i * step
        a1 = a0 + step * 0.22
        a2 = a0 + step * 0.50
        a3 = a0 + step * 0.72
        for radius, ang in (
            (r_inner, a0),
            (r_outer, a1),
            (r_outer, a2),
            (r_inner, a3),
        ):
            points.append(cx + radius * math.cos(ang))
            points.append(cy + radius * math.sin(ang))
    return points


def _center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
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


def _open_tools_window(
    parent: tk.Misc,
    lang: str,
    title: str,
    banner_title: str,
    banner_subtitle: str,
    badge_status: str,
    util_heading: str,
    util_badge: str,
    mode_labels: dict[str, str],
    input_label: str,
    output_label: str,
    b64_encode_label: str,
    b64_decode_label: str,
    b64_invalid_msg: str,
    color_invalid_msg: str,
    token_regen_label: str,
    copy_result_label: str,
    copied_result_prefix: str,
    web_badge: str,
    web_title: str,
    web_desc: str,
    web_url: str,
    open_web_label: str,
    copy_web_label: str,
    hide_web_label: str,
    show_web_label: str,
    list_heading: str,
    list_hint: str,
    view_list_label: str,
    view_cat_label: str,
    expand_all_label: str,
    collapse_all_label: str,
    categories: list[tuple[str, str]],
    auto_desc: str,
    ready_badge: str,
    missing_badge: str,
    run_btn_label: str,
    close_btn_label: str,
    opened_web_prefix: str,
    copied_web_prefix: str,
    launched_mod_prefix: str,
    missing_mod_prefix: str,
    error_prefix: str,
) -> None:
    active_lang = "en" if lang.strip().lower().startswith("en") else "pl"

    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    win.configure(bg="#f5f1e8")

    width, height = 600, 675
    _center_toplevel(win, width, height)

    anim_state = {"phase": 0.0, "chars": 0, "running": True}
    view_state = {"show_web": True}

    def stop_and_close() -> None:
        anim_state["running"] = False
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", stop_and_close)

    # --- Górny baner z kołem zębatym i magistralą danych ---
    hero_height = 122
    canvas = tk.Canvas(
        win,
        width=width,
        height=hero_height,
        bg="#141e30",
        highlightthickness=0,
    )
    canvas.pack(side="top", fill="x")

    canvas.create_line(0, hero_height - 2, width, hero_height - 2, fill="#e09f3e", width=2)

    # Schemat ścieżek sygnałowych po prawej stronie banera
    traces = [
        (415, 32, 575, 32),
        (430, 61, 565, 61),
        (415, 90, 575, 90),
    ]
    pulse_dots: list[tuple[int, int, int, int, float]] = []
    for idx, (x0, y0, x1, y1) in enumerate(traces):
        canvas.create_line(x0, y0, x1, y1, fill="#243859", width=1.5)
        canvas.create_oval(x0 - 2.5, y0 - 2.5, x0 + 2.5, y0 + 2.5, fill="#3b5984", outline="")
        canvas.create_oval(x1 - 2.5, y1 - 2.5, x1 + 2.5, y1 + 2.5, fill="#3b5984", outline="")
        dot_color = "#38bdf8" if idx % 2 == 0 else "#f4a261"
        dot_id = canvas.create_oval(x0 - 3, y0 - 3, x0 + 3, y0 + 3, fill=dot_color, outline="")
        pulse_dots.append((dot_id, x0, x1, y0, idx * 0.33))

    # Lewa odznaka: koło zębate w pierścieniu orbitalnym
    cx, cy = 76, 61
    pulse_ring = canvas.create_oval(
        cx - 41, cy - 41, cx + 41, cy + 41, outline="#2b4c7e", width=2
    )
    arc_outer = canvas.create_arc(
        cx - 35,
        cy - 35,
        cx + 35,
        cy + 35,
        start=0,
        extent=115,
        style=tk.ARC,
        outline="#38bdf8",
        width=2.5,
    )
    arc_inner = canvas.create_arc(
        cx - 29,
        cy - 29,
        cx + 29,
        cy + 29,
        start=180,
        extent=105,
        style=tk.ARC,
        outline="#f4a261",
        width=2,
    )
    canvas.create_oval(
        cx - 23,
        cy - 23,
        cx + 23,
        cy + 23,
        fill="#1e2f4d",
        outline="#60a5fa",
        width=1.5,
    )

    gear_poly = canvas.create_polygon(
        _gear_polygon_points(cx, cy, 11.5, 16.0, 8, 0.0),
        fill="#38bdf8",
        outline="#e0f2fe",
        width=1,
    )
    canvas.create_oval(
        cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5, fill="#141e30", outline="#f4a261", width=1.5
    )

    # Teksty banera
    canvas.create_text(
        142,
        28,
        text=banner_title,
        anchor="w",
        fill="#f8fafc",
        font=("TkDefaultFont", 13, "bold"),
    )
    subtitle_item = canvas.create_text(
        142,
        54,
        text="",
        anchor="w",
        fill="#cbd5e1",
        font=("TkDefaultFont", 9),
    )
    status_dot = canvas.create_oval(142, 84, 150, 92, fill="#22c55e", outline="")
    canvas.create_text(
        158,
        88,
        text=badge_status,
        anchor="w",
        fill="#86efac",
        font=("Consolas", 8, "bold"),
    )

    # --- Treść główna ---
    body = tk.Frame(win, bg="#f5f1e8", padx=18, pady=10)
    body.pack(fill="both", expand=True)

    # Dolny pasek pakowany jako pierwszy, aby przycisk Zamknij był zawsze widoczny
    bottom_bar = tk.Frame(body, bg="#f5f1e8")
    bottom_bar.pack(side="bottom", fill="x", pady=(6, 0))

    status_var = tk.StringVar(value="")
    status_lbl = tk.Label(
        bottom_bar,
        textvariable=status_var,
        bg="#f5f1e8",
        fg="darkgreen",
        font=("TkDefaultFont", 9),
        anchor="w",
    )
    status_lbl.pack(fill="x", pady=(0, 5))

    tk.Button(
        bottom_bar,
        text=close_btn_label,
        width=18,
        bg="#e7e0d2",
        font=("TkDefaultFont", 9),
        command=stop_and_close,
    ).pack()

    # ==========================================================================
    # KARTA 1: WBUDOWANY PRZYBORNIK DEWELOPERSKI (SHA-256 / BASE64 / HEX-RGB / TOKEN)
    # ==========================================================================
    util_card = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=8,
    )
    util_card.pack(side="top", fill="x", pady=(0, 7))

    util_top = tk.Frame(util_card, bg="#fffdf9")
    util_top.pack(fill="x", pady=(0, 5))

    tk.Label(
        util_top,
        text=util_heading,
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        util_top,
        text=util_badge,
        bg="#e0f2fe",
        fg="#0369a1",
        font=("Consolas", 8, "bold"),
        padx=6,
        pady=1,
    ).pack(side="right")

    # Pasek wyboru trybu przybornika
    mode_bar = tk.Frame(util_card, bg="#fffdf9")
    mode_bar.pack(fill="x", pady=(0, 6))

    tool_state = {
        "mode": "sha256",
        "b64_dir": "encode",
        "token": secrets.token_urlsafe(24),
    }

    input_var = tk.StringVar(value="Kajotte Studio")
    output_var = tk.StringVar(value="")

    mode_buttons: dict[str, tk.Button] = {}

    # Wiersz wejściowy
    in_row = tk.Frame(util_card, bg="#fffdf9")
    in_row.pack(fill="x", pady=(0, 4))

    in_lbl = tk.Label(
        in_row,
        text=input_label,
        width=9,
        bg="#fffdf9",
        fg="#475569",
        font=("TkDefaultFont", 8, "bold"),
        anchor="w",
    )
    in_lbl.pack(side="left")

    in_entry = tk.Entry(
        in_row,
        textvariable=input_var,
        bg="#f8fafc",
        fg="#141e30",
        font=("Consolas", 9),
        relief="solid",
        bd=1,
    )
    in_entry.pack(side="left", fill="x", expand=True)

    # Przyciski pomocnicze obok wejścia (Base64 encode/decode lub Nowy Token)
    b64_toggle_btn = tk.Button(
        in_row,
        text=b64_encode_label,
        width=11,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
    )
    regen_token_btn = tk.Button(
        in_row,
        text=token_regen_label,
        width=11,
        bg="#1a4b8c",
        fg="#ffffff",
        activebackground="#235ea8",
        activeforeground="#ffffff",
        cursor="hand2",
        font=("TkDefaultFont", 8, "bold"),
    )

    # Wiersz wynikowy + próbka koloru + Kopiuj
    out_row = tk.Frame(util_card, bg="#fffdf9")
    out_row.pack(fill="x")

    tk.Label(
        out_row,
        text=output_label,
        width=9,
        bg="#fffdf9",
        fg="#475569",
        font=("TkDefaultFont", 8, "bold"),
        anchor="w",
    ).pack(side="left")

    color_swatch = tk.Label(
        out_row,
        text="  ",
        width=3,
        bg="#1a4b8c",
        relief="solid",
        bd=1,
    )

    out_entry = tk.Entry(
        out_row,
        textvariable=output_var,
        state="readonly",
        readonlybackground="#f2ede2",
        fg="#141e30",
        font=("Consolas", 9),
        relief="solid",
        bd=1,
    )
    out_entry.pack(side="left", fill="x", expand=True)

    def copy_tool_output() -> None:
        val = output_var.get()
        if not val:
            return
        win.clipboard_clear()
        win.clipboard_append(val)
        win.update()
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{copied_result_prefix}: {val[:44]}{'...' if len(val) > 44 else ''}")

    tk.Button(
        out_row,
        text=copy_result_label,
        width=9,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        command=copy_tool_output,
    ).pack(side="left", padx=(6, 0))

    def recompute_utility(*_args: object) -> None:
        mode = tool_state["mode"]
        raw = input_var.get()

        if mode == "sha256":
            digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            output_var.set(digest)
        elif mode == "base64":
            if tool_state["b64_dir"] == "encode":
                encoded = base64.b64encode(raw.encode("utf-8")).decode("ascii")
                output_var.set(encoded)
            else:
                try:
                    output_var.set(_decode_base64_utf8(raw))
                except (ValueError, UnicodeDecodeError, base64.binascii.Error):
                    output_var.set(b64_invalid_msg)
        elif mode == "color":
            converted, swatch_hex = _convert_hex_rgb(raw, color_invalid_msg)
            output_var.set(converted)
            color_swatch.configure(bg=swatch_hex if swatch_hex else "#e2e8f0")
        elif mode == "token":
            output_var.set(tool_state["token"])

    def toggle_b64_direction() -> None:
        if tool_state["b64_dir"] == "encode":
            tool_state["b64_dir"] = "decode"
            b64_toggle_btn.configure(text=b64_decode_label)
        else:
            tool_state["b64_dir"] = "encode"
            b64_toggle_btn.configure(text=b64_encode_label)
        recompute_utility()

    def regenerate_token() -> None:
        tool_state["token"] = secrets.token_urlsafe(24)
        recompute_utility()

    b64_toggle_btn.configure(command=toggle_b64_direction)
    regen_token_btn.configure(command=regenerate_token)

    def select_utility_mode(new_mode: str) -> None:
        tool_state["mode"] = new_mode
        for key, btn in mode_buttons.items():
            if key == new_mode:
                btn.configure(bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 8, "bold"))
            else:
                btn.configure(bg="#f2ede2", fg="#141e30", font=("TkDefaultFont", 8))

        b64_toggle_btn.pack_forget()
        regen_token_btn.pack_forget()
        color_swatch.pack_forget()

        if new_mode == "token":
            in_entry.configure(state="disabled")
            regen_token_btn.pack(side="left", padx=(6, 0))
        else:
            in_entry.configure(state="normal")

        if new_mode == "base64":
            b64_toggle_btn.pack(side="left", padx=(6, 0))
        elif new_mode == "color":
            if input_var.get() in ("", "Kajotte Studio"):
                input_var.set("#1a4b8c")
            color_swatch.pack(side="left", padx=(0, 6), before=out_entry)
        elif new_mode == "sha256" and input_var.get() == "#1a4b8c":
            input_var.set("Kajotte Studio")

        recompute_utility()

    for m_key in ("sha256", "base64", "color", "token"):
        btn = tk.Button(
            mode_bar,
            text=mode_labels[m_key],
            bg="#f2ede2",
            fg="#141e30",
            cursor="hand2",
            font=("TkDefaultFont", 8),
            padx=8,
            pady=1,
            command=lambda k=m_key: select_utility_mode(k),
        )
        btn.pack(side="left", padx=(0, 5))
        mode_buttons[m_key] = btn

    input_var.trace_add("write", recompute_utility)
    select_utility_mode("sha256")

    # ==========================================================================
    # KARTA 2: NARZĘDZIA DLA DEWELOPERÓW ONLINE
    # ==========================================================================
    def handle_open_web(target_url: str) -> None:
        try:
            webbrowser.open(target_url, new=2)
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{opened_web_prefix}: {target_url}")
        except webbrowser.Error as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    def handle_copy_web(target_url: str) -> None:
        win.clipboard_clear()
        win.clipboard_append(target_url)
        win.update()
        status_lbl.configure(fg="darkgreen")
        status_var.set(f"{copied_web_prefix}: {target_url}")

    # Kontener na karty zasobów online (chowany/pokazywany przyciskiem zmiany widoku)
    web_cards_container = tk.Frame(body, bg="#f5f1e8")
    web_cards_container.pack(side="top", fill="x")

    web_card = tk.Frame(
        web_cards_container,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
        padx=12,
        pady=7,
    )
    web_card.pack(side="top", fill="x", pady=(0, 7))

    web_top = tk.Frame(web_card, bg="#fffdf9")
    web_top.pack(fill="x")

    tk.Label(
        web_top,
        text=web_title,
        bg="#fffdf9",
        fg="#141e30",
        font=("TkDefaultFont", 9, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        web_top,
        text=web_badge,
        bg="#e8eef7",
        fg="#1a4b8c",
        font=("Consolas", 8, "bold"),
        padx=6,
        pady=1,
    ).pack(side="right")

    tk.Label(
        web_card,
        text=web_desc,
        bg="#fffdf9",
        fg="#334155",
        font=("TkDefaultFont", 8),
        anchor="w",
    ).pack(fill="x", pady=(1, 3))

    web_actions = tk.Frame(web_card, bg="#fffdf9")
    web_actions.pack(fill="x")

    web_link = tk.Label(
        web_actions,
        text=web_url,
        bg="#fffdf9",
        fg="#475569",
        font=("Consolas", 8),
        anchor="w",
    )
    web_link.pack(side="left")

    tk.Button(
        web_actions,
        text=copy_web_label,
        width=9,
        bg="#e7e0d2",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        command=lambda: handle_copy_web(web_url),
    ).pack(side="right")

    btn_web = tk.Button(
        web_actions,
        text=open_web_label,
        width=10,
        bg="#1a4b8c",
        fg="#ffffff",
        activebackground="#235ea8",
        activeforeground="#ffffff",
        cursor="hand2",
        font=("TkDefaultFont", 8, "bold"),
        command=lambda: handle_open_web(web_url),
    )
    btn_web.pack(side="right", padx=(8, 4))
    btn_web.bind("<Enter>", lambda _e: btn_web.configure(bg="#235ea8"))
    btn_web.bind("<Leave>", lambda _e: btn_web.configure(bg="#1a4b8c"))

    # ==========================================================================
    # SEKCJA 3: LOKALNE NARZĘDZIA W PYTHONIE (tools/) — 2 WIDOKI
    # ==========================================================================
    def handle_run_module(mod_title: str, target: Path) -> None:
        if not target.is_file():
            status_lbl.configure(fg="#b45309")
            status_var.set(f"{missing_mod_prefix}: {target.name}")
            return

        child_env = os.environ.copy()
        child_env["SAKS_LANG"] = active_lang

        try:
            subprocess.Popen(
                [sys.executable, str(target), "--lang", active_lang],
                cwd=str(target.parent),
                env=child_env,
            ) # nosec B603
            status_lbl.configure(fg="darkgreen")
            status_var.set(f"{launched_mod_prefix}: {mod_title} ({target.name})")
        except OSError as err:
            status_lbl.configure(fg="firebrick")
            status_var.set(f"{error_prefix}: {err}")

    configured_list = TOOLS_MODULES_PL if active_lang == "pl" else TOOLS_MODULES_EN
    modules = _collect_tools_modules(configured_list, auto_desc)
    grouped_modules = _group_tools_by_category(modules, categories, TOOL_CATEGORY_MAP)

    list_view_state = {"mode": "flat"}  # "flat" | "grouped"
    expanded_cats: set[str] = set()     # np. {"saks"}, żeby otworzyć SAKS na starcie

    list_header = tk.Frame(body, bg="#f5f1e8")
    list_header.pack(side="top", fill="x", pady=(2, 4))

    tk.Label(
        list_header,
        text=list_heading,
        bg="#f5f1e8",
        fg="#141e30",
        font=("TkDefaultFont", 10, "bold"),
        anchor="w",
    ).pack(side="left")

    tk.Label(
        list_header,
        text=f"({len(modules)})",
        bg="#f5f1e8",
        fg="#64748b",
        font=("Consolas", 8),
        anchor="w",
    ).pack(side="left", padx=(6, 0))

    def toggle_web_cards() -> None:
        if view_state["show_web"]:
            web_cards_container.pack_forget()
            view_state["show_web"] = False
            toggle_btn.configure(
                text=show_web_label,
                bg="#1a4b8c",
                fg="#ffffff",
                activebackground="#235ea8",
                activeforeground="#ffffff",
            )
        else:
            web_cards_container.pack(side="top", fill="x", before=list_header)
            view_state["show_web"] = True
            toggle_btn.configure(
                text=hide_web_label,
                bg="#e7e0d2",
                fg="#141e30",
                activebackground="#dbd2c0",
                activeforeground="#141e30",
            )
        list_canvas.yview_moveto(0)

    toggle_btn = tk.Button(
        list_header,
        text=hide_web_label,
        bg="#e7e0d2",
        fg="#141e30",
        activebackground="#dbd2c0",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8, "bold"),
        cursor="hand2",
        padx=8,
        pady=1,
        command=toggle_web_cards,
    )
    toggle_btn.pack(side="right")

    # Pasek przełączania widoku: Lista (płaska) / Kategorie (zwijane sekcje)
    view_bar = tk.Frame(body, bg="#f5f1e8")
    view_bar.pack(side="top", fill="x", pady=(0, 5))

    list_mode_buttons: dict[str, tk.Button] = {}

    hint_lbl = tk.Label(
        view_bar,
        text=list_hint,
        bg="#f5f1e8",
        fg="#64748b",
        font=("Consolas", 8),
        anchor="e",
    )

    expand_all_btn = tk.Button(
        view_bar,
        text=expand_all_label,
        bg="#e7e0d2",
        fg="#141e30",
        activebackground="#dbd2c0",
        activeforeground="#141e30",
        font=("TkDefaultFont", 8),
        cursor="hand2",
        padx=8,
        pady=1,
    )

    list_wrapper = tk.Frame(
        body,
        bg="#fffdf9",
        highlightbackground="#d6cfc2",
        highlightthickness=1,
    )
    list_wrapper.pack(side="top", fill="both", expand=True)

    list_canvas = tk.Canvas(
        list_wrapper,
        bg="#fffdf9",
        height=155,
        highlightthickness=0,
    )
    list_scrollbar = tk.Scrollbar(
        list_wrapper, orient="vertical", command=list_canvas.yview
    )
    list_inner = tk.Frame(list_canvas, bg="#fffdf9")

    list_inner.bind(
        "<Configure>",
        lambda _e: list_canvas.configure(scrollregion=list_canvas.bbox("all")),
    )
    inner_window = list_canvas.create_window((0, 0), window=list_inner, anchor="nw")
    list_canvas.bind(
        "<Configure>",
        lambda e: list_canvas.itemconfigure(inner_window, width=e.width),
    )
    list_canvas.configure(yscrollcommand=list_scrollbar.set)

    list_canvas.pack(side="left", fill="both", expand=True)
    list_scrollbar.pack(side="right", fill="y")

    def _on_mousewheel(event: tk.Event) -> str | None:
        if not list_canvas.winfo_exists():
            return None
        if list_canvas.yview() == (0.0, 1.0):
            return "break"
        if getattr(event, "num", None) == 4:
            list_canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            list_canvas.yview_scroll(1, "units")
        else:
            delta = getattr(event, "delta", 0)
            if delta > 0:
                list_canvas.yview_scroll(-max(1, int(delta / 120)), "units")
            elif delta < 0:
                list_canvas.yview_scroll(max(1, int(-delta / 120)), "units")
        return "break"

    def _bind_scroll_recursive(widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", _on_mousewheel, add="+")
        widget.bind("<Button-4>", _on_mousewheel, add="+")
        widget.bind("<Button-5>", _on_mousewheel, add="+")
        for child in widget.winfo_children():
            _bind_scroll_recursive(child)

    _bind_scroll_recursive(list_wrapper)

    def _set_surfaces_bg(
        hovered: bool,
        surfaces: tuple[tk.Misc, ...],
        base: str,
        hov: str,
    ) -> None:
        bg_val = hov if hovered else base
        for w in surfaces:
            if w.winfo_exists():
                w.configure(bg=bg_val)

    def _on_surfaces_leave(
        event: tk.Event,
        container: tk.Frame,
        surfaces: tuple[tk.Misc, ...],
        base: str,
        hov: str,
    ) -> None:
        if not container.winfo_exists():
            return
        under = container.winfo_containing(event.x_root, event.y_root)
        if _is_descendant(under, container):
            return
        _set_surfaces_bg(False, surfaces, base, hov)

    def _build_tool_row(
        idx: int,
        mod_title: str,
        mod_desc: str,
        target_path: Path,
        exists: bool,
        pad_left: int = 12,
    ) -> None:
        row_bg = "#fffdf9" if idx % 2 == 0 else "#f7f3ea"
        hover_bg = "#efe9dc"

        row = tk.Frame(list_inner, bg=row_bg, padx=0, pady=9)
        row.pack(fill="x")

        inner_row = tk.Frame(row, bg=row_bg)
        inner_row.pack(fill="x", padx=(pad_left, 12))

        run_btn = tk.Button(
            inner_row,
            text=run_btn_label,
            width=10,
            bg="#2b5b44" if exists else "#e2dcd0",
            fg="#ffffff" if exists else "#475569",
            activebackground="#357054",
            activeforeground="#ffffff",
            cursor="hand2" if exists else "arrow",
            font=("TkDefaultFont", 9, "bold" if exists else "normal"),
            command=lambda t=mod_title, p=target_path: handle_run_module(t, p),
        )
        run_btn.pack(side="right", padx=(12, 0), anchor="center")

        info_col = tk.Frame(inner_row, bg=row_bg)
        info_col.pack(side="left", fill="both", expand=True)

        title_line = tk.Frame(info_col, bg=row_bg)
        title_line.pack(fill="x")

        title_lbl = tk.Label(
            title_line,
            text=mod_title,
            bg=row_bg,
            fg="#141e30",
            font=("TkDefaultFont", 9, "bold"),
            anchor="w",
        )
        title_lbl.pack(side="left")

        badge_bg = "#dcfce7" if exists else "#fef3c7"
        badge_fg = "#166534" if exists else "#92400e"
        tk.Label(
            title_line,
            text=ready_badge if exists else missing_badge,
            bg=badge_bg,
            fg=badge_fg,
            font=("Consolas", 7, "bold"),
            padx=5,
            pady=0,
        ).pack(side="left", padx=(8, 0))

        tk.Label(
            title_line,
            text=target_path.name,
            bg="#ece6d8",
            fg="#475569",
            font=("Consolas", 7),
            padx=5,
            pady=0,
        ).pack(side="left", padx=(5, 0))

        desc_lbl = tk.Label(
            info_col,
            text=mod_desc,
            bg=row_bg,
            fg="#334155",
            font=("TkDefaultFont", 8),
            justify="left",
            wraplength=400,
            anchor="nw",
        )
        desc_lbl.pack(fill="x", pady=(4, 0))

        last_wrap = {"w": 400}

        def _sync_wrap(
            event: tk.Event,
            lbl: tk.Label = desc_lbl,
            state: dict[str, int] = last_wrap,
        ) -> None:
            target_w = max(200, event.width - 4)
            if abs(target_w - state["w"]) > 2 and lbl.winfo_exists():
                state["w"] = target_w
                lbl.configure(wraplength=target_w)

        info_col.bind("<Configure>", _sync_wrap)

        row_surfaces = (row, inner_row, info_col, title_line, title_lbl, desc_lbl)
        for surf in row_surfaces:
            surf.bind(
                "<Enter>",
                lambda _e, s=row_surfaces, b=row_bg, h=hover_bg: _set_surfaces_bg(True, s, b, h),
            )
            surf.bind(
                "<Leave>",
                lambda e, c=row, s=row_surfaces, b=row_bg, h=hover_bg: _on_surfaces_leave(e, c, s, b, h),
            )

    def _all_expanded() -> bool:
        return bool(grouped_modules) and all(k in expanded_cats for k, _, _ in grouped_modules)

    def _sync_expand_all_btn() -> None:
        expand_all_btn.configure(
            text=collapse_all_label if _all_expanded() else expand_all_label
        )

    def _refresh_scrollregion(reset_scroll: bool) -> None:
        if not list_canvas.winfo_exists() or not list_inner.winfo_exists():
            return
        list_inner.update_idletasks()
        bbox = list_canvas.bbox("all")
        list_canvas.configure(scrollregion=bbox if bbox else (0, 0, 0, 0))
        if reset_scroll or (bbox and (bbox[3] - bbox[1]) <= list_canvas.winfo_height()):
            list_canvas.yview_moveto(0)

    def _render_tools_list(reset_scroll: bool = False) -> None:
        if not list_inner.winfo_exists():
            return
        for child in list_inner.winfo_children():
            child.destroy()

        if list_view_state["mode"] == "flat":
            for idx, (mod_title, mod_desc, target_path, exists) in enumerate(modules):
                _build_tool_row(idx, mod_title, mod_desc, target_path, exists, pad_left=12)
                if idx < len(modules) - 1:
                    tk.Frame(list_inner, bg="#e5dec9", height=1).pack(fill="x")
        else:
            for g_idx, (cat_key, cat_label, cat_items) in enumerate(grouped_modules):
                is_open = cat_key in expanded_cats
                ready_cnt = sum(1 for item in cat_items if item[3])
                count_text = (
                    str(ready_cnt) if ready_cnt == len(cat_items) else f"{ready_cnt}/{len(cat_items)}"
                )

                hdr_bg = "#e4dcc9" if is_open else "#ede6d6"
                hdr_hover = "#dbd1ba"
                accent_bg = "#1a4b8c" if is_open else "#c8beaa"

                hdr = tk.Frame(list_inner, bg=hdr_bg, cursor="hand2")
                hdr.pack(fill="x")

                tk.Frame(hdr, bg=accent_bg, width=4).pack(side="left", fill="y")

                hdr_content = tk.Frame(hdr, bg=hdr_bg, padx=10, pady=6, cursor="hand2")
                hdr_content.pack(side="left", fill="x", expand=True)

                arrow_lbl = tk.Label(
                    hdr_content,
                    text="▼" if is_open else "▶",
                    bg=hdr_bg,
                    fg="#141e30",
                    font=("TkDefaultFont", 8, "bold"),
                    width=2,
                    cursor="hand2",
                )
                arrow_lbl.pack(side="left")

                cat_lbl = tk.Label(
                    hdr_content,
                    text=cat_label,
                    bg=hdr_bg,
                    fg="#141e30",
                    font=("TkDefaultFont", 9, "bold"),
                    anchor="w",
                    cursor="hand2",
                )
                cat_lbl.pack(side="left", padx=(2, 0))

                count_badge = tk.Label(
                    hdr_content,
                    text=count_text,
                    bg="#141e30" if is_open else "#d8cfb9",
                    fg="#ffffff" if is_open else "#334155",
                    font=("Consolas", 8, "bold"),
                    padx=6,
                    pady=0,
                    cursor="hand2",
                )
                count_badge.pack(side="right")

                hdr_surfaces = (hdr, hdr_content, arrow_lbl, cat_lbl)
                for surf in hdr_surfaces:
                    surf.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))
                    surf.bind(
                        "<Enter>",
                        lambda _e, s=hdr_surfaces, b=hdr_bg, h=hdr_hover: _set_surfaces_bg(True, s, b, h),
                    )
                    surf.bind(
                        "<Leave>",
                        lambda e, c=hdr, s=hdr_surfaces, b=hdr_bg, h=hdr_hover: _on_surfaces_leave(e, c, s, b, h),
                    )
                count_badge.bind("<Button-1>", lambda _e, k=cat_key: toggle_category(k))

                if is_open:
                    tk.Frame(list_inner, bg="#d6cfc2", height=1).pack(fill="x")
                    for idx, (mod_title, mod_desc, target_path, exists) in enumerate(cat_items):
                        _build_tool_row(idx, mod_title, mod_desc, target_path, exists, pad_left=20)
                        if idx < len(cat_items) - 1:
                            tk.Frame(list_inner, bg="#e5dec9", height=1).pack(fill="x")

                if g_idx < len(grouped_modules) - 1:
                    tk.Frame(list_inner, bg="#d6cfc2", height=1).pack(fill="x")

            _sync_expand_all_btn()

        for child in list_inner.winfo_children():
            _bind_scroll_recursive(child)

        _refresh_scrollregion(reset_scroll)

    def toggle_category(cat_key: str) -> None:
        if cat_key in expanded_cats:
            expanded_cats.remove(cat_key)
        else:
            expanded_cats.add(cat_key)
        _render_tools_list(reset_scroll=False)

    def toggle_expand_all() -> None:
        if _all_expanded():
            expanded_cats.clear()
        else:
            expanded_cats.update(k for k, _, _ in grouped_modules)
        _render_tools_list(reset_scroll=False)

    expand_all_btn.configure(command=toggle_expand_all)

    def select_list_mode(new_mode: str) -> None:
        list_view_state["mode"] = new_mode
        for key, btn in list_mode_buttons.items():
            if key == new_mode:
                btn.configure(bg="#141e30", fg="#ffffff", font=("TkDefaultFont", 8, "bold"))
            else:
                btn.configure(bg="#f2ede2", fg="#141e30", font=("TkDefaultFont", 8))

        if new_mode == "grouped":
            hint_lbl.pack_forget()
            expand_all_btn.pack(side="right")
            _sync_expand_all_btn()
        else:
            expand_all_btn.pack_forget()
            hint_lbl.pack(side="right")

        _render_tools_list(reset_scroll=True)

    for v_key, v_label in (("flat", view_list_label), ("grouped", view_cat_label)):
        v_btn = tk.Button(
            view_bar,
            text=v_label,
            bg="#f2ede2",
            fg="#141e30",
            cursor="hand2",
            font=("TkDefaultFont", 8),
            padx=10,
            pady=1,
            command=lambda k=v_key: select_list_mode(k),
        )
        v_btn.pack(side="left", padx=(0, 5))
        list_mode_buttons[v_key] = v_btn

    select_list_mode("flat")

    # --- Pętla animacji banera ---
    def animate() -> None:
        if not anim_state["running"]:
            return
        try:
            if not win.winfo_exists() or not canvas.winfo_exists():
                return

            phase = anim_state["phase"]
            anim_state["phase"] += 0.08

            pulse_r = 40 + 2.6 * math.sin(phase)
            canvas.coords(
                pulse_ring,
                cx - pulse_r,
                cy - pulse_r,
                cx + pulse_r,
                cy + pulse_r,
            )

            canvas.itemconfigure(arc_outer, start=(phase * 42) % 360)
            canvas.itemconfigure(arc_inner, start=(-phase * 56) % 360)

            gear_pts = _gear_polygon_points(cx, cy, 11.5, 16.0, 8, phase * 0.55)
            canvas.coords(gear_poly, *gear_pts)

            for dot_id, x0, x1, y0, shift in pulse_dots:
                progress = ((phase * 0.22) + shift) % 1.0
                dx = x0 + (x1 - x0) * progress
                canvas.coords(dot_id, dx - 3, y0 - 3, dx + 3, y0 + 3)

            dot_color = "#22c55e" if math.sin(phase * 1.6) > -0.3 else "#15803d"
            canvas.itemconfigure(status_dot, fill=dot_color)

            if anim_state["chars"] < len(banner_subtitle):
                anim_state["chars"] += 2
                canvas.itemconfigure(
                    subtitle_item, text=banner_subtitle[: anim_state["chars"]]
                )

            win.after(33, animate)
        except tk.TclError:
            anim_state["running"] = False

    animate()


def open_tools2_pl(parent: tk.Misc) -> None:
    """Otwiera okno modułu Narzędzia dla wersji polskiej."""
    _open_tools_window(
        parent=parent,
        lang="pl",
        title=f"{SHORT_NAME} {APP_VERSION} — Narzędzia i przybornik",
        banner_title="MODUŁ NARZĘDZI KAJOTTE STUDIO",
        banner_subtitle="Przybornik deweloperski na żywo, narzędzia webowe oraz skrypty Python",
        badge_status="NARZĘDZIA • HASH, BASE64, KOLORY I SKRYPTY",
        util_heading="Podręczny przybornik deweloperski (na żywo)",
        util_badge="STDLIB • OFFLINE",
        mode_labels={
            "sha256": "SHA-256",
            "base64": "Base64",
            "color": "HEX ↔ RGB",
            "token": "Token",
        },
        input_label="Wejście:",
        output_label="Wynik:",
        b64_encode_label="Koduj →",
        b64_decode_label="← Dekoduj",
        b64_invalid_msg="Nieprawidłowy ciąg Base64",
        color_invalid_msg="Wpisz np. #1a4b8c lub 26, 75, 140",
        token_regen_label="Generuj",
        copy_result_label="Kopiuj",
        copied_result_prefix="Skopiowano wynik",
        web_badge="KAJOTTE STUDIO ONLINE",
        web_title="Narzędzia dla deweloperów (wersja przeglądarkowa)",
        web_desc="Testowanie kodu, nagłówków, zapytań oraz diagnostyka stron WWW online.",
        web_url=DEV_TOOLS_URL_PL,
        open_web_label="Otwórz",
        copy_web_label="Kopiuj",
        hide_web_label="Ukryj online",
        show_web_label="Pokaż online",
        list_heading="Lokalne narzędzia (Python):",
        list_hint="folder: tools",
        view_list_label="Lista",
        view_cat_label="Kategorie",
        expand_all_label="Rozwiń wszystkie",
        collapse_all_label="Zwiń wszystkie",
        categories=TOOL_CATEGORIES_PL,
        auto_desc="Dodatkowe narzędzie wykryte automatycznie w katalogu tools/",
        ready_badge="GOTOWY",
        missing_badge="BRAK PLIKU",
        run_btn_label="Uruchom",
        close_btn_label="Zamknij",
        opened_web_prefix="Otwarto w przeglądarce",
        copied_web_prefix="Skopiowano adres",
        launched_mod_prefix="Uruchomiono narzędzie",
        missing_mod_prefix="Nie znaleziono pliku narzędzia",
        error_prefix="Błąd",
    )


def open_tools2_en(parent: tk.Misc) -> None:
    """Opens the Tools & Developer Toolbox module window for the English version."""
    _open_tools_window(
        parent=parent,
        lang="en",
        title=f"{SHORT_NAME} {APP_VERSION} — Tools & Toolbox",
        banner_title="KAJOTTE STUDIO TOOLS MODULE",
        banner_subtitle="Live developer utility, web dev tools, and local Python scripts",
        badge_status="TOOLS • HASH, BASE64, COLORS & SCRIPTS",
        util_heading="Quick Developer Toolbox (Live)",
        util_badge="STDLIB • OFFLINE",
        mode_labels={
            "sha256": "SHA-256",
            "base64": "Base64",
            "color": "HEX ↔ RGB",
            "token": "Token",
        },
        input_label="Input:",
        output_label="Output:",
        b64_encode_label="Encode →",
        b64_decode_label="← Decode",
        b64_invalid_msg="Invalid Base64 string",
        color_invalid_msg="Enter e.g. #1a4b8c or 26, 75, 140",
        token_regen_label="Generate",
        copy_result_label="Copy",
        copied_result_prefix="Copied output",
        web_badge="KAJOTTE STUDIO ONLINE",
        web_title="Developer Tools (Web Version)",
        web_desc="Code testing, headers, requests, and online web diagnostics.",
        web_url=DEV_TOOLS_URL_EN,
        open_web_label="Open",
        copy_web_label="Copy",
        hide_web_label="Hide online",
        show_web_label="Show online",
        list_heading="Local tools (Python):",
        list_hint="folder: tools",
        view_list_label="List",
        view_cat_label="Categories",
        expand_all_label="Expand all",
        collapse_all_label="Collapse all",
        categories=TOOL_CATEGORIES_EN,
        auto_desc="Additional tool auto-detected in tools/ directory",
        ready_badge="READY",
        missing_badge="MISSING FILE",
        run_btn_label="Run",
        close_btn_label="Close",
        opened_web_prefix="Opened in browser",
        copied_web_prefix="Copied URL",
        launched_mod_prefix="Launched tool",
        missing_mod_prefix="Tool file not found",
        error_prefix="Error",
    )