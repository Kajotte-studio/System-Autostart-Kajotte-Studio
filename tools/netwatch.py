#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta NetWatch (Ports, Connections & TCP Tester)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import concurrent.futures
import csv
import html
import io
import json
import os
import platform
import re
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

DEFAULT_PORTS = "21,22,25,53,80,135,139,443,445,3306,3389,5432,8000,8080,8443"

TRANSLATIONS = {
    "pl": {
        "window_title": "SAKS Beta — NetWatch (Porty i połączenia sieciowe)",
        "header_title": "SAKS BETA — NETWATCH",
        "header_sub": f"Inspektor otwartych portów, połączeń i tester TCP • Tryb tylko do odczytu • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "EN",
        "card_host": "Host / Lokalne IP",
        "card_listen": "Nasłuchujące (LISTEN)",
        "card_estab": "Aktywne (ESTABLISHED)",
        "card_total": "Wszystkie wpisy",
        "card_scan": "Ostatni skan TCP",
        "tab_sockets": "Porty i połączenia",
        "tab_scanner": "Tester portów TCP",
        "lbl_filter": "Filtr:",
        "lbl_state": "Stan:",
        "opt_all": "Wszystkie",
        "btn_refresh": "Odśwież połączenia",
        "col_proto": "Protokół",
        "col_local": "Adres lokalny",
        "col_remote": "Adres zdalny",
        "col_state": "Stan",
        "col_pid": "PID",
        "col_proc": "Proces",
        "lbl_target": "Host / IP:",
        "lbl_ports": "Porty:",
        "lbl_timeout": "Timeout (s):",
        "btn_scan": "Skanuj porty",
        "col_port": "Port",
        "col_service": "Usługa (szac.)",
        "col_status": "Status",
        "col_latency": "Czas (ms)",
        "st_open": "OTWARTY",
        "st_closed": "Zamknięty",
        "btn_copy": "Kopiuj raport",
        "btn_export_txt": "Eksport TXT",
        "btn_export_json": "Eksport JSON",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "status_ready": "Gotowy (tryb tylko do odczytu).",
        "status_loading": "Odczytywanie portów i połączeń systemowych...",
        "status_ok": "Aktualizacja: {time} • Host: {host} • Wpisy: {count}",
        "status_scanning": "Skanowanie {count} portów na {host}...",
        "status_scan_done": "Skan zakończony: {open_cnt} otwartych / {total} sprawdzonych ({host}).",
        "status_scan_err": "Błąd skanowania: {err}",
        "status_copied": "Skopiowano raport sieciowy do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_json": "Zapisz raport JSON",
        "dialog_save_html": "Zapisz raport HTML",
        "report_title": "SAKS Beta — Raport sieciowy NetWatch",
        "report_date": "Data wygenerowania",
        "report_host": "Host",
        "report_ip": "Lokalne IP",
        "report_os": "System",
        "report_footer": "Wygenerowano modułem SAKS Beta (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Odczyt jest w pełni pasywny (read-only) i nie modyfikuje konfiguracji sieci.",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
        "err_bad_ports": "Podaj poprawne numery portów (1–65535), np. 80,443,8080 lub 8000-8010.",
    },
    "en": {
        "window_title": "SAKS Beta — NetWatch (Ports & Network Connections)",
        "header_title": "SAKS BETA — NETWATCH",
        "header_sub": f"Open ports, connections inspector & TCP tester • Read-only • SAKS Beta {APP_VERSION} • GPLv3",
        "lang_btn": "PL",
        "card_host": "Host / Local IP",
        "card_listen": "Listening (LISTEN)",
        "card_estab": "Active (ESTABLISHED)",
        "card_total": "Total entries",
        "card_scan": "Last TCP scan",
        "tab_sockets": "Ports & connections",
        "tab_scanner": "TCP port tester",
        "lbl_filter": "Filter:",
        "lbl_state": "State:",
        "opt_all": "All",
        "btn_refresh": "Refresh connections",
        "col_proto": "Protocol",
        "col_local": "Local address",
        "col_remote": "Remote address",
        "col_state": "State",
        "col_pid": "PID",
        "col_proc": "Process",
        "lbl_target": "Host / IP:",
        "lbl_ports": "Ports:",
        "lbl_timeout": "Timeout (s):",
        "btn_scan": "Scan ports",
        "col_port": "Port",
        "col_service": "Service (est.)",
        "col_status": "Status",
        "col_latency": "Latency (ms)",
        "st_open": "OPEN",
        "st_closed": "Closed",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_json": "Export JSON",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "status_ready": "Ready (read-only mode).",
        "status_loading": "Reading system ports and connections...",
        "status_ok": "Updated: {time} • Host: {host} • Entries: {count}",
        "status_scanning": "Scanning {count} ports on {host}...",
        "status_scan_done": "Scan finished: {open_cnt} open / {total} checked ({host}).",
        "status_scan_err": "Scan error: {err}",
        "status_copied": "Network report copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_json": "Save JSON report",
        "dialog_save_html": "Save HTML report",
        "report_title": "SAKS Beta — NetWatch Network Report",
        "report_date": "Generated at",
        "report_host": "Host",
        "report_ip": "Local IP",
        "report_os": "OS",
        "report_footer": "Generated by SAKS Beta module (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Inspection is strictly read-only and does not modify network settings.",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
        "err_bad_ports": "Enter valid port numbers (1–65535), e.g. 80,443,8080 or 8000-8010.",
    },
}

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
LAST_ACTIVITY_FILE = DATA_DIR / "netwatch_last.json"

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
    """Zapisuje wyłącznie ostatnią migawkę sieciową do data/netwatch_last.json."""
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


def get_local_ip() -> str:
    """Zwraca podstawowy lokalny adres IP interfejsu (bez wysyłania ruchu)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        sock.close()


def _pid_name_map_windows() -> dict:
    """Mapuje PID -> nazwa procesu na Windows za pomocą tasklist."""
    mapping = {}
    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        out = subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=4,
            creationflags=creationflags,
        )
        for row in csv.reader(io.StringIO(out)):
            if len(row) >= 2 and row[1].strip().isdigit():
                mapping[int(row[1].strip())] = row[0].strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return mapping


def collect_connections() -> dict:
    """Zbiera aktywne porty nasłuchujące i połączenia (Windows / Linux / macOS)."""
    system = platform.system().lower()
    entries = []

    if system == "windows":
        pid_map = _pid_name_map_windows()
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            out = subprocess.check_output(
                ["netstat", "-ano"],
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=6,
                creationflags=creationflags,
            )
            for line in out.splitlines():
                parts = line.split()
                if not parts:
                    continue
                proto = parts[0].upper()
                if proto not in ("TCP", "UDP"):
                    continue
                if proto == "TCP" and len(parts) >= 5:
                    local_addr, remote_addr, state, pid_str = parts[1], parts[2], parts[3].upper(), parts[4]
                    if state == "LISTENING":
                        state = "LISTEN"
                elif proto == "UDP" and len(parts) >= 4:
                    local_addr, remote_addr, state, pid_str = parts[1], parts[2], "UDP", parts[3]
                else:
                    continue
                pid = int(pid_str) if pid_str.isdigit() else 0
                entries.append({
                    "proto": proto,
                    "local": local_addr,
                    "remote": remote_addr,
                    "state": state,
                    "pid": pid,
                    "process": pid_map.get(pid, "—"),
                })
        except (OSError, subprocess.SubprocessError):
            pass

    elif system == "linux":
        try:
            out = subprocess.check_output(
                ["ss", "-tulnp"],
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            for line in out.splitlines()[1:]:
                parts = line.split()
                if len(parts) < 5:
                    continue
                proto = parts[0].upper()
                state = parts[1].upper()
                local_addr = parts[4]
                remote_addr = parts[5] if len(parts) > 5 else "*"
                proc_info = " ".join(parts[6:]) if len(parts) > 6 else ""
                m_pid = re.search(r"pid=(\d+)", proc_info)
                m_name = re.search(r'\("([^"]+)"', proc_info)
                pid = int(m_pid.group(1)) if m_pid else 0
                proc_name = m_name.group(1) if m_name else "—"
                entries.append({
                    "proto": proto,
                    "local": local_addr,
                    "remote": remote_addr,
                    "state": state,
                    "pid": pid,
                    "process": proc_name,
                })
        except (OSError, subprocess.SubprocessError):
            pass

    else:
        try:
            out = subprocess.check_output(
                ["netstat", "-an"],
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            for line in out.splitlines():
                parts = line.split()
                if len(parts) < 4:
                    continue
                proto = parts[0].upper()
                if not (proto.startswith("TCP") or proto.startswith("UDP")):
                    continue
                local_addr = parts[3]
                remote_addr = parts[4] if len(parts) > 4 else "*"
                state = parts[5].upper() if len(parts) > 5 else proto
                entries.append({
                    "proto": proto,
                    "local": local_addr,
                    "remote": remote_addr,
                    "state": state,
                    "pid": 0,
                    "process": "—",
                })
        except (OSError, subprocess.SubprocessError):
            pass

    listen_cnt = sum(1 for e in entries if e["state"] == "LISTEN")
    estab_cnt = sum(1 for e in entries if e["state"] == "ESTABLISHED")

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "host": socket.gethostname(),
        "local_ip": get_local_ip(),
        "os": f"{platform.system()} {platform.release()}",
        "listen_count": listen_cnt,
        "established_count": estab_cnt,
        "total_count": len(entries),
        "connections": entries,
        "tcp_scan": [],
    }


def parse_ports(spec: str) -> list:
    """Parsuje ciąg portów np. '80,443,8000-8010' do posortowanej listy int."""
    ports = set()
    for chunk in spec.replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "-" in chunk:
            bounds = chunk.split("-", 1)
            if len(bounds) != 2 or not bounds[0].strip().isdigit() or not bounds[1].strip().isdigit():
                raise ValueError("Invalid range")
            start, end = int(bounds[0].strip()), int(bounds[1].strip())
            if start < 1 or end > 65535 or start > end:
                raise ValueError("Port out of range")
            for p in range(start, end + 1):
                ports.add(p)
        else:
            if not chunk.isdigit():
                raise ValueError("Invalid port")
            p = int(chunk)
            if p < 1 or p > 65535:
                raise ValueError("Port out of range")
            ports.add(p)
    if not ports:
        raise ValueError("Empty port list")
    return sorted(ports)


def guess_service(port: int) -> str:
    try:
        return socket.getservbyport(port, "tcp")
    except OSError:
        return "—"


def scan_tcp_ports(host: str, ports: list, timeout: float = 0.6, max_workers: int = 32) -> list:
    """Wielowątkowy tester portów TCP."""
    target_ip = socket.gethostbyname(host)

    def check_one(port: int) -> dict:
        t0 = datetime.now()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        is_open = False
        try:
            is_open = sock.connect_ex((target_ip, port)) == 0
        except OSError:
            is_open = False
        finally:
            sock.close()
        ms = (datetime.now() - t0).total_seconds() * 1000.0
        return {
            "host": host,
            "ip": target_ip,
            "port": port,
            "service": guess_service(port),
            "open": is_open,
            "latency_ms": round(ms, 1),
        }

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(max_workers, max(1, len(ports)))) as ex:
        for res in ex.map(check_one, ports):
            results.append(res)
    results.sort(key=lambda r: (not r["open"], r["port"]))
    return results


def build_txt_report(snap: dict, lang: str = "pl") -> str:
    t = TRANSLATIONS[lang]
    lines = [
        "=" * 92,
        t["report_title"].upper(),
        "=" * 92,
        f"{t['report_date']}: {snap['timestamp']}",
        f"{t['report_host']}: {snap['host']} | {t['report_ip']}: {snap['local_ip']} | {t['report_os']}: {snap['os']}",
        f"{t['card_listen']}: {snap['listen_count']} | {t['card_estab']}: {snap['established_count']} | {t['card_total']}: {snap['total_count']}",
        t["report_readonly"],
        "-" * 92,
        f"{'PROTO':<6} {'LOCAL':<24} {'REMOTE':<24} {'STATE':<13} {'PID':>7}  {'PROCESS'}",
    ]
    for e in snap.get("connections", []):
        lines.append(
            f"{e['proto']:<6} {e['local']:<24} {e['remote']:<24} {e['state']:<13} {e['pid']:>7}  {e['process']}"
        )
    if snap.get("tcp_scan"):
        lines.append("-" * 92)
        lines.append(t["tab_scanner"].upper())
        for r in snap["tcp_scan"]:
            st = t["st_open"] if r["open"] else t["st_closed"]
            lines.append(f"  {r['ip']}:{r['port']:<6} {r['service']:<14} {st:<10} {r['latency_ms']:>6.1f} ms")
    lines.append("-" * 92)
    lines.append(t["report_footer"])
    lines.append("=" * 92)
    return "\n".join(lines)


def build_html_report(snap: dict, default_lang: str = "pl") -> str:
    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    checked_attr = " checked" if default_lang == "en" else ""

    conn_rows = []
    for e in snap.get("connections", []):
        st_cls = "st-ok" if e["state"] == "LISTEN" else ("st-warn" if e["state"] == "ESTABLISHED" else "st-muted")
        conn_rows.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(e['proto'])}</td>"
            f"<td class='mono'>{html.escape(e['local'])}</td>"
            f"<td class='mono'>{html.escape(e['remote'])}</td>"
            f"<td><span class='badge {st_cls}'>{html.escape(e['state'])}</span></td>"
            f"<td class='mono num'>{e['pid']}</td>"
            f"<td class='mono'>{html.escape(e['process'])}</td>"
            f"</tr>"
        )

    scan_html = ""
    if snap.get("tcp_scan"):
        s_rows = []
        for r in snap["tcp_scan"]:
            cls = "st-ok" if r["open"] else "st-muted"
            st_pl = pl_t["st_open"] if r["open"] else pl_t["st_closed"]
            st_en = en_t["st_open"] if r["open"] else en_t["st_closed"]
            s_rows.append(
                f"<tr>"
                f"<td class='mono num'>{r['port']}</td>"
                f"<td class='mono'>{html.escape(r['service'])}</td>"
                f"<td><span class='badge {cls}'><span class='t-pl'>{st_pl}</span><span class='t-en'>{st_en}</span></span></td>"
                f"<td class='mono num'>{r['latency_ms']:.1f} ms</td>"
                f"</tr>"
            )
        scan_html = (
            f"<h2><span class='t-pl'>{pl_t['tab_scanner']}</span><span class='t-en'>{en_t['tab_scanner']}</span></h2>"
            f"<div class='wrap'><table><thead><tr>"
            f"<th class='num'>{pl_t['col_port']}</th>"
            f"<th><span class='t-pl'>{pl_t['col_service']}</span><span class='t-en'>{en_t['col_service']}</span></th>"
            f"<th><span class='t-pl'>{pl_t['col_status']}</span><span class='t-en'>{en_t['col_status']}</span></th>"
            f"<th class='num'><span class='t-pl'>{pl_t['col_latency']}</span><span class='t-en'>{en_t['col_latency']}</span></th>"
            f"</tr></thead><tbody>{''.join(s_rows)}</tbody></table></div>"
        )

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>SAKS Beta — NetWatch Report</title>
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
  th, td {{ padding: 8px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 12px; }}
  .num {{ text-align: right; white-space: nowrap; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 600; border: 1px solid transparent;
  }}
  .st-ok {{ color: {THEME["ok"]}; background: #0f2c27; border-color: #1f5c4e; }}
  .st-warn {{ color: {THEME["warn"]}; background: #2d2410; border-color: #6b531c; }}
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
      <div class="sub">{html.escape(snap["host"])} ({html.escape(snap["local_ip"])}) • {html.escape(snap["os"])} • {html.escape(snap["timestamp"])}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">{pl_t["lang_btn"]}</span>
      <span class="t-en">{en_t["lang_btn"]}</span>
    </label>
  </div>

  <div class="cards">
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_listen"]}</span><span class="t-en">{en_t["card_listen"]}</span></div>
      <div class="card-val" style="color:{THEME['ok']}">{snap["listen_count"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_estab"]}</span><span class="t-en">{en_t["card_estab"]}</span></div>
      <div class="card-val" style="color:{THEME['warn']}">{snap["established_count"]}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_total"]}</span><span class="t-en">{en_t["card_total"]}</span></div>
      <div class="card-val">{snap["total_count"]}</div>
    </div>
  </div>

  <h2><span class="t-pl">{pl_t["tab_sockets"]}</span><span class="t-en">{en_t["tab_sockets"]}</span></h2>
  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th>{pl_t["col_proto"]}</th>
          <th><span class="t-pl">{pl_t["col_local"]}</span><span class="t-en">{en_t["col_local"]}</span></th>
          <th><span class="t-pl">{pl_t["col_remote"]}</span><span class="t-en">{en_t["col_remote"]}</span></th>
          <th><span class="t-pl">{pl_t["col_state"]}</span><span class="t-en">{en_t["col_state"]}</span></th>
          <th class="num">{pl_t["col_pid"]}</th>
          <th><span class="t-pl">{pl_t["col_proc"]}</span><span class="t-en">{en_t["col_proc"]}</span></th>
        </tr>
      </thead>
      <tbody>{"".join(conn_rows)}</tbody>
    </table>
  </div>

  {scan_html}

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
    from tkinter import filedialog, messagebox, ttk

    class SaksNetWatchApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.last_snap = None
            self.scan_results = []
            self._closing = False
            self._busy_refresh = False
            self._busy_scan = False

            self.filter_var = tk.StringVar(value="")
            self.state_filter_var = tk.StringVar(value="ALL")
            self.target_var = tk.StringVar(value="127.0.0.1")
            self.ports_var = tk.StringVar(value=DEFAULT_PORTS)
            self.timeout_var = tk.StringVar(value="0.6")

            self.geometry("1180x740")
            self.minsize(940, 580)
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()

            self.filter_var.trace_add("write", lambda *_: self._render_connections())
            self._refresh_connections()

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _close_app(self) -> None:
            self._closing = True
            if self.last_snap:
                self.last_snap["tcp_scan"] = self.scan_results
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
            for col in range(5):
                cards.columnconfigure(col, weight=1, uniform="card")

            self.card_labels = {}
            self.card_values = {}
            card_defs = (
                ("card_host", THEME["text_main"]),
                ("card_listen", THEME["ok"]),
                ("card_estab", THEME["warn"]),
                ("card_total", THEME["accent_soft"]),
                ("card_scan", THEME["accent_soft"]),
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

            # Stopka + przycisk Zamknij (pakowana PRZED notebookiem, żeby przyciski nigdy nie znikały)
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

            # Tab 1: Porty i połączenia
            tab_sock = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_sock, text="Porty i połączenia")
            tab_sock.rowconfigure(1, weight=1)
            tab_sock.columnconfigure(0, weight=1)

            bar1 = tk.Frame(tab_sock, bg=THEME["bg_panel"])
            bar1.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=8)

            self.btn_refresh = self._make_btn(bar1, self._refresh_connections, variant="primary")
            self.btn_refresh.pack(side="right")

            self.lbl_state = tk.Label(bar1, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_state.pack(side="left", padx=(0, 6))
            self.cmb_state = ttk.Combobox(
                bar1,
                textvariable=self.state_filter_var,
                values=("ALL", "LISTEN", "ESTABLISHED", "UDP", "TIME_WAIT", "CLOSE_WAIT"),
                width=14,
                state="readonly",
            )
            self.cmb_state.pack(side="left", padx=(0, 14))
            self.cmb_state.bind("<<ComboboxSelected>>", lambda _e: self._render_connections())

            self.lbl_filter = tk.Label(bar1, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_filter.pack(side="left", padx=(0, 6))
            tk.Entry(
                bar1, textvariable=self.filter_var, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", fill="x", expand=True, padx=(0, 12), ipady=4)

            self.sock_cols = ("proto", "local", "remote", "state", "pid", "process")
            self.tree_sock = ttk.Treeview(tab_sock, columns=self.sock_cols, show="headings", style="Saks.Treeview")
            self.tree_sock.grid(row=1, column=0, sticky="nsew")
            vsb1 = ttk.Scrollbar(tab_sock, orient="vertical", command=self.tree_sock.yview, style="Saks.Vertical.TScrollbar")
            vsb1.grid(row=1, column=1, sticky="ns")
            self.tree_sock.configure(yscrollcommand=vsb1.set)
            for cid, w, anc in (
                ("proto", 80, "center"), ("local", 240, "w"), ("remote", 240, "w"),
                ("state", 130, "center"), ("pid", 85, "e"), ("process", 240, "w"),
            ):
                self.tree_sock.column(cid, width=w, anchor=anc)
            self.tree_sock.tag_configure("even", background=THEME["bg_panel"])
            self.tree_sock.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree_sock.tag_configure("listen", foreground=THEME["ok"])
            self.tree_sock.tag_configure("estab", foreground=THEME["warn"])

            # Tab 2: Tester portów TCP
            tab_scan = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_scan, text="Tester portów TCP")
            tab_scan.rowconfigure(1, weight=1)
            tab_scan.columnconfigure(0, weight=1)

            bar2 = tk.Frame(tab_scan, bg=THEME["bg_panel"])
            bar2.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=8)

            self.btn_scan = self._make_btn(bar2, self._start_scan, variant="primary")
            self.btn_scan.pack(side="right")

            self.lbl_target = tk.Label(bar2, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_target.pack(side="left", padx=(0, 6))
            tk.Entry(
                bar2, textvariable=self.target_var, width=18, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", padx=(0, 12), ipady=4)

            self.lbl_ports = tk.Label(bar2, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_ports.pack(side="left", padx=(0, 6))
            tk.Entry(
                bar2, textvariable=self.ports_var, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", fill="x", expand=True, padx=(0, 12), ipady=4)

            self.lbl_timeout = tk.Label(bar2, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_timeout.pack(side="left", padx=(0, 6))
            tk.Entry(
                bar2, textvariable=self.timeout_var, width=5, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", padx=(0, 12), ipady=4)

            self.scan_cols = ("port", "service", "status", "latency")
            self.tree_scan = ttk.Treeview(tab_scan, columns=self.scan_cols, show="headings", style="Saks.Treeview")
            self.tree_scan.grid(row=1, column=0, sticky="nsew")
            vsb2 = ttk.Scrollbar(tab_scan, orient="vertical", command=self.tree_scan.yview, style="Saks.Vertical.TScrollbar")
            vsb2.grid(row=1, column=1, sticky="ns")
            self.tree_scan.configure(yscrollcommand=vsb2.set)
            for cid, w, anc in (
                ("port", 100, "e"), ("service", 220, "w"), ("status", 150, "center"), ("latency", 140, "e"),
            ):
                self.tree_scan.column(cid, width=w, anchor=anc)
            self.tree_scan.tag_configure("even", background=THEME["bg_panel"])
            self.tree_scan.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree_scan.tag_configure("open", foreground=THEME["ok"])
            self.tree_scan.tag_configure("closed", foreground=THEME["text_muted"])

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))
            self.notebook.tab(0, text=self._t("tab_sockets"))
            self.notebook.tab(1, text=self._t("tab_scanner"))
            self.lbl_filter.configure(text=self._t("lbl_filter"))
            self.lbl_state.configure(text=self._t("lbl_state"))
            self.btn_refresh.configure(text=self._t("btn_refresh"))
            self.lbl_target.configure(text=self._t("lbl_target"))
            self.lbl_ports.configure(text=self._t("lbl_ports"))
            self.lbl_timeout.configure(text=self._t("lbl_timeout"))
            self.btn_scan.configure(text=self._t("btn_scan"))
            self.btn_copy.configure(text=self._t("btn_copy"))
            self.btn_txt.configure(text=self._t("btn_export_txt"))
            self.btn_json.configure(text=self._t("btn_export_json"))
            self.btn_html.configure(text=self._t("btn_export_html"))
            self.btn_close.configure(text=self._t("btn_close"))

            for cid, tkey in (
                ("proto", "col_proto"), ("local", "col_local"), ("remote", "col_remote"),
                ("state", "col_state"), ("pid", "col_pid"), ("process", "col_proc"),
            ):
                self.tree_sock.heading(cid, text=self._t(tkey))

            for cid, tkey in (
                ("port", "col_port"), ("service", "col_service"), ("status", "col_status"), ("latency", "col_latency"),
            ):
                self.tree_scan.heading(cid, text=self._t(tkey))

            self._render_connections()
            self._render_scan()

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _refresh_connections(self) -> None:
            if self._busy_refresh or self._closing:
                return
            self._busy_refresh = True
            self.lbl_status.configure(text=self._t("status_loading"), fg=THEME["warn"])

            def worker() -> None:
                snap = collect_connections()
                if self._closing:
                    return
                try:
                    self.after(0, lambda: self._on_connections_ready(snap))
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_connections_ready(self, snap: dict) -> None:
            self._busy_refresh = False
            if self._closing or not self.winfo_exists():
                return
            snap["tcp_scan"] = self.scan_results
            self.last_snap = snap
            self.card_values["card_host"].configure(text=snap["local_ip"])
            self.card_values["card_listen"].configure(text=str(snap["listen_count"]))
            self.card_values["card_estab"].configure(text=str(snap["established_count"]))
            self.card_values["card_total"].configure(text=str(snap["total_count"]))
            self._render_connections()
            self.lbl_status.configure(
                text=self._t("status_ok").format(time=snap["timestamp"], host=snap["host"], count=snap["total_count"]),
                fg=THEME["ok"],
            )

        def _render_connections(self) -> None:
            self.tree_sock.delete(*self.tree_sock.get_children())
            if not self.last_snap:
                return
            flt = self.filter_var.get().strip().lower()
            st_flt = self.state_filter_var.get().upper()
            rows = self.last_snap.get("connections", [])
            for idx, e in enumerate(rows):
                if st_flt != "ALL" and e["state"] != st_flt:
                    continue
                if flt:
                    hay = f"{e['proto']} {e['local']} {e['remote']} {e['state']} {e['pid']} {e['process']}".lower()
                    if flt not in hay:
                        continue
                bg_tag = "even" if idx % 2 == 0 else "odd"
                st_tag = "listen" if e["state"] == "LISTEN" else ("estab" if e["state"] == "ESTABLISHED" else bg_tag)
                self.tree_sock.insert(
                    "", "end",
                    values=(e["proto"], e["local"], e["remote"], e["state"], e["pid"], e["process"]),
                    tags=(bg_tag, st_tag),
                )

        def _start_scan(self) -> None:
            if self._busy_scan or self._closing:
                return
            host = self.target_var.get().strip() or "127.0.0.1"
            try:
                ports = parse_ports(self.ports_var.get())
            except ValueError:
                messagebox.showwarning("SAKS Beta — NetWatch", self._t("err_bad_ports"))
                return
            try:
                timeout = max(0.1, min(5.0, float(self.timeout_var.get().replace(",", "."))))
            except ValueError:
                timeout = 0.6
                self.timeout_var.set("0.6")

            self._busy_scan = True
            self.lbl_status.configure(text=self._t("status_scanning").format(count=len(ports), host=host), fg=THEME["warn"])

            def worker() -> None:
                try:
                    results = scan_tcp_ports(host, ports, timeout=timeout)
                    err = None
                except OSError as exc:
                    results = []
                    err = str(exc)
                if self._closing:
                    return
                try:
                    self.after(0, lambda: self._on_scan_ready(host, results, err))
                except (tk.TclError, RuntimeError):
                    pass

            threading.Thread(target=worker, daemon=True).start()

        def _on_scan_ready(self, host: str, results: list, err: str | None) -> None:
            self._busy_scan = False
            if self._closing or not self.winfo_exists():
                return
            if err:
                self.lbl_status.configure(text=self._t("status_scan_err").format(err=err), fg=THEME["err"])
                return
            self.scan_results = results
            if self.last_snap:
                self.last_snap["tcp_scan"] = results
            open_cnt = sum(1 for r in results if r["open"])
            self.card_values["card_scan"].configure(text=f"{open_cnt} / {len(results)}")
            self._render_scan()
            self.lbl_status.configure(
                text=self._t("status_scan_done").format(open_cnt=open_cnt, total=len(results), host=host),
                fg=THEME["ok"],
            )

        def _render_scan(self) -> None:
            self.tree_scan.delete(*self.tree_scan.get_children())
            for idx, r in enumerate(self.scan_results):
                bg_tag = "even" if idx % 2 == 0 else "odd"
                st_txt = self._t("st_open") if r["open"] else self._t("st_closed")
                st_tag = "open" if r["open"] else "closed"
                self.tree_scan.insert(
                    "", "end",
                    values=(r["port"], r["service"], st_txt, f"{r['latency_ms']:.1f} ms"),
                    tags=(bg_tag, st_tag),
                )

        def _copy_report(self) -> None:
            if not self.last_snap:
                return
            self.last_snap["tcp_scan"] = self.scan_results
            txt = build_txt_report(self.last_snap, self.lang)
            self.clipboard_clear()
            self.clipboard_append(txt)
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

        def _export_txt(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_txt"),
                defaultextension=".txt",
                initialdir=str(DATA_DIR),
                initialfile="saks_netwatch.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                self.last_snap["tcp_scan"] = self.scan_results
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
                initialfile="saks_netwatch.json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if out:
                self.last_snap["tcp_scan"] = self.scan_results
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
                initialfile="saks_netwatch.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                self.last_snap["tcp_scan"] = self.scan_results
                Path(out).write_text(build_html_report(self.last_snap, self.lang), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksNetWatchApp()
    app.mainloop()


def _run_cli(args) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    snap = collect_connections()
    if args.scan_host:
        ports = parse_ports(args.ports)
        snap["tcp_scan"] = scan_tcp_ports(args.scan_host, ports)
    save_last_activity(snap)

    if args.json:
        print(json.dumps(snap, indent=2, ensure_ascii=False))
    else:
        print(build_txt_report(snap, lang=args.lang))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="SAKS Beta NetWatch (Ports & Connections Inspector)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--json", action="store_true", help="CLI mode: output JSON snapshot")
    parser.add_argument("--scan-host", type=str, default="", help="CLI mode: scan TCP ports on host")
    parser.add_argument("--ports", type=str, default=DEFAULT_PORTS, help="Ports list/range, e.g. 80,443,8000-8010")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    args = parser.parse_args()

    if args.cli or args.json or args.scan_host:
        sys.exit(_run_cli(args))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args))

    run_gui(initial_lang=args.lang)


if __name__ == "__main__":
    main()