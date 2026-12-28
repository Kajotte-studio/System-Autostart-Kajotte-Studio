#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta Directory Size Analyzer
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import csv
import html
import os
import sys
import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
import subprocess # nosec B404

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION

# Ciemna paleta kolorów inspirowana minimalistycznym stylem Kajotte Studio.
# Wszystkie kolory są w jednym miejscu, aby łatwo dopasować je do SysiColors / CSS.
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
}

EXCLUDED_DEV_DIRS = {".git", "__pycache__"}

TRANSLATIONS = {
    "pl": {
        "window_title": "SAKS Beta — Analizator rozmiaru katalogów",
        "header_title": "SAKS BETA — ANALIZATOR ROZMIARU",
        "header_sub": f"Dokładny wykaz wszystkich katalogów i podkatalogów • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "EN",
        "btn_select": "Wybierz katalog",
        "btn_rescan": "Odśwież",
        "btn_view_tree": "Widok: Drzewo",
        "btn_view_flat": "Widok: Lista",
        "btn_unit_1024": "Jednostka: 1024 (KiB/MiB)",
        "btn_unit_1000": "Jednostka: 1000 (KB/MB)",
        "chk_exclude": "Pomiń .git i __pycache__",
        "btn_expand": "Rozwiń wszystko",
        "btn_collapse": "Zwiń",
        "btn_copy": "Kopiuj wykaz",
        "btn_export_txt": "Eksport TXT",
        "btn_export_csv": "Eksport CSV",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "card_total_size": "Rozmiar całkowity",
        "card_exact_bytes": "Dokładnie (bajty)",
        "card_dirs": "Katalogi (podkatalogi)",
        "card_files": "Liczba plików",
        "col_dir": "Katalog",
        "col_total": "Rozmiar całkowity",
        "col_own": "Pliki własne",
        "col_bytes": "Bajty (razem)",
        "col_files": "Pliki (razem)",
        "col_subdirs": "Podkatalogi",
        "col_share": "Udział %",
        "detail_hint": "Kliknij dowolny katalog w tabeli, aby zobaczyć szczegóły (pliki własne i łączne).",
        "detail_fmt": "Ścieżka: {path}  |  Własne: {own_size} ({own_files} pl.)  |  Razem: {total_size} ({exact_bytes}, {total_files} pl., {total_dirs} kat.)",
        "detail_err": "  |  Błąd odczytu: {err}",
        "status_ready": "Gotowy do skanowania.",
        "status_scanning": "Skanowanie katalogu: {path} ...",
        "status_done": "Zakończono: {dirs} podkatalogów, {files} plików, {size} ({ms} ms).",
        "status_done_warn": "Zakończono z ostrzeżeniami: {dirs} kat., {files} pl., {size} • Błędy dostępu: {errs}, pominięte symlinki: {syms}.",
        "status_copied": "Skopiowano pełny wykaz do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "status_no_data": "Brak danych do eksportu.",
        "dialog_pick_title": "Wybierz katalog SAKS beta do obliczenia",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_csv": "Zapisz raport CSV",
        "dialog_save_html": "Zapisz raport HTML (CSP)",
        "dialog_err_title": "Błąd",
        "dialog_err_dir": "Wybrana ścieżka nie istnieje lub nie jest katalogiem:\n{path}",
        "root_label": "{name} (katalog główny)",
        "report_title": "SAKS Beta — Raport rozmiaru katalogów",
        "report_target": "Katalog docelowy",
        "report_date": "Data wygenerowania",
        "report_base": "System jednostek",
        "report_excluded": "Pominięto .git / __pycache__",
        "report_yes": "Tak",
        "report_no": "Nie",
        "report_skipped_symlinks": "Pominięte dowiązania symboliczne",
        "report_errors": "Błędy odczytu",
        "report_own_files": "Pliki własne",
        "report_footer": "Wygenerowano modułem SAKS Beta (GPLv3) • Kajotte-studio.com",
        "empty_badge": "(pusty)",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
    },
    "en": {
        "window_title": "SAKS Beta — Directory Size Analyzer",
        "header_title": "SAKS BETA — SIZE ANALYZER",
        "header_sub": f"Exact breakdown of every directory and subdirectory • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "PL",
        "btn_select": "Select folder",
        "btn_rescan": "Refresh",
        "btn_view_tree": "View: Tree",
        "btn_view_flat": "View: Flat list",
        "btn_unit_1024": "Unit: 1024 (KiB/MiB)",
        "btn_unit_1000": "Unit: 1000 (KB/MB)",
        "chk_exclude": "Skip .git & __pycache__",
        "btn_expand": "Expand all",
        "btn_collapse": "Collapse",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_csv": "Export CSV",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "card_total_size": "Total size",
        "card_exact_bytes": "Exact (bytes)",
        "card_dirs": "Directories (subdirs)",
        "card_files": "Total files",
        "col_dir": "Directory",
        "col_total": "Total size",
        "col_own": "Own files",
        "col_bytes": "Bytes (total)",
        "col_files": "Files (total)",
        "col_subdirs": "Subdirs",
        "col_share": "Share %",
        "detail_hint": "Click any directory row to view exact details (own and recursive counts).",
        "detail_fmt": "Path: {path}  |  Own: {own_size} ({own_files} files)  |  Total: {total_size} ({exact_bytes}, {total_files} files, {total_dirs} dirs)",
        "detail_err": "  |  Read error: {err}",
        "status_ready": "Ready to scan.",
        "status_scanning": "Scanning directory: {path} ...",
        "status_done": "Done: {dirs} subdirectories, {files} files, {size} ({ms} ms).",
        "status_done_warn": "Done with warnings: {dirs} dirs, {files} files, {size} • Access errors: {errs}, skipped symlinks: {syms}.",
        "status_copied": "Full directory breakdown copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "status_no_data": "No scan data available to export.",
        "dialog_pick_title": "Select the SAKS beta folder to analyze",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_csv": "Save CSV report",
        "dialog_save_html": "Save HTML report (CSP)",
        "dialog_err_title": "Error",
        "dialog_err_dir": "The selected path does not exist or is not a directory:\n{path}",
        "root_label": "{name} (root folder)",
        "report_title": "SAKS Beta — Directory Size Report",
        "report_target": "Target directory",
        "report_date": "Generated at",
        "report_base": "Unit base",
        "report_excluded": "Skipped .git / __pycache__",
        "report_yes": "Yes",
        "report_no": "No",
        "report_skipped_symlinks": "Skipped symbolic links",
        "report_errors": "Read errors",
        "report_own_files": "Own files",
        "report_footer": "Generated by SAKS Beta module (GPLv3) • Kajotte-studio.com",
        "empty_badge": "(empty)",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
    },
}

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    _root = tk.Tk()
    _root.withdraw()

    if messagebox.askyesno(
        "SAKS Beta",
        "Czy uruchomić login.py? / Do you want to run login.py?",
    ):
        _login = BASE_DIR / "login.py"
        if _login.exists():
            subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR)) # nosec B603
        else:
            messagebox.showerror(
                "SAKS Beta",
                "Nie znaleziono login.py / Could not find login.py.",
            )

    _root.destroy()
    sys.exit()

def detect_default_dir() -> Path:
    """Zwraca katalog nadrzędny względem katalogu modułu (np. główny katalog nad tools/)."""
    return Path(__file__).resolve().parent.parent


def format_exact_bytes(num_bytes: int) -> str:
    """Formatuje dokładną liczbę bajtów z separatorem spacji."""
    return f"{num_bytes:,}".replace(",", " ") + " B"


def format_size(num_bytes: int, base: int = 1024) -> str:
    """Formatuje rozmiar w systemie binarnym (1024: KiB/MiB) lub dziesiętnym (1000: KB/MB)."""
    units = ("B", "KiB", "MiB", "GiB", "TiB") if base == 1024 else ("B", "KB", "MB", "GB", "TB")
    if num_bytes < base:
        return f"{num_bytes} B"
    value = float(num_bytes)
    idx = 0
    while value >= base and idx < len(units) - 1:
        value /= float(base)
        idx += 1
    return f"{value:.2f} {units[idx]}"


def make_bar(percent: float, width: int = 10) -> str:
    """Tworzy prosty pasek udziału procentowego w znakach Unicode."""
    clamped = max(0.0, min(100.0, percent))
    filled = int(round((clamped / 100.0) * width))
    return "█" * filled + "░" * (width - filled)


def scan_directory(root_path: Path, exclude_dev: bool = False) -> dict:
    """
    Iteracyjnie (bez limitu rekurencji) oblicza dokładny rozmiar każdego katalogu.
    Pomija dowiązania symboliczne, aby uniknąć pętli i podwójnego zliczania.
    """
    start_time = datetime.now()
    root_path = root_path.resolve()

    root_node = {
        "path": root_path,
        "rel_path": ".",
        "name": root_path.name or str(root_path),
        "depth": 0,
        "own_bytes": 0,
        "own_files": 0,
        "total_bytes": 0,
        "total_files": 0,
        "total_dirs": 0,
        "direct_dirs": 0,
        "children": [],
        "error": "",
    }

    stack = [root_node]
    all_nodes = []
    errors = 0
    skipped_symlinks = 0

    while stack:
        node = stack.pop()
        all_nodes.append(node)
        try:
            with os.scandir(node["path"]) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            skipped_symlinks += 1
                            continue
                        if entry.is_file(follow_symlinks=False):
                            stat_res = entry.stat(follow_symlinks=False)
                            node["own_bytes"] += stat_res.st_size
                            node["own_files"] += 1
                        elif entry.is_dir(follow_symlinks=False):
                            if exclude_dev and entry.name in EXCLUDED_DEV_DIRS:
                                continue
                            child_path = Path(entry.path)
                            rel = child_path.relative_to(root_path).as_posix()
                            child_node = {
                                "path": child_path,
                                "rel_path": rel,
                                "name": entry.name,
                                "depth": node["depth"] + 1,
                                "own_bytes": 0,
                                "own_files": 0,
                                "total_bytes": 0,
                                "total_files": 0,
                                "total_dirs": 0,
                                "direct_dirs": 0,
                                "children": [],
                                "error": "",
                            }
                            node["children"].append(child_node)
                            stack.append(child_node)
                    except OSError as exc:
                        errors += 1
                        if not node["error"]:
                            node["error"] = str(exc)
        except OSError as exc:
            errors += 1
            node["error"] = str(exc)

    # Sumowanie od liści do korzenia gwarantuje dokładność każdego katalogu.
    for node in reversed(all_nodes):
        total_bytes = node["own_bytes"]
        total_files = node["own_files"]
        total_dirs = 0
        for child in node["children"]:
            total_bytes += child["total_bytes"]
            total_files += child["total_files"]
            total_dirs += 1 + child["total_dirs"]
        node["total_bytes"] = total_bytes
        node["total_files"] = total_files
        node["total_dirs"] = total_dirs
        node["direct_dirs"] = len(node["children"])
        node["children"].sort(key=lambda c: (-c["total_bytes"], c["name"].lower()))

    elapsed_ms = int((datetime.now() - start_time).total_seconds() * 1000)

    return {
        "root": root_node,
        "all_nodes": all_nodes,
        "errors": errors,
        "skipped_symlinks": skipped_symlinks,
        "exclude_dev": exclude_dev,
        "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_ms": elapsed_ms,
    }


def sort_nodes(nodes: list, sort_key: str, descending: bool) -> list:
    """Sortuje listę węzłów według wybranej kolumny."""
    if sort_key == "name":
        return sorted(nodes, key=lambda n: n["name"].lower(), reverse=descending)
    if sort_key == "rel_path":
        return sorted(nodes, key=lambda n: n["rel_path"].lower(), reverse=descending)
    if sort_key == "own_bytes":
        return sorted(nodes, key=lambda n: (n["own_bytes"], n["name"].lower()), reverse=descending)
    if sort_key == "total_files":
        return sorted(nodes, key=lambda n: (n["total_files"], n["name"].lower()), reverse=descending)
    if sort_key == "total_dirs":
        return sorted(nodes, key=lambda n: (n["total_dirs"], n["name"].lower()), reverse=descending)
    return sorted(nodes, key=lambda n: (n["total_bytes"], n["name"].lower()), reverse=descending)


def flatten_tree_ordered(root: dict, sort_key: str, descending: bool) -> list:
    """Spłaszcza drzewo w kolejności hierarchicznej z posortowanymi podkatalogami."""
    ordered = []

    def walk(node: dict) -> None:
        ordered.append(node)
        for child in sort_nodes(node["children"], sort_key, descending):
            walk(child)

    walk(root)
    return ordered


def build_txt_report(result: dict, lang: str = "pl", base: int = 1024) -> str:
    """Buduje czytelny raport tekstowy z wykazem każdego katalogu."""
    t = TRANSLATIONS[lang]
    root = result["root"]
    total_root = root["total_bytes"]
    ordered = flatten_tree_ordered(root, "total_bytes", True)

    lines = [
        "=" * 92,
        t["report_title"].upper(),
        "=" * 92,
        f"{t['report_target']}: {root['path']}",
        f"{t['report_date']}: {result['scanned_at']}",
        f"{t['report_base']}: {base}",
        f"{t['report_excluded']}: {t['report_yes'] if result['exclude_dev'] else t['report_no']}",
        f"{t['card_total_size']}: {format_size(total_root, base)} ({format_exact_bytes(total_root)})",
        f"{t['card_dirs']}: {root['total_dirs']}",
        f"{t['card_files']}: {root['total_files']}",
        f"{t['report_skipped_symlinks']}: {result['skipped_symlinks']} | {t['report_errors']}: {result['errors']}",
        "-" * 92,
    ]

    for node in ordered:
        pct = (node["total_bytes"] / total_root * 100.0) if total_root > 0 else 0.0
        indent = "  " * node["depth"]
        label = node["name"] + "/" if node["depth"] > 0 else f"[{node['name']}/]"
        if node["total_files"] == 0 and node["total_dirs"] == 0:
            label += f" {t['empty_badge']}"
        err_flag = f" [ERR: {node['error']}]" if node["error"] else ""
        lines.append(
            f"{indent}{label}{err_flag}\n"
            f"{indent}  └─ {format_size(node['total_bytes'], base):>10} | "
            f"{format_exact_bytes(node['total_bytes']):>14} | "
            f"{t['report_own_files']}: {format_size(node['own_bytes'], base)} ({node['own_files']}) | "
            f"{t['col_files']}: {node['total_files']} | "
            f"{t['col_subdirs']}: {node['total_dirs']} | "
            f"{pct:6.2f}%"
        )

    lines.append("-" * 92)
    lines.append(t["report_footer"])
    lines.append("=" * 92)
    return "\n".join(lines)


def build_csv_rows(result: dict, lang: str = "pl", base: int = 1024) -> list:
    """Przygotowuje wiersze raportu CSV."""
    t = TRANSLATIONS[lang]
    root = result["root"]
    total_root = root["total_bytes"]
    ordered = flatten_tree_ordered(root, "total_bytes", True)
    rows = [[
        t["col_dir"],
        "Depth",
        t["col_total"],
        t["col_bytes"],
        t["col_own"],
        "Own bytes",
        t["report_own_files"],
        t["col_files"],
        t["col_subdirs"],
        t["col_share"],
        "Error",
    ]]
    for node in ordered:
        pct = (node["total_bytes"] / total_root * 100.0) if total_root > 0 else 0.0
        rows.append([
            node["rel_path"],
            node["depth"],
            format_size(node["total_bytes"], base),
            node["total_bytes"],
            format_size(node["own_bytes"], base),
            node["own_bytes"],
            node["own_files"],
            node["total_files"],
            node["total_dirs"],
            f"{pct:.2f}",
            node["error"],
        ])
    return rows


def build_html_report(result: dict, default_lang: str = "pl", base: int = 1024) -> str:
    """
    Generuje samodzielny raport w czystym HTML + CSS (zgodny z rygorystycznym CSP).
    Przełącznik języka PL/EN działa w 100% w CSS bez żadnego JavaScriptu.
    """
    root = result["root"]
    total_root = root["total_bytes"]
    ordered = flatten_tree_ordered(root, "total_bytes", True)
    checked_attr = " checked" if default_lang == "en" else ""
    escaped_root = html.escape(str(root["path"]))
    excl_pl = TRANSLATIONS["pl"]["report_yes"] if result["exclude_dev"] else TRANSLATIONS["pl"]["report_no"]
    excl_en = TRANSLATIONS["en"]["report_yes"] if result["exclude_dev"] else TRANSLATIONS["en"]["report_no"]

    rows_html = []
    for node in ordered:
        pct = (node["total_bytes"] / total_root * 100.0) if total_root > 0 else 0.0
        indent_px = node["depth"] * 18
        display_name = html.escape(node["name"] if node["depth"] > 0 else f"{node['name']} (root)")
        rel_escaped = html.escape(node["rel_path"])
        row_cls = "row-root" if node["depth"] == 0 else ("row-err" if node["error"] else "")
        bar_w = max(0.0, min(100.0, pct))
        err_html = f'<div class="err-txt">ERR: {html.escape(node["error"])}</div>' if node["error"] else ""
        rows_html.append(
            f'<tr class="{row_cls}">'
            f'<td style="padding-left:{12 + indent_px}px" title="{rel_escaped}">{display_name}{err_html}</td>'
            f'<td class="num">{html.escape(format_size(node["total_bytes"], base))}</td>'
            f'<td class="num">{html.escape(format_size(node["own_bytes"], base))}</td>'
            f'<td class="num muted">{html.escape(format_exact_bytes(node["total_bytes"]))}</td>'
            f'<td class="num">{node["total_files"]} <span class="muted">({node["own_files"]})</span></td>'
            f'<td class="num">{node["total_dirs"]}</td>'
            f'<td class="num"><span class="pct">{pct:.2f}%</span>'
            f'<span class="bar"><span class="fill" style="width:{bar_w:.2f}%"></span></span></td>'
            f'</tr>'
        )

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>SAKS Beta — Directory Size Report</title>
<style>
- {{ box-sizing: border-box; }}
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
  .page {{ max-width: 1180px; margin: 0 auto; padding: 24px 16px 40px; }}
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
  .card-val {{ font-size: 22px; font-weight: 700; color: {THEME["text_main"]}; }}
  .wrap {{
    overflow-x: auto; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 9px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; white-space: nowrap; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .row-root {{ background: #14223d !important; font-weight: 600; }}
  .row-err td {{ color: {THEME["warn"]}; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .muted {{ color: {THEME["text_muted"]}; }}
  .err-txt {{ font-size: 11px; color: {THEME["warn"]}; }}
  .pct {{ display: inline-block; width: 58px; }}
  .bar {{
    display: inline-block; width: 64px; height: 7px; vertical-align: middle;
    margin-left: 6px; background: {THEME["border"]}; border-radius: 4px; overflow: hidden;
  }}
  .fill {{ display: block; height: 100%; background: {THEME["accent"]}; }}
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
        <span class="t-pl">{html.escape(TRANSLATIONS["pl"]["report_title"])}</span>
        <span class="t-en">{html.escape(TRANSLATIONS["en"]["report_title"])}</span>
      </h1>
      <div class="sub">{escaped_root}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">{html.escape(TRANSLATIONS["pl"]["lang_btn"])}</span>
      <span class="t-en">{html.escape(TRANSLATIONS["en"]["lang_btn"])}</span>
    </label>
  </div>

  <div class="cards">
    <div class="card">
      <div class="card-label"><span class="t-pl">{TRANSLATIONS["pl"]["card_total_size"]}</span><span class="t-en">{TRANSLATIONS["en"]["card_total_size"]}</span></div>
      <div class="card-val">{html.escape(format_size(total_root, base))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{TRANSLATIONS["pl"]["card_exact_bytes"]}</span><span class="t-en">{TRANSLATIONS["en"]["card_exact_bytes"]}</span></div>
      <div class="card-val">{html.escape(format_exact_bytes(total_root))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{TRANSLATIONS["pl"]["card_dirs"]}</span><span class="t-en">{TRANSLATIONS["en"]["card_dirs"]}</span></div>
      <div class="card-val">{root["total_dirs"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{TRANSLATIONS["pl"]["card_files"]}</span><span class="t-en">{TRANSLATIONS["en"]["card_files"]}</span></div>
      <div class="card-val">{root["total_files"]}</div>
    </div>
  </div>

  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{TRANSLATIONS["pl"]["col_dir"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_dir"]}</span></th>
          <th class="num"><span class="t-pl">{TRANSLATIONS["pl"]["col_total"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_total"]}</span></th>
          <th class="num"><span class="t-pl">{TRANSLATIONS["pl"]["col_own"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_own"]}</span></th>
          <th class="num"><span class="t-pl">{TRANSLATIONS["pl"]["col_bytes"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_bytes"]}</span></th>
          <th class="num"><span class="t-pl">{TRANSLATIONS["pl"]["col_files"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_files"]}</span></th>
          <th class="num"><span class="t-pl">{TRANSLATIONS["pl"]["col_subdirs"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_subdirs"]}</span></th>
          <th class="num"><span class="t-pl">{TRANSLATIONS["pl"]["col_share"]}</span><span class="t-en">{TRANSLATIONS["en"]["col_share"]}</span></th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>

  <div class="meta">
    <span class="t-pl">{TRANSLATIONS["pl"]["report_date"]}: {result["scanned_at"]} • {TRANSLATIONS["pl"]["report_base"]}: {base} • {TRANSLATIONS["pl"]["report_excluded"]}: {excl_pl} • {TRANSLATIONS["pl"]["report_skipped_symlinks"]}: {result["skipped_symlinks"]} • {TRANSLATIONS["pl"]["report_errors"]}: {result["errors"]}</span>
    <span class="t-en">{TRANSLATIONS["en"]["report_date"]}: {result["scanned_at"]} • {TRANSLATIONS["en"]["report_base"]}: {base} • {TRANSLATIONS["en"]["report_excluded"]}: {excl_en} • {TRANSLATIONS["en"]["report_skipped_symlinks"]}: {result["skipped_symlinks"]} • {TRANSLATIONS["en"]["report_errors"]}: {result["errors"]}</span>
  </div>
  <footer>
    <span class="t-pl">{html.escape(TRANSLATIONS["pl"]["report_footer"])}</span>
    <span class="t-en">{html.escape(TRANSLATIONS["en"]["report_footer"])}</span>
  </footer>
</div>
</body>
</html>
"""


def run_gui(initial_dir: Path, initial_lang: str = "pl", initial_base: int = 1024, initial_exclude: bool = False) -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class SaksSizeApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.base = initial_base
            self.view_mode = "tree"  # "tree" | "flat"
            self.sort_key = "total_bytes"
            self.sort_desc = True
            self.target_dir = initial_dir
            self.exclude_dev_var = tk.BooleanVar(value=initial_exclude)
            self.scan_result = None
            self._iid_to_node = {}
            self._scan_token = 0
            self._selected_node = None
            self._closing = False

            self.geometry("1140x700")
            self.minsize(840, 520)
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()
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

        def _build_layout(self) -> None:
            # Nagłówek + przycisk zmiany języka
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

            self.btn_lang = self._make_btn(header, self._toggle_language, primary=True)
            self.btn_lang.pack(side="right", padx=14, pady=12)

            # Pasek ścieżki i akcji głównych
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
            self.entry_path.bind("<Return>", lambda _e: self.start_scan(Path(self.path_var.get().strip())))

            self.btn_select = self._make_btn(toolbar, self._pick_folder)
            self.btn_select.pack(side="left", padx=(0, 6))

            self.btn_rescan = self._make_btn(toolbar, self._rescan, primary=True)
            self.btn_rescan.pack(side="left")

            # Drugi pasek: opcje widoku, jednostek i filtrów
            controls = tk.Frame(self, bg=THEME["bg_main"])
            controls.pack(fill="x", padx=14, pady=(2, 8))

            self.btn_view = self._make_btn(controls, self._toggle_view)
            self.btn_view.pack(side="left", padx=(0, 6))

            self.btn_unit = self._make_btn(controls, self._toggle_unit)
            self.btn_unit.pack(side="left", padx=(0, 6))

            self.btn_expand = self._make_btn(controls, self._expand_all)
            self.btn_expand.pack(side="left", padx=(0, 6))

            self.btn_collapse = self._make_btn(controls, self._collapse_all)
            self.btn_collapse.pack(side="left", padx=(0, 12))

            self.chk_exclude = tk.Checkbutton(
                controls,
                variable=self.exclude_dev_var,
                command=self._rescan,
                bg=THEME["bg_main"],
                fg=THEME["text_muted"],
                selectcolor=THEME["bg_card"],
                activebackground=THEME["bg_main"],
                activeforeground=THEME["text_main"],
                font=("Segoe UI", 9),
                cursor="hand2",
            )
            self.chk_exclude.pack(side="left")

            # Karty podsumowania
            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(fill="x", padx=14, pady=(0, 8))
            for col in range(4):
                cards.columnconfigure(col, weight=1, uniform="card")

            self.card_labels = {}
            self.card_values = {}
            for col, key in enumerate(("card_total_size", "card_exact_bytes", "card_dirs", "card_files")):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(8, 2))
                val = tk.Label(
                    card,
                    text="—",
                    bg=THEME["bg_card"],
                    fg=THEME["accent_soft"] if col == 0 else THEME["text_main"],
                    font=("Segoe UI", 15, "bold"),
                )
                val.pack(anchor="w", padx=12, pady=(0, 10))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # Tabela (Treeview) ze scrollbarami
            table_wrap = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            table_wrap.pack(fill="both", expand=True, padx=14, pady=(0, 6))
            table_wrap.rowconfigure(0, weight=1)
            table_wrap.columnconfigure(0, weight=1)

            self.cols = ("total", "own", "bytes", "files", "subdirs", "share")
            self.tree = ttk.Treeview(table_wrap, columns=self.cols, show="tree headings", style="Saks.Treeview")
            self.tree.grid(row=0, column=0, sticky="nsew")

            vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview, style="Saks.Vertical.TScrollbar")
            vsb.grid(row=0, column=1, sticky="ns")
            hsb = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.tree.xview, style="Saks.Horizontal.TScrollbar")
            hsb.grid(row=1, column=0, sticky="ew")
            self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

            self.tree.column("#0", width=330, minwidth=180, anchor="w")
            self.tree.column("total", width=130, minwidth=100, anchor="e")
            self.tree.column("own", width=115, minwidth=95, anchor="e")
            self.tree.column("bytes", width=145, minwidth=110, anchor="e")
            self.tree.column("files", width=100, minwidth=80, anchor="e")
            self.tree.column("subdirs", width=100, minwidth=80, anchor="e")
            self.tree.column("share", width=165, minwidth=130, anchor="w")

            self.tree.tag_configure("root", background="#14223d", foreground="#ffffff")
            self.tree.tag_configure("even", background=THEME["bg_panel"], foreground=THEME["text_main"])
            self.tree.tag_configure("odd", background=THEME["bg_row_alt"], foreground=THEME["text_main"])
            self.tree.tag_configure("empty", foreground=THEME["text_muted"])
            self.tree.tag_configure("error", foreground=THEME["warn"])

            self.tree.heading("#0", command=lambda: self._on_sort("name"))
            self.tree.heading("total", command=lambda: self._on_sort("total_bytes"))
            self.tree.heading("own", command=lambda: self._on_sort("own_bytes"))
            self.tree.heading("bytes", command=lambda: self._on_sort("total_bytes"))
            self.tree.heading("files", command=lambda: self._on_sort("total_files"))
            self.tree.heading("subdirs", command=lambda: self._on_sort("total_dirs"))
            self.tree.heading("share", command=lambda: self._on_sort("total_bytes"))

            self.tree.bind("<<TreeviewSelect>>", self._on_select_row)

            # Pasek szczegółów zaznaczonego katalogu
            self.lbl_detail = tk.Label(
                self,
                bg=THEME["bg_card"],
                fg=THEME["text_muted"],
                anchor="w",
                padx=12,
                pady=6,
                font=("Consolas", 9),
                highlightbackground=THEME["border"],
                highlightthickness=1,
            )
            self.lbl_detail.pack(fill="x", padx=14, pady=(0, 6))

            # Stopka: status, przyciski eksportu i przycisk Zamknij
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

        def _update_headings(self) -> None:
            def arrow(key: str) -> str:
                if self.sort_key != key:
                    return ""
                return " ▼" if self.sort_desc else " ▲"

            self.tree.heading("#0", text=self._t("col_dir") + arrow("name" if self.view_mode == "tree" else "rel_path"))
            self.tree.heading("total", text=self._t("col_total") + arrow("total_bytes"))
            self.tree.heading("own", text=self._t("col_own") + arrow("own_bytes"))
            self.tree.heading("bytes", text=self._t("col_bytes") + arrow("total_bytes"))
            self.tree.heading("files", text=self._t("col_files") + arrow("total_files"))
            self.tree.heading("subdirs", text=self._t("col_subdirs") + arrow("total_dirs"))
            self.tree.heading("share", text=self._t("col_share") + arrow("total_bytes"))

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            self.btn_select.configure(text=self._t("btn_select"))
            self.btn_rescan.configure(text=self._t("btn_rescan"))
            self.btn_view.configure(
                text=self._t("btn_view_tree") if self.view_mode == "tree" else self._t("btn_view_flat")
            )
            self.btn_unit.configure(
                text=self._t("btn_unit_1024") if self.base == 1024 else self._t("btn_unit_1000")
            )
            self.chk_exclude.configure(text=self._t("chk_exclude"))
            self.btn_expand.configure(text=self._t("btn_expand"))
            self.btn_collapse.configure(text=self._t("btn_collapse"))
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
                self._update_detail_bar(self._selected_node)
            else:
                self.lbl_detail.configure(text=self._t("detail_hint"))
                self.lbl_status.configure(text=self._t("status_ready"), fg=THEME["text_muted"])

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _toggle_view(self) -> None:
            self.view_mode = "flat" if self.view_mode == "tree" else "tree"
            if self.view_mode == "flat" and self.sort_key == "name":
                self.sort_key = "rel_path"
            elif self.view_mode == "tree" and self.sort_key == "rel_path":
                self.sort_key = "name"
            self.btn_view.configure(
                text=self._t("btn_view_tree") if self.view_mode == "tree" else self._t("btn_view_flat")
            )
            state = "normal" if self.view_mode == "tree" else "disabled"
            self.btn_expand.configure(state=state)
            self.btn_collapse.configure(state=state)
            self._update_headings()
            self._render_results()

        def _toggle_unit(self) -> None:
            self.base = 1000 if self.base == 1024 else 1024
            self.btn_unit.configure(
                text=self._t("btn_unit_1024") if self.base == 1024 else self._t("btn_unit_1000")
            )
            if self.scan_result:
                self._render_results()
                self._update_detail_bar(self._selected_node)

        def _on_sort(self, key: str) -> None:
            if key == "name" and self.view_mode == "flat":
                key = "rel_path"
            if self.sort_key == key:
                self.sort_desc = not self.sort_desc
            else:
                self.sort_key = key
                self.sort_desc = key not in ("name", "rel_path")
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

            self.target_dir = path.resolve()
            self.path_var.set(str(self.target_dir))
            self._scan_token += 1
            token = self._scan_token
            exclude = self.exclude_dev_var.get()

            self.lbl_status.configure(text=self._t("status_scanning").format(path=self.target_dir), fg=THEME["accent_soft"])
            self.btn_rescan.configure(state="disabled")

            def worker() -> None:
                res = scan_directory(self.target_dir, exclude_dev=exclude)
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
            self._selected_node = result["root"]
            self.btn_rescan.configure(state="normal")
            self._render_results()
            self._update_detail_bar(self._selected_node)

        def _row_values(self, node: dict, total_root: int) -> tuple:
            pct = (node["total_bytes"] / total_root * 100.0) if total_root > 0 else 0.0
            return (
                format_size(node["total_bytes"], self.base),
                format_size(node["own_bytes"], self.base),
                format_exact_bytes(node["total_bytes"]),
                str(node["total_files"]),
                str(node["total_dirs"]),
                f"{pct:6.2f}%  {make_bar(pct, 10)}",
            )

        def _render_results(self) -> None:
            self.tree.delete(*self.tree.get_children())
            self._iid_to_node.clear()
            if not self.scan_result:
                return

            root = self.scan_result["root"]
            total_root = root["total_bytes"]

            self.card_values["card_total_size"].configure(text=format_size(total_root, self.base))
            self.card_values["card_exact_bytes"].configure(text=format_exact_bytes(total_root))
            self.card_values["card_dirs"].configure(text=str(root["total_dirs"]))
            self.card_values["card_files"].configure(text=str(root["total_files"]))

            row_counter = [0]

            def pick_tags(node: dict) -> tuple:
                if node["depth"] == 0:
                    return ("root",)
                base_tag = "even" if row_counter[0] % 2 == 0 else "odd"
                row_counter[0] += 1
                tags = [base_tag]
                if node["error"]:
                    tags.append("error")
                elif node["total_files"] == 0 and node["total_dirs"] == 0:
                    tags.append("empty")
                return tuple(tags)

            if self.view_mode == "tree":
                def insert_node(parent_iid: str, node: dict, opened: bool) -> None:
                    label = self._t("root_label").format(name=node["name"]) if node["depth"] == 0 else node["name"]
                    if node["depth"] > 0 and node["total_files"] == 0 and node["total_dirs"] == 0:
                        label += f" {self._t('empty_badge')}"
                    iid = self.tree.insert(
                        parent_iid,
                        "end",
                        text=label,
                        values=self._row_values(node, total_root),
                        open=opened,
                        tags=pick_tags(node),
                    )
                    self._iid_to_node[iid] = node
                    for child in sort_nodes(node["children"], self.sort_key, self.sort_desc):
                        insert_node(iid, child, opened=(child["depth"] <= 1))

                insert_node("", root, opened=True)
            else:
                flat_nodes = sort_nodes(self.scan_result["all_nodes"], self.sort_key, self.sort_desc)
                for node in flat_nodes:
                    label = self._t("root_label").format(name=node["name"]) if node["depth"] == 0 else node["rel_path"]
                    iid = self.tree.insert(
                        "",
                        "end",
                        text=label,
                        values=self._row_values(node, total_root),
                        tags=pick_tags(node),
                    )
                    self._iid_to_node[iid] = node

            errs = self.scan_result["errors"]
            syms = self.scan_result["skipped_symlinks"]
            if errs or syms:
                msg = self._t("status_done_warn").format(
                    dirs=root["total_dirs"],
                    files=root["total_files"],
                    size=format_size(total_root, self.base),
                    errs=errs,
                    syms=syms,
                )
                self.lbl_status.configure(text=msg, fg=THEME["warn"])
            else:
                msg = self._t("status_done").format(
                    dirs=root["total_dirs"],
                    files=root["total_files"],
                    size=format_size(total_root, self.base),
                    ms=self.scan_result["elapsed_ms"],
                )
                self.lbl_status.configure(text=msg, fg=THEME["ok"])

        def _on_select_row(self, _event=None) -> None:
            sel = self.tree.selection()
            if not sel:
                return
            node = self._iid_to_node.get(sel[0])
            self._selected_node = node
            self._update_detail_bar(node)

        def _update_detail_bar(self, node) -> None:
            if not node:
                self.lbl_detail.configure(text=self._t("detail_hint"), fg=THEME["text_muted"])
                return
            text = self._t("detail_fmt").format(
                path=node["rel_path"] if node["depth"] > 0 else ".",
                own_size=format_size(node["own_bytes"], self.base),
                own_files=node["own_files"],
                total_size=format_size(node["total_bytes"], self.base),
                exact_bytes=format_exact_bytes(node["total_bytes"]),
                total_files=node["total_files"],
                total_dirs=node["total_dirs"],
            )
            if node["error"]:
                text += self._t("detail_err").format(err=node["error"])
                self.lbl_detail.configure(text=text, fg=THEME["warn"])
            else:
                self.lbl_detail.configure(text=text, fg=THEME["text_main"])

        def _set_all_open(self, opened: bool) -> None:
            def recurse(iid: str) -> None:
                self.tree.item(iid, open=opened)
                for child_iid in self.tree.get_children(iid):
                    recurse(child_iid)

            for top_iid in self.tree.get_children(""):
                recurse(top_iid)

        def _expand_all(self) -> None:
            self._set_all_open(True)

        def _collapse_all(self) -> None:
            self._set_all_open(False)
            roots = self.tree.get_children("")
            if roots:
                self.tree.item(roots[0], open=True)

        def _copy_report(self) -> None:
            if not self.scan_result:
                self.lbl_status.configure(text=self._t("status_no_data"), fg=THEME["warn"])
                return
            report = build_txt_report(self.scan_result, self.lang, self.base)
            self.clipboard_clear()
            self.clipboard_append(report)
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

        def _export_txt(self) -> None:
            if not self.scan_result:
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_txt"),
                defaultextension=".txt",
                initialfile="saks_beta_size.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_txt_report(self.scan_result, self.lang, self.base), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_csv(self) -> None:
            if not self.scan_result:
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_csv"),
                defaultextension=".csv",
                initialfile="saks_beta_size.csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            )
            if out:
                delimiter = ";" if self.lang == "pl" else ","
                rows = build_csv_rows(self.scan_result, self.lang, self.base)
                with open(out, "w", encoding="utf-8-sig", newline="") as fh:
                    writer = csv.writer(fh, delimiter=delimiter)
                    writer.writerows(rows)
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_html(self) -> None:
            if not self.scan_result:
                return
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_html"),
                defaultextension=".html",
                initialfile="saks_beta_size.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                content = build_html_report(self.scan_result, self.lang, self.base)
                Path(out).write_text(content, encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksSizeApp()
    app.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="SAKS Beta Directory Size Analyzer")
    parser.add_argument("path", nargs="?", help="Path to saks_beta directory")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    parser.add_argument("--base", type=int, choices=(1000, 1024), default=1024, help="Unit base: 1024 or 1000")
    parser.add_argument("--exclude-dev", action="store_true", help="Skip .git and __pycache__ folders")
    args = parser.parse_args()

    target = Path(args.path) if args.path else detect_default_dir()

    if args.cli:
        if not target.is_dir():
            print(TRANSLATIONS[args.lang]["dialog_err_dir"].format(path=target), file=sys.stderr)
            sys.exit(1)
        result = scan_directory(target, exclude_dev=args.exclude_dev)
        print(build_txt_report(result, args.lang, args.base))
        return

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        result = scan_directory(target, exclude_dev=args.exclude_dev)
        print(build_txt_report(result, args.lang, args.base))
        return

    run_gui(target, initial_lang=args.lang, initial_base=args.base, initial_exclude=args.exclude_dev)


if __name__ == "__main__":
    main()