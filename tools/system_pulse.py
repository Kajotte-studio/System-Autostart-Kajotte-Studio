#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: SAKS Beta System Pulse (Lightweight System & Resource Monitor)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library only
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import csv
import ctypes
import html
import io
import json
import os
import platform
import shutil
import socket
import subprocess # nosec B404
import sys
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from version_data import APP_VERSION, SHORT_NAME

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
    "grid": "#1e293b",
}

HISTORY_LEN = 60
DEFAULT_DISK_WARN = 85.0
DEFAULT_RAM_WARN = 85.0

TRANSLATIONS = {
    "pl": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — System Pulse (Monitor zasobów)",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — SYSTEM PULSE",
        "header_sub": "Lekki monitor CPU, RAM, dysków i procesów • GPLv3",
        "lang_btn": "EN",
        "card_cpu": "CPU",
        "card_ram": "Pamięć RAM",
        "card_disk": "Dyski (maks.)",
        "card_uptime": "Czas pracy (Uptime)",
        "card_procs": "Procesy",
        "chart_title": "Historia obciążenia (ostatnie 60 próbek)",
        "legend_cpu": "CPU %",
        "legend_ram": "RAM %",
        "tab_disks": "Dyski i partycje",
        "tab_procs": "Aktywne procesy",
        "col_mount": "Punkt / Dysk",
        "col_total": "Łącznie",
        "col_used": "Użyte",
        "col_free": "Wolne",
        "col_pct": "Użycie %",
        "col_status": "Status",
        "col_pid": "PID",
        "col_name": "Nazwa procesu",
        "col_mem": "Pamięć",
        "st_ok": "OK",
        "st_warn": "Uwaga",
        "st_crit": "Krytyczny",
        "lbl_interval": "Odświeżanie:",
        "opt_pause": "Pauza",
        "lbl_warn_disk": "Alert dysk ≥",
        "lbl_warn_ram": "Alert RAM ≥",
        "lbl_filter": "Filtr:",
        "btn_refresh": "Odśwież teraz",
        "btn_copy": "Kopiuj raport",
        "btn_export_txt": "Eksport TXT",
        "btn_export_json": "Eksport JSON",
        "btn_export_html": "Eksport HTML",
        "btn_close": "Zamknij",
        "status_ready": "Monitor gotowy (tryb tylko do odczytu).",
        "status_ok": "Aktualizacja: {time} • Host: {host} • Rdzenie: {cores}",
        "status_alert": "ALERT ({alerts}) • Aktualizacja: {time} • Sprawdź dysk lub RAM.",
        "status_paused": "Odświeżanie wstrzymane (pauza).",
        "status_copied": "Skopiowano migawkę diagnostyczną do schowka.",
        "status_saved": "Zapisano raport: {path}",
        "status_no_procs": "Brak procesów pasujących do filtra lub ograniczony dostęp.",
        "dialog_save_txt": "Zapisz raport TXT",
        "dialog_save_json": "Zapisz raport JSON",
        "dialog_save_html": "Zapisz raport HTML",
        "report_title": f"{SHORT_NAME} {APP_VERSION} — Raport diagnostyczny System Pulse",
        "report_host": "Host",
        "report_os": "System",
        "report_python": "Python",
        "report_date": "Data wygenerowania",
        "report_cores": "Wątki CPU",
        "report_footer": f"Wygenerowano modułem {SHORT_NAME} {APP_VERSION} (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Pomiar jest w pełni tylko do odczytu (read-only) i nie modyfikuje procesów.",
        "cli_missing_tk": "Uwaga: brak modułu tkinter — uruchamiam tryb konsolowy.",
        "days_short": "d",
        "hours_short": "h",
        "mins_short": "m",
        "secs_short": "s",
    },
    "en": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — System Pulse (Resource Monitor)",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — SYSTEM PULSE",
        "header_sub": "Lightweight CPU, RAM, disk, and process monitor • GPLv3",
        "lang_btn": "PL",
        "card_cpu": "CPU",
        "card_ram": "RAM Memory",
        "card_disk": "Disks (max)",
        "card_uptime": "Uptime",
        "card_procs": "Processes",
        "chart_title": "Load history (last 60 samples)",
        "legend_cpu": "CPU %",
        "legend_ram": "RAM %",
        "tab_disks": "Disks & partitions",
        "tab_procs": "Active processes",
        "col_mount": "Mount / Drive",
        "col_total": "Total",
        "col_used": "Used",
        "col_free": "Free",
        "col_pct": "Used %",
        "col_status": "Status",
        "col_pid": "PID",
        "col_name": "Process name",
        "col_mem": "Memory",
        "st_ok": "OK",
        "st_warn": "Warning",
        "st_crit": "Critical",
        "lbl_interval": "Refresh:",
        "opt_pause": "Pause",
        "lbl_warn_disk": "Disk alert ≥",
        "lbl_warn_ram": "RAM alert ≥",
        "lbl_filter": "Filter:",
        "btn_refresh": "Refresh now",
        "btn_copy": "Copy report",
        "btn_export_txt": "Export TXT",
        "btn_export_json": "Export JSON",
        "btn_export_html": "Export HTML",
        "btn_close": "Close",
        "status_ready": "Monitor ready (read-only mode).",
        "status_ok": "Updated: {time} • Host: {host} • Cores: {cores}",
        "status_alert": "ALERT ({alerts}) • Updated: {time} • Check disk or RAM.",
        "status_paused": "Auto-refresh paused.",
        "status_copied": "Diagnostic snapshot copied to clipboard.",
        "status_saved": "Report saved: {path}",
        "status_no_procs": "No processes match the filter or access is restricted.",
        "dialog_save_txt": "Save TXT report",
        "dialog_save_json": "Save JSON report",
        "dialog_save_html": "Save HTML report",
        "report_title": f"{SHORT_NAME} {APP_VERSION} — System Pulse Diagnostic Report",
        "report_host": "Host",
        "report_os": "OS",
        "report_python": "Python",
        "report_date": "Generated at",
        "report_cores": "CPU threads",
        "report_footer": f"Generated by {SHORT_NAME} {APP_VERSION} module (GPLv3) • Kajotte-studio.com",
        "report_readonly": "Monitoring is strictly read-only and does not modify any processes.",
        "cli_missing_tk": "Note: tkinter is not available — falling back to CLI mode.",
        "days_short": "d",
        "hours_short": "h",
        "mins_short": "m",
        "secs_short": "s",
    },
}

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
DATA_DIR = BASE_DIR / "data"
LAST_ACTIVITY_FILE = DATA_DIR / "system_pulse_last.json"

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if not os.environ.get("SAKS_SESSION_KEY"):
    try:
        import tkinter as _tk
        from tkinter import messagebox as _messagebox

        _root = _tk.Tk()
        _root.withdraw()

        if _messagebox.askyesno(
            f"{SHORT_NAME} {APP_VERSION}",
            "Czy uruchomić login.py? / Do you want to run login.py?",
        ):
            _login = BASE_DIR / "login.py"
            if _login.exists():
                subprocess.Popen([sys.executable, str(_login)], cwd=str(BASE_DIR))
            else:
                _messagebox.showerror(
                    f"{SHORT_NAME} {APP_VERSION}",
                    "Nie znaleziono login.py / Could not find login.py.",
                )

        _root.destroy()
    except ImportError:
        print(
            f"{SHORT_NAME} {APP_VERSION}: uruchom moduł przez login.py / launch this module via login.py.",
            file=sys.stderr,
        )
    sys.exit(0)


def load_last_activity() -> dict:
    """Wczytuje ostatni zapisany stan/aktywność z data/system_pulse_last.json."""
    try:
        if LAST_ACTIVITY_FILE.exists():
            data = json.loads(LAST_ACTIVITY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {}


def save_last_activity(
    snap: dict | None,
    lang: str,
    interval: str,
    disk_warn: float,
    ram_warn: float,
) -> None:
    """Zapisuje ostatnią aktywność i migawkę metryk do data/system_pulse_last.json."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "lang": lang,
            "interval": interval,
            "disk_warn": float(disk_warn),
            "ram_warn": float(ram_warn),
            "last_snapshot": snap,
        }
        LAST_ACTIVITY_FILE.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass


def format_bytes(size: int) -> str:
    """Formatuje rozmiar w czytelnych jednostkach (B / KB / MB / GB / TB)."""
    if size < 1024:
        return f"{size} B"
    val = float(size)
    for unit in ("KB", "MB", "GB", "TB"):
        val /= 1024.0
        if val < 1024.0 or unit == "TB":
            return f"{val:.1f} {unit}" if val >= 10 else f"{val:.2f} {unit}"
    return f"{size} B"


def format_uptime(seconds: float, lang: str = "pl") -> str:
    """Formatuje czas pracy systemu (uptime)."""
    t = TRANSLATIONS[lang]
    sec = max(0, int(seconds))
    days, rem = divmod(sec, 86400)
    hours, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    if days > 0:
        return f"{days}{t['days_short']} {hours}{t['hours_short']} {mins}{t['mins_short']}"
    if hours > 0:
        return f"{hours}{t['hours_short']} {mins}{t['mins_short']}"
    return f"{mins}{t['mins_short']} {secs}{t['secs_short']}"


class SystemMetricsReader:
    """
    Odczytuje metryki systemowe (CPU, RAM, uptime, dyski, procesy)
    wyłącznie za pomocą biblioteki standardowej Pythona 3.
    """

    def __init__(self) -> None:
        self.system = platform.system().lower()
        self._prev_cpu = None
        self._init_cpu_state()

    def _init_cpu_state(self) -> None:
        raw = self._read_raw_cpu()
        if raw is not None:
            self._prev_cpu = raw

    def _read_raw_cpu(self):
        if self.system == "windows":
            return self._win_cpu_times()
        if self.system == "linux":
            return self._linux_cpu_times()
        return None

    @staticmethod
    def _win_cpu_times():
        class FILETIME(ctypes.Structure):
            _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]

        idle = FILETIME()
        kernel = FILETIME()
        user = FILETIME()
        if not ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
        ):
            return None

        def to_int(ft: FILETIME) -> int:
            return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

        idle_t = to_int(idle)
        total_t = to_int(kernel) + to_int(user)
        return idle_t, total_t

    @staticmethod
    def _linux_cpu_times():
        try:
            with open("/proc/stat", "r", encoding="utf-8") as fh:
                line = fh.readline()
            parts = line.split()
            if not parts or parts[0] != "cpu":
                return None
            vals = [int(x) for x in parts[1:]]
            idle_t = vals[3] + (vals[4] if len(vals) > 4 else 0)
            total_t = sum(vals)
            return idle_t, total_t
        except OSError:
            return None

    def read_cpu_percent(self) -> float:
        cur = self._read_raw_cpu()
        if cur is None:
            return 0.0
        if self._prev_cpu is None:
            self._prev_cpu = cur
            return 0.0
        prev_idle, prev_total = self._prev_cpu
        cur_idle, cur_total = cur
        self._prev_cpu = cur
        delta_total = cur_total - prev_total
        delta_idle = cur_idle - prev_idle
        if delta_total <= 0:
            return 0.0
        usage = (1.0 - (delta_idle / delta_total)) * 100.0
        return max(0.0, min(100.0, usage))

    def read_ram(self) -> tuple:
        """Zwraca (used_bytes, total_bytes, percent)."""
        if self.system == "windows":
            return self._win_ram()
        if self.system == "linux":
            return self._linux_ram()
        if self.system == "darwin":
            return self._macos_ram()
        return 0, 0, 0.0

    @staticmethod
    def _win_ram() -> tuple:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_uint32),
                ("dwMemoryLoad", ctypes.c_uint32),
                ("ullTotalPhys", ctypes.c_uint64),
                ("ullAvailPhys", ctypes.c_uint64),
                ("ullTotalPageFile", ctypes.c_uint64),
                ("ullAvailPageFile", ctypes.c_uint64),
                ("ullTotalVirtual", ctypes.c_uint64),
                ("ullAvailVirtual", ctypes.c_uint64),
                ("ullAvailExtendedVirtual", ctypes.c_uint64),
            ]

        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            return 0, 0, 0.0
        total = int(mem.ullTotalPhys)
        avail = int(mem.ullAvailPhys)
        used = max(0, total - avail)
        pct = (used / total) * 100.0 if total > 0 else 0.0
        return used, total, pct

    @staticmethod
    def _linux_ram() -> tuple:
        info = {}
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as fh:
                for line in fh:
                    parts = line.split(":")
                    if len(parts) == 2:
                        val_str = parts[1].strip().split()[0]
                        info[parts[0].strip()] = int(val_str) * 1024
        except (OSError, ValueError):
            return 0, 0, 0.0
        total = info.get("MemTotal", 0)
        avail = info.get("MemAvailable", info.get("MemFree", 0))
        used = max(0, total - avail)
        pct = (used / total) * 100.0 if total > 0 else 0.0
        return used, total, pct

    @staticmethod
    def _macos_ram() -> tuple:
        try:
            total_out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=2)
            total = int(total_out.strip())
            vm_out = subprocess.check_output(["vm_stat"], text=True, timeout=2)
            page_size = 4096
            free_pages = 0
            for line in vm_out.splitlines():
                if "page size of" in line:
                    page_size = int(line.split("page size of")[1].split()[0])
                elif line.startswith(("Pages free:", "Pages inactive:", "Pages speculative:")):
                    num = line.split(":")[1].strip().rstrip(".")
                    free_pages += int(num)
            avail = free_pages * page_size
            used = max(0, total - avail)
            pct = (used / total) * 100.0 if total > 0 else 0.0
            return used, total, pct
        except (OSError, ValueError, subprocess.SubprocessError):
            return 0, 0, 0.0

    def read_uptime(self) -> float:
        if self.system == "windows":
            try:
                ms = ctypes.windll.kernel32.GetTickCount64()
                return float(ms) / 1000.0
            except Exception:
                return time.monotonic()
        if self.system == "linux":
            try:
                with open("/proc/uptime", "r", encoding="utf-8") as fh:
                    return float(fh.read().split()[0])
            except (OSError, ValueError):
                return time.monotonic()
        return time.monotonic()

    def read_disks(self) -> list:
        """Zwraca listę dysków / partycji z użyciem przestrzeni."""
        mounts = []
        if self.system == "windows":
            for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                drive = f"{letter}:\\"
                if os.path.exists(drive):
                    mounts.append(drive)
        else:
            seen = set()
            if os.path.exists("/proc/mounts"):
                try:
                    with open("/proc/mounts", "r", encoding="utf-8") as fh:
                        for line in fh:
                            parts = line.split()
                            if len(parts) < 3:
                                continue
                            dev, mnt, fstype = parts[0], parts[1], parts[2]
                            if fstype in (
                                "proc", "sysfs", "tmpfs", "devtmpfs", "devpts",
                                "cgroup", "cgroup2", "overlay", "squashfs",
                                "debugfs", "tracefs", "securityfs", "pstore",
                                "mqueue", "hugetlbfs", "fusectl", "autofs",
                            ):
                                continue
                            if dev.startswith("/dev/") and mnt not in seen:
                                seen.add(mnt)
                                mounts.append(mnt)
                except OSError:
                    pass
            if not mounts:
                mounts = ["/"]

        results = []
        for mnt in mounts:
            try:
                usage = shutil.disk_usage(mnt)
                if usage.total <= 0:
                    continue
                pct = (usage.used / usage.total) * 100.0
                results.append({
                    "mount": mnt,
                    "total": int(usage.total),
                    "used": int(usage.used),
                    "free": int(usage.free),
                    "pct": pct,
                })
            except OSError:
                continue
        results.sort(key=lambda d: d["mount"].lower())
        return results

    def read_processes(self) -> list:
        """Zwraca listę aktywnych procesów [{'pid', 'name', 'mem_bytes'}]."""
        if self.system == "windows":
            return self._win_processes()
        if self.system == "linux":
            return self._linux_processes()
        return self._posix_ps_processes()

    @staticmethod
    def _win_processes() -> list:
        procs = []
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
            reader = csv.reader(io.StringIO(out))
            for row in reader:
                if len(row) < 5:
                    continue
                name = row[0].strip()
                try:
                    pid = int(row[1].strip())
                except ValueError:
                    continue
                mem_digits = "".join(ch for ch in row[4] if ch.isdigit())
                mem_bytes = int(mem_digits) * 1024 if mem_digits else 0
                procs.append({"pid": pid, "name": name, "mem_bytes": mem_bytes})
        except (OSError, subprocess.SubprocessError):
            return []
        procs.sort(key=lambda p: (-p["mem_bytes"], p["name"].lower()))
        return procs

    @staticmethod
    def _linux_processes() -> list:
        procs = []
        proc_dir = Path("/proc")
        try:
            for entry in proc_dir.iterdir():
                if not entry.name.isdigit():
                    continue
                pid = int(entry.name)
                try:
                    status_txt = (entry / "status").read_text(encoding="utf-8", errors="replace")
                    name = ""
                    rss_kb = 0
                    for line in status_txt.splitlines():
                        if line.startswith("Name:"):
                            name = line.split(":", 1)[1].strip()
                        elif line.startswith("VmRSS:"):
                            rss_kb = int(line.split()[1])
                    if name:
                        procs.append({"pid": pid, "name": name, "mem_bytes": rss_kb * 1024})
                except (OSError, ValueError):
                    continue
        except OSError:
            return []
        procs.sort(key=lambda p: (-p["mem_bytes"], p["name"].lower()))
        return procs

    @staticmethod
    def _posix_ps_processes() -> list:
        procs = []
        try:
            out = subprocess.check_output(
                ["ps", "-axo", "pid=,rss=,comm="],
                text=True,
                errors="replace",
                timeout=3,
            )
            for line in out.splitlines():
                parts = line.strip().split(None, 2)
                if len(parts) < 3:
                    continue
                try:
                    pid = int(parts[0])
                    rss_kb = int(parts[1])
                except ValueError:
                    continue
                procs.append({"pid": pid, "name": parts[2], "mem_bytes": rss_kb * 1024})
        except (OSError, subprocess.SubprocessError):
            return []
        procs.sort(key=lambda p: (-p["mem_bytes"], p["name"].lower()))
        return procs

    def snapshot(self, include_procs: bool = True) -> dict:
        cpu_pct = self.read_cpu_percent()
        ram_used, ram_total, ram_pct = self.read_ram()
        uptime_s = self.read_uptime()
        disks = self.read_disks()
        procs = self.read_processes() if include_procs else []
        max_disk_pct = max((d["pct"] for d in disks), default=0.0)
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "host": socket.gethostname(),
            "os": f"{platform.system()} {platform.release()}",
            "python": platform.python_version(),
            "cores": os.cpu_count() or 1,
            "cpu_pct": round(cpu_pct, 1),
            "ram_used": ram_used,
            "ram_total": ram_total,
            "ram_pct": round(ram_pct, 1),
            "uptime_s": uptime_s,
            "disks": disks,
            "max_disk_pct": round(max_disk_pct, 1),
            "processes": procs,
            "proc_count": len(procs),
        }


def build_txt_report(
    snap: dict,
    lang: str = "pl",
    disk_warn: float = DEFAULT_DISK_WARN,
    ram_warn: float = DEFAULT_RAM_WARN,
) -> str:
    t = TRANSLATIONS[lang]
    lines = [
        "=" * 86,
        t["report_title"].upper(),
        "=" * 86,
        f"{t['report_date']}: {snap['timestamp']}",
        f"{t['report_host']}: {snap['host']} | {t['report_os']}: {snap['os']}",
        f"{t['report_python']}: {snap['python']} | {t['report_cores']}: {snap['cores']}",
        f"{t['card_uptime']}: {format_uptime(snap['uptime_s'], lang)}",
        "-" * 86,
        f"{t['card_cpu']}: {snap['cpu_pct']:.1f}%",
        f"{t['card_ram']}: {format_bytes(snap['ram_used'])} / {format_bytes(snap['ram_total'])} ({snap['ram_pct']:.1f}%)",
        f"{t['card_procs']}: {snap['proc_count']}",
        f"{t['report_readonly']}",
        "-" * 86,
        t["tab_disks"].upper(),
    ]
    for d in snap["disks"]:
        st = t["st_crit"] if d["pct"] >= 95 else (t["st_warn"] if d["pct"] >= disk_warn else t["st_ok"])
        lines.append(
            f"  {d['mount']:<12} {format_bytes(d['used']):>10} / {format_bytes(d['total']):<10} "
            f"({d['pct']:5.1f}%)  [{st}]"
        )
    if snap["processes"]:
        lines.append("-" * 86)
        lines.append(f"{t['tab_procs'].upper()} (TOP 25)")
        for p in snap["processes"][:25]:
            lines.append(f"  PID {p['pid']:<7} {format_bytes(p['mem_bytes']):>10}   {p['name']}")
    lines.append("-" * 86)
    lines.append(t["report_footer"])
    lines.append("=" * 86)
    return "\n".join(lines)


def build_html_report(
    snap: dict,
    default_lang: str = "pl",
    disk_warn: float = DEFAULT_DISK_WARN,
    ram_warn: float = DEFAULT_RAM_WARN,
) -> str:
    """Generuje samodzielny raport HTML/CSS z przełącznikiem PL/EN w czystym CSS (bez JS)."""
    pl_t = TRANSLATIONS["pl"]
    en_t = TRANSLATIONS["en"]
    checked_attr = " checked" if default_lang == "en" else ""

    disk_rows = []
    for d in snap["disks"]:
        cls = "st-err" if d["pct"] >= 95 else ("st-warn" if d["pct"] >= disk_warn else "st-ok")
        st_pl = pl_t["st_crit"] if d["pct"] >= 95 else (pl_t["st_warn"] if d["pct"] >= disk_warn else pl_t["st_ok"])
        st_en = en_t["st_crit"] if d["pct"] >= 95 else (en_t["st_warn"] if d["pct"] >= disk_warn else en_t["st_ok"])
        disk_rows.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(d['mount'])}</td>"
            f"<td class='mono num'>{html.escape(format_bytes(d['total']))}</td>"
            f"<td class='mono num'>{html.escape(format_bytes(d['used']))}</td>"
            f"<td class='mono num'>{html.escape(format_bytes(d['free']))}</td>"
            f"<td class='mono num'>{d['pct']:.1f}%</td>"
            f"<td><span class='badge {cls}'><span class='t-pl'>{st_pl}</span><span class='t-en'>{st_en}</span></span></td>"
            f"</tr>"
        )

    proc_rows = []
    for p in snap["processes"][:50]:
        proc_rows.append(
            f"<tr>"
            f"<td class='mono num'>{p['pid']}</td>"
            f"<td class='mono'>{html.escape(p['name'])}</td>"
            f"<td class='mono num'>{html.escape(format_bytes(p['mem_bytes']))}</td>"
            f"</tr>"
        )

    ram_cls = "c-err" if snap["ram_pct"] >= 95 else ("c-warn" if snap["ram_pct"] >= ram_warn else "c-ok")

    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none';">
<title>{SHORT_NAME} {APP_VERSION} — System Pulse Report</title>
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
    display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 12px; margin: 16px 0;
  }}
  .card {{
    background: {THEME["bg_card"]}; border: 1px solid {THEME["border"]};
    border-radius: 8px; padding: 14px 16px;
  }}
  .card-label {{ font-size: 12px; color: {THEME["text_muted"]}; margin-bottom: 4px; }}
  .card-val {{ font-size: 22px; font-weight: 700; }}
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
  th, td {{ padding: 9px 12px; border-bottom: 1px solid {THEME["border"]}; text-align: left; }}
  th {{ background: {THEME["bg_card"]}; color: {THEME["accent_soft"]}; font-weight: 600; }}
  tbody tr:nth-child(even) {{ background: {THEME["bg_row_alt"]}; }}
  .mono {{ font-family: Consolas, "Cascadia Mono", ui-monospace, monospace; font-size: 12px; }}
  .num {{ text-align: right; white-space: nowrap; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; border: 1px solid transparent;
  }}
  .st-ok {{ color: {THEME["ok"]}; background: #0f2c27; border-color: #1f5c4e; }}
  .st-warn {{ color: {THEME["warn"]}; background: #2d2410; border-color: #6b531c; }}
  .st-err {{ color: {THEME["err"]}; background: #33171b; border-color: #6e2b33; }}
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
      <div class="sub">{html.escape(snap["host"])} • {html.escape(snap["os"])} • Python {html.escape(snap["python"])} • {html.escape(snap["timestamp"])}</div>
    </div>
    <label for="lang-toggle" class="lang-btn">
      <span class="t-pl">{pl_t["lang_btn"]}</span>
      <span class="t-en">{en_t["lang_btn"]}</span>
    </label>
  </div>

  <div class="cards">
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_cpu"]}</span><span class="t-en">{en_t["card_cpu"]}</span></div>
      <div class="card-val c-accent">{snap["cpu_pct"]:.1f}%</div>
      <div class="card-sub">{snap["cores"]} threads</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_ram"]}</span><span class="t-en">{en_t["card_ram"]}</span></div>
      <div class="card-val {ram_cls}">{snap["ram_pct"]:.1f}%</div>
      <div class="card-sub mono">{html.escape(format_bytes(snap["ram_used"]))} / {html.escape(format_bytes(snap["ram_total"]))}</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_disk"]}</span><span class="t-en">{en_t["card_disk"]}</span></div>
      <div class="card-val">{snap["max_disk_pct"]:.1f}%</div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_uptime"]}</span><span class="t-en">{en_t["card_uptime"]}</span></div>
      <div class="card-val">
        <span class="t-pl">{html.escape(format_uptime(snap["uptime_s"], "pl"))}</span>
        <span class="t-en">{html.escape(format_uptime(snap["uptime_s"], "en"))}</span>
      </div>
    </div>
    <div class="card">
      <div class="card-label"><span class="t-pl">{pl_t["card_procs"]}</span><span class="t-en">{en_t["card_procs"]}</span></div>
      <div class="card-val">{snap["proc_count"]}</div>
    </div>
  </div>

  <h2><span class="t-pl">{pl_t["tab_disks"]}</span><span class="t-en">{en_t["tab_disks"]}</span></h2>
  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th><span class="t-pl">{pl_t["col_mount"]}</span><span class="t-en">{en_t["col_mount"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_total"]}</span><span class="t-en">{en_t["col_total"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_used"]}</span><span class="t-en">{en_t["col_used"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_free"]}</span><span class="t-en">{en_t["col_free"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_pct"]}</span><span class="t-en">{en_t["col_pct"]}</span></th>
          <th><span class="t-pl">{pl_t["col_status"]}</span><span class="t-en">{en_t["col_status"]}</span></th>
        </tr>
      </thead>
      <tbody>{"".join(disk_rows)}</tbody>
    </table>
  </div>

  <h2><span class="t-pl">{pl_t["tab_procs"]} (TOP 50)</span><span class="t-en">{en_t["tab_procs"]} (TOP 50)</span></h2>
  <div class="wrap">
    <table>
      <thead>
        <tr>
          <th class="num">{pl_t["col_pid"]}</th>
          <th><span class="t-pl">{pl_t["col_name"]}</span><span class="t-en">{en_t["col_name"]}</span></th>
          <th class="num"><span class="t-pl">{pl_t["col_mem"]}</span><span class="t-en">{en_t["col_mem"]}</span></th>
        </tr>
      </thead>
      <tbody>{"".join(proc_rows)}</tbody>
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


def run_gui(
    initial_lang: str = "en",
    disk_warn: float = DEFAULT_DISK_WARN,
    ram_warn: float = DEFAULT_RAM_WARN,
) -> None:
    """Uruchamia ciemny interfejs graficzny (tkinter)."""
    import tkinter as tk
    from tkinter import filedialog, ttk

    last_state = load_last_activity()

    saved_interval = last_state.get("interval", "2s")
    if saved_interval not in ("1s", "2s", "5s", "Pause", "Pauza"):
        saved_interval = "2s"
    if isinstance(last_state.get("disk_warn"), (int, float)):
        disk_warn = float(last_state["disk_warn"])
    if isinstance(last_state.get("ram_warn"), (int, float)):
        ram_warn = float(last_state["ram_warn"])

    class SaksPulseApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang
            self.reader = SystemMetricsReader()
            self.cpu_history = deque(maxlen=HISTORY_LEN)
            self.ram_history = deque(maxlen=HISTORY_LEN)
            self.last_snap = None
            self.proc_sort_key = "mem_bytes"
            self.proc_sort_desc = True
            self._closing = False
            self._after_id = None
            self._procs_busy = False

            self.interval_var = tk.StringVar(value=saved_interval)
            self.disk_warn_var = tk.DoubleVar(value=disk_warn)
            self.ram_warn_var = tk.DoubleVar(value=ram_warn)
            self.filter_var = tk.StringVar(value="")

            self.geometry("1180x760")
            self.minsize(940, 600)
            self.configure(bg=THEME["bg_main"])
            self.protocol("WM_DELETE_WINDOW", self._close_app)

            self._configure_styles()
            self._build_layout()
            self._apply_language()
            self.filter_var.trace_add("write", lambda *_: self._render_processes())
            self._refresh_tick(force_procs=True)

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _close_app(self) -> None:
            self._closing = True
            if self._after_id is not None:
                try:
                    self.after_cancel(self._after_id)
                except tk.TclError:
                    pass
                self._after_id = None
            save_last_activity(
                self.last_snap,
                lang=self.lang,
                interval=self.interval_var.get(),
                disk_warn=float(self.disk_warn_var.get() or DEFAULT_DISK_WARN),
                ram_warn=float(self.ram_warn_var.get() or DEFAULT_RAM_WARN),
            )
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
            self.card_subs = {}
            card_defs = (
                ("card_cpu", THEME["accent_soft"]),
                ("card_ram", THEME["ok"]),
                ("card_disk", THEME["text_main"]),
                ("card_uptime", THEME["text_main"]),
                ("card_procs", THEME["accent_soft"]),
            )
            for col, (key, color) in enumerate(card_defs):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(8, 2))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 15, "bold"))
                val.pack(anchor="w", padx=12)
                sub = tk.Label(card, text="", bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Consolas", 8))
                sub.pack(anchor="w", padx=12, pady=(0, 8))
                self.card_labels[key] = lbl
                self.card_values[key] = val
                self.card_subs[key] = sub

            # Wykres historii (Canvas)
            chart_frame = tk.Frame(self, bg=THEME["bg_panel"], highlightbackground=THEME["border"], highlightthickness=1)
            chart_frame.pack(fill="x", padx=14, pady=(0, 8))

            chart_top = tk.Frame(chart_frame, bg=THEME["bg_panel"])
            chart_top.pack(fill="x", padx=12, pady=(8, 2))
            self.lbl_chart_title = tk.Label(chart_top, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 9, "bold"))
            self.lbl_chart_title.pack(side="left")
            self.lbl_leg_ram = tk.Label(chart_top, bg=THEME["bg_panel"], fg=THEME["ok"], font=("Segoe UI", 9, "bold"))
            self.lbl_leg_ram.pack(side="right", padx=(10, 0))
            self.lbl_leg_cpu = tk.Label(chart_top, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 9, "bold"))
            self.lbl_leg_cpu.pack(side="right")

            self.canvas = tk.Canvas(
                chart_frame, height=130, bg=THEME["bg_panel"], highlightthickness=0
            )
            self.canvas.pack(fill="x", padx=12, pady=(0, 10))
            self.canvas.bind("<Configure>", lambda _e: self._draw_chart())

            # Pasek sterowania
            ctrl = tk.Frame(self, bg=THEME["bg_main"])
            ctrl.pack(fill="x", padx=14, pady=(0, 6))

            self.btn_refresh = self._make_btn(
                ctrl,
                lambda: self._refresh_tick(force_procs=True, reschedule=False),
                variant="primary",
            )
            self.btn_refresh.pack(side="right")

            self.lbl_interval = tk.Label(ctrl, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_interval.pack(side="left", padx=(0, 6))

            self.cmb_interval = ttk.Combobox(
                ctrl,
                textvariable=self.interval_var,
                values=("1s", "2s", "5s", "Pause"),
                width=8,
                state="readonly",
            )
            self.cmb_interval.pack(side="left", padx=(0, 14))
            self.cmb_interval.bind("<<ComboboxSelected>>", lambda _e: self._on_interval_change())

            self.lbl_warn_disk = tk.Label(ctrl, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_warn_disk.pack(side="left", padx=(0, 4))
            tk.Spinbox(
                ctrl, from_=50, to=99, increment=1, width=4,
                textvariable=self.disk_warn_var, bg=THEME["bg_panel"], fg=THEME["text_main"],
                buttonbackground=THEME["bg_card"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"],
            ).pack(side="left", padx=(0, 12))

            self.lbl_warn_ram = tk.Label(ctrl, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_warn_ram.pack(side="left", padx=(0, 4))
            tk.Spinbox(
                ctrl, from_=50, to=99, increment=1, width=4,
                textvariable=self.ram_warn_var, bg=THEME["bg_panel"], fg=THEME["text_main"],
                buttonbackground=THEME["bg_card"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"],
            ).pack(side="left")

            # Stopka + przycisk Zamknij (pakowana PRZED notebookiem, żeby nigdy nie znikała)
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
                footer,
                bg=THEME["bg_main"],
                fg=THEME["ok"],
                font=("Segoe UI", 9),
                anchor="w",
            )
            self.lbl_status.pack(side="left", fill="x", expand=True, padx=(0, 12))

            # Zakładki Dyski / Procesy
            self.notebook = ttk.Notebook(self, style="Saks.TNotebook")
            self.notebook.pack(fill="both", expand=True, padx=14, pady=(0, 8))

            # Tab 1: Dyski
            tab_disks = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_disks, text="Dyski")
            tab_disks.rowconfigure(0, weight=1)
            tab_disks.columnconfigure(0, weight=1)

            self.disk_cols = ("mount", "total", "used", "free", "pct", "status")
            self.tree_disks = ttk.Treeview(tab_disks, columns=self.disk_cols, show="headings", style="Saks.Treeview")
            self.tree_disks.grid(row=0, column=0, sticky="nsew")
            vsb_d = ttk.Scrollbar(tab_disks, orient="vertical", command=self.tree_disks.yview, style="Saks.Vertical.TScrollbar")
            vsb_d.grid(row=0, column=1, sticky="ns")
            self.tree_disks.configure(yscrollcommand=vsb_d.set)
            for col_id, w, anc in (
                ("mount", 240, "w"), ("total", 140, "e"), ("used", 140, "e"),
                ("free", 140, "e"), ("pct", 110, "e"), ("status", 130, "center"),
            ):
                self.tree_disks.column(col_id, width=w, anchor=anc)
            self.tree_disks.tag_configure("even", background=THEME["bg_panel"])
            self.tree_disks.tag_configure("odd", background=THEME["bg_row_alt"])
            self.tree_disks.tag_configure("ok", foreground=THEME["ok"])
            self.tree_disks.tag_configure("warn", foreground=THEME["warn"])
            self.tree_disks.tag_configure("crit", foreground=THEME["err"])

            # Tab 2: Procesy
            tab_procs = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.notebook.add(tab_procs, text="Procesy")
            tab_procs.rowconfigure(1, weight=1)
            tab_procs.columnconfigure(0, weight=1)

            filter_bar = tk.Frame(tab_procs, bg=THEME["bg_panel"])
            filter_bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=6)
            self.lbl_filter = tk.Label(filter_bar, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9))
            self.lbl_filter.pack(side="left", padx=(0, 6))
            tk.Entry(
                filter_bar, textvariable=self.filter_var, bg=THEME["bg_card"], fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"], relief="flat",
                highlightthickness=1, highlightbackground=THEME["border"], font=("Consolas", 10),
            ).pack(side="left", fill="x", expand=True, ipady=4)

            self.proc_cols = ("pid", "name", "mem")
            self.tree_procs = ttk.Treeview(tab_procs, columns=self.proc_cols, show="headings", style="Saks.Treeview")
            self.tree_procs.grid(row=1, column=0, sticky="nsew")
            vsb_p = ttk.Scrollbar(tab_procs, orient="vertical", command=self.tree_procs.yview, style="Saks.Vertical.TScrollbar")
            vsb_p.grid(row=1, column=1, sticky="ns")
            self.tree_procs.configure(yscrollcommand=vsb_p.set)
            self.tree_procs.column("pid", width=110, anchor="e")
            self.tree_procs.column("name", width=520, anchor="w")
            self.tree_procs.column("mem", width=160, anchor="e")
            self.tree_procs.heading("pid", command=lambda: self._on_sort_procs("pid"))
            self.tree_procs.heading("name", command=lambda: self._on_sort_procs("name"))
            self.tree_procs.heading("mem", command=lambda: self._on_sort_procs("mem_bytes"))
            self.tree_procs.tag_configure("even", background=THEME["bg_panel"])
            self.tree_procs.tag_configure("odd", background=THEME["bg_row_alt"])

        def _apply_language(self) -> None:
            self.title(self._t("window_title"))
            self.lbl_title.configure(text=self._t("header_title"))
            self.lbl_sub.configure(text=self._t("header_sub"))
            self.btn_lang.configure(text=self._t("lang_btn"))
            self.lbl_chart_title.configure(text=self._t("chart_title"))
            self.lbl_leg_cpu.configure(text=f"● {self._t('legend_cpu')}")
            self.lbl_leg_ram.configure(text=f"● {self._t('legend_ram')}")
            self.lbl_interval.configure(text=self._t("lbl_interval"))
            self.lbl_warn_disk.configure(text=f"{self._t('lbl_warn_disk')} %:")
            self.lbl_warn_ram.configure(text=f"{self._t('lbl_warn_ram')} %:")
            self.lbl_filter.configure(text=self._t("lbl_filter"))
            self.btn_refresh.configure(text=self._t("btn_refresh"))
            self.btn_copy.configure(text=self._t("btn_copy"))
            self.btn_txt.configure(text=self._t("btn_export_txt"))
            self.btn_json.configure(text=self._t("btn_export_json"))
            self.btn_html.configure(text=self._t("btn_export_html"))
            self.btn_close.configure(text=self._t("btn_close"))

            pause_lbl = self._t("opt_pause")
            cur = self.interval_var.get()
            self.cmb_interval.configure(values=("1s", "2s", "5s", pause_lbl))
            if cur in ("Pause", "Pauza"):
                self.interval_var.set(pause_lbl)

            for key, lbl in self.card_labels.items():
                lbl.configure(text=self._t(key))

            self.notebook.tab(0, text=self._t("tab_disks"))
            self.notebook.tab(1, text=self._t("tab_procs"))

            for col_id, tkey in (
                ("mount", "col_mount"), ("total", "col_total"), ("used", "col_used"),
                ("free", "col_free"), ("pct", "col_pct"), ("status", "col_status"),
            ):
                self.tree_disks.heading(col_id, text=self._t(tkey))

            self._update_proc_headings()
            if self.last_snap:
                self._render_all()
            else:
                self.lbl_status.configure(text=self._t("status_ready"), fg=THEME["text_muted"])

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _update_proc_headings(self) -> None:
            for col_id, key, tkey in (
                ("pid", "pid", "col_pid"),
                ("name", "name", "col_name"),
                ("mem", "mem_bytes", "col_mem"),
            ):
                arrow = (" ▼" if self.proc_sort_desc else " ▲") if self.proc_sort_key == key else ""
                self.tree_procs.heading(col_id, text=self._t(tkey) + arrow)

        def _on_sort_procs(self, key: str) -> None:
            if self.proc_sort_key == key:
                self.proc_sort_desc = not self.proc_sort_desc
            else:
                self.proc_sort_key = key
                self.proc_sort_desc = key in ("mem_bytes", "pid")
            self._update_proc_headings()
            self._render_processes()

        def _on_interval_change(self) -> None:
            if self._after_id is not None:
                try:
                    self.after_cancel(self._after_id)
                except tk.TclError:
                    pass
                self._after_id = None
            val = self.interval_var.get()
            if val in ("Pause", "Pauza"):
                self.lbl_status.configure(text=self._t("status_paused"), fg=THEME["warn"])
            else:
                self._schedule_next()

        def _schedule_next(self) -> None:
            if self._closing:
                return
            val = self.interval_var.get()
            if val in ("Pause", "Pauza"):
                return
            ms = {"1s": 1000, "2s": 2000, "5s": 5000}.get(val, 2000)
            self._after_id = self.after(ms, lambda: self._refresh_tick(force_procs=False))

        def _refresh_tick(self, force_procs: bool = False, reschedule: bool = True) -> None:
            if self._closing:
                return
            snap = self.reader.snapshot(include_procs=False)
            if self.last_snap and self.last_snap.get("processes"):
                snap["processes"] = self.last_snap["processes"]
                snap["proc_count"] = len(snap["processes"])

            self.last_snap = snap
            self.cpu_history.append(snap["cpu_pct"])
            self.ram_history.append(snap["ram_pct"])
            self._render_all()

            if (force_procs or not snap.get("processes")) and not self._procs_busy:
                self._procs_busy = True

                def worker() -> None:
                    procs = self.reader.read_processes()
                    if self._closing:
                        return
                    try:
                        self.after(0, lambda: self._on_procs_ready(procs))
                    except (tk.TclError, RuntimeError):
                        pass

                threading.Thread(target=worker, daemon=True).start()

            if reschedule:
                self._schedule_next()

        def _on_procs_ready(self, procs: list) -> None:
            self._procs_busy = False
            if self._closing or not self.winfo_exists() or not self.last_snap:
                return
            self.last_snap["processes"] = procs
            self.last_snap["proc_count"] = len(procs)
            self.card_values["card_procs"].configure(text=str(len(procs)))
            self._render_processes()

        def _render_all(self) -> None:
            snap = self.last_snap
            if not snap:
                return
            disk_warn = float(self.disk_warn_var.get() or DEFAULT_DISK_WARN)
            ram_warn = float(self.ram_warn_var.get() or DEFAULT_RAM_WARN)

            cpu_color = THEME["err"] if snap["cpu_pct"] >= 90 else (THEME["warn"] if snap["cpu_pct"] >= 70 else THEME["accent_soft"])
            ram_color = THEME["err"] if snap["ram_pct"] >= 95 else (THEME["warn"] if snap["ram_pct"] >= ram_warn else THEME["ok"])
            dsk_color = THEME["err"] if snap["max_disk_pct"] >= 95 else (THEME["warn"] if snap["max_disk_pct"] >= disk_warn else THEME["text_main"])

            self.card_values["card_cpu"].configure(text=f"{snap['cpu_pct']:.1f}%", fg=cpu_color)
            self.card_subs["card_cpu"].configure(text=f"{snap['cores']} threads")
            self.card_values["card_ram"].configure(text=f"{snap['ram_pct']:.1f}%", fg=ram_color)
            self.card_subs["card_ram"].configure(text=f"{format_bytes(snap['ram_used'])} / {format_bytes(snap['ram_total'])}")
            self.card_values["card_disk"].configure(text=f"{snap['max_disk_pct']:.1f}%", fg=dsk_color)
            self.card_values["card_uptime"].configure(text=format_uptime(snap["uptime_s"], self.lang))
            self.card_values["card_procs"].configure(text=str(snap["proc_count"]))

            # Dyski
            self.tree_disks.delete(*self.tree_disks.get_children())
            alerts = []
            for idx, d in enumerate(snap["disks"]):
                bg_tag = "even" if idx % 2 == 0 else "odd"
                if d["pct"] >= 95:
                    st_txt, st_tag = self._t("st_crit"), "crit"
                    alerts.append(d["mount"])
                elif d["pct"] >= disk_warn:
                    st_txt, st_tag = self._t("st_warn"), "warn"
                    alerts.append(d["mount"])
                else:
                    st_txt, st_tag = self._t("st_ok"), "ok"
                self.tree_disks.insert(
                    "", "end",
                    values=(
                        d["mount"],
                        format_bytes(d["total"]),
                        format_bytes(d["used"]),
                        format_bytes(d["free"]),
                        f"{d['pct']:.1f}%",
                        st_txt,
                    ),
                    tags=(bg_tag, st_tag),
                )

            if snap["ram_pct"] >= ram_warn:
                alerts.append("RAM")

            self._render_processes()
            self._draw_chart()

            if alerts:
                self.lbl_status.configure(
                    text=self._t("status_alert").format(alerts=", ".join(alerts), time=snap["timestamp"]),
                    fg=THEME["warn"],
                )
            else:
                self.lbl_status.configure(
                    text=self._t("status_ok").format(time=snap["timestamp"], host=snap["host"], cores=snap["cores"]),
                    fg=THEME["ok"],
                )

        def _render_processes(self) -> None:
            self.tree_procs.delete(*self.tree_procs.get_children())
            if not self.last_snap:
                return
            procs = list(self.last_snap.get("processes", []))
            flt = self.filter_var.get().strip().lower()
            if flt:
                procs = [p for p in procs if flt in p["name"].lower() or flt in str(p["pid"])]
            if self.proc_sort_key == "name":
                procs.sort(key=lambda p: p["name"].lower(), reverse=self.proc_sort_desc)
            else:
                procs.sort(key=lambda p: p[self.proc_sort_key], reverse=self.proc_sort_desc)
            for idx, p in enumerate(procs[:300]):
                bg_tag = "even" if idx % 2 == 0 else "odd"
                self.tree_procs.insert(
                    "", "end",
                    values=(p["pid"], p["name"], format_bytes(p["mem_bytes"])),
                    tags=(bg_tag,),
                )

        def _draw_chart(self) -> None:
            c = self.canvas
            c.delete("all")
            w = c.winfo_width()
            h = c.winfo_height()
            if w < 40 or h < 40:
                return

            pad_l, pad_r, pad_t, pad_b = 38, 10, 8, 12
            gw = w - pad_l - pad_r
            gh = h - pad_t - pad_b

            for pct in (0, 25, 50, 75, 100):
                y = pad_t + gh - (pct / 100.0) * gh
                c.create_line(pad_l, y, pad_l + gw, y, fill=THEME["grid"], dash=(2, 4))
                c.create_text(pad_l - 6, y, text=f"{pct}%", fill=THEME["text_muted"], anchor="e", font=("Consolas", 8))

            def plot_series(data, color: str) -> None:
                pts = list(data)
                if len(pts) < 2:
                    return
                coords = []
                step = gw / max(1, HISTORY_LEN - 1)
                offset_idx = HISTORY_LEN - len(pts)
                for i, val in enumerate(pts):
                    x = pad_l + (offset_idx + i) * step
                    y = pad_t + gh - (max(0.0, min(100.0, val)) / 100.0) * gh
                    coords.extend((x, y))
                c.create_line(*coords, fill=color, width=2, smooth=False)

            plot_series(self.ram_history, THEME["ok"])
            plot_series(self.cpu_history, THEME["accent_soft"])

        def _copy_report(self) -> None:
            if not self.last_snap:
                return
            txt = build_txt_report(
                self.last_snap, self.lang,
                disk_warn=float(self.disk_warn_var.get() or DEFAULT_DISK_WARN),
                ram_warn=float(self.ram_warn_var.get() or DEFAULT_RAM_WARN),
            )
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
                initialfile="saks_system_pulse.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if out:
                txt = build_txt_report(
                    self.last_snap, self.lang,
                    disk_warn=float(self.disk_warn_var.get() or DEFAULT_DISK_WARN),
                    ram_warn=float(self.ram_warn_var.get() or DEFAULT_RAM_WARN),
                )
                Path(out).write_text(txt, encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

        def _export_json(self) -> None:
            if not self.last_snap:
                return
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            out = filedialog.asksaveasfilename(
                title=self._t("dialog_save_json"),
                defaultextension=".json",
                initialdir=str(DATA_DIR),
                initialfile="saks_system_pulse.json",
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
                initialfile="saks_system_pulse.html",
                filetypes=[("HTML files", "*.html"), ("All files", "*.*")],
            )
            if out:
                rep = build_html_report(
                    self.last_snap, self.lang,
                    disk_warn=float(self.disk_warn_var.get() or DEFAULT_DISK_WARN),
                    ram_warn=float(self.ram_warn_var.get() or DEFAULT_RAM_WARN),
                )
                Path(out).write_text(rep, encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_saved").format(path=out), fg=THEME["ok"])

    app = SaksPulseApp()
    app.mainloop()


def _run_cli(args) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    reader = SystemMetricsReader()
    # Krótka przerwa na pierwsze próbkowanie CPU delta
    time.sleep(0.25)

    def print_once() -> int:
        snap = reader.snapshot(include_procs=True)
        save_last_activity(
            snap,
            lang=args.lang,
            interval="cli",
            disk_warn=args.disk_warn,
            ram_warn=args.ram_warn,
        )
        if args.json:
            print(json.dumps(snap, indent=2, ensure_ascii=False))
        else:
            print(build_txt_report(snap, lang=args.lang, disk_warn=args.disk_warn, ram_warn=args.ram_warn))
        if snap["ram_pct"] >= args.ram_warn or snap["max_disk_pct"] >= args.disk_warn:
            return 2
        return 0

    if args.watch and args.watch > 0:
        try:
            while True:
                print_once()
                time.sleep(args.watch)
        except KeyboardInterrupt:
            return 0
    return print_once()


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{SHORT_NAME} {APP_VERSION} System Pulse (Lightweight Resource Monitor)")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--json", action="store_true", help="CLI mode: output JSON snapshot")
    parser.add_argument("--watch", type=float, default=0.0, help="CLI mode: repeat every N seconds")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl", help="Initial language (pl/en)")
    parser.add_argument("--disk-warn", type=float, default=DEFAULT_DISK_WARN, help="Disk alert threshold %%")
    parser.add_argument("--ram-warn", type=float, default=DEFAULT_RAM_WARN, help="RAM alert threshold %%")
    args = parser.parse_args()

    if args.cli or args.json or args.watch > 0:
        sys.exit(_run_cli(args))

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(TRANSLATIONS[args.lang]["cli_missing_tk"], file=sys.stderr)
        sys.exit(_run_cli(args))

    run_gui(initial_lang=args.lang, disk_warn=args.disk_warn, ram_warn=args.ram_warn)


if __name__ == "__main__":
    main()