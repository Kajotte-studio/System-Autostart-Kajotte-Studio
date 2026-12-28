#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Moduł / Module: autostart.py
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

import ctypes
import json
import platform
from datetime import datetime, timedelta
from pathlib import Path

LOG_FILENAME = "autostart_log.json"


def get_os_boot_time() -> datetime | None:
    """
    (PL) Odczytuje dokładny czas startu systemu operacyjnego bez uruchamiania podprocesów.
    (EN) It reads the exact start time of the operating system without launching subprocesses.
    """
    os_name = platform.system()
    try:
        if os_name == "Windows":
            uptime_ms = ctypes.windll.kernel32.GetTickCount64()
            return datetime.now() - timedelta(milliseconds=uptime_ms)

        if os_name == "Linux":
            with open("/proc/uptime", "r", encoding="utf-8") as f:
                uptime_sec = float(f.read().split()[0])
            return datetime.now() - timedelta(seconds=uptime_sec)

        if os_name == "Darwin":
            libc = ctypes.CDLL("libc.dylib")

            class Timeval(ctypes.Structure):
                _fields_ = [("tv_sec", ctypes.c_long), ("tv_usec", ctypes.c_int)]

            tv = Timeval()
            size = ctypes.c_size_t(ctypes.sizeof(tv))
            if libc.sysctlbyname(b"kern.boottime", ctypes.byref(tv), ctypes.byref(size), None, 0) == 0:
                return datetime.fromtimestamp(tv.tv_sec)
    except Exception:
        return None

    return None


def log_startup() -> None:
    """
    Zapisuje datę i godzinę uruchomienia systemu oraz sesji do pliku JSON.
    It saves the date and time the system and session start to a JSON file.
    """
    now = datetime.now()
    boot_time = get_os_boot_time()

    entry = {
        "boot_date": boot_time.strftime("%Y-%m-%d") if boot_time else None,
        "boot_time": boot_time.strftime("%H:%M:%S") if boot_time else None,
        "session_date": now.strftime("%Y-%m-%d"),
        "session_time": now.strftime("%H:%M:%S"),
        "os": f"{platform.system()} {platform.release()}",
    }

    base_dir = Path(__file__).resolve().parent
    log_path = base_dir / LOG_FILENAME

    records = []
    if log_path.exists():
        try:
            content = log_path.read_text(encoding="utf-8").strip()
            if content:
                loaded = json.loads(content)
                if isinstance(loaded, list):
                    records = loaded
        except (json.JSONDecodeError, OSError):
            records = []

    records.append(entry)

    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=4, ensure_ascii=False)


if __name__ == "__main__":
    log_startup()