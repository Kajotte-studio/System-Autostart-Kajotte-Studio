#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta Autorun Audit (Startup & Services Inspector)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import configparser
import html
import json
import os
import platform
import plistlib
import socket
import subprocess # nosec B404
import sys
import threading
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
    "text_main": "#e5e7eb",
    "text_muted": "#94a3b8",
    "ok": "#34d399",
    "warn": "#fbbf24",
    "err": "#f87171",
}

TRANSLATIONS = {
    "pl": {
        "window_title": "SAKS Beta — Autorun Audit (Autostart i usługi)",
        "header_title": "SAKS BETA — AUTORUN AUDIT",
        "header_sub": f"Inspektor wpisów autostartu i usług (Windows / Linux / macOS) • Tryb tylko do odczytu • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "EN",
        "card_os": "System",
        "card_startup": "Wpisy autostartu",
        "card_services": "Usługi (aktywne / lista)",
        "card_total": "Wszystkie wpisy",
        "tab_startup": "Wpisy autostartu",
        "tab_services": "Usługi systemowe",
        "lbl_filter": "Filtr:",
        "lbl_source": "Źródło:",
        "btn_refresh": "Odśwież skan",
        "col_name": "Nazwa",
        "col_command": "Polecenie / Ścieżka",
        "col_source": "Źródło",
        "col_scope": "Zakres",
        "col_state": "Stan",
        "col_svc_name": "Nazwa usługi",
        "col_svc_display": "Opis / Jednostka",
        "btn_copy": "Kopiuj raport",
        "btn_export_txt": "Eksport TXT",
        "btn_export_json": "Eksport JSON",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy (tryb tylko do odczytu).",
        "status_loading": "Skanowanie wpisów autostartu i usług...",
        "status_ok": "Aktualizacja: {time} • Autostart: {st_cnt} • Usługi: {svc_cnt}",
        "status_copied": "Skopiowano raport autostartu do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_json": "Zapisz raport JSON",
        "dialog_save_html": "Zapisz raport HTML",
        "report_title": "SAKS Beta — Raport Autorun Audit (Autostart i usługi)",
        "report_date": "Data wygenerowania",
        "report_host": "Host",
        "report_os": "System",
        "report_footer": "Wygenerowano modułem SAKS Beta (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Odczyt jest w pełni pasywny (read-only) i nie modyfikuje rejestru, usług ani plików.",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
    },
    "en": {
        "window_title": "SAKS Beta — Autorun Audit (Startup & Services)",
        "header_title": "SAKS BETA — AUTORUN AUDIT",
        "header_sub": f"Startup entries & services inspector (Windows / Linux / macOS) • Read-only • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "PL",
        "card_os": "OS",
        "card_startup": "Startup entries",
        "card_services": "Services (active / list)",
        "card_total": "Total entries",
        "tab_startup": "Startup entries",
        "tab_services": "System services",
        "lbl_filter": "Filter:",
        "lbl_source": "Source:",
        "btn_refresh": "Refresh scan",
        "col_name": "Name",
        "col_command": "Command / Path",
        "col_source": "Source",
        "col_scope": "Scope",
        "col_state": "State",
        "col_svc_name": "Service name",
        "col_svc_display": "Description / Unit",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_json": "Export JSON",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "status_ready": "Ready (read-only mode).",
        "status_loading": "Scanning startup entries and services...",
        "status_ok": "Updated: {time} • Startup: {st_cnt} • Services: {svc_cnt}",
        "status_copied": "Autorun report copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_json": "Save JSON report",
        "dialog_save_html": "Save HTML report",
        "report_title": "SAKS Beta — Autorun Audit Report (Startup & Services)",
        "report_date": "Generated at",
        "report_host": "Host",
        "report_os": "OS",
        "report_footer": "Generated by SAKS Beta module (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Inspection is strictly read-only and does not modify registry, services, or files.",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
    },
}

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
LAST_ACTIVITY_FILE = DATA_DIR / "autorun_audit_last.json"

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
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR))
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


def save_last_activity(snap: dict | None) -> None:
    """Zapisuje wyłącznie ostatnią migawkę audytu do data/autorun_audit_last.json."""
    if not snap:
        return
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LAST_ACTIVITY_FILE.write_text(
            json.dumps(snap, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass


def _collect_windows() -> tuple:
    """Odczytuje wpisy rejestru Run/RunOnce, katalogi Startup oraz usługi na Windows."""
    startup = []
    services = []

    try:
        import winreg

        reg_targets = [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "Registry: Run", "User"),
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "Registry: RunOnce", "User"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "Registry: Run", "System"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "Registry: RunOnce", "System"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "Registry: Run (32-bit)", "System"),
        ]
        for root, path, source, scope in reg_targets:
            try:
                with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as key:
                    idx = 0
                    while True:
                        try:
                            name, val, _vtype = winreg.EnumValue(key, idx)
                            idx += 1
                            startup.append({
                                "name": str(name),
                                "command": str(val),
                                "source": source,
                                "scope": scope,
                                "state": "Enabled",
                            })
                        except OSError:
                            break
            except OSError:
                continue
    except ImportError:
        pass

    startup_dirs = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        startup_dirs.append((Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup", "User"))
    progdata = os.environ.get("PROGRAMDATA")
    if progdata:
        startup_dirs.append((Path(progdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup", "System"))

    for sdir, scope in startup_dirs:
        if sdir.exists() and sdir.is_dir():
            try:
                for item in sorted(sdir.iterdir()):
                    if item.name.lower() == "desktop.ini":
                        continue
                    startup.append({
                        "name": item.stem,
                        "command": str(item),
                        "source": "Startup Folder",
                        "scope": scope,
                        "state": "Enabled",
                    })
            except OSError:
                continue

    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        out = subprocess.check_output(
            ["sc", "query", "type=", "service", "state=", "all"],
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
            creationflags=creationflags,
        )
        cur_name = ""
        cur_display = ""
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("SERVICE_NAME:"):
                cur_name = s.split(":", 1)[1].strip()
            elif s.startswith("DISPLAY_NAME:"):
                cur_display = s.split(":", 1)[1].strip()
            elif s.startswith("STATE:") and cur_name:
                parts = s.split()
                state_str = parts[3] if len(parts) >= 4 else s.split(":", 1)[1].strip()
                services.append({
                    "name": cur_name,
                    "display": cur_display or cur_name,
                    "state": state_str,
                    "scope": "System",
                })
                cur_name = ""
                cur_display = ""
    except (OSError, subprocess.SubprocessError):
        pass

    return startup, services


def _collect_linux() -> tuple:
    """Odczytuje pliki .desktop autostartu, crontab oraz usługi systemd --user na Linux."""
    startup = []
    services = []

    desktop_dirs = [
        (Path.home() / ".config" / "autostart", "User"),
        (Path("/etc/xdg/autostart"), "System"),
    ]
    for ddir, scope in desktop_dirs:
        if not ddir.exists() or not ddir.is_dir():
            continue
        try:
            for item in sorted(ddir.glob("*.desktop")):
                cfg = configparser.ConfigParser(interpolation=None)
                try:
                    cfg.read(item, encoding="utf-8")
                    sec = cfg["Desktop Entry"] if "Desktop Entry" in cfg else {}
                    name = sec.get("Name", item.stem)
                    cmd = sec.get("Exec", str(item))
                    hidden = sec.get("Hidden", "false").lower() == "true"
                    enabled = sec.get("X-GNOME-Autostart-enabled", "true").lower() != "false"
                    state = "Disabled" if (hidden or not enabled) else "Enabled"
                    startup.append({
                        "name": name,
                        "command": cmd,
                        "source": "XDG Autostart",
                        "scope": scope,
                        "state": state,
                    })
                except (configparser.Error, OSError):
                    continue
        except OSError:
            continue

    try:
        out = subprocess.check_output(
            ["crontab", "-l"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        for line in out.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            startup.append({
                "name": "cron",
                "command": s,
                "source": "Crontab",
                "scope": "User",
                "state": "Enabled",
            })
    except (OSError, subprocess.SubprocessError):
        pass

    try:
        out = subprocess.check_output(
            ["systemctl", "--user", "list-unit-files", "--type=service", "--no-pager", "--no-legend"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=4,
        )
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                services.append({
                    "name": parts[0],
                    "display": parts[0],
                    "state": parts[1],
                    "scope": "User",
                })
    except (OSError, subprocess.SubprocessError):
        pass

    return startup, services


def _collect_macos() -> tuple:
    """Odczytuje pliki .plist LaunchAgents / LaunchDaemons oraz launchctl na macOS."""
    startup = []
    services = []

    plist_dirs = [
        (Path.home() / "Library" / "LaunchAgents", "LaunchAgents", "User"),
        (Path("/Library/LaunchAgents"), "LaunchAgents", "System"),
        (Path("/Library/LaunchDaemons"), "LaunchDaemons", "System"),
    ]
    for pdir, source, scope in plist_dirs:
        if not pdir.exists() or not pdir.is_dir():
            continue
        try:
            for item in sorted(pdir.glob("*.plist")):
                try:
                    with item.open("rb") as fh:
                        data = plistlib.load(fh)
                    label = str(data.get("Label", item.stem))
                    prog = data.get("Program")
                    prog_args = data.get("ProgramArguments")
                    if prog:
                        cmd = str(prog)
                    elif isinstance(prog_args, list):
                        cmd = " ".join(str(x) for x in prog_args)
                    else:
                        cmd = str(item)
                    disabled = bool(data.get("Disabled", False))
                    run_at_load = bool(data.get("RunAtLoad", False))
                    state = "Disabled" if disabled else ("RunAtLoad" if run_at_load else "Loaded/Manual")
                    startup.append({
                        "name": label,
                        "command": cmd,
                        "source": source,
                        "scope": scope,
                        "state": state,
                    })
                except (OSError, ValueError, plistlib.InvalidFileException):
                    continue
        except OSError:
            continue

    try:
        out = subprocess.check_output(
            ["launchctl", "list"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=4,
        )
        for line in out.splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) >= 3:
                pid, status, label = parts[0].strip(), parts[1].strip(), parts[2].strip()
                state = f"RUNNING (PID {pid})" if pid != "-" else f"Exit {status}"
                services.append({
                    "name": label,
                    "display": label,
                    "state": state,
                    "scope": "User",
                })
    except (OSError, subprocess.SubprocessError):
        pass

    return startup, services


def collect_autorun_audit() -> dict:
    """Zbiera wpisy autostartu i usługi dla bieżącego systemu operacyjnego."""
    system = platform.system().lower()
    if system == "windows":
        startup, services = _collect_windows()
    elif system == "darwin":
        startup, services = _collect_macos()
    else:
        startup, services = _collect_linux()

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "host": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "startup_count": len(startup),
        "services_count": len(services),
        "total_count": len(startup) + len(services),
        "startup_entries": startup,
        "services": services,
    }


def build_txt_report(snap: dict, lang: str = "pl") -> str:
    t = TRANSLATIONS[lang]
    lines = [
        "=" * 94,
        t["report_title"].upper(),
        "=" * 94,
        f"{t['report_date']}: {snap['timestamp']}",
        f"{t['report_host']}: {snap['host']} | {t['report_os']}: {snap['os']}",
        f"{t['card_startup']}: {snap['startup_count']} | {t['card_services']}: {snap['services_count']}",
        t["report_readonly"],
        "-" * 94,
        t["tab_startup"].upper(),
    ]
    for e in snap.get("startup_entries", []):
        lines.append(f"  [{e['scope']:<6}] {e['source']:<20} | {e['name']} -> {e['command']} ({e['state']})")
    lines.append("-" * 94)
    lines.append(f"{t['tab_services'].upper()} (TOP 100)")
    for s in snap.get("services", [])[:100]:
        lines.append(f"  [{s['state']:<10}] {s['name']:<32} | {s['display']}")
    lines.append("-" * 94)
    lines.append(t["report_footer"])
    lines.append("=" * 94)
    return "\n".join(lines)


def build_html_report(snap: dict, default_lang: str = "pl") -> str:
    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    checked_attr = " checked" if default_lang == "en" else ""

    st_rows = []
    for e in snap.get("startup_entries", []):
        st_rows.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(e['name'])}</td>"
            f"<td class='mono'>{html.escape(e['command'])}</td>"
            f"<td>{html.escape(e['source'])}</td>"
            f"<td>{html.escape(e['scope'])}</td>"
            f"<td><span class='badge st-ok'>{html.escape(e['state'])}</span></td>"
            f"</tr>"
        )

    svc_rows = []
    for s in snap.get("services", []):
        st_up = s["state"].upper()
        cls = "st-ok" if ("RUNNING" in st_up or "ENABLED" in st_up) else "st-muted"
        svc_rows.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(s['name'])}</td>"
            f"<td>{html.escape(s['display'])}</td>"
            f"<td><span class='badge {cls}'>{html.escape(s['state'])}</span></td>"
            f"<td>{html.escape(s['scope'])}</td>"
            f"</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>SAKS Beta — Autorun Audit Report</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: {THEME["bg_main"]}; color: {THEME["text_main"]}; line-height: 1.45;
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
  h1 {{ margin: 0; font-size: 20px; color: {THEME["accent_soft"]}; }}
  h2 {{ margin: 22px 0 8px; font-size: 15px; color: {THEME["accent_soft"]}; }}
  .sub {{ margin-top: 4px; font-size: 13px; color: {THEME["text_muted"]}; }}
  .lang-btn {{
    cursor: pointer; user-select: none; padding: 8px 14px; border-radius: 6px;
    background: {THEME["accent"]}; color: #fff; font-weight: 600; font-size: 13px;
  }}
  .cards {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px; margin: 16px 0;
  }}
  .card {{
    background: {THEME["bg_card"]}; border: 1px solid {THEME["border"]};
    border-radius: 8px; padding: 14px 16px;
  }}
  .card-label {{ font-size: 12px; color: {THEME["text_muted"]}; margin-bottom: 4px; }}
  .card-val {{ font-size: 22px; font-weight: 700; color: {THEME["accent_soft"]}; }}
  .wrap {{
    overflow-x: auto; background: {THEME["bg_panel"]};
    border: 1px solid {THEME["border"]}; border-radius: 10px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 8px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; word-break: break-word; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 12px; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 600; border: 1px solid transparent; white-space: nowrap;
  }}
  .st-ok {{ color: {THEME["ok"]}; background: #0f2c27; border-color: #1f5c4e; }}
  .st-muted {{ color: {THEME["text_muted"]}; background: #1e293b; border-color: #334155; }}
  footer {{ margin-top: 20px; text-align: center; font-size: 12px; color: {THEME["text_muted"]}; }}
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
      <div class="sub">{html.escape(snap["host"])} • {html.escape(snap["os"])} • {html.escape(snap["timestamp"])}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">{pl_t["lang_btn"]}</span>
      <span class="t-en">{en_t["lang_btn"]}</span>
    </label>
  </div>

  <div class="cards">
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_startup"]}</span><span class="t-en">{en_t["card_startup"]}</span></div>
      <div class="card-val" style="color:{THEME['ok']}">{snap["startup_count"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_services"]}</span><span class="t-en">{en_t["card_services"]}</span></div>
      <div class="card-val">{snap["services_count"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_total"]}</span><span class="t-en">{en_t["card_total"]}</span></div>
      <div class="card-val">{snap["total_count"]}</div>
    </div>
  </div>

  <h2><span class="t-pl">{pl_t["tab_startup"]}</span><span class="t-en">{en_t["tab_startup"]}</span></h2>
  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_name"]}</span><span class="t-en">{en_t["col_name"]}</span></th>
          <th><span class="t-pl">{pl_t["col_command"]}</span><span class="t-en">{en_t["col_command"]}</span></th>
          <th><span class="t-pl">{pl_t["col_source"]}</span><span class="t-en">{en_t["col_source"]}</span></th>
          <th><span class="t-pl">{pl_t["col_scope"]}</span><span class="t-en">{en_t["col_scope"]}</span></th>
          <th><span class="t-pl">{pl_t["col_state"]}</span><span class="t-en">{en_t["col_state"]}</span></th>
        </tr>
      </thead>
      <tbody>{"".join(st_rows)}</tbody>
    </table>
  </div>

  <h2><span class="t-pl">{pl_t["tab_services"]}</span><span class="t-en">{en_t["tab_services"]}</span></h2>
  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_svc_name"]}</span><span class="t-en">{en_t["col_svc_name"]}</span></th>
          <th><span class="t-pl">{pl_t["col_svc_display"]}</span><span class="t-en">{en_t["col_svc_display"]}</span></th>
          <th><span class="t-pl">{pl_t["col_state"]}</span><span class="t-en">{en_t["col_state"]}</span></th>
          <th><span class="t-pl">{pl_t["col_scope"]}</span><span class="t-en">{en_t["col_scope"]}</span></th>
        </tr>
      </thead>
      <tbody>{"".join(svc_rows)}</tbody>
    </table>
  </div>

  <footer>
    <span class="t-pl">{html.escape(pl_t["report_footer"])} • {html.escape(pl_t["report_readonly"])}</span>
    <span class="t-en">{html.escape(en_t["report_footer"])} • {html.escape(en_t["report_readonly"])}</span>
  </footer>
</div>
</body>
</html>
"""


def run_gui(initial_lang: str = "pl") -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import filedialog, ttk

    class SaksAutorunApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.last_snap = None
            self._closing = False
            self._busy = False

            self.filter_var = tk.StringVar(value="")
            self.svc_filter_var = tk.StringVar(value="")

            self.geometry("1180x740")
            self.minsize(940, 580)
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()

            self.filter_var.trace_add("write", lambda *_: self._render_startup())
            self.svc_filter_var.trace_add("write", lambda *_: self._render_services())
            self._refresh()

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _close_app(self) -> None:
            self._closing = True
            if self.last_snap:
                save_last_activity(self.last_snap)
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
                rowheight=25,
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
            style.configure("Saks.TNotebook", background=THEME["bg_main"], borderwidth=0)
            style.configure(
                "Saks.TNotebook.Tab",
                background=THEME["bg_card"],
                foreground=THEME["text_muted"],
                padding=(14, 7),
                font=("Segoe UI", 9, "bold"),
            )
            style.map(
                "Saks.TNotebook.Tab",
                background=[("selected", THEME["bg_panel"])],
                foreground=[("selected", THEME["accent_soft"])],
            )
            style.configure(
                "Saks.Vertical.TScrollbar",
                background=THEME["bg_card"],
                troughcolor=THEME["bg_main"],
                bordercolor=THEME["border"],
                arrowcolor=THEME["text_muted"],
            )

        def _make_btn(self, parent, command, variant: str = "normal") -> tk.Button:
            if variant == "primary":
                bg, hover, fg, border = THEME["accent"], THEME["accent_hover"], "#ffffff", THEME["accent"]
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
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=border,
                padx=12,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 9, weight),
            )
            btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
            btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
            return btn

        def _build_layout(self) -> None:
            # Nagłówek + przełącznik języka PL/EN
            header = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            header.pack(fill="x", padx=14, pady=(14, 8))

            self.btn_lang = self._make_btn(header, self._toggle_language, variant="primary")
            self.btn_lang.pack(side="right", padx=14, pady=12)

            title_box = tk.Frame(header, bg=THEME["bg_panel"])
            title_box.pack(side="left", fill="x", expand=True, padx=14, pady=10)
            self.lbl_title = tk.Label(title_box, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 14, "bold"))
            self.lbl_title.pack(anchor="w")
            self.lbl_sub = tk.Label(title_box, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_sub.pack(anchor="w")

            # Karty podsumowania
            cards = tk.Frame(self, bg=THEME["bg_main"])
            cards.pack(fill="x", padx=14, pady=(0, 8))
            for col in range(4):
                cards.columnconfigure(col, weight=1, uniform="card")

            self.card_labels = {}
            self.card_values = {}
            card_defs = (
                ("card_os", THEME["text_main"]),
                ("card_startup", THEME["ok"]),
                ("card_services", THEME["accent_soft"]),
                ("card_total", THEME["warn"]),
            )
            for col, (key, color) in enumerate(card_defs):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(8, 2))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 14, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 10))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # Stopka + przycisk Zamknij (pakowana PRZED notebookiem)
            footer = tk.Frame(self, bg=THEME["bg_main"])
            footer.pack(side="bottom", fill="x", padx=14, pady=(0, 14))

            self.btn_close = self._make_btn(footer, self._close_app)
            self.btn_close.pack(side="right", padx=(12, 0))
            self.btn_html = self._make_btn(footer, self._export_html)
            self.btn_html.pack(side="right", padx=(6, 0))
            self.btn_json = self._make_btn(footer, self._export_json)
            self.btn_json.pack(side="right", padx=(6, 0))
            self.btn_txt = self._make_btn(footer, self._export_txt)
            self.btn_txt.pack(side="right", padx=(6, 0))
            self.btn_copy = self._make_btn(footer, self._copy_report)
            self.btn_copy.pack(side="right")

            self.lbl_status = tk.Label(
                footer, bg=THEME["bg_main"], fg=THEME["ok"], font=("Segoe UI", 9), anchor="w"
            )
            self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 12))

            # Zakładki
            self.notebook = ttk.Notebook(self, style="Saks.TNotebook")
            self.notebook.pack(fill="both", expand=True, padx=14, pady=(0, 8))

            # Tab 1: Wpisy autostartu
            tab_st = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_st, text="Autostart")
            tab_st.rowconfigure(1, weight=1)
            tab_st.columnconfigure(0, weight=1)

            bar1 = tk.Frame(tab_st, bg=THEME["bg_panel"])
            bar1.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=8)

            self.btn_refresh = self._make_btn(bar1, self._refresh, variant="primary")
            self.btn_refresh.pack(side="right")

            self.lbl_filter = tk.Label(bar1, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_filter.pack(side="left", padx=(0, 6))
            tk.Entry(
                bar1, textvariable=self.filter_var, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", fill="x", expand=True, padx=(0, 12), ipady=4)

            self.st_cols = ("name", "command", "source", "scope", "state")
            self.tree_st = ttk.Treeview(tab_st, columns=self.st_cols, show="headings", style="Saks.Treeview")
            self.tree_st.grid(row=1, column=0, sticky="nsew")
            vsb1 = ttk.Scrollbar(tab_st, orient="vertical", command=self.tree_st.yview, style="Saks.Vertical.TScrollbar")
            vsb1.grid(row=1, column=1, sticky="ns")
            self.tree_st.configure(yscrollcommand=vsb1.set)
            for cid, w, anc in (
                ("name", 200, "w"), ("command", 470, "w"), ("source", 150, "w"), ("scope", 90, "center"), ("state", 110, "center"),
            ):
                self.tree_st.column(cid, width=w, anchor=anc)
            self.tree_st.tag_configure("even", background=THEME["bg_panel"])
            self.tree_st.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree_st.tag_configure("enabled", foreground=THEME["ok"])
            self.tree_st.tag_configure("disabled", foreground=THEME["text_muted"])

            # Tab 2: Usługi systemowe
            tab_svc = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_svc, text="Usługi")
            tab_svc.rowconfigure(1, weight=1)
            tab_svc.columnconfigure(0, weight=1)

            bar2 = tk.Frame(tab_svc, bg=THEME["bg_panel"])
            bar2.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=8)

            self.lbl_svc_filter = tk.Label(bar2, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_svc_filter.pack(side="left", padx=(0, 6))
            tk.Entry(
                bar2, textvariable=self.svc_filter_var, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", fill="x", expand=True, ipady=4)

            self.svc_cols = ("name", "display", "state", "scope")
            self.tree_svc = ttk.Treeview(tab_svc, columns=self.svc_cols, show="headings", style="Saks.Treeview")
            self.tree_svc.grid(row=1, column=0, sticky="nsew")
            vsb2 = ttk.Scrollbar(tab_svc, orient="vertical", command=self.tree_svc.yview, style="Saks.Vertical.TScrollbar")
            vsb2.grid(row=1, column=1, sticky="ns")
            self.tree_svc.configure(yscrollcommand=vsb2.set)
            for cid, w, anc in (
                ("name", 260, "w"), ("display", 490, "w"), ("state", 150, "center"), ("scope", 100, "center"),
            ):
                self.tree_svc.column(cid, width=w, anchor=anc)
            self.tree_svc.tag_configure("even", background=THEME["bg_panel"])
            self.tree_svc.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree_svc.tag_configure("run", foreground=THEME["ok"])
            self.tree_svc.tag_configure("stop", foreground=THEME["text_muted"])

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))
            self.notebook.tab(0, text=self._t("tab_startup"))
            self.notebook.tab(1, text=self._t("tab_services"))
            self.lbl_filter.configure(text=self._t("lbl_filter"))
            self.lbl_svc_filter.configure(text=self._t("lbl_filter"))
            self.btn_refresh.configure(text=self._t("btn_refresh"))
            self.btn_copy.configure(text=self._t("btn_copy"))
            self.btn_txt.configure(text=self._t("btn_export_txt"))
            self.btn_json.configure(text=self._t("btn_export_json"))
            self.btn_html.configure(text=self._t("btn_export_html"))
            self.btn_close.configure(text=self._t("btn_close"))

            for cid, tkey in (
                ("name", "col_name"), ("command", "col_command"), ("source", "col_source"),
                ("scope", "col_scope"), ("state", "col_state"),
            ):
                self.tree_st.heading(cid, text=self._t(tkey))

            for cid, tkey in (
                ("name", "col_svc_name"), ("display", "col_svc_display"), ("state", "col_state"), ("scope", "col_scope"),
            ):
                self.tree_svc.heading(cid, text=self._t(tkey))

            self._render_startup()
            self._render_services()

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _refresh(self) -> None:
            if self._busy or self._closing:
                return
            self._busy = True
            self.lbl_status.configure(text=self._t("status_loading"), fg=THEME["warn"])

            def worker() -> None:
                snap = collect_autorun_audit()
                if self._closing:
                    return
                try:
                    self.after(0, lambda: self._on_ready(snap))
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_ready(self, snap: dict) -> None:
            self._busy = False
            if self._closing or not self.winfo_exists():
                return
            self.last_snap = snap
            save_last_activity(snap)
            self.card_values["card_os"].configure(text=snap["os"])
            self.card_values["card_startup"].configure(text=str(snap["startup_count"]))
            self.card_values["card_services"].configure(text=str(snap["services_count"]))
            self.card_values["card_total"].configure(text=str(snap["total_count"]))
            self._render_startup()
            self._render_services()
            self.lbl_status.configure(
                text=self._t("status_ok").format(
                    time=snap["timestamp"], st_cnt=snap["startup_count"], svc_cnt=snap["services_count"]
                ),
                fg=THEME["ok"],
            )

        def _render_startup(self) -> None:
            self.tree_st.delete(*self.tree_st.get_children())
            if not self.last_snap:
                return
            flt = self.filter_var.get().strip().lower()
            for idx, e in enumerate(self.last_snap.get("startup_entries", [])):
                if flt:
                    hay = f"{e['name']} {e['command']} {e['source']} {e['scope']} {e['state']}".lower()
                    if flt not in hay:
                        continue
                bg_tag = "even" if idx % 2 == 0 else "odd"
                st_tag = "disabled" if "disabl" in e["state"].lower() else "enabled"
                self.tree_st.insert(
                    "", "end",
                    values=(e["name"], e["command"], e["source"], e["scope"], e["state"]),
                    tags=(bg_tag, st_tag),
                )

        def _render_services(self) -> None:
            self.tree_svc.delete(*self.tree_svc.get_children())
            if not self.last_snap:
                return
            flt = self.svc_filter_var.get().strip().lower()
            for idx, s in enumerate(self.last_snap.get("services", [])):
                if flt:
                    hay = f"{s['name']} {s['display']} {s['state']} {s['scope']}".lower()
                    if flt not in hay:
                        continue
                bg_tag = "even" if idx % 2 == 0 else "odd"
                st_up = s["state"].upper()
                st_tag = "run" if ("RUNNING" in st_up or "ENABLED" in st_up) else "stop"
                self.tree_svc.insert(
                    "", "end",
                    values=(s["name"], s["display"], s["state"], s["scope"]),
                    tags=(bg_tag, st_tag),
                )

        def _copy_report(self) -> None:
            if not self.last_snap:
                return
            self.clipboard_clear()
            self.clipboard_append(build_txt_report(self.last_snap, self.lang))
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

        def _export_txt(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_txt"),
                defaultextension=".txt",
                initialdir=str(DATA_DIR),
                initialfile="saks_autorun_audit.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_txt_report(self.last_snap, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_json(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_json"),
                defaultextension=".json",
                initialdir=str(DATA_DIR),
                initialfile="saks_autorun_audit.json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(json.dumps(self.last_snap, indent=2, ensure_ascii=False), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_html(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_html"),
                defaultextension=".html",
                initialdir=str(DATA_DIR),
                initialfile="saks_autorun_audit.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                Path(out).write_text(build_html_report(self.last_snap, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksAutorunApp()
    app.mainloop()


def _run_cli(args) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    snap = collect_autorun_audit()
    save_last_activity(snap)

    if args.json:
        print(json.dumps(snap, indent=2, ensure_ascii=False))
    else:
        print(build_txt_report(snap, lang=args.lang))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="SAKS Beta Autorun Audit (Startup & Services Inspector)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--json", action="store_true", help="CLI mode: output JSON snapshot")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    args = parser.parse_args()

    if args.cli or args.json:
        sys.exit(_run_cli(args))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args))

    run_gui(initial_lang=args.lang)


if __name__ == "__main__":
    main()