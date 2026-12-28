#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SAKS Beta - System Autostart Kajotte Studio (GNU GPLv3)
Copyright (C) 2020 Kajotte Studio (https://kajotte-studio.com)
Licencja / License: GNU General Public License v3.0 (GPLv3)
Moduł uruchamiania wygaszaczy / Screensaver Launcher Module (PL / EN)
Author: Kajotte Studio (https://github.com/Kajotte-studio)
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import re
import subprocess # nosec B404
import sys
import tkinter as tk
from tkinter import messagebox

TOOLS_DIR = Path(__file__).resolve().parent
BASE_DIR = TOOLS_DIR.parent
SCREENSAVER_DIR = TOOLS_DIR / "screensaver"
CONFIG_FILE = BASE_DIR / "data" / "config" / "saks_config.json"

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

# Stałe wymiary startowe okna / Default window dimensions
WINDOW_WIDTH = 660
WINDOW_HEIGHT = 500
WINDOW_MIN_WIDTH = 560
WINDOW_MIN_HEIGHT = 420

# Paleta kolorów (Obsidian Slate) / Color palette
PALETTE = {
    "bg_main": "#11151c",
    "bg_panel": "#181e29",
    "bg_editor": "#0c0f14",
    "bg_btn": "#202736",
    "bg_btn_hover": "#283246",
    "border": "#2a3344",
    "accent": "#38bdf8",
    "accent_soft": "#1e3a5f",
    "warn": "#fbbf24",
    "danger": "#f87171",
    "text_primary": "#e6edf3",
    "text_muted": "#8b949e",
    "text_disabled": "#5a6370",
}

UI_TEXTS: dict[str, dict[str, str]] = {
    "pl": {
        "title": "SAKS Beta — Wygaszacze ekranu",
        "badge": "SCREENSAVER",
        "lang_switch_label": "EN",
        "folder_label": "Katalog",
        "count_label": "Znaleziono: {count}",
        "default_desc": "Prosty zegar",
        "empty_title": "Brak wygaszaczy w katalogu",
        "empty_sub": "Wrzuć pliki .py do tools/screensaver/ i kliknij „Odśwież”.",
        "btn_refresh": "Odśwież",
        "btn_folder": "Otwórz folder",
        "btn_run": "Uruchom",
        "btn_close": "Zamknij",
        "status_ready": "Wybierz wygaszacz i kliknij „Uruchom” (lub dwuklik).",
        "status_empty": "Katalog tools/screensaver/ jest pusty.",
        "status_refreshed": "Odświeżono listę — znaleziono: {count}.",
        "status_launched": "Uruchomiono: {name}.",
        "status_missing": "Plik przestał istnieć: {name}.",
        "status_mkdir_err": "Nie udało się utworzyć katalogu tools/screensaver/: {err}",
        "status_folder_err": "Nie udało się otworzyć folderu: {err}",
        "status_launch_err": "Nie udało się uruchomić wygaszacza: {err}",
        "missing_prefix": "Nie znaleziono pliku wygaszacza",
    },
    "en": {
        "title": "SAKS Beta — Screensavers",
        "badge": "SCREENSAVER",
        "lang_switch_label": "PL",
        "folder_label": "Directory",
        "count_label": "Found: {count}",
        "default_desc": "Simple clock",
        "empty_title": "No screensavers found",
        "empty_sub": "Drop .py files into tools/screensaver/ and click 'Refresh'.",
        "btn_refresh": "Refresh",
        "btn_folder": "Open folder",
        "btn_run": "Run",
        "btn_close": "Close",
        "status_ready": "Select a screensaver and click 'Run' (or double-click).",
        "status_empty": "The tools/screensaver/ directory is empty.",
        "status_refreshed": "List refreshed — found: {count}.",
        "status_launched": "Launched: {name}.",
        "status_missing": "File no longer exists: {name}.",
        "status_mkdir_err": "Could not create tools/screensaver/: {err}",
        "status_folder_err": "Could not open folder: {err}",
        "status_launch_err": "Could not launch screensaver: {err}",
        "missing_prefix": "Screensaver file not found",
    },
}


@dataclass(frozen=True)
class ScreensaverEntry:
    path: Path
    title: str
    descriptions: dict[str, str]
    size_bytes: int
    modified_str: str


def _pick_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Segoe UI"
    if system == "Darwin":
        return "Helvetica Neue"
    return "DejaVu Sans"


def _pick_mono_font() -> str:
    system = platform.system()
    if system == "Windows":
        return "Consolas"
    if system == "Darwin":
        return "Menlo"
    return "DejaVu Sans Mono"


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 ** 2):.2f} MB"


def _normalize_lang(value: object) -> str | None:
    """Normalizuje kod języka (np. 'en', 'EN', 'en_US', 'pl-PL') do 'pl' lub 'en'."""
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower().replace("-", "_")
    if cleaned in ("pl", "polish") or cleaned.startswith("pl_"):
        return "pl"
    if cleaned in ("en", "english") or cleaned.startswith("en_"):
        return "en"
    return None


def _lang_from_argv(args: list[str]) -> str | None:
    """Odczytuje język z argumentów CLI (np. 'en', '--lang en', '--lang=en', '--en')."""
    idx = 0
    while idx < len(args):
        raw = args[idx].strip()
        lower = raw.lower()

        if lower in ("--lang", "-l"):
            if idx + 1 < len(args):
                parsed = _normalize_lang(args[idx + 1])
                if parsed is not None:
                    return parsed
                idx += 2
                continue
            idx += 1
            continue

        if lower in ("--en", "-en", "/en"):
            return "en"
        if lower in ("--pl", "-pl", "/pl"):
            return "pl"

        for prefix in ("--lang=", "-l=", "lang="):
            if lower.startswith(prefix):
                parsed = _normalize_lang(raw[len(prefix):])
                if parsed is not None:
                    return parsed
                break
        else:
            parsed = _normalize_lang(raw)
            if parsed is not None:
                return parsed

        idx += 1
    return None


def _detect_initial_lang(explicit_lang: str | None = None) -> str:
    """Kolejność: argument funkcji -> CLI -> SAKS_LANG -> saks_config.json -> 'pl'."""
    parsed = _normalize_lang(explicit_lang)
    if parsed is not None:
        return parsed

    parsed = _lang_from_argv(sys.argv[1:])
    if parsed is not None:
        return parsed

    parsed = _normalize_lang(os.environ.get("SAKS_LANG"))
    if parsed is not None:
        return parsed

    if CONFIG_FILE.is_file():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for key in ("language", "lang"):
                    parsed = _normalize_lang(data.get(key))
                    if parsed is not None:
                        return parsed
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            pass

    return "pl"


def _read_docstring_descriptions(path: Path) -> dict[str, str]:
    """Bezpiecznie odczytuje opisy PL/EN (lub domyślny jednoliniowy) z docstringa."""
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
        doc = ast.get_docstring(tree)
    except (OSError, SyntaxError, ValueError):
        return {}

    if not doc:
        return {}

    result: dict[str, str] = {}
    fallback: str | None = None

    for raw_line in doc.splitlines():
        cleaned = raw_line.strip()
        if not cleaned:
            continue
        upper = cleaned.upper()
        if upper.startswith("PL:"):
            text = cleaned[3:].strip()
            if text:
                result["pl"] = text if len(text) <= 88 else f"{text[:85]}..."
        elif upper.startswith("EN:"):
            text = cleaned[3:].strip()
            if text:
                result["en"] = text if len(text) <= 88 else f"{text[:85]}..."
        elif fallback is None:
            fallback = cleaned if len(cleaned) <= 88 else f"{cleaned[:85]}..."

    if not result and fallback:
        result["pl"] = fallback
        result["en"] = fallback
    return result


def _friendly_title(path: Path) -> str:
    cleaned = re.sub(r"[_-]+", " ", path.stem).strip()
    return cleaned.title() if cleaned else path.name


def _discover_screensavers() -> tuple[list[ScreensaverEntry], str | None]:
    """Tworzy katalog jeśli brakuje i zwraca posortowaną listę plików .py."""
    try:
        SCREENSAVER_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as err:
        return [], str(err)

    entries: list[ScreensaverEntry] = []
    try:
        candidates = sorted(
            SCREENSAVER_DIR.glob("*.py"),
            key=lambda p: p.name.lower(),
        )
    except OSError as err:
        return [], str(err)

    for candidate in candidates:
        if candidate.name.startswith("_"):
            continue
        try:
            if not candidate.is_file():
                continue
            stat_info = candidate.stat()
        except OSError:
            continue

        entries.append(
            ScreensaverEntry(
                path=candidate,
                title=_friendly_title(candidate),
                descriptions=_read_docstring_descriptions(candidate),
                size_bytes=stat_info.st_size,
                modified_str=datetime.fromtimestamp(stat_info.st_mtime).strftime(
                    "%Y-%m-%d %H:%M"
                ),
            )
        )

    return entries, None


def _center_window(
    win: tk.Tk | tk.Toplevel,
    parent: tk.Misc | None,
    width: int,
    height: int,
) -> None:
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()

    if parent is not None and parent.winfo_ismapped():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        pos_x = px + (pw - width) // 2
        pos_y = py + (ph - height) // 2
    else:
        pos_x = (screen_w - width) // 2
        pos_y = (screen_h - height) // 2

    pos_x = max(0, min(pos_x, screen_w - width))
    pos_y = max(0, min(pos_y, screen_h - height))
    win.geometry(f"{width}x{height}+{pos_x}+{pos_y}")


def _is_descendant(widget: tk.Misc | None, ancestor: tk.Misc | None) -> bool:
    if ancestor is None:
        return False
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = getattr(current, "master", None)
    return False


def _create_action_button(
    parent_frame: tk.Misc,
    text: str,
    command: object,
    font_name: str,
    primary: bool = False,
    width: int = 14,
) -> tk.Button:
    base_bg = PALETTE["accent_soft"] if primary else PALETTE["bg_btn"]
    hover_bg = "#254975" if primary else PALETTE["bg_btn_hover"]
    fg_color = PALETTE["accent"] if primary else PALETTE["text_primary"]
    border_color = PALETTE["accent"] if primary else PALETTE["border"]

    btn = tk.Button(
        parent_frame,
        text=text,
        width=width,
        font=(font_name, 9, "bold"),
        bg=base_bg,
        fg=fg_color,
        activebackground=hover_bg,
        activeforeground=fg_color,
        disabledforeground=PALETTE["text_disabled"],
        relief="flat",
        bd=0,
        pady=7,
        cursor="hand2",
        highlightbackground=border_color,
        highlightthickness=1,
        command=command,
    )

    def on_enter(_e: tk.Event) -> None:
        if str(btn.cget("state")) != "disabled":
            btn.configure(bg=hover_bg)

    def on_leave(_e: tk.Event) -> None:
        if str(btn.cget("state")) != "disabled":
            btn.configure(bg=base_bg)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def _open_folder_in_os(path: Path) -> None:
    system = platform.system()
    if system == "Windows":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.Popen(["open", str(path)]) # nosec B603
    else:
        subprocess.Popen(["xdg-open", str(path)]) # nosec B603


def _build_window(
    win: tk.Tk | tk.Toplevel,
    parent: tk.Misc | None,
    initial_lang: str,
) -> None:
    font_ui = _pick_font()
    font_mono = _pick_mono_font()

    state: dict[str, object] = {
        "lang": initial_lang,
        "entries": [],
        "selected_path": None,
        "status_key": "status_ready",
        "status_args": {},
        "status_tone": "muted",
    }
    after_jobs: dict[str, str | None] = {"fade": None, "sweep": None}
    card_refs: dict[Path, tuple[tk.Frame, tk.Label, tk.Frame, tk.Label, tk.Label, tk.Label]] = {}

    def t_dict() -> dict[str, str]:
        return UI_TEXTS[str(state["lang"])]

    def cancel_job(name: str) -> None:
        job_id = after_jobs.get(name)
        if job_id is not None:
            try:
                win.after_cancel(job_id)
            except tk.TclError:
                pass
            after_jobs[name] = None

    def cancel_all_jobs(event: tk.Event | None = None) -> None:
        if event is not None and event.widget is not win:
            return
        for key in list(after_jobs):
            cancel_job(key)

    win.configure(bg=PALETTE["bg_main"])
    win.resizable(True, True)
    win.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
    if parent is not None and isinstance(win, tk.Toplevel):
        win.transient(parent)
    _center_window(win, parent, WINDOW_WIDTH, WINDOW_HEIGHT)
    win.bind("<Destroy>", cancel_all_jobs, add="+")

    # Płynne pojawianie się okna (fade-in)
    alpha_supported = True
    try:
        win.attributes("-alpha", 0.0)
    except tk.TclError:
        alpha_supported = False

    def animate_fade(step: int = 1) -> None:
        if not alpha_supported or not win.winfo_exists():
            return
        total_steps = 10
        try:
            win.attributes("-alpha", min(1.0, step / total_steps))
        except tk.TclError:
            return
        if step < total_steps:
            after_jobs["fade"] = win.after(16, lambda: animate_fade(step + 1))

    container = tk.Frame(win, bg=PALETTE["bg_main"], padx=18, pady=16)
    container.pack(fill="both", expand=True)

    # 1. Górny pasek: tytuł + przełącznik języka + etykieta modułu
    top_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    top_bar.pack(side="top", fill="x")

    title_lbl = tk.Label(
        top_bar,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_primary"],
        font=(font_ui, 12, "bold"),
        anchor="w",
    )
    title_lbl.pack(side="left")

    badge_lbl = tk.Label(
        top_bar,
        text="",
        bg=PALETTE["bg_panel"],
        fg=PALETTE["accent"],
        font=(font_ui, 9, "bold"),
        padx=10,
        pady=3,
    )
    badge_lbl.pack(side="right")

    def toggle_language() -> None:
        state["lang"] = "en" if state["lang"] == "pl" else "pl"
        apply_language()
        run_accent_sweep(0)

    lang_btn = tk.Button(
        top_bar,
        text="",
        font=(font_ui, 8, "bold"),
        bg=PALETTE["bg_btn"],
        fg=PALETTE["text_primary"],
        activebackground=PALETTE["accent_soft"],
        activeforeground=PALETTE["accent"],
        relief="flat",
        bd=0,
        padx=10,
        pady=3,
        cursor="hand2",
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
        command=toggle_language,
    )
    lang_btn.pack(side="right", padx=(0, 8))
    lang_btn.bind(
        "<Enter>",
        lambda _e: lang_btn.configure(
            bg=PALETTE["accent_soft"],
            fg=PALETTE["accent"],
            highlightbackground=PALETTE["accent"],
        ),
    )
    lang_btn.bind(
        "<Leave>",
        lambda _e: lang_btn.configure(
            bg=PALETTE["bg_btn"],
            fg=PALETTE["text_primary"],
            highlightbackground=PALETTE["border"],
        ),
    )

    # 2. Animowany pasek akcentu (Canvas)
    accent_canvas = tk.Canvas(
        container,
        height=2,
        bg=PALETTE["border"],
        highlightthickness=0,
        bd=0,
    )
    accent_canvas.pack(side="top", fill="x", pady=(8, 12))
    sweep_rect = accent_canvas.create_rectangle(
        0, 0, 0, 2, fill=PALETTE["accent"], outline=""
    )

    def run_accent_sweep(step: int = 0) -> None:
        if not win.winfo_exists():
            return
        if step == 0:
            cancel_job("sweep")
        total_steps = 16
        width = accent_canvas.winfo_width() or (WINDOW_WIDTH - 36)
        progress = min(1.0, step / total_steps)
        eased = 1.0 - (1.0 - progress) ** 3
        bar_len = int(width * 0.35)
        start_x = int((width + bar_len) * eased) - bar_len
        accent_canvas.coords(
            sweep_rect, max(0, start_x), 0, min(width, start_x + bar_len), 2
        )
        if step < total_steps:
            after_jobs["sweep"] = win.after(15, lambda: run_accent_sweep(step + 1))
        else:
            accent_canvas.coords(sweep_rect, 0, 0, width, 2)
            after_jobs["sweep"] = None

    # 3. Dolny pasek przycisków (pakowany przed listą, żeby nie znikał przy małym oknie)
    bottom_frame = tk.Frame(container, bg=PALETTE["bg_main"])
    bottom_frame.pack(side="bottom", fill="x", pady=(12, 0))

    btn_wrap = tk.Frame(bottom_frame, bg=PALETTE["bg_main"])
    btn_wrap.pack()

    # 4. Pasek statusu
    status_frame = tk.Frame(
        container,
        bg=PALETTE["bg_panel"],
        padx=10,
        pady=6,
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    status_frame.pack(side="bottom", fill="x", pady=(10, 0))

    status_lbl = tk.Label(
        status_frame,
        text="",
        bg=PALETTE["bg_panel"],
        fg=PALETTE["text_muted"],
        font=(font_ui, 8),
        anchor="w",
    )
    status_lbl.pack(fill="x")

    # 5. Informacja o skanowanym katalogu i liczbie plików
    folder_bar = tk.Frame(container, bg=PALETTE["bg_main"])
    folder_bar.pack(side="top", fill="x", pady=(0, 8))

    folder_lbl = tk.Label(
        folder_bar,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["text_muted"],
        font=(font_mono, 8),
        anchor="w",
    )
    folder_lbl.pack(side="left", fill="x", expand=True)

    count_lbl = tk.Label(
        folder_bar,
        text="",
        bg=PALETTE["bg_main"],
        fg=PALETTE["accent"],
        font=(font_ui, 8, "bold"),
        anchor="e",
    )
    count_lbl.pack(side="right", padx=(8, 0))

    # 6. Przewijany kontener listy kart wygaszaczy
    list_outer = tk.Frame(
        container,
        bg=PALETTE["bg_editor"],
        highlightbackground=PALETTE["border"],
        highlightthickness=1,
    )
    list_outer.pack(fill="both", expand=True)

    scrollbar = tk.Scrollbar(list_outer, orient="vertical")
    scrollbar.pack(side="right", fill="y")

    list_canvas = tk.Canvas(
        list_outer,
        bg=PALETTE["bg_editor"],
        highlightthickness=0,
        bd=0,
        yscrollcommand=scrollbar.set,
    )
    list_canvas.pack(side="left", fill="both", expand=True)
    scrollbar.configure(command=list_canvas.yview)

    list_inner = tk.Frame(list_canvas, bg=PALETTE["bg_editor"], padx=8, pady=8)
    inner_win_id = list_canvas.create_window((0, 0), window=list_inner, anchor="nw")

    def on_inner_configure(_e: tk.Event) -> None:
        list_canvas.configure(scrollregion=list_canvas.bbox("all"))

    def on_canvas_configure(event: tk.Event) -> None:
        list_canvas.itemconfigure(inner_win_id, width=event.width)

    list_inner.bind("<Configure>", on_inner_configure)
    list_canvas.bind("<Configure>", on_canvas_configure)

    def _can_scroll() -> bool:
        bbox = list_canvas.bbox("all")
        if not bbox:
            return False
        return (bbox[3] - bbox[1]) > list_canvas.winfo_height()

    def on_mousewheel(event: tk.Event) -> str:
        if not _can_scroll():
            return "break"
        if sys.platform == "darwin":
            units = int(-event.delta)
        else:
            units = int(-event.delta / 120)
            if units == 0:
                units = -1 if event.delta > 0 else 1
        list_canvas.yview_scroll(units, "units")
        return "break"

    def on_scroll_up(_e: tk.Event) -> str:
        if _can_scroll():
            list_canvas.yview_scroll(-1, "units")
        return "break"

    def on_scroll_down(_e: tk.Event) -> str:
        if _can_scroll():
            list_canvas.yview_scroll(1, "units")
        return "break"

    def bind_scroll(widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", on_mousewheel)
        widget.bind("<Button-4>", on_scroll_up)
        widget.bind("<Button-5>", on_scroll_down)

    bind_scroll(list_canvas)
    bind_scroll(list_inner)

    def update_status_display() -> None:
        t = t_dict()
        key = str(state["status_key"])
        args: dict[str, object] = state["status_args"]  # type: ignore[assignment]
        tone = str(state["status_tone"])
        fg_map = {
            "muted": PALETTE["text_muted"],
            "accent": PALETTE["accent"],
            "warn": PALETTE["warn"],
            "danger": PALETTE["danger"],
        }
        status_lbl.configure(
            text=t[key].format(**args),
            fg=fg_map.get(tone, PALETTE["text_muted"]),
        )

    def set_status(key: str, tone: str = "muted", **args: object) -> None:
        state["status_key"] = key
        state["status_args"] = args
        state["status_tone"] = tone
        update_status_display()

    def apply_card_visual(path: Path, hovered: bool = False) -> None:
        refs = card_refs.get(path)
        if not refs:
            return
        card, badge, text_col, c_title, c_desc, c_meta = refs
        if not card.winfo_exists():
            return
        selected = state["selected_path"] == path
        if selected:
            bg = PALETTE["accent_soft"]
            border = PALETTE["accent"]
            badge_bg = PALETTE["bg_main"]
        elif hovered:
            bg = PALETTE["bg_btn_hover"]
            border = PALETTE["accent"]
            badge_bg = PALETTE["accent_soft"]
        else:
            bg = PALETTE["bg_btn"]
            border = PALETTE["border"]
            badge_bg = PALETTE["accent_soft"]

        card.configure(bg=bg, highlightbackground=border)
        badge.configure(bg=badge_bg)
        text_col.configure(bg=bg)
        c_title.configure(bg=bg)
        c_desc.configure(bg=bg)
        c_meta.configure(bg=bg)

    def select_entry(path: Path | None) -> None:
        prev: Path | None = state["selected_path"]  # type: ignore[assignment]
        state["selected_path"] = path
        if prev is not None:
            apply_card_visual(prev, hovered=False)
        if path is not None:
            apply_card_visual(path, hovered=False)
        run_btn.configure(state="normal" if path is not None else "disabled")

    def launch_selected() -> None:
        target: Path | None = state["selected_path"]  # type: ignore[assignment]
        if target is None:
            return
        t = t_dict()
        if not target.is_file():
            set_status("status_missing", tone="danger", name=target.name)
            messagebox.showerror(
                "SAKS Beta",
                f"{t['missing_prefix']}:\n{target}",
                parent=win,
            )
            refresh_entries(announce=False)
            return

        child_env = os.environ.copy()
        child_env["SAKS_LANG"] = str(state["lang"])
        try:
            subprocess.Popen(
                [sys.executable, str(target), str(state["lang"])],
                cwd=str(target.parent),
                env=child_env,
            ) # nosec B603
            run_accent_sweep(0)
            set_status("status_launched", tone="accent", name=target.name)
        except OSError as err:
            set_status("status_launch_err", tone="danger", err=err)
            messagebox.showerror(
                "SAKS Beta",
                t["status_launch_err"].format(err=err),
                parent=win,
            )

    def render_list() -> None:
        t = t_dict()
        lang = str(state["lang"])
        other_lang = "en" if lang == "pl" else "pl"
        entries: list[ScreensaverEntry] = state["entries"]  # type: ignore[assignment]
        card_refs.clear()

        for child in list_inner.winfo_children():
            child.destroy()

        count_lbl.configure(text=t["count_label"].format(count=len(entries)))

        if not entries:
            empty_box = tk.Frame(list_inner, bg=PALETTE["bg_editor"], pady=64)
            empty_box.pack(fill="both", expand=True)
            tk.Label(
                empty_box,
                text="◷",
                bg=PALETTE["bg_editor"],
                fg=PALETTE["accent"],
                font=(font_ui, 26),
            ).pack(pady=(0, 8))
            tk.Label(
                empty_box,
                text=t["empty_title"],
                bg=PALETTE["bg_editor"],
                fg=PALETTE["text_primary"],
                font=(font_ui, 11, "bold"),
            ).pack()
            tk.Label(
                empty_box,
                text=t["empty_sub"],
                bg=PALETTE["bg_editor"],
                fg=PALETTE["text_muted"],
                font=(font_ui, 9),
            ).pack(pady=(4, 0))
            run_btn.configure(state="disabled")
            return

        for entry in entries:
            card = tk.Frame(
                list_inner,
                bg=PALETTE["bg_btn"],
                padx=12,
                pady=10,
                highlightbackground=PALETTE["border"],
                highlightthickness=1,
                cursor="hand2",
            )
            card.pack(fill="x", pady=(0, 6))

            badge = tk.Label(
                card,
                text="◷",
                width=3,
                bg=PALETTE["accent_soft"],
                fg=PALETTE["accent"],
                font=(font_ui, 12, "bold"),
                pady=8,
                cursor="hand2",
            )
            badge.pack(side="left", padx=(0, 12))

            text_col = tk.Frame(card, bg=PALETTE["bg_btn"], cursor="hand2")
            text_col.pack(side="left", fill="both", expand=True)

            c_title = tk.Label(
                text_col,
                text=entry.title,
                bg=PALETTE["bg_btn"],
                fg=PALETTE["text_primary"],
                font=(font_ui, 10, "bold"),
                anchor="w",
                cursor="hand2",
            )
            c_title.pack(fill="x")

            desc_text = (
                entry.descriptions.get(lang)
                or entry.descriptions.get(other_lang)
                or t["default_desc"]
            )
            c_desc = tk.Label(
                text_col,
                text=desc_text,
                bg=PALETTE["bg_btn"],
                fg=PALETTE["text_muted"],
                font=(font_ui, 8),
                anchor="w",
                cursor="hand2",
            )
            c_desc.pack(fill="x", pady=(1, 0))

            meta_text = f"{entry.path.name}  ·  {_format_size(entry.size_bytes)}  ·  {entry.modified_str}"
            c_meta = tk.Label(
                text_col,
                text=meta_text,
                bg=PALETTE["bg_btn"],
                fg=PALETTE["text_disabled"],
                font=(font_mono, 7),
                anchor="w",
                cursor="hand2",
            )
            c_meta.pack(fill="x", pady=(2, 0))

            card_refs[entry.path] = (card, badge, text_col, c_title, c_desc, c_meta)
            apply_card_visual(entry.path, hovered=False)

            def on_enter(_e: tk.Event, p: Path = entry.path) -> None:
                apply_card_visual(p, hovered=True)

            def on_leave(
                event: tk.Event, c: tk.Frame = card, p: Path = entry.path
            ) -> None:
                try:
                    target_w = c.winfo_containing(event.x_root, event.y_root)
                except (KeyError, tk.TclError):
                    target_w = None
                if _is_descendant(target_w, c):
                    return
                apply_card_visual(p, hovered=False)

            def on_click(_e: tk.Event, p: Path = entry.path) -> None:
                select_entry(p)

            def on_double(_e: tk.Event, p: Path = entry.path) -> None:
                select_entry(p)
                launch_selected()

            for widget in (card, badge, text_col, c_title, c_desc, c_meta):
                bind_scroll(widget)
                widget.bind("<Enter>", on_enter)
                widget.bind("<Leave>", on_leave)
                widget.bind("<Button-1>", on_click)
                widget.bind("<Double-Button-1>", on_double)

        run_btn.configure(state="normal" if state["selected_path"] else "disabled")

    def refresh_entries(announce: bool = True) -> None:
        entries, err = _discover_screensavers()
        state["entries"] = entries

        prev: Path | None = state["selected_path"]  # type: ignore[assignment]
        paths = [e.path for e in entries]
        if prev in paths:
            state["selected_path"] = prev
        elif entries:
            state["selected_path"] = entries[0].path
        else:
            state["selected_path"] = None

        render_list()

        if err is not None:
            set_status("status_mkdir_err", tone="danger", err=err)
        elif announce:
            set_status("status_refreshed", tone="accent", count=len(entries))
        elif entries:
            set_status("status_ready", tone="muted")
        else:
            set_status("status_empty", tone="warn")

    def open_screensaver_folder() -> None:
        try:
            SCREENSAVER_DIR.mkdir(parents=True, exist_ok=True)
            _open_folder_in_os(SCREENSAVER_DIR)
        except OSError as err:
            set_status("status_folder_err", tone="danger", err=err)
            messagebox.showerror(
                "SAKS Beta",
                t_dict()["status_folder_err"].format(err=err),
                parent=win,
            )

    def move_selection(delta: int) -> None:
        entries: list[ScreensaverEntry] = state["entries"]  # type: ignore[assignment]
        if not entries:
            return
        paths = [e.path for e in entries]
        current: Path | None = state["selected_path"]  # type: ignore[assignment]
        if current in paths:
            idx = max(0, min(len(paths) - 1, paths.index(current) + delta))
        else:
            idx = 0
        select_entry(paths[idx])

    # Przyciski dolnego paska akcji
    refresh_btn = _create_action_button(
        btn_wrap, "", command=lambda: refresh_entries(announce=True), font_name=font_ui
    )
    refresh_btn.pack(side="left", padx=(0, 8))

    folder_btn = _create_action_button(
        btn_wrap, "", command=open_screensaver_folder, font_name=font_ui
    )
    folder_btn.pack(side="left", padx=(0, 8))

    run_btn = _create_action_button(
        btn_wrap, "", command=launch_selected, font_name=font_ui, primary=True
    )
    run_btn.pack(side="left", padx=(0, 8))

    close_btn = _create_action_button(
        btn_wrap, "", command=win.destroy, font_name=font_ui
    )
    close_btn.pack(side="left")

    def apply_language() -> None:
        t = t_dict()
        win.title(t["title"])
        title_lbl.configure(text=t["title"])
        badge_lbl.configure(text=t["badge"])
        lang_btn.configure(text=t["lang_switch_label"])
        folder_lbl.configure(text=f"{t['folder_label']}: {SCREENSAVER_DIR}")
        refresh_btn.configure(text=t["btn_refresh"])
        folder_btn.configure(text=t["btn_folder"])
        run_btn.configure(text=t["btn_run"])
        close_btn.configure(text=t["btn_close"])
        render_list()
        update_status_display()

    win.bind("<Escape>", lambda _e: win.destroy())
    win.bind("<F5>", lambda _e: refresh_entries(announce=True))
    win.bind("<Return>", lambda _e: launch_selected())
    win.bind("<Up>", lambda _e: move_selection(-1))
    win.bind("<Down>", lambda _e: move_selection(1))

    apply_language()
    refresh_entries(announce=False)
    animate_fade(1)
    run_accent_sweep(0)


def open_screensavers_pl(parent: tk.Misc) -> None:
    """Otwiera okno wyboru wygaszaczy w wersji polskiej."""
    win = tk.Toplevel(parent)
    _build_window(win=win, parent=parent, initial_lang="pl")


def open_screensavers_en(parent: tk.Misc) -> None:
    """Opens the screensaver launcher window in English."""
    win = tk.Toplevel(parent)
    _build_window(win=win, parent=parent, initial_lang="en")


def main() -> None:
    root = tk.Tk()
    _build_window(win=root, parent=None, initial_lang=_detect_initial_lang())
    root.mainloop()


if __name__ == "__main__":
    main()