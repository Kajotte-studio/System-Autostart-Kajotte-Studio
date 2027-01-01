#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Module: GitHub Repositories Inspector (Kajotte Studio Ecosystem)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Dependencies: Python 3 standard library + tkinter
Autor / Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""
import argparse
import json
import os
import queue
import re
import subprocess  # nosec B404
import sys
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

DEFAULT_OWNER = "Kajotte-studio"
REQUEST_TIMEOUT_SEC = 12
MAX_HTTP_BYTES = 4 * 1024 * 1024

MD_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*#*\s*$")
PY_VERSION_RE = re.compile(r"""(?m)^\s*(?:APP_VERSION|__version__|VERSION)\s*=\s*["']([^"']+)["']""")
OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")

THEME = {
    "bg_main": "#0b1120",
    "bg_panel": "#111827",
    "bg_card": "#172033",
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
        "window_title": f"{SHORT_NAME} {APP_VERSION} — Inspekcja repozytoriów GitHub",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — REPOZYTORIA GITHUB",
        "header_sub": "Automatyczne wyszukiwanie repozytoriów, wersji Pythona, wydań i nagłówków README (GPLv3)",
        "lang_btn": "EN",
        "lbl_owner": "Użytkownik / org:",
        "btn_refresh": "Pobierz wszystkie repo",
        "btn_scan_sel": "Skanuj wybrane",
        "btn_export": "Eksportuj JSON",
        "btn_open_profile": "Otwórz profil GitHub",
        "btn_close": "Zamknij",
        "btn_open_repo": "Otwórz na GitHub",
        "btn_copy_url": "Kopiuj URL",
        "btn_open_home": "Otwórz stronę",
        "card_total": "Znalezione repo",
        "card_python": "Repozytoria Python",
        "card_stars": "Gwiazdki (suma)",
        "card_limit": "Limit GitHub API",
        "col_name": "Nazwa repozytorium",
        "col_lang": "Język",
        "col_stars": "★",
        "col_updated": "Aktualizacja",
        "tab_details": "Szczegóły",
        "tab_headers": "Nagłówki README",
        "tab_readme": "Pełny README",
        "tab_log": "Log",
        "lbl_hint": "Wybierz repozytorium po lewej, aby pobrać szczegóły, wersję Pythona, wydanie i nagłówki README.",
        "meta_name": "Repozytorium:",
        "meta_lang": "Główny język:",
        "meta_branch": "Gałąź domyślna:",
        "meta_license": "Licencja:",
        "meta_pushed": "Ostatni push:",
        "meta_stars_forks": "Gwiazdki / Forki:",
        "meta_version": "Wersja (wykryta):",
        "meta_requires_py": "Wymagany Python:",
        "meta_release": "Najnowszy Release:",
        "meta_deps": "Zależności:",
        "meta_homepage": "Strona WWW:",
        "meta_desc": "Opis:",
        "headers_empty": "Brak nagłówków Markdown (# / ## / ###) lub nie zeskanowano jeszcze README.",
        "readme_empty": "Wybierz repozytorium i kliknij „Skanuj wybrane”, aby pobrać README.md.",
        "status_ready": "Gotowy.",
        "status_fetching_list": "Pobieranie listy repozytoriów dla {owner}…",
        "status_list_ok": "Pobrano {count} repozytoriów dla {owner}.",
        "status_list_err": "Błąd pobierania listy: {err}",
        "status_scanning": "Skanowanie {repo} (raw + releases)…",
        "status_scan_ok": "Zeskanowano {repo}.",
        "status_copied": "Skopiowano URL.",
        "status_opened": "Otwarto: {url}",
        "status_exported": "Zapisano raport JSON: {path}",
        "status_export_err": "Nie udało się zapisać JSON: {err}",
        "status_invalid_owner": "Nieprawidłowa nazwa użytkownika GitHub.",
        "log_list_start": ">> Pobieranie listy: {url}",
        "log_list_ok": ">> OK: znaleziono {count} repo (limit API pozostało: {rem})",
        "log_scan_start": ">> Głębokie skanowanie: {full} (gałąź: {branch})",
        "log_file_ok": ">> Plik OK: {name}",
        "log_rel_ok": ">> Release OK: {tag} ({date})",
        "log_rel_none": ">> Brak opublikowanego Release (sprawdzono API).",
        "log_err": ">> BŁĄD: {err}",
        "unknown": "—",
        "archived_tag": " [ARCHIWUM]",
        "fork_tag": " [FORK]",
    },
    "en": {
        "window_title": f"{SHORT_NAME} {APP_VERSION} — GitHub Repositories Inspector",
        "header_title": f"{SHORT_NAME} {APP_VERSION} — GITHUB REPOSITORIES",
        "header_sub": "Auto-discovery of repositories, Python versions, releases, and README headers (GPLv3)",
        "lang_btn": "PL",
        "lbl_owner": "User / org:",
        "btn_refresh": "Fetch all repos",
        "btn_scan_sel": "Deep scan selected",
        "btn_export": "Export JSON",
        "btn_open_profile": "Open GitHub profile",
        "btn_close": "Close",
        "btn_open_repo": "Open on GitHub",
        "btn_copy_url": "Copy URL",
        "btn_open_home": "Open homepage",
        "card_total": "Repos found",
        "card_python": "Python repos",
        "card_stars": "Total stars",
        "card_limit": "GitHub API limit",
        "col_name": "Repository name",
        "col_lang": "Language",
        "col_stars": "★",
        "col_updated": "Updated",
        "tab_details": "Details",
        "tab_headers": "README Headers",
        "tab_readme": "Full README",
        "tab_log": "Log",
        "lbl_hint": "Select a repository on the left to fetch details, Python version, release, and README headers.",
        "meta_name": "Repository:",
        "meta_lang": "Primary language:",
        "meta_branch": "Default branch:",
        "meta_license": "License:",
        "meta_pushed": "Last push:",
        "meta_stars_forks": "Stars / Forks:",
        "meta_version": "Detected version:",
        "meta_requires_py": "Requires Python:",
        "meta_release": "Latest Release:",
        "meta_deps": "Dependencies:",
        "meta_homepage": "Homepage:",
        "meta_desc": "Description:",
        "headers_empty": "No Markdown headings (# / ## / ###) found or README not scanned yet.",
        "readme_empty": "Select a repository and click “Deep scan selected” to load README.md.",
        "status_ready": "Ready.",
        "status_fetching_list": "Fetching repositories for {owner}…",
        "status_list_ok": "Loaded {count} repositories for {owner}.",
        "status_list_err": "Failed to fetch list: {err}",
        "status_scanning": "Scanning {repo} (raw + releases)…",
        "status_scan_ok": "Scanned {repo}.",
        "status_copied": "URL copied.",
        "status_opened": "Opened: {url}",
        "status_exported": "Exported JSON report: {path}",
        "status_export_err": "Could not save JSON: {err}",
        "status_invalid_owner": "Invalid GitHub username.",
        "log_list_start": ">> Fetching list: {url}",
        "log_list_ok": ">> OK: found {count} repos (API remaining: {rem})",
        "log_scan_start": ">> Deep scan: {full} (branch: {branch})",
        "log_file_ok": ">> File OK: {name}",
        "log_rel_ok": ">> Release OK: {tag} ({date})",
        "log_rel_none": ">> No published release found.",
        "log_err": ">> ERROR: {err}",
        "unknown": "—",
        "archived_tag": " [ARCHIVED]",
        "fork_tag": " [FORK]",
    },
}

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


def _http_get(url: str, accept: str = "*/*") -> tuple:
    """Zwraca (text, rate_remaining, rate_limit)."""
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
        rem = resp.headers.get("X-RateLimit-Remaining", "")
        lim = resp.headers.get("X-RateLimit-Limit", "")
    if len(raw) > MAX_HTTP_BYTES:
        raise ValueError("Response exceeded size limit")
    return raw.decode("utf-8", errors="replace"), rem, lim


def parse_pyproject(toml_text: str) -> dict:
    info = {"version": "", "requires_python": "", "dependencies": [], "description": ""}
    if not toml_text:
        return info
    if tomllib is not None:
        try:
            data = tomllib.loads(toml_text)
            proj = data.get("project", {}) if isinstance(data, dict) else {}
            if isinstance(proj, dict):
                info["version"] = str(proj.get("version") or "").strip()
                info["requires_python"] = str(proj.get("requires-python") or "").strip()
                info["description"] = str(proj.get("description") or "").strip()
                deps = proj.get("dependencies")
                if isinstance(deps, list):
                    info["dependencies"] = [str(d) for d in deps]
            return info
        except Exception:
            pass
    for key, pat in (
        ("version", r'(?m)^\s*version\s*=\s*["\']([^"\']+)["\']'),
        ("requires_python", r'(?m)^\s*requires-python\s*=\s*["\']([^"\']+)["\']'),
        ("description", r'(?m)^\s*description\s*=\s*["\']([^"\']+)["\']'),
    ):
        m = re.search(pat, toml_text)
        if m:
            info[key] = m.group(1).strip()
    return info


def extract_markdown_headers(md_text: str) -> list:
    """Wyciąga nagłówki H1–H4 z pominięciem bloków kodu ```...```."""
    headers = []
    in_code = False
    for line in (md_text or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = MD_HEADING_RE.match(stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            headers.append((level, title))
    return headers


def fetch_user_repos(owner: str) -> tuple:
    """Pobiera listę publicznych repozytoriów (1 zapytanie GitHub API)."""
    url = f"https://api.github.com/users/{owner}/repos?per_page=100&sort=updated"
    text, rem, lim = _http_get(url, accept="application/vnd.github+json")
    raw_list = json.loads(text)
    if not isinstance(raw_list, list):
        raise ValueError("Unexpected GitHub API response")

    repos = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        lic_obj = item.get("license")
        lic = str(lic_obj.get("spdx_id") or lic_obj.get("name") or "") if isinstance(lic_obj, dict) else ""
        repos.append({
            "name": str(item.get("name") or ""),
            "full_name": str(item.get("full_name") or ""),
            "description": str(item.get("description") or "").strip(),
            "language": str(item.get("language") or "—"),
            "default_branch": str(item.get("default_branch") or "main"),
            "stars": int(item.get("stargazers_count") or 0),
            "forks": int(item.get("forks_count") or 0),
            "license": lic or "—",
            "pushed_at": str(item.get("pushed_at") or "")[:10],
            "html_url": str(item.get("html_url") or ""),
            "homepage": str(item.get("homepage") or "").strip(),
            "archived": bool(item.get("archived")),
            "fork": bool(item.get("fork")),
        })
    return repos, rem, lim


def deep_scan_repo(repo_entry: dict, log_cb=None) -> dict:
    """Pobiera pyproject.toml, version_data.py/ver.txt, README.md (raw) i najnowszy Release (API)."""
    def emit(evt: tuple) -> None:
        if log_cb is not None:
            log_cb(evt)

    full = repo_entry["full_name"]
    branch = repo_entry["default_branch"] or "main"
    emit(("scan_start", full, branch))

    details = {
        "version": "",
        "version_source": "",
        "requires_python": "",
        "dependencies": [],
        "readme_text": "",
        "headers": [],
        "release_tag": "",
        "release_date": "",
        "release_url": "",
        "rate_remaining": "",
        "rate_limit": "",
    }

    raw_base = f"https://raw.githubusercontent.com/{full}/{branch}"

    # 1. pyproject.toml (raw — nie zużywa limitu REST API)
    try:
        toml_txt, _, _ = _http_get(f"{raw_base}/pyproject.toml")
        parsed = parse_pyproject(toml_txt)
        details["requires_python"] = parsed["requires_python"]
        details["dependencies"] = parsed["dependencies"]
        if parsed["version"]:
            details["version"] = parsed["version"]
            details["version_source"] = "pyproject.toml"
        emit(("file_ok", "pyproject.toml"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        pass

    # 2. Fallback wersji: version_data.py lub ver.txt (raw)
    if not details["version"]:
        for fname in ("version_data.py", "ver.txt", "VERSION"):
            try:
                content, _, _ = _http_get(f"{raw_base}/{fname}")
                if fname.endswith(".py"):
                    m = PY_VERSION_RE.search(content)
                    if m:
                        details["version"] = m.group(1).strip()
                        details["version_source"] = fname
                        emit(("file_ok", fname))
                        break
                else:
                    first_line = content.strip().splitlines()[0].strip() if content.strip() else ""
                    if first_line and len(first_line) <= 32:
                        details["version"] = first_line
                        details["version_source"] = fname
                        emit(("file_ok", fname))
                        break
            except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                pass

    # 3. README.md (raw)
    for rname in ("README.md", "readme.md", "README.MD"):
        try:
            rd_txt, _, _ = _http_get(f"{raw_base}/{rname}")
            details["readme_text"] = rd_txt.strip()
            details["headers"] = extract_markdown_headers(rd_txt)
            emit(("file_ok", rname))
            break
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass

    # 4. Najnowszy Release (1 zapytanie GitHub API)
    try:
        rel_txt, rem, lim = _http_get(
            f"https://api.github.com/repos/{full}/releases/latest",
            accept="application/vnd.github+json",
        )
        details["rate_remaining"] = rem
        details["rate_limit"] = lim
        rel_data = json.loads(rel_txt)
        if isinstance(rel_data, dict):
            details["release_tag"] = str(rel_data.get("tag_name") or "").strip()
            details["release_date"] = str(rel_data.get("published_at") or "")[:10]
            rurl = str(rel_data.get("html_url") or "").strip()
            details["release_url"] = rurl if is_safe_https_url(rurl) else ""
            if not details["version"] and details["release_tag"]:
                details["version"] = details["release_tag"].lstrip("vV")
                details["version_source"] = "GitHub Release"
            emit(("rel_ok", details["release_tag"], details["release_date"]))
    except urllib.error.HTTPError as he:
        details["rate_remaining"] = he.headers.get("X-RateLimit-Remaining", "") if he.headers else ""
        details["rate_limit"] = he.headers.get("X-RateLimit-Limit", "") if he.headers else ""
        if he.code == 404:
            emit(("rel_none",))
        else:
            emit(("err", str(he)))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError) as exc:
        emit(("err", str(exc)))

    return details


def run_gui(initial_owner: str = DEFAULT_OWNER, initial_lang: str = "pl") -> None:
    import tkinter as tk
    from tkinter import filedialog, ttk

    class ReposInspectorApp(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.lang = initial_lang if initial_lang in ("pl", "en") else "pl"
            self.owner_var = tk.StringVar(value=initial_owner)
            self.repos = []
            self.details_cache = {}
            self.selected_repo = None
            self.rate_remaining = "—"
            self.rate_limit = "—"
            self._busy = False
            self._queue = queue.Queue()
            self._meta_labels = {}
            self._meta_values = {}
            self._iid_map = {}

            self._fit_window()
            self.configure(bg=THEME["bg_main"])
            self._configure_styles()
            self._build_layout()
            self._apply_language()
            self.after(40, self._poll_queue)
            self._start_fetch_list()

        def _fit_window(self) -> None:
            self.update_idletasks()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            w = min(1200, max(940, sw - 50))
            h = min(740, max(560, sh - 80))
            self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2)}")
            self.minsize(900, 560)

        def _t(self, key: str) -> str:
            return TRANSLATIONS[self.lang][key]

        def _configure_styles(self) -> None:
            style = ttk.Style(self)
            style.theme_use("clam")
            style.configure("Saks.TNotebook", background=THEME["bg_main"], borderwidth=0)
            style.configure(
                "Saks.TNotebook.Tab",
                background=THEME["bg_card"],
                foreground=THEME["text_muted"],
                padding=(12, 6),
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
                font=("Segoe UI", 9, "bold"),
                padding=(6, 4),
            )
            style.configure(
                "Saks.Vertical.TScrollbar",
                background=THEME["bg_card"],
                troughcolor=THEME["bg_main"],
                bordercolor=THEME["border"],
                arrowcolor=THEME["text_muted"],
            )

        def _make_btn(self, parent, command, text: str = "", primary: bool = False) -> tk.Button:
            bg = THEME["accent"] if primary else THEME["bg_card"]
            hover = THEME["accent_hover"] if primary else THEME["border"]
            btn = tk.Button(
                parent,
                text=text,
                command=command,
                bg=bg,
                fg="#ffffff" if primary else THEME["text_main"],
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

            tbox = tk.Frame(header, bg=THEME["bg_panel"])
            tbox.pack(side="left", fill="x", expand=True, padx=14, pady=8)
            self.lbl_title = tk.Label(
                tbox, bg=THEME["bg_panel"], fg=THEME["accent_soft"], font=("Segoe UI", 14, "bold"), anchor="w"
            )
            self.lbl_title.pack(fill="x")
            self.lbl_sub = tk.Label(
                tbox, bg=THEME["bg_panel"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w"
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
                ("card_total", THEME["accent_soft"]),
                ("card_python", THEME["ok"]),
                ("card_stars", THEME["warn"]),
                ("card_limit", THEME["text_main"]),
            )):
                card = tk.Frame(cards, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1)
                card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))
                lbl = tk.Label(card, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9))
                lbl.pack(anchor="w", padx=12, pady=(6, 1))
                val = tk.Label(card, text="—", bg=THEME["bg_card"], fg=color, font=("Segoe UI", 13, "bold"))
                val.pack(anchor="w", padx=12, pady=(0, 7))
                self.card_labels[key] = lbl
                self.card_values[key] = val

            # 3. Pasek akcji
            bar = tk.Frame(self, bg=THEME["bg_main"])
            bar.pack(side="top", fill="x", padx=14, pady=(0, 6))

            self.btn_export = self._make_btn(bar, self._export_json)
            self.btn_export.pack(side="right")
            self.btn_scan = self._make_btn(bar, self._start_scan_selected, primary=True)
            self.btn_scan.pack(side="right", padx=(0, 6))
            self.btn_refresh = self._make_btn(bar, self._start_fetch_list, primary=True)
            self.btn_refresh.pack(side="right", padx=(0, 6))

            self.lbl_owner = tk.Label(bar, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
            self.lbl_owner.pack(side="left", padx=(0, 6))
            self.entry_owner = tk.Entry(
                bar,
                textvariable=self.owner_var,
                width=26,
                bg=THEME["bg_panel"],
                fg=THEME["text_main"],
                insertbackground=THEME["accent_soft"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=THEME["border"],
                font=("Consolas", 10),
            )
            self.entry_owner.pack(side="left", ipady=4, padx=(0, 10))
            self.entry_owner.bind("<Return>", lambda _e: self._start_fetch_list())

            # 4. Stopka
            footer = tk.Frame(self, bg=THEME["bg_main"])
            footer.pack(side="bottom", fill="x", padx=14, pady=(0, 12))
            self.btn_close = self._make_btn(footer, self.destroy)
            self.btn_close.pack(side="right", padx=(8, 0))
            self.btn_open_profile = self._make_btn(
                footer, lambda: self._open_url(f"https://github.com/{self.owner_var.get().strip() or DEFAULT_OWNER}")
            )
            self.btn_open_profile.pack(side="right")
            self.lbl_status = tk.Label(
                footer, bg=THEME["bg_main"], fg=THEME["text_muted"], font=("Segoe UI", 9), anchor="w"
            )
            self.lbl_status.pack(side="left", fill="x", expand=True)

            # 5. Główny podział (lista repo | zakładki szczegółów)
            paned = tk.PanedWindow(self, orient="horizontal", bg=THEME["border"], sashwidth=4, bd=0, relief="flat")
            paned.pack(side="top", fill="both", expand=True, padx=14, pady=(0, 6))

            left = tk.Frame(paned, bg=THEME["bg_panel"])
            left.rowconfigure(0, weight=1)
            left.columnconfigure(0, weight=1)

            self.repo_tree = ttk.Treeview(
                left, columns=("name", "lang", "stars", "updated"), show="headings", style="Saks.Treeview"
            )
            self.repo_tree.column("name", width=250, minwidth=150, anchor="w")
            self.repo_tree.column("lang", width=85, minwidth=65, anchor="center")
            self.repo_tree.column("stars", width=42, minwidth=36, anchor="center")
            self.repo_tree.column("updated", width=92, minwidth=82, anchor="center")
            self.repo_tree.grid(row=0, column=0, sticky="nsew")

            vsb = ttk.Scrollbar(left, orient="vertical", command=self.repo_tree.yview, style="Saks.Vertical.TScrollbar")
            vsb.grid(row=0, column=1, sticky="ns")
            self.repo_tree.configure(yscrollcommand=vsb.set)
            self.repo_tree.bind("<<TreeviewSelect>>", self._on_select_repo)
            self.repo_tree.bind("<Double-1>", lambda _e: self._start_scan_selected())

            right = tk.Frame(paned, bg=THEME["bg_panel"])
            self.notebook = ttk.Notebook(right, style="Saks.TNotebook")
            self.notebook.pack(fill="both", expand=True)

            self.tab_details = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.tab_headers = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.tab_readme = tk.Frame(self.notebook, bg=THEME["bg_panel"])
            self.tab_log = tk.Frame(self.notebook, bg=THEME["bg_panel"])

            self.notebook.add(self.tab_details, text="")
            self.notebook.add(self.tab_headers, text="")
            self.notebook.add(self.tab_readme, text="")
            self.notebook.add(self.tab_log, text="")

            self._build_details_tab()
            self._build_text_tab(self.tab_headers, "headers_text")
            self._build_text_tab(self.tab_readme, "readme_text")
            self._build_text_tab(self.tab_log, "log_text")

            paned.add(left, minsize=430, stretch="never")
            paned.add(right, minsize=420, stretch="always")

        def _build_details_tab(self) -> None:
            meta = tk.Frame(
                self.tab_details, bg=THEME["bg_card"], highlightbackground=THEME["border"], highlightthickness=1
            )
            meta.pack(fill="x", padx=12, pady=(10, 8))
            meta.columnconfigure(1, weight=1)

            keys = (
                "meta_name", "meta_lang", "meta_branch", "meta_license", "meta_pushed",
                "meta_stars_forks", "meta_version", "meta_requires_py", "meta_release",
                "meta_deps", "meta_homepage", "meta_desc",
            )
            for idx, key in enumerate(keys):
                lbl = tk.Label(meta, bg=THEME["bg_card"], fg=THEME["text_muted"], font=("Segoe UI", 9, "bold"))
                lbl.grid(row=idx, column=0, sticky="nw", padx=(10, 8), pady=3)
                val = tk.Label(
                    meta,
                    text="—",
                    bg=THEME["bg_card"],
                    fg=THEME["text_main"],
                    font=("Consolas", 9) if key != "meta_desc" else ("Segoe UI", 9),
                    anchor="w",
                    justify="left",
                    wraplength=360,
                )
                val.grid(row=idx, column=1, sticky="ew", padx=(0, 10), pady=3)
                self._meta_labels[key] = lbl
                self._meta_values[key] = val

            btns = tk.Frame(self.tab_details, bg=THEME["bg_panel"])
            btns.pack(fill="x", padx=12, pady=(2, 8))
            self.btn_open_repo = self._make_btn(btns, self._open_selected_repo, primary=True)
            self.btn_open_repo.pack(side="left", padx=(0, 6))
            self.btn_copy_url = self._make_btn(btns, self._copy_selected_url)
            self.btn_copy_url.pack(side="left", padx=(0, 6))
            self.btn_open_home = self._make_btn(btns, self._open_selected_home)
            self.btn_open_home.pack(side="left")

        def _build_text_tab(self, parent: tk.Frame, attr_name: str) -> None:
            wrap = tk.Frame(parent, bg=THEME["bg_main"], highlightbackground=THEME["border"], highlightthickness=1)
            wrap.pack(fill="both", expand=True, padx=12, pady=10)
            wrap.rowconfigure(0, weight=1)
            wrap.columnconfigure(0, weight=1)

            tw = tk.Text(
                wrap,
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
            tw.grid(row=0, column=0, sticky="nsew")
            vsb = ttk.Scrollbar(wrap, orient="vertical", command=tw.yview, style="Saks.Vertical.TScrollbar")
            vsb.grid(row=0, column=1, sticky="ns")
            tw.configure(yscrollcommand=vsb.set)
            setattr(self, attr_name, tw)

        def _set_text(self, widget: tk.Text, content: str) -> None:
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
            self.lbl_owner.configure(text=self._t("lbl_owner"))
            self.btn_refresh.configure(text=self._t("btn_refresh"))
            self.btn_scan.configure(text=self._t("btn_scan_sel"))
            self.btn_export.configure(text=self._t("btn_export"))
            self.btn_open_profile.configure(text=self._t("btn_open_profile"))
            self.btn_close.configure(text=self._t("btn_close"))
            self.btn_open_repo.configure(text=self._t("btn_open_repo"))
            self.btn_copy_url.configure(text=self._t("btn_copy_url"))
            self.btn_open_home.configure(text=self._t("btn_open_home"))

            for k, lbl in self.card_labels.items():
                lbl.configure(text=self._t(k))
            for k, lbl in self._meta_labels.items():
                lbl.configure(text=self._t(k))

            self.repo_tree.heading("name", text=self._t("col_name"))
            self.repo_tree.heading("lang", text=self._t("col_lang"))
            self.repo_tree.heading("stars", text=self._t("col_stars"))
            self.repo_tree.heading("updated", text=self._t("col_updated"))

            self.notebook.tab(self.tab_details, text=self._t("tab_details"))
            self.notebook.tab(self.tab_headers, text=self._t("tab_headers"))
            self.notebook.tab(self.tab_readme, text=self._t("tab_readme"))
            self.notebook.tab(self.tab_log, text=self._t("tab_log"))
            self._render_selected_details()

        def _toggle_language(self) -> None:
            self.lang = "en" if self.lang == "pl" else "pl"
            self._apply_language()

        def _update_cards(self) -> None:
            total = len(self.repos)
            py_count = sum(1 for r in self.repos if r["language"].lower() == "python")
            stars = sum(r["stars"] for r in self.repos)
            self.card_values["card_total"].configure(text=str(total))
            self.card_values["card_python"].configure(text=str(py_count))
            self.card_values["card_stars"].configure(text=str(stars))
            lim_txt = f"{self.rate_remaining}/{self.rate_limit}" if self.rate_remaining else "—"
            self.card_values["card_limit"].configure(text=lim_txt)

        def _populate_tree(self) -> None:
            self.repo_tree.delete(*self.repo_tree.get_children())
            self._iid_map.clear()
            for r in self.repos:
                label = r["name"]
                if r["archived"]:
                    label += self._t("archived_tag")
                elif r["fork"]:
                    label += self._t("fork_tag")
                iid = self.repo_tree.insert("", "end", values=(label, r["language"], r["stars"], r["pushed_at"]))
                self._iid_map[iid] = r

        def _on_select_repo(self, _event=None) -> None:
            sel = self.repo_tree.selection()
            if not sel:
                return
            self.selected_repo = self._iid_map.get(sel[0])
            self._render_selected_details()

        def _render_selected_details(self) -> None:
            r = self.selected_repo
            if not r:
                for v in self._meta_values.values():
                    v.configure(text=self._t("unknown"))
                self._set_text(self.headers_text, self._t("headers_empty"))
                self._set_text(self.readme_text, self._t("readme_empty"))
                return

            det = self.details_cache.get(r["full_name"]) or {}
            ver_txt = det.get("version") or self._t("unknown")
            if det.get("version_source"):
                ver_txt += f" ({det['version_source']})"
            rel_txt = self._t("unknown")
            if det.get("release_tag"):
                rel_txt = f"{det['release_tag']} ({det.get('release_date', '')})".strip()
            deps = det.get("dependencies") or []

            self._meta_values["meta_name"].configure(text=r["full_name"])
            self._meta_values["meta_lang"].configure(text=r["language"])
            self._meta_values["meta_branch"].configure(text=r["default_branch"])
            self._meta_values["meta_license"].configure(text=r["license"])
            self._meta_values["meta_pushed"].configure(text=r["pushed_at"] or self._t("unknown"))
            self._meta_values["meta_stars_forks"].configure(text=f"{r['stars']} / {r['forks']}")
            self._meta_values["meta_version"].configure(text=ver_txt)
            self._meta_values["meta_requires_py"].configure(text=det.get("requires_python") or self._t("unknown"))
            self._meta_values["meta_release"].configure(text=rel_txt)
            self._meta_values["meta_deps"].configure(text=", ".join(deps) if deps else ("stdlib / none" if det else self._t("unknown")))
            self._meta_values["meta_homepage"].configure(text=r["homepage"] or self._t("unknown"))
            self._meta_values["meta_desc"].configure(text=r["description"] or self._t("unknown"))

            headers = det.get("headers") or []
            if headers:
                lines = [f"{'  ' * (lvl - 1)}{'#' * lvl} {title}" for lvl, title in headers]
                self._set_text(self.headers_text, "\n".join(lines))
            else:
                self._set_text(self.headers_text, self._t("headers_empty"))

            self._set_text(self.readme_text, det.get("readme_text") or self._t("readme_empty"))

        def _start_fetch_list(self) -> None:
            if self._busy:
                return
            owner = self.owner_var.get().strip() or DEFAULT_OWNER
            if not OWNER_RE.match(owner):
                self.lbl_status.configure(text=self._t("status_invalid_owner"), fg=THEME["err"])
                return
            self._busy = True
            self.btn_refresh.configure(state="disabled")
            url = f"https://api.github.com/users/{owner}/repos?per_page=100&sort=updated"
            self._append_log(self._t("log_list_start").format(url=url))
            self.lbl_status.configure(text=self._t("status_fetching_list").format(owner=owner), fg=THEME["accent_soft"])

            def worker() -> None:
                try:
                    repos, rem, lim = fetch_user_repos(owner)
                    self._queue.put(("list_ok", (owner, repos, rem, lim)))
                except Exception as exc:
                    self._queue.put(("list_err", str(exc)))

            threading.Thread(target=worker, daemon=True).start()

        def _start_scan_selected(self) -> None:
            if self._busy or not self.selected_repo:
                return
            repo = dict(self.selected_repo)
            self._busy = True
            self.btn_scan.configure(state="disabled")
            self.lbl_status.configure(text=self._t("status_scanning").format(repo=repo["name"]), fg=THEME["accent_soft"])

            def worker() -> None:
                det = deep_scan_repo(repo, log_cb=lambda evt: self._queue.put(("scan_log", evt)))
                self._queue.put(("scan_done", (repo["full_name"], det)))

            threading.Thread(target=worker, daemon=True).start()

        def _poll_queue(self) -> None:
            if not self.winfo_exists():
                return
            try:
                while True:
                    event, payload = self._queue.get_nowait()
                    if event == "list_ok":
                        owner, repos, rem, lim = payload
                        self._busy = False
                        self.btn_refresh.configure(state="normal")
                        self.repos = repos
                        self.rate_remaining = rem or self.rate_remaining
                        self.rate_limit = lim or self.rate_limit
                        self._populate_tree()
                        self._update_cards()
                        self._append_log(self._t("log_list_ok").format(count=len(repos), rem=self.rate_remaining))
                        self.lbl_status.configure(
                            text=self._t("status_list_ok").format(count=len(repos), owner=owner), fg=THEME["ok"]
                        )
                    elif event == "list_err":
                        self._busy = False
                        self.btn_refresh.configure(state="normal")
                        self._append_log(self._t("log_err").format(err=payload))
                        self.lbl_status.configure(text=self._t("status_list_err").format(err=payload), fg=THEME["err"])
                    elif event == "scan_log":
                        kind = payload[0]
                        if kind == "scan_start":
                            self._append_log(self._t("log_scan_start").format(full=payload[1], branch=payload[2]))
                        elif kind == "file_ok":
                            self._append_log(self._t("log_file_ok").format(name=payload[1]))
                        elif kind == "rel_ok":
                            self._append_log(self._t("log_rel_ok").format(tag=payload[1], date=payload[2]))
                        elif kind == "rel_none":
                            self._append_log(self._t("log_rel_none"))
                        elif kind == "err":
                            self._append_log(self._t("log_err").format(err=payload[1]))
                    elif event == "scan_done":
                        full, det = payload
                        self._busy = False
                        self.btn_scan.configure(state="normal")
                        self.details_cache[full] = det
                        if det.get("rate_remaining"):
                            self.rate_remaining = det["rate_remaining"]
                        if det.get("rate_limit"):
                            self.rate_limit = det["rate_limit"]
                        self._update_cards()
                        self._render_selected_details()
                        self.lbl_status.configure(text=self._t("status_scan_ok").format(repo=full), fg=THEME["ok"])
            except queue.Empty:
                pass
            if self.winfo_exists():
                self.after(40, self._poll_queue)

        def _export_json(self) -> None:
            if not self.repos:
                return
            path = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON", "*.json")],
                initialfile=f"{self.owner_var.get().strip() or DEFAULT_OWNER}_repos.json",
            )
            if not path:
                return
            try:
                out = []
                for r in self.repos:
                    entry = dict(r)
                    det = self.details_cache.get(r["full_name"])
                    if det:
                        entry["scanned"] = {
                            "version": det["version"],
                            "version_source": det["version_source"],
                            "requires_python": det["requires_python"],
                            "release_tag": det["release_tag"],
                            "release_date": det["release_date"],
                            "headers": [f"{'#' * lvl} {t}" for lvl, t in det["headers"]],
                        }
                    out.append(entry)
                Path(path).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
                self.lbl_status.configure(text=self._t("status_exported").format(path=path), fg=THEME["ok"])
            except OSError as exc:
                self.lbl_status.configure(text=self._t("status_export_err").format(err=exc), fg=THEME["err"])

        def _open_url(self, url: str) -> None:
            if not is_safe_https_url(url):
                return
            webbrowser.open(url)
            self.lbl_status.configure(text=self._t("status_opened").format(url=url), fg=THEME["ok"])

        def _open_selected_repo(self) -> None:
            if self.selected_repo:
                self._open_url(self.selected_repo["html_url"])

        def _open_selected_home(self) -> None:
            if self.selected_repo and self.selected_repo["homepage"]:
                self._open_url(self.selected_repo["homepage"])
            else:
                self._open_url(SITE_URL)

        def _copy_selected_url(self) -> None:
            if not self.selected_repo:
                return
            self.clipboard_clear()
            self.clipboard_append(self.selected_repo["html_url"])
            self.lbl_status.configure(text=self._t("status_copied"), fg=THEME["ok"])

    app = ReposInspectorApp()
    app.mainloop()


def _run_cli(owner: str, scan_all: bool) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    repos, rem, lim = fetch_user_repos(owner)
    print(f"Owner: {owner} | Repos: {len(repos)} | API limit: {rem}/{lim}")
    print("-" * 72)
    for r in repos:
        extra = ""
        if scan_all:
            det = deep_scan_repo(r)
            if det["version"]:
                extra += f" | ver={det['version']}"
            if det["requires_python"]:
                extra += f" | py={det['requires_python']}"
            if det["release_tag"]:
                extra += f" | rel={det['release_tag']}"
        print(f"{r['name']:<34} {r['language']:<10} ★{r['stars']:<3} {r['pushed_at']}{extra}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{SHORT_NAME} GitHub Repositories Inspector")
    parser.add_argument("--cli", action="store_true", help="Run in terminal mode without GUI")
    parser.add_argument("--owner", default=DEFAULT_OWNER, help="GitHub username or organization")
    parser.add_argument("--scan", action="store_true", help="CLI mode: deep scan all repos")
    parser.add_argument("-l", "--lang", type=str.lower, choices=("pl", "en"), default=None, help="Initial language")
    args = parser.parse_args()

    if args.cli:
        sys.exit(_run_cli(args.owner, args.scan))

    lang = detect_initial_lang(args.lang)
    try:
        import tkinter  # noqa: F401
    except ImportError:
        sys.exit(_run_cli(args.owner, args.scan))

    run_gui(initial_owner=args.owner, initial_lang=lang)


if __name__ == "__main__":
    main()