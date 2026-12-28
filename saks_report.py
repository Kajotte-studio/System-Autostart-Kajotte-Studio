#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł: raport_saks.py — lokalny raport diagnostyczny i zgłaszanie błędów
Module: raport_saks.py — Local Diagnostic Report and Bug Reporting (PL / EN)
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)

GitHub:   https://github.com/Kajotte-studio
Kontakt / Contact: help@kajotte-studio.com
https://www.gnu.org/licenses/gpl-3.0.html

Program jest wolnym oprogramowaniem: możesz go redystrybuować
i/lub modyfikować na warunkach licencji GNU GPL w wersji 3
opublikowanej przez Free Software Foundation.
Program jest dystrybuowany BEZ JAKIEJKOLWIEK GWARANCJI.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License v3.0 as published
by the Free Software Foundation.
This program is distributed WITHOUT ANY WARRANTY.
"""

from datetime import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox
import urllib.parse
import webbrowser

from version_data import SHORT_NAME

# Zabezpieczenie przed bezpośrednim uruchomieniem / Direct execution guard
if __name__ == "__main__" and not os.environ.get("SAKS_SESSION_KEY"):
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

from version_data import (
    APP_NAME,
    APP_VERSION,
    COPYRIGHT_YEARS,
    FULL_NAME,
    SITE_URL,
    SYSTEM_NAME,
)

GITHUB_URL = "https://github.com/Kajotte-studio"
GITHUB_ISSUES_URL = (
    "https://github.com/Kajotte-studio/System-Autostart-Kajotte-Studio/issues/new"
)
SUPPORT_EMAIL = "help@kajotte-studio.com"
LICENSE_NAME = "GNU GPLv3"

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "data" / "config" / "saks_config.json"
STATS_PATH = BASE_DIR / "data" / "login" / "session_stats.json"
MY_MODULE_PATH = BASE_DIR / "data" / "config" / "my_module.json"

BG_DEFAULT = "antiquewhite"

TEXTS = {
    "pl": {
        "window_title": f"| Raport SAKS | {SYSTEM_NAME} [GPLv3] |",
        "header": "Raport diagnostyczny systemu",
        "privacy_note": (
            "Raport nie zawiera danych osobowych, loginu, hasha hasła, "
            "klucza sesji ani prywatnych ścieżek użytkownika."
        ),
        "lang_btn": "EN",
        "copy_btn": "Kopiuj raport",
        "copied_btn": "Skopiowano!",
        "github_btn": "Zgłoś na GitHub Issues",
        "email_btn": "Zgłoś przez e-mail",
        "close_btn": "Zamknij",
        "report_title": "=== RAPORT SAKS ===",
        "lbl_system": "System",
        "lbl_license": "Licencja",
        "license_info": f"{LICENSE_NAME} (pełne wydanie systemowe — GitHub)",
        "lbl_author": "Autor",
        "lbl_github": "GitHub",
        "lbl_os": "System operacyjny",
        "lbl_python": "Python",
        "lbl_tools_pkg": "kajotte-studio-tools",
        "lbl_session_key": "Sesja (SAKS_SESSION_KEY)",
        "lbl_runs": "Uruchomienia systemu",
        "lbl_uptime": "Czas od zalogowania",
        "lbl_files": "Pliki systemowe",
        "lbl_config": "saks_config.json",
        "lbl_stats": "session_stats.json",
        "lbl_my_mod": "my_module.json",
        "lbl_lang": "Język raportu",
        "lbl_date": "Data wygenerowania",
        "lbl_desc": "Opis problemu (dopisz tutaj, co się wydarzyło):",
        "status_ok": "OK",
        "status_missing": "brak",
        "status_active": "aktywna",
        "status_inactive": "brak",
        "status_not_installed": "nie zainstalowano",
        "status_unknown": "nieznana",
        "email_subject": f"[{SYSTEM_NAME}] Zgłoszenie błędu",
        "footer": f"© {COPYRIGHT_YEARS} Kajotte Studio | {SITE_URL} | Licencja: {LICENSE_NAME}",
    },
    "en": {
        "window_title": f"| SAKS Report | {SYSTEM_NAME} [GPLv3] |",
        "header": "System Diagnostic Report",
        "privacy_note": (
            "This report contains no personal data, username, password hash, "
            "session key, or private user file paths."
        ),
        "lang_btn": "PL",
        "copy_btn": "Copy report",
        "copied_btn": "Copied!",
        "github_btn": "Report on GitHub Issues",
        "email_btn": "Report via e-mail",
        "close_btn": "Close",
        "report_title": "=== SAKS REPORT ===",
        "lbl_system": "System",
        "lbl_license": "License",
        "license_info": f"{LICENSE_NAME} (full system release — GitHub)",
        "lbl_author": "Author",
        "lbl_github": "GitHub",
        "lbl_os": "Operating System",
        "lbl_python": "Python",
        "lbl_tools_pkg": "kajotte-studio-tools",
        "lbl_session_key": "Session (SAKS_SESSION_KEY)",
        "lbl_runs": "System launches",
        "lbl_uptime": "Time since login",
        "lbl_files": "System files",
        "lbl_config": "saks_config.json",
        "lbl_stats": "session_stats.json",
        "lbl_my_mod": "my_module.json",
        "lbl_lang": "Report language",
        "lbl_date": "Generated on",
        "lbl_desc": "Issue description (write what happened here):",
        "status_ok": "OK",
        "status_missing": "missing",
        "status_active": "active",
        "status_inactive": "inactive",
        "status_not_installed": "not installed",
        "status_unknown": "unknown",
        "email_subject": f"[{SYSTEM_NAME}] Bug report",
        "footer": f"© {COPYRIGHT_YEARS} Kajotte Studio | {SITE_URL} | License: {LICENSE_NAME}",
    },
}


def _detect_initial_lang(default: str = "pl") -> str:
    """Wykrywa język startowy z argumentu --lang lub zmiennej SAKS_LANG."""
    for i, arg in enumerate(sys.argv):
        if arg == "--lang" and i + 1 < len(sys.argv):
            val = sys.argv[i + 1].strip().lower()
            if val.startswith("en"):
                return "en"
            if val.startswith("pl"):
                return "pl"
    env_lang = os.environ.get("SAKS_LANG", "").strip().lower()
    if env_lang.startswith("en"):
        return "en"
    if env_lang.startswith("pl"):
        return "pl"
    return default if default in TEXTS else "pl"


def _get_package_version(pkg_name: str) -> str | None:
    """Sprawdza wersję zainstalowanego pakietu bez zewnętrznych zależności."""
    try:
        return importlib.metadata.version(pkg_name)
    except importlib.metadata.PackageNotFoundError:
        return None
    except Exception:
        return ""


def _read_total_runs(total_runs: int | None) -> int | None:
    """Zwraca przekazaną liczbę uruchomień lub bezpiecznie odczytuje ją z session_stats.json."""
    if total_runs is not None:
        return total_runs
    if not STATS_PATH.exists():
        return None
    try:
        data = json.loads(STATS_PATH.read_text(encoding="utf-8"))
        return int(data.get("total_runs", 0))
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def _format_uptime(login_time: datetime | None) -> str | None:
    """Formatuje czas pracy od zalogowania jako HH:MM:SS."""
    if login_time is None:
        return None
    seconds = max(0, int((datetime.now() - login_time).total_seconds()))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def build_report(
    lang: str,
    total_runs: int | None = None,
    login_time: datetime | None = None,
) -> str:
    """Buduje czysty, bezpieczny tekst raportu diagnostycznego."""
    active_lang = "en" if lang.strip().lower().startswith("en") else "pl"
    t = TEXTS[active_lang]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    os_info = f"{platform.system()} {platform.release()} ({platform.machine()})"
    py_info = platform.python_version()

    pkg_ver = _get_package_version("kajotte-studio-tools")
    if pkg_ver is None:
        pkg_status = t["status_not_installed"]
    elif pkg_ver == "":
        pkg_status = t["status_unknown"]
    else:
        pkg_status = pkg_ver

    session_status = (
        t["status_active"] if os.environ.get("SAKS_SESSION_KEY") else t["status_inactive"]
    )
    runs = _read_total_runs(total_runs)
    runs_str = str(runs) if runs is not None else t["status_missing"]
    uptime_str = _format_uptime(login_time)

    cfg_status = t["status_ok"] if CONFIG_PATH.is_file() else t["status_missing"]
    stats_status = t["status_ok"] if STATS_PATH.is_file() else t["status_missing"]
    my_mod_status = t["status_ok"] if MY_MODULE_PATH.is_file() else t["status_missing"]

    lines = [
        t["report_title"],
        f"{t['lbl_system']}: {FULL_NAME} ({APP_NAME} {APP_VERSION})",
        f"{t['lbl_license']}: {t['license_info']}",
        f"{t['lbl_author']}: Kajotte Studio ({COPYRIGHT_YEARS}) | {SITE_URL}",
        f"{t['lbl_github']}: {GITHUB_URL}",
        f"{t['lbl_os']}: {os_info}",
        f"{t['lbl_python']}: {py_info}",
        f"{t['lbl_tools_pkg']}: {pkg_status}",
        f"{t['lbl_session_key']}: {session_status}",
        f"{t['lbl_runs']}: {runs_str}",
    ]
    if uptime_str is not None:
        lines.append(f"{t['lbl_uptime']}: {uptime_str}")

    lines.extend(
        [
            f"{t['lbl_files']}: {t['lbl_config']} [{cfg_status}] | "
            f"{t['lbl_stats']} [{stats_status}] | {t['lbl_my_mod']} [{my_mod_status}]",
            f"{t['lbl_lang']}: {active_lang.upper()}",
            f"{t['lbl_date']}: {now}",
            "",
            t["lbl_desc"],
            "- ",
        ]
    )
    return "\n".join(lines)


def _center_window(win: tk.Tk | tk.Toplevel, width: int, height: int) -> None:
    """Centruje okno na aktywnym ekranie."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    pos_x = max(0, (screen_w // 2) - (width // 2))
    pos_y = max(0, (screen_h // 2) - (height // 2))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def open_report_window(
    parent=None,
    initial_lang: str = "pl",
    total_runs: int | None = None,
    login_time: datetime | None = None,
) -> None:
    """Otwiera okno raportu SAKS z wyborem języka PL/EN."""
    norm_lang = "en" if initial_lang.strip().lower().startswith("en") else "pl"
    state = {"lang": norm_lang}

    win = tk.Toplevel(parent) if parent is not None else tk.Tk()
    if parent is not None:
        win.transient(parent)
    win.configure(bg=BG_DEFAULT)
    win.minsize(560, 440)
    _center_window(win, 620, 510)

    font_title = ("TkDefaultFont", 11, "bold")
    font_small = ("TkDefaultFont", 8)
    font_btn = ("TkDefaultFont", 9)

    # Górny pasek: nagłówek + przycisk zmiany języka
    top_frame = tk.Frame(win, bg=BG_DEFAULT, padx=12, pady=10)
    top_frame.pack(fill="x")

    header_lbl = tk.Label(top_frame, font=font_title, bg=BG_DEFAULT)
    header_lbl.pack(side="left")

    def toggle_lang() -> None:
        state["lang"] = "en" if state["lang"] == "pl" else "pl"
        refresh_ui()

    lang_btn = tk.Button(
        top_frame,
        width=6,
        bg="palegoldenrod",
        font=font_btn,
        command=toggle_lang,
    )
    lang_btn.pack(side="right")

    # Nota o prywatności
    privacy_lbl = tk.Label(
        win,
        bg=BG_DEFAULT,
        fg="#444444",
        font=font_small,
        justify="left",
        anchor="w",
        padx=12,
        wraplength=590,
    )
    privacy_lbl.pack(fill="x", pady=(0, 6))

    # Pole tekstowe z raportem
    text_frame = tk.Frame(win, bg=BG_DEFAULT, padx=12)
    text_frame.pack(fill="both", expand=True, pady=(0, 8))

    text_box = tk.Text(
        text_frame,
        wrap="word",
        font=("Consolas", 10),
        bg="ivory",
        relief="solid",
        borderwidth=1,
        height=15,
    )
    text_box.pack(side="left", fill="both", expand=True)

    scroll = tk.Scrollbar(text_frame, command=text_box.yview)
    scroll.pack(side="right", fill="y")
    text_box.configure(yscrollcommand=scroll.set)

    # Dolny pasek z przyciskami akcji
    btn_frame = tk.Frame(win, bg=BG_DEFAULT, padx=12, pady=4)
    btn_frame.pack(fill="x")

    def reset_copy_btn() -> None:
        if copy_btn.winfo_exists():
            copy_btn.configure(text=TEXTS[state["lang"]]["copy_btn"])

    def copy_report() -> None:
        content = text_box.get("1.0", "end-1c")
        win.clipboard_clear()
        win.clipboard_append(content)
        copy_btn.configure(text=TEXTS[state["lang"]]["copied_btn"])
        win.after(1800, reset_copy_btn)

    def open_github() -> None:
        webbrowser.open(GITHUB_ISSUES_URL)

    def open_email() -> None:
        t = TEXTS[state["lang"]]
        subject = urllib.parse.quote(t["email_subject"])
        webbrowser.open(f"mailto:{SUPPORT_EMAIL}?subject={subject}")

    copy_btn = tk.Button(
        btn_frame, bg="palegoldenrod", font=font_btn, padx=8, command=copy_report
    )
    copy_btn.pack(side="left", padx=(0, 6))

    github_btn = tk.Button(
        btn_frame, bg="lightsalmon", font=font_btn, padx=8, command=open_github
    )
    github_btn.pack(side="left", padx=(0, 6))

    email_btn = tk.Button(
        btn_frame, bg="lightsalmon", font=font_btn, padx=8, command=open_email
    )
    email_btn.pack(side="left")

    close_btn = tk.Button(
        btn_frame,
        bg="orangered2",
        fg="azure",
        font=font_btn,
        padx=10,
        command=win.destroy,
    )
    close_btn.pack(side="right")

    # Stopka z autorem i licencją
    footer_lbl = tk.Label(
        win,
        bg=BG_DEFAULT,
        fg="#555555",
        font=font_small,
        anchor="w",
        padx=12,
        pady=8,
    )
    footer_lbl.pack(fill="x")

    def refresh_ui() -> None:
        t = TEXTS[state["lang"]]
        win.title(t["window_title"])
        header_lbl.configure(text=t["header"])
        privacy_lbl.configure(text=t["privacy_note"])
        lang_btn.configure(text=t["lang_btn"])
        copy_btn.configure(text=t["copy_btn"])
        github_btn.configure(text=t["github_btn"])
        email_btn.configure(text=t["email_btn"])
        close_btn.configure(text=t["close_btn"])
        footer_lbl.configure(text=t["footer"])

        text_box.delete("1.0", "end")
        text_box.insert("1.0", build_report(state["lang"], total_runs, login_time))

    refresh_ui()

    if parent is None:
        win.mainloop()


def open_raport_pl(
    parent=None,
    total_runs: int | None = None,
    login_time: datetime | None = None,
) -> None:
    """Wrapper PL dla login_pl.py."""
    open_report_window(
        parent=parent,
        initial_lang="pl",
        total_runs=total_runs,
        login_time=login_time,
    )


def open_raport_en(
    parent=None,
    total_runs: int | None = None,
    login_time: datetime | None = None,
) -> None:
    """Wrapper EN dla login_en.py."""
    open_report_window(
        parent=parent,
        initial_lang="en",
        total_runs=total_runs,
        login_time=login_time,
    )


if __name__ == "__main__":
    _lang = _detect_initial_lang("pl")
    if _lang == "en":
        open_raport_en()
    else:
        open_raport_pl()